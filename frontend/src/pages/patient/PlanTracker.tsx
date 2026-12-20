import React, { useState, useEffect } from 'react';
import { useLanguage } from '../../i18n/LanguageContext';
import { apiRequest } from '../../lib/api';
import {
  Calendar,
  Clock,
  CheckCircle2,
  Building2,
  AlertCircle,
  RefreshCw,
  Copy,
  Check,
  ArrowLeft,
} from 'lucide-react';

interface Task {
  id: number;
  title_en: string;
  title_hi: string;
  task_type: string;
  scheduled_date?: string;
  reminder_time?: string;
  status: string;
  notes?: string;
  estimated_paise: number;
  actual_paise: number;
}

interface PlanDetails {
  id: number;
  case_id: string;
  facility_name: string;
  service_name_en: string;
  service_name_hi: string;
  status: string;
  budget_paise: number;
  estimated_gross_paise: number;
  estimated_out_of_pocket_paise: number;
  actual_expenses_paise: number;
  accepted_estimate?: {
    id: number;
    room_category: string;
    gross_paise: number;
    scheme_benefit_paise: number;
    net_out_of_pocket_paise: number;
    breakdown: any;
    evidence_quality: string;
  };
  tasks: Task[];
  created_at: string;
}

interface PlanTrackerProps {
  caseId: string;
  onBackToSearch: () => void;
}

