import React, { useState, useEffect } from 'react';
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
            Administrative Control Center
          </span>
          <h2 className="text-2xl font-bold mt-1">Data Reliability & Catalog Governance</h2>
          <p className="text-xs text-slate-400 mt-0.5">
            Manage provider listings, tariffs, automated reliability checks, and data refresh cycles.
          </p>
        </div>

        <button
          onClick={loadData}
          disabled={loading}
          className="touch-target self-start sm:self-center px-4 py-2 bg-slate-800 hover:bg-slate-700 text-white rounded-xl text-xs font-semibold flex items-center space-x-1.5 transition border border-slate-700 shadow-xs"
        >
          <RefreshCw className={`w-3.5 h-3.5 ${loading ? 'animate-spin' : ''}`} />
          <span>Refresh View</span>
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
          <span>Reliability Review Queue</span>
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
          <span>Facilities Catalog</span>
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
          <span>Source Register & Sync</span>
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
          <span>Audit Logs</span>
        </button>
      </div>

      {/* Tab Contents */}
      {loading ? (
        <div className="p-16 text-center text-slate-500 bg-white rounded-2xl border border-slate-200">
          Loading administrative records...
        </div>
      ) : activeTab === 'queue' ? (
        /* Reliability Queue */
        <div className="space-y-4">
          <div className="bg-white rounded-2xl p-6 border border-slate-200 shadow-xs space-y-3">
            <h3 className="font-bold text-base text-slate-900">
              Automated Integrity & Anomaly Scanner
            </h3>
            <p className="text-xs text-slate-500 leading-relaxed">
              Automated checks scan for implausible inverted prices, contradictory facility claims, and missing provenance. Rejected records are immediately removed from patient discovery.
            </p>

            {anomalies.length === 0 ? (
              <div className="p-8 text-center text-emerald-700 bg-emerald-50 rounded-xl border border-emerald-200 text-xs font-semibold flex items-center justify-center space-x-2">
                <CheckCircle2 className="w-4 h-4" />
                <span>All public records passed integrity checks. No anomalies detected in current active catalog.</span>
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
                        Entity: {anom.entity_type} #{anom.entity_id} ({anom.facility_name})
                      </span>
                    </div>

                    <div className="flex items-center space-x-2 shrink-0">
                      <button
                        onClick={() => handleReviewAction(anom.entity_type, anom.entity_id, 'approve')}
                        className="touch-target px-3 py-1.5 bg-emerald-600 text-white rounded-lg font-semibold hover:bg-emerald-700 transition"
                      >
                        Approve
                      </button>
                      <button
                        onClick={() => handleReviewAction(anom.entity_type, anom.entity_id, 'reject')}
                        className="touch-target px-3 py-1.5 bg-rose-600 text-white rounded-lg font-semibold hover:bg-rose-700 transition"
                      >
                        Reject & Deactivate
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
              Total Facilities ({facilities.length})
            </h3>
          </div>

          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="bg-slate-50 text-slate-500 uppercase tracking-wider font-semibold border-b border-slate-200">
                <tr>
                  <th className="p-3">ID</th>
                  <th className="p-3">Name</th>
                  <th className="p-3">Type</th>
                  <th className="p-3">Locality</th>
                  <th className="p-3">Emergency</th>
                  <th className="p-3">Status</th>
                  <th className="p-3">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 text-slate-700">
                {facilities.map((f) => (
                  <tr key={f.id} className="hover:bg-slate-50">
                    <td className="p-3 font-mono">{f.id}</td>
                    <td className="p-3 font-semibold text-slate-900">{f.name}</td>
                    <td className="p-3 capitalize">{f.facility_type.replace('_', ' ')}</td>
                    <td className="p-3">{f.locality || 'Bhopal'}</td>
                    <td className="p-3">
                      {f.emergency_capable ? (
                        <span className="px-2 py-0.5 rounded bg-rose-50 text-rose-700 font-bold text-[10px]">
                          24x7 Emergency
                        </span>
                      ) : (
                        <span className="text-slate-400">Standard</span>
                      )}
                    </td>
                    <td className="p-3">
                      {f.verified ? (
                        <span className="px-2 py-0.5 rounded bg-emerald-50 text-emerald-700 font-semibold text-[10px]">
                          Active Verified
                        </span>
                      ) : (
                        <span className="px-2 py-0.5 rounded bg-slate-200 text-slate-700 font-semibold text-[10px]">
                          Excluded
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
                        {f.verified ? 'Deactivate' : 'Activate'}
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
              Public Healthcare Source Register
            </h3>
            <p className="text-xs text-slate-500 mt-0.5">
              Real-time provenance, licenses, and on-demand refresh triggers.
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
                  <div><span className="font-semibold text-slate-700">License:</span> {src.license}</div>
                  <div><span className="font-semibold text-slate-700">Indexed Records:</span> {src.record_count}</div>
                  <div><span className="font-semibold text-slate-700">Refresh Schedule:</span> {src.refresh_schedule}</div>
                  <div><span className="font-semibold text-slate-700">Limitations:</span> {src.limitations}</div>
                </div>

                <div className="pt-2 border-t border-slate-200 flex items-center justify-between">
                  <a
                    href={src.source_url}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="text-teal-600 hover:underline text-[11px]"
                  >
                    View Source Portal →
                  </a>
                  <button
                    onClick={() => handleRefreshSource(src.source_key)}
                    className="touch-target px-2.5 py-1 bg-white border border-slate-200 text-slate-700 rounded-lg hover:bg-slate-100 font-semibold transition flex items-center space-x-1"
                  >
                    <RefreshCw className="w-3 h-3" />
                    <span>Sync Now</span>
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
              Security & Reliability Audit Trail ({auditLogs.length} Events)
            </h3>
          </div>

          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="bg-slate-50 text-slate-500 uppercase tracking-wider font-semibold border-b border-slate-200">
                <tr>
                  <th className="p-3">Timestamp</th>
                  <th className="p-3">Action</th>
                  <th className="p-3">Entity Type</th>
                  <th className="p-3">Entity ID</th>
                  <th className="p-3">Admin ID</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 text-slate-700 font-mono text-[11px]">
                {auditLogs.map((log) => (
                  <tr key={log.id} className="hover:bg-slate-50">
                    <td className="p-3 text-slate-500">{new Date(log.timestamp).toLocaleString('en-IN')}</td>
                    <td className="p-3 font-semibold text-slate-900 font-sans">{log.action}</td>
                    <td className="p-3 uppercase font-sans text-teal-700">{log.entity_type}</td>
                    <td className="p-3">{log.entity_id}</td>
                    <td className="p-3">{log.user_id || 'System'}</td>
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
