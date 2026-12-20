import React, { useState, useEffect, useRef } from 'react';
import { useLanguage } from '../i18n/LanguageContext';
import { Mic, MicOff, RotateCcw, AlertCircle } from 'lucide-react';
import { apiRequest } from '../lib/api';

// Global listener mutex: only ONE field can listen at a time across the entire website
let globalActiveFieldId: string | null = null;
const globalListeners: Set<() => void> = new Set();

function notifyGlobalStateChange() {
  globalListeners.forEach((listener) => listener());
}

export interface VoiceFieldProps {
  id?: string;
  label?: string;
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
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const [previousValue, setPreviousValue] = useState<string | number>(value);

  const recognitionRef = useRef<any>(null);
  const transcriptRef = useRef<string>('');

  // Subscribe to global mutex updates
  useEffect(() => {
    const handleGlobalUpdate = () => {
      if (globalActiveFieldId !== fieldId && isListening) {
        stopListening();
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

  const normalizeSpokenText = async (rawText: string) => {
    if (!rawText.trim()) return;
    if (type === 'amount' || type === 'identifier') {
      try {
        const res = await apiRequest('/api/v1/speech/transcribe', {
          method: 'POST',
          body: JSON.stringify({
            text: rawText,
            field_type: type,
            language: language === 'hi' ? 'hi-IN' : 'en-IN',
          }),
        });
        if (res.data?.normalized) {
          const finalVal =
            type === 'amount' && res.data.amount_rupees
              ? res.data.amount_rupees
              : res.data.normalized;
          onChange(finalVal);
          return;
        }
      } catch {
        // Fallback to raw text
      }
    }
    onChange(rawText);
  };

  const startListening = () => {
    if (isSecret || disabled) return;

    // Mutex: stop any other field currently listening
    globalActiveFieldId = fieldId;
    notifyGlobalStateChange();

    setErrorMessage(null);
    setPreviousValue(value);
    setTranscript('');
    transcriptRef.current = '';

    const SpeechRecognition =
      (window as any).SpeechRecognition || (window as any).webkitSpeechRecognition;

    if (!SpeechRecognition) {
      setErrorMessage(
        language === 'hi'
          ? 'ब्राउज़र में स्पीच उपलब्ध नहीं है। कृपया लिखकर दर्ज करें।'
          : 'Speech recognition not supported in this browser. Please type directly.'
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
        transcriptRef.current = text;
        setTranscript(text);
        // Real-time update into the field
        onChange(text);
      };

      recognition.onerror = (event: any) => {
        setIsListening(false);
        globalActiveFieldId = null;
        if (event.error === 'not-allowed') {
          setErrorMessage(
            language === 'hi'
              ? 'माइक्रोफ़ोन अनुमति अस्वीकृत। कृपया ब्राउज़र में अनुमति दें।'
              : 'Microphone permission denied. Please allow microphone access.'
          );
        } else if (event.error !== 'no-speech') {
          setErrorMessage(
            language === 'hi'
              ? 'आवाज़ पहचान में समस्या। कृपया पुनः प्रयास करें।'
              : 'Speech recognition error. Please retry.'
          );
        }
      };

      recognition.onend = () => {
        setIsListening(false);
        globalActiveFieldId = null;
        if (transcriptRef.current) {
          normalizeSpokenText(transcriptRef.current);
        }
      };

      recognition.start();
    } catch {
      setIsListening(false);
      globalActiveFieldId = null;
      setErrorMessage(
        language === 'hi'
          ? 'माइक्रोफ़ोन शुरू नहीं हो सका।'
          : 'Could not initialize microphone.'
      );
    }
  };

  const stopListening = () => {
    if (recognitionRef.current) {
      try {
        recognitionRef.current.stop();
      } catch {}
    }
    setIsListening(false);
    if (globalActiveFieldId === fieldId) {
      globalActiveFieldId = null;
    }
    if (transcriptRef.current) {
      normalizeSpokenText(transcriptRef.current);
    }
  };

  const handleUndo = () => {
    onChange(previousValue);
  };

  const micTooltip = language === 'hi' ? `${label || 'इनपुट'} के लिए बोलें` : `Speak for ${label || 'input'}`;

  return (
    <div className={`space-y-1.5 ${className}`}>
      {/* Label & Undo shortcut */}
      {label && (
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
      )}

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
              onClick={isListening ? stopListening : startListening}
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
            {language === 'hi'
              ? 'सुन रहे हैं... (बोलें, पूरा होने पर स्वतः दर्ज होगा)'
              : 'Listening... (Speak now, will auto-record)'}
          </span>
          {transcript && <span className="font-semibold text-slate-800 italic ml-1">"{transcript}"</span>}
        </div>
      )}

      {/* Error display */}
      {errorMessage && (
        <div className="flex items-start space-x-1.5 text-xs text-rose-700 bg-rose-50 p-2 rounded-lg border border-rose-200">
          <AlertCircle className="w-3.5 h-3.5 mt-0.5 shrink-0" />
          <span>{errorMessage}</span>
        </div>
      )}
    </div>
  );
};
