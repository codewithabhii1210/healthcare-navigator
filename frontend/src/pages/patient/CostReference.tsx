import React, { useEffect, useState } from 'react';
import { useLanguage } from '../../i18n/LanguageContext';
import { apiRequest } from '../../lib/api';
import { VoiceField } from '../../components/VoiceField';
import {
  Calculator,
  Info,
  AlertTriangle,
  ExternalLink,
  Search,
  Loader2,
} from 'lucide-react';

// ---------------------------------------------------------------------------
// Types matching /api/v1/ml1/*
// ---------------------------------------------------------------------------
interface CatalogItem {
  code: number;
  en: string;
  hi: string;
}

interface FeatureCatalog {
  source: string;
  source_url: string;
  sector: CatalogItem[];
  sex: CatalogItem[];
  facility_category: CatalogItem[];
  ward_category: CatalogItem[];
  place_of_hospitalisation: CatalogItem[];
  state_code: CatalogItem[];
}

interface Readiness {
  trained: boolean;
  released: boolean;
  available: boolean;
  interval_level: number | null;
  model_version: string | null;
  price_year: number | null;
  source: string;
  rows_tested: number | null;
  test_mae_inr: number | null;
  test_coverage: number | null;
  reason: string | null;
  reason_hi: string | null;
}

interface EstimateResult {
  status: 'ok' | 'unavailable';
  lower_inr: number | null;
  typical_inr: number | null;
  upper_inr: number | null;
  interval_level: number | null;
  model_version: string | null;
  price_year: number | null;
  scope: string | null;
  source: string | null;
  abstained: boolean | null;
  abstain_reason: string | null;
  unseen_categories: string[] | null;
  note: string | null;
  reason: string | null;
  reason_hi: string | null;
}

const inr = (n: number) =>
  new Intl.NumberFormat('en-IN', {
    style: 'currency',
    currency: 'INR',
    maximumFractionDigits: 0,
  }).format(n);

const SELECT_CLASS =
  'touch-target w-full p-2.5 bg-slate-50 border border-slate-200 rounded-xl focus:bg-white focus:outline-none focus:ring-2 focus:ring-teal-500 text-sm';

