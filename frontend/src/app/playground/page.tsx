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
  Clock,
  Box,
  ChevronDown,
} from 'lucide-react';
import { predict, type PredictionResponse } from '@/lib/api';

interface FormState {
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

const defaultForm: FormState = {
  gender: 'Female',
  senior_citizen: 0,
  partner: 'Yes',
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
  monthly_charges: 70.0,
  total_charges: 840.0,
};

const quickProfiles: { label: string; description: string; color: string; form: FormState }[] = [
  {
    label: 'High Risk',
    description: 'Month-to-month, fiber optic, no support, high charges',
    color: 'from-red-500/20 to-orange-500/20 border-red-500/30 hover:border-red-500/50',
    form: {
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
      monthly_charges: 95.0,
      total_charges: 190.0,
    },
  },
  {
    label: 'Loyal Customer',
    description: 'Two-year contract, DSL, all add-ons, low charges',
    color: 'from-emerald-500/20 to-green-500/20 border-emerald-500/30 hover:border-emerald-500/50',
    form: {
      gender: 'Female',
      senior_citizen: 0,
      partner: 'Yes',
      dependents: 'Yes',
      tenure: 60,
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
      monthly_charges: 55.0,
      total_charges: 3300.0,
    },
  },
  {
    label: 'New Customer',
    description: 'Month-to-month, basic services, just started',
    color: 'from-blue-500/20 to-cyan-500/20 border-blue-500/30 hover:border-blue-500/50',
    form: {
      gender: 'Male',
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
      monthly_charges: 29.85,
      total_charges: 29.85,
    },
  },
  {
    label: 'Senior Premium',
    description: 'Senior citizen, one-year contract, full services',
    color: 'from-violet-500/20 to-purple-500/20 border-violet-500/30 hover:border-violet-500/50',
    form: {
      gender: 'Female',
      senior_citizen: 1,
      partner: 'Yes',
      dependents: 'No',
      tenure: 36,
      phone_service: 'Yes',
      multiple_lines: 'Yes',
      internet_service: 'Fiber optic',
      online_security: 'Yes',
      online_backup: 'Yes',
      device_protection: 'Yes',
      tech_support: 'Yes',
      streaming_tv: 'Yes',
      streaming_movies: 'Yes',
      contract: 'One year',
      paperless_billing: 'Yes',
      payment_method: 'Credit card (automatic)',
      monthly_charges: 105.0,
      total_charges: 3780.0,
    },
  },
];

function ProbabilityGauge({ probability }: { probability: number }) {
  const pct = probability * 100;
  const angle = probability * 180;
  const isChurn = probability >= 0.5;
  const gaugeColor = isChurn ? '#ef4444' : '#22c55e';
  const bgColor = isChurn ? 'rgba(239, 68, 68, 0.1)' : 'rgba(34, 197, 94, 0.1)';

  const r = 80;
  const cx = 100;
  const cy = 95;
  const circumference = Math.PI * r;
  const offset = circumference - (probability * circumference);

  const needleAngle = -180 + angle;
  const needleLength = 65;
  const needleX = cx + needleLength * Math.cos((needleAngle * Math.PI) / 180);
  const needleY = cy + needleLength * Math.sin((needleAngle * Math.PI) / 180);

  return (
    <div className="flex flex-col items-center">
      <svg viewBox="0 0 200 120" className="w-full max-w-[280px]">
        <defs>
          <linearGradient id="gaugeGrad" x1="0%" y1="0%" x2="100%" y2="0%">
            <stop offset="0%" stopColor="#22c55e" />
            <stop offset="50%" stopColor="#eab308" />
            <stop offset="100%" stopColor="#ef4444" />
          </linearGradient>
        </defs>

        <path
          d={`M ${cx - r} ${cy} A ${r} ${r} 0 0 1 ${cx + r} ${cy}`}
          fill="none"
          stroke="rgba(148, 163, 184, 0.1)"
          strokeWidth="14"
          strokeLinecap="round"
        />

        <path
          d={`M ${cx - r} ${cy} A ${r} ${r} 0 0 1 ${cx + r} ${cy}`}
          fill="none"
          stroke="url(#gaugeGrad)"
          strokeWidth="14"
          strokeLinecap="round"
          strokeDasharray={circumference}
          strokeDashoffset={offset}
          className="transition-all duration-1000 ease-out"
        />

        <line
          x1={cx}
          y1={cy}
          x2={needleX}
          y2={needleY}
          stroke={gaugeColor}
          strokeWidth="2.5"
          strokeLinecap="round"
          className="transition-all duration-1000 ease-out"
        />
        <circle cx={cx} cy={cy} r="5" fill={gaugeColor} className="transition-all duration-1000" />

        <text x="22" y="112" className="fill-slate-500" fontSize="10" textAnchor="middle">0%</text>
        <text x="100" y="22" className="fill-slate-500" fontSize="10" textAnchor="middle">50%</text>
        <text x="178" y="112" className="fill-slate-500" fontSize="10" textAnchor="middle">100%</text>
      </svg>

      <div
        className="mt-2 text-5xl font-bold tracking-tight transition-colors duration-500"
        style={{ color: gaugeColor }}
      >
        {pct.toFixed(1)}%
      </div>

      <div
        className="mt-2 px-4 py-1.5 rounded-full text-sm font-semibold border transition-all duration-500"
        style={{
          color: gaugeColor,
          backgroundColor: bgColor,
          borderColor: gaugeColor + '40',
        }}
      >
        {isChurn ? 'Likely to Churn' : 'Likely to Stay'}
      </div>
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
      <div className="relative">
        <select
          value={value}
          onChange={(e) => onChange(e.target.value)}
          className="input-field text-sm appearance-none pr-8"
        >
          {options.map((opt) => (
            <option key={opt} value={opt}>{opt}</option>
          ))}
        </select>
        <ChevronDown className="absolute right-2.5 top-1/2 -translate-y-1/2 w-3.5 h-3.5 text-slate-500 pointer-events-none" />
      </div>
    </div>
  );
}

export default function PlaygroundPage() {
  const [form, setForm] = useState<FormState>({ ...defaultForm });
  const [result, setResult] = useState<PredictionResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [hasSubmitted, setHasSubmitted] = useState(false);

  const internetDepOptions =
    form.internet_service === 'No'
      ? ['No internet service']
      : ['No', 'Yes'];

  const multipleLineOptions =
    form.phone_service === 'No'
      ? ['No phone service']
      : ['No', 'Yes'];

  useEffect(() => {
    if (form.internet_service === 'No') {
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
  }, [form.internet_service]);

  useEffect(() => {
    if (form.phone_service === 'No') {
      setForm((prev) => ({ ...prev, multiple_lines: 'No phone service' }));
    }
  }, [form.phone_service]);

  function updateForm<K extends keyof FormState>(key: K, value: FormState[K]) {
    setForm((prev) => ({ ...prev, [key]: value }));
  }

  function suggestTotalCharges() {
    updateForm('total_charges', parseFloat((form.tenure * form.monthly_charges).toFixed(2)));
  }

  async function handlePredict() {
    setLoading(true);
    setError(null);
    setHasSubmitted(true);
    try {
      const res = await predict(form as unknown as Record<string, unknown>);
      setResult(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Prediction failed');
      setResult(null);
    } finally {
      setLoading(false);
    }
  }

  function handleReset() {
    setForm({ ...defaultForm });
    setResult(null);
    setError(null);
    setHasSubmitted(false);
  }

  function loadProfile(profile: FormState) {
    setForm({ ...profile });
    setResult(null);
    setError(null);
    setHasSubmitted(false);
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-white flex items-center gap-2">
          <Sparkles className="w-6 h-6 text-blue-400" />
          Prediction Playground
        </h1>
        <p className="text-sm text-slate-400 mt-1">
          Configure a customer profile and get real-time churn predictions
        </p>
      </div>

      <div className="grid grid-cols-1 xl:grid-cols-3 gap-6">
        {/* LEFT: Form */}
        <div className="xl:col-span-2 space-y-4">
          {/* Customer Info */}
          <div className="card">
            <div className="flex items-center gap-2 mb-4">
              <User className="w-4 h-4 text-blue-400" />
              <h3 className="text-sm font-semibold text-slate-300">Customer Info</h3>
            </div>
            <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
              <SelectField
                label="Gender"
                value={form.gender}
                onChange={(v) => updateForm('gender', v)}
                options={['Female', 'Male']}
              />
              <div>
                <label className="block text-xs font-medium text-slate-400 mb-1.5">Senior Citizen</label>
                <button
                  type="button"
                  onClick={() => updateForm('senior_citizen', form.senior_citizen ? 0 : 1)}
                  className={`
                    w-full h-[38px] rounded-lg border text-sm font-medium transition-all
                    ${form.senior_citizen
                      ? 'bg-blue-600/20 border-blue-500/40 text-blue-400'
                      : 'bg-slate-800 border-slate-700 text-slate-400'}
                  `}
                >
                  {form.senior_citizen ? 'Yes' : 'No'}
                </button>
              </div>
              <SelectField
                label="Partner"
                value={form.partner}
                onChange={(v) => updateForm('partner', v)}
                options={['Yes', 'No']}
              />
              <SelectField
                label="Dependents"
                value={form.dependents}
                onChange={(v) => updateForm('dependents', v)}
                options={['Yes', 'No']}
              />
            </div>
          </div>

          {/* Services */}
          <div className="card">
            <div className="flex items-center gap-2 mb-4">
              <Wifi className="w-4 h-4 text-cyan-400" />
              <h3 className="text-sm font-semibold text-slate-300">Services</h3>
            </div>
            <div className="grid grid-cols-2 sm:grid-cols-3 gap-4">
              <SelectField
                label="Phone Service"
                value={form.phone_service}
                onChange={(v) => updateForm('phone_service', v)}
                options={['Yes', 'No']}
              />
              <SelectField
                label="Multiple Lines"
                value={form.multiple_lines}
                onChange={(v) => updateForm('multiple_lines', v)}
                options={multipleLineOptions}
              />
              <SelectField
                label="Internet Service"
                value={form.internet_service}
                onChange={(v) => updateForm('internet_service', v)}
                options={['DSL', 'Fiber optic', 'No']}
              />
              <SelectField
                label="Online Security"
                value={form.online_security}
                onChange={(v) => updateForm('online_security', v)}
                options={internetDepOptions}
              />
              <SelectField
                label="Online Backup"
                value={form.online_backup}
                onChange={(v) => updateForm('online_backup', v)}
                options={internetDepOptions}
              />
              <SelectField
                label="Device Protection"
                value={form.device_protection}
                onChange={(v) => updateForm('device_protection', v)}
                options={internetDepOptions}
              />
              <SelectField
                label="Tech Support"
                value={form.tech_support}
                onChange={(v) => updateForm('tech_support', v)}
                options={internetDepOptions}
              />
              <SelectField
                label="Streaming TV"
                value={form.streaming_tv}
                onChange={(v) => updateForm('streaming_tv', v)}
                options={internetDepOptions}
              />
              <SelectField
                label="Streaming Movies"
                value={form.streaming_movies}
                onChange={(v) => updateForm('streaming_movies', v)}
                options={internetDepOptions}
              />
            </div>
          </div>

          {/* Account */}
          <div className="card">
            <div className="flex items-center gap-2 mb-4">
              <CreditCard className="w-4 h-4 text-amber-400" />
              <h3 className="text-sm font-semibold text-slate-300">Account</h3>
            </div>
            <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
              <SelectField
                label="Contract"
                value={form.contract}
                onChange={(v) => updateForm('contract', v)}
                options={['Month-to-month', 'One year', 'Two year']}
              />
              <SelectField
                label="Paperless Billing"
                value={form.paperless_billing}
                onChange={(v) => updateForm('paperless_billing', v)}
                options={['Yes', 'No']}
              />
              <SelectField
                label="Payment Method"
                value={form.payment_method}
                onChange={(v) => updateForm('payment_method', v)}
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
              <h3 className="text-sm font-semibold text-slate-300">Charges</h3>
            </div>
            <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
              <div>
                <label className="block text-xs font-medium text-slate-400 mb-1.5">
                  Tenure (months)
                </label>
                <div className="space-y-2">
                  <input
                    type="range"
                    min="1"
                    max="72"
                    value={form.tenure}
                    onChange={(e) => updateForm('tenure', parseInt(e.target.value))}
                    className="w-full h-1.5 bg-slate-700 rounded-full appearance-none cursor-pointer accent-blue-500"
                  />
                  <div className="flex justify-between items-center">
                    <span className="text-xs text-slate-500">1</span>
                    <span className="text-sm font-mono font-semibold text-blue-400">
                      {form.tenure} mo
                    </span>
                    <span className="text-xs text-slate-500">72</span>
                  </div>
                </div>
              </div>
              <div>
                <label className="block text-xs font-medium text-slate-400 mb-1.5">
                  Monthly Charges ($)
                </label>
                <input
                  type="number"
                  step="0.01"
                  min="0"
                  value={form.monthly_charges}
                  onChange={(e) => updateForm('monthly_charges', parseFloat(e.target.value) || 0)}
                  className="input-field text-sm font-mono"
                />
              </div>
              <div>
                <label className="block text-xs font-medium text-slate-400 mb-1.5">
                  Total Charges ($)
                </label>
                <div className="flex gap-2">
                  <input
                    type="number"
                    step="0.01"
                    min="0"
                    value={form.total_charges}
                    onChange={(e) => updateForm('total_charges', parseFloat(e.target.value) || 0)}
                    className="input-field text-sm font-mono flex-1"
                  />
                  <button
                    type="button"
                    onClick={suggestTotalCharges}
                    title="Auto-compute as tenure × monthly charges"
                    className="px-2.5 py-1 bg-slate-800 border border-slate-700 rounded-lg text-xs text-slate-400 hover:text-blue-400 hover:border-blue-500/30 transition-colors whitespace-nowrap"
                  >
                    Auto
                  </button>
                </div>
                <p className="text-[10px] text-slate-600 mt-1">
                  Suggested: ${(form.tenure * form.monthly_charges).toFixed(2)}
                </p>
              </div>
            </div>
          </div>

          {/* Action buttons */}
          <div className="flex items-center gap-3">
            <button onClick={handlePredict} disabled={loading} className="btn-primary flex-1 sm:flex-none justify-center">
              <Zap className="w-4 h-4" />
              {loading ? 'Predicting…' : 'Predict'}
            </button>
            <button onClick={handleReset} className="btn-secondary">
              <RotateCcw className="w-4 h-4" />
              Reset
            </button>
          </div>
        </div>

        {/* RIGHT: Result Panel */}
        <div className="xl:col-span-1">
          <div className="card sticky top-8 min-h-[320px] flex flex-col">
            <div className="flex items-center gap-2 mb-6">
              <Zap className="w-4 h-4 text-amber-400" />
              <h3 className="text-sm font-semibold text-slate-300">Prediction Result</h3>
            </div>

            <div className="flex-1 flex flex-col items-center justify-center">
              {loading ? (
                <div className="w-full space-y-6">
                  <div className="flex justify-center">
                    <div className="w-48 h-24 skeleton rounded-full" />
                  </div>
                  <div className="flex justify-center">
                    <div className="w-32 h-10 skeleton" />
                  </div>
                  <div className="flex justify-center">
                    <div className="w-40 h-6 skeleton" />
                  </div>
                  <div className="space-y-2 pt-4">
                    <div className="w-full h-4 skeleton" />
                    <div className="w-3/4 h-4 skeleton" />
                  </div>
                </div>
              ) : error ? (
                <div className="text-center space-y-3">
                  <div className="w-16 h-16 mx-auto rounded-full bg-red-500/10 border border-red-500/20 flex items-center justify-center">
                    <Zap className="w-7 h-7 text-red-400" />
                  </div>
                  <p className="text-sm text-red-400 font-medium">Prediction Failed</p>
                  <p className="text-xs text-slate-500 max-w-[240px]">{error}</p>
                  <button onClick={handlePredict} className="btn-secondary text-sm mt-2">
                    Try Again
                  </button>
                </div>
              ) : result ? (
                <div className="w-full space-y-6">
                  <ProbabilityGauge probability={result.churn_probability} />

                  <div className="border-t border-slate-800 pt-4 space-y-2">
                    <div className="flex items-center justify-between text-sm">
                      <span className="text-slate-500 flex items-center gap-1.5">
                        <Box className="w-3.5 h-3.5" /> Model
                      </span>
                      <span className="text-slate-300 font-medium">
                        {result.model_name} <span className="text-slate-500">v{result.model_version}</span>
                      </span>
                    </div>
                    <div className="flex items-center justify-between text-sm">
                      <span className="text-slate-500 flex items-center gap-1.5">
                        <Clock className="w-3.5 h-3.5" /> Latency
                      </span>
                      <span className="font-mono text-slate-300">{result.latency_ms.toFixed(1)}ms</span>
                    </div>
                    <div className="flex items-center justify-between text-sm">
                      <span className="text-slate-500 flex items-center gap-1.5">
                        <Zap className="w-3.5 h-3.5" /> Raw prediction
                      </span>
                      <span className="font-mono text-slate-300">{result.prediction}</span>
                    </div>
                  </div>

                  <button onClick={handlePredict} disabled={loading} className="btn-primary w-full justify-center text-sm">
                    <Zap className="w-3.5 h-3.5" />
                    Predict Again
                  </button>
                </div>
              ) : (
                <div className="text-center space-y-4">
                  <div className="relative mx-auto w-20 h-20">
                    <div className="absolute inset-0 bg-gradient-to-br from-blue-500/20 to-cyan-500/10 rounded-full blur-xl" />
                    <div className="relative w-20 h-20 rounded-full bg-slate-800/80 border border-slate-700/80 flex items-center justify-center">
                      <Sparkles className="w-8 h-8 text-slate-600" />
                    </div>
                  </div>
                  <div>
                    <p className="text-sm text-slate-400 font-medium">No prediction yet</p>
                    <p className="text-xs text-slate-600 mt-1 max-w-[220px] mx-auto">
                      Configure a customer profile and click Predict to see the result
                    </p>
                  </div>
                </div>
              )}
            </div>
          </div>
        </div>
      </div>

      {/* Quick Profiles */}
      <div className="card">
        <h3 className="text-sm font-semibold text-slate-300 mb-4">Quick Profiles</h3>
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
          {quickProfiles.map((profile) => (
            <button
              key={profile.label}
              onClick={() => loadProfile(profile.form)}
              className={`
                text-left p-4 rounded-xl border bg-gradient-to-br transition-all duration-200
                ${profile.color}
              `}
            >
              <p className="text-sm font-semibold text-white">{profile.label}</p>
              <p className="text-xs text-slate-400 mt-1 leading-relaxed">{profile.description}</p>
            </button>
          ))}
        </div>
      </div>
    </div>
  );
}
