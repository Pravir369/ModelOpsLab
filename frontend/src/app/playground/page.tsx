'use client';

import { useState, useEffect } from 'react';
import {
  Sparkles,
  RotateCcw,
  Zap,
  User,
  Wifi,
  CreditCard,
  DollarSign,
  AlertTriangle,
  ShieldCheck,
  UserPlus,
} from 'lucide-react';
import { predict, type PredictionResponse } from '@/lib/api';

interface FormData {
  gender: string;
  senior_citizen: number;
  partner: string;
  dependents: string;
  tenure: number;
  phone_service: string;
  multiple_lines: string;
  internet_service: string;
  online_security: string;
  online_backup: string;
  device_protection: string;
  tech_support: string;
  streaming_tv: string;
  streaming_movies: string;
  contract: string;
  paperless_billing: string;
  payment_method: string;
  monthly_charges: number;
  total_charges: number;
}

const defaultForm: FormData = {
  gender: 'Male',
  senior_citizen: 0,
  partner: 'No',
  dependents: 'No',
  tenure: 12,
  phone_service: 'Yes',
  multiple_lines: 'No',
  internet_service: 'Fiber optic',
  online_security: 'No',
  online_backup: 'No',
  device_protection: 'No',
  tech_support: 'No',
  streaming_tv: 'No',
  streaming_movies: 'No',
  contract: 'Month-to-month',
  paperless_billing: 'Yes',
  payment_method: 'Electronic check',
  monthly_charges: 70,
  total_charges: 840,
};

const quickProfiles: { label: string; description: string; icon: typeof AlertTriangle; iconColor: string; borderColor: string; data: FormData }[] = [
  {
    label: 'High Risk',
    description: 'Month-to-month, fiber optic, no support, high charges',
    icon: AlertTriangle,
    iconColor: 'text-red-400',
    borderColor: 'border-red-500/30 hover:border-red-500/50',
    data: {
      gender: 'Male',
      senior_citizen: 0,
      partner: 'No',
      dependents: 'No',
      tenure: 2,
      phone_service: 'Yes',
      multiple_lines: 'No',
      internet_service: 'Fiber optic',
      online_security: 'No',
      online_backup: 'No',
      device_protection: 'No',
      tech_support: 'No',
      streaming_tv: 'Yes',
      streaming_movies: 'Yes',
      contract: 'Month-to-month',
      paperless_billing: 'Yes',
      payment_method: 'Electronic check',
      monthly_charges: 95,
      total_charges: 190,
    },
  },
  {
    label: 'Loyal Customer',
    description: 'Two year contract, DSL, all add-ons, high tenure',
    icon: ShieldCheck,
    iconColor: 'text-emerald-400',
    borderColor: 'border-emerald-500/30 hover:border-emerald-500/50',
    data: {
      gender: 'Female',
      senior_citizen: 0,
      partner: 'Yes',
      dependents: 'Yes',
      tenure: 65,
      phone_service: 'Yes',
      multiple_lines: 'Yes',
      internet_service: 'DSL',
      online_security: 'Yes',
      online_backup: 'Yes',
      device_protection: 'Yes',
      tech_support: 'Yes',
      streaming_tv: 'Yes',
      streaming_movies: 'Yes',
      contract: 'Two year',
      paperless_billing: 'No',
      payment_method: 'Bank transfer (automatic)',
      monthly_charges: 55,
      total_charges: 3575,
    },
  },
  {
    label: 'New Customer',
    description: 'Month-to-month, basic services, 1 month tenure',
    icon: UserPlus,
    iconColor: 'text-amber-400',
    borderColor: 'border-amber-500/30 hover:border-amber-500/50',
    data: {
      gender: 'Female',
      senior_citizen: 0,
      partner: 'No',
      dependents: 'No',
      tenure: 1,
      phone_service: 'Yes',
      multiple_lines: 'No',
      internet_service: 'DSL',
      online_security: 'No',
      online_backup: 'No',
      device_protection: 'No',
      tech_support: 'No',
      streaming_tv: 'No',
      streaming_movies: 'No',
      contract: 'Month-to-month',
      paperless_billing: 'Yes',
      payment_method: 'Mailed check',
      monthly_charges: 30,
      total_charges: 30,
    },
  },
];

