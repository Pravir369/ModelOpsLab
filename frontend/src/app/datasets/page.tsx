'use client';

import { useEffect, useState, useRef } from 'react';
import Link from 'next/link';
import {
  Upload,
  Database,
  ChevronDown,
  ChevronRight,
  FileSpreadsheet,
  AlertCircle,
  FlaskConical,
} from 'lucide-react';
import { DataTable, Column } from '@/components/DataTable';
import { useToast } from '@/components/ToastProvider';
import {
  fetchDatasets,
  loadSampleTelcoDataset,
  uploadDataset,
  type DatasetVersion,
} from '@/lib/api';

export default function DatasetsPage() {
  const [datasets, setDatasets] = useState<DatasetVersion[]>([]);
  const [loading, setLoading] = useState(true);
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [expandedId, setExpandedId] = useState<string | null>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);
  const { toast } = useToast();

  async function loadDatasets() {
    try {
      const data = await fetchDatasets();
      setDatasets(data);
      setError(null);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load datasets');
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadDatasets();
  }, []);

  async function handleLoadSample() {
    setUploading(true);
    try {
      await loadSampleTelcoDataset();
      toast('success', 'Sample loaded', 'Telco Customer Churn dataset registered');
      await loadDatasets();
    } catch (err) {
      const message = err instanceof Error ? err.message : 'Failed to load sample';
      toast('error', 'Sample load failed', message);
    } finally {
      setUploading(false);
    }
  }

  async function handleUpload(e: React.ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0];
    if (!file) return;

    setUploading(true);
    try {
      await uploadDataset(file);
      toast('success', 'Dataset uploaded', `${file.name} uploaded successfully`);
      await loadDatasets();
    } catch (err) {
      const message = err instanceof Error ? err.message : 'Upload failed';
      toast('error', 'Upload failed', message);
    } finally {
      setUploading(false);
      if (fileInputRef.current) fileInputRef.current.value = '';
    }
  }

  const columns: Column<DatasetVersion>[] = [
    {
      key: 'name',
      label: 'Name',
      sortable: true,
      render: (_, row) => (
        <div className="flex items-center gap-2">
          <FileSpreadsheet className="w-4 h-4 text-slate-500" />
          <span className="font-medium text-white">{row.name}</span>
        </div>
      ),
    },
    { key: 'version', label: 'Version', sortable: true },
    {
      key: 'row_count',
      label: 'Rows',
      sortable: true,
      render: (val) => (val as number)?.toLocaleString() || '—',
    },
    {
      key: 'column_count',
      label: 'Columns',
      sortable: true,
    },
    {
      key: 'file_hash',
      label: 'Hash',
      render: (val) => (
        <span className="font-mono text-xs text-slate-500">
          {(val as string)?.slice(0, 12)}…
        </span>
      ),
    },
    {
      key: 'created_at',
      label: 'Created',
      sortable: true,
      render: (val) => (
        <span className="text-slate-400">
          {val ? new Date(val as string).toLocaleDateString() : '—'}
        </span>
      ),
    },
    {
      key: '_expand',
      label: '',
      render: (_, row) => (
        <span className="text-slate-500">
          {expandedId === row.id ? (
            <ChevronDown className="w-4 h-4" />
          ) : (
            <ChevronRight className="w-4 h-4" />
          )}
        </span>
      ),
    },
  ];

  const expandedDataset = datasets.find((d) => d.id === expandedId);

  if (error && datasets.length === 0) {
    return (
      <div className="space-y-6">
        <div className="flex items-center justify-between">
          <div>
            <h1 className="text-2xl font-bold text-white">Datasets</h1>
            <p className="text-sm text-slate-400 mt-1">Upload and manage training datasets</p>
          </div>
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
          <h1 className="text-2xl font-bold text-white">Datasets</h1>
          <p className="text-sm text-slate-400 mt-1">Upload and manage training datasets</p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <input
            ref={fileInputRef}
            type="file"
            accept=".csv"
            className="hidden"
            onChange={handleUpload}
          />
          <button
            type="button"
            onClick={handleLoadSample}
            disabled={uploading}
            className="btn-secondary"
          >
            <FileSpreadsheet className="w-4 h-4" />
            {uploading ? 'Working…' : 'Load sample (Telco)'}
          </button>
          <button
            type="button"
            onClick={() => fileInputRef.current?.click()}
            disabled={uploading}
            className="btn-primary"
          >
            <Upload className="w-4 h-4" />
            {uploading ? 'Uploading…' : 'Upload Dataset'}
          </button>
        </div>
      </div>

      {loading ? (
        <DataTable
          columns={columns}
          data={datasets}
          loading={loading}
          onRowClick={(row) => setExpandedId(expandedId === row.id ? null : row.id)}
        />
      ) : datasets.length === 0 ? (
        <div className="card flex flex-col items-center justify-center py-20 px-6 text-center">
          <div className="relative mb-6">
            <div className="absolute inset-0 bg-gradient-to-br from-blue-500/20 to-cyan-400/10 rounded-full blur-2xl scale-150" />
            <div className="relative flex h-24 w-24 items-center justify-center rounded-2xl bg-slate-800/80 border border-slate-700/80">
              <Upload className="w-12 h-12 text-blue-400" />
            </div>
          </div>
          <h2 className="text-lg font-semibold text-white">Upload your first dataset</h2>
          <p className="text-sm text-slate-400 mt-2 max-w-md">
            Upload your own CSV or load the bundled IBM Telco Customer Churn sample, then train and promote a model
            before using the playground.
          </p>
          <div className="flex flex-wrap items-center justify-center gap-3 mt-8">
            <button
              type="button"
              onClick={handleLoadSample}
              disabled={uploading}
              className="btn-secondary"
            >
              <FileSpreadsheet className="w-4 h-4" />
              {uploading ? 'Working…' : 'Load sample (Telco)'}
            </button>
            <button
              type="button"
              onClick={() => fileInputRef.current?.click()}
              disabled={uploading}
              className="btn-primary"
            >
              <Upload className="w-4 h-4" />
              {uploading ? 'Uploading…' : 'Upload CSV'}
            </button>
          </div>
          <p className="text-xs text-slate-500 mt-4">Supported format: CSV with headers</p>
        </div>
      ) : (
        <DataTable
          columns={columns}
          data={datasets}
          loading={false}
          onRowClick={(row) => setExpandedId(expandedId === row.id ? null : row.id)}
        />
      )}

      {expandedDataset && (
        <div className="card space-y-6 animate-in slide-in-from-top-2 duration-200">
          <div className="flex items-center justify-between flex-wrap gap-3">
            <div className="flex items-center gap-2 text-white">
              <Database className="w-5 h-5 text-blue-400" />
              <h3 className="font-semibold">
                {expandedDataset.name} — v{expandedDataset.version} Details
              </h3>
            </div>
            <Link
              href={`/experiments?dataset=${expandedDataset.id}`}
              className="btn-success text-sm"
            >
              <FlaskConical className="w-4 h-4" />
              Train on this dataset &rarr;
            </Link>
          </div>

          {expandedDataset.schema_info && Object.keys(expandedDataset.schema_info).length > 0 && (
            <div>
              <h4 className="text-sm font-semibold text-slate-400 mb-3">Schema</h4>
              <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-4 gap-2">
                {Object.entries(expandedDataset.schema_info).map(([col, dtype]) => (
                  <div
                    key={col}
                    className="px-3 py-2 bg-slate-800/60 border border-slate-700/50 rounded-lg"
                  >
                    <span className="text-sm text-white font-medium">{col}</span>
                    <span className="text-xs text-slate-500 ml-2">{dtype}</span>
                  </div>
                ))}
              </div>
            </div>
          )}

          {expandedDataset.column_stats && Object.keys(expandedDataset.column_stats).length > 0 && (
            <div>
              <h4 className="text-sm font-semibold text-slate-400 mb-3">Column Statistics</h4>
              <div className="overflow-x-auto">
                <table className="w-full text-sm">
                  <thead>
                    <tr className="border-b border-slate-800">
                      <th className="text-left text-xs font-semibold text-slate-400 uppercase tracking-wider pb-2 pr-4">Column</th>
                      <th className="text-left text-xs font-semibold text-slate-400 uppercase tracking-wider pb-2 pr-4">Info</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-800/50">
                    {Object.entries(expandedDataset.column_stats).map(([col, stats]) => {
                      const s = stats as Record<string, unknown>;
                      const isNumeric = 'mean' in s;
                      return (
                        <tr key={col}>
                          <td className="py-2 pr-4 font-medium text-white">{col}</td>
                          <td className="py-2 font-mono text-xs text-slate-300">
                            {isNumeric ? (
                              <span>
                                mean={typeof s.mean === 'number' ? s.mean.toFixed(3) : '—'}{' '}
                                std={typeof s.std === 'number' ? s.std.toFixed(3) : '—'}{' '}
                                min={typeof s.min === 'number' ? s.min.toFixed(3) : '—'}{' '}
                                max={typeof s.max === 'number' ? s.max.toFixed(3) : '—'}{' '}
                                nulls={s.nulls != null ? String(s.nulls) : '—'}
                              </span>
                            ) : (
                              <span>
                                unique={s.unique_count != null ? String(s.unique_count) : '—'}
                              </span>
                            )}
                          </td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
