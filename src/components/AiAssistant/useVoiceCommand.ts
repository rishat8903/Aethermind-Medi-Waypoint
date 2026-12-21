"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import type { Locale } from "../../i18n/config";

/**
 * Hybrid Continuous Voice Engine for Musa'id AI:
 * 1. Primary (when `/api/v1/ai/assistant/voice` provides Vapi credentials): Vapi WebRTC call
 *    with ElevenLabs `scribe_v2_realtime` STT + `vapi.say()` TTS — works in Brave, Chrome,
 *    Edge, Firefox & Safari, staying continuously open across commands & pages until turned OFF.
 * 2. Seamless Automatic Fallback (when Vapi keys are absent or unavailable): Managed Continuous
 *    Browser Web Speech API loop with silent `no-speech` recovery and half-duplex TTS echo guard.
 *
 * In BOTH modes, the session stays dynamically ON across commands, routes, and `/bn ↔ /en`
 * locale switches until the user explicitly switches it OFF (button click or voice stop phrase).
 */

type VapiLike = {
  start(assistantId: string, overrides?: Record<string, unknown>): Promise<unknown>;
  stop(): void | Promise<void>;
  say(
    message: string,
    endCallAfterSpoken?: boolean,
    interruptionsEnabled?: boolean,
    interruptAssistantEnabled?: boolean,
  ): void;
  on(event: string, cb: (...args: never[]) => void): void;
  removeAllListeners?(): void;
};

type VapiMessage = {
  type?: string;
  role?: string;
  transcriptType?: string;
  transcript?: string;
};

export interface VapiVoiceCredentials {
  public_key: string;
  assistant_id: string;
}

export type VoiceEngineMode = "vapi" | "browser" | null;

interface SpeechRecognitionAlternativeLike {
  transcript: string;
}

interface SpeechRecognitionResultLike {
  isFinal: boolean;
  0: SpeechRecognitionAlternativeLike;
}

interface SpeechRecognitionEventLike {
  resultIndex: number;
  results: ArrayLike<SpeechRecognitionResultLike>;
}

interface SpeechRecognitionErrorEventLike {
  error: string;
}

interface SpeechRecognitionLike {
  lang: string;
  continuous: boolean;
  interimResults: boolean;
  maxAlternatives: number;
  onstart: (() => void) | null;
  onend: (() => void) | null;
  onerror: ((e: SpeechRecognitionErrorEventLike) => void) | null;
  onresult: ((e: SpeechRecognitionEventLike) => void) | null;
  start(): void;
  stop(): void;
  abort(): void;
}

type SpeechRecognitionCtor = new () => SpeechRecognitionLike;

function getSpeechRecognitionCtor(): SpeechRecognitionCtor | null {
  if (typeof window === "undefined") return null;
  const w = window as unknown as {
    SpeechRecognition?: SpeechRecognitionCtor;
    webkitSpeechRecognition?: SpeechRecognitionCtor;
  };
  return w.SpeechRecognition ?? w.webkitSpeechRecognition ?? null;
}

function musaidCallOverrides(lang: Locale): Record<string, unknown> {
  return {
    firstMessage: "",
    firstMessageMode: "assistant-waits-for-user",
    transcriber: { provider: "11labs", model: "scribe_v2_realtime", language: lang },
    // Musa'id backend is the brain: keep the Vapi assistant model silent.
    model: {
      provider: "openai",
      model: "gpt-4o-mini",
      maxTokens: 50,
      messages: [
        {
          role: "system",
          content:
            "You are muted. Another system answers the user. Reply with exactly one period character: . Never say anything else.",
        },
      ],
    },
    // Do not send Musa'id dashboard calls to the clinical triage webhook.
    serverMessages: [],
    metadata: { source: "musaid" },
    variableValues: { language: lang === "en" ? "English" : "Bangla" },
  };
}

