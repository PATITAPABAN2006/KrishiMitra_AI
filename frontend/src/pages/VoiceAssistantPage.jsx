import { useCallback, useEffect, useRef, useState } from "react";
import { AnimatePresence, motion } from "framer-motion";
import {
  base64ToAudioUrl,
  getConversationDetail,
  listConversations,
  sendChatMessage,
  sendVoiceTurn,
} from "../services/assistantService";

const LANGUAGES = [
  { code: "od", label: "ଓଡ଼ିଆ", subLabel: "Odia", placeholder: "ଓଡ଼ିଆରେ ପ୍ରଶ୍ନ ଲେଖନ୍ତୁ କିମ୍ବା ମାଇକ୍ ଦବାନ୍ତୁ..." },
  { code: "hi", label: "हिन्दी", subLabel: "Hindi", placeholder: "हिन्दी में प्रश्न लिखें या माइक दबाएँ..." },
  { code: "en", label: "English", subLabel: "India", placeholder: "Ask about schemes, eligibility, or stopped money..." },
];

const STATUS_FLAGS = [
  { flag: "NPCI_DBT_INACTIVE", label: "NPCI DBT Mapper Inactive" },
  { flag: "E_KYC_PENDING", label: "e-KYC Pending" },
  { flag: "LAND_SEEDING_NO", label: "Land Seeding: NO" },
  { flag: "FTO_NOT_GENERATED", label: "FTO Not Generated" },
  { flag: "NAME_MISMATCH", label: "Name Mismatch" },
];

const WAVE_BARS = [24, 48, 72, 56, 88, 64, 96, 50, 78, 86, 54, 90, 62, 74, 42, 68];

const PROVIDER_BADGE = {
  cartesia: "border-amber-400/40 bg-amber-400/15 text-amber-200",
  "edge-tts": "border-sky-400/40 bg-sky-400/15 text-sky-200",
  "groq-whisper": "border-emerald-400/40 bg-emerald-400/15 text-emerald-200",
  mock: "border-white/20 bg-white/10 text-zinc-200",
  gemini: "border-teal-400/40 bg-teal-400/15 text-teal-200",
};

let tempMsgSeq = 0;
function nextTempMsgId(prefix) {
  tempMsgSeq += 1;
  return `${prefix}-${tempMsgSeq}`;
}

function formatSeconds(totalSeconds) {
  const mins = String(Math.floor(totalSeconds / 60)).padStart(2, "0");
  const secs = String(totalSeconds % 60).padStart(2, "0");
  return `${mins}:${secs}`;
}

function getPreferredMimeType() {
  if (typeof window === "undefined" || !window.MediaRecorder) return "";
  const candidates = ["audio/webm;codecs=opus", "audio/webm", "audio/ogg", "audio/mp4"];
  return candidates.find((type) => window.MediaRecorder.isTypeSupported?.(type)) || "";
}

function mimeToExtension(mimeType) {
  if (mimeType.includes("ogg")) return "ogg";
  if (mimeType.includes("mp4") || mimeType.includes("m4a")) return "m4a";
  if (mimeType.includes("wav")) return "wav";
  return "webm";
}