function ProbabilityGauge({ probability }: { probability: number }) {
  const pct = probability * 100;
  const isChurn = probability >= 0.5;
  const angle = probability * 180;

  const r = 80;
  const cx = 100;
  const cy = 95;

  const startX = cx - r;
  const startY = cy;

  const endAngle = (Math.PI * angle) / 180;
  const endX = cx - r * Math.cos(endAngle);
  const endY = cy - r * Math.sin(endAngle);

  const largeArc = angle > 90 ? 1 : 0;

  const trackPath = `M ${startX} ${cy} A ${r} ${r} 0 1 1 ${cx + r} ${cy}`;
  const valuePath = `M ${startX} ${startY} A ${r} ${r} 0 ${largeArc} 1 ${endX} ${endY}`;

  return (
    <div className="flex flex-col items-center">
      <svg viewBox="0 0 200 120" className="w-56 h-32">
        <path
          d={trackPath}
          fill="none"
          stroke="rgb(30 41 59)"
          strokeWidth="14"
          strokeLinecap="round"
        />
        <path
          d={valuePath}
          fill="none"
          stroke={isChurn ? '#ef4444' : '#22c55e'}
          strokeWidth="14"
          strokeLinecap="round"
          className="transition-all duration-700 ease-out"
        />
        <text
          x={cx}
          y={cy - 20}
          textAnchor="middle"
          className="fill-white text-3xl font-bold"
          style={{ fontSize: '28px' }}
        >
          {pct.toFixed(1)}%
        </text>
        <text
          x={cx}
          y={cy}
          textAnchor="middle"
          className={`text-xs font-medium ${isChurn ? 'fill-red-400' : 'fill-emerald-400'}`}
          style={{ fontSize: '11px' }}
        >
          {isChurn ? 'Churn Probability' : 'Retain Probability'}
        </text>
        <text x={startX + 4} y={cy + 16} textAnchor="middle" className="fill-slate-500" style={{ fontSize: '9px' }}>0%</text>
        <text x={cx + r - 4} y={cy + 16} textAnchor="middle" className="fill-slate-500" style={{ fontSize: '9px' }}>100%</text>
      </svg>
    </div>
  );
}

function SelectField({
  label,
  value,
  onChange,
  options,
}: {
  label: string;
  value: string;
  onChange: (v: string) => void;
  options: string[];
}) {
  return (
    <div>
      <label className="block text-xs font-medium text-slate-400 mb-1.5">{label}</label>
      <select
        value={value}
        onChange={(e) => onChange(e.target.value)}
        className="input-field text-sm"
      >
        {options.map((opt) => (
          <option key={opt} value={opt}>{opt}</option>
        ))}
      </select>
    </div>
  );
}

