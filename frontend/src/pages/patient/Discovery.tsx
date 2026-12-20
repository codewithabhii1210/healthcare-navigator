import React, { useState, useEffect } from 'react';
import { useLanguage } from '../../i18n/LanguageContext';
import { apiRequest } from '../../lib/api';
import {
  Search,
  CheckCircle2,
  AlertCircle,
  Building2,
  ShieldCheck,
  ChevronDown,
  ChevronUp,
  ArrowRight,
} from 'lucide-react';

interface ServiceItem {
  id: number;
  code: string;
  category: string;
  name_en: string;
  name_hi: string;
  specialty_name_en?: string;
  specialty_name_hi?: string;
}

interface FacilityItem {
  id: number;
  name: string;
  facility_type: string;
  address: string;
  locality?: string;
  city: string;
  emergency_capable: boolean;
  capabilities: string[];
  affiliations: string[];
  price_type: string;
  room_category: string;
  lower_paise: number;
  typical_paise: number;
  upper_paise: number;
  inclusions: string[];
  exclusions: string[];
  possible_extras: Array<{ name: string; paise: number }>;
  evidence_quality: string;
  sample_count: number;
  distance_km?: number;
  potential_benefit_paise: number;
  estimated_out_of_pocket_paise: number;
}

interface DiscoveryProps {
  onSelectPlan: (caseId: string) => void;
  initialServiceCode?: string;
}

