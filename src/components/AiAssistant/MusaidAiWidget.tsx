"use client";

import React, { useCallback, useEffect, useRef, useState } from "react";
import { usePathname, useRouter } from "next/navigation";
import { useQueryClient } from "@tanstack/react-query";
import {
  AlertTriangle,
  ArrowUpRight,
  Check,
  MessageSquare,
  Mic,
  MicOff,
  RotateCcw,
  Send,
  Sparkles,
  Volume2,
  VolumeX,
  X,
} from "lucide-react";
import type { Locale } from "../../i18n/config";
import { ApiError } from "../../api/client";
import { useApi } from "../../api/queries/provider";
import { useAuth } from "../../auth/me";
import { cn } from "../../lib/cn";
import type {
  AssistantAction,
  AssistantCommandResponse,
  AssistantConfirmation,
  AssistantExecuteResponse,
  AssistantMessage,
  AssistantRoleArea,
} from "./types";
import { stopSpeaking, useVoiceCommand, type VapiVoiceCredentials } from "./useVoiceCommand";

const PATIENT_CHIPS: Array<{ en: string; bn: string }> = [
  { en: "Schedule ride for my visit", bn: "ডাক্তারের কাছে রাইড বুক করো" },
  { en: "Where is my ride?", bn: "আমার গাড়ি কোথায়?" },
  { en: "Find nearest Cardiologist", bn: "সবচেয়ে কাছের হৃদরোগের ডাক্তার" },
  { en: "When is my next appointment?", bn: "আমার পরের সাক্ষাৎ কবে?" },
  { en: "Go to Reports", bn: "রিপোর্ট ট্যাবে যাও" },
  { en: "Start guide tour", bn: "গাইড ট্যুর চালু করো" },
];

const CLINICIAN_CHIPS: Array<{ en: string; bn: string }> = [
  { en: "Summarize my queue", bn: "আজকের কিউ সারাংশ বলো" },
  { en: "Show incoming referrals", bn: "আগত রেফারেল দেখাও" },
  { en: "Open my patients", bn: "আমার রোগীদের তালিকা" },
  { en: "Open Emergency Dept", bn: "জরুরি বিভাগ খোলো" },
  { en: "Create emergency referral", bn: "জরুরি রেফারেল তৈরি করো" },
  { en: "Start guide tour", bn: "গাইড ট্যুর চালু করো" },
];

function makeId(): string {
  return `${Date.now()}-${Math.random().toString(36).slice(2, 8)}`;
}

