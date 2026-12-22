import { useCallback, useEffect, useRef, useState } from "react";
import { AnimatePresence, motion } from "framer-motion";
import {
  getVoiceHistory,
  synthesizeSpeech,
  transcribeAudio,
} from "../services/voiceService";

const LANGUAGES = [
  {
    code: "od",
    label: "ଓଡ଼ିଆ",
    subLabel: "Odia",
    sample: "ନମସ୍କାର! ମୁଁ ସାର୍ଥକ। କୃଷିମିତ୍ର ଏଆଇରେ ଆପଣଙ୍କୁ ସ୍ୱାଗତ।",
    placeholder: "ଏଠାରେ ଓଡ଼ିଆରେ ଲେଖନ୍ତୁ କିମ୍ବା ମାଇକ୍ ଦବାନ୍ତୁ...",
    routeHint: "Cartesia Sarthak (Odia)",
  },
  {
    code: "hi",
    label: "हिन्दी",
    subLabel: "Hindi",
    sample: "नमस्कार किसान भाई! कृषिमित्र एआई में आपका स्वागत है।",
    placeholder: "यहाँ हिन्दी में लिखें या माइक दबाएँ...",
    routeHint: "edge-tts (Free Hindi)",
  },
  {
    code: "en",
    label: "English",
    subLabel: "India",
    sample: "Namaskar farmer! Welcome to KrishiMitra AI. How can I assist you today?",
    placeholder: "Type here in English or tap the microphone...",
    routeHint: "edge-tts (Free English)",
  },
];

const WAVE_BARS = [24, 42, 68, 52, 86, 62, 95, 48, 76, 88, 58, 92, 64, 80, 44, 72, 56, 84, 38, 28];

const PROVIDER_BADGE = {
  cartesia: "border-amber-400/40 bg-amber-400/15 text-amber-200",
  "edge-tts": "border-sky-400/40 bg-sky-400/15 text-sky-200",
  "groq-whisper": "border-emerald-400/40 bg-emerald-400/15 text-emerald-200",
  mock: "border-white/20 bg-white/10 text-zinc-200",
  "pii-guard": "border-rose-400/40 bg-rose-400/15 text-rose-200",
};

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

