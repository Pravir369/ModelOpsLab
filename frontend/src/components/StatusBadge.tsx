'use client';

type StatusType =
  | 'completed'
  | 'running'
  | 'failed'
  | 'pending'
  | 'production'
  | 'staging'
  | 'development'
  | 'archived';

const statusStyles: Record<StatusType, string> = {
  completed: 'bg-emerald-500/15 text-emerald-400 border-emerald-500/25',
  running: 'bg-blue-500/15 text-blue-400 border-blue-500/25 animate-pulse',
  failed: 'bg-red-500/15 text-red-400 border-red-500/25',
  pending: 'bg-amber-500/15 text-amber-400 border-amber-500/25',
  production: 'bg-emerald-500/15 text-emerald-400 border-emerald-500/25',
  staging: 'bg-amber-500/15 text-amber-400 border-amber-500/25',
  development: 'bg-blue-500/15 text-blue-400 border-blue-500/25',
  archived: 'bg-slate-500/15 text-slate-400 border-slate-500/25',
};

const statusDots: Record<StatusType, string> = {
  completed: 'bg-emerald-400',
  running: 'bg-blue-400 animate-pulse',
  failed: 'bg-red-400',
  pending: 'bg-amber-400',
  production: 'bg-emerald-400',
  staging: 'bg-amber-400',
  development: 'bg-blue-400',
  archived: 'bg-slate-400',
};

interface StatusBadgeProps {
  status: string;
  size?: 'sm' | 'md';
}

export function StatusBadge({ status, size = 'sm' }: StatusBadgeProps) {
  const normalizedStatus = status.toLowerCase() as StatusType;
  const style = statusStyles[normalizedStatus] || statusStyles.archived;
  const dotStyle = statusDots[normalizedStatus] || statusDots.archived;

  return (
    <span
      className={`
        inline-flex items-center gap-1.5 border rounded-full font-medium capitalize
        ${style}
        ${size === 'sm' ? 'px-2.5 py-0.5 text-xs' : 'px-3 py-1 text-sm'}
      `}
    >
      <span className={`w-1.5 h-1.5 rounded-full ${dotStyle}`} />
      {status}
    </span>
  );
}
