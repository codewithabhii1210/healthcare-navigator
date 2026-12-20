import React, { useState } from 'react';
import { useLanguage } from '../../i18n/LanguageContext';
import { apiRequest } from '../../lib/api';
import { VoiceField } from '../../components/VoiceField';
import {
  Stethoscope,
  Send,
  AlertCircle,
  ArrowRight,
  ShieldCheck,
  Bot,
  User as UserIcon,
} from 'lucide-react';

interface AssistantChatProps {
  onLaunchSearch: (specialtyCode?: string, serviceCode?: string) => void;
  onOpenEmergency: () => void;
}

interface Message {
  role: 'user' | 'assistant';
  content: string;
  isEmergency?: boolean;
  needsClarification?: boolean;
  actionButtonLabel?: string;
  specialtyCode?: string;
  serviceCode?: string;
}

export const AssistantChat: React.FC<AssistantChatProps> = ({ onLaunchSearch, onOpenEmergency }) => {
  const { language } = useLanguage();
  const [messages, setMessages] = useState<Message[]>([
    {
      role: 'assistant',
      content:
        language === 'hi'
          ? 'नमस्ते! मैं आपका स्थानीय स्वास्थ्य नेविगेटर सहायक हूँ। आप अपने लक्षण बता सकते हैं या किसी चिकित्सीय सेवा के बारे में पूछ सकते हैं। (उदा. "मेरे घुटने में तेज दर्द है" या "मोतियाबिंद का ऑपरेशन")'
          : 'Namaste! I am your local healthcare navigation assistant. You can describe your symptoms or ask about a medical service (e.g., "Severe knee pain when walking" or "Cataract surgery package").',
    },
  ]);
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(false);

  const handleSend = async () => {
    if (!input.trim() || loading) return;

    const userMsg = input.trim();
    setInput('');
    setMessages((prev) => [...prev, { role: 'user', content: userMsg }]);
    setLoading(true);

    try {
      const res = await apiRequest('/api/v1/assistant/chat', {
        method: 'POST',
        body: JSON.stringify({
          message: userMsg,
          language: language === 'hi' ? 'hi' : 'en',
        }),
      });

      if (res.data) {
        setMessages((prev) => [
          ...prev,
          {
            role: 'assistant',
            content: res.data.reply,
            isEmergency: res.data.is_emergency,
            needsClarification: res.data.needs_clarification,
            actionButtonLabel: res.data.action_button_label,
            specialtyCode: res.data.suggested_specialty_code,
            serviceCode: res.data.suggested_service_code,
          },
        ]);
      }
    } catch {
      setMessages((prev) => [
        ...prev,
        {
          role: 'assistant',
          content: 'Could not connect to clinical assistant. Please check your network or search directly.',
        },
      ]);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="max-w-4xl mx-auto px-4 py-8 space-y-6">
      {/* Header */}
      <div className="bg-white rounded-2xl p-6 border border-slate-200 shadow-xs flex items-start justify-between gap-4">
        <div className="flex items-center space-x-3">
          <div className="w-12 h-12 rounded-xl bg-teal-50 flex items-center justify-center text-teal-600">
            <Stethoscope className="w-6 h-6" />
          </div>
          <div>
            <h2 className="text-xl font-bold text-slate-900">
              {language === 'hi' ? 'क्लीनिकल नेविगेशन सहायक' : 'Clinical Navigation Assistant'}
            </h2>
            <p className="text-xs text-slate-500 mt-0.5">
              Bilingual symptom guidance grounded in Bhopal medical facilities.
            </p>
          </div>
        </div>

        <div className="hidden sm:flex items-center space-x-1.5 text-xs text-slate-500 bg-slate-50 px-3 py-1.5 rounded-xl border border-slate-200">
          <ShieldCheck className="w-4 h-4 text-teal-600 shrink-0" />
          <span>Informational only; does not diagnose.</span>
        </div>
      </div>

      {/* Chat messages viewport */}
      <div className="bg-white rounded-2xl border border-slate-200 shadow-xs p-4 sm:p-6 min-h-[380px] max-h-[500px] overflow-y-auto space-y-4">
        {messages.map((m, idx) => (
          <div
            key={idx}
            className={`flex items-start space-x-3 ${m.role === 'user' ? 'justify-end' : 'justify-start'}`}
          >
            {m.role === 'assistant' && (
              <div className="w-8 h-8 rounded-full bg-teal-100 flex items-center justify-center text-teal-700 shrink-0 mt-1">
                <Bot className="w-4 h-4" />
              </div>
            )}

            <div
              className={`max-w-lg rounded-2xl p-4 text-xs sm:text-sm leading-relaxed space-y-3 ${
                m.role === 'user'
                  ? 'bg-teal-600 text-white rounded-tr-xs'
                  : m.isEmergency
                  ? 'bg-rose-50 text-rose-900 border border-rose-200 rounded-tl-xs'
                  : 'bg-slate-50 text-slate-800 border border-slate-200/80 rounded-tl-xs'
              }`}
            >
              <p className="whitespace-pre-line">{m.content}</p>

              {/* Emergency button */}
              {m.isEmergency && (
                <button
                  onClick={onOpenEmergency}
                  className="touch-target w-full py-2.5 px-4 bg-rose-600 hover:bg-rose-700 text-white font-bold rounded-xl text-xs flex items-center justify-center space-x-2 shadow-xs transition"
                >
                  <AlertCircle className="w-4 h-4" />
                  <span>{m.actionButtonLabel || 'Open Emergency Care'}</span>
                </button>
              )}

              {/* Action button: launch filtered search */}
              {!m.isEmergency && m.actionButtonLabel && (
                <button
                  onClick={() => onLaunchSearch(m.specialtyCode, m.serviceCode)}
                  className="touch-target w-full py-2.5 px-4 bg-teal-600 hover:bg-teal-700 text-white font-semibold rounded-xl text-xs flex items-center justify-center space-x-1.5 shadow-xs transition"
                >
                  <span>{m.actionButtonLabel}</span>
                  <ArrowRight className="w-3.5 h-3.5" />
                </button>
              )}
            </div>

            {m.role === 'user' && (
              <div className="w-8 h-8 rounded-full bg-slate-200 flex items-center justify-center text-slate-700 shrink-0 mt-1">
                <UserIcon className="w-4 h-4" />
              </div>
            )}
          </div>
        ))}

        {loading && (
          <div className="flex items-center space-x-2 text-xs text-slate-400 italic pl-11">
            <span className="w-2 h-2 rounded-full bg-teal-500 animate-ping" />
            <span>Analyzing symptoms with local classifier...</span>
          </div>
        )}
      </div>

      {/* Input bar with VoiceField */}
      <div className="bg-white rounded-2xl p-3 border border-slate-200 shadow-xs flex items-center gap-2">
        <div className="flex-1">
          <VoiceField
            label="Speak or Type Your Medical Query / बोलकर या लिखकर पूछें"
            value={input}
            onChange={setInput}
            placeholder={
              language === 'hi'
                ? 'अपने लक्षण बताएं (उदा. घुटने में दर्द, मोतियाबिंद, एमआरआई)...'
                : 'Describe your symptoms or service (e.g. knee joint pain, cataract, MRI scan)...'
            }
          />
        </div>

        <button
          onClick={handleSend}
          disabled={!input.trim() || loading}
          className="touch-target self-end mb-1 p-3 bg-teal-600 hover:bg-teal-700 text-white rounded-xl disabled:opacity-50 transition shadow-xs"
          aria-label="Send message"
        >
          <Send className="w-4 h-4" />
        </button>
      </div>
    </div>
  );
};
