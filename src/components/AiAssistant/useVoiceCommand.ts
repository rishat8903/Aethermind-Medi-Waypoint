"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import type { Locale } from "../../i18n/config";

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

  // Cancel any prior utterance cleanly without leaking its timer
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
    utter.onend = () => {
      finishOnce();
    };
    utter.onerror = () => {
      finishOnce();
    };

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
  paused = false,
  initialActive = false,
  onActiveChange,
  onFinalTranscript,
}: {
  voiceLang: Locale;
  /** Pause active mic capture (e.g. while command is running or TTS is speaking) without turning the session off. */
  paused?: boolean;
  /** Restore an active continuous session across route/locale remounts. */
  initialActive?: boolean;
  onActiveChange?: (active: boolean) => void;
  onFinalTranscript: (transcript: string) => void;
}) {
  const [supported, setSupported] = useState(false);
  const [sessionActive, setSessionActive] = useState(false);
  const [listening, setListening] = useState(false);
  const [interimText, setInterimText] = useState("");
  const [voiceError, setVoiceError] = useState<string | null>(null);

  const recRef = useRef<SpeechRecognitionLike | null>(null);
  const lastStartedLangRef = useRef<Locale | null>(null);
  const restartTimerRef = useRef<number | null>(null);
  const networkRetryRef = useRef(0);
  const sessionActiveRef = useRef(false);
  const pausedRef = useRef(paused);
  const voiceLangRef = useRef(voiceLang);
  const hiddenRef = useRef(false);
  const finalCallbackRef = useRef(onFinalTranscript);
  const activeChangeRef = useRef(onActiveChange);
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
    pausedRef.current = paused;
  }, [paused]);

  useEffect(() => {
    voiceLangRef.current = voiceLang;
  }, [voiceLang]);

  const clearRestartTimer = useCallback(() => {
    if (restartTimerRef.current !== null && typeof window !== "undefined") {
      window.clearTimeout(restartTimerRef.current);
      restartTimerRef.current = null;
    }
  }, []);

  const detachAndAbortCurrent = useCallback(() => {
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
    setListening(false);
    setInterimText("");
  }, []);

  const scheduleRestart = useCallback(
    (delayMs: number, spawnFn: () => void) => {
      clearRestartTimer();
      if (typeof window === "undefined") return;
      restartTimerRef.current = window.setTimeout(() => {
        restartTimerRef.current = null;
        if (!mountedRef.current || !sessionActiveRef.current || pausedRef.current || hiddenRef.current) {
          return;
        }
        spawnFn();
      }, delayMs);
    },
    [clearRestartTimer],
  );

  const spawnRecognition = useCallback(() => {
    if (!mountedRef.current || !sessionActiveRef.current || pausedRef.current || hiddenRef.current) {
      return;
    }
    const Ctor = getSpeechRecognitionCtor();
    if (!Ctor) {
      sessionActiveRef.current = false;
      setSessionActive(false);
      activeChangeRef.current?.(false);
      setVoiceError(
        voiceLangRef.current === "bn"
          ? "এই ব্রাউজারে ভয়েস ইনপুট সমর্থিত নয়। চ্যাট আইকনে ক্লিক করে লিখে কমান্ড দিন।"
          : "Voice recognition is not supported in this browser. Tap the chat icon to type your command.",
      );
      return;
    }

    clearRestartTimer();
    detachAndAbortCurrent();

    finalBufferRef.current = "";
    deliveredRef.current = false;

    const rec = new Ctor();
    const targetLang = voiceLangRef.current;
    rec.lang = targetLang === "bn" ? "bn-BD" : "en-US";
    lastStartedLangRef.current = targetLang;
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

      // Permission denied or missing microphone hardware -> turn session OFF cleanly
      if (err === "not-allowed" || err === "service-not-allowed" || err === "audio-capture") {
        fatalError = true;
        sessionActiveRef.current = false;
        setSessionActive(false);
        activeChangeRef.current?.(false);
        setListening(false);
        setVoiceError(
          voiceLangRef.current === "bn"
            ? "মাইক্রোফোনের অনুমতি দেওয়া হয়নি। ব্রাউজারে মাইক চালু করুন অথবা চ্যাট আইকনে ক্লিক করে লিখুন।"
            : "Microphone access was blocked. Allow microphone permission or tap the chat icon to type.",
        );
        return;
      }

      // Silence timeout or controlled abort -> normal in continuous mode; silently re-arm in onend
      if (err === "no-speech" || err === "aborted") {
        return;
      }

      // Transient network hiccup -> retry up to 3 times with backoff before stopping
      if (err === "network") {
        transientNetworkError = true;
        networkRetryRef.current += 1;
        if (networkRetryRef.current > 3) {
          fatalError = true;
          sessionActiveRef.current = false;
          setSessionActive(false);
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

      if (fatalError || !sessionActiveRef.current) {
        return;
      }

      if (finalText && !deliveredRef.current && !pausedRef.current) {
        deliveredRef.current = true;
        finalCallbackRef.current(finalText);
        // If the command turned the session off (e.g. "Stop listening") or paused it, do not schedule restart.
        if (sessionActiveRef.current && !pausedRef.current && !hiddenRef.current) {
          scheduleRestart(240, spawnRecognition);
        }
        return;
      }

      if (sessionActiveRef.current && !pausedRef.current && !hiddenRef.current) {
        const delay = transientNetworkError ? 700 * Math.max(1, networkRetryRef.current) : 260;
        scheduleRestart(delay, spawnRecognition);
      }
    };

    recRef.current = rec;
    try {
      rec.start();
    } catch {
      recRef.current = null;
      setListening(false);
      if (sessionActiveRef.current && !pausedRef.current && !hiddenRef.current) {
        scheduleRestart(350, spawnRecognition);
      }
    }
  }, [clearRestartTimer, detachAndAbortCurrent, scheduleRestart]);

  const startSession = useCallback(() => {
    const Ctor = getSpeechRecognitionCtor();
    if (!Ctor) {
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

    if (!pausedRef.current && !hiddenRef.current) {
      spawnRecognition();
    }
  }, [spawnRecognition]);

  const stopSession = useCallback(() => {
    sessionActiveRef.current = false;
    setSessionActive(false);
    activeChangeRef.current?.(false);
    clearRestartTimer();
    detachAndAbortCurrent();
    stopSpeaking();
  }, [clearRestartTimer, detachAndAbortCurrent]);

  // Mount support detection + optional restore across locale switch + tab visibility guard
  useEffect(() => {
    mountedRef.current = true;
    const isSup = Boolean(getSpeechRecognitionCtor());
    setSupported(isSup);

    if (initialActive && isSup) {
      sessionActiveRef.current = true;
      setSessionActive(true);
      if (!pausedRef.current && typeof document !== "undefined" && !document.hidden) {
        scheduleRestart(320, spawnRecognition);
      }
    }

    const handleVisibility = () => {
      const hidden = typeof document !== "undefined" && document.hidden;
      hiddenRef.current = hidden;
      if (!sessionActiveRef.current) return;
      if (hidden) {
        clearRestartTimer();
        detachAndAbortCurrent();
      } else if (!pausedRef.current) {
        scheduleRestart(300, spawnRecognition);
      }
    };

    if (typeof document !== "undefined") {
      hiddenRef.current = document.hidden;
      document.addEventListener("visibilitychange", handleVisibility);
    }

    return () => {
      mountedRef.current = false;
      if (typeof document !== "undefined") {
        document.removeEventListener("visibilitychange", handleVisibility);
      }
      clearRestartTimer();
      detachAndAbortCurrent();
      stopSpeaking();
    };
  }, [clearRestartTimer, detachAndAbortCurrent, initialActive, scheduleRestart, spawnRecognition]);

  // Synchronize recognition with paused state (busy / speaking) and language switches
  useEffect(() => {
    if (!sessionActive) {
      lastStartedLangRef.current = null;
      return;
    }
    if (paused) {
      clearRestartTimer();
      detachAndAbortCurrent();
      return;
    }
    if (hiddenRef.current) return;
    // If recognition is already running in the same language (e.g. just started inside click gesture), don't abort/restart it.
    if (recRef.current && lastStartedLangRef.current === voiceLang) {
      return;
    }
    if (recRef.current && lastStartedLangRef.current !== voiceLang) {
      detachAndAbortCurrent();
    }
    // Clean 280ms acoustic echo guard after TTS finishes, language switches, or session restore.
    scheduleRestart(280, spawnRecognition);
  }, [paused, sessionActive, voiceLang, clearRestartTimer, detachAndAbortCurrent, scheduleRestart, spawnRecognition]);

  return {
    supported,
    sessionActive,
    listening,
    interimText,
    voiceError,
    setVoiceError,
    startSession,
    stopSession,
    // Keep legacy aliases for safe compatibility
    startListening: startSession,
    stopListening: stopSession,
  };
}