export const Discovery: React.FC<DiscoveryProps> = ({ onSelectPlan, initialServiceCode = 'ORTHO-TKR' }) => {
  const { language } = useLanguage();

  const [searchQuery, setSearchQuery] = useState('');
  const [selectedService, setSelectedService] = useState<ServiceItem | null>(null);
  const [servicesList, setServicesList] = useState<ServiceItem[]>([]);
  const [facilities, setFacilities] = useState<FacilityItem[]>([]);
  const [loading, setLoading] = useState(false);
  const [roomCategory, setRoomCategory] = useState('general');
  const [schemeCode, setSchemeCode] = useState<string>('NONE');
  const [budgetPaise, setBudgetPaise] = useState<number>(3000000); // ₹30,000 default

  // Expanded facility card ID
  const [expandedId, setExpandedId] = useState<number | null>(null);
  const [creatingCase, setCreatingCase] = useState(false);

  // Load services on mount
  useEffect(() => {
    async function loadServices() {
      const res = await apiRequest<ServiceItem[]>('/api/v1/services/search');
      if (res.data && res.data.length > 0) {
        setServicesList(res.data);
        const match = res.data.find((s) => s.code === initialServiceCode) || res.data[0];
        setSelectedService(match);
      }
    }
    loadServices();
  }, [initialServiceCode]);

  // Load facilities whenever selected service, room category or scheme changes
  useEffect(() => {
    if (!selectedService) return;
    async function loadFacilities() {
      setLoading(true);
      const params = new URLSearchParams({
        service_code: selectedService!.code,
        room_category: roomCategory,
      });
      if (schemeCode !== 'NONE') {
        params.append('scheme_code', schemeCode);
      }
      const res = await apiRequest<FacilityItem[]>(`/api/v1/facilities/search?${params.toString()}`);
      if (res.data) {
        setFacilities(res.data);
      }
      setLoading(false);
    }
    loadFacilities();
  }, [selectedService, roomCategory, schemeCode]);

  const handleSelectFacility = async (fac: FacilityItem) => {
    if (!selectedService) return;
    setCreatingCase(true);

    try {
      // 1. Calculate estimate
      const caseId = `CASE-${Date.now().toString(36).toUpperCase()}`;
      const estRes = await apiRequest('/api/v1/estimates/calculate', {
        method: 'POST',
        body: JSON.stringify({
          case_id: caseId,
          service_code: selectedService.code,
          facility_id: fac.id,
          room_category: roomCategory,
          scheme_code: schemeCode !== 'NONE' ? schemeCode : undefined,
          budget_paise: budgetPaise,
        }),
      });

      if (estRes.data) {
        // 2. Save Plan
        const planRes = await apiRequest('/api/v1/plans/save', {
          method: 'POST',
          body: JSON.stringify({
            case_id: caseId,
            accepted_estimate_id: estRes.data.id,
            budget_paise: budgetPaise,
          }),
        });

        if (planRes.data) {
          onSelectPlan(caseId);
        }
      }
    } catch (e) {
      console.error('Failed to create plan:', e);
    } finally {
      setCreatingCase(false);
    }
  };

  const formatRupees = (paise: number) => {
    const rupees = Math.round(paise / 100);
    return `₹${rupees.toLocaleString('en-IN')}`;
  };

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8 space-y-6">
      {/* Title & Service Selector */}
      <div className="bg-white rounded-2xl p-6 border border-slate-200 shadow-xs space-y-4">
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
          <div>
            <span className="text-xs font-bold uppercase text-teal-600 tracking-wider">
              Discovery & Cost Comparison / अस्पताल एवं खर्च तुलना
            </span>
            <h2 className="text-2xl font-bold text-slate-900 mt-1">
              {language === 'hi' ? 'सेवा एवं अस्पताल चुनें' : 'Find Facilities & Verified Pricing'}
            </h2>
          </div>

          {/* Budget input */}
          <div className="flex items-center space-x-2 bg-slate-50 p-2 rounded-xl border border-slate-200 text-xs">
            <span className="font-semibold text-slate-700">Target Budget:</span>
            <input
              type="number"
              value={budgetPaise / 100}
              onChange={(e) => setBudgetPaise(Number(e.target.value) * 100)}
              className="w-24 px-2 py-1 bg-white border border-slate-300 rounded font-bold text-teal-700"
            />
            <span className="text-slate-500">₹</span>
          </div>
        </div>

        {/* Service search & quick pills */}
        <div className="space-y-3">
          <div className="relative">
            <Search className="w-4 h-4 text-slate-400 absolute left-3.5 top-3.5" />
            <input
              type="text"
              placeholder="Search by procedure, test or surgery (e.g. Knee Replacement, Cataract, MRI)..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              className="touch-target w-full pl-10 pr-4 py-2.5 text-sm bg-slate-50 border border-slate-200 rounded-xl focus:bg-white focus:outline-none focus:ring-2 focus:ring-teal-500"
            />
          </div>

          {/* Quick service selector pills */}
          <div className="flex flex-wrap gap-2 pt-1">
            {servicesList
              .filter(
                (s) =>
                  !searchQuery ||
                  s.name_en.toLowerCase().includes(searchQuery.toLowerCase()) ||
                  s.name_hi.includes(searchQuery)
              )
              .map((svc) => (
                <button
                  key={svc.code}
                  onClick={() => setSelectedService(svc)}
                  className={`touch-target px-3.5 py-1.5 rounded-lg text-xs font-semibold transition flex items-center space-x-1.5 ${
                    selectedService?.code === svc.code
                      ? 'bg-teal-600 text-white shadow-xs'
                      : 'bg-slate-100 hover:bg-slate-200 text-slate-700'
                  }`}
                >
                  <span>{language === 'hi' ? svc.name_hi : svc.name_en}</span>
                </button>
              ))}
          </div>
        </div>

        {/* Filter controls: Room Category & Scheme Coverage */}
        <div className="pt-4 border-t border-slate-100 grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4 text-xs">
          {/* Room Category */}
          <div>
            <label className="block font-semibold text-slate-700 mb-1">Room Category / कमरा वर्ग</label>
            <select
              value={roomCategory}
              onChange={(e) => setRoomCategory(e.target.value)}
              className="touch-target w-full p-2.5 bg-slate-50 border border-slate-200 rounded-xl focus:bg-white focus:outline-none focus:ring-2 focus:ring-teal-500"
            >
              <option value="general">General Ward / सामान्य वार्ड</option>
              <option value="semi_private">Semi-Private / सेमी-प्राइवेट</option>
              <option value="private">Private Room / प्राइवेट कमरा</option>
            </select>
          </div>

          {/* Scheme / Insurance */}
          <div>
            <label className="block font-semibold text-slate-700 mb-1">Scheme Screening / योजना लाभ</label>
            <select
              value={schemeCode}
              onChange={(e) => setSchemeCode(e.target.value)}
              className="touch-target w-full p-2.5 bg-slate-50 border border-slate-200 rounded-xl focus:bg-white focus:outline-none focus:ring-2 focus:ring-teal-500"
            >
              <option value="NONE">Direct Cash / सामान्य नकद दर</option>
              <option value="PMJAY">Ayushman Bharat (PM-JAY) Card</option>
              <option value="CGHS">CGHS Bhopal Beneficiary</option>
            </select>
          </div>

          {/* City / Locality Fixed */}
          <div>
            <label className="block font-semibold text-slate-700 mb-1">City / Region</label>
            <div className="p-2.5 bg-slate-100 border border-slate-200 rounded-xl font-medium text-slate-700">
              Bhopal, Madhya Pradesh
            </div>
          </div>

          {/* Evidence indicator */}
          <div className="flex items-center">
            <div className="p-2.5 bg-teal-50/60 border border-teal-200 rounded-xl w-full flex items-center space-x-2 text-teal-800">
              <ShieldCheck className="w-4 h-4 text-teal-600 shrink-0" />
              <span className="text-[11px] leading-tight">
                Indicative prices from published tariffs and scheme rates.
              </span>
            </div>
          </div>
        </div>
      </div>

      {/* Facilities Comparison Grid */}
      <div className="space-y-4">
        <div className="flex items-center justify-between">
          <h3 className="text-sm font-bold uppercase tracking-wider text-slate-600">
            Available Facilities in Bhopal ({facilities.length})
          </h3>
          <span className="text-xs text-slate-500">
            Sorted by typical cost (lowest first)
          </span>
        </div>

        {loading ? (
          <div className="p-12 text-center text-slate-500 bg-white rounded-2xl border border-slate-200">
            Loading verified facility tariffs...
          </div>
        ) : facilities.length === 0 ? (
          <div className="p-12 text-center text-slate-500 bg-white rounded-2xl border border-slate-200 space-y-2">
            <AlertCircle className="w-8 h-8 text-slate-400 mx-auto" />
            <p className="font-semibold text-slate-700">No matching facility tariff found</p>
            <p className="text-xs text-slate-500">Try selecting a different room category or procedure.</p>
          </div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
            {facilities.map((fac) => {
              const isExpanded = expandedId === fac.id;
              const isWithinBudget = fac.typical_paise <= budgetPaise;

              return (
                <div
                  key={fac.id}
                  className="bg-white rounded-2xl p-6 border border-slate-200 shadow-xs hover:border-teal-500 hover:shadow-md transition flex flex-col justify-between"
                >
                  <div className="space-y-3">
                    {/* Facility header */}
                    <div className="flex items-start justify-between gap-2">
                      <div>
                        <div className="flex items-center space-x-1.5">
                          <Building2 className="w-4 h-4 text-teal-600 shrink-0" />
                          <h4 className="font-bold text-slate-900 text-base leading-snug">
                            {fac.name}
                          </h4>
                        </div>
                        <p className="text-xs text-slate-500 mt-0.5">{fac.address}</p>
                      </div>

                      {fac.emergency_capable && (
                        <span className="px-2 py-0.5 text-[10px] font-bold bg-rose-100 text-rose-800 rounded shrink-0">
                          24x7 Emergency
                        </span>
                      )}
                    </div>

                    {/* Affiliations badges */}
                    <div className="flex flex-wrap gap-1.5 pt-1">
                      {fac.affiliations.map((aff) => (
                        <span
                          key={aff}
                          className="px-2 py-0.5 bg-slate-100 text-slate-700 text-[10px] font-semibold rounded uppercase"
                        >
                          {aff}
                        </span>
                      ))}
                      <span className="px-2 py-0.5 bg-teal-50 text-teal-800 text-[10px] font-semibold rounded">
                        {fac.evidence_quality.toUpperCase()} QUALITY
                      </span>
                    </div>

                    {/* Price Card */}
                    <div className="p-4 bg-slate-50 rounded-xl space-y-2 border border-slate-100">
                      <div className="flex items-baseline justify-between">
                        <span className="text-xs font-medium text-slate-500">Gross Typical Cost:</span>
                        <span className="text-lg font-bold text-slate-900">
                          {formatRupees(fac.typical_paise)}
                        </span>
                      </div>

                      <div className="flex items-center justify-between text-xs text-slate-500">
                        <span>Range:</span>
                        <span>{formatRupees(fac.lower_paise)} – {formatRupees(fac.upper_paise)}</span>
                      </div>

                      {/* Potential Scheme benefit if applied */}
                      {fac.potential_benefit_paise > 0 && (
                        <div className="pt-2 border-t border-slate-200/80 flex items-center justify-between text-xs text-emerald-700 font-semibold">
                          <span>Scheme Benefit:</span>
                          <span>- {formatRupees(fac.potential_benefit_paise)}</span>
                        </div>
                      )}

                      {fac.potential_benefit_paise > 0 && (
                        <div className="flex items-center justify-between text-xs text-slate-900 font-bold">
                          <span>Est. Out-of-Pocket:</span>
                          <span className="text-emerald-700">
                            {formatRupees(fac.estimated_out_of_pocket_paise)}
                          </span>
                        </div>
                      )}

                      {/* Budget check chip */}
                      <div className="pt-1 flex items-center justify-between text-[11px]">
                        <span className="text-slate-500">Budget Comparison:</span>
                        {isWithinBudget ? (
                          <span className="text-emerald-700 font-semibold flex items-center">
                            <CheckCircle2 className="w-3.5 h-3.5 mr-0.5" /> Within ₹{Math.round(budgetPaise/100).toLocaleString('en-IN')}
                          </span>
                        ) : (
                          <span className="text-amber-700 font-semibold flex items-center">
                            <AlertCircle className="w-3.5 h-3.5 mr-0.5" /> Exceeds by {formatRupees(fac.typical_paise - budgetPaise)}
                          </span>
                        )}
                      </div>
                    </div>

                    {/* Expandable Inclusions / Exclusions */}
                    <div>
                      <button
                        type="button"
                        onClick={() => setExpandedId(isExpanded ? null : fac.id)}
                        className="touch-target text-xs font-semibold text-teal-700 hover:text-teal-800 flex items-center space-x-1"
                      >
                        <span>{isExpanded ? 'Hide package breakdown' : 'View package inclusions & extras'}</span>
                        {isExpanded ? <ChevronUp className="w-3.5 h-3.5" /> : <ChevronDown className="w-3.5 h-3.5" />}
                      </button>

                      {isExpanded && (
                        <div className="mt-2 text-xs space-y-2 bg-white p-3 rounded-xl border border-slate-200">
                          <div>
                            <span className="font-semibold text-slate-700">Inclusions:</span>
                            <ul className="list-disc list-inside text-slate-600 mt-0.5 space-y-0.5">
                              {fac.inclusions.map((inc, i) => (
                                <li key={i}>{inc.replace(/_/g, ' ')}</li>
                              ))}
                            </ul>
                          </div>

                          {fac.exclusions.length > 0 && (
                            <div>
                              <span className="font-semibold text-rose-700">Exclusions:</span>
                              <ul className="list-disc list-inside text-slate-500 mt-0.5 space-y-0.5">
                                {fac.exclusions.map((exc, i) => (
                                  <li key={i}>{exc.replace(/_/g, ' ')}</li>
                                ))}
                              </ul>
                            </div>
                          )}
                        </div>
                      )}
                    </div>
                  </div>

                  {/* Primary Select Action */}
                  <div className="mt-5 pt-4 border-t border-slate-100">
                    <button
                      onClick={() => handleSelectFacility(fac)}
                      disabled={creatingCase}
                      className="touch-target w-full py-3 px-4 bg-teal-600 hover:bg-teal-700 text-white font-semibold text-xs sm:text-sm rounded-xl transition flex items-center justify-center space-x-2 disabled:opacity-50 shadow-xs"
                    >
                      <span>{creatingCase ? 'Creating plan...' : 'Select & Save Plan'}</span>
                      <ArrowRight className="w-4 h-4" />
                    </button>
                  </div>
                </div>
              );
            })}
          </div>
        )}
      </div>
    </div>
  );
};
