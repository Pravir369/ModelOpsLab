'use client';

import { useEffect, useState, useCallback } from 'react';
import {
  Box,
  ArrowUpRight,
  Archive,
  RotateCcw,
  AlertCircle,
  X,
  Shield,
} from 'lucide-react';
import * as Dialog from '@radix-ui/react-dialog';
import Link from 'next/link';
import { DataTable, Column } from '@/components/DataTable';
import { StatusBadge } from '@/components/StatusBadge';
import { useToast } from '@/components/ToastProvider';
import {
  fetchRegisteredModels,
  promoteModel,
  rollbackModel,
  type RegisteredModel,
} from '@/lib/api';

type StageFilter = 'all' | 'development' | 'staging' | 'production' | 'archived';

export default function RegistryPage() {
  const [models, setModels] = useState<RegisteredModel[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [activeTab, setActiveTab] = useState<StageFilter>('all');

  const [promoteDialogOpen, setPromoteDialogOpen] = useState(false);
  const [promoteTarget, setPromoteTarget] = useState<RegisteredModel | null>(null);
  const [promoteStage, setPromoteStage] = useState('');
  const [promoteReason, setPromoteReason] = useState('');
  const [promoting, setPromoting] = useState(false);

  const [rollbackConfirmOpen, setRollbackConfirmOpen] = useState(false);
  const [rollbackTarget, setRollbackTarget] = useState<string | null>(null);
  const [rollingBack, setRollingBack] = useState(false);

  const { toast } = useToast();

  const loadModels = useCallback(async () => {
    try {
      const data = await fetchRegisteredModels();
      setModels(data);
      setError(null);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load models');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadModels();
  }, [loadModels]);

  const filteredModels =
    activeTab === 'all' ? models : models.filter((m) => m.stage === activeTab);

  const hasProduction = models.some((m) => m.stage === 'production');

  async function handlePromote() {
    if (!promoteTarget || !promoteStage) return;
    setPromoting(true);
    try {
      await promoteModel(promoteTarget.id, promoteStage, promoteReason || undefined);
      toast('success', 'Model promoted', `${promoteTarget.name} v${promoteTarget.version} promoted to ${promoteStage}`);
      setPromoteDialogOpen(false);
      setPromoteTarget(null);
      setPromoteStage('');
      setPromoteReason('');
      await loadModels();
    } catch (err) {
      const message = err instanceof Error ? err.message : 'Promotion failed';
      toast('error', 'Promotion failed', message);
    } finally {
      setPromoting(false);
    }
  }

  async function handleRollback() {
    if (!rollbackTarget) return;
    setRollingBack(true);
    try {
      await rollbackModel(rollbackTarget);
      toast('success', 'Rollback successful', `Model ${rollbackTarget} rolled back`);
      setRollbackConfirmOpen(false);
      setRollbackTarget(null);
      await loadModels();
    } catch (err) {
      const message = err instanceof Error ? err.message : 'Rollback failed';
      toast('error', 'Rollback failed', message);
    } finally {
      setRollingBack(false);
    }
  }

  function openPromoteDialog(model: RegisteredModel, stage: string, e: React.MouseEvent) {
    e.stopPropagation();
    setPromoteTarget(model);
    setPromoteStage(stage);
    setPromoteDialogOpen(true);
  }

  function handleArchive(model: RegisteredModel, e: React.MouseEvent) {
    e.stopPropagation();
    setPromoteTarget(model);
    setPromoteStage('archived');
    setPromoteReason('');
    setPromoteDialogOpen(true);
  }

  const tabs: { key: StageFilter; label: string; count: number }[] = [
    { key: 'all', label: 'All', count: models.length },
    { key: 'development', label: 'Development', count: models.filter((m) => m.stage === 'development').length },
    { key: 'staging', label: 'Staging', count: models.filter((m) => m.stage === 'staging').length },
    { key: 'production', label: 'Production', count: models.filter((m) => m.stage === 'production').length },
    { key: 'archived', label: 'Archived', count: models.filter((m) => m.stage === 'archived').length },
  ];

  const columns: Column<RegisteredModel>[] = [
    {
      key: 'name',
      label: 'Name',
      sortable: true,
      render: (_, row) => (
        <div className="flex items-center gap-2">
          <Box className="w-4 h-4 text-slate-500" />
          <span className="font-medium text-white">{row.name}</span>
        </div>
      ),
    },
    {
      key: 'version',
      label: 'Version',
      sortable: true,
      render: (val) => <span className="font-mono text-slate-300">v{val as number}</span>,
    },
    {
      key: 'stage',
      label: 'Stage',
      sortable: true,
      render: (val) => <StatusBadge status={val as string} />,
    },
    {
      key: 'metrics_snapshot',
      label: 'ROC-AUC',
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
      key: 'promoted_by',
      label: 'Promoted By',
      render: (val) => <span className="text-slate-400">{(val as string) || '—'}</span>,
    },
    {
      key: 'promoted_at',
      label: 'Promoted At',
      sortable: true,
      render: (val) => (
        <span className="text-slate-400 text-xs">
          {val ? new Date(val as string).toLocaleString() : '—'}
        </span>
      ),
    },
    {
      key: '_actions',
      label: 'Actions',
      render: (_, row) => (
        <div className="flex items-center gap-1" onClick={(e) => e.stopPropagation()}>
          {row.stage !== 'production' && row.stage !== 'archived' && (
            <div className="relative group">
              <button className="px-2 py-1 text-xs bg-blue-600/20 text-blue-400 border border-blue-500/30 rounded-lg hover:bg-blue-600/30 transition-colors flex items-center gap-1">
                <ArrowUpRight className="w-3 h-3" />
                Promote
              </button>
              <div className="absolute right-0 top-full mt-1 bg-slate-800 border border-slate-700 rounded-lg shadow-xl opacity-0 invisible group-hover:opacity-100 group-hover:visible transition-all z-10 min-w-[140px]">
                {row.stage === 'development' && (
                  <button
                    onClick={(e) => openPromoteDialog(row, 'staging', e)}
                    className="w-full text-left px-3 py-2 text-sm text-amber-400 hover:bg-slate-700/50 rounded-t-lg transition-colors"
                  >
                    To Staging
                  </button>
                )}
                <button
                  onClick={(e) => openPromoteDialog(row, 'production', e)}
                  className="w-full text-left px-3 py-2 text-sm text-emerald-400 hover:bg-slate-700/50 rounded-b-lg transition-colors"
                >
                  To Production
                </button>
              </div>
            </div>
          )}
          {row.stage !== 'archived' && (
            <button
              onClick={(e) => handleArchive(row, e)}
              className="px-2 py-1 text-xs text-slate-400 hover:text-red-400 hover:bg-red-600/10 border border-transparent hover:border-red-500/20 rounded-lg transition-colors flex items-center gap-1"
            >
              <Archive className="w-3 h-3" />
              Archive
            </button>
          )}
        </div>
      ),
    },
  ];

  if (error && models.length === 0) {
    return (
      <div className="space-y-6">
        <div>
          <h1 className="text-2xl font-bold text-white">Model Registry</h1>
          <p className="text-sm text-slate-400 mt-1">Manage model lifecycle and deployments</p>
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
          <h1 className="text-2xl font-bold text-white">Model Registry</h1>
          <p className="text-sm text-slate-400 mt-1">Manage model lifecycle and deployments</p>
        </div>
        {hasProduction && (
          <button
            onClick={() => {
              const prodModel = models.find((m) => m.stage === 'production');
              if (prodModel) {
                setRollbackTarget(prodModel.name);
                setRollbackConfirmOpen(true);
              }
            }}
            className="btn-danger"
          >
            <RotateCcw className="w-4 h-4" />
            Rollback Production
          </button>
        )}
      </div>

      {loading ? (
        <DataTable
          columns={columns}
          data={models}
          loading
          rowClassName={(row) =>
            row.stage === 'production' ? 'border-l-2 border-l-emerald-500' : ''
          }
        />
      ) : models.length === 0 ? (
        <div className="card">
          <div className="flex flex-col items-center justify-center py-16 sm:py-20 text-center px-6">
            <div className="relative mb-6">
              <div className="absolute inset-0 bg-gradient-to-br from-violet-500/15 to-blue-500/10 rounded-full blur-2xl scale-150" />
              <div className="relative flex h-20 w-20 items-center justify-center rounded-2xl bg-slate-800/80 border border-slate-700/80">
                <Box className="w-10 h-10 text-violet-400" />
              </div>
            </div>
            <h2 className="text-lg font-semibold text-white">No models registered</h2>
            <p className="mt-2 max-w-md text-sm text-slate-400">
              Complete a training run in Experiments, then register it here.
            </p>
            <Link href="/experiments" className="mt-8 text-sm font-medium text-blue-400 hover:text-blue-300">
              Go to Experiments
            </Link>
          </div>
        </div>
      ) : (
        <>
          <div className="flex items-center gap-1 p-1 bg-slate-900 border border-slate-800 rounded-xl w-fit">
            {tabs.map((tab) => (
              <button
                key={tab.key}
                onClick={() => setActiveTab(tab.key)}
                className={`
                  px-4 py-2 text-sm font-medium rounded-lg transition-colors
                  ${activeTab === tab.key
                    ? 'bg-slate-800 text-white shadow-sm'
                    : 'text-slate-400 hover:text-slate-200'
                  }
                `}
              >
                {tab.label}
                <span className="ml-1.5 text-xs text-slate-500">({tab.count})</span>
              </button>
            ))}
          </div>

          <DataTable
            columns={columns}
            data={filteredModels}
            loading={false}
            emptyMessage="No models in this stage"
            rowClassName={(row) =>
              row.stage === 'production' ? 'border-l-2 border-l-emerald-500' : ''
            }
          />
        </>
      )}

      <Dialog.Root open={promoteDialogOpen} onOpenChange={setPromoteDialogOpen}>
        <Dialog.Portal>
          <Dialog.Overlay className="fixed inset-0 bg-black/60 backdrop-blur-sm z-50" />
          <Dialog.Content className="fixed left-1/2 top-1/2 -translate-x-1/2 -translate-y-1/2 z-50 w-full max-w-md bg-slate-900 border border-slate-800 rounded-xl p-6 shadow-2xl">
            <div className="flex items-center justify-between mb-6">
              <Dialog.Title className="text-lg font-semibold text-white flex items-center gap-2">
                <Shield className="w-5 h-5 text-blue-400" />
                {promoteStage === 'archived' ? 'Archive Model' : `Promote to ${promoteStage}`}
              </Dialog.Title>
              <Dialog.Close className="text-slate-500 hover:text-white transition-colors">
                <X className="w-5 h-5" />
              </Dialog.Close>
            </div>

            {promoteTarget && (
              <div className="space-y-4">
                <div className="bg-slate-800/60 border border-slate-700/50 rounded-lg p-3">
                  <p className="text-sm text-slate-300">
                    <span className="font-semibold text-white">{promoteTarget.name}</span>
                    {' '}v{promoteTarget.version}
                  </p>
                  <p className="text-xs text-slate-500 mt-1">
                    Current stage: <StatusBadge status={promoteTarget.stage} />
                  </p>
                </div>

                <div>
                  <label className="block text-sm font-medium text-slate-300 mb-1.5">
                    Reason {promoteStage !== 'archived' && <span className="text-slate-500">(optional)</span>}
                  </label>
                  <textarea
                    value={promoteReason}
                    onChange={(e) => setPromoteReason(e.target.value)}
                    placeholder="Why are you making this change?"
                    rows={3}
                    className="input-field resize-none"
                  />
                </div>
              </div>
            )}

            <div className="flex justify-end gap-3 mt-6 pt-4 border-t border-slate-800">
              <Dialog.Close asChild>
                <button className="btn-secondary">Cancel</button>
              </Dialog.Close>
              <button
                onClick={handlePromote}
                disabled={promoting}
                className={promoteStage === 'archived' ? 'btn-danger' : 'btn-primary'}
              >
                {promoting
                  ? 'Processing…'
                  : promoteStage === 'archived'
                  ? 'Archive'
                  : 'Promote'}
              </button>
            </div>
          </Dialog.Content>
        </Dialog.Portal>
      </Dialog.Root>

      {rollbackConfirmOpen && (
        <div className="fixed inset-0 bg-black/60 backdrop-blur-sm z-50 flex items-center justify-center p-4">
          <div className="bg-slate-900 border border-slate-800 rounded-xl p-6 shadow-2xl max-w-md w-full">
            <div className="flex items-center gap-2 mb-4">
              <RotateCcw className="w-5 h-5 text-red-400" />
              <h3 className="text-lg font-semibold text-white">Confirm Rollback</h3>
            </div>
            <p className="text-sm text-slate-300 mb-6">
              Are you sure you want to rollback <span className="font-semibold text-white">{rollbackTarget}</span> to
              the previous production version? This will demote the current production model.
            </p>
            <div className="flex justify-end gap-3">
              <button
                onClick={() => {
                  setRollbackConfirmOpen(false);
                  setRollbackTarget(null);
                }}
                className="btn-secondary"
              >
                Cancel
              </button>
              <button
                onClick={handleRollback}
                disabled={rollingBack}
                className="btn-danger"
              >
                {rollingBack ? 'Rolling back…' : 'Confirm Rollback'}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