let activeSpeechSeq = 0;
let activeSpeechWatchdog: number | null = null;
let activeSpeechStartCheck: number | null = null;
let activeSpeechDone: (() => void) | null = null;

function clearActiveSpeechWatchdog(): void {
  if (typeof window !== "undefined") {
    if (activeSpeechWatchdog !== null) {
      window.clearTimeout(activeSpeechWatchdog);
      activeSpeechWatchdog = null;
    }
    if (activeSpeechStartCheck !== null) {
      window.clearTimeout(activeSpeechStartCheck);
      activeSpeechStartCheck = null;
    }
  }
}

export function stopSpeaking(): void {
  activeSpeechSeq += 1;
  clearActiveSpeechWatchdog();
  const pendingDone = activeSpeechDone;
  activeSpeechDone = null;
  if (typeof window !== "undefined" && "speechSynthesis" in window) {
    try {
      window.speechSynthesis.cancel();
    } catch {
      // Ignore browser TTS cancellation errors
    }
  }
  pendingDone?.();
}

export function speakText(
  text: string,
  lang: Locale,
  callbacks?: { onStart?: () => void; onEnd?: () => void },
): void {
  const cleaned = text.trim();
  if (typeof window === "undefined" || !("speechSynthesis" in window) || !cleaned) {
    callbacks?.onEnd?.();
    return;
  }

  activeSpeechSeq += 1;
  const mySeq = activeSpeechSeq;
  clearActiveSpeechWatchdog();
  activeSpeechDone = null;

  let finished = false;
  const finishOnce = () => {
    if (finished) return;
    finished = true;
    if (activeSpeechSeq === mySeq) {
      clearActiveSpeechWatchdog();
      activeSpeechDone = null;
    }
    callbacks?.onEnd?.();
  };

  activeSpeechDone = finishOnce;

  try {
    window.speechSynthesis.cancel();
    const utter = new SpeechSynthesisUtterance(cleaned);
    utter.lang = lang === "bn" ? "bn-BD" : "en-US";
    utter.rate = 1.02;
    const voices = window.speechSynthesis.getVoices();
    const prefix = lang === "bn" ? "bn" : "en";
    const preferred = voices.find((v) => v.lang.toLowerCase().startsWith(prefix));
    if (preferred) utter.voice = preferred;

    let started = false;

    utter.onstart = () => {
      started = true;
      if (activeSpeechStartCheck !== null) {
        window.clearTimeout(activeSpeechStartCheck);
        activeSpeechStartCheck = null;
      }
      if (activeSpeechSeq === mySeq) callbacks?.onStart?.();
    };
    utter.onend = () => finishOnce();
    utter.onerror = () => finishOnce();

    // If OS lacks a voice for this locale (common for bn-BD on Windows Chrome) and speech never starts,
    // release the mic quickly instead of waiting for the full watchdog timeout.
    activeSpeechStartCheck = window.setTimeout(() => {
      activeSpeechStartCheck = null;
      if (activeSpeechSeq === mySeq && !started && !window.speechSynthesis.speaking) {
        try {
          window.speechSynthesis.cancel();
        } catch {
          // Ignore
        }
        finishOnce();
      }
    }, 700);

    // Watchdog prevents continuous voice mode from ever stalling if Chrome drops utter.onend
    const words = Math.max(1, cleaned.split(/\s+/).length);
    const maxMs = Math.max(2800, Math.min(20_000, words * 480 + 2500));
    activeSpeechWatchdog = window.setTimeout(() => {
      if (activeSpeechSeq === mySeq) finishOnce();
    }, maxMs);

    callbacks?.onStart?.();
    window.speechSynthesis.speak(utter);
  } catch {
    finishOnce();
  }
}