export default function PlaygroundPage() {
  const [form, setForm] = useState<FormData>({ ...defaultForm });
  const [result, setResult] = useState<PredictionResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const hasInternet = form.internet_service !== 'No';

  const internetDependentOptions = hasInternet
    ? ['Yes', 'No']
    : ['No internet service'];

  useEffect(() => {
    if (!hasInternet) {
      setForm((prev) => ({
        ...prev,
        online_security: 'No internet service',
        online_backup: 'No internet service',
        device_protection: 'No internet service',
        tech_support: 'No internet service',
        streaming_tv: 'No internet service',
        streaming_movies: 'No internet service',
      }));
    }
  }, [hasInternet]);

  useEffect(() => {
    setForm((prev) => ({
      ...prev,
      total_charges: Math.round(prev.tenure * prev.monthly_charges * 100) / 100,
    }));
  }, [form.tenure, form.monthly_charges]);

  function update<K extends keyof FormData>(key: K, value: FormData[K]) {
    setForm((prev) => ({ ...prev, [key]: value }));
  }

  async function handlePredict() {
    setLoading(true);
    setError(null);
    setResult(null);
    try {
      const res = await predict(form as unknown as Record<string, unknown>);
      setResult(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Prediction failed');
    } finally {
      setLoading(false);
    }
  }

  function handleReset() {
    setForm({ ...defaultForm });
    setResult(null);
    setError(null);
  }

  function applyProfile(profile: FormData) {
    setForm({ ...profile });
    setResult(null);
    setError(null);
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-white flex items-center gap-2">
          <Sparkles className="w-6 h-6 text-blue-400" />
          Prediction Playground
        </h1>
        <p className="text-sm text-slate-400 mt-1">
          Configure a customer profile and predict churn probability
        </p>
      </div>

      <div className="grid grid-cols-1 xl:grid-cols-3 gap-6">
        {/* Form — takes 2 columns */}
        <div className="xl:col-span-2 space-y-4">
          {/* Customer Info */}
          <div className="card">
            <div className="flex items-center gap-2 mb-4">
              <User className="w-4 h-4 text-blue-400" />
              <h3 className="text-sm font-semibold text-white">Customer Info</h3>
            </div>
            <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
              <SelectField
                label="Gender"
                value={form.gender}
                onChange={(v) => update('gender', v)}
                options={['Male', 'Female']}
              />
              <div>
                <label className="block text-xs font-medium text-slate-400 mb-1.5">Senior Citizen</label>
                <button
                  onClick={() => update('senior_citizen', form.senior_citizen === 1 ? 0 : 1)}
                  className={`
                    w-full px-3 py-2 rounded-lg border text-sm font-medium transition-colors
                    ${form.senior_citizen === 1
                      ? 'bg-blue-600/20 border-blue-500/40 text-blue-300'
                      : 'bg-slate-800 border-slate-700 text-slate-400'
                    }
                  `}
                >
                  {form.senior_citizen === 1 ? 'Yes' : 'No'}
                </button>
              </div>
              <SelectField
                label="Partner"
                value={form.partner}
                onChange={(v) => update('partner', v)}
                options={['Yes', 'No']}
              />
              <SelectField
                label="Dependents"
                value={form.dependents}
                onChange={(v) => update('dependents', v)}
                options={['Yes', 'No']}
              />
            </div>
          </div>

          {/* Services */}
          <div className="card">
            <div className="flex items-center gap-2 mb-4">
              <Wifi className="w-4 h-4 text-cyan-400" />
              <h3 className="text-sm font-semibold text-white">Services</h3>
            </div>
            <div className="grid grid-cols-2 sm:grid-cols-3 gap-4">
              <SelectField
                label="Phone Service"
                value={form.phone_service}
                onChange={(v) => update('phone_service', v)}
                options={['Yes', 'No']}
              />
              <SelectField
                label="Multiple Lines"
                value={form.multiple_lines}
                onChange={(v) => update('multiple_lines', v)}
                options={['Yes', 'No', 'No phone service']}
              />
              <SelectField
                label="Internet Service"
                value={form.internet_service}
                onChange={(v) => update('internet_service', v)}
                options={['DSL', 'Fiber optic', 'No']}
              />
              <SelectField
                label="Online Security"
                value={form.online_security}
                onChange={(v) => update('online_security', v)}
                options={hasInternet ? ['Yes', 'No'] : ['No internet service']}
              />
              <SelectField
                label="Online Backup"
                value={form.online_backup}
                onChange={(v) => update('online_backup', v)}
                options={hasInternet ? ['Yes', 'No'] : ['No internet service']}
              />
              <SelectField
                label="Device Protection"
                value={form.device_protection}
                onChange={(v) => update('device_protection', v)}
                options={hasInternet ? ['Yes', 'No'] : ['No internet service']}
              />
              <SelectField
                label="Tech Support"
                value={form.tech_support}
                onChange={(v) => update('tech_support', v)}
                options={hasInternet ? ['Yes', 'No'] : ['No internet service']}
              />
              <SelectField
                label="Streaming TV"
                value={form.streaming_tv}
                onChange={(v) => update('streaming_tv', v)}
                options={hasInternet ? ['Yes', 'No'] : ['No internet service']}
              />
              <SelectField
                label="Streaming Movies"
                value={form.streaming_movies}
                onChange={(v) => update('streaming_movies', v)}
                options={hasInternet ? ['Yes', 'No'] : ['No internet service']}
              />
            </div>
          </div>

          {/* Account */}
          <div className="card">
            <div className="flex items-center gap-2 mb-4">
              <CreditCard className="w-4 h-4 text-amber-400" />
              <h3 className="text-sm font-semibold text-white">Account</h3>
            </div>
            <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
              <SelectField
                label="Contract"
                value={form.contract}
                onChange={(v) => update('contract', v)}
                options={['Month-to-month', 'One year', 'Two year']}
              />
              <SelectField
                label="Paperless Billing"
                value={form.paperless_billing}
                onChange={(v) => update('paperless_billing', v)}
                options={['Yes', 'No']}
              />
              <SelectField
                label="Payment Method"
                value={form.payment_method}
                onChange={(v) => update('payment_method', v)}
                options={[
                  'Electronic check',
                  'Mailed check',
                  'Bank transfer (automatic)',
                  'Credit card (automatic)',
                ]}
              />
            </div>
          </div>

          {/* Charges */}
          <div className="card">
            <div className="flex items-center gap-2 mb-4">
              <DollarSign className="w-4 h-4 text-emerald-400" />
              <h3 className="text-sm font-semibold text-white">Charges</h3>
            </div>
            <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
              <div>
                <label className="block text-xs font-medium text-slate-400 mb-1.5">
                  Tenure (months)
                </label>
                <div className="space-y-2">
                  <input
                    type="range"
                    min={1}
                    max={72}
                    value={form.tenure}
                    onChange={(e) => update('tenure', parseInt(e.target.value))}
                    className="w-full accent-blue-500 h-2 bg-slate-800 rounded-lg cursor-pointer"
                  />
                  <div className="flex justify-between text-xs text-slate-500">
                    <span>1</span>
                    <span className="text-sm font-mono font-medium text-blue-400">{form.tenure}</span>
                    <span>72</span>
                  </div>
                </div>
              </div>
              <div>
                <label className="block text-xs font-medium text-slate-400 mb-1.5">
                  Monthly Charges ($)
                </label>
                <input
                  type="number"
                  min={0}
                  step={0.01}
                  value={form.monthly_charges}
                  onChange={(e) => update('monthly_charges', parseFloat(e.target.value) || 0)}
                  className="input-field text-sm font-mono"
                />
              </div>
              <div>
                <label className="block text-xs font-medium text-slate-400 mb-1.5">
                  Total Charges ($)
                  <span className="text-slate-600 ml-1">auto</span>
                </label>
                <input
                  type="number"
                  min={0}
                  step={0.01}
                  value={form.total_charges}
                  onChange={(e) => update('total_charges', parseFloat(e.target.value) || 0)}
                  className="input-field text-sm font-mono"
                />
              </div>
            </div>
          </div>

          {/* Action buttons */}
          <div className="flex items-center gap-3">
            <button onClick={handlePredict} disabled={loading} className="btn-primary">
              <Zap className="w-4 h-4" />
              {loading ? 'Predicting…' : 'Predict Churn'}
            </button>
            <button onClick={handleReset} className="btn-secondary">
              <RotateCcw className="w-4 h-4" />
              Reset
            </button>
          </div>
        </div>

        {/* Result Panel */}
        <div className="xl:col-span-1">
          <div className="card sticky top-8 min-h-[340px] flex flex-col">
            <h3 className="text-sm font-semibold text-slate-300 mb-4">Prediction Result</h3>

            {!result && !loading && !error && (
              <div className="flex-1 flex flex-col items-center justify-center text-center py-8">
                <div className="w-16 h-16 rounded-full bg-slate-800/80 flex items-center justify-center mb-4">
                  <Sparkles className="w-7 h-7 text-slate-600" />
                </div>
                <p className="text-sm text-slate-500 max-w-[200px]">
                  Configure customer profile and click Predict
                </p>
              </div>
            )}

            {loading && (
              <div className="flex-1 flex flex-col items-center justify-center gap-4 py-8">
                <div className="w-56 h-32 skeleton rounded-xl" />
                <div className="skeleton h-6 w-40 rounded-lg" />
                <div className="skeleton h-4 w-32 rounded-lg" />
                <div className="skeleton h-4 w-28 rounded-lg" />
              </div>
            )}

            {error && (
              <div className="flex-1 flex flex-col items-center justify-center text-center py-8">
                <div className="w-12 h-12 rounded-full bg-red-500/10 flex items-center justify-center mb-3">
                  <AlertTriangle className="w-6 h-6 text-red-400" />
                </div>
                <p className="text-sm text-red-400 font-medium">Prediction Failed</p>
                <p className="text-xs text-slate-500 mt-1 max-w-[240px]">{error}</p>
                <button onClick={handlePredict} className="btn-primary mt-4 text-sm">
                  <RotateCcw className="w-3.5 h-3.5" />
                  Retry
                </button>
              </div>
            )}

            {result && !loading && (
              <div className="flex-1 flex flex-col items-center pt-2">
                <ProbabilityGauge probability={result.churn_probability} />

                <div className="mt-3 text-center">
                  <span
                    className={`
                      inline-flex items-center gap-1.5 px-4 py-1.5 rounded-full text-sm font-semibold border
                      ${result.churn_probability >= 0.5
                        ? 'bg-red-500/15 text-red-400 border-red-500/25'
                        : 'bg-emerald-500/15 text-emerald-400 border-emerald-500/25'
                      }
                    `}
                  >
                    <span className={`w-2 h-2 rounded-full ${result.churn_probability >= 0.5 ? 'bg-red-400' : 'bg-emerald-400'}`} />
                    {result.churn_probability >= 0.5 ? 'Likely to Churn' : 'Likely to Stay'}
                  </span>
                </div>

                <div className="mt-5 w-full space-y-2">
                  <div className="flex justify-between items-center px-3 py-2 bg-slate-800/60 border border-slate-700/50 rounded-lg">
                    <span className="text-xs text-slate-400">Model</span>
                    <span className="text-xs font-mono text-white">{result.model_name} v{result.model_version}</span>
                  </div>
                  <div className="flex justify-between items-center px-3 py-2 bg-slate-800/60 border border-slate-700/50 rounded-lg">
                    <span className="text-xs text-slate-400">Latency</span>
                    <span className="text-xs font-mono text-white">{result.latency_ms.toFixed(1)}ms</span>
                  </div>
                  <div className="flex justify-between items-center px-3 py-2 bg-slate-800/60 border border-slate-700/50 rounded-lg">
                    <span className="text-xs text-slate-400">Raw Prediction</span>
                    <span className="text-xs font-mono text-white">{result.prediction}</span>
                  </div>
                </div>

                <div className="mt-4 flex gap-2 w-full">
                  <button onClick={handlePredict} disabled={loading} className="btn-primary flex-1 text-sm justify-center">
                    <Zap className="w-3.5 h-3.5" />
                    Predict Again
                  </button>
                  <button onClick={handleReset} className="btn-secondary text-sm">
                    <RotateCcw className="w-3.5 h-3.5" />
                    Reset
                  </button>
                </div>
              </div>
            )}
          </div>
        </div>
      </div>

      {/* Quick Profiles */}
      <div>
        <h3 className="text-sm font-semibold text-slate-400 mb-3">Quick Profiles</h3>
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
          {quickProfiles.map((profile) => {
            const Icon = profile.icon;
            return (
              <button
                key={profile.label}
                onClick={() => applyProfile(profile.data)}
                className={`
                  card text-left transition-colors cursor-pointer group
                  border ${profile.borderColor}
                `}
              >
                <div className="flex items-center gap-2 mb-1.5">
                  <Icon className={`w-4 h-4 ${profile.iconColor}`} />
                  <span className="text-sm font-semibold text-white">{profile.label}</span>
                </div>
                <p className="text-xs text-slate-500 group-hover:text-slate-400 transition-colors">
                  {profile.description}
                </p>
              </button>
            );
          })}
        </div>
      </div>
    </div>
  );
}
