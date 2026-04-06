const BASE_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

function formatApiError(status: number, body: string): string {
  try {
    const j = JSON.parse(body) as { detail?: string | Array<{ msg?: string }> };
    if (typeof j.detail === 'string') {
      return j.detail;
    }
    if (Array.isArray(j.detail)) {
      return j.detail.map((e) => e.msg ?? JSON.stringify(e)).join('; ');
    }
  } catch {
    /* not JSON */
  }
  return body || 'Unknown error';
}

async function request<T>(path: string, options?: RequestInit): Promise<T> {
  const url = `${BASE_URL}${path}`;
  const res = await fetch(url, {
    headers: {
      'Content-Type': 'application/json',
      ...options?.headers,
    },
    ...options,
  });

  if (!res.ok) {
    const errorBody = await res.text().catch(() => 'Unknown error');
    const message = formatApiError(res.status, errorBody);
    throw new Error(res.status === 503 ? message : `API Error ${res.status}: ${message}`);
  }

  return res.json();
}

async function requestFormData<T>(path: string, formData: FormData): Promise<T> {
  const url = `${BASE_URL}${path}`;
  const res = await fetch(url, {
    method: 'POST',
    body: formData,
  });

  if (!res.ok) {
    const errorBody = await res.text().catch(() => 'Unknown error');
    const message = formatApiError(res.status, errorBody);
    throw new Error(res.status === 503 ? message : `API Error ${res.status}: ${message}`);
  }

  return res.json();
}

// --- Types matching backend Pydantic schemas ---

export interface DatasetVersion {
  id: string;
  name: string;
  version: number;
  file_hash: string;
  row_count: number;
  column_count: number;
  schema_info: Record<string, string>;
  column_stats: Record<string, Record<string, unknown>>;
  target_column?: string;
  description?: string | null;
  created_at: string;
}

export interface TrainingRun {
  id: string;
  dataset_version_id: string;
  mlflow_run_id: string | null;
  status: 'pending' | 'running' | 'completed' | 'failed';
  model_type: string;
  hyperparameters: Record<string, unknown>;
  metrics: Record<string, number>;
  feature_importance: Record<string, number> | null;
  training_duration_seconds: number | null;
  notes?: string | null;
  created_at: string;
  completed_at: string | null;
}

export interface RegisteredModel {
  id: string;
  training_run_id: string;
  name: string;
  version: number;
  stage: 'development' | 'staging' | 'production' | 'archived';
  artifact_path?: string;
  metrics_snapshot: Record<string, number>;
  promoted_by: string | null;
  promotion_reason: string | null;
  created_at: string;
  promoted_at: string | null;
}

export interface PredictionResponse {
  prediction: number;
  churn_probability: number;
  model_name: string;
  model_version: number;
  latency_ms: number;
}

export interface LatencyStats {
  p50_ms: number;
  p95_ms: number;
  p99_ms: number;
  mean_ms: number;
  total_requests: number;
  error_rate: number;
  window_start: string;
  window_end: string;
}

export interface DriftReport {
  feature_name: string;
  psi_value: number;
  drift_detected: boolean;
  reference_mean: number | null;
  current_mean: number | null;
  reference_std: number | null;
  current_std: number | null;
}

export interface MonitoringDashboard {
  latency: LatencyStats;
  drift_reports: DriftReport[];
  prediction_volume: Array<{ hour: string; count: number }>;
  churn_rate_trend: Array<{ hour: string; churn_rate: number; total: number }>;
}

export interface HealthStatus {
  status: string;
  production_model: string | null;
  production_model_version: number | null;
  total_predictions: number;
  uptime_seconds: number;
}

export interface RecentPrediction {
  id: string;
  model_id: string;
  model_version: number;
  input_data: Record<string, unknown>;
  prediction: number;
  probability: number;
  latency_ms: number;
  status: string;
  created_at: string;
}

// --- API functions ---

export function fetchDatasets(): Promise<DatasetVersion[]> {
  return request<DatasetVersion[]>('/api/datasets/');
}

export function uploadDataset(file: File): Promise<DatasetVersion> {
  const formData = new FormData();
  formData.append('file', file);
  return requestFormData<DatasetVersion>('/api/datasets/', formData);
}

export function loadSampleTelcoDataset(): Promise<DatasetVersion> {
  return request<DatasetVersion>('/api/datasets/load-sample', { method: 'POST' });
}

export function fetchDatasetDetail(id: string): Promise<DatasetVersion> {
  return request<DatasetVersion>(`/api/datasets/${id}`);
}

export function startTraining(
  datasetVersionId: string,
  params: Record<string, unknown> = {}
): Promise<TrainingRun> {
  return request<TrainingRun>('/api/training/', {
    method: 'POST',
    body: JSON.stringify({
      dataset_version_id: datasetVersionId,
      model_type: 'xgboost',
      hyperparameters: params,
    }),
  });
}

export function fetchTrainingRuns(
  filters?: Record<string, string>
): Promise<TrainingRun[]> {
  const query = filters
    ? '?' + new URLSearchParams(filters).toString()
    : '';
  return request<TrainingRun[]>(`/api/training/${query}`);
}

export function fetchTrainingRun(id: string): Promise<TrainingRun> {
  return request<TrainingRun>(`/api/training/${id}`);
}

export function fetchRegisteredModels(
  filters?: Record<string, string>
): Promise<RegisteredModel[]> {
  const query = filters
    ? '?' + new URLSearchParams(filters).toString()
    : '';
  return request<RegisteredModel[]>(`/api/registry/${query}`);
}

export function registerModel(data: {
  training_run_id: string;
  name?: string;
  stage?: string;
  promoted_by?: string;
  promotion_reason?: string;
}): Promise<RegisteredModel> {
  return request<RegisteredModel>('/api/registry/register', {
    method: 'POST',
    body: JSON.stringify(data),
  });
}

export function promoteModel(
  id: string,
  stage: string,
  reason?: string
): Promise<RegisteredModel> {
  return request<RegisteredModel>(`/api/registry/${id}/stage`, {
    method: 'PUT',
    body: JSON.stringify({ stage, promoted_by: 'admin', reason }),
  });
}

export function rollbackModel(name: string): Promise<{ rolled_back_model_id: string; restored_model_id: string; message: string }> {
  return request(`/api/registry/rollback/${name}`, {
    method: 'POST',
  });
}

export function fetchProductionModel(name: string): Promise<RegisteredModel> {
  return request<RegisteredModel>(`/api/registry/production/${name}`);
}

export function predict(input: Record<string, unknown>): Promise<PredictionResponse> {
  return request<PredictionResponse>('/api/predict/', {
    method: 'POST',
    body: JSON.stringify(input),
  });
}

export function fetchMonitoringDashboard(): Promise<MonitoringDashboard> {
  return request<MonitoringDashboard>('/api/monitoring/dashboard');
}

export function fetchLatencyStats(hours?: number): Promise<LatencyStats> {
  const query = hours ? `?hours=${hours}` : '';
  return request<LatencyStats>(`/api/monitoring/latency${query}`);
}

export function fetchDriftReports(): Promise<DriftReport[]> {
  return request<DriftReport[]>('/api/monitoring/drift');
}

export function fetchHealth(): Promise<HealthStatus> {
  return request<HealthStatus>('/api/monitoring/health');
}

export function fetchRecentPredictions(limit?: number): Promise<RecentPrediction[]> {
  const query = limit ? `?limit=${limit}` : '';
  return request<RecentPrediction[]>(`/api/monitoring/predictions${query}`);
}
