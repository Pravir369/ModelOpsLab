'use client';

import Link from 'next/link';
import { useEffect, useState, useRef, useCallback } from 'react';
import {
  Activity,
  Clock,
  AlertTriangle,
  RefreshCw,
  AlertCircle,
  Zap,
  BarChart3,
} from 'lucide-react';
import { MetricCard, MetricCardSkeleton } from '@/components/MetricCard';
import { BarChartCard, LineChartCard } from '@/components/Chart';
import {
  fetchMonitoringDashboard,
  fetchDriftReports,
  fetchHealth,
  type MonitoringDashboard,
  type DriftReport,
  type HealthStatus,
} from '@/lib/api';

export default function MonitoringPage() {
  const [dashboard, setDashboard] = useState<MonitoringDashboard | null>(null);
  const [drift, setDrift] = useState<DriftReport[]>([]);
  const [health, setHealth] = useState<HealthStatus | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [autoRefresh, setAutoRefresh] = useState(false);
  const [lastRefresh, setLastRefresh] = useState<Date | null>(null);
  const intervalRef = useRef<ReturnType<typeof setInterval> | null>(null);

  const loadData = useCallback(async () => {
    try {
      const [dashData, driftData, healthData] = await Promise.allSettled([
        fetchMonitoringDashboard(),
        fetchDriftReports(),
        fetchHealth(),
      ]);

      if (dashData.status === 'fulfilled') setDashboard(dashData.value);
      if (driftData.status === 'fulfilled') setDrift(driftData.value);
      if (healthData.status === 'fulfilled') setHealth(healthData.value);

      if (dashData.status === 'rejected') {
        setError('Unable to connect to API server');
      } else {
        setError(null);
      }

      setLastRefresh(new Date());
    } catch {
      setError('Failed to load monitoring data');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadData();
  }, [loadData]);

  useEffect(() => {
    if (autoRefresh) {
      intervalRef.current = setInterval(loadData, 30000);
    }
    return () => {
      if (intervalRef.current) clearInterval(intervalRef.current);
    };
  }, [autoRefresh, loadData]);

  const latency = dashboard?.latency;
  const hasLatencyData = (latency?.total_requests ?? 0) > 0;
  const hasDriftData = drift.length > 0;
  const showMonitoringEmpty = !loading && !hasLatencyData && !hasDriftData;
  const noProductionModel = health != null && !health.production_model;

  if (error && !dashboard) {
    return (
      <div className="space-y-6">
        <div>
          <h1 className="text-2xl font-bold text-white">Monitoring</h1>
          <p className="text-sm text-slate-400 mt-1">Real-time model performance</p>
        </div>
        <div className="card flex flex-col items-center justify-center py-16">
          <AlertCircle className="w-12 h-12 text-slate-600 mb-4" />
          <p className="text-slate-400 font-medium">{error}</p>
          <p className="text-sm text-slate-500 mt-1">Make sure the backend API is running</p>
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between flex-wrap gap-4">
        <div>
          <h1 className="text-2xl font-bold text-white">Monitoring</h1>
          <p className="text-sm text-slate-400 mt-1">Real-time model performance</p>
        </div>
        <div className="flex items-center gap-3">
          {lastRefresh && (
            <span className="text-xs text-slate-500">
              Last updated: {lastRefresh.toLocaleTimeString()}
            </span>
          )}
          <button
            onClick={() => setAutoRefresh(!autoRefresh)}
            className={`
              inline-flex items-center gap-2 px-3 py-1.5 text-sm rounded-lg border transition-colors
              ${autoRefresh
                ? 'bg-blue-600/20 text-blue-400 border-blue-500/30'
                : 'bg-slate-800 text-slate-400 border-slate-700 hover:text-slate-200'
              }
            `}
          >
            <RefreshCw className={`w-3.5 h-3.5 ${autoRefresh ? 'animate-spin' : ''}`} />
            Auto-refresh {autoRefresh ? 'ON' : 'OFF'}
          </button>
        </div>
      </div>

      {showMonitoringEmpty ? (
        <div className="card">
          <div className="flex flex-col items-center justify-center py-16 sm:py-20 text-center px-6">
            <div className="relative mb-6">
              <div className="absolute inset-0 bg-gradient-to-br from-blue-500/20 to-cyan-500/10 rounded-full blur-2xl scale-150" />
              <div className="relative flex h-20 w-20 items-center justify-center rounded-2xl bg-slate-800/80 border border-slate-700/80">
                <Activity className="w-10 h-10 text-blue-400" />
              </div>
            </div>
            <h2 className="text-lg font-semibold text-white">Waiting for predictions</h2>
            <p className="mt-2 max-w-md text-sm text-slate-400">
              Once you have a production model and start making predictions, monitoring data will appear here.
            </p>
            {noProductionModel && (
              <p className="mt-4 max-w-md text-sm text-slate-500">
                No production model deployed yet.{' '}
                <Link href="/registry" className="font-medium text-blue-400 hover:text-blue-300">
                  Promote a model in the Registry
                </Link>
                .
              </p>
            )}
          </div>
        </div>
      ) : (
        <>
      <div>
        <h2 className="text-sm font-semibold text-slate-400 uppercase tracking-wider mb-3">
          Latency
        </h2>
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4 mb-4">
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
                label="p50 Latency"
                value={latency?.p50_ms != null ? `${latency.p50_ms.toFixed(1)}ms` : '—'}
                icon={Clock}
                iconColor="text-cyan-400"
              />
              <MetricCard
                label="p95 Latency"
                value={latency?.p95_ms != null ? `${latency.p95_ms.toFixed(1)}ms` : '—'}
                icon={Clock}
                iconColor="text-amber-400"
              />
              <MetricCard
                label="p99 Latency"
                value={latency?.p99_ms != null ? `${latency.p99_ms.toFixed(1)}ms` : '—'}
                icon={Zap}
                iconColor="text-red-400"
              />
              <MetricCard
                label="Error Rate"
                value={
                  latency?.error_rate != null
                    ? `${(latency.error_rate * 100).toFixed(2)}%`
                    : '—'
                }
                icon={AlertTriangle}
                iconColor="text-red-400"
              />
            </>
          )}
        </div>
      </div>

      <div>
        <h2 className="text-sm font-semibold text-slate-400 uppercase tracking-wider mb-3">
          Data Drift
        </h2>
        {loading ? (
          <div className="card">
            <div className="space-y-3">
              {Array.from({ length: 5 }).map((_, i) => (
                <div key={i} className="skeleton h-10 w-full" />
              ))}
            </div>
          </div>
        ) : drift.length === 0 ? (
          <div className="card flex flex-col items-center justify-center py-12 text-slate-500">
            <Activity className="w-10 h-10 mb-2 text-slate-600" />
            <p className="text-sm">No drift reports available</p>
          </div>
        ) : (
          <div className="card overflow-hidden p-0">
            <div className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead>
                  <tr className="border-b border-slate-800">
                    <th className="text-left text-xs font-semibold text-slate-400 uppercase tracking-wider px-4 py-3">
                      Feature
                    </th>
                    <th className="text-left text-xs font-semibold text-slate-400 uppercase tracking-wider px-4 py-3">
                      PSI Value
                    </th>
                    <th className="text-left text-xs font-semibold text-slate-400 uppercase tracking-wider px-4 py-3">
                      Status
                    </th>
                    <th className="text-left text-xs font-semibold text-slate-400 uppercase tracking-wider px-4 py-3">
                      PSI Bar
                    </th>
                    <th className="text-left text-xs font-semibold text-slate-400 uppercase tracking-wider px-4 py-3">
                      Ref Mean / Curr Mean
                    </th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800/50">
                  {drift.map((d, i) => (
                    <tr key={i} className={d.drift_detected ? 'bg-red-500/5' : ''}>
                      <td className="px-4 py-3 font-medium text-white">{d.feature_name}</td>
                      <td className="px-4 py-3 font-mono text-sm">
                        <span className={d.drift_detected ? 'text-red-400' : 'text-slate-300'}>
                          {d.psi_value.toFixed(4)}
                        </span>
                      </td>
                      <td className="px-4 py-3">
                        {d.drift_detected ? (
                          <span className="inline-flex items-center gap-1.5 text-xs font-medium text-red-400 bg-red-500/15 px-2.5 py-0.5 rounded-full border border-red-500/25">
                            <AlertTriangle className="w-3 h-3" />
                            Drift Detected
                          </span>
                        ) : (
                          <span className="inline-flex items-center gap-1.5 text-xs font-medium text-emerald-400 bg-emerald-500/15 px-2.5 py-0.5 rounded-full border border-emerald-500/25">
                            Stable
                          </span>
                        )}
                      </td>
                      <td className="px-4 py-3 w-40">
                        <div className="w-full h-2 bg-slate-800 rounded-full overflow-hidden">
                          <div
                            className={`h-full rounded-full transition-all ${
                              d.drift_detected ? 'bg-red-500' : 'bg-emerald-500'
                            }`}
                            style={{ width: `${Math.min(d.psi_value * 500, 100)}%` }}
                          />
                        </div>
                      </td>
                      <td className="px-4 py-3 text-xs text-slate-400 font-mono">
                        {d.reference_mean?.toFixed(2)} / {d.current_mean?.toFixed(2)}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        )}
      </div>
        </>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <BarChartCard
          title="Request Volume (Hourly)"
          data={dashboard?.prediction_volume || []}
          dataKey="count"
          xAxisKey="hour"
          color="#3b82f6"
          height={250}
          loading={loading}
        />

        <LineChartCard
          title="Churn Rate Trend"
          data={dashboard?.churn_rate_trend || []}
          dataKey="churn_rate"
          xAxisKey="hour"
          color="#f59e0b"
          height={250}
          loading={loading}
        />
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
        <MetricCard
          label="Total Requests (Window)"
          value={latency?.total_requests?.toLocaleString() || '—'}
          icon={BarChart3}
          iconColor="text-blue-400"
          loading={loading}
        />
        <MetricCard
          label="Mean Latency"
          value={latency?.mean_ms != null ? `${latency.mean_ms.toFixed(1)}ms` : '—'}
          icon={Activity}
          iconColor="text-amber-400"
          loading={loading}
        />
      </div>
    </div>
  );
}
