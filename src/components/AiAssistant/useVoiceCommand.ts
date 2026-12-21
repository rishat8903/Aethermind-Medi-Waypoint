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

export function speakText(text: string, lang: Locale): void {
  if (typeof window === "undefined" || !("speechSynthesis" in window)) return;
  const cleaned = text.trim();
  if (!cleaned) return;
  try {
    window.speechSynthesis.cancel();
    const utter = new SpeechSynthesisUtterance(cleaned);
    utter.lang = lang === "bn" ? "bn-BD" : "en-US";
    utter.rate = 1.02;
    const voices = window.speechSynthesis.getVoices();
    const prefix = lang === "bn" ? "bn" : "en";
    const preferred = voices.find((v) => v.lang.toLowerCase().startsWith(prefix));
    if (preferred) utter.voice = preferred;
    window.speechSynthesis.speak(utter);
  } catch {
    // Ignore browser TTS restrictions
  }
}

export function stopSpeaking(): void {
  if (typeof window === "undefined" || !("speechSynthesis" in window)) return;
  try {
    window.speechSynthesis.cancel();
  } catch {
    // Ignore
  }
}

export function useVoiceCommand({
  voiceLang,
  onFinalTranscript,
}: {
  voiceLang: Locale;
  onFinalTranscript: (transcript: string) => void;
}) {
  const [supported, setSupported] = useState(false);
  const [listening, setListening] = useState(false);
  const [interimText, setInterimText] = useState("");
  const [voiceError, setVoiceError] = useState<string | null>(null);

  const recRef = useRef<SpeechRecognitionLike | null>(null);
  const finalCallbackRef = useRef(onFinalTranscript);
  const finalBufferRef = useRef("");
  const deliveredRef = useRef(false);

  useEffect(() => {
    finalCallbackRef.current = onFinalTranscript;
  }, [onFinalTranscript]);

  useEffect(() => {
    setSupported(Boolean(getSpeechRecognitionCtor()));
    return () => {
      try {
        recRef.current?.abort();
      } catch {
        // Ignore
      }
      stopSpeaking();
    };
  }, []);

  const stopListening = useCallback(() => {
    try {
      recRef.current?.stop();
    } catch {
      // Ignore
    }
    setListening(false);
  }, []);

  const startListening = useCallback(() => {
    const Ctor = getSpeechRecognitionCtor();
    if (!Ctor) {
      setVoiceError(
        voiceLang === "bn"
          ? "এই ব্রাউজারে ভয়েস ইনপুট সমর্থিত নয়। চ্যাট আইকনে ক্লিক করে লিখে কমান্ড দিন।"
          : "Voice recognition is not supported in this browser. Tap the chat icon to type your command.",
      );
      return;
    }

    stopSpeaking();
    setVoiceError(null);
    setInterimText("");
    finalBufferRef.current = "";
    deliveredRef.current = false;

    try {
      recRef.current?.abort();
    } catch {
      // Ignore
    }

    const rec = new Ctor();
    rec.lang = voiceLang === "bn" ? "bn-BD" : "en-US";
    rec.continuous = false;
    rec.interimResults = true;
    rec.maxAlternatives = 1;

    rec.onstart = () => {
      setListening(true);
    };

    rec.onresult = (event) => {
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
      setListening(false);
      if (event.error === "not-allowed" || event.error === "service-not-allowed") {
        setVoiceError(
          voiceLang === "bn"
            ? "মাইক্রোফোনের অনুমতি দেওয়া হয়নি। ব্রাউজারে মাইক চালু করুন অথবা চ্যাট আইকনে ক্লিক করে লিখুন।"
            : "Microphone access was blocked. Allow microphone permission or tap the chat icon to type.",
        );
      } else if (event.error === "no-speech") {
        setVoiceError(
          voiceLang === "bn"
            ? "কোনো কথা শোনা যায়নি। আবার মাইকে ক্লিক করে বলুন।"
            : "No speech detected. Tap the mic and try again.",
        );
      } else if (event.error !== "aborted") {
        setVoiceError(
          voiceLang === "bn"
            ? "ভয়েস শুনতে সমস্যা হয়েছে। আবার চেষ্টা করুন।"
            : "Could not hear voice input. Please try again.",
        );
      }
    };

    rec.onend = () => {
      setListening(false);
      const finalText = finalBufferRef.current.trim();
      setInterimText("");
      if (finalText && !deliveredRef.current) {
        deliveredRef.current = true;
        finalCallbackRef.current(finalText);
      }
    };

    recRef.current = rec;
    try {
      rec.start();
    } catch {
      setListening(false);
    }
  }, [voiceLang]);

  return {
    supported,
    listening,
    interimText,
    voiceError,
    setVoiceError,
    startListening,
    stopListening,
  };
}
