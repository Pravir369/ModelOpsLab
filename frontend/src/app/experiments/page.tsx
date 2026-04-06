'use client';

import { Suspense, useEffect, useState, useCallback } from 'react';
import {
  Play,
  ChevronDown,
  ChevronRight,
  FlaskConical,
  AlertCircle,
  GitCompare,
  X,
  Box,
  ArrowRight,
} from 'lucide-react';
import * as Dialog from '@radix-ui/react-dialog';
import Link from 'next/link';
import { useRouter, useSearchParams } from 'next/navigation';
import { DataTable, Column } from '@/components/DataTable';
import { StatusBadge } from '@/components/StatusBadge';
import { BarChartCard } from '@/components/Chart';
import { useToast } from '@/components/ToastProvider';
import {
  fetchTrainingRuns,
  startTraining,
  fetchDatasets,
  registerModel,
  type TrainingRun,
  type DatasetVersion,
} from '@/lib/api';

export default function ExperimentsPage() {
  return (
    <Suspense fallback={<div className="flex items-center justify-center h-64"><div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-500" /></div>}>
      <ExperimentsContent />
    </Suspense>
  );
}

function ExperimentsContent() {
  const [runs, setRuns] = useState<TrainingRun[]>([]);
  const [datasets, setDatasets] = useState<DatasetVersion[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [expandedId, setExpandedId] = useState<string | null>(null);
  const [dialogOpen, setDialogOpen] = useState(false);
  const [submitting, setSubmitting] = useState(false);

  const [selectedDataset, setSelectedDataset] = useState('');
  const [nEstimators, setNEstimators] = useState('100');
  const [maxDepth, setMaxDepth] = useState('6');
  const [learningRate, setLearningRate] = useState('0.1');

  const [compareIds, setCompareIds] = useState<Set<string>>(new Set());
  const [showCompare, setShowCompare] = useState(false);

  const [registerDialogOpen, setRegisterDialogOpen] = useState(false);
  const [registerRunId, setRegisterRunId] = useState('');
  const [registerName, setRegisterName] = useState('churn-model');
  const [registerReason, setRegisterReason] = useState('');
  const [registering, setRegistering] = useState(false);

  const { toast } = useToast();
  const router = useRouter();
  const searchParams = useSearchParams();

  const loadData = useCallback(async () => {
    try {
      const [runsData, datasetsData] = await Promise.allSettled([
        fetchTrainingRuns(),
        fetchDatasets(),
      ]);
      if (runsData.status === 'fulfilled') setRuns(runsData.value);
      if (datasetsData.status === 'fulfilled') setDatasets(datasetsData.value);
      if (runsData.status === 'rejected') {
        setError('Failed to load training runs');
      }
    } catch {
      setError('Failed to load data');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadData();
  }, [loadData]);

  useEffect(() => {
    const dsId = searchParams.get('dataset');
    if (dsId) {
      setSelectedDataset(dsId);
      setDialogOpen(true);
    }
  }, [searchParams]);

  async function handleStartTraining() {
    if (!selectedDataset) return;
    setSubmitting(true);
    try {
      await startTraining(selectedDataset, {
        n_estimators: parseInt(nEstimators),
        max_depth: parseInt(maxDepth),
        learning_rate: parseFloat(learningRate),
      });
      toast('success', 'Training started', 'New training run has been queued');
      setDialogOpen(false);
      setSelectedDataset('');
      await loadData();
    } catch (err) {
      const message = err instanceof Error ? err.message : 'Failed to start training';
      toast('error', 'Training failed', message);
    } finally {
      setSubmitting(false);
    }
  }

  function toggleCompare(id: string, e: React.MouseEvent) {
    e.stopPropagation();
    setCompareIds((prev) => {
      const next = new Set(prev);
      if (next.has(id)) {
        next.delete(id);
      } else if (next.size < 2) {
        next.add(id);
      }
      return next;
    });
  }

  async function handleRegisterModel() {
    if (!registerRunId) return;
    setRegistering(true);
    try {
      await registerModel({
        training_run_id: registerRunId,
        name: registerName,
        stage: 'development',
        promoted_by: 'admin',
        promotion_reason: registerReason || undefined,
      });
      toast('success', 'Model registered', `${registerName} registered successfully`);
      setRegisterDialogOpen(false);
      setRegisterRunId('');
      setRegisterReason('');
    } catch (err) {
      const message = err instanceof Error ? err.message : 'Registration failed';
      toast('error', 'Registration failed', message);
    } finally {
      setRegistering(false);
    }
  }

  const expandedRun = runs.find((r) => r.id === expandedId);
  const compareRuns = runs.filter((r) => compareIds.has(r.id));

  const featureImportanceData = expandedRun?.feature_importance
    ? Object.entries(expandedRun.feature_importance)
        .map(([feature, importance]) => ({ feature, importance: Number(importance) }))
        .sort((a, b) => b.importance - a.importance)
        .slice(0, 15)
    : [];

  const columns: Column<TrainingRun>[] = [
    {
      key: '_compare',
      label: '',
      render: (_, row) => (
        <input
          type="checkbox"
          checked={compareIds.has(row.id)}
          onChange={() => {}}
          onClick={(e) => toggleCompare(row.id, e)}
          className="w-4 h-4 rounded border-slate-600 bg-slate-800 text-blue-500 focus:ring-blue-500 focus:ring-offset-0 cursor-pointer"
        />
      ),
    },
    {
      key: 'id',
      label: 'Run ID',
      render: (val) => (
        <span className="font-mono text-xs text-slate-400">{(val as string)?.slice(0, 8)}…</span>
      ),
    },
    {
      key: 'dataset_version_id',
      label: 'Dataset',
      sortable: true,
      render: (val) => (
        <span className="font-mono text-xs text-slate-400">{(val as string)?.slice(0, 8)}…</span>
      ),
    },
    {
      key: 'status',
      label: 'Status',
      sortable: true,
      render: (val) => <StatusBadge status={val as string} />,
    },
    {
      key: 'model_type',
      label: 'Model',
      sortable: true,
    },
    {
      key: 'metrics',
      label: 'ROC-AUC',
      sortable: false,
      render: (val) => {
        const metrics = val as Record<string, number> | undefined;
        const auc = metrics?.roc_auc;
        return auc != null ? (
          <span className="font-mono text-sm text-emerald-400">{auc.toFixed(4)}</span>
        ) : (
          <span className="text-slate-500">—</span>
        );
      },
    },
    {
      key: '_accuracy',
      label: 'Accuracy',
      render: (_, row) => {
        const acc = row.metrics?.accuracy;
        return acc != null ? (
          <span className="font-mono text-sm text-slate-300">{(acc * 100).toFixed(1)}%</span>
        ) : (
          <span className="text-slate-500">—</span>
        );
      },
    },
    {
      key: 'training_duration_seconds',
      label: 'Duration',
      sortable: true,
      render: (val) =>
        val != null ? (
          <span className="text-slate-400">{(val as number).toFixed(1)}s</span>
        ) : (
          <span className="text-slate-500">—</span>
        ),
    },
    {
      key: 'created_at',
      label: 'Created',
      sortable: true,
      render: (val) => (
        <span className="text-slate-400 text-xs">
          {val ? new Date(val as string).toLocaleString() : '—'}
        </span>
      ),
    },
    {
      key: '_expand',
      label: '',
      render: (_, row) => (
        <span className="text-slate-500">
          {expandedId === row.id ? <ChevronDown className="w-4 h-4" /> : <ChevronRight className="w-4 h-4" />}
        </span>
      ),
    },
  ];

  if (error && runs.length === 0) {
    return (
      <div className="space-y-6">
        <div>
          <h1 className="text-2xl font-bold text-white">Experiments</h1>
          <p className="text-sm text-slate-400 mt-1">Train and compare models</p>
        </div>
        <div className="card flex flex-col items-center justify-center py-16">
          <AlertCircle className="w-12 h-12 text-slate-600 mb-4" />
          <p className="text-slate-400 font-medium">{error}</p>
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between flex-wrap gap-4">
        <div>
          <h1 className="text-2xl font-bold text-white">Experiments</h1>
          <p className="text-sm text-slate-400 mt-1">Train and compare models</p>
        </div>
        <div className="flex items-center gap-3">
          {compareIds.size === 2 && (
            <button onClick={() => setShowCompare(true)} className="btn-secondary">
              <GitCompare className="w-4 h-4" />
              Compare ({compareIds.size})
            </button>
          )}
          <Dialog.Root open={dialogOpen} onOpenChange={setDialogOpen}>
            <Dialog.Trigger asChild>
              <button className="btn-primary">
                <Play className="w-4 h-4" />
                New Training Run
              </button>
            </Dialog.Trigger>
            <Dialog.Portal>
              <Dialog.Overlay className="fixed inset-0 bg-black/60 backdrop-blur-sm z-50" />
              <Dialog.Content className="fixed left-1/2 top-1/2 -translate-x-1/2 -translate-y-1/2 z-50 w-full max-w-md bg-slate-900 border border-slate-800 rounded-xl p-6 shadow-2xl">
                <div className="flex items-center justify-between mb-6">
                  <Dialog.Title className="text-lg font-semibold text-white">
                    New Training Run
                  </Dialog.Title>
                  <Dialog.Close className="text-slate-500 hover:text-white transition-colors">
                    <X className="w-5 h-5" />
                  </Dialog.Close>
                </div>

                <div className="space-y-4">
                  <div>
                    <label className="block text-sm font-medium text-slate-300 mb-1.5">
                      Dataset Version
                    </label>
                    <select
                      value={selectedDataset}
                      onChange={(e) => setSelectedDataset(e.target.value)}
                      className="input-field"
                    >
                      <option value="">Select a dataset…</option>
                      {datasets.map((d) => (
                        <option key={d.id} value={d.id}>
                          {d.name} — v{d.version} ({d.row_count} rows)
                        </option>
                      ))}
                    </select>
                  </div>

                  <div className="border-t border-slate-800 pt-4">
                    <p className="text-sm font-medium text-slate-300 mb-3">Hyperparameters</p>
                    <div className="grid grid-cols-3 gap-3">
                      <div>
                        <label className="block text-xs text-slate-400 mb-1">n_estimators</label>
                        <input
                          type="number"
                          value={nEstimators}
                          onChange={(e) => setNEstimators(e.target.value)}
                          className="input-field text-sm"
                        />
                      </div>
                      <div>
                        <label className="block text-xs text-slate-400 mb-1">max_depth</label>
                        <input
                          type="number"
                          value={maxDepth}
                          onChange={(e) => setMaxDepth(e.target.value)}
                          className="input-field text-sm"
                        />
                      </div>
                      <div>
                        <label className="block text-xs text-slate-400 mb-1">learning_rate</label>
                        <input
                          type="number"
                          step="0.01"
                          value={learningRate}
                          onChange={(e) => setLearningRate(e.target.value)}
                          className="input-field text-sm"
                        />
                      </div>
                    </div>
                  </div>
                </div>

                <div className="flex justify-end gap-3 mt-6 pt-4 border-t border-slate-800">
                  <Dialog.Close asChild>
                    <button className="btn-secondary">Cancel</button>
                  </Dialog.Close>
                  <button
                    onClick={handleStartTraining}
                    disabled={!selectedDataset || submitting}
                    className="btn-primary"
                  >
                    <FlaskConical className="w-4 h-4" />
                    {submitting ? 'Starting…' : 'Start Training'}
                  </button>
                </div>
              </Dialog.Content>
            </Dialog.Portal>
          </Dialog.Root>
        </div>
      </div>

      {loading ? (
        <DataTable
          columns={columns}
          data={runs}
          loading
          onRowClick={(row) => setExpandedId(expandedId === row.id ? null : row.id)}
        />
      ) : runs.length === 0 ? (
        <div className="card">
          <div className="flex flex-col items-center justify-center py-16 sm:py-20 text-center px-6">
            <div className="relative mb-6">
              <div className="absolute inset-0 bg-gradient-to-br from-cyan-500/20 to-blue-500/10 rounded-full blur-2xl scale-150" />
              <div className="relative flex h-20 w-20 items-center justify-center rounded-2xl bg-slate-800/80 border border-slate-700/80">
                <FlaskConical className="w-10 h-10 text-cyan-400" />
              </div>
            </div>
            <h2 className="text-lg font-semibold text-white">No experiments yet</h2>
            {datasets.length > 0 ? (
              <>
                <p className="mt-2 max-w-md text-sm text-slate-400">
                  You have datasets ready. Start your first training run!
                </p>
                <button type="button" onClick={() => setDialogOpen(true)} className="btn-primary mt-8">
                  <Play className="w-4 h-4" />
                  New Training Run
                </button>
              </>
            ) : (
              <>
                <p className="mt-2 max-w-md text-sm text-slate-400">
                  Upload a dataset first to start training models.
                </p>
                <Link href="/datasets" className="mt-8 text-sm font-medium text-blue-400 hover:text-blue-300">
                  Go to Datasets
                </Link>
              </>
            )}
          </div>
        </div>
      ) : (
        <DataTable
          columns={columns}
          data={runs}
          loading={false}
          onRowClick={(row) => setExpandedId(expandedId === row.id ? null : row.id)}
        />
      )}

      {expandedRun && (
        <div className="card space-y-6 animate-in slide-in-from-top-2 duration-200">
          <div className="flex items-center justify-between flex-wrap gap-3">
            <div className="flex items-center gap-2 text-white">
              <FlaskConical className="w-5 h-5 text-blue-400" />
              <h3 className="font-semibold">
                Run {expandedRun.id.slice(0, 8)}… — Details
              </h3>
              <StatusBadge status={expandedRun.status} />
            </div>
            {expandedRun.status === 'completed' && (
              <button
                onClick={() => {
                  setRegisterRunId(expandedRun.id);
                  setRegisterName('churn-model');
                  setRegisterReason('');
                  setRegisterDialogOpen(true);
                }}
                className="btn-success text-sm"
              >
                <Box className="w-4 h-4" />
                Register Model
              </button>
            )}
          </div>

          {expandedRun.status === 'failed' && expandedRun.notes && (
            <div className="rounded-lg border border-red-500/40 bg-red-950/30 px-4 py-3 text-sm text-red-200 whitespace-pre-wrap font-mono">
              {expandedRun.notes}
            </div>
          )}

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            <div>
              <h4 className="text-sm font-semibold text-slate-400 mb-3">Metrics</h4>
              <div className="grid grid-cols-2 gap-2">
                {expandedRun.metrics && Object.entries(expandedRun.metrics).map(([key, value]) => (
                  <div
                    key={key}
                    className="flex justify-between items-center px-3 py-2 bg-slate-800/60 border border-slate-700/50 rounded-lg"
                  >
                    <span className="text-sm text-slate-400">{key}</span>
                    <span className="text-sm font-mono font-medium text-white">
                      {typeof value === 'number' ? value.toFixed(4) : String(value)}
                    </span>
                  </div>
                ))}
              </div>
            </div>

            <div>
              <h4 className="text-sm font-semibold text-slate-400 mb-3">Hyperparameters</h4>
              <div className="grid grid-cols-2 gap-2">
                {expandedRun.hyperparameters && Object.entries(expandedRun.hyperparameters).map(([key, value]) => (
                  <div
                    key={key}
                    className="flex justify-between items-center px-3 py-2 bg-slate-800/60 border border-slate-700/50 rounded-lg"
                  >
                    <span className="text-sm text-slate-400">{key}</span>
                    <span className="text-sm font-mono font-medium text-white">{String(value)}</span>
                  </div>
                ))}
              </div>
            </div>
          </div>

          {featureImportanceData.length > 0 && (
            <BarChartCard
              title="Feature Importance (Top 15)"
              data={featureImportanceData}
              dataKey="importance"
              xAxisKey="feature"
              color="#06b6d4"
              height={300}
            />
          )}
        </div>
      )}

      <Dialog.Root open={registerDialogOpen} onOpenChange={setRegisterDialogOpen}>
        <Dialog.Portal>
          <Dialog.Overlay className="fixed inset-0 bg-black/60 backdrop-blur-sm z-50" />
          <Dialog.Content className="fixed left-1/2 top-1/2 -translate-x-1/2 -translate-y-1/2 z-50 w-full max-w-md bg-slate-900 border border-slate-800 rounded-xl p-6 shadow-2xl">
            <div className="flex items-center justify-between mb-6">
              <Dialog.Title className="text-lg font-semibold text-white flex items-center gap-2">
                <Box className="w-5 h-5 text-emerald-400" />
                Register Model
              </Dialog.Title>
              <Dialog.Close className="text-slate-500 hover:text-white transition-colors">
                <X className="w-5 h-5" />
              </Dialog.Close>
            </div>

            <div className="space-y-4">
              <div className="bg-slate-800/60 border border-slate-700/50 rounded-lg p-3">
                <p className="text-xs text-slate-500">Training Run</p>
                <p className="text-sm font-mono text-white">{registerRunId.slice(0, 12)}…</p>
              </div>
              <div>
                <label className="block text-sm font-medium text-slate-300 mb-1.5">Model Name</label>
                <input
                  type="text"
                  value={registerName}
                  onChange={(e) => setRegisterName(e.target.value)}
                  className="input-field text-sm"
                  placeholder="churn-model"
                />
              </div>
              <div>
                <label className="block text-sm font-medium text-slate-300 mb-1.5">
                  Reason <span className="text-slate-500">(optional)</span>
                </label>
                <textarea
                  value={registerReason}
                  onChange={(e) => setRegisterReason(e.target.value)}
                  placeholder="Why are you registering this model?"
                  rows={3}
                  className="input-field resize-none text-sm"
                />
              </div>
            </div>

            <div className="flex justify-between items-center gap-3 mt-6 pt-4 border-t border-slate-800">
              <button
                onClick={() => {
                  setRegisterDialogOpen(false);
                  router.push('/registry');
                }}
                className="text-sm text-blue-400 hover:text-blue-300 transition-colors flex items-center gap-1"
              >
                Go to Registry <ArrowRight className="w-3 h-3" />
              </button>
              <div className="flex gap-3">
                <Dialog.Close asChild>
                  <button className="btn-secondary">Cancel</button>
                </Dialog.Close>
                <button
                  onClick={handleRegisterModel}
                  disabled={!registerName || registering}
                  className="btn-primary"
                >
                  <Box className="w-4 h-4" />
                  {registering ? 'Registering…' : 'Register'}
                </button>
              </div>
            </div>
          </Dialog.Content>
        </Dialog.Portal>
      </Dialog.Root>

      {showCompare && compareRuns.length === 2 && (
        <div className="fixed inset-0 bg-black/60 backdrop-blur-sm z-50 flex items-center justify-center p-4">
          <div className="bg-slate-900 border border-slate-800 rounded-xl p-6 shadow-2xl max-w-4xl w-full max-h-[80vh] overflow-y-auto">
            <div className="flex items-center justify-between mb-6">
              <h3 className="text-lg font-semibold text-white flex items-center gap-2">
                <GitCompare className="w-5 h-5 text-blue-400" />
                Compare Runs
              </h3>
              <button
                onClick={() => {
                  setShowCompare(false);
                  setCompareIds(new Set());
                }}
                className="text-slate-500 hover:text-white transition-colors"
              >
                <X className="w-5 h-5" />
              </button>
            </div>

            <div className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead>
                  <tr className="border-b border-slate-800">
                    <th className="text-left text-xs font-semibold text-slate-400 uppercase tracking-wider pb-3 pr-4">
                      Metric
                    </th>
                    <th className="text-left text-xs font-semibold text-slate-400 uppercase tracking-wider pb-3 pr-4">
                      Run {compareRuns[0].id.slice(0, 8)}…
                    </th>
                    <th className="text-left text-xs font-semibold text-slate-400 uppercase tracking-wider pb-3">
                      Run {compareRuns[1].id.slice(0, 8)}…
                    </th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800/50">
                  <tr>
                    <td className="py-2.5 pr-4 text-slate-400">Status</td>
                    <td className="py-2.5 pr-4"><StatusBadge status={compareRuns[0].status} /></td>
                    <td className="py-2.5"><StatusBadge status={compareRuns[1].status} /></td>
                  </tr>
                  <tr>
                    <td className="py-2.5 pr-4 text-slate-400">Model</td>
                    <td className="py-2.5 pr-4 text-white">{compareRuns[0].model_type}</td>
                    <td className="py-2.5 text-white">{compareRuns[1].model_type}</td>
                  </tr>
                  <tr>
                    <td className="py-2.5 pr-4 text-slate-400">Duration</td>
                    <td className="py-2.5 pr-4 font-mono text-slate-300">
                      {compareRuns[0].training_duration_seconds?.toFixed(1)}s
                    </td>
                    <td className="py-2.5 font-mono text-slate-300">
                      {compareRuns[1].training_duration_seconds?.toFixed(1)}s
                    </td>
                  </tr>
                  {(() => {
                    const allMetricKeys = new Set([
                      ...Object.keys(compareRuns[0].metrics || {}),
                      ...Object.keys(compareRuns[1].metrics || {}),
                    ]);
                    return Array.from(allMetricKeys).map((key) => {
                      const v0 = compareRuns[0].metrics?.[key];
                      const v1 = compareRuns[1].metrics?.[key];
                      const better =
                        v0 != null && v1 != null ? (v0 > v1 ? 0 : v0 < v1 ? 1 : -1) : -1;
                      return (
                        <tr key={key}>
                          <td className="py-2.5 pr-4 text-slate-400">{key}</td>
                          <td
                            className={`py-2.5 pr-4 font-mono text-sm ${
                              better === 0 ? 'text-emerald-400 font-semibold' : 'text-slate-300'
                            }`}
                          >
                            {v0 != null ? v0.toFixed(4) : '—'}
                          </td>
                          <td
                            className={`py-2.5 font-mono text-sm ${
                              better === 1 ? 'text-emerald-400 font-semibold' : 'text-slate-300'
                            }`}
                          >
                            {v1 != null ? v1.toFixed(4) : '—'}
                          </td>
                        </tr>
                      );
                    });
                  })()}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