export function useVoiceCommand({
  voiceLang,
  busy = false,
  paused = false,
  initialActive = false,
  loadCredentials,
  onActiveChange,
  onFinalTranscript,
}: {
  voiceLang: Locale;
  /** True while a command request is in flight (ignores duplicate transcripts in both Vapi & Browser modes). */
  busy?: boolean;
  /** Pause Browser Web Speech mic capture (e.g. while busy or browser TTS is speaking) without turning the session off. */
  paused?: boolean;
  /** Restore an active continuous session across route/locale remounts. */
  initialActive?: boolean;
  /** Optional Vapi WebRTC credential loader (`/api/v1/ai/assistant/voice`). Falls back to Browser Web Speech if unavailable. */
  loadCredentials?: () => Promise<VapiVoiceCredentials>;
  onActiveChange?: (active: boolean) => void;
  onFinalTranscript: (transcript: string) => void;
}) {
  const [supported, setSupported] = useState(false);
  const [sessionActive, setSessionActive] = useState(false);
  const [listening, setListening] = useState(false);
  const [mode, setMode] = useState<VoiceEngineMode>(null);
  const [interimText, setInterimText] = useState("");
  const [voiceError, setVoiceError] = useState<string | null>(null);

  const vapiRef = useRef<VapiLike | null>(null);
  const vapiLangRef = useRef<Locale | null>(null);
  const vapiSpeechDoneRef = useRef<(() => void) | null>(null);
  const vapiSpeechTimerRef = useRef<number | null>(null);

  const recRef = useRef<SpeechRecognitionLike | null>(null);
  const lastBrowserLangRef = useRef<Locale | null>(null);
  const restartTimerRef = useRef<number | null>(null);
  const networkRetryRef = useRef(0);
  const connectSeqRef = useRef(0);

  const modeRef = useRef<VoiceEngineMode>(null);
  const sessionActiveRef = useRef(false);
  const busyRef = useRef(busy);
  const pausedRef = useRef(paused);
  const voiceLangRef = useRef(voiceLang);
  const hiddenRef = useRef(false);
  const finalCallbackRef = useRef(onFinalTranscript);
  const activeChangeRef = useRef(onActiveChange);
  const credsRef = useRef(loadCredentials);
  const finalBufferRef = useRef("");
  const deliveredRef = useRef(false);
  const mountedRef = useRef(true);

  useEffect(() => {
    finalCallbackRef.current = onFinalTranscript;
  }, [onFinalTranscript]);

  useEffect(() => {
    activeChangeRef.current = onActiveChange;
  }, [onActiveChange]);

  useEffect(() => {
    credsRef.current = loadCredentials;
  }, [loadCredentials]);

  useEffect(() => {
    busyRef.current = busy;
  }, [busy]);

  useEffect(() => {
    pausedRef.current = paused;
  }, [paused]);

  useEffect(() => {
    voiceLangRef.current = voiceLang;
  }, [voiceLang]);

  const setEngineMode = useCallback((next: VoiceEngineMode) => {
    modeRef.current = next;
    setMode(next);
  }, []);

  const clearRestartTimer = useCallback(() => {
    if (restartTimerRef.current !== null && typeof window !== "undefined") {
      window.clearTimeout(restartTimerRef.current);
      restartTimerRef.current = null;
    }
  }, []);

  const clearVapiSpeechTimer = useCallback(() => {
    if (vapiSpeechTimerRef.current !== null && typeof window !== "undefined") {
      window.clearTimeout(vapiSpeechTimerRef.current);
      vapiSpeechTimerRef.current = null;
    }
    const done = vapiSpeechDoneRef.current;
    vapiSpeechDoneRef.current = null;
    done?.();
  }, []);

  const teardownVapi = useCallback(() => {
    clearVapiSpeechTimer();
    const vapi = vapiRef.current;
    vapiRef.current = null;
    vapiLangRef.current = null;
    if (!vapi) return;
    vapi.removeAllListeners?.();
    try {
      void vapi.stop();
    } catch {
      // already closed
    }
  }, [clearVapiSpeechTimer]);

  const detachAndAbortBrowser = useCallback(() => {
    const cur = recRef.current;
    recRef.current = null;
    if (cur) {
      cur.onstart = null;
      cur.onresult = null;
      cur.onerror = null;
      cur.onend = null;
      try {
        cur.abort();
      } catch {
        // Ignore abort errors
      }
    }
    if (modeRef.current === "browser") {
      setListening(false);
      setInterimText("");
    }
  }, []);

  const scheduleBrowserRestart = useCallback(
    (delayMs: number, spawnFn: () => void) => {
      clearRestartTimer();
      if (typeof window === "undefined") return;
      restartTimerRef.current = window.setTimeout(() => {
        restartTimerRef.current = null;
        if (
          !mountedRef.current ||
          !sessionActiveRef.current ||
          modeRef.current !== "browser" ||
          pausedRef.current ||
          hiddenRef.current
        ) {
          return;
        }
        spawnFn();
      }, delayMs);
    },
    [clearRestartTimer],
  );

  // --- Browser Web Speech API Continuous Loop ---
  const spawnBrowserRecognition = useCallback(() => {
    if (
      !mountedRef.current ||
      !sessionActiveRef.current ||
      modeRef.current !== "browser" ||
      pausedRef.current ||
      hiddenRef.current
    ) {
      return;
    }
    const Ctor = getSpeechRecognitionCtor();
    if (!Ctor) {
      sessionActiveRef.current = false;
      setSessionActive(false);
      setEngineMode(null);
      activeChangeRef.current?.(false);
      setVoiceError(
        voiceLangRef.current === "bn"
          ? "এই ব্রাউজারে ভয়েস ইনপুট সমর্থিত নয়। চ্যাট আইকনে ক্লিক করে লিখে কমান্ড দিন।"
          : "Voice recognition is not supported in this browser. Tap the chat icon to type your command.",
      );
      return;
    }

    clearRestartTimer();
    detachAndAbortBrowser();

    finalBufferRef.current = "";
    deliveredRef.current = false;

    const rec = new Ctor();
    const targetLang = voiceLangRef.current;
    rec.lang = targetLang === "bn" ? "bn-BD" : "en-US";
    lastBrowserLangRef.current = targetLang;
    // Single-utterance capture inside our managed auto-restart loop avoids Chrome's
    // duplicate-buffer and silent-stall bugs with native continuous=true.
    rec.continuous = false;
    rec.interimResults = true;
    rec.maxAlternatives = 1;

    let fatalError = false;
    let transientNetworkError = false;

    rec.onstart = () => {
      if (recRef.current !== rec) return;
      networkRetryRef.current = 0;
      setVoiceError(null);
      setListening(true);
    };

    rec.onresult = (event) => {
      if (recRef.current !== rec || !sessionActiveRef.current || pausedRef.current) return;
      let interim = "";
      let finals = "";
      for (let i = event.resultIndex; i < event.results.length; i += 1) {
        const res = event.results[i];
        const piece = res[0]?.transcript ?? "";
        if (res.isFinal) {
          finals += piece;
        } else {
          interim += piece;
        }
      }
      if (finals.trim()) {
        finalBufferRef.current = `${finalBufferRef.current} ${finals}`.trim();
      }
      setInterimText((`${finalBufferRef.current} ${interim}`).trim());
    };

    rec.onerror = (event) => {
      if (recRef.current !== rec) return;
      const err = event.error;

      if (err === "not-allowed" || err === "service-not-allowed" || err === "audio-capture") {
        fatalError = true;
        sessionActiveRef.current = false;
        setSessionActive(false);
        setEngineMode(null);
        activeChangeRef.current?.(false);
        setListening(false);
        setVoiceError(
          voiceLangRef.current === "bn"
            ? "মাইক্রোফোনের অনুমতি দেওয়া হয়নি। ব্রাউজারে মাইক চালু করুন অথবা চ্যাট আইকনে ক্লিক করে লিখুন।"
            : "Microphone access was blocked. Allow microphone permission or tap the chat icon to type.",
        );
        return;
      }

      if (err === "no-speech" || err === "aborted") {
        return;
      }

      if (err === "network") {
        transientNetworkError = true;
        networkRetryRef.current += 1;
        if (networkRetryRef.current > 3) {
          fatalError = true;
          sessionActiveRef.current = false;
          setSessionActive(false);
          setEngineMode(null);
          activeChangeRef.current?.(false);
          setListening(false);
          setVoiceError(
            voiceLangRef.current === "bn"
              ? "নেটওয়ার্ক সমস্যায় ভয়েস সংযোগ বিচ্ছিন্ন হয়েছে। আবার চালু করুন।"
              : "Voice service lost connection. Tap Musa'id AI to turn voice back on.",
          );
        }
        return;
      }

      setListening(false);
    };

    rec.onend = () => {
      if (recRef.current !== rec) return;
      recRef.current = null;
      setListening(false);
      const finalText = finalBufferRef.current.trim();
      setInterimText("");

      if (fatalError || !sessionActiveRef.current || modeRef.current !== "browser") {
        return;
      }

      if (finalText && !deliveredRef.current && !pausedRef.current) {
        deliveredRef.current = true;
        finalCallbackRef.current(finalText);
        if (sessionActiveRef.current && modeRef.current === "browser" && !pausedRef.current && !hiddenRef.current) {
          scheduleBrowserRestart(240, spawnBrowserRecognition);
        }
        return;
      }

      if (sessionActiveRef.current && modeRef.current === "browser" && !pausedRef.current && !hiddenRef.current) {
        const delay = transientNetworkError ? 700 * Math.max(1, networkRetryRef.current) : 260;
        scheduleBrowserRestart(delay, spawnBrowserRecognition);
      }
    };

    recRef.current = rec;
    try {
      rec.start();
    } catch {
      recRef.current = null;
      setListening(false);
      if (sessionActiveRef.current && modeRef.current === "browser" && !pausedRef.current && !hiddenRef.current) {
        scheduleBrowserRestart(350, spawnBrowserRecognition);
      }
    }
  }, [clearRestartTimer, detachAndAbortBrowser, scheduleBrowserRestart, setEngineMode]);

  const switchToBrowserFallback = useCallback(
    (fallbackErrorBn: string, fallbackErrorEn: string) => {
      if (!mountedRef.current || !sessionActiveRef.current) return;
      teardownVapi();
      if (getSpeechRecognitionCtor()) {
        setEngineMode("browser");
        setVoiceError(null);
        if (!pausedRef.current && !hiddenRef.current) {
          spawnBrowserRecognition();
        }
        return;
      }
      sessionActiveRef.current = false;
      setSessionActive(false);
      setEngineMode(null);
      setListening(false);
      setInterimText("");
      activeChangeRef.current?.(false);
      setVoiceError(voiceLangRef.current === "bn" ? fallbackErrorBn : fallbackErrorEn);
    },
    [setEngineMode, spawnBrowserRecognition, teardownVapi],
  );

  // --- Vapi WebRTC Continuous Call ---
  const connectVapiCall = useCallback(async () => {
    const loader = credsRef.current;
    if (!loader) {
      switchToBrowserFallback(
        "এই ব্রাউজারে ভয়েস ইনপুট সমর্থিত নয়। চ্যাট আইকনে ক্লিক করে লিখে কমান্ড দিন।",
        "Voice recognition is not supported in this browser. Tap the chat icon to type your command.",
      );
      return;
    }

    const mySeq = ++connectSeqRef.current;
    const targetLang = voiceLangRef.current;
    const bn = targetLang === "bn";

    teardownVapi();
    detachAndAbortBrowser();
    setEngineMode("vapi");
    setVoiceError(null);
    setInterimText("");
    setListening(true);

    try {
      const [{ default: Vapi }, creds] = await Promise.all([
        import("@vapi-ai/web") as unknown as Promise<{ default: new (key: string) => VapiLike }>,
        loader(),
      ]);

      // Abort cleanly if the user turned voice off or switched language while connecting
      if (!mountedRef.current || !sessionActiveRef.current || connectSeqRef.current !== mySeq) {
        return;
      }
      if (!creds?.public_key || !creds?.assistant_id) {
        switchToBrowserFallback(
          "ভয়েস চালু করা যায়নি। আবার চেষ্টা করুন অথবা লিখে কমান্ড দিন।",
          "Could not start voice. Try again or type your command.",
        );
        return;
      }

      const vapi = new Vapi(creds.public_key);
      vapiRef.current = vapi;
      vapiLangRef.current = targetLang;

      vapi.on("call-start", () => {
        if (vapiRef.current !== vapi) return;
        setVoiceError(null);
        setListening(true);
      });

      vapi.on("speech-end", () => {
        if (vapiRef.current !== vapi) return;
        clearVapiSpeechTimer();
      });

      vapi.on("call-end", () => {
        if (vapiRef.current !== vapi) return;
        vapiRef.current = null;
        vapiLangRef.current = null;
        clearVapiSpeechTimer();
        setListening(false);
        setInterimText("");
        // If user did NOT turn continuous mode OFF, seamlessly fall back to Browser Web Speech if supported
        if (sessionActiveRef.current && mountedRef.current) {
          switchToBrowserFallback(
            "ভয়েস সংযোগ বিচ্ছিন্ন হয়েছে। আবার মাইকে ক্লিক করুন।",
            "Voice connection ended. Tap Musa'id AI to turn voice back on.",
          );
        }
      });

      vapi.on("message", ((m: VapiMessage) => {
        if (
          vapiRef.current !== vapi ||
          !sessionActiveRef.current ||
          m?.type !== "transcript" ||
          m.role !== "user"
        ) {
          return;
        }
        const text = (m.transcript ?? "").trim();
        if (!text) return;
        if (m.transcriptType === "partial") {
          if (!busyRef.current) setInterimText(text);
          return;
        }
        setInterimText("");
        if (!busyRef.current) {
          finalCallbackRef.current(text);
        }
      }) as never);

      vapi.on("error", ((err: unknown) => {
        if (vapiRef.current !== vapi) return;
        const detail = JSON.stringify(err ?? "");
        if (/krisp|audio-processor|audio-observer/i.test(detail)) return;
        if (/notallowed|permission/i.test(detail)) {
          teardownVapi();
          sessionActiveRef.current = false;
          setSessionActive(false);
          setEngineMode(null);
          setListening(false);
          setInterimText("");
          activeChangeRef.current?.(false);
          setVoiceError(
            bn
              ? "মাইক্রোফোনের অনুমতি দেওয়া হয়নি। ব্রাউজারে মাইক চালু করুন অথবা চ্যাট আইকনে ক্লিক করে লিখুন।"
              : "Microphone access was blocked. Allow microphone permission or tap the chat icon to type.",
          );
          return;
        }
        console.warn("[voice] Vapi error, falling back if possible:", err);
        switchToBrowserFallback(
          "ভয়েস সংযোগ বিচ্ছিন্ন হয়েছে। আবার মাইকে ক্লিক করুন।",
          "Voice connection dropped. Tap Musa'id AI to try again.",
        );
      }) as never);

      await vapi.start(creds.assistant_id, musaidCallOverrides(targetLang));

      // Guard again in case user toggled OFF during vapi.start()
      if (!mountedRef.current || !sessionActiveRef.current || connectSeqRef.current !== mySeq) {
        teardownVapi();
      }
    } catch (err) {
      if (!mountedRef.current || !sessionActiveRef.current || connectSeqRef.current !== mySeq) {
        return;
      }
      const denied = err instanceof DOMException && err.name === "NotAllowedError";
      if (denied) {
        teardownVapi();
        sessionActiveRef.current = false;
        setSessionActive(false);
        setEngineMode(null);
        setListening(false);
        setInterimText("");
        activeChangeRef.current?.(false);
        setVoiceError(
          bn
            ? "মাইক্রোফোনের অনুমতি দেওয়া হয়নি। ব্রাউজারে মাইক চালু করুন অথবা চ্যাট আইকনে ক্লিক করে লিখুন।"
            : "Microphone access was blocked. Allow microphone permission or tap the chat icon to type.",
        );
        return;
      }
      // Vapi unavailable (e.g. missing keys / 503 / quota) -> seamlessly run Continuous Browser Web Speech
      console.warn("[voice] Vapi unavailable, switching to Continuous Web Speech fallback:", err);
      switchToBrowserFallback(
        "ভয়েস চালু করা যায়নি। আবার চেষ্টা করুন অথবা লিখে কমান্ড দিন।",
        "Could not start voice. Try again or type your command.",
      );
    }
  }, [clearVapiSpeechTimer, detachAndAbortBrowser, setEngineMode, switchToBrowserFallback, teardownVapi]);

  const startSession = useCallback(() => {
    const canWebRtc = typeof window !== "undefined" && Boolean(navigator.mediaDevices?.getUserMedia);
    const canBrowser = Boolean(getSpeechRecognitionCtor());
    if (!canWebRtc && !canBrowser) {
      setVoiceError(
        voiceLangRef.current === "bn"
          ? "এই ব্রাউজারে ভয়েস ইনপুট সমর্থিত নয়। চ্যাট আইকনে ক্লিক করে লিখে কমান্ড দিন।"
          : "Voice recognition is not supported in this browser. Tap the chat icon to type your command.",
      );
      return;
    }

    stopSpeaking();
    setVoiceError(null);
    networkRetryRef.current = 0;
    sessionActiveRef.current = true;
    setSessionActive(true);
    activeChangeRef.current?.(true);

    if (credsRef.current && canWebRtc) {
      void connectVapiCall();
    } else if (canBrowser) {
      setEngineMode("browser");
      if (!pausedRef.current && !hiddenRef.current) {
        spawnBrowserRecognition();
      }
    }
  }, [connectVapiCall, setEngineMode, spawnBrowserRecognition]);

  const stopSession = useCallback(() => {
    connectSeqRef.current += 1;
    sessionActiveRef.current = false;
    setSessionActive(false);
    setEngineMode(null);
    activeChangeRef.current?.(false);
    clearRestartTimer();
    teardownVapi();
    detachAndAbortBrowser();
    stopSpeaking();
    setListening(false);
    setInterimText("");
  }, [clearRestartTimer, detachAndAbortBrowser, setEngineMode, teardownVapi]);

  /** Speak a Musa'id reply via Vapi during an active Vapi WebRTC call, or echo-guarded browser TTS otherwise. */
  const speak = useCallback(
    (text: string, lang: Locale, callbacks?: { onStart?: () => void; onEnd?: () => void }) => {
      const cleaned = text.trim();
      if (!cleaned) {
        callbacks?.onEnd?.();
        return;
      }
      const vapi = vapiRef.current;
      if (modeRef.current === "vapi" && vapi) {
        clearVapiSpeechTimer();
        let done = false;
        const finishOnce = () => {
          if (done) return;
          done = true;
          vapiSpeechDoneRef.current = null;
          if (vapiSpeechTimerRef.current !== null && typeof window !== "undefined") {
            window.clearTimeout(vapiSpeechTimerRef.current);
            vapiSpeechTimerRef.current = null;
          }
          callbacks?.onEnd?.();
        };
        vapiSpeechDoneRef.current = finishOnce;
        callbacks?.onStart?.();
        try {
          vapi.say(cleaned, false, true, true);
          const words = Math.max(1, cleaned.split(/\s+/).length);
          const estMs = Math.max(2200, Math.min(16_000, words * 420 + 1800));
          vapiSpeechTimerRef.current = window.setTimeout(finishOnce, estMs);
        } catch {
          finishOnce();
        }
        return;
      }
      speakText(cleaned, lang, callbacks);
    },
    [clearVapiSpeechTimer],
  );

  // Mount support detection + restore continuous session across `/bn ↔ /en` locale switch + tab visibility guard
  useEffect(() => {
    mountedRef.current = true;
    const canWebRtc = typeof window !== "undefined" && Boolean(navigator.mediaDevices?.getUserMedia);
    const canBrowser = Boolean(getSpeechRecognitionCtor());
    const isSup = canWebRtc || canBrowser;
    setSupported(isSup);

    if (initialActive && isSup) {
      sessionActiveRef.current = true;
      setSessionActive(true);
      if (typeof document === "undefined" || !document.hidden) {
        if (credsRef.current && canWebRtc) {
          void connectVapiCall();
        } else if (canBrowser) {
          setEngineMode("browser");
          if (!pausedRef.current) {
            scheduleBrowserRestart(320, spawnBrowserRecognition);
          }
        }
      }
    }

    const handleVisibility = () => {
      const hidden = typeof document !== "undefined" && document.hidden;
      hiddenRef.current = hidden;
      if (!sessionActiveRef.current) return;
      if (modeRef.current === "browser") {
        if (hidden) {
          clearRestartTimer();
          detachAndAbortBrowser();
        } else if (!pausedRef.current) {
          scheduleBrowserRestart(300, spawnBrowserRecognition);
        }
      }
    };

    if (typeof document !== "undefined") {
      hiddenRef.current = document.hidden;
      document.addEventListener("visibilitychange", handleVisibility);
    }

    return () => {
      mountedRef.current = false;
      connectSeqRef.current += 1;
      if (typeof document !== "undefined") {
        document.removeEventListener("visibilitychange", handleVisibility);
      }
      clearRestartTimer();
      teardownVapi();
      detachAndAbortBrowser();
      stopSpeaking();
    };
  }, [
    clearRestartTimer,
    connectVapiCall,
    detachAndAbortBrowser,
    initialActive,
    scheduleBrowserRestart,
    setEngineMode,
    spawnBrowserRecognition,
    teardownVapi,
  ]);

  // Synchronize Browser Web Speech pause/resume & mid-session language switch for BOTH engines
  useEffect(() => {
    if (!sessionActive) {
      lastBrowserLangRef.current = null;
      return;
    }

    // Vapi WebRTC mode: stay continuously connected during busy/speaking; only reconnect if language toggled
    if (mode === "vapi") {
      if (vapiRef.current && vapiLangRef.current && vapiLangRef.current !== voiceLang) {
        void connectVapiCall();
      }
      return;
    }

    // Browser Web Speech fallback mode: strict half-duplex echo guard + auto-restart
    if (mode === "browser") {
      if (paused) {
        clearRestartTimer();
        detachAndAbortBrowser();
        return;
      }
      if (hiddenRef.current) return;
      if (recRef.current && lastBrowserLangRef.current === voiceLang) {
        return;
      }
      if (recRef.current && lastBrowserLangRef.current !== voiceLang) {
        detachAndAbortBrowser();
      }
      scheduleBrowserRestart(280, spawnBrowserRecognition);
    }
  }, [
    mode,
    paused,
    sessionActive,
    voiceLang,
    clearRestartTimer,
    connectVapiCall,
    detachAndAbortBrowser,
    scheduleBrowserRestart,
    spawnBrowserRecognition,
  ]);

  return {
    supported,
    sessionActive,
    listening,
    mode,
    interimText,
    voiceError,
    setVoiceError,
    startSession,
    stopSession,
    speak,
    // Legacy aliases for safe compatibility
    startListening: startSession,
    stopListening: stopSession,
  };
}
