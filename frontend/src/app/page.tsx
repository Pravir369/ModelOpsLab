'use client';

import { useEffect, useState } from 'react';
import Link from 'next/link';
import {
  Activity,
  BarChart3,
  Clock,
  Users,
  AlertCircle,
  Sparkles,
  Check,
  Database,
  FlaskConical,
  Box,
  ArrowRight,
  Rocket,
  Terminal,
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

  const showEmptyState = !loading && health && !health.production_model;

  if (showEmptyState) {
    const steps = [
      {
        num: 1,
        title: 'Upload a dataset',
        description: 'Start by uploading a CSV with customer data for churn prediction.',
        icon: Database,
        href: '/datasets',
        btnLabel: 'Go to Datasets',
        color: 'text-blue-400',
        bg: 'bg-blue-500/15 border-blue-500/25',
      },
      {
        num: 2,
        title: 'Train a model',
        description: 'Run an experiment to train a churn prediction model on your data.',
        icon: FlaskConical,
        href: '/experiments',
        btnLabel: 'Go to Experiments',
        color: 'text-cyan-400',
        bg: 'bg-cyan-500/15 border-cyan-500/25',
      },
      {
        num: 3,
        title: 'Promote to production',
        description: 'Register and promote your best model to start serving predictions.',
        icon: Box,
        href: '/registry',
        btnLabel: 'Go to Registry',
        color: 'text-emerald-400',
        bg: 'bg-emerald-500/15 border-emerald-500/25',
      },
    ];

    return (
      <div className="space-y-6">
        <div>
          <h1 className="text-2xl font-bold text-white">Dashboard</h1>
          <p className="text-sm text-slate-400 mt-1">Churn prediction model overview</p>
        </div>

        <div className="card">
          <div className="text-center mb-8">
            <div className="w-16 h-16 bg-gradient-to-br from-blue-500 to-cyan-400 rounded-2xl flex items-center justify-center mx-auto mb-4">
              <Rocket className="w-8 h-8 text-white" />
            </div>
            <h2 className="text-xl font-bold text-white">Welcome to Model Ops Lab</h2>
            <p className="text-sm text-slate-400 mt-1">Get started in 3 steps</p>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mb-8">
            {steps.map((step) => {
              const Icon = step.icon;
              return (
                <div key={step.num} className={`relative p-5 rounded-xl border ${step.bg}`}>
                  <div className="flex items-center gap-3 mb-3">
                    <span className={`flex items-center justify-center w-8 h-8 rounded-lg bg-slate-800 text-sm font-bold ${step.color}`}>
                      {step.num}
                    </span>
                    <Icon className={`w-5 h-5 ${step.color}`} />
                  </div>
                  <h3 className="text-sm font-semibold text-white mb-1">{step.title}</h3>
                  <p className="text-xs text-slate-400 mb-4">{step.description}</p>
                  <Link
                    href={step.href}
                    className="inline-flex items-center gap-1.5 text-xs font-medium text-blue-400 hover:text-blue-300 transition-colors"
                  >
                    {step.btnLabel}
                    <ArrowRight className="w-3 h-3" />
                  </Link>
                </div>
              );
            })}
          </div>

          <div className="bg-slate-800/60 border border-slate-700/50 rounded-lg p-4 flex items-start gap-3">
            <Terminal className="w-5 h-5 text-slate-500 mt-0.5 shrink-0" />
            <div>
              <p className="text-sm text-slate-300">
                Or bootstrap sample data with the seed script:
              </p>
              <code className="text-xs font-mono text-blue-400 mt-1 block">
                python -m seed.seed_data
              </code>
            </div>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-white">Dashboard</h1>
        <p className="text-sm text-slate-400 mt-1">Churn prediction model overview</p>
      </div>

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
