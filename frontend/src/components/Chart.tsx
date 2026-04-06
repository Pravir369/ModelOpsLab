'use client';

import {
  AreaChart,
  Area,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  LineChart,
  Line,
} from 'recharts';

interface ChartCardProps {
  title: string;
  data: Record<string, unknown>[];
  dataKey: string;
  xAxisKey: string;
  color?: string;
  height?: number;
  loading?: boolean;
}

const chartTheme = {
  backgroundColor: 'transparent',
  gridColor: '#1e293b',
  textColor: '#64748b',
  tooltipBg: '#0f172a',
  tooltipBorder: '#334155',
};

function CustomTooltip({ active, payload, label }: {
  active?: boolean;
  payload?: Array<{ value: number; name: string; color: string }>;
  label?: string;
}) {
  if (!active || !payload?.length) return null;

  return (
    <div className="bg-slate-900 border border-slate-700 rounded-lg px-3 py-2 shadow-xl">
      <p className="text-xs text-slate-400 mb-1">{label}</p>
      {payload.map((entry, i) => (
        <p key={i} className="text-sm font-semibold" style={{ color: entry.color }}>
          {entry.name}: {typeof entry.value === 'number' ? entry.value.toLocaleString() : entry.value}
        </p>
      ))}
    </div>
  );
}

function ChartSkeleton({ height }: { height: number }) {
  return (
    <div className="card">
      <div className="skeleton h-5 w-36 mb-4" />
      <div className="skeleton w-full" style={{ height }} />
    </div>
  );
}

export function AreaChartCard({
  title,
  data,
  dataKey,
  xAxisKey,
  color = '#3b82f6',
  height = 300,
  loading = false,
}: ChartCardProps) {
  if (loading) return <ChartSkeleton height={height} />;

  return (
    <div className="card">
      <h3 className="text-sm font-semibold text-slate-300 mb-4">{title}</h3>
      {data.length === 0 ? (
        <div className="flex items-center justify-center text-slate-600 text-sm" style={{ height }}>
          No data available
        </div>
      ) : (
        <ResponsiveContainer width="100%" height={height}>
          <AreaChart data={data} margin={{ top: 5, right: 5, left: -20, bottom: 5 }}>
            <defs>
              <linearGradient id={`gradient-${dataKey}`} x1="0" y1="0" x2="0" y2="1">
                <stop offset="0%" stopColor={color} stopOpacity={0.3} />
                <stop offset="100%" stopColor={color} stopOpacity={0} />
              </linearGradient>
            </defs>
            <CartesianGrid strokeDasharray="3 3" stroke={chartTheme.gridColor} />
            <XAxis
              dataKey={xAxisKey}
              tick={{ fontSize: 11, fill: chartTheme.textColor }}
              tickLine={false}
              axisLine={{ stroke: chartTheme.gridColor }}
            />
            <YAxis
              tick={{ fontSize: 11, fill: chartTheme.textColor }}
              tickLine={false}
              axisLine={false}
            />
            <Tooltip content={<CustomTooltip />} />
            <Area
              type="monotone"
              dataKey={dataKey}
              stroke={color}
              strokeWidth={2}
              fill={`url(#gradient-${dataKey})`}
            />
          </AreaChart>
        </ResponsiveContainer>
      )}
    </div>
  );
}

export function BarChartCard({
  title,
  data,
  dataKey,
  xAxisKey,
  color = '#3b82f6',
  height = 300,
  loading = false,
}: ChartCardProps) {
  if (loading) return <ChartSkeleton height={height} />;

  return (
    <div className="card">
      <h3 className="text-sm font-semibold text-slate-300 mb-4">{title}</h3>
      {data.length === 0 ? (
        <div className="flex items-center justify-center text-slate-600 text-sm" style={{ height }}>
          No data available
        </div>
      ) : (
        <ResponsiveContainer width="100%" height={height}>
          <BarChart data={data} margin={{ top: 5, right: 5, left: -20, bottom: 5 }}>
            <CartesianGrid strokeDasharray="3 3" stroke={chartTheme.gridColor} />
            <XAxis
              dataKey={xAxisKey}
              tick={{ fontSize: 11, fill: chartTheme.textColor }}
              tickLine={false}
              axisLine={{ stroke: chartTheme.gridColor }}
            />
            <YAxis
              tick={{ fontSize: 11, fill: chartTheme.textColor }}
              tickLine={false}
              axisLine={false}
            />
            <Tooltip content={<CustomTooltip />} />
            <Bar dataKey={dataKey} fill={color} radius={[4, 4, 0, 0]} />
          </BarChart>
        </ResponsiveContainer>
      )}
    </div>
  );
}

export function LineChartCard({
  title,
  data,
  dataKey,
  xAxisKey,
  color = '#3b82f6',
  height = 300,
  loading = false,
}: ChartCardProps) {
  if (loading) return <ChartSkeleton height={height} />;

  return (
    <div className="card">
      <h3 className="text-sm font-semibold text-slate-300 mb-4">{title}</h3>
      {data.length === 0 ? (
        <div className="flex items-center justify-center text-slate-600 text-sm" style={{ height }}>
          No data available
        </div>
      ) : (
        <ResponsiveContainer width="100%" height={height}>
          <LineChart data={data} margin={{ top: 5, right: 5, left: -20, bottom: 5 }}>
            <CartesianGrid strokeDasharray="3 3" stroke={chartTheme.gridColor} />
            <XAxis
              dataKey={xAxisKey}
              tick={{ fontSize: 11, fill: chartTheme.textColor }}
              tickLine={false}
              axisLine={{ stroke: chartTheme.gridColor }}
            />
            <YAxis
              tick={{ fontSize: 11, fill: chartTheme.textColor }}
              tickLine={false}
              axisLine={false}
            />
            <Tooltip content={<CustomTooltip />} />
            <Line
              type="monotone"
              dataKey={dataKey}
              stroke={color}
              strokeWidth={2}
              dot={false}
            />
          </LineChart>
        </ResponsiveContainer>
      )}
    </div>
  );
}
