import React, { useState, useEffect, useRef } from 'react';
import { useLanguage } from '../i18n/LanguageContext';
import { Mic, MicOff, Check, RotateCcw, AlertCircle } from 'lucide-react';
import { apiRequest } from '../lib/api';

// Global listener mutex: only ONE field can listen at a time across the entire website
let globalActiveFieldId: string | null = null;
const globalListeners: Set<() => void> = new Set();

function notifyGlobalStateChange() {
  globalListeners.forEach((listener) => listener());
}

export interface VoiceFieldProps {
  id?: string;
  label: string;
  value: string | number;
  onChange: (val: any) => void;
  type?: 'text' | 'amount' | 'identifier' | 'textarea' | 'date';
  placeholder?: string;
  required?: boolean;
  disabled?: boolean;
  isSecret?: boolean; // If true, speech is strictly forbidden (e.g. passwords, PINs)
  className?: string;
  icon?: React.ReactNode;
}

export const VoiceField: React.FC<VoiceFieldProps> = ({
  id,
  label,
  value,
  onChange,
  type = 'text',
  placeholder,
  required = false,
  disabled = false,
  isSecret = false,
  className = '',
  icon,
}) => {
  const { language } = useLanguage();
  const fieldId = useRef(id || `vf-${Math.random().toString(36).substring(2, 9)}`).current;

  const [isListening, setIsListening] = useState(false);
  const [transcript, setTranscript] = useState('');
  const [showConfirmModal, setShowConfirmModal] = useState(false);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const [previousValue, setPreviousValue] = useState<string | number>(value);

  const recognitionRef = useRef<any>(null);

  // Subscribe to global mutex updates
  useEffect(() => {
    const handleGlobalUpdate = () => {
      if (globalActiveFieldId !== fieldId && isListening) {
        stopListening(false);
      }
    };
    globalListeners.add(handleGlobalUpdate);
    return () => {
      globalListeners.delete(handleGlobalUpdate);
      if (globalActiveFieldId === fieldId) {
        globalActiveFieldId = null;
      }
    };
  }, [fieldId, isListening]);

  const startListening = () => {
    if (isSecret || disabled) return;

    // Mutex: stop any other field currently listening
    globalActiveFieldId = fieldId;
    notifyGlobalStateChange();

    setErrorMessage(null);
    setPreviousValue(value);
    setTranscript('');

    const SpeechRecognition =
      (window as any).SpeechRecognition || (window as any).webkitSpeechRecognition;

    if (!SpeechRecognition) {
      // Fallback: prompt simulated / Vosk fallback dialog
      setErrorMessage(
        language === 'hi'
          ? 'ब्राउज़र में स्पीच उपलब्ध नहीं है। कृपया टाइप करें या स्थानीय इंजन का उपयोग करें।'
          : 'Speech recognition not supported in this browser. Please use keyboard entry.'
      );
      return;
    }

    try {
      const recognition = new SpeechRecognition();
      recognitionRef.current = recognition;
      recognition.continuous = false;
      recognition.interimResults = true;
      recognition.lang = language === 'hi' ? 'hi-IN' : 'en-IN';

      recognition.onstart = () => {
        setIsListening(true);
      };

      recognition.onresult = (event: any) => {
        const text = event.results[0][0].transcript;
        setTranscript(text);
      };

      recognition.onerror = (event: any) => {
        setIsListening(false);
        globalActiveFieldId = null;
        if (event.error === 'not-allowed') {
          setErrorMessage(
            language === 'hi'
              ? 'माइक्रोफ़ोन अनुमति अस्वीकृत। ब्राउज़र सेटिंग्स में अनुमति दें।'
              : 'Microphone permission denied. Please allow microphone access.'
          );
        } else {
          setErrorMessage(
            language === 'hi' ? 'आवाज़ पहचान में त्रुटि। कृपया पुनः प्रयास करें।' : 'Speech recognition error. Please retry.'
          );
        }
      };

      recognition.onend = () => {
        setIsListening(false);
        globalActiveFieldId = null;
        if (transcript) {
          setShowConfirmModal(true);
        }
      };

      recognition.start();
    } catch (e) {
      setIsListening(false);
      globalActiveFieldId = null;
      setErrorMessage('Could not initialize microphone.');
    }
  };

  const stopListening = (openModal = true) => {
    if (recognitionRef.current) {
      try {
        recognitionRef.current.stop();
      } catch {}
    }
    setIsListening(false);
    if (globalActiveFieldId === fieldId) {
      globalActiveFieldId = null;
    }
    if (openModal && transcript) {
      setShowConfirmModal(true);
    }
  };

  const handleApplyTranscript = async () => {
    if (!transcript) return;

    // Send to backend speech normalizer if it's an amount or identifier
    let finalValue: any = transcript;

    if (type === 'amount' || type === 'identifier') {
      try {
        const res = await apiRequest('/api/v1/speech/transcribe', {
          method: 'POST',
          body: JSON.stringify({
            text: transcript,
            field_type: type,
            language: language === 'hi' ? 'hi-IN' : 'en-IN',
          }),
        });
        if (res.data?.normalized) {
          finalValue = type === 'amount' && res.data.amount_rupees ? res.data.amount_rupees : res.data.normalized;
        }
      } catch {
        finalValue = transcript;
      }
    }

    onChange(finalValue);
    setShowConfirmModal(false);
    setTranscript('');
  };

  const handleUndo = () => {
    onChange(previousValue);
  };

  const micTooltip = language === 'hi' ? `${label} के लिए बोलें` : `Speak for ${label}`;

  return (
    <div className={`space-y-1.5 ${className}`}>
      {/* Label & Undo shortcut */}
      <div className="flex items-center justify-between text-xs font-semibold text-slate-700">
        <label htmlFor={fieldId}>{label}</label>
        {previousValue !== value && (
          <button
            type="button"
            onClick={handleUndo}
            className="text-[11px] text-teal-600 hover:text-teal-700 font-medium flex items-center space-x-1"
            title="Undo voice change"
          >
            <RotateCcw className="w-3 h-3" />
            <span>Undo</span>
          </button>
        )}
      </div>

      {/* Input container with accessible microphone button */}
      <div className="relative flex items-center">
        {icon && (
          <div className="absolute left-3 text-slate-400 pointer-events-none">
            {icon}
          </div>
        )}

        {type === 'textarea' ? (
          <textarea
            id={fieldId}
            value={value}
            onChange={(e) => onChange(e.target.value)}
            placeholder={placeholder}
            required={required}
            disabled={disabled}
            rows={3}
            className={`touch-target w-full text-sm bg-slate-50 border border-slate-200 rounded-xl focus:bg-white focus:outline-none focus:ring-2 focus:ring-teal-500 transition p-2.5 ${
              icon ? 'pl-9' : ''
            } pr-12`}
          />
        ) : (
          <input
            id={fieldId}
            type={type === 'amount' ? 'number' : type === 'date' ? 'date' : 'text'}
            value={value}
            onChange={(e) => onChange(e.target.value)}
            placeholder={placeholder}
            required={required}
            disabled={disabled}
            className={`touch-target w-full text-sm bg-slate-50 border border-slate-200 rounded-xl focus:bg-white focus:outline-none focus:ring-2 focus:ring-teal-500 transition py-2.5 ${
              icon ? 'pl-9' : 'pl-3'
            } pr-12`}
          />
        )}

        {/* Microphone Button - Strictly excluded on secret fields */}
        {!isSecret && (
          <div className="absolute right-1.5 flex items-center">
            <button
              type="button"
              onClick={isListening ? () => stopListening(true) : startListening}
              className={`touch-target p-2 rounded-lg transition flex items-center justify-center ${
                isListening
                  ? 'bg-rose-500 text-white animate-pulse shadow-sm'
                  : 'text-slate-400 hover:text-teal-600 hover:bg-slate-100'
              }`}
              title={micTooltip}
              aria-label={micTooltip}
            >
              {isListening ? <MicOff className="w-4 h-4" /> : <Mic className="w-4 h-4" />}
            </button>
          </div>
        )}
      </div>

      {/* Listening status pulse banner */}
      {isListening && (
        <div className="flex items-center space-x-2 text-xs text-teal-700 bg-teal-50 px-2.5 py-1.5 rounded-lg border border-teal-200 animate-pulse">
          <span className="w-2 h-2 rounded-full bg-teal-600" />
          <span>
            {language === 'hi' ? 'सुन रहे हैं... (बोलें और पूरा होने पर रोकें)' : 'Listening... (Speak now, then tap to stop)'}
          </span>
        </div>
      )}

      {/* Error display */}
      {errorMessage && (
        <div className="flex items-start space-x-1.5 text-xs text-rose-700 bg-rose-50 p-2 rounded-lg border border-rose-200">
          <AlertCircle className="w-3.5 h-3.5 mt-0.5 shrink-0" />
          <span>{errorMessage}</span>
        </div>
      )}

      {/* Confirmation & Editable Transcript Modal */}
      {showConfirmModal && (
        <div className="p-3 bg-white border-2 border-teal-500 rounded-xl shadow-lg space-y-2.5 mt-1.5">
          <div className="flex items-center justify-between text-xs">
            <span className="font-bold text-slate-800">
              {language === 'hi' ? 'पहचाना गया भाषण (पुष्टि करें):' : 'Speech Transcript (Review before use):'}
            </span>
            <span className="text-[10px] bg-teal-100 text-teal-800 px-1.5 py-0.5 rounded font-mono">
              {language === 'hi' ? 'hi-IN' : 'en-IN'}
            </span>
          </div>

          <input
            type="text"
            value={transcript}
            onChange={(e) => setTranscript(e.target.value)}
            className="touch-target w-full text-xs sm:text-sm p-2 bg-slate-50 border border-slate-300 rounded-lg focus:bg-white focus:outline-none focus:ring-2 focus:ring-teal-500"
          />

          <div className="flex items-center justify-end space-x-2 pt-1">
            <button
              type="button"
              onClick={() => { setShowConfirmModal(false); setTranscript(''); }}
              className="touch-target px-2.5 py-1 text-xs font-semibold text-slate-600 hover:text-slate-800 bg-slate-100 rounded-lg"
            >
              Cancel
            </button>
            <button
              type="button"
              onClick={startListening}
              className="touch-target px-2.5 py-1 text-xs font-semibold text-teal-700 hover:bg-teal-50 border border-teal-200 rounded-lg"
            >
              Retry
            </button>
            <button
              type="button"
              onClick={handleApplyTranscript}
              className="touch-target px-3 py-1 text-xs font-semibold text-white bg-teal-600 hover:bg-teal-700 rounded-lg shadow-xs flex items-center space-x-1"
            >
              <Check className="w-3.5 h-3.5" />
              <span>Apply</span>
            </button>
          </div>
        </div>
      )}
    </div>
  );
};