function FixItCard({ card, language }) {
  if (!card) return null;
  return (
    <div
      aria-label="Fix-It action card"
      className="mt-3 rounded-2xl border border-amber-400/35 bg-amber-500/10 p-4 text-left text-xs text-amber-50 backdrop-blur-md"
    >
      <div className="flex flex-wrap items-center justify-between gap-2">
        <span className="font-bold text-amber-200">Fix-It Action Card</span>
        <span className="rounded-md border border-amber-300/30 bg-amber-400/20 px-2 py-0.5 text-[10px] font-bold uppercase tracking-wider text-amber-100">
          {card.flag}
        </span>
      </div>
      <p className="mt-2 font-semibold text-white">{card.title}</p>
      {language === "od" && card.reason_od ? (
        <p className="mt-1.5 text-amber-200">{card.reason_od}</p>
      ) : language === "hi" && card.reason_hi ? (
        <p className="mt-1.5 text-amber-100/95">{card.reason_hi}</p>
      ) : (
        <p className="mt-1 text-amber-100/90">{card.reason}</p>
      )}
      <p className="mt-2 text-zinc-200">
        <strong className="text-amber-200">Where to visit:</strong> {card.where_to_visit}
      </p>
      {card.documents_to_carry?.length > 0 && (
        <div className="mt-2">
          <strong className="text-amber-200">Documents to carry:</strong>
          <ul className="mt-1 list-disc space-y-0.5 pl-4 text-zinc-200">
            {card.documents_to_carry.map((doc) => (
              <li key={doc}>{doc}</li>
            ))}
          </ul>
        </div>
      )}
      {card.official_source_url && (
        <a
          href={card.official_source_url}
          target="_blank"
          rel="noopener noreferrer"
          referrerPolicy="no-referrer"
          className="mt-2.5 inline-flex items-center gap-1 font-semibold text-amber-300 hover:underline"
        >
          Open Official Portal ↗
        </a>
      )}
    </div>
  );
}

function BenefitSummaryCard({ total, potential, breakdown, extraSupports }) {
  if (total == null && (!breakdown || breakdown.length === 0)) return null;
  return (
    <div
      aria-label="Benefit maximizer summary"
      className="mt-3 rounded-2xl border border-emerald-400/35 bg-emerald-500/10 p-4 text-left text-xs text-emerald-50 backdrop-blur-md"
    >
      <div className="flex flex-wrap items-baseline justify-between gap-2">
        <span className="font-bold uppercase tracking-wider text-emerald-200">
          Combined Annual Cash Estimate
        </span>
        <span className="text-xl font-extrabold text-emerald-300">
          ₹{Number(total || 0).toLocaleString("en-IN")}/yr
        </span>
      </div>
      {potential > 0 && (
        <p className="mt-1 text-emerald-100/80">
          Up to <strong className="text-amber-200">₹{Number(potential).toLocaleString("en-IN")}</strong> more pending verification/missing details.
        </p>
      )}
      <div className="mt-3 space-y-1.5">
        {breakdown.map((row) => (
          <div
            key={row.scheme_slug}
            className="flex items-center justify-between gap-2 rounded-lg bg-black/25 px-3 py-1.5"
          >
            <div className="min-w-0">
              <span className="font-medium text-white">{row.scheme_name}</span>
              <span className="ml-2 text-[10px] text-zinc-400">{row.status.replaceAll("_", " ")}</span>
            </div>
            <span className="shrink-0 font-semibold text-emerald-200">
              {row.annual_amount_inr != null
                ? `₹${Number(row.annual_amount_inr).toLocaleString("en-IN")}`
                : "Insurance"}
            </span>
          </div>
        ))}
      </div>
      {extraSupports?.length > 0 && (
        <p className="mt-2 text-[11px] text-teal-200">
          Also eligible (non-cash): {extraSupports.map((s) => s.scheme_name).join(", ")}
        </p>
      )}
    </div>
  );
}