const VOICE_STOP_RE =
  /^\s*(?:please\s+)?(?:stop(?:\s+listening|\s+voice|\s+musa'?id)?|turn\s+off(?:\s+voice|\s+mic|\s+microphone|\s+musa'?id)?|switch\s+off(?:\s+voice|\s+mic)?|shut\s+off|go\s+to\s+sleep|musa'?id\s+off|mic\s+off|stop\s+now)\s*[.!?]*$|^\s*(?:শোনা\s*বন্ধ\s*(?:করো|করুন)|বন্ধ\s*(?:করো|করুন)|মাইক\s*বন্ধ\s*(?:করো|করুন)|ভয়েস\s*বন্ধ\s*(?:করো|করুন)|থামো|থামুন|bondho\s*koro|mic\s*bondho|voice\s*bondho)\s*[.!?।]*$/i;

function voiceStorageKey(roleArea: AssistantRoleArea): string {
  return `mw_musaid_voice_active_${roleArea}`;
}

function readStoredVoiceActive(roleArea: AssistantRoleArea): boolean {
  if (typeof window === "undefined") return false;
  try {
    return window.sessionStorage.getItem(voiceStorageKey(roleArea)) === "1";
  } catch {
    return false;
  }
}

function writeStoredVoiceActive(roleArea: AssistantRoleArea, active: boolean): void {
  if (typeof window === "undefined") return;
  try {
    if (active) {
      window.sessionStorage.setItem(voiceStorageKey(roleArea), "1");
    } else {
      window.sessionStorage.removeItem(voiceStorageKey(roleArea));
    }
  } catch {
    // Ignore storage quota / private mode restrictions
  }
}

export function MusaidAiWidget({
  roleArea,
  locale,
}: {
  roleArea: AssistantRoleArea;
  locale: Locale;
}) {
  const api = useApi();
  const router = useRouter();
  const pathname = usePathname() ?? "";
  const queryClient = useQueryClient();
  const { refreshMe, signOut } = useAuth();

  // Strictly manual open — chatbox ONLY opens when the user explicitly clicks the Chat toggle button.
  // Voice input NEVER opens the chatbox.
  const [chatOpen, setChatOpen] = useState(false);
  const [voiceLang, setVoiceLang] = useState<Locale>(locale);
  const [ttsEnabled, setTtsEnabled] = useState(true);
  const [speaking, setSpeaking] = useState(false);
  const [inputText, setInputText] = useState("");
  const [busy, setBusy] = useState(false);
  const [voicePendingText, setVoicePendingText] = useState<string | null>(null);
  const [voiceToastId, setVoiceToastId] = useState<string | null>(null);
  const [executingId, setExecutingId] = useState<string | null>(null);
  const [messages, setMessages] = useState<AssistantMessage[]>([]);
  const [initialVoiceActive] = useState<boolean>(() => readStoredVoiceActive(roleArea));

  const endRef = useRef<HTMLDivElement | null>(null);
  const messagesRef = useRef<AssistantMessage[]>([]);
  messagesRef.current = messages;
  const chatOpenRef = useRef(chatOpen);
  chatOpenRef.current = chatOpen;
  const speakRef = useRef<(text: string, lang: Locale, callbacks?: { onStart?: () => void; onEnd?: () => void }) => void>(() => {});
  const stopVoiceRef = useRef<() => void>(() => {});

  useEffect(() => {
    setVoiceLang(locale);
  }, [locale]);

  useEffect(() => {
    if (chatOpen) {
      endRef.current?.scrollIntoView({ behavior: "smooth", block: "end" });
    }
  }, [messages.length, busy, chatOpen]);

  const voiceToastMsg = voiceToastId
    ? messages.find((m) => m.id === voiceToastId) ?? null
    : null;

  // Auto-dismiss plain non-interactive voice status toasts after 6.5s so the dashboard stays clean
  useEffect(() => {
    if (!voiceToastMsg || chatOpen) return;
    const isInteractive =
      Boolean(voiceToastMsg.emergency) ||
      Boolean(voiceToastMsg.cards && voiceToastMsg.cards.length > 0) ||
      (Boolean(voiceToastMsg.confirmation) && voiceToastMsg.confirmationState === "pending");
    if (isInteractive) return;
    const timer = window.setTimeout(() => {
      setVoiceToastId((cur) => (cur === voiceToastMsg.id ? null : cur));
    }, 6500);
    return () => window.clearTimeout(timer);
  }, [voiceToastMsg, chatOpen]);

  const speakWithEchoGuard = useCallback((replyText: string, lang: Locale) => {
    if (!replyText.trim()) return;
    speakRef.current(replyText, lang, {
      onStart: () => setSpeaking(true),
      onEnd: () => setSpeaking(false),
    });
  }, []);

  const dispatchAction = useCallback(
    (action: AssistantAction | null | undefined) => {
      if (!action) return;
      if (action.type === "navigate" && action.href) {
        // Yield the microphone cleanly when entering the dedicated Voice Triage screen
        if (action.href.includes("/triage")) {
          writeStoredVoiceActive(roleArea, false);
          stopVoiceRef.current();
        }
        router.push(action.href);
        return;
      }
      if (action.type === "switch_language" && action.locale) {
        const search = typeof window !== "undefined" ? window.location.search : "";
        const segments = pathname.split("/").filter(Boolean);
        if (segments[0] === "bn" || segments[0] === "en") {
          segments[0] = action.locale;
          router.push(`/${segments.join("/")}${search}`);
        } else {
          router.push(`/${action.locale}${pathname === "/" ? "" : pathname}${search}`);
        }
        return;
      }
      if (action.type === "start_guide_tour") {
        const homeHref = action.home_href ?? `/${locale}/${roleArea === "patient" ? "home" : "dashboard"}`;
        const alreadyOnHome = pathname === homeHref || pathname === `${homeHref}/`;
        setChatOpen(false);
        setVoiceToastId(null);
        if (alreadyOnHome) {
          window.dispatchEvent(new CustomEvent("mw:start-guide-tour"));
        } else {
          router.push(`${homeHref}?tour=1`);
        }
      }
    },
    [locale, pathname, roleArea, router],
  );

  const sendCommand = useCallback(
    async (rawText: string, source: "voice" | "chat" = "chat") => {
      const text = rawText.trim();
      if (!text || busy) return;

      // Instant hands-free voice stop command ("Stop listening", "Turn off", "বন্ধ করো", "মাইক বন্ধ করো")
      if (source === "voice" && VOICE_STOP_RE.test(text)) {
        writeStoredVoiceActive(roleArea, false);
        stopVoiceRef.current();
        setSpeaking(false);
        const offId = makeId();
        const offMsg =
          locale === "bn" || /[\u0980-\u09FF]/.test(text)
            ? "ভয়েস মোড বন্ধ করা হয়েছে।"
            : "Continuous voice mode turned off.";
        setMessages((prev) => [...prev, { id: offId, role: "assistant", text: offMsg }]);
        if (!chatOpenRef.current) {
          setVoiceToastId(offId);
        }
        return;
      }

      const userMsg: AssistantMessage = { id: makeId(), role: "user", text };
      setMessages((prev) => [...prev, userMsg]);
      if (source === "chat") {
        setInputText("");
      } else {
        setVoicePendingText(text);
        setVoiceToastId(null);
      }
      setBusy(true);

      try {
        const historyPayload = messagesRef.current.slice(-4).map((m) => ({
          role: m.role,
          text: m.text,
        }));
        const res = await api.post<AssistantCommandResponse>("/ai/assistant/command", {
          body: {
            text,
            role_area: roleArea,
            locale,
            current_path: pathname,
            history: historyPayload,
          },
        });
        const data = res.data;
        const assistantId = makeId();
        const assistantMsg: AssistantMessage = {
          id: assistantId,
          role: "assistant",
          text: data.reply,
          actionLabel: data.action?.label,
          cards: data.cards ?? [],
          confirmation: data.confirmation ?? null,
          confirmationState: data.confirmation ? "pending" : undefined,
          emergency: Boolean(data.emergency),
        };
        setMessages((prev) => [...prev, assistantMsg]);

        // Show compact status toast only when voice ran with chatbox closed (never force-open chatbox)
        if (source === "voice" && !chatOpenRef.current) {
          setVoiceToastId(assistantId);
        }

        if (ttsEnabled && data.reply) {
          speakWithEchoGuard(data.reply, data.language || voiceLang);
        }
        if (data.action) {
          dispatchAction(data.action);
        }
      } catch (err) {
        const errText =
          err instanceof ApiError
            ? err.message
            : locale === "bn"
              ? "দুঃখিত, কমান্ডটি প্রক্রিয়া করা যায়নি। আবার চেষ্টা করুন।"
              : "Sorry, I couldn't process that command. Please try again.";
        const errId = makeId();
        setMessages((prev) => [...prev, { id: errId, role: "assistant", text: errText }]);
        if (source === "voice" && !chatOpenRef.current) {
          setVoiceToastId(errId);
        }
      } finally {
        setBusy(false);
        setVoicePendingText(null);
      }
    },
    [api, busy, dispatchAction, locale, pathname, roleArea, speakWithEchoGuard, ttsEnabled, voiceLang],
  );

  const handleVoiceActiveChange = useCallback(
    (active: boolean) => {
      writeStoredVoiceActive(roleArea, active);
    },
    [roleArea],
  );

  const loadVoiceCredentials = useCallback(
    async () => (await api.get<VapiVoiceCredentials>("/ai/assistant/voice")).data,
    [api],
  );

  const voice = useVoiceCommand({
    voiceLang,
    busy,
    paused: busy || speaking || chatOpen,
    initialActive: initialVoiceActive,
    loadCredentials: loadVoiceCredentials,
    onActiveChange: handleVoiceActiveChange,
    onFinalTranscript: (transcript) => {
      void sendCommand(transcript, "voice");
    },
  });

  speakRef.current = voice.speak;
  stopVoiceRef.current = voice.stopSession;

  async function handleConfirm(msgId: string, conf: AssistantConfirmation) {
    setExecutingId(msgId);
    try {
      if (conf.action_type === "client_sign_out") {
        writeStoredVoiceActive(roleArea, false);
        voice.stopSession();
        setSpeaking(false);
        setMessages((prev) =>
          prev.map((m) => (m.id === msgId ? { ...m, confirmationState: "confirmed" } : m)),
        );
        await signOut();
        setChatOpen(false);
        setVoiceToastId(null);
        router.replace(`/${locale}/signed-out`);
        return;
      }

      const res = await api.post<AssistantExecuteResponse>("/ai/assistant/execute", {
        body: {
          role_area: roleArea,
          action_type: conf.action_type,
          params: conf.params,
          locale,
        },
      });
      const data = res.data;
      const doneId = makeId();
      setMessages((prev) => [
        ...prev.map((m) => (m.id === msgId ? { ...m, confirmationState: "confirmed" as const } : m)),
        { id: doneId, role: "assistant", text: data.reply, actionLabel: conf.confirm_label },
      ]);
      if (!chatOpenRef.current) {
        setVoiceToastId(doneId);
      }
      if (ttsEnabled && data.reply) {
        speakWithEchoGuard(data.reply, voiceLang);
      }
      if (data.refresh?.includes("me")) {
        await refreshMe();
      }
      await queryClient.invalidateQueries();
    } catch (err) {
      const errText =
        err instanceof ApiError
          ? err.message
          : locale === "bn"
            ? "কাজটি সম্পন্ন করা যায়নি।"
            : "Could not complete that action.";
      const errId = makeId();
      setMessages((prev) => [...prev, { id: errId, role: "assistant", text: errText }]);
      if (!chatOpenRef.current) {
        setVoiceToastId(errId);
      }
    } finally {
      setExecutingId(null);
    }
  }

  function handleCancelConfirm(msgId: string) {
    setMessages((prev) =>
      prev.map((m) => (m.id === msgId ? { ...m, confirmationState: "cancelled" } : m)),
    );
  }

  function handleVoiceButtonClick() {
    // Dynamic continuous voice mode: tap once to turn ON (stays ON across commands & pages
    // without opening the chatbox), tap again anytime to turn OFF.
    setChatOpen(false);
    voice.setVoiceError(null);
    if (voice.sessionActive) {
      voice.stopSession();
      setSpeaking(false);
    } else {
      setVoiceToastId(null);
      voice.startSession();
    }
  }

  function handleChatToggleClick() {
    voice.setVoiceError(null);
    if (!chatOpen) {
      if (voice.sessionActive) {
        voice.stopSession();
        setSpeaking(false);
      }
      setVoiceToastId(null);
      setChatOpen(true);
    } else {
      stopSpeaking();
      setSpeaking(false);
      setChatOpen(false);
    }
  }

  const isBnUi = locale === "bn";
  const chips = roleArea === "patient" ? PATIENT_CHIPS : CLINICIAN_CHIPS;
  const subtitle =
    roleArea === "patient"
      ? isBnUi
        ? "রোগী সহায়ক"
        : "Patient Copilot"
      : isBnUi
        ? "চিকিৎসক সহায়ক"
        : "Clinician Copilot";

  const showVoiceOverlay =
    !chatOpen &&
    (voice.sessionActive || Boolean(voice.voiceError) || Boolean(voicePendingText) || Boolean(voiceToastMsg));

  const voicePhaseLabel = busy
    ? voiceLang === "bn"
      ? "কাজ করছে…"
      : "Working…"
    : speaking
      ? voiceLang === "bn"
        ? "বলছে…"
        : "Speaking…"
      : voice.listening
        ? voiceLang === "bn"
          ? "শুনছি…"
          : "Listening…"
        : voiceLang === "bn"
          ? "ভয়েস চালু"
          : "Voice live";

  return (
    <div className="fixed bottom-20 end-4 z-40 flex flex-col items-end gap-2.5 sm:end-6 lg:bottom-6">
      {/* Compact Hands-Free Voice Overlay (shown ONLY while chatbox stays CLOSED) */}
      {showVoiceOverlay && (
        <div
          role="status"
          aria-live="polite"
          aria-label="Musa'id AI voice status"
          data-testid="musaid-voice-overlay"
          data-voice-active={voice.sessionActive ? "true" : "false"}
          data-voice-mode={voice.mode ?? "off"}
          className={cn(
            "w-[min(356px,calc(100vw-24px))] rounded-[18px] border bg-surface p-3.5 shadow-float",
            voiceToastMsg?.emergency
              ? "border-2 border-signal bg-signal-wash"
              : voice.sessionActive
                ? "border-indigo/40"
                : "border-line",
          )}
        >
          <div className="flex flex-col gap-2.5">
            {/* Persistent Continuous-Mode Control Bar while voice session is ON */}
            {voice.sessionActive && (
              <div className="flex flex-col gap-2">
                <div className="flex items-center justify-between gap-2">
                  <span className="flex min-w-0 items-center gap-2 text-dense font-semibold text-indigo">
                    <span
                      className={cn(
                        "size-2.5 shrink-0 rounded-pill",
                        busy
                          ? "animate-pulse bg-ochre"
                          : speaking
                            ? "animate-pulse bg-positive"
                            : "animate-pulse bg-signal",
                      )}
                    />
                    <span className="truncate">{voicePhaseLabel}</span>
                  </span>
                  <div className="flex shrink-0 items-center gap-1.5">
                    <div
                      role="group"
                      aria-label="Voice language"
                      className="inline-flex rounded-pill border border-line bg-paper p-0.5 text-[11px]"
                    >
                      <button
                        type="button"
                        onClick={() => setVoiceLang("bn")}
                        className={cn(
                          "rounded-pill px-2 py-0.5 font-semibold transition-colors",
                          voiceLang === "bn" ? "bg-indigo text-surface" : "text-ink-muted hover:text-ink",
                        )}
                      >
                        বাংলা
                      </button>
                      <button
                        type="button"
                        onClick={() => setVoiceLang("en")}
                        className={cn(
                          "rounded-pill px-2 py-0.5 font-semibold transition-colors",
                          voiceLang === "en" ? "bg-indigo text-surface" : "text-ink-muted hover:text-ink",
                        )}
                      >
                        EN
                      </button>
                    </div>
                    <button
                      type="button"
                      onClick={() => {
                        if (ttsEnabled || speaking) {
                          stopSpeaking();
                          setSpeaking(false);
                        }
                        setTtsEnabled((v) => !v);
                      }}
                      aria-label={ttsEnabled ? "Mute voice replies" : "Unmute voice replies"}
                      title={ttsEnabled ? "Mute voice replies" : "Unmute voice replies"}
                      className="flex size-7 items-center justify-center rounded-pill border border-line bg-paper text-ink-muted hover:bg-sunken hover:text-ink"
                    >
                      {ttsEnabled ? <Volume2 aria-hidden className="size-3.5" /> : <VolumeX aria-hidden className="size-3.5" />}
                    </button>
                    <button
                      type="button"
                      data-testid="musaid-voice-stop"
                      onClick={() => {
                        voice.stopSession();
                        setSpeaking(false);
                      }}
                      aria-label={isBnUi ? "ভয়েস মোড বন্ধ করুন" : "Turn off continuous voice"}
                      className="inline-flex h-7 items-center gap-1 rounded-pill bg-signal px-2.5 text-[12px] font-semibold text-surface hover:opacity-90"
                    >
                      <MicOff aria-hidden className="size-3" />
                      <span>{isBnUi ? "বন্ধ করুন" : "Turn off"}</span>
                    </button>
                  </div>
                </div>

                {voicePendingText ? (
                  <p className="m-0 truncate text-caption text-ink-muted">
                    &ldquo;{voicePendingText}&rdquo; — {isBnUi ? "কাজ করছে…" : "Working…"}
                  </p>
                ) : (
                  <p className="m-0 text-caption text-ink-muted">
                    {voice.interimText
                      ? `"${voice.interimText}"`
                      : speaking
                        ? voiceLang === "bn"
                          ? "উত্তর বলার পর আবার শুনব…"
                          : "Resuming mic right after reply…"
                        : voiceLang === "bn"
                          ? "চালু আছে — পরপর কমান্ড দিন, বা «বন্ধ করো» বলুন…"
                          : "Continuous mode ON — keep giving commands, or say “Stop listening”…"}
                  </p>
                )}
              </div>
            )}

            {/* Standalone Working Status if voice was toggled off mid-flight */}
            {!voice.sessionActive && voicePendingText && (
              <div className="flex items-center justify-between gap-2 text-caption text-ink-muted">
                <span className="truncate">
                  &ldquo;{voicePendingText}&rdquo; — {isBnUi ? "কাজ করছে…" : "Working…"}
                </span>
              </div>
            )}

            {/* Voice Error Notice */}
            {voice.voiceError && (
              <div className="flex items-start justify-between gap-2 text-caption text-signal">
                <span>{voice.voiceError}</span>
                <button
                  type="button"
                  onClick={() => voice.setVoiceError(null)}
                  aria-label="Dismiss voice notice"
                  className="flex size-6 shrink-0 items-center justify-center rounded-pill text-ink-muted hover:bg-sunken hover:text-ink"
                >
                  <X aria-hidden className="size-3.5" />
                </button>
              </div>
            )}

            {/* Latest Command Reply / Cards / Confirmation (shown neatly beneath Live bar if active) */}
            {voiceToastMsg && (
              <div className={cn("flex flex-col gap-2", voice.sessionActive && "border-t border-line pt-2.5")}>
                <div className="flex items-start justify-between gap-2">
                  <div className="min-w-0 flex-1">
                    {voiceToastMsg.emergency && (
                      <div className="mb-1 flex items-center gap-1.5 text-caption font-bold text-signal">
                        <AlertTriangle aria-hidden className="size-4 shrink-0" />
                        <span>{isBnUi ? "জরুরি সতর্কতা" : "Emergency Alert"}</span>
                      </div>
                    )}
                    <p className="m-0 text-dense leading-snug text-ink">{voiceToastMsg.text}</p>
                    {voiceToastMsg.actionLabel && (
                      <div className="mt-1.5 inline-flex items-center gap-1 rounded-pill bg-positive-wash px-2.5 py-0.5 text-caption font-semibold text-positive">
                        <Check aria-hidden className="size-3" />
                        <span>{voiceToastMsg.actionLabel}</span>
                      </div>
                    )}
                  </div>
                  <button
                    type="button"
                    onClick={() => {
                      stopSpeaking();
                      setSpeaking(false);
                      setVoiceToastId(null);
                    }}
                    aria-label="Dismiss Musa'id AI status"
                    className="flex size-6 shrink-0 items-center justify-center rounded-pill text-ink-muted hover:bg-sunken hover:text-ink"
                  >
                    <X aria-hidden className="size-3.5" />
                  </button>
                </div>

                {voiceToastMsg.cards && voiceToastMsg.cards.length > 0 && (
                  <div className="flex flex-col gap-1.5">
                    {voiceToastMsg.cards.slice(0, 3).map((card, idx) => (
                      <button
                        key={`toast-card-${idx}`}
                        type="button"
                        onClick={() => {
                          if (card.href) {
                            if (card.href.includes("/triage")) {
                              writeStoredVoiceActive(roleArea, false);
                              voice.stopSession();
                            }
                            router.push(card.href);
                          }
                          setVoiceToastId(null);
                        }}
                        className="flex w-full items-center justify-between gap-2 rounded-panel border border-line bg-paper px-3 py-1.5 text-start transition-colors hover:border-indigo hover:bg-indigo-wash/40"
                      >
                        <div className="min-w-0">
                          <p className="m-0 truncate text-caption font-semibold text-ink">{card.title}</p>
                          {card.subtitle && (
                            <p className="m-0 truncate text-[12px] text-ink-muted">{card.subtitle}</p>
                          )}
                        </div>
                        <ArrowUpRight aria-hidden className="size-3.5 shrink-0 text-indigo" />
                      </button>
                    ))}
                  </div>
                )}

                {voiceToastMsg.confirmation && (
                  <div className="rounded-panel border border-indigo/35 bg-paper p-2.5">
                    <p className="m-0 text-caption font-semibold text-ink">{voiceToastMsg.confirmation.title}</p>
                    <p className="m-0 mt-0.5 text-[12px] text-ink-muted">{voiceToastMsg.confirmation.description}</p>
                    {voiceToastMsg.confirmationState === "pending" ? (
                      <div className="mt-2 flex flex-wrap gap-2">
                        <button
                          type="button"
                          disabled={executingId === voiceToastMsg.id}
                          onClick={() => void handleConfirm(voiceToastMsg.id, voiceToastMsg.confirmation!)}
                          className={cn(
                            "h-8 rounded-pill px-3 text-caption font-semibold transition-colors disabled:opacity-50",
                            voiceToastMsg.confirmation.destructive
                              ? "bg-destructive text-surface hover:opacity-90"
                              : "bg-indigo text-surface hover:bg-indigo-hover",
                          )}
                        >
                          {executingId === voiceToastMsg.id
                            ? isBnUi
                              ? "সম্পন্ন হচ্ছে..."
                              : "Working..."
                            : voiceToastMsg.confirmation.confirm_label}
                        </button>
                        <button
                          type="button"
                          disabled={executingId === voiceToastMsg.id}
                          onClick={() => handleCancelConfirm(voiceToastMsg.id)}
                          className="h-8 rounded-pill border border-line-strong bg-surface px-3 text-caption font-medium text-ink hover:bg-sunken"
                        >
                          {isBnUi ? "বাতিল" : "Cancel"}
                        </button>
                      </div>
                    ) : (
                      <p className="m-0 mt-1.5 text-caption font-semibold text-ink-muted">
                        {voiceToastMsg.confirmationState === "confirmed"
                          ? isBnUi
                            ? "✓ নিশ্চিত করা হয়েছে"
                            : "✓ Confirmed"
                          : isBnUi
                            ? "বাতিল করা হয়েছে"
                            : "Cancelled"}
                      </p>
                    )}
                  </div>
                )}
              </div>
            )}
          </div>
        </div>
      )}

      {/* Click-Only Chatbox Panel — opens ONLY when the user explicitly clicks the Chat button */}
      {chatOpen && (
        <section
          aria-label="Musa'id AI Assistant"
          data-testid="musaid-chatbox"
          className="flex h-[min(560px,calc(100dvh-130px))] w-[min(392px,calc(100vw-24px))] flex-col overflow-hidden rounded-[22px] border border-line bg-surface shadow-float"
        >
          {/* Top Brand Header */}
          <header className="flex items-center justify-between gap-2 bg-brand px-4 py-3 text-brand-foreground">
            <div className="flex min-w-0 items-center gap-2.5">
              <span className="flex size-8 shrink-0 items-center justify-center rounded-pill bg-paddy/20 text-paddy">
                <Sparkles aria-hidden className="size-4" />
              </span>
              <div className="min-w-0">
                <h2 className="m-0 truncate text-dense font-semibold text-brand-foreground">
                  Musa&apos;id AI
                </h2>
                <p className="m-0 truncate text-caption text-brand-foreground/80">{subtitle}</p>
              </div>
            </div>

            <div className="flex shrink-0 items-center gap-1">
              {/* Voice language toggle */}
              <div
                role="group"
                aria-label="Voice language"
                className="inline-flex rounded-pill border border-surface/20 bg-surface/10 p-0.5 text-[11px]"
              >
                <button
                  type="button"
                  onClick={() => setVoiceLang("bn")}
                  className={cn(
                    "rounded-pill px-2 py-0.5 font-semibold transition-colors",
                    voiceLang === "bn" ? "bg-surface text-brand" : "text-brand-foreground/85 hover:bg-surface/15",
                  )}
                >
                  বাংলা
                </button>
                <button
                  type="button"
                  onClick={() => setVoiceLang("en")}
                  className={cn(
                    "rounded-pill px-2 py-0.5 font-semibold transition-colors",
                    voiceLang === "en" ? "bg-surface text-brand" : "text-brand-foreground/85 hover:bg-surface/15",
                  )}
                >
                  EN
                </button>
              </div>

              <button
                type="button"
                onClick={() => {
                  if (ttsEnabled) stopSpeaking();
                  setTtsEnabled((v) => !v);
                }}
                aria-label={ttsEnabled ? "Mute voice replies" : "Unmute voice replies"}
                title={ttsEnabled ? "Mute voice replies" : "Unmute voice replies"}
                className="flex size-8 items-center justify-center rounded-pill text-brand-foreground/85 hover:bg-surface/15 hover:text-surface"
              >
                {ttsEnabled ? <Volume2 aria-hidden className="size-4" /> : <VolumeX aria-hidden className="size-4" />}
              </button>

              {messages.length > 0 && (
                <button
                  type="button"
                  onClick={() => {
                    stopSpeaking();
                    setMessages([]);
                  }}
                  aria-label="Clear conversation"
                  title="Clear conversation"
                  className="flex size-8 items-center justify-center rounded-pill text-brand-foreground/85 hover:bg-surface/15 hover:text-surface"
                >
                  <RotateCcw aria-hidden className="size-3.5" />
                </button>
              )}

              <button
                type="button"
                onClick={() => {
                  stopSpeaking();
                  setChatOpen(false);
                }}
                aria-label="Close Musa'id AI chat"
                className="flex size-8 items-center justify-center rounded-pill text-brand-foreground/85 hover:bg-surface/15 hover:text-surface"
              >
                <X aria-hidden className="size-4" />
              </button>
            </div>
          </header>

          {/* Messages & Quick Commands */}
          <div className="flex flex-1 flex-col gap-3 overflow-y-auto bg-paper px-4 py-4">
            {messages.length === 0 ? (
              <div className="flex flex-col gap-3">
                <div className="rounded-panel border border-line bg-surface p-3.5 text-dense leading-relaxed text-ink">
                  <p className="m-0 font-semibold text-indigo">
                    {isBnUi ? "আসসালামু আলাইকুম! আমি মুসাঈদ AI।" : "Hello! I'm Musa'id AI."}
                  </p>
                  <p className="m-0 mt-1 text-caption text-ink-muted">
                    {isBnUi
                      ? "নিচে বাংলা বা ইংরেজিতে লিখে কমান্ড দিন, অথবা যেকোনো দ্রুত কমান্ড বেছে নিন। ভয়েস কমান্ডের জন্য নিচের Musa'id AI বাটনে ক্লিক করুন।"
                      : "Type a command in Bangla or English below, or pick a quick command. For hands-free voice without the chatbox, tap the Musa'id AI mic pill."}
                  </p>
                </div>

                <div className="flex flex-wrap gap-1.5">
                  {chips.map((c) => {
                    const label = isBnUi ? c.bn : c.en;
                    return (
                      <button
                        key={c.en}
                        type="button"
                        disabled={busy}
                        onClick={() => void sendCommand(label, "chat")}
                        className="rounded-pill border border-line bg-surface px-3 py-1.5 text-caption font-medium text-ink transition-colors hover:border-indigo hover:bg-indigo-wash hover:text-indigo"
                      >
                        {label}
                      </button>
                    );
                  })}
                </div>
              </div>
            ) : (
              messages.map((m) => (
                <div
                  key={m.id}
                  className={cn("flex flex-col gap-2", m.role === "user" ? "items-end" : "items-start")}
                >
                  <div
                    className={cn(
                      "max-w-[88%] rounded-[16px] px-3.5 py-2.5 text-dense leading-relaxed",
                      m.role === "user"
                        ? "bg-indigo text-surface"
                        : m.emergency
                          ? "border-2 border-signal bg-signal-wash text-ink"
                          : "border border-line bg-surface text-ink",
                    )}
                  >
                    {m.emergency && (
                      <div className="mb-1.5 flex items-center gap-1.5 text-caption font-bold text-signal">
                        <AlertTriangle aria-hidden className="size-4 shrink-0" />
                        <span>{isBnUi ? "জরুরি সতর্কতা" : "Emergency Alert"}</span>
                      </div>
                    )}
                    <p className="m-0">{m.text}</p>

                    {m.actionLabel && (
                      <div className="mt-2 inline-flex items-center gap-1 rounded-pill bg-positive-wash px-2.5 py-0.5 text-caption font-semibold text-positive">
                        <Check aria-hidden className="size-3" />
                        <span>{m.actionLabel}</span>
                      </div>
                    )}
                  </div>

                  {/* Clickable Cards / Disambiguation Options */}
                  {m.cards && m.cards.length > 0 && (
                    <div className="flex w-full max-w-[92%] flex-col gap-1.5">
                      {m.cards.map((card, idx) => (
                        <button
                          key={`${m.id}-card-${idx}`}
                          type="button"
                          onClick={() => {
                            if (card.href) router.push(card.href);
                          }}
                          className="flex w-full items-center justify-between gap-2 rounded-panel border border-line bg-surface px-3 py-2 text-start transition-colors hover:border-indigo hover:bg-indigo-wash/40"
                        >
                          <div className="min-w-0">
                            <p className="m-0 truncate text-dense font-semibold text-ink">{card.title}</p>
                            {card.subtitle && (
                              <p className="m-0 truncate text-caption text-ink-muted">{card.subtitle}</p>
                            )}
                          </div>
                          <div className="flex shrink-0 items-center gap-1.5">
                            {card.badge && (
                              <span className="rounded-pill bg-indigo-wash px-2 py-0.5 text-[11px] font-semibold text-indigo">
                                {card.badge}
                              </span>
                            )}
                            <ArrowUpRight aria-hidden className="size-4 text-indigo" />
                          </div>
                        </button>
                      ))}
                    </div>
                  )}

                  {/* Tier-2 Confirmation Card */}
                  {m.confirmation && (
                    <div className="w-full max-w-[92%] rounded-panel border border-indigo/40 bg-surface p-3 shadow-raised">
                      <p className="m-0 text-dense font-semibold text-ink">{m.confirmation.title}</p>
                      <p className="m-0 mt-0.5 text-caption text-ink-muted">{m.confirmation.description}</p>
                      {m.confirmationState === "pending" ? (
                        <div className="mt-2.5 flex flex-wrap gap-2">
                          <button
                            type="button"
                            disabled={executingId === m.id}
                            onClick={() => void handleConfirm(m.id, m.confirmation!)}
                            className={cn(
                              "h-9 rounded-pill px-3.5 text-caption font-semibold transition-colors disabled:opacity-50",
                              m.confirmation.destructive
                                ? "bg-destructive text-surface hover:opacity-90"
                                : "bg-indigo text-surface hover:bg-indigo-hover",
                            )}
                          >
                            {executingId === m.id
                              ? isBnUi
                                ? "সম্পন্ন হচ্ছে..."
                                : "Working..."
                              : m.confirmation.confirm_label}
                          </button>
                          <button
                            type="button"
                            disabled={executingId === m.id}
                            onClick={() => handleCancelConfirm(m.id)}
                            className="h-9 rounded-pill border border-line-strong bg-surface px-3.5 text-caption font-medium text-ink hover:bg-sunken"
                          >
                            {isBnUi ? "বাতিল" : "Cancel"}
                          </button>
                        </div>
                      ) : (
                        <p className="m-0 mt-2 text-caption font-semibold text-ink-muted">
                          {m.confirmationState === "confirmed"
                            ? isBnUi
                              ? "✓ নিশ্চিত করা হয়েছে"
                              : "✓ Confirmed"
                            : isBnUi
                              ? "বাতিল করা হয়েছে"
                              : "Cancelled"}
                        </p>
                      )}
                    </div>
                  )}
                </div>
              ))
            )}

            {busy && (
              <div className="self-start rounded-[16px] border border-line bg-surface px-3.5 py-2 text-caption text-ink-muted">
                {isBnUi ? "মুসাঈদ AI চিন্তা করছে…" : "Musa'id AI is working…"}
              </div>
            )}
            <div ref={endRef} />
          </div>

          {/* Bottom Text Composer (pure text inside chatbox; voice runs hands-free from dock pill) */}
          <form
            onSubmit={(e) => {
              e.preventDefault();
              void sendCommand(inputText, "chat");
            }}
            className="flex items-center gap-2 border-t border-line bg-surface p-3"
          >
            <input
              type="text"
              value={inputText}
              disabled={busy}
              onChange={(e) => setInputText(e.target.value)}
              placeholder={isBnUi ? "বাংলা বা ইংরেজিতে লিখুন…" : "Type a command in English or Bangla…"}
              className="h-10 min-w-0 flex-1 rounded-pill border border-line-strong bg-paper px-3.5 text-dense text-ink placeholder:text-ink-muted focus:border-indigo focus:outline-none"
            />

            <button
              type="submit"
              disabled={busy || !inputText.trim()}
              aria-label="Send command"
              className="flex size-10 shrink-0 items-center justify-center rounded-pill bg-indigo text-surface transition-colors hover:bg-indigo-hover disabled:opacity-40"
            >
              <Send aria-hidden className="size-4" />
            </button>
          </form>
        </section>
      )}

      {/* Floating Manual Split Dock: [ ✨ Musa'id AI 🎤 (Continuous Voice ON/OFF) | 💬 (Click-Only Chatbox) ] */}
      <div className="inline-flex h-12 items-center overflow-hidden rounded-pill bg-brand text-brand-foreground shadow-float">
        <button
          type="button"
          onClick={handleVoiceButtonClick}
          aria-pressed={voice.sessionActive}
          aria-label={voice.sessionActive ? "Turn off continuous voice mode" : "Turn on continuous voice mode with Musa'id AI"}
          title={
            voice.sessionActive
              ? isBnUi
                ? "ভয়েস মোড বন্ধ করুন"
                : "Tap to turn OFF continuous voice"
              : isBnUi
                ? "নিরবচ্ছিন্ন ভয়েস মোড চালু করুন (বন্ধ না করা পর্যন্ত চালু থাকবে)"
                : "Tap to turn ON continuous voice mode (stays on until turned off)"
          }
          data-testid="musaid-voice-trigger"
          data-voice-active={voice.sessionActive ? "true" : "false"}
          className={cn(
            "inline-flex h-full items-center gap-2 ps-3.5 pe-3 text-dense font-semibold transition-colors",
            voice.sessionActive ? "bg-signal text-surface" : "hover:bg-indigo-hover",
          )}
        >
          <span
            className={cn(
              "flex size-6 items-center justify-center rounded-pill",
              voice.sessionActive ? "bg-surface/20 text-surface" : "bg-paddy/20 text-paddy",
            )}
          >
            <Sparkles aria-hidden className="size-3.5" />
          </span>
          <span>
            {voice.sessionActive ? voicePhaseLabel : "Musa'id AI"}
          </span>
          {voice.sessionActive ? (
            <MicOff aria-hidden className="size-4 animate-pulse" />
          ) : (
            <Mic aria-hidden className="size-4 opacity-90" />
          )}
        </button>

        <span aria-hidden className="h-6 w-px bg-surface/20" />

        <button
          type="button"
          onClick={handleChatToggleClick}
          aria-expanded={chatOpen}
          aria-label={chatOpen ? "Close Musa'id AI chat" : "Open Musa'id AI chat"}
          title={chatOpen ? (isBnUi ? "চ্যাট বন্ধ করুন" : "Close chat") : isBnUi ? "লিখে কমান্ড দিন (চ্যাট খুলুন)" : "Open chat to type"}
          data-testid="musaid-chat-toggle"
          className={cn(
            "flex h-full w-11 items-center justify-center transition-colors",
            chatOpen ? "bg-indigo text-surface" : "hover:bg-indigo-hover",
          )}
        >
          {chatOpen ? <X aria-hidden className="size-4" /> : <MessageSquare aria-hidden className="size-4" />}
        </button>
      </div>
    </div>
  );
}