export const CostReference: React.FC<{ onOpenDiscovery: () => void }> = ({
  onOpenDiscovery,
}) => {
  const { language } = useLanguage();
  const isHi = language === 'hi';

  const [catalog, setCatalog] = useState<FeatureCatalog | null>(null);
  const [readiness, setReadiness] = useState<Readiness | null>(null);

  // form state
  const [age, setAge] = useState('');
  const [sex, setSex] = useState(1);
  const [sector, setSector] = useState(1);
  const [stateCode, setStateCode] = useState(23); // Madhya Pradesh (DDI code)
  const [facility, setFacility] = useState(3);
  const [ward, setWard] = useState(0);
  const [place, setPlace] = useState<number>(1);

  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState<EstimateResult | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let mounted = true;
    (async () => {
      const [cat, ready] = await Promise.all([
        apiRequest<FeatureCatalog>('/api/v1/ml1/feature-catalog'),
        apiRequest<Readiness>('/api/v1/ml1/readiness'),
      ]);
      if (!mounted) return;
      if (cat.data) setCatalog(cat.data);
      if (ready.data) setReadiness(ready.data);
    })();
    return () => {
      mounted = false;
    };
  }, []);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    const ageNum = parseInt(String(age).replace(/\D/g, ''), 10);
    if (!ageNum || ageNum < 0 || ageNum > 120) {
      setError(
        isHi
          ? 'कृपया 0 से 120 के बीच सही उम्र लिखें या बोलें।'
          : 'Please enter or speak a valid age between 0 and 120.'
      );
      return;
    }
    setError(null);
    setLoading(true);
    setResult(null);
    try {
      const { data, error: err } = await apiRequest<EstimateResult>(
        '/api/v1/ml1/estimate',
        {
          method: 'POST',
          body: JSON.stringify({
            age: ageNum,
            sex,
            sector,
            state_code: stateCode,
            facility_category: facility,
            ward_category: ward,
            place_of_hospitalisation: place,
            lang: isHi ? 'hi' : 'en',
          }),
        }
      );
      if (err || !data) {
        setError(err || (isHi ? 'सर्वर से जवाब नहीं मिला।' : 'No response from server.'));
        return;
      }
      setResult(data);
    } finally {
      setLoading(false);
    }
  };

  const label = (en: string, hi: string) => (isHi ? hi : en);

  // ---- band geometry (lower -> 0%, upper -> 100%) ----
  const band =
    result && result.status === 'ok' && result.upper_inr != null
      ? (() => {
          const lo = result.lower_inr ?? 0;
          const hiV = result.upper_inr ?? 0;
          const typ = result.typical_inr ?? 0;
          const span = Math.max(hiV - lo, 1);
          return {
            lo,
            hi: hiV,
            typ,
            typPct: Math.min(100, Math.max(0, ((typ - lo) / span) * 100)),
          };
        })()
      : null;

  return (
    <div className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 py-6 sm:py-8 space-y-6">
      {/* Heading */}
      <div className="bg-white rounded-2xl border border-slate-200 p-5 sm:p-6 shadow-xs space-y-2">
        <div className="flex items-center space-x-3">
          <div className="w-11 h-11 rounded-xl bg-teal-100 flex items-center justify-center text-teal-700">
            <Calculator className="w-6 h-6" />
          </div>
          <div>
            <h2 className="text-lg sm:text-xl font-extrabold text-slate-900">
              {label(
                'What might a similar hospital stay cost?',
                'मिलता-जुलता अस्पताल भर्ती खर्च कितना हो सकता है?'
              )}
            </h2>
            <p className="text-xs sm:text-sm text-slate-500">
              {label(
                'A population-level estimate with an honest uncertainty band — not a hospital quote.',
                'आबादी-स्तर का अनुमान, ईमानदार अनिश्चितता बैंड के साथ — अस्पताल का कोट नहीं।'
              )}
            </p>
          </div>
        </div>
      </div>

      {/* Readiness status — always visible, never hidden */}
      {readiness && (
        <div
          className={`rounded-2xl p-4 sm:p-5 border-2 flex items-start space-x-3 text-sm ${
            readiness.available
              ? 'bg-emerald-50 border-emerald-300 text-emerald-900'
              : 'bg-amber-50 border-amber-300 text-amber-950'
          }`}
        >
          <Info className="w-5 h-5 shrink-0 mt-0.5" />
          <div className="space-y-1">
            <p className="font-bold">
              {readiness.available
                ? label(
                    `Model ready: ${readiness.model_version ?? ''} · ${
                      Math.round((readiness.interval_level ?? 0.8) * 100)
                    }% interval`,
                    `मॉडल तैयार: ${readiness.model_version ?? ''} · ${Math.round(
                      (readiness.interval_level ?? 0.8) * 100
                    )}% अंतराल`
                  )
                : label(
                    'ML model not available yet — no estimate will be invented.',
                    'ML मॉडल अभी उपलब्ध नहीं — कोई अनुमान गढ़ा नहीं जाएगा।'
                  )}
            </p>
            <p className="text-xs leading-relaxed">
              {isHi ? readiness.reason_hi || readiness.reason : readiness.reason || readiness.reason_hi}
            </p>
            <a
              href={readiness.source}
              target="_blank"
              rel="noreferrer"
              className="inline-flex items-center space-x-1 text-xs font-semibold underline"
            >
              <span>{label('Data source (NSS survey)', 'डेटा स्रोत (NSS सर्वेक्षण)')}</span>
              <ExternalLink className="w-3 h-3" />
            </a>
          </div>
        </div>
      )}

      {/* Input form */}
      <form
        onSubmit={handleSubmit}
        className="bg-white rounded-2xl border border-slate-200 p-5 sm:p-6 shadow-xs space-y-4"
      >
        <h3 className="font-bold text-sm sm:text-base text-slate-800">
          {label('Your details (only what is known before admission)', 'आपकी जानकारी (सिर्फ भर्ती से पहले वाली)')}
        </h3>

        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4 text-xs">
          <div>
            <label className="block font-semibold text-slate-700 mb-1">
              {label('Age (years)', 'उम्र (वर्ष)')}
            </label>
            <VoiceField
              value={age}
              onChange={setAge}
              placeholder={label('e.g. 45', 'जैसे 45')}
            />
          </div>

          <div>
            <label className="block font-semibold text-slate-700 mb-1">{label('Sex', 'लिंग')}</label>
            <select value={sex} onChange={(e) => setSex(Number(e.target.value))} className={SELECT_CLASS}>
              {(catalog?.sex ?? [{ code: 1, en: 'Male', hi: 'पुरुष' }, { code: 2, en: 'Female', hi: 'महिला' }]).map(
                (o) => (
                  <option key={o.code} value={o.code}>
                    {isHi ? o.hi : o.en}
                  </option>
                )
              )}
            </select>
          </div>

          <div>
            <label className="block font-semibold text-slate-700 mb-1">{label('Area', 'क्षेत्र')}</label>
            <select value={sector} onChange={(e) => setSector(Number(e.target.value))} className={SELECT_CLASS}>
              {(catalog?.sector ?? [{ code: 1, en: 'Rural', hi: 'ग्रामीण' }, { code: 2, en: 'Urban', hi: 'शहरी' }]).map(
                (o) => (
                  <option key={o.code} value={o.code}>
                    {isHi ? o.hi : o.en}
                  </option>
                )
              )}
            </select>
          </div>

          <div>
            <label className="block font-semibold text-slate-700 mb-1">{label('State / UT', 'राज्य / केंद्र शासित प्रदेश')}</label>
            <select
              value={stateCode}
              onChange={(e) => setStateCode(Number(e.target.value))}
              className={SELECT_CLASS}
            >
              {(catalog?.state_code ?? [{ code: 23, en: 'Madhya Pradesh', hi: 'मध्य प्रदेश' }]).map((o) => (
                <option key={o.code} value={o.code}>
                  {isHi ? o.hi : o.en}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label className="block font-semibold text-slate-700 mb-1">
              {label('Hospital type', 'अस्पताल का प्रकार')}
            </label>
            <select
              value={facility}
              onChange={(e) => setFacility(Number(e.target.value))}
              className={SELECT_CLASS}
            >
              {(catalog?.facility_category ?? [{ code: 3, en: 'Private hospital', hi: 'प्राइवेट अस्पताल' }]).map(
                (o) => (
                  <option key={o.code} value={o.code}>
                    {isHi ? o.hi : o.en}
                  </option>
                )
              )}
            </select>
          </div>

          <div>
            <label className="block font-semibold text-slate-700 mb-1">{label('Ward', 'वार्ड')}</label>
            <select value={ward} onChange={(e) => setWard(Number(e.target.value))} className={SELECT_CLASS}>
              <option value={0}>{label('Not decided yet', 'अभी तय नहीं')}</option>
              {(catalog?.ward_category ?? []).map((o) => (
                <option key={o.code} value={o.code}>
                  {isHi ? o.hi : o.en}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label className="block font-semibold text-slate-700 mb-1">
              {label('Where will treatment be?', 'इलाज कहाँ होगा?')}
            </label>
            <select
              value={place}
              onChange={(e) => setPlace(Number(e.target.value))}
              className={SELECT_CLASS}
            >
              {(catalog?.place_of_hospitalisation ?? []).map((o) => (
                <option key={o.code} value={o.code}>
                  {isHi ? o.hi : o.en}
                </option>
              ))}
            </select>
          </div>
        </div>

        {error && (
          <p className="text-xs font-semibold text-rose-600 bg-rose-50 border border-rose-200 rounded-xl p-3">
            {error}
          </p>
        )}

        <button
          type="submit"
          disabled={loading}
          className="touch-target w-full sm:w-auto py-3 px-6 bg-teal-600 hover:bg-teal-700 disabled:opacity-60 text-white text-sm font-bold rounded-xl transition flex items-center justify-center space-x-2"
        >
          {loading ? <Loader2 className="w-4 h-4 animate-spin" /> : <Calculator className="w-4 h-4" />}
          <span>{label('Estimate the cost band', 'खर्च बैंड का अनुमान लगाएं')}</span>
        </button>
      </form>

      {/* Result */}
      {result && result.status === 'unavailable' && (
        <div className="bg-amber-50 border-2 border-amber-300 rounded-2xl p-5 sm:p-6 space-y-3">
          <div className="flex items-start space-x-3">
            <AlertTriangle className="w-5 h-5 text-amber-700 shrink-0 mt-0.5" />
            <div className="space-y-2 text-sm text-amber-950">
              <p className="font-bold">
                {label('No estimate can be shown right now', 'अभी कोई अनुमान नहीं दिखाया जा सकता')}
              </p>
              <p className="leading-relaxed">
                {isHi ? result.reason_hi || result.reason : result.reason || result.reason_hi}
              </p>
              <p className="text-xs leading-relaxed">
                {label(
                  'We do not invent numbers. The model trains only on authorized survey data (NSS microdata). Meanwhile you can see real published hospital tariffs.',
                  'हम आँकड़े गढ़ते नहीं। मॉडल केवल अधिकृत सर्वेक्षण डेटा (NSS) पर प्रशिक्षित होता है। तब तक अस्पतालों की प्रकाशित असली दरें देखें।'
                )}
              </p>
              <button
                onClick={onOpenDiscovery}
                className="touch-target inline-flex items-center space-x-1.5 py-2.5 px-4 bg-amber-700 hover:bg-amber-800 text-white text-xs font-bold rounded-xl"
              >
                <Search className="w-3.5 h-3.5" />
                <span>{label('See real published tariffs', 'असली प्रकाशित दरें देखें')}</span>
              </button>
            </div>
          </div>
        </div>
      )}

      {result && result.status === 'ok' && band && (
        <div className="bg-white rounded-2xl border-2 border-teal-500 p-5 sm:p-6 shadow-sm space-y-5">
          <div className="flex flex-wrap items-baseline justify-between gap-2">
            <div>
              <p className="text-xs font-bold uppercase tracking-wider text-teal-700">
                {label('Typical cost', 'सामान्य खर्च')}
              </p>
              <p className="text-3xl sm:text-4xl font-extrabold text-slate-900">
                {inr(band.typ)}
              </p>
            </div>
            <div className="text-right">
              <p className="text-xs font-semibold text-slate-500">
                {label('Likely range', 'संभावित दायरा')}
              </p>
              <p className="text-base sm:text-lg font-bold text-slate-700">
                {inr(band.lo)} – {inr(band.hi)}
              </p>
            </div>
          </div>

          {/* Visual band */}
          <div className="space-y-1.5">
            <div className="relative h-8 bg-slate-100 rounded-full overflow-hidden border border-slate-200">
              <div className="absolute inset-y-0 left-0 right-0 bg-gradient-to-r from-teal-100 via-teal-200 to-teal-300" />
              <div
                className="absolute top-0 bottom-0 w-0.5 bg-teal-700"
                style={{ left: `${band.typPct}%` }}
                aria-hidden
              />
            </div>
            <div className="flex justify-between text-[11px] font-semibold text-slate-500">
              <span>{inr(band.lo)}</span>
              <span className="text-teal-700">{inr(band.typ)}</span>
              <span>{inr(band.hi)}</span>
            </div>
          </div>

          <p className="text-xs text-slate-600 bg-slate-50 border border-slate-200 rounded-xl p-3 leading-relaxed">
            {label(
              `${Math.round(((result.interval_level ?? 0.8) * 100))}% of similar cases fall inside this band. This is an indicative population-level estimate for one stay — not a hospital's bill and not a scheme quote.`,
              `मिलते-जुलते ${Math.round(((result.interval_level ?? 0.8) * 100))}% मामले इसी दायरे में आते हैं। यह एक भर्ती का आबादी-स्तर का संकेतक अनुमान है — अस्पताल का बिल या योजना कोट नहीं।`
            )}
          </p>

          {result.abstained && result.abstain_reason && (
            <p className="text-xs font-semibold text-amber-800 bg-amber-50 border border-amber-200 rounded-xl p-3">
              ⚠ {result.abstain_reason}
            </p>
          )}

          {result.unseen_categories && result.unseen_categories.length > 0 && (
            <p className="text-xs text-slate-500">
              {label('Note: some inputs were outside the training data: ', 'नोट: कुछ इनपुट प्रशिक्षण डेटा से बाहर थे: ')}
              {result.unseen_categories.join(', ')}
            </p>
          )}

          <div className="flex flex-wrap gap-x-5 gap-y-1 text-[11px] text-slate-500">
            <span>
              {label('मॉडल', 'Model')}: <b>{result.model_version}</b>
            </span>
            {result.price_year != null && (
              <span>
                {label('मूल्य वर्ष', 'Price year')}: <b>{result.price_year}</b>
              </span>
            )}
            <span>{result.scope}</span>
            {result.source && (
              <a href={result.source} target="_blank" rel="noreferrer" className="underline inline-flex items-center space-x-1">
                <span>{label('स्रोत', 'Source')}</span>
                <ExternalLink className="w-3 h-3" />
              </a>
            )}
          </div>

          <p className="text-[11px] text-slate-400">{result.note}</p>
        </div>
      )}
    </div>
  );
};

export default CostReference;
