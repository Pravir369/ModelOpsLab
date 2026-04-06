'use client';

import { useEffect, useState } from 'react';
import Link from 'next/link';
import {
  Activity,
  BarChart3,
  Clock,
  Users,
  AlertCircle,
  Rocket,
  Check,
  Circle,
} from 'lucide-react';
import { MetricCard, MetricCardSkeleton } from '@/components/MetricCard';
import { AreaChartCard, BarChartCard } from '@/components/Chart';
import { StatusBadge } from '@/components/StatusBadge';
import {
  fetchMonitoringDashboard,
  fetchHealth,
  fetchRecentPredictions,
  fetchDatasets,
  fetchTrainingRuns,
  type MonitoringDashboard,
  type HealthStatus,
  type RecentPrediction,
} from '@/lib/api';

export default function DashboardPage() {
  const [dashboard, setDashboard] = useState<MonitoringDashboard | null>(null);
  const [health, setHealth] = useState<HealthStatus | null>(null);
  const [predictions, setPredictions] = useState<RecentPrediction[]>([]);
  const [datasetCount, setDatasetCount] = useState(0);
  const [trainingRunCount, setTrainingRunCount] = useState(0);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    async function loadData() {
      try {
        const [dashData, healthData, predData, datasetsData, runsData] = await Promise.allSettled([
          fetchMonitoringDashboard(),
          fetchHealth(),
          fetchRecentPredictions(5),
          fetchDatasets(),
          fetchTrainingRuns(),
        ]);

        if (dashData.status === 'fulfilled') setDashboard(dashData.value);
        if (healthData.status === 'fulfilled') setHealth(healthData.value);
        if (predData.status === 'fulfilled') setPredictions(predData.value);
        if (datasetsData.status === 'fulfilled') setDatasetCount(datasetsData.value.length);
        if (runsData.status === 'fulfilled') setTrainingRunCount(runsData.value.length);

        if (dashData.status === 'rejected' && healthData.status === 'rejected') {
          setError('Unable to connect to API server');
        }
      } catch {
        setError('Failed to load dashboard data');
      } finally {
        setLoading(false);
      }
    }

    loadData();
  }, []);

  if (error && !dashboard && !health) {
    return (
      <div className="space-y-6">
        <div>
          <h1 className="text-2xl font-bold text-white">Dashboard</h1>
          <p className="text-sm text-slate-400 mt-1">Churn prediction model overview</p>
        </div>
        <div className="card flex flex-col items-center justify-center py-16">
          <AlertCircle className="w-12 h-12 text-slate-600 mb-4" />
          <p className="text-slate-400 font-medium">{error}</p>
          <p className="text-sm text-slate-500 mt-1">Make sure the backend API is running</p>
        </div>
      </div>
    );
  }

  const avgChurnRate =
    dashboard?.churn_rate_trend && dashboard.churn_rate_trend.length > 0
      ? dashboard.churn_rate_trend.reduce((sum, d) => sum + d.churn_rate, 0) /
        dashboard.churn_rate_trend.length
      : null;

  const hasProductionModel = Boolean(health?.production_model);
  const hasPredictions =
    (health?.total_predictions ?? 0) > 0 || predictions.length > 0;
  const showGettingStarted =
    !loading &&
    health != null &&
    !hasProductionModel &&
    !hasPredictions;

  const hasDatasets = datasetCount > 0;
  const hasTrainingRuns = trainingRunCount > 0;

  const steps = [
    { done: hasDatasets, label: 'Upload a dataset', href: '/datasets' },
    { done: hasTrainingRuns, label: 'Train a model', href: '/experiments' },
    { done: hasProductionModel, label: 'Promote to production', href: '/registry' },
    { done: hasPredictions, label: 'Monitor performance', href: '/monitoring' },
  ];

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-white">Dashboard</h1>
        <p className="text-sm text-slate-400 mt-1">Churn prediction model overview</p>
      </div>

      {showGettingStarted && (
        <div className="rounded-xl p-px bg-gradient-to-br from-blue-500/50 via-cyan-500/35 to-violet-500/40 shadow-lg shadow-blue-900/20">
          <div className="rounded-[11px] bg-slate-900 border border-slate-800/80 p-6 sm:p-8">
            <div className="flex flex-col sm:flex-row sm:items-start gap-6">
              <div className="flex-shrink-0 mx-auto sm:mx-0">
                <div className="relative flex h-16 w-16 items-center justify-center rounded-2xl bg-gradient-to-br from-blue-600/30 to-cyan-500/20 ring-1 ring-blue-500/30">
                  <Rocket className="h-8 w-8 text-cyan-400" />
                </div>
              </div>
              <div className="flex-1 min-w-0 text-center sm:text-left">
                <h2 className="text-lg font-semibold text-white">Welcome to Model Ops Lab</h2>
                <p className="text-sm text-slate-400 mt-1 max-w-xl">
                  Follow these steps to go from raw data to monitored production predictions.
                </p>
                <ol className="mt-6 space-y-3 text-left max-w-md mx-auto sm:mx-0">
                  {steps.map((step, i) => (
                    <li key={step.href} className="flex items-start gap-3">
                      {step.done ? (
                        <span className="flex h-5 w-5 shrink-0 items-center justify-center rounded-full bg-emerald-500/15 border border-emerald-500/30 mt-0.5">
                          <Check className="h-3 w-3 text-emerald-400" strokeWidth={3} />
                        </span>
                      ) : (
                        <Circle className="w-5 h-5 text-slate-600 shrink-0 mt-0.5" />
                      )}
                      <span className="text-sm text-slate-300">
                        <span className="text-slate-500 font-mono text-xs mr-2">{i + 1}.</span>
                        <Link
                          href={step.href}
                          className="text-blue-400 hover:text-blue-300 underline-offset-2 hover:underline"
                        >
                          {step.label}
                        </Link>
                      </span>
                    </li>
                  ))}
                </ol>
              </div>
            </div>
          </div>
        </div>
      )}

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        {loading ? (
          <>
            <MetricCardSkeleton />
            <MetricCardSkeleton />
            <MetricCardSkeleton />
            <MetricCardSkeleton />
          </>
        ) : (
          <>
            <MetricCard
              label="Production Model"
              value={health?.production_model || 'N/A'}
              subtitle={health?.production_model_version ? `v${health.production_model_version}` : 'No model loaded'}
              icon={Activity}
              iconColor="text-emerald-400"
            />
            <MetricCard
              label="Total Predictions"
              value={health?.total_predictions?.toLocaleString() || '0'}
              icon={Users}
              iconColor="text-blue-400"
            />
            <MetricCard
              label="Avg Latency (p50)"
              value={dashboard?.latency ? `${dashboard.latency.p50_ms.toFixed(1)}ms` : '—'}
              icon={Clock}
              iconColor="text-cyan-400"
            />
            <MetricCard
              label="Churn Rate"
              value={avgChurnRate != null ? `${(avgChurnRate * 100).toFixed(1)}%` : '—'}
              icon={BarChart3}
              iconColor="text-amber-400"
            />
          </>
        )}
      </div>

      <div className="grid grid-cols-1 gap-6">
        <AreaChartCard
          title="Prediction Volume (Hourly)"
          data={dashboard?.prediction_volume || []}
          dataKey="count"
          xAxisKey="hour"
          color="#3b82f6"
          height={280}
          loading={loading}
        />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <BarChartCard
          title="Feature Drift (PSI)"
          data={(dashboard?.drift_reports || []).map((d) => ({
            feature: d.feature_name,
            psi_value: d.psi_value,
          }))}
          dataKey="psi_value"
          xAxisKey="feature"
          color="#f59e0b"
          height={250}
          loading={loading}
        />

        <div className="card">
          <h3 className="text-sm font-semibold text-slate-300 mb-4">Latest Predictions</h3>
          {loading ? (
            <div className="space-y-3">
              {Array.from({ length: 5 }).map((_, i) => (
                <div key={i} className="skeleton h-10 w-full" />
              ))}
            </div>
          ) : predictions.length === 0 ? (
            <div className="flex items-center justify-center py-12 text-slate-500 text-sm">
              No predictions yet
            </div>
          ) : (
            <div className="overflow-x-auto -mx-6 px-6">
              <table className="w-full text-sm">
                <thead>
                  <tr className="border-b border-slate-800">
                    <th className="text-left text-xs font-semibold text-slate-400 uppercase tracking-wider pb-2">
                      Time
                    </th>
                    <th className="text-left text-xs font-semibold text-slate-400 uppercase tracking-wider pb-2">
                      Prediction
                    </th>
                    <th className="text-left text-xs font-semibold text-slate-400 uppercase tracking-wider pb-2">
                      Probability
                    </th>
                    <th className="text-left text-xs font-semibold text-slate-400 uppercase tracking-wider pb-2">
                      Latency
                    </th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800/50">
                  {predictions.map((pred) => (
                    <tr key={pred.id} className="text-slate-300">
                      <td className="py-2.5 pr-4 whitespace-nowrap text-xs text-slate-400">
                        {pred.created_at ? new Date(pred.created_at).toLocaleTimeString() : '—'}
                      </td>
                      <td className="py-2.5 pr-4">
                        <StatusBadge status={pred.prediction === 1 ? 'failed' : 'completed'} />
                      </td>
                      <td className="py-2.5 pr-4 font-mono text-xs">
                        {pred.probability != null ? `${(pred.probability * 100).toFixed(1)}%` : '—'}
                      </td>
                      <td className="py-2.5 font-mono text-xs text-slate-400">
                        {pred.latency_ms?.toFixed(1)}ms
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
