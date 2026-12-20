import React, { useState, useEffect } from 'react';
import { useLanguage } from '../../i18n/LanguageContext';
import { fmt } from '../../i18n/translations';
import { apiRequest } from '../../lib/api';
import {
  ShieldAlert,
  Database,
  Building2,
  CheckCircle2,
  RefreshCw,
  AlertCircle,
  History,
} from 'lucide-react';

export const AdminDashboard: React.FC = () => {
  const { t } = useLanguage();
  const [activeTab, setActiveTab] = useState<'queue' | 'facilities' | 'prices' | 'sources' | 'logs'>('queue');
  const [anomalies, setAnomalies] = useState<any[]>([]);
  const [facilities, setFacilities] = useState<any[]>([]);
  const [sources, setSources] = useState<any[]>([]);
  const [auditLogs, setAuditLogs] = useState<any[]>([]);
  const [loading, setLoading] = useState(false);
  const [actionMessage, setActionMessage] = useState<string | null>(null);

  const loadData = async () => {
    setLoading(true);
    setActionMessage(null);
    try {
      if (activeTab === 'queue') {
        const res = await apiRequest<any[]>('/api/v1/admin/reliability/queue');
        if (res.data) setAnomalies(res.data);
      } else if (activeTab === 'facilities') {
        const res = await apiRequest<any[]>('/api/v1/admin/facilities');
        if (res.data) setFacilities(res.data);
      } else if (activeTab === 'sources') {
        const res = await apiRequest<any[]>('/api/v1/admin/sources');
        if (res.data) setSources(res.data);
      } else if (activeTab === 'logs') {
        const res = await apiRequest<any[]>('/api/v1/admin/audit-logs');
        if (res.data) setAuditLogs(res.data);
      }
    } catch (e) {
      console.error(e);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, [activeTab]);

  const handleReviewAction = async (entityType: string, entityId: number, action: string) => {
    try {
      const res = await apiRequest('/api/v1/admin/reliability/review', {
        method: 'POST',
        body: JSON.stringify({
          entity_type: entityType,
          entity_id: entityId,
          action,
        }),
      });
      if (res.data) {
        setActionMessage(`Action '${action}' successfully applied to ${entityType} #${entityId}`);
        loadData();
      }
    } catch (e: any) {
      setActionMessage(e?.message || 'Failed to apply action');
    }
  };

  const handleRefreshSource = async (sourceKey: string) => {
    try {
      setActionMessage(`Refreshing source '${sourceKey}'...`);
      const res = await apiRequest(`/api/v1/admin/sources/${sourceKey}/refresh`, {
        method: 'POST',
      });
      if (res.data) {
        setActionMessage(`Sync complete for '${sourceKey}': ${res.data.message}`);
        loadData();
      }
    } catch (e: any) {
      setActionMessage(e?.message || 'Sync failed');
    }
  };

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8 space-y-6">
      {/* Top Banner */}
      <div className="bg-slate-900 text-white rounded-2xl p-6 shadow-sm flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <span className="text-xs font-mono uppercase tracking-wider text-teal-400 font-bold">
            {t.admin_center}
          </span>
          <h2 className="text-2xl font-bold mt-1">{t.admin_title}</h2>
          <p className="text-xs text-slate-400 mt-0.5">
            {t.admin_sub}
          </p>
        </div>

        <button
          onClick={loadData}
          disabled={loading}
          className="touch-target self-start sm:self-center px-4 py-2 bg-slate-800 hover:bg-slate-700 text-white rounded-xl text-xs font-semibold flex items-center space-x-1.5 transition border border-slate-700 shadow-xs"
        >
          <RefreshCw className={`w-3.5 h-3.5 ${loading ? 'animate-spin' : ''}`} />
          <span>{t.refresh_view}</span>
        </button>
      </div>

      {actionMessage && (
        <div className="p-3 bg-teal-50 border border-teal-200 text-teal-800 rounded-xl text-xs flex items-center justify-between">
          <span>{actionMessage}</span>
          <button onClick={() => setActionMessage(null)} className="font-bold ml-2">×</button>
        </div>
      )}

      {/* Tabs */}
      <div className="flex border-b border-slate-200 space-x-2 sm:space-x-4 overflow-x-auto">
        <button
          onClick={() => setActiveTab('queue')}
          className={`touch-target py-3 px-3 text-xs sm:text-sm font-semibold border-b-2 flex items-center space-x-1.5 whitespace-nowrap transition ${
            activeTab === 'queue'
              ? 'border-teal-600 text-teal-700'
              : 'border-transparent text-slate-500 hover:text-slate-700'
          }`}
        >
          <ShieldAlert className="w-4 h-4 text-amber-500" />
          <span>{t.tab_queue}</span>
        </button>

        <button
          onClick={() => setActiveTab('facilities')}
          className={`touch-target py-3 px-3 text-xs sm:text-sm font-semibold border-b-2 flex items-center space-x-1.5 whitespace-nowrap transition ${
            activeTab === 'facilities'
              ? 'border-teal-600 text-teal-700'
              : 'border-transparent text-slate-500 hover:text-slate-700'
          }`}
        >
          <Building2 className="w-4 h-4" />
          <span>{t.tab_facilities}</span>
        </button>

        <button
          onClick={() => setActiveTab('sources')}
          className={`touch-target py-3 px-3 text-xs sm:text-sm font-semibold border-b-2 flex items-center space-x-1.5 whitespace-nowrap transition ${
            activeTab === 'sources'
              ? 'border-teal-600 text-teal-700'
              : 'border-transparent text-slate-500 hover:text-slate-700'
          }`}
        >
          <Database className="w-4 h-4" />
          <span>{t.tab_sources}</span>
        </button>

        <button
          onClick={() => setActiveTab('logs')}
          className={`touch-target py-3 px-3 text-xs sm:text-sm font-semibold border-b-2 flex items-center space-x-1.5 whitespace-nowrap transition ${
            activeTab === 'logs'
              ? 'border-teal-600 text-teal-700'
              : 'border-transparent text-slate-500 hover:text-slate-700'
          }`}
        >
          <History className="w-4 h-4" />
          <span>{t.tab_logs}</span>
        </button>
      </div>

      {/* Tab Contents */}
      {loading ? (
        <div className="p-16 text-center text-slate-500 bg-white rounded-2xl border border-slate-200">
          {t.loading_admin}
        </div>
      ) : activeTab === 'queue' ? (
        /* Reliability Queue */
        <div className="space-y-4">
          <div className="bg-white rounded-2xl p-6 border border-slate-200 shadow-xs space-y-3">
            <h3 className="font-bold text-base text-slate-900">
              {t.scanner_title}
            </h3>
            <p className="text-xs text-slate-500 leading-relaxed">
              {t.scanner_desc}
            </p>

            {anomalies.length === 0 ? (
              <div className="p-8 text-center text-emerald-700 bg-emerald-50 rounded-xl border border-emerald-200 text-xs font-semibold flex items-center justify-center space-x-2">
                <CheckCircle2 className="w-4 h-4" />
                <span>{t.all_passed}</span>
              </div>
            ) : (
              <div className="space-y-3">
                {anomalies.map((anom, i) => (
                  <div
                    key={i}
                    className="p-4 bg-amber-50/70 border border-amber-200 rounded-xl flex flex-col sm:flex-row sm:items-center justify-between gap-3 text-xs"
                  >
                    <div className="space-y-1">
                      <div className="flex items-center space-x-2 font-bold text-amber-900">
                        <AlertCircle className="w-4 h-4 text-amber-600 shrink-0" />
                        <span>{anom.type.replace(/_/g, ' ').toUpperCase()}</span>
                        <span className="px-1.5 py-0.5 rounded bg-amber-200 text-[10px] text-amber-950 uppercase">
                          {anom.severity}
                        </span>
                      </div>
                      <p className="text-slate-700">{anom.description}</p>
                      <span className="text-slate-500 text-[11px]">
                        {fmt(t.entity_label, { type: anom.entity_type, id: anom.entity_id, facility: anom.facility_name })}
                      </span>
                    </div>

                    <div className="flex items-center space-x-2 shrink-0">
                      <button
                        onClick={() => handleReviewAction(anom.entity_type, anom.entity_id, 'approve')}
                        className="touch-target px-3 py-1.5 bg-emerald-600 text-white rounded-lg font-semibold hover:bg-emerald-700 transition"
                      >
                        {t.approve}
                      </button>
                      <button
                        onClick={() => handleReviewAction(anom.entity_type, anom.entity_id, 'reject')}
                        className="touch-target px-3 py-1.5 bg-rose-600 text-white rounded-lg font-semibold hover:bg-rose-700 transition"
                      >
                        {t.reject_deactivate}
                      </button>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      ) : activeTab === 'facilities' ? (
        /* Facilities Catalog */
        <div className="bg-white rounded-2xl border border-slate-200 shadow-xs overflow-hidden">
          <div className="p-4 border-b border-slate-200 flex items-center justify-between">
            <h3 className="font-bold text-sm text-slate-800">
              {fmt(t.total_facilities, { count: facilities.length })}
            </h3>
          </div>

          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="bg-slate-50 text-slate-500 uppercase tracking-wider font-semibold border-b border-slate-200">
                <tr>
                  <th className="p-3">{t.th_id}</th>
                  <th className="p-3">{t.th_name}</th>
                  <th className="p-3">{t.th_type}</th>
                  <th className="p-3">{t.th_locality}</th>
                  <th className="p-3">{t.th_emergency}</th>
                  <th className="p-3">{t.th_status}</th>
                  <th className="p-3">{t.th_actions}</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 text-slate-700">
                {facilities.map((f) => (
                  <tr key={f.id} className="hover:bg-slate-50">
                    <td className="p-3 font-mono">{f.id}</td>
                    <td className="p-3 font-semibold text-slate-900">{f.name}</td>
                    <td className="p-3 capitalize">{f.facility_type.replace('_', ' ')}</td>
                    <td className="p-3">{f.locality || t.city_bhopal.split(',')[0]}</td>
                    <td className="p-3">
                      {f.emergency_capable ? (
                        <span className="px-2 py-0.5 rounded bg-rose-50 text-rose-700 font-bold text-[10px]">
                          {t.emergency_247}
                        </span>
                      ) : (
                        <span className="text-slate-400">{t.standard}</span>
                      )}
                    </td>
                    <td className="p-3">
                      {f.verified ? (
                        <span className="px-2 py-0.5 rounded bg-emerald-50 text-emerald-700 font-semibold text-[10px]">
                          {t.active_verified}
                        </span>
                      ) : (
                        <span className="px-2 py-0.5 rounded bg-slate-200 text-slate-700 font-semibold text-[10px]">
                          {t.excluded}
                        </span>
                      )}
                    </td>
                    <td className="p-3">
                      <button
                        onClick={() => handleReviewAction('facility', f.id, f.verified ? 'reject' : 'approve')}
                        className={`px-2.5 py-1 rounded text-[11px] font-semibold transition ${
                          f.verified ? 'text-rose-700 hover:bg-rose-50' : 'text-emerald-700 hover:bg-emerald-50'
                        }`}
                      >
                        {f.verified ? t.deactivate : t.activate}
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      ) : activeTab === 'sources' ? (
        /* Source Register */
        <div className="bg-white rounded-2xl border border-slate-200 shadow-xs p-6 space-y-4">
          <div>
            <h3 className="font-bold text-base text-slate-900">
              {t.source_register_title}
            </h3>
            <p className="text-xs text-slate-500 mt-0.5">
              {t.source_register_sub}
            </p>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {sources.map((src) => (
              <div key={src.id} className="p-4 bg-slate-50 border border-slate-200 rounded-xl space-y-3 text-xs">
                <div className="flex items-start justify-between">
                  <div>
                    <h4 className="font-bold text-slate-900 text-sm">{src.source_name}</h4>
                    <span className="font-mono text-[11px] text-teal-700 font-semibold">{src.source_key}</span>
                  </div>
                  <span className="px-2 py-0.5 rounded bg-emerald-100 text-emerald-800 font-bold text-[10px] uppercase">
                    {src.last_sync_status}
                  </span>
                </div>

                <div className="space-y-1 text-slate-600 text-[11px]">
                  <div><span className="font-semibold text-slate-700">{t.license_label}</span> {src.license}</div>
                  <div><span className="font-semibold text-slate-700">{t.indexed_records}</span> {src.record_count}</div>
                  <div><span className="font-semibold text-slate-700">{t.refresh_schedule}</span> {src.refresh_schedule}</div>
                  <div><span className="font-semibold text-slate-700">{t.limitations_label}</span> {src.limitations}</div>
                </div>

                <div className="pt-2 border-t border-slate-200 flex items-center justify-between">
                  <a
                    href={src.source_url}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="text-teal-600 hover:underline text-[11px]"
                  >
                    {t.view_source}
                  </a>
                  <button
                    onClick={() => handleRefreshSource(src.source_key)}
                    className="touch-target px-2.5 py-1 bg-white border border-slate-200 text-slate-700 rounded-lg hover:bg-slate-100 font-semibold transition flex items-center space-x-1"
                  >
                    <RefreshCw className="w-3 h-3" />
                    <span>{t.sync_now}</span>
                  </button>
                </div>
              </div>
            ))}
          </div>
        </div>
      ) : (
        /* Audit Logs */
        <div className="bg-white rounded-2xl border border-slate-200 shadow-xs overflow-hidden">
          <div className="p-4 border-b border-slate-200">
            <h3 className="font-bold text-sm text-slate-800">
              {fmt(t.audit_title, { count: auditLogs.length })}
            </h3>
          </div>

          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="bg-slate-50 text-slate-500 uppercase tracking-wider font-semibold border-b border-slate-200">
                <tr>
                  <th className="p-3">{t.th_timestamp}</th>
                  <th className="p-3">{t.th_action}</th>
                  <th className="p-3">{t.th_entity_type}</th>
                  <th className="p-3">{t.th_entity_id}</th>
                  <th className="p-3">{t.th_admin_id}</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 text-slate-700 font-mono text-[11px]">
                {auditLogs.map((log) => (
                  <tr key={log.id} className="hover:bg-slate-50">
                    <td className="p-3 text-slate-500">{new Date(log.timestamp).toLocaleString('en-IN')}</td>
                    <td className="p-3 font-semibold text-slate-900 font-sans">{log.action}</td>
                    <td className="p-3 uppercase font-sans text-teal-700">{log.entity_type}</td>
                    <td className="p-3">{log.entity_id}</td>
                    <td className="p-3">{log.user_id || t.system_value}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
};