export default function VoiceAssistantPage() {
  const [language, setLanguage] = useState("od");
  const [ttsText, setTtsText] = useState(LANGUAGES[0].sample);
  const [transcript, setTranscript] = useState("");
  const [sttMeta, setSttMeta] = useState(null);
  const [ttsMeta, setTtsMeta] = useState(null);
  const [audioUrl, setAudioUrl] = useState("");
  const [history, setHistory] = useState([]);

  const [isRecording, setIsRecording] = useState(false);
  const [recordingSeconds, setRecordingSeconds] = useState(0);
  const [isTranscribing, setIsTranscribing] = useState(false);
  const [isSynthesizing, setIsSynthesizing] = useState(false);
  const [isPlaying, setIsPlaying] = useState(false);
  const [error, setError] = useState("");
  const [piiWarning, setPiiWarning] = useState(null);

  const mediaRecorderRef = useRef(null);
  const streamRef = useRef(null);
  const chunksRef = useRef([]);
  const timerRef = useRef(null);
  const audioUrlRef = useRef("");
  const audioElRef = useRef(null);
  const fileInputRef = useRef(null);

  const activeLang = LANGUAGES.find((item) => item.code === language) || LANGUAGES[0];
  const isWaveActive = isRecording || isPlaying || isSynthesizing;

  const refreshHistory = useCallback(async () => {
    try {
      const data = await getVoiceHistory();
      setHistory(Array.isArray(data) ? data : []);
    } catch {
      // Keep UI functional even if history fails to load temporarily.
    }
  }, []);

  useEffect(() => {
    let active = true;
    async function loadInitialHistory() {
      try {
        const data = await getVoiceHistory();
        if (active && Array.isArray(data)) {
          setHistory(data);
        }
      } catch {
        // Ignore transient initial load error.
      }
    }
    loadInitialHistory();

    return () => {
      active = false;
      if (timerRef.current) clearInterval(timerRef.current);
      if (streamRef.current) {
        streamRef.current.getTracks().forEach((track) => track.stop());
      }
      if (audioUrlRef.current) {
        URL.revokeObjectURL(audioUrlRef.current);
      }
    };
  }, []);

  function updateAudioUrl(nextUrl) {
    if (audioUrlRef.current) {
      URL.revokeObjectURL(audioUrlRef.current);
    }
    audioUrlRef.current = nextUrl;
    setAudioUrl(nextUrl);
  }

  function handleLanguageSelect(nextCode) {
    setLanguage(nextCode);
    setError("");
    const langObj = LANGUAGES.find((item) => item.code === nextCode);
    if (langObj) {
      setTtsText(langObj.sample);
    }
  }

  async function processAudioBlob(blob, filename) {
    setError("");
    setPiiWarning(null);
    setIsTranscribing(true);
    try {
      const data = await transcribeAudio(blob, language, filename);
      setTranscript(data.transcript || "");
      setSttMeta({
        provider: data.provider,
        language: data.language,
        durationMs: data.duration_ms,
      });
      if (data.pii_warning?.detected) {
        setPiiWarning(data.pii_warning);
      }
      await refreshHistory();
    } catch (err) {
      const detail =
        err?.response?.data?.detail ||
        err?.response?.data?.audio?.[0] ||
        "Could not transcribe audio. Please check your connection and try again.";
      setError(detail);
    } finally {
      setIsTranscribing(false);
    }
  }

  async function startRecording() {
    setError("");
    setPiiWarning(null);

    if (!navigator.mediaDevices?.getUserMedia || typeof window.MediaRecorder === "undefined") {
      setError("Microphone recording is not supported in this browser. Use Upload Audio instead.");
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
        if (event.data && event.data.size > 0) {
          chunksRef.current.push(event.data);
        }
      };

      recorder.onstop = async () => {
        if (timerRef.current) {
          clearInterval(timerRef.current);
          timerRef.current = null;
        }
        stream.getTracks().forEach((track) => track.stop());
        streamRef.current = null;

        const actualType = recorder.mimeType || mimeType || "audio/webm";
        const blob = new Blob(chunksRef.current, { type: actualType });
        chunksRef.current = [];
        setIsRecording(false);
        setRecordingSeconds(0);

        if (blob.size > 0) {
          await processAudioBlob(blob, `recording.${mimeToExtension(actualType)}`);
        }
      };

      recorder.start();
      setIsRecording(true);
      setRecordingSeconds(0);
      timerRef.current = setInterval(() => {
        setRecordingSeconds((prev) => prev + 1);
      }, 1000);
    } catch {
      setError("Microphone access denied or unavailable. Allow mic permission or upload an audio file.");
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
    await processAudioBlob(file, file.name);
  }

  async function handleSynthesize(textOverride) {
    const targetText = (textOverride ?? ttsText).trim();
    if (!targetText) {
      setError("Please enter or transcribe some text before generating speech.");
      return;
    }

    setError("");
    setPiiWarning(null);
    setIsSynthesizing(true);

    try {
      const result = await synthesizeSpeech(targetText, language);
      updateAudioUrl(result.audioUrl);
      setTtsMeta({
        provider: result.provider,
        language: result.language,
        durationMs: result.durationMs,
      });
      await refreshHistory();

      // Autoplay when browser allows; controls remain ready for replay.
      if (audioElRef.current) {
        audioElRef.current.currentTime = 0;
        audioElRef.current.play?.().catch(() => {});
      }
    } catch (err) {
      const parsed = err?.parsedData || err?.response?.data;
      if (parsed?.pii_warning?.detected) {
        setPiiWarning(parsed.pii_warning);
        await refreshHistory();
      } else {
        setError(
          parsed?.detail ||
            parsed?.text?.[0] ||
            "Could not synthesize speech. Please try again."
        );
      }
    } finally {
      setIsSynthesizing(false);
    }
  }

  const statusLabel = isRecording
    ? `Listening • ${formatSeconds(recordingSeconds)}`
    : isTranscribing
      ? "Transcribing speech..."
      : isSynthesizing
        ? "Synthesizing voice..."
        : isPlaying
          ? "Speaking reply..."
          : "Studio Ready";

  return (
    <div className="relative overflow-hidden rounded-3xl border border-emerald-400/15 bg-[#090D0B] p-5 text-zinc-100 shadow-2xl shadow-emerald-950/60 sm:p-8">
      {/* Ambient Obsidian Aura */}
      <div
        aria-hidden="true"
        className="pointer-events-none absolute -top-28 -left-24 h-80 w-80 rounded-full bg-emerald-500/20 blur-3xl"
      />
      <div
        aria-hidden="true"
        className="pointer-events-none absolute -right-24 top-1/3 h-80 w-80 rounded-full bg-teal-500/15 blur-3xl"
      />
      <div
        aria-hidden="true"
        className="pointer-events-none absolute bottom-0 left-1/3 h-64 w-64 rounded-full bg-amber-400/10 blur-3xl"
      />

      <div className="relative z-10 space-y-6">
        {/* Top Studio Header */}
        <div className="flex flex-col gap-4 border-b border-white/10 pb-6 lg:flex-row lg:items-center lg:justify-between">
          <div>
            <div className="mb-2 inline-flex items-center gap-2 rounded-full border border-emerald-400/25 bg-emerald-400/10 px-3 py-1 text-xs font-medium text-emerald-200">
              <span
                className={`h-2 w-2 rounded-full ${
                  isRecording
                    ? "animate-pulse bg-rose-400"
                    : isWaveActive
                      ? "animate-pulse bg-amber-300"
                      : "bg-emerald-400"
                }`}
              />
              <span>{statusLabel}</span>
            </div>
            <h1 className="text-2xl font-bold tracking-tight text-white sm:text-3xl">
              Voice Assistant Studio
            </h1>
            <p className="mt-1 max-w-2xl text-sm text-zinc-400">
              Speak naturally in <span className="text-emerald-300">Odia</span>,{" "}
              <span className="text-sky-300">Hindi</span>, or{" "}
              <span className="text-sky-300">English</span>. Active route:{" "}
              <span className="font-medium text-zinc-200">{activeLang.routeHint}</span>
            </p>
          </div>

          {/* Animated Language Selector */}
          <div
            role="tablist"
            aria-label="Select voice language"
            className="inline-flex rounded-2xl border border-white/10 bg-white/[0.04] p-1 backdrop-blur-xl"
          >
            {LANGUAGES.map((item) => {
              const selected = item.code === language;
              return (
                <button
                  key={item.code}
                  type="button"
                  role="tab"
                  aria-selected={selected}
                  onClick={() => handleLanguageSelect(item.code)}
                  className={`relative cursor-pointer rounded-xl px-4 py-2 text-sm font-medium transition focus:outline-none focus-visible:ring-2 focus-visible:ring-emerald-400 ${
                    selected ? "text-emerald-950" : "text-zinc-300 hover:text-white"
                  }`}
                >
                  {selected && (
                    <motion.span
                      layoutId="voiceLangPill"
                      transition={{ type: "spring", stiffness: 420, damping: 32 }}
                      className="absolute inset-0 rounded-xl bg-gradient-to-br from-emerald-300 to-teal-300 shadow-lg shadow-emerald-500/25"
                    />
                  )}
                  <span className="relative z-10 flex items-center gap-1.5">
                    <span>{item.label}</span>
                    <span className={`text-[11px] ${selected ? "text-emerald-950/75" : "text-zinc-500"}`}>
                      {item.subLabel}
                    </span>
                  </span>
                </button>
              );
            })}
          </div>
        </div>

        {/* Zero-PII Privacy Strip */}
        <div className="flex items-center gap-2.5 rounded-2xl border border-amber-400/20 bg-amber-400/[0.06] px-4 py-2.5 text-xs text-amber-100/90 backdrop-blur-md">
          <svg
            aria-hidden="true"
            viewBox="0 0 24 24"
            className="h-4 w-4 shrink-0 text-amber-300"
            fill="none"
            stroke="currentColor"
            strokeWidth="2"
          >
            <path strokeLinecap="round" strokeLinejoin="round" d="M12 3l7 4v5c0 5-3.5 8-7 9-3.5-1-7-4-7-9V7l7-4z" />
            <path strokeLinecap="round" strokeLinejoin="round" d="M9.5 12.5l1.8 1.8 3.5-3.8" />
          </svg>
          <span>
            <strong>Zero-PII Protection:</strong> Never share Aadhaar numbers, bank accounts, IFSC codes, or OTPs. Audio is processed in memory and never stored.
          </span>
        </div>

        {/* Animated Alerts */}
        <AnimatePresence>
          {piiWarning && (
            <motion.div
              key="pii-alert"
              role="alert"
              initial={{ opacity: 0, y: -10 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, y: -8 }}
              className="rounded-2xl border border-amber-400/40 bg-amber-500/15 p-4 text-sm text-amber-100 backdrop-blur-xl"
            >
              <div className="flex flex-wrap items-center gap-2 font-semibold text-amber-200">
                <span>Sensitive Information Blocked</span>
                {piiWarning.types?.map((type) => (
                  <span
                    key={type}
                    className="rounded-md border border-amber-300/30 bg-amber-400/20 px-2 py-0.5 text-[11px] uppercase tracking-wider"
                  >
                    {type}
                  </span>
                ))}
              </div>
              <p className="mt-1 text-amber-100/90">{piiWarning.message}</p>
            </motion.div>
          )}

          {error && (
            <motion.div
              key="error-alert"
              role="alert"
              initial={{ opacity: 0, y: -10 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, y: -8 }}
              className="rounded-2xl border border-rose-400/35 bg-rose-500/15 p-4 text-sm text-rose-100 backdrop-blur-xl"
            >
              {error}
            </motion.div>
          )}
        </AnimatePresence>

        {/* Center Obsidian Microphone Orb + Waveform */}
        <section
          aria-label="Voice recorder"
          className="flex flex-col items-center justify-center rounded-3xl border border-white/10 bg-white/[0.03] px-6 py-8 backdrop-blur-xl"
        >
          <div className="relative flex h-36 w-36 items-center justify-center">
            <AnimatePresence>
              {(isRecording || isPlaying) && (
                <>
                  <motion.span
                    key="ring-1"
                    initial={{ scale: 0.9, opacity: 0.55 }}
                    animate={{ scale: 1.55, opacity: 0 }}
                    transition={{ duration: 1.8, repeat: Infinity, ease: "easeOut" }}
                    className={`absolute inset-0 rounded-full border ${
                      isRecording ? "border-rose-400/60" : "border-emerald-400/60"
                    }`}
                  />
                  <motion.span
                    key="ring-2"
                    initial={{ scale: 0.9, opacity: 0.45 }}
                    animate={{ scale: 1.8, opacity: 0 }}
                    transition={{ duration: 1.8, repeat: Infinity, ease: "easeOut", delay: 0.6 }}
                    className={`absolute inset-0 rounded-full border ${
                      isRecording ? "border-rose-400/40" : "border-teal-300/40"
                    }`}
                  />
                </>
              )}
            </AnimatePresence>

            <motion.button
              type="button"
              whileHover={{ scale: 1.05 }}
              whileTap={{ scale: 0.94 }}
              disabled={isTranscribing}
              onClick={isRecording ? stopRecording : startRecording}
              aria-label={isRecording ? "Stop recording" : "Start recording"}
              className={`relative z-10 flex h-24 w-24 cursor-pointer items-center justify-center rounded-full border shadow-2xl transition focus:outline-none focus-visible:ring-4 focus-visible:ring-emerald-400/50 disabled:cursor-not-allowed disabled:opacity-60 ${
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
                <svg
                  aria-hidden="true"
                  viewBox="0 0 24 24"
                  className="h-10 w-10"
                  fill="none"
                  stroke="currentColor"
                  strokeWidth="2"
                  strokeLinecap="round"
                  strokeLinejoin="round"
                >
                  <path d="M12 2a3 3 0 0 0-3 3v7a3 3 0 0 0 6 0V5a3 3 0 0 0-3-3Z" />
                  <path d="M19 10v2a7 7 0 0 1-14 0v-2" />
                  <line x1="12" x2="12" y1="19" y2="22" />
                </svg>
              )}
            </motion.button>
          </div>

          {/* Animated Soundwave Bars */}
          <div aria-hidden="true" className="mt-4 flex h-10 items-center justify-center gap-1">
            {WAVE_BARS.map((peak, idx) => (
              <motion.span
                key={idx}
                animate={
                  isWaveActive
                    ? {
                        height: ["20%", `${peak}%`, "28%"],
                      }
                    : { height: "20%" }
                }
                transition={
                  isWaveActive
                    ? {
                        duration: 0.75 + (idx % 4) * 0.14,
                        repeat: Infinity,
                        repeatType: "mirror",
                        ease: "easeInOut",
                        delay: idx * 0.03,
                      }
                    : { duration: 0.3 }
                }
                className={`w-1 rounded-full ${
                  isRecording
                    ? "bg-gradient-to-t from-rose-500 to-amber-300"
                    : "bg-gradient-to-t from-emerald-500/80 to-teal-200"
                }`}
              />
            ))}
          </div>

          <p className="mt-3 text-sm font-medium text-zinc-200">
            {isRecording
              ? `Recording in ${activeLang.subLabel}... Tap to stop (${formatSeconds(recordingSeconds)})`
              : isTranscribing
                ? "Listening & transcribing..."
                : `Tap the orb to speak in ${activeLang.label} (${activeLang.subLabel})`}
          </p>

          <div className="mt-4 flex flex-wrap items-center justify-center gap-3">
            <input
              ref={fileInputRef}
              type="file"
              accept=".webm,.wav,.mp3,.ogg,.m4a,.mp4,audio/*"
              onChange={handleFileUpload}
              aria-label="Upload audio file"
              className="hidden"
            />
            <button
              type="button"
              onClick={() => fileInputRef.current?.click()}
              disabled={isTranscribing || isRecording}
              className="cursor-pointer rounded-xl border border-white/15 bg-white/[0.06] px-4 py-2 text-xs font-medium text-zinc-200 transition hover:bg-white/[0.12] focus:outline-none focus-visible:ring-2 focus-visible:ring-emerald-400 disabled:cursor-not-allowed disabled:opacity-50"
            >
              Upload Audio (.wav / .mp3 / .webm)
            </button>
          </div>
        </section>

        {/* Glass Panels: STT Transcript + TTS Studio */}
        <div className="grid gap-5 lg:grid-cols-2">
          {/* Transcript Card */}
          <motion.section
            initial={{ opacity: 0, y: 12 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.35 }}
            aria-label="Speech transcript"
            className="flex flex-col rounded-2xl border border-white/10 bg-white/[0.04] p-5 backdrop-blur-xl"
          >
            <div className="flex items-center justify-between gap-2">
              <h2 className="text-sm font-semibold uppercase tracking-wider text-emerald-300">
                1. Transcript (Speech → Text)
              </h2>
              {sttMeta && (
                <span
                  className={`rounded-md border px-2 py-0.5 text-[11px] font-medium ${
                    PROVIDER_BADGE[sttMeta.provider] || PROVIDER_BADGE.mock
                  }`}
                >
                  {sttMeta.provider}
                  {sttMeta.durationMs != null ? ` • ${sttMeta.durationMs}ms` : ""}
                </span>
              )}
            </div>

            <div className="mt-3 flex-1 rounded-xl border border-white/10 bg-black/30 p-4 text-sm leading-relaxed text-zinc-100">
              {transcript ? (
                <p>{transcript}</p>
              ) : (
                <p className="text-zinc-500">
                  Your spoken words or uploaded audio transcript will appear here.
                </p>
              )}
            </div>

            <div className="mt-3 flex justify-end">
              <button
                type="button"
                disabled={!transcript || isSynthesizing}
                onClick={() => {
                  setTtsText(transcript);
                  handleSynthesize(transcript);
                }}
                className="cursor-pointer rounded-xl border border-emerald-400/30 bg-emerald-400/15 px-3.5 py-2 text-xs font-semibold text-emerald-200 transition hover:bg-emerald-400/25 disabled:cursor-not-allowed disabled:opacity-40"
              >
                Speak This Back →
              </button>
            </div>
          </motion.section>

          {/* TTS Playback Card */}
          <motion.section
            initial={{ opacity: 0, y: 12 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.35, delay: 0.08 }}
            aria-label="Text to speech synthesizer"
            className="flex flex-col rounded-2xl border border-white/10 bg-white/[0.04] p-5 backdrop-blur-xl"
          >
            <div className="flex items-center justify-between gap-2">
              <h2 className="text-sm font-semibold uppercase tracking-wider text-amber-200">
                2. Voice Reply (Text → Speech)
              </h2>
              {ttsMeta && (
                <span
                  className={`rounded-md border px-2 py-0.5 text-[11px] font-medium ${
                    PROVIDER_BADGE[ttsMeta.provider] || PROVIDER_BADGE.mock
                  }`}
                >
                  {ttsMeta.provider}
                  {ttsMeta.durationMs != null ? ` • ${ttsMeta.durationMs}ms` : ""}
                </span>
              )}
            </div>

            <textarea
              value={ttsText}
              onChange={(e) => setTtsText(e.target.value)}
              maxLength={1000}
              rows={4}
              placeholder={activeLang.placeholder}
              aria-label="Text to convert to speech"
              className="mt-3 w-full resize-none rounded-xl border border-white/10 bg-black/30 p-3.5 text-sm text-zinc-100 placeholder:text-zinc-500 focus:border-emerald-400/50 focus:outline-none focus:ring-2 focus:ring-emerald-400/20"
            />

            <div className="mt-2 flex flex-wrap items-center justify-between gap-2 text-xs text-zinc-400">
              <button
                type="button"
                onClick={() => setTtsText(activeLang.sample)}
                className="cursor-pointer rounded-lg border border-white/10 bg-white/[0.04] px-2.5 py-1 text-zinc-300 transition hover:bg-white/10"
              >
                Load {activeLang.subLabel} Sample
              </button>
              <span>{ttsText.length} / 1000 chars</span>
            </div>

            <button
              type="button"
              disabled={isSynthesizing || !ttsText.trim()}
              onClick={() => handleSynthesize()}
              className="mt-3 w-full cursor-pointer rounded-xl bg-gradient-to-r from-emerald-400 to-teal-300 px-4 py-2.5 text-sm font-semibold text-emerald-950 shadow-lg shadow-emerald-500/20 transition hover:brightness-105 focus:outline-none focus-visible:ring-2 focus-visible:ring-emerald-400 disabled:cursor-not-allowed disabled:opacity-50"
            >
              {isSynthesizing ? "Generating Voice..." : "Generate & Play Voice"}
            </button>

            <div className="mt-3">
              <audio
                ref={audioElRef}
                controls
                src={audioUrl || undefined}
                onPlay={() => setIsPlaying(true)}
                onPause={() => setIsPlaying(false)}
                onEnded={() => setIsPlaying(false)}
                className={`w-full rounded-lg ${audioUrl ? "opacity-100" : "opacity-40"}`}
                aria-label="Generated speech audio player"
              />
            </div>
          </motion.section>
        </div>

        {/* Recent Voice Activity */}
        <section
          aria-label="Recent voice activity"
          className="rounded-2xl border border-white/10 bg-white/[0.03] p-5 backdrop-blur-xl"
        >
          <div className="flex items-center justify-between gap-2">
            <h2 className="text-sm font-semibold text-white">Recent Voice Activity</h2>
            <span className="text-xs text-zinc-500">Latest {history.length} interactions</span>
          </div>

          {history.length === 0 ? (
            <p className="mt-3 text-sm text-zinc-500">
              No voice interactions yet. Tap the orb or click Generate &amp; Play Voice to start.
            </p>
          ) : (
            <ul className="mt-3 divide-y divide-white/5">
              {history.slice(0, 6).map((item) => (
                <li key={item.id} className="flex flex-col gap-1.5 py-3 sm:flex-row sm:items-center sm:justify-between">
                  <div className="min-w-0">
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="rounded-md bg-white/10 px-2 py-0.5 text-[10px] font-bold uppercase tracking-wider text-zinc-200">
                        {item.direction}
                      </span>
                      <span className="text-xs font-medium uppercase text-zinc-400">
                        {item.language}
                      </span>
                      <span
                        className={`rounded-md border px-2 py-0.5 text-[10px] font-medium ${
                          PROVIDER_BADGE[item.provider] || PROVIDER_BADGE.mock
                        }`}
                      >
                        {item.provider}
                      </span>
                      {item.pii_detected && (
                        <span className="rounded-md border border-amber-400/35 bg-amber-400/15 px-2 py-0.5 text-[10px] font-semibold text-amber-200">
                          PII Masked
                        </span>
                      )}
                    </div>
                    <p className="mt-1 truncate text-sm text-zinc-200">
                      {item.sanitized_text || item.error_message || "—"}
                    </p>
                  </div>
                  <div className="shrink-0 text-xs text-zinc-500">
                    {item.duration_ms != null ? `${item.duration_ms} ms` : ""}
                  </div>
                </li>
              ))}
            </ul>
          )}
        </section>
      </div>
    </div>
  );
}