export const PlanTracker: React.FC<PlanTrackerProps> = ({ caseId, onBackToSearch }) => {
  const { language } = useLanguage();
  const [plan, setPlan] = useState<PlanDetails | null>(null);
  const [loading, setLoading] = useState(true);
  const [copied, setCopied] = useState(false);
  const [reloading, setReloading] = useState(false);

  const loadPlan = async () => {
    setLoading(true);
    const res = await apiRequest<PlanDetails>(`/api/v1/plans/${caseId}`);
    if (res.data) {
      setPlan(res.data);
    }
    setLoading(false);
    setReloading(false);
  };

  useEffect(() => {
    loadPlan();
  }, [caseId]);

  const handleCopyCaseId = () => {
    navigator.clipboard.writeText(caseId);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  const formatRupees = (paise: number) => {
    const rupees = Math.round(paise / 100);
    return `₹${rupees.toLocaleString('en-IN')}`;
  };

  if (loading) {
    return (
      <div className="max-w-4xl mx-auto px-4 py-16 text-center text-slate-500">
        Loading saved care plan...
      </div>
    );
  }

  if (!plan) {
    return (
      <div className="max-w-4xl mx-auto px-4 py-16 text-center space-y-4">
        <AlertCircle className="w-10 h-10 text-rose-500 mx-auto" />
        <h3 className="text-xl font-bold text-slate-900">Plan Not Found</h3>
        <p className="text-xs text-slate-500">Case ID: {caseId} does not exist in the database.</p>
        <button
          onClick={onBackToSearch}
          className="touch-target px-4 py-2 bg-teal-600 text-white rounded-xl text-xs font-semibold"
        >
          Back to Search
        </button>
      </div>
    );
  }

  const accepted = plan.accepted_estimate;

  return (
    <div className="max-w-5xl mx-auto px-4 sm:px-6 lg:px-8 py-8 space-y-6">
      {/* Top Header & Actions */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div className="flex items-center space-x-3">
          <button
            onClick={onBackToSearch}
            className="touch-target p-2 text-slate-600 hover:text-slate-900 hover:bg-slate-100 rounded-lg transition"
            aria-label="Back to search"
          >
            <ArrowLeft className="w-5 h-5" />
          </button>
          <div>
            <div className="flex items-center space-x-2">
              <span className="text-xs font-bold text-teal-700 bg-teal-50 px-2 py-0.5 rounded border border-teal-200">
                ACTIVE PLAN / सक्रिय योजना
              </span>
              <button
                onClick={handleCopyCaseId}
                className="flex items-center space-x-1 text-xs font-mono font-semibold text-slate-600 hover:text-slate-900 bg-slate-100 px-2 py-0.5 rounded transition"
                title="Copy Case ID"
              >
                <span>{plan.case_id}</span>
                {copied ? <Check className="w-3 h-3 text-emerald-600" /> : <Copy className="w-3 h-3" />}
              </button>
            </div>
            <h2 className="text-2xl font-bold text-slate-900 mt-1">
              {language === 'hi' ? plan.service_name_hi : plan.service_name_en}
            </h2>
            <div className="flex items-center space-x-1.5 text-xs text-slate-600 mt-0.5">
              <Building2 className="w-3.5 h-3.5 text-teal-600" />
              <span>{plan.facility_name}</span>
              <span>•</span>
              <span className="capitalize">{accepted?.room_category.replace('_', ' ')} Ward</span>
            </div>
          </div>
        </div>

        <div className="flex items-center space-x-2">
          <button
            onClick={() => { setReloading(true); loadPlan(); }}
            disabled={reloading}
            className="touch-target flex items-center space-x-1.5 px-3 py-2 text-xs font-semibold text-slate-700 bg-white border border-slate-200 rounded-xl hover:bg-slate-50 transition shadow-xs"
          >
            <RefreshCw className={`w-3.5 h-3.5 ${reloading ? 'animate-spin' : ''}`} />
            <span>Reload from DB</span>
          </button>
        </div>
      </div>

      {/* Financial Summary Cards */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        {/* User Budget */}
        <div className="bg-white p-4 rounded-2xl border border-slate-200 shadow-xs">
          <span className="text-xs text-slate-500 font-medium">Your Budget</span>
          <p className="text-xl font-bold text-slate-900 mt-1">
            {formatRupees(plan.budget_paise)}
          </p>
          <span className="text-[11px] text-slate-400">Target allocation</span>
        </div>

        {/* Estimated Gross */}
        <div className="bg-white p-4 rounded-2xl border border-slate-200 shadow-xs">
          <span className="text-xs text-slate-500 font-medium">Gross Estimate</span>
          <p className="text-xl font-bold text-slate-900 mt-1">
            {formatRupees(plan.estimated_gross_paise)}
          </p>
          <span className="text-[11px] text-teal-600 font-medium">
            {accepted?.evidence_quality.toUpperCase()} QUALITY
          </span>
        </div>

        {/* Scheme Benefit */}
        <div className="bg-white p-4 rounded-2xl border border-slate-200 shadow-xs">
          <span className="text-xs text-slate-500 font-medium">Scheme Coverage</span>
          <p className="text-xl font-bold text-emerald-700 mt-1">
            {accepted && accepted.scheme_benefit_paise > 0
              ? `- ${formatRupees(accepted.scheme_benefit_paise)}`
              : '₹0 (Direct Cash)'}
          </p>
          <span className="text-[11px] text-slate-400">Official scheme deduction</span>
        </div>

        {/* Net Out of Pocket */}
        <div className="bg-gradient-to-br from-teal-600 to-emerald-700 text-white p-4 rounded-2xl shadow-sm">
          <span className="text-xs text-teal-100 font-medium">Est. Out-of-Pocket</span>
          <p className="text-xl font-bold mt-1">
            {formatRupees(plan.estimated_out_of_pocket_paise)}
          </p>
          <span className="text-[11px] text-teal-100">
            {plan.estimated_out_of_pocket_paise <= plan.budget_paise ? 'Within budget' : 'Shortfall review'}
          </span>
        </div>
      </div>

      {/* Confirmed Task Timeline */}
      <div className="bg-white rounded-2xl p-6 border border-slate-200 shadow-xs space-y-6">
        <div>
          <h3 className="text-base font-bold text-slate-900">
            Step-by-Step Healthcare Journey / आपकी स्वास्थ्य यात्रा
          </h3>
          <p className="text-xs text-slate-500 mt-0.5">
            Confirmed tasks grounded in your selected package at {plan.facility_name}.
          </p>
        </div>

        <div className="relative pl-6 space-y-6 border-l-2 border-teal-100 ml-2">
          {plan.tasks.map((task, idx) => {
            const isCompleted = task.status === 'completed';

            return (
              <div key={task.id} className="relative group">
                {/* Timeline circle icon */}
                <div className="absolute -left-[31px] top-1">
                  {isCompleted ? (
                    <CheckCircle2 className="w-5 h-5 text-emerald-600 bg-white rounded-full" />
                  ) : (
                    <div className="w-5 h-5 rounded-full border-2 border-teal-600 bg-white flex items-center justify-center">
                      <span className="text-[10px] font-bold text-teal-700">{idx + 1}</span>
                    </div>
                  )}
                </div>

                {/* Task card */}
                <div className="bg-slate-50 hover:bg-slate-100/70 p-4 rounded-xl border border-slate-200/80 transition space-y-2">
                  <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-1">
                    <h4 className="font-bold text-sm text-slate-900">
                      {language === 'hi' ? task.title_hi : task.title_en}
                    </h4>
                    <span className="text-xs font-semibold px-2 py-0.5 rounded bg-white border border-slate-200 text-slate-700 w-fit">
                      {formatRupees(task.estimated_paise)}
                    </span>
                  </div>

                  {task.notes && (
                    <p className="text-xs text-slate-600 leading-relaxed">{task.notes}</p>
                  )}

                  <div className="flex flex-wrap items-center gap-3 pt-1 text-xs text-slate-500">
                    {task.scheduled_date && (
                      <span className="flex items-center space-x-1">
                        <Calendar className="w-3.5 h-3.5 text-slate-400" />
                        <span>Date: {task.scheduled_date}</span>
                      </span>
                    )}

                    {task.reminder_time && (
                      <span className="flex items-center space-x-1 text-teal-700 font-medium">
                        <Clock className="w-3.5 h-3.5" />
                        <span>Reminder scheduled</span>
                      </span>
                    )}
                  </div>
                </div>
              </div>
            );
          })}
        </div>
      </div>
    </div>
  );
};
