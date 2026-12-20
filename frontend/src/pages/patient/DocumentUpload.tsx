import React, { useState } from 'react';
import { useLanguage } from '../../i18n/LanguageContext';
import { apiRequest } from '../../lib/api';
import {
  FileText,
  Upload,
  CheckCircle2,
  AlertCircle,
  HelpCircle,
  ArrowRight,
  ShieldCheck,
  Check,
  RotateCcw,
} from 'lucide-react';

interface DocumentUploadProps {
  onConfirmedService: (serviceCode: string) => void;
}

export const DocumentUpload: React.FC<DocumentUploadProps> = ({ onConfirmedService }) => {
  const { language } = useLanguage();
  const [file, setFile] = useState<File | null>(null);
  const [uploading, setUploading] = useState(false);
  const [docResult, setDocResult] = useState<any | null>(null);
  const [error, setError] = useState<string | null>(null);

  // Editable confirmed fields state
  const [confirmedService, setConfirmedService] = useState('ORTHO-TKR');
  const [tests, setTests] = useState<any[]>([]);
  const [medicines, setMedicines] = useState<any[]>([]);

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files && e.target.files[0]) {
      setFile(e.target.files[0]);
      setError(null);
    }
  };

  const handleUpload = async () => {
    if (!file) return;
    setUploading(true);
    setError(null);

    const formData = new FormData();
    formData.append('file', file);
    formData.append('file_type', 'prescription');

    try {
      const res = await apiRequest('/api/v1/documents/upload', {
        method: 'POST',
        body: formData,
      });

      if (res.data) {
        setDocResult(res.data);
        const extracted = res.data.extracted_fields || {};
        setTests(extracted.tests || []);
        setMedicines(extracted.medicines || []);
        if (extracted.recommended_services && extracted.recommended_services[0]) {
          setConfirmedService(extracted.recommended_services[0].code);
        }
      } else {
        setError(res.error || 'Failed to process document');
      }
    } catch (e: any) {
      setError(e?.message || 'Error uploading document');
    } finally {
      setUploading(false);
    }
  };

  const handleConfirmAndSearch = async () => {
    if (!docResult) return;

    try {
      await apiRequest(`/api/v1/documents/${docResult.id}/confirm`, {
        method: 'POST',
        body: JSON.stringify({
          confirmed_fields: {
            tests,
            medicines,
            confirmed_service_code: confirmedService,
          },
          confirmed_service_code: confirmedService,
        }),
      });

      onConfirmedService(confirmedService);
    } catch (e) {
      console.error(e);
      onConfirmedService(confirmedService);
    }
  };

  return (
    <div className="max-w-5xl mx-auto px-4 sm:px-6 lg:px-8 py-8 space-y-6">
      {/* Header */}
      <div className="bg-white rounded-2xl p-6 border border-slate-200 shadow-xs flex items-start justify-between gap-4">
        <div className="flex items-center space-x-3">
          <div className="w-12 h-12 rounded-xl bg-sky-50 flex items-center justify-center text-sky-600">
            <FileText className="w-6 h-6" />
          </div>
          <div>
            <h2 className="text-xl font-bold text-slate-900">
              {language === 'hi' ? 'दस्तावेज़ एवं पर्चा स्कैनर' : 'Medical Report & Prescription Review'}
            </h2>
            <p className="text-xs text-slate-500 mt-0.5">
              Extracts tests and procedures with page and snippet provenance for review before search.
            </p>
          </div>
        </div>

        <div className="hidden sm:flex items-center space-x-1.5 text-xs text-slate-500 bg-slate-50 px-3 py-1.5 rounded-xl border border-slate-200">
          <ShieldCheck className="w-4 h-4 text-teal-600 shrink-0" />
          <span>Local OCR processing; never shared externally without consent.</span>
        </div>
      </div>

      {!docResult ? (
        /* Upload Card */
        <div className="bg-white rounded-2xl border-2 border-dashed border-slate-300 p-8 sm:p-12 text-center space-y-4">
          <div className="w-16 h-16 rounded-full bg-slate-100 flex items-center justify-center text-slate-500 mx-auto">
            <Upload className="w-8 h-8" />
          </div>

          <div>
            <h3 className="font-bold text-base text-slate-800">
              {language === 'hi' ? 'अपनी रिपोर्ट या डॉक्टर का पर्चा अपलोड करें' : 'Upload prescription, discharge summary or lab report'}
            </h3>
            <p className="text-xs text-slate-500 mt-1">
              Supports authorized PDF, PNG, and JPG files (Maximum size: 10 MB).
            </p>
          </div>

          <div className="max-w-xs mx-auto">
            <input
              type="file"
              accept=".pdf,.png,.jpg,.jpeg"
              onChange={handleFileChange}
              className="touch-target block w-full text-xs text-slate-500 file:mr-4 file:py-2 file:px-4 file:rounded-xl file:border-0 file:text-xs file:font-semibold file:bg-teal-50 file:text-teal-700 hover:file:bg-teal-100 cursor-pointer"
            />
          </div>

          {error && (
            <div className="p-3 bg-rose-50 border border-rose-200 rounded-xl max-w-md mx-auto text-xs text-rose-800 flex items-center space-x-2">
              <AlertCircle className="w-4 h-4 text-rose-600 shrink-0" />
              <span>{error}</span>
            </div>
          )}

          {file && (
            <div className="pt-2">
              <button
                onClick={handleUpload}
                disabled={uploading}
                className="touch-target py-2.5 px-6 bg-teal-600 hover:bg-teal-700 text-white font-semibold rounded-xl text-xs sm:text-sm transition disabled:opacity-50 shadow-xs"
              >
                <span>{uploading ? 'Extracting text & readings...' : 'Extract & Review Readings'}</span>
              </button>
            </div>
          )}
        </div>
      ) : (
        /* Extraction Review & Grounded AI Summary View */
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
          {/* Left Column: Grounded AI Summary */}
          <div className="lg:col-span-5 space-y-4">
            <div className="bg-white rounded-2xl p-6 border border-slate-200 shadow-xs space-y-4">
              <span className="text-xs font-bold uppercase text-teal-600 tracking-wider">
                Grounded Document Summary / सारांश
              </span>

              {/* Reported facts */}
              <div>
                <h4 className="text-xs font-bold text-slate-900 mb-2">
                  Stated Clinical Facts / रिपोर्ट के मुख्य तथ्य:
                </h4>
                <ul className="space-y-1.5 text-xs text-slate-700">
                  {docResult.summary?.reported_facts?.map((f: string, i: number) => (
                    <li key={i} className="flex items-start space-x-2">
                      <CheckCircle2 className="w-3.5 h-3.5 text-emerald-600 shrink-0 mt-0.5" />
                      <span>{f}</span>
                    </li>
                  ))}
                </ul>
              </div>

              {/* Questions for doctor */}
              <div className="pt-3 border-t border-slate-100">
                <h4 className="text-xs font-bold text-slate-900 mb-2">
                  Questions to Ask Doctor / डॉक्टर से पूछने के सवाल:
                </h4>
                <ul className="space-y-1.5 text-xs text-slate-600">
                  {docResult.summary?.questions_to_ask_doctor?.map((q: string, i: number) => (
                    <li key={i} className="flex items-start space-x-2">
                      <HelpCircle className="w-3.5 h-3.5 text-sky-600 shrink-0 mt-0.5" />
                      <span>{q}</span>
                    </li>
                  ))}
                </ul>
              </div>
            </div>
          </div>

          {/* Right Column: Editable Readings with Provenance */}
          <div className="lg:col-span-7 space-y-4">
            <div className="bg-white rounded-2xl p-6 border border-slate-200 shadow-xs space-y-5">
              <div>
                <h3 className="font-bold text-base text-slate-900">
                  Confirm Extracted Information / जानकारी की पुष्टि करें
                </h3>
                <p className="text-xs text-slate-500 mt-0.5">
                  Only confirmed readings will be used to search hospital packages and transparent prices.
                </p>
              </div>

              {/* Confirmed procedure selection */}
              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">
                  Service / Procedure to Search
                </label>
                <select
                  value={confirmedService}
                  onChange={(e) => setConfirmedService(e.target.value)}
                  className="touch-target w-full p-2.5 bg-slate-50 border border-slate-200 rounded-xl text-xs sm:text-sm font-semibold text-slate-800 focus:bg-white focus:outline-none focus:ring-2 focus:ring-teal-500"
                >
                  <option value="ORTHO-TKR">Total Knee Replacement (Unilateral) / घुटना प्रत्यारोपण</option>
                  <option value="EYE-CATARACT-PHACO">Cataract Surgery (Phaco + Foldable IOL) / मोतियाबिंद ऑपरेशन</option>
                  <option value="DIAG-MRI-KNEE">MRI Scan — Knee Joint / एमआरआई स्कैन</option>
                  <option value="DIAG-CBC">Complete Blood Count (CBC) / सीबीसी जांच</option>
                </select>
              </div>

              {/* Tests with snippet provenance */}
              {tests.length > 0 && (
                <div className="space-y-2">
                  <span className="text-xs font-semibold text-slate-700">Prescribed Tests (With Source Snippet):</span>
                  <div className="space-y-2">
                    {tests.map((t, idx) => (
                      <div key={idx} className="p-3 bg-slate-50 rounded-xl border border-slate-200 text-xs space-y-1">
                        <div className="flex items-center justify-between font-semibold text-slate-800">
                          <span>{t.name}</span>
                          <span className="text-[10px] bg-slate-200 px-1.5 py-0.5 rounded">Page {t.page}</span>
                        </div>
                        <p className="text-slate-500 italic text-[11px]">"{t.snippet}"</p>
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {/* Action button */}
              <div className="pt-4 border-t border-slate-100 flex items-center justify-between gap-3">
                <button
                  type="button"
                  onClick={() => setDocResult(null)}
                  className="touch-target px-4 py-2.5 bg-slate-100 hover:bg-slate-200 text-slate-700 text-xs font-semibold rounded-xl transition flex items-center space-x-1"
                >
                  <RotateCcw className="w-3.5 h-3.5" />
                  <span>Scan Another</span>
                </button>

                <button
                  type="button"
                  onClick={handleConfirmAndSearch}
                  className="touch-target flex-1 py-3 px-4 bg-teal-600 hover:bg-teal-700 text-white font-semibold text-xs sm:text-sm rounded-xl transition flex items-center justify-center space-x-2 shadow-xs"
                >
                  <Check className="w-4 h-4" />
                  <span>Confirm Readings & Search Care</span>
                  <ArrowRight className="w-4 h-4" />
                </button>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