export default function VoiceAssistantPage() {
  const [language, setLanguage] = useState("od");
  const [autoSpeak, setAutoSpeak] = useState(true);
  const [conversationId, setConversationId] = useState(null);
  const [conversations, setConversations] = useState([]);
  const [messages, setMessages] = useState([]);
  const [inputText, setInputText] = useState("");
  const [showFlags, setShowFlags] = useState(false);

  const [isRecording, setIsRecording] = useState(false);
  const [recordingSeconds, setRecordingSeconds] = useState(0);
  const [isThinking, setIsThinking] = useState(false);
  const [isSpeaking, setIsSpeaking] = useState(false);
  const [error, setError] = useState("");

  const mediaRecorderRef = useRef(null);
  const streamRef = useRef(null);
  const chunksRef = useRef([]);
  const timerRef = useRef(null);
  const audioElRef = useRef(null);
  const createdUrlsRef = useRef([]);
  const messagesEndRef = useRef(null);
  const fileInputRef = useRef(null);

  const activeLang = LANGUAGES.find((item) => item.code === language) || LANGUAGES[0];
  const isWaveActive = isRecording || isThinking || isSpeaking;

  const loadConversations = useCallback(async () => {
    try {
      const data = await listConversations();
      setConversations(Array.isArray(data) ? data : []);
    } catch {
      // Keep UI responsive if list refresh temporarily fails.
    }
  }, []);

  useEffect(() => {
    let active = true;
    const createdUrls = createdUrlsRef.current;

    async function init() {
      try {
        const data = await listConversations();
        if (active && Array.isArray(data)) setConversations(data);
      } catch {
        // Ignore initial load hiccup.
      }
    }
    init();

    return () => {
      active = false;
      if (timerRef.current) clearInterval(timerRef.current);
      if (streamRef.current) {
        streamRef.current.getTracks().forEach((t) => t.stop());
      }
      createdUrls.forEach((url) => URL.revokeObjectURL(url));
    };
  }, []);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView?.({ behavior: "smooth" });
  }, [messages, isThinking]);

  function registerAudioUrl(base64, contentType) {
    const url = base64ToAudioUrl(base64, contentType);
    if (url) createdUrlsRef.current.push(url);
    return url;
  }

  function playAudioUrl(url) {
    if (!url || !audioElRef.current) return;
    audioElRef.current.src = url;
    audioElRef.current.currentTime = 0;
    audioElRef.current.play?.().catch(() => {});
  }

  function appendAssistantResult(userDisplayText, channel, data) {
    if (data.conversation_id) {
      setConversationId(data.conversation_id);
    }
    const audioUrl = registerAudioUrl(data.audio_base64, data.audio_content_type);

    const userMsg = {
      id: nextTempMsgId("u"),
      role: "USER",
      channel,
      content: data.transcript || userDisplayText,
      sttProvider: data.stt_provider,
    };
    const assistantMsg = {
      id: nextTempMsgId("a"),
      role: "ASSISTANT",
      channel,
      language: data.language || language,
      content: data.reply_text,
      llmProvider: data.llm_provider,
      ttsProvider: data.tts_provider,
      audioUrl,
      audioError: data.audio_error,
      piiWarning: data.pii_warning?.detected ? data.pii_warning : null,
      totalAnnualBenefitInr: data.total_annual_benefit_inr,
      potentialAdditionalInr: data.potential_additional_inr,
      benefitBreakdown: data.benefit_breakdown || [],
      extraSupports: data.additional_eligible_supports || [],
      troubleshootingCard: data.troubleshooting_card,
      sources: data.sources || [],
    };
    setMessages((prev) => [...prev, userMsg, assistantMsg]);

    if (audioUrl) {
      playAudioUrl(audioUrl);
    }
  }

  async function handleSendText(textOverride, statusFlag = "") {
    const text = (textOverride ?? inputText).trim();
    if (!text || isThinking) return;

    setError("");
    if (!textOverride) setInputText("");
    setShowFlags(false);
    setIsThinking(true);

    try {
      const data = await sendChatMessage({
        message: text,
        language,
        conversationId,
        autoSpeak,
        statusFlag,
      });
      appendAssistantResult(text, "TEXT", data);
      await loadConversations();
    } catch (err) {
      setError(
        err?.response?.data?.detail || "Could not get a response. Please try again."
      );
    } finally {
      setIsThinking(false);
    }
  }

  async function handleVoiceBlob(blob, filename) {
    setError("");
    setIsThinking(true);
    try {
      const data = await sendVoiceTurn({
        audioBlob: blob,
        language,
        filename,
        conversationId,
      });
      appendAssistantResult(data.transcript || "(Voice message)", "VOICE", data);
      await loadConversations();
    } catch (err) {
      setError(
        err?.response?.data?.detail ||
          err?.response?.data?.audio?.[0] ||
          "Could not process voice turn. Please try again."
      );
    } finally {
      setIsThinking(false);
    }
  }

  async function startRecording() {
    setError("");
    if (!navigator.mediaDevices?.getUserMedia || typeof window.MediaRecorder === "undefined") {
      setError("Microphone recording is not supported in this browser. Use Upload Audio or type below.");
      return;
    }

    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      streamRef.current = stream;
      chunksRef.current = [];
      const mimeType = getPreferredMimeType();
      const recorder = mimeType
        ? new window.MediaRecorder(stream, { mimeType })
        : new window.MediaRecorder(stream);

      mediaRecorderRef.current = recorder;
      recorder.ondataavailable = (event) => {
        if (event.data?.size > 0) chunksRef.current.push(event.data);
      };
      recorder.onstop = async () => {
        if (timerRef.current) {
          clearInterval(timerRef.current);
          timerRef.current = null;
        }
        stream.getTracks().forEach((t) => t.stop());
        streamRef.current = null;

        const actualType = recorder.mimeType || mimeType || "audio/webm";
        const blob = new Blob(chunksRef.current, { type: actualType });
        chunksRef.current = [];
        setIsRecording(false);
        setRecordingSeconds(0);
        if (blob.size > 0) {
          await handleVoiceBlob(blob, `turn.${mimeToExtension(actualType)}`);
        }
      };

      recorder.start();
      setIsRecording(true);
      setRecordingSeconds(0);
      timerRef.current = setInterval(() => setRecordingSeconds((s) => s + 1), 1000);
    } catch {
      setError("Microphone permission denied. Allow mic access or type/upload below.");
    }
  }

  function stopRecording() {
    if (mediaRecorderRef.current && mediaRecorderRef.current.state !== "inactive") {
      mediaRecorderRef.current.stop();
    }
  }

  async function handleFileUpload(event) {
    const file = event.target.files?.[0];
    event.target.value = "";
    if (!file) return;
    await handleVoiceBlob(file, file.name);
  }

  async function handleSelectConversation(id) {
    setError("");
    try {
      const detail = await getConversationDetail(id);
      setConversationId(detail.id);
      setLanguage(detail.language || language);
      setMessages(
        (detail.messages || []).map((m) => ({
          id: m.id,
          role: m.role,
          channel: m.channel,
          language: m.language || detail.language || language,
          content: m.content,
          llmProvider: m.metadata?.llm_provider,
          totalAnnualBenefitInr: m.metadata?.total_annual_benefit_inr,
          troubleshootingCard: m.metadata?.troubleshooting_card,
          sources: m.metadata?.sources || [],
          benefitBreakdown: [],
          extraSupports: [],
        }))
      );
    } catch {
      setError("Could not load that conversation.");
    }
  }

  function startNewChat() {
    setConversationId(null);
    setMessages([]);
    setError("");
  }

  const statusText = isRecording
    ? `Listening • ${formatSeconds(recordingSeconds)} (Tap to send)`
    : isThinking
      ? "Thinking & checking verified records..."
      : isSpeaking
        ? "Speaking reply..."
        : "Hands-Free AI Ready";

  return (
    <div className="relative overflow-hidden rounded-3xl border border-emerald-400/15 bg-[#090D0B] text-zinc-100 shadow-2xl shadow-emerald-950/60">
      {/* Hidden shared audio element for seamless automatic voice playback */}
      <audio
        ref={audioElRef}
        onPlay={() => setIsSpeaking(true)}
        onPause={() => setIsSpeaking(false)}
        onEnded={() => setIsSpeaking(false)}
        className="hidden"
        aria-label="Assistant voice playback"
      />

      {/* Ambient Obsidian Aura */}
      <div aria-hidden="true" className="pointer-events-none absolute -top-24 -left-24 h-80 w-80 rounded-full bg-emerald-500/20 blur-3xl" />
      <div aria-hidden="true" className="pointer-events-none absolute -right-24 top-1/3 h-80 w-80 rounded-full bg-teal-500/15 blur-3xl" />
      <div aria-hidden="true" className="pointer-events-none absolute bottom-0 left-1/3 h-64 w-64 rounded-full bg-amber-400/10 blur-3xl" />

      <div className="relative z-10 grid lg:grid-cols-[240px_1fr]">
        {/* Left Conversations Sidebar */}
        <aside className="hidden border-r border-white/10 bg-black/25 p-4 backdrop-blur-xl lg:flex lg:flex-col">
          <button
            type="button"
            onClick={startNewChat}
            className="w-full cursor-pointer rounded-xl border border-emerald-400/35 bg-emerald-400/15 px-3 py-2 text-sm font-semibold text-emerald-200 transition hover:bg-emerald-400/25"
          >
            + New Chat
          </button>
          <p className="mt-5 text-[11px] font-semibold uppercase tracking-wider text-zinc-500">
            Recent Chats
          </p>
          <div className="mt-2 flex-1 space-y-1.5 overflow-y-auto">
            {conversations.length === 0 ? (
              <p className="text-xs text-zinc-500">No conversations yet.</p>
            ) : (
              conversations.slice(0, 12).map((c) => (
                <button
                  key={c.id}
                  type="button"
                  onClick={() => handleSelectConversation(c.id)}
                  className={`w-full cursor-pointer truncate rounded-lg px-2.5 py-2 text-left text-xs transition ${
                    c.id === conversationId
                      ? "bg-white/15 font-medium text-white"
                      : "text-zinc-400 hover:bg-white/[0.06] hover:text-zinc-200"
                  }`}
                >
                  {c.title}
                </button>
              ))
            )}
          </div>
        </aside>

        {/* Main Obsidian AI Stage */}
        <div className="flex min-h-[76vh] flex-col p-4 sm:p-6">
          {/* Header */}
          <div className="flex flex-col gap-3 border-b border-white/10 pb-4 sm:flex-row sm:items-center sm:justify-between">
            <div>
              <div className="inline-flex items-center gap-2 rounded-full border border-emerald-400/25 bg-emerald-400/10 px-3 py-1 text-[11px] font-medium text-emerald-200">
                <span
                  className={`h-2 w-2 rounded-full ${
                    isRecording ? "animate-pulse bg-rose-400" : isWaveActive ? "animate-pulse bg-amber-300" : "bg-emerald-400"
                  }`}
                />
                <span>{statusText}</span>
              </div>
              <h1 className="mt-2 text-xl font-bold text-white sm:text-2xl">
                KrishiMitra AI Assistant
              </h1>
            </div>

            <div className="flex flex-wrap items-center gap-2">
              <div
                role="tablist"
                aria-label="Assistant language"
                className="inline-flex rounded-xl border border-white/10 bg-white/[0.04] p-1"
              >
                {LANGUAGES.map((item) => {
                  const selected = item.code === language;
                  return (
                    <button
                      key={item.code}
                      type="button"
                      role="tab"
                      aria-selected={selected}
                      onClick={() => setLanguage(item.code)}
                      className={`relative cursor-pointer rounded-lg px-3 py-1.5 text-xs font-medium transition ${
                        selected ? "text-emerald-950" : "text-zinc-300 hover:text-white"
                      }`}
                    >
                      {selected && (
                        <motion.span
                          layoutId="assistantLangPill"
                          transition={{ type: "spring", stiffness: 420, damping: 32 }}
                          className="absolute inset-0 rounded-lg bg-gradient-to-br from-emerald-300 to-teal-300"
                        />
                      )}
                      <span className="relative z-10">{item.label}</span>
                    </button>
                  );
                })}
              </div>

              <button
                type="button"
                aria-pressed={autoSpeak}
                onClick={() => setAutoSpeak((prev) => !prev)}
                className={`cursor-pointer rounded-xl border px-3 py-2 text-xs font-medium transition ${
                  autoSpeak
                    ? "border-amber-400/40 bg-amber-400/15 text-amber-200"
                    : "border-white/15 bg-white/5 text-zinc-400"
                }`}
              >
                Auto-Speak: {autoSpeak ? "ON" : "OFF"}
              </button>
            </div>
          </div>

          {/* Privacy Strip */}
          <p className="mt-2.5 text-[11px] text-amber-200/85">
            🛡️ <strong>Zero-PII Guard:</strong> Never share Aadhaar, bank account, IFSC, or OTP. Answers are preliminary guidance grounded in verified records.
          </p>

          {/* Error Banner */}
          <AnimatePresence>
            {error && (
              <motion.div
                role="alert"
                initial={{ opacity: 0, y: -8 }}
                animate={{ opacity: 1, y: 0 }}
                exit={{ opacity: 0 }}
                className="mt-3 rounded-xl border border-rose-400/40 bg-rose-500/15 px-4 py-2.5 text-xs text-rose-100"
              >
                {error}
              </motion.div>
            )}
          </AnimatePresence>

          {/* Messages Feed */}
          <div className="mt-4 flex-1 space-y-4 overflow-y-auto pr-1">
            {messages.length === 0 ? (
              <div className="flex flex-col items-center justify-center py-8 text-center">
                <motion.button
                  type="button"
                  whileHover={{ scale: 1.05 }}
                  whileTap={{ scale: 0.94 }}
                  disabled={isThinking}
                  onClick={isRecording ? stopRecording : startRecording}
                  aria-label={isRecording ? "Stop and send voice" : "Start talking"}
                  className={`relative flex h-24 w-24 cursor-pointer items-center justify-center rounded-full border shadow-2xl transition ${
                    isRecording
                      ? "border-rose-300/60 bg-gradient-to-br from-rose-500 to-amber-500 text-white shadow-rose-600/40"
                      : "border-emerald-300/40 bg-gradient-to-br from-emerald-400 via-emerald-500 to-teal-600 text-emerald-950 shadow-emerald-500/35"
                  }`}
                >
                  {isRecording ? (
                    <svg aria-hidden="true" viewBox="0 0 24 24" className="h-9 w-9" fill="currentColor">
                      <rect x="6" y="6" width="12" height="12" rx="2.5" />
                    </svg>
                  ) : (
                    <svg aria-hidden="true" viewBox="0 0 24 24" className="h-10 w-10" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                      <path d="M12 2a3 3 0 0 0-3 3v7a3 3 0 0 0 6 0V5a3 3 0 0 0-3-3Z" />
                      <path d="M19 10v2a7 7 0 0 1-14 0v-2" />
                      <line x1="12" x2="12" y1="19" y2="22" />
                    </svg>
                  )}
                </motion.button>

                <div aria-hidden="true" className="mt-4 flex h-8 items-center justify-center gap-1">
                  {WAVE_BARS.map((peak, idx) => (
                    <motion.span
                      key={idx}
                      animate={isWaveActive ? { height: ["20%", `${peak}%`, "25%"] } : { height: "20%" }}
                      transition={
                        isWaveActive
                          ? { duration: 0.7 + (idx % 4) * 0.14, repeat: Infinity, repeatType: "mirror", delay: idx * 0.03 }
                          : { duration: 0.3 }
                      }
                      className={`w-1 rounded-full ${isRecording ? "bg-rose-400" : "bg-emerald-400/80"}`}
                    />
                  ))}
                </div>

                <h2 className="mt-3 text-lg font-semibold text-white">
                  {isRecording ? `Listening in ${activeLang.subLabel}... Tap again to send` : "Tap the orb & speak — I'll answer out loud"}
                </h2>
                <p className="mt-1 max-w-md text-xs text-zinc-400">
                  Or type below and switch seamlessly between voice and chat without losing context.
                </p>
              </div>
            ) : (
              messages.map((msg) => (
                <motion.div
                  key={msg.id}
                  initial={{ opacity: 0, y: 10 }}
                  animate={{ opacity: 1, y: 0 }}
                  className={`flex ${msg.role === "USER" ? "justify-end" : "justify-start"}`}
                >
                  <div
                    className={`max-w-[90%] rounded-2xl border px-4 py-3 text-sm sm:max-w-[80%] ${
                      msg.role === "USER"
                        ? "border-emerald-400/30 bg-emerald-500/20 text-emerald-50"
                        : msg.piiWarning
                          ? "border-amber-400/40 bg-amber-500/15 text-amber-100"
                          : "border-white/10 bg-white/[0.05] text-zinc-100 backdrop-blur-xl"
                    }`}
                  >
                    <div className="mb-1 flex flex-wrap items-center gap-1.5 text-[10px] uppercase tracking-wider text-zinc-400">
                      <span>{msg.role === "USER" ? (msg.channel === "VOICE" ? "You (Voice)" : "You") : "KrishiMitra AI"}</span>
                      {msg.sttProvider && (
                        <span className={`rounded border px-1.5 py-0.5 ${PROVIDER_BADGE[msg.sttProvider] || PROVIDER_BADGE.mock}`}>
                          {msg.sttProvider}
                        </span>
                      )}
                      {msg.llmProvider && (
                        <span className={`rounded border px-1.5 py-0.5 ${PROVIDER_BADGE[msg.llmProvider] || PROVIDER_BADGE.mock}`}>
                          {msg.llmProvider}
                        </span>
                      )}
                      {msg.ttsProvider && (
                        <span className={`rounded border px-1.5 py-0.5 ${PROVIDER_BADGE[msg.ttsProvider] || PROVIDER_BADGE.mock}`}>
                          🔊 {msg.ttsProvider}
                        </span>
                      )}
                    </div>

                    <p className="leading-relaxed whitespace-pre-wrap">{msg.content}</p>

                    {msg.audioUrl && (
                      <button
                        type="button"
                        onClick={() => playAudioUrl(msg.audioUrl)}
                        className="mt-2 inline-flex cursor-pointer items-center gap-1.5 rounded-lg border border-white/15 bg-white/10 px-2.5 py-1 text-[11px] font-medium text-emerald-200 hover:bg-white/20"
                      >
                        🔊 Replay Voice
                      </button>
                    )}

                    {msg.audioError && (
                      <p className="mt-1.5 text-[11px] text-amber-300/90">Voice playback unavailable right now — text answer shown above.</p>
                    )}

                    <BenefitSummaryCard
                      total={msg.totalAnnualBenefitInr}
                      potential={msg.potentialAdditionalInr}
                      breakdown={msg.benefitBreakdown}
                      extraSupports={msg.extraSupports}
                    />

                    <FixItCard
                      card={msg.troubleshootingCard}
                      language={msg.language || language}
                    />

                    {msg.sources?.length > 0 && (
                      <div className="mt-3 flex flex-wrap gap-1.5">
                        {msg.sources.map((src, idx) => (
                          <a
                            key={`${src.title}-${idx}`}
                            href={src.official_source_url}
                            target="_blank"
                            rel="noopener noreferrer"
                            referrerPolicy="no-referrer"
                            className="rounded-md border border-white/10 bg-black/30 px-2 py-0.5 text-[10px] text-teal-200 hover:bg-white/10"
                          >
                            {src.title} ↗
                          </a>
                        ))}
                      </div>
                    )}
                  </div>
                </motion.div>
              ))
            )}

            {isThinking && (
              <div className="flex justify-start">
                <div className="rounded-2xl border border-white/10 bg-white/[0.05] px-4 py-2.5 text-xs text-emerald-200">
                  Checking verified schemes &amp; preparing reply...
                </div>
              </div>
            )}
            <div ref={messagesEndRef} />
          </div>

          {/* Quick Actions */}
          <div className="mt-4 flex flex-wrap gap-2">
            <button
              type="button"
              disabled={isThinking}
              onClick={() => handleSendText(
                language === "od"
                  ? "ମୁଁ କେଉଁ ସବୁ ଯୋଜନା ପାଇଁ ଯୋଗ୍ୟ ଏବଂ ମୋଟ କେତେ ଟଙ୍କା ମିଳିବ?"
                  : language === "hi"
                    ? "मैं किन योजनाओं के लिए पात्र हूँ और कुल कितना लाभ मिलेगा?"
                    : "Which schemes am I eligible for and how much total annual benefit can I get?"
              )}
              className="cursor-pointer rounded-xl border border-emerald-400/30 bg-emerald-400/10 px-3 py-1.5 text-xs font-medium text-emerald-200 transition hover:bg-emerald-400/20 disabled:opacity-50"
            >
              💰 Check My Combined Benefits
            </button>
            <button
              type="button"
              onClick={() => setShowFlags((prev) => !prev)}
              className="cursor-pointer rounded-xl border border-amber-400/30 bg-amber-400/10 px-3 py-1.5 text-xs font-medium text-amber-200 transition hover:bg-amber-400/20"
            >
              ⚠️ Why did my money stop? / ମୋ ଟଙ୍କା କାହିଁକି ବନ୍ଦ ହେଲା?
            </button>
          </div>

          <AnimatePresence>
            {showFlags && (
              <motion.div
                initial={{ opacity: 0, height: 0 }}
                animate={{ opacity: 1, height: "auto" }}
                exit={{ opacity: 0, height: 0 }}
                className="mt-2 flex flex-wrap gap-1.5 overflow-hidden"
              >
                {STATUS_FLAGS.map((item) => (
                  <button
                    key={item.flag}
                    type="button"
                    onClick={() => handleSendText(
                      language === "od" ? `ମୋ ଟଙ୍କା କାହିଁକି ବନ୍ଦ ହେଲା? (${item.label})` : `Why did my money stop? ${item.label}`,
                      item.flag
                    )}
                    className="cursor-pointer rounded-lg border border-amber-300/25 bg-black/40 px-2.5 py-1 text-[11px] text-amber-100 hover:bg-amber-400/20"
                  >
                    {item.label}
                  </button>
                ))}
              </motion.div>
            )}
          </AnimatePresence>

          {/* Bottom Unified Mic + Text Input Composer */}
          <form
            onSubmit={(e) => {
              e.preventDefault();
              handleSendText();
            }}
            className="mt-3 flex items-center gap-2 rounded-2xl border border-white/15 bg-black/40 p-2 backdrop-blur-xl"
          >
            <input
              ref={fileInputRef}
              type="file"
              accept=".webm,.wav,.mp3,.ogg,.m4a,.mp4,audio/*"
              onChange={handleFileUpload}
              aria-label="Upload audio question"
              className="hidden"
            />
            <button
              type="button"
              disabled={isThinking}
              onClick={isRecording ? stopRecording : startRecording}
              aria-label={isRecording ? "Stop and send recording" : "Speak question"}
              className={`flex h-10 w-10 shrink-0 cursor-pointer items-center justify-center rounded-xl transition disabled:opacity-50 ${
                isRecording
                  ? "animate-pulse bg-rose-500 text-white"
                  : "bg-gradient-to-br from-emerald-400 to-teal-300 text-emerald-950"
              }`}
            >
              {isRecording ? (
                <svg aria-hidden="true" viewBox="0 0 24 24" className="h-4 w-4" fill="currentColor">
                  <rect x="6" y="6" width="12" height="12" rx="2" />
                </svg>
              ) : (
                <svg aria-hidden="true" viewBox="0 0 24 24" className="h-5 w-5" fill="none" stroke="currentColor" strokeWidth="2">
                  <path strokeLinecap="round" strokeLinejoin="round" d="M12 2a3 3 0 0 0-3 3v7a3 3 0 0 0 6 0V5a3 3 0 0 0-3-3Z" />
                  <path strokeLinecap="round" strokeLinejoin="round" d="M19 10v2a7 7 0 0 1-14 0v-2" />
                </svg>
              )}
            </button>

            <input
              type="text"
              value={inputText}
              onChange={(e) => setInputText(e.target.value)}
              placeholder={activeLang.placeholder}
              aria-label="Type your message"
              className="min-w-0 flex-1 bg-transparent px-2 text-sm text-white placeholder:text-zinc-500 focus:outline-none"
            />

            <button
              type="button"
              disabled={isThinking || isRecording}
              onClick={() => fileInputRef.current?.click()}
              title="Upload audio file"
              className="cursor-pointer rounded-xl border border-white/10 bg-white/5 px-2.5 py-2 text-xs text-zinc-300 hover:bg-white/10 disabled:opacity-40"
            >
              📎
            </button>

            <button
              type="submit"
              disabled={isThinking || !inputText.trim()}
              className="cursor-pointer rounded-xl bg-emerald-400 px-4 py-2 text-sm font-semibold text-emerald-950 transition hover:bg-emerald-300 disabled:cursor-not-allowed disabled:opacity-40"
            >
              Send
            </button>
          </form>
        </div>
      </div>
    </div>
  );
}