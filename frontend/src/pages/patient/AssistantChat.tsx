import React, { useEffect, useState } from 'react';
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
  History,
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

// One session id per browser tab — sent with every chat turn so the MongoDB
// secondary store can restore this conversation after a reload. Not an
// account identifier; it never leaves the device except as this opaque id.
const getSessionId = (): string => {
  try {
    let sid = sessionStorage.getItem('hcn_chat_session');
    if (!sid) {
      sid =
        typeof crypto !== 'undefined' && 'randomUUID' in crypto
          ? crypto.randomUUID()
          : `s-${Date.now()}-${Math.random().toString(36).slice(2, 10)}`;
      sessionStorage.setItem('hcn_chat_session', sid);
    }
    return sid;
  } catch {
    return 'ephemeral-session';
  }
};

export const AssistantChat: React.FC<AssistantChatProps> = ({ onLaunchSearch, onOpenEmergency }) => {
  const { language, t } = useLanguage();
  const [sessionId] = useState<string>(getSessionId);
  const [historyRestored, setHistoryRestored] = useState(false);
  const [messages, setMessages] = useState<Message[]>([
    {
      role: 'assistant',
      content: language === 'hi' ? t.asst_greeting_hi : t.asst_greeting_en,
    },
  ]);
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(false);

  // Restore persisted conversation (MongoDB secondary store) on mount.
  // Honest degradation: when history is unavailable the chat just starts fresh.
  useEffect(() => {
    let mounted = true;
    (async () => {
      try {
        const res = await apiRequest<{ messages: Message[]; store: string }>(
          `/api/v1/assistant/history/${sessionId}`
        );
        if (!mounted || !res.data || !Array.isArray(res.data.messages)) return;
        const stored = res.data.messages.filter((m) => m && m.content);
        if (stored.length === 0) return;
        setMessages([
          {
            role: 'assistant',
            content: language === 'hi' ? t.asst_greeting_hi : t.asst_greeting_en,
          },
          ...stored.map((m) => ({
            role: m.role === 'user' ? ('user' as const) : ('assistant' as const),
            content: m.content,
          })),
        ]);
        setHistoryRestored(true);
      } catch {
        // no history — start fresh, nothing to report
      }
    })();
    return () => {
      mounted = false;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [sessionId]);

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
          session_id: sessionId,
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
          content: t.asst_error,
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
              {t.asst_title}
            </h2>
            <p className="text-xs text-slate-500 mt-0.5">
              {t.asst_sub}
            </p>
          </div>
        </div>

        <div className="flex items-center gap-2">
          {historyRestored && (
            <div
              className="hidden sm:flex items-center space-x-1.5 text-xs text-teal-700 bg-teal-50 px-3 py-1.5 rounded-xl border border-teal-200"
              title={language === 'hi' ? 'MongoDB सेकेंडरी स्टोर से बहाल' : 'Restored from the MongoDB secondary store'}
            >
              <History className="w-3.5 h-3.5 shrink-0" />
              <span>{language === 'hi' ? 'बातचीत बहाल' : 'Restored'}</span>
            </div>
          )}

          <div className="hidden sm:flex items-center space-x-1.5 text-xs text-slate-500 bg-slate-50 px-3 py-1.5 rounded-xl border border-slate-200">
            <ShieldCheck className="w-4 h-4 text-teal-600 shrink-0" />
            <span>{t.asst_disclaimer}</span>
          </div>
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
            <span>{t.asst_loading}</span>
          </div>
        )}
      </div>

      {/* Input bar with VoiceField */}
      <form
        onSubmit={(e) => {
          e.preventDefault();
          handleSend();
        }}
        className="bg-white rounded-2xl p-3 border border-slate-200 shadow-xs flex items-center gap-2"
      >
        <div className="flex-1">
          <VoiceField
            label={t.asst_input_label}
            value={input}
            onChange={setInput}
            placeholder={language === 'hi' ? t.asst_placeholder_hi : t.asst_placeholder_en}
          />
        </div>

        <button
          type="submit"
          disabled={!input.trim() || loading}
          className="touch-target self-end mb-1 p-3 bg-teal-600 hover:bg-teal-700 text-white rounded-xl disabled:opacity-50 transition shadow-xs"
          aria-label={t.asst_send}
        >
          <Send className="w-4 h-4" />
        </button>
      </form>
    </div>
  );
};
