"use client";

import { useState, useCallback, useRef, useEffect } from "react";
import type { Locale } from "../i18n/config";
import type {
  TriageCaptionEvent,
  VoiceProviderConfig,
  VoiceSessionState,
} from "./types";

const SAMPLE_FOLLOWUPS_BN = [
  "এই সমস্যা কতদিন ধরে চলছে এবং সময়ের সাথে কি বাড়ছে?",
  "এর সাথে কি জ্বর, শ্বাসকষ্ট বা বুকে ব্যথার মতো কোনো লক্ষণ আছে?",
  "আপনার বয়স কত এবং আগে থেকে ডায়াবেটিস বা উচ্চ রক্তচাপ আছে কি?",
  "আপনি কি নিয়মিত কোনো ওষুধ খাচ্ছেন বা কোনো ওষুধে অ্যালার্জি আছে?",
  "ধন্যবাদ। আপনার তথ্য সংগ্রহ করা হয়েছে। এখন সারাংশ দেখে কাছাকাছি উপযুক্ত ডাক্তার নির্বাচন করতে পারেন।",
];

const SAMPLE_FOLLOWUPS_EN = [
  "How long have these symptoms been present, and are they getting worse?",
  "Are you also having fever, shortness of breath, or chest discomfort?",
  "What is your age, and do you have diabetes or high blood pressure?",
  "Do you take any regular medicines or have any known allergies?",
  "Thank you. Your sample triage notes are ready to review before choosing a nearby doctor.",
];

const EMERGENCY_TERMS = ["chest pain", "stroke", "bleeding", "breathing", "বুকে", "শ্বাসকষ্ট", "শ্বাস নিতে", "রক্তপাত", "অজ্ঞান"];

function isSampleEmergency(text: string): boolean {
  const lower = text.toLowerCase();
  return EMERGENCY_TERMS.some((term) => lower.includes(term));
}

export function useTriageSessionController(initialLocale: Locale = "bn", resumeSessionId?: string) {
  const [phase, setPhase] = useState<VoiceSessionState>("permission_prompt");
  const [language, setLanguageState] = useState<Locale>(initialLocale);
  const [textMode, setTextMode] = useState(false);
  const [sessionId, setSessionId] = useState<string | null>(resumeSessionId ?? null);
  const [sessionState, setSessionState] = useState<string | null>(null);
  const [interview] = useState({ target: 5, max: 7 });
  const [turns, setTurns] = useState<TriageCaptionEvent[]>([]);
  const [micLevel, setMicLevel] = useState(0);
  const [callSeconds, setCallSeconds] = useState(0);
  const [emergencyInstruction, setEmergencyInstruction] = useState<string | null>(null);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const [callActive, setCallActive] = useState(false);
  const [providerConfig, setProviderConfig] = useState<VoiceProviderConfig>({
    provider: "static_preview",
    speakerEnabled: true,
  });

  const timerRef = useRef<ReturnType<typeof setInterval> | null>(null);
  const demoStepRef = useRef(0);

  useEffect(() => {
    if (!callActive) {
      if (timerRef.current) clearInterval(timerRef.current);
      timerRef.current = null;
      return;
    }
    timerRef.current = setInterval(() => {
      setCallSeconds((s) => s + 1);
      setMicLevel(0.25 + Math.abs(Math.sin(Date.now() / 420)) * 0.45);
    }, 1000);
    return () => {
      if (timerRef.current) clearInterval(timerRef.current);
      timerRef.current = null;
    };
  }, [callActive]);

  const greetingFor = useCallback(
    (lang: Locale): TriageCaptionEvent => ({
      role: "assistant",
      text:
        lang === "bn"
          ? "আসসালামু আলাইকুম। আজ আপনার কী শারীরিক সমস্যা হচ্ছে, বলুন।"
          : "Hello. Please describe your symptoms today in Bangla or English.",
      lang,
      at: new Date().toISOString(),
    }),
    []
  );

  const allowMicrophone = useCallback(async () => {
    setErrorMessage(null);
    setSessionId("triage-sample-1");
    setSessionState("ACTIVE");
    setTextMode(false);
    setCallActive(true);
    setPhase("ringing");
    setTurns([greetingFor(language)]);

    setTimeout(() => {
      setPhase("listening");
      setTurns((prev) => [
        ...prev,
        {
          role: "patient",
          text:
            language === "bn"
              ? "তিন সপ্তাহ ধরে আমার দুই পা ফুলে আছে আর দুর্বল লাগে। আমার ডায়াবেটিস আছে।"
              : "My feet have been swollen for three weeks and I feel tired. I have diabetes.",
          lang: language,
          at: new Date().toISOString(),
        },
      ]);
    }, 900);

    setTimeout(() => {
      setPhase("speaking");
      setTurns((prev) => [
        ...prev,
        {
          role: "assistant",
          text:
            language === "bn"
              ? "শ্বাসকষ্ট বা বুকে ব্যথা আছে কি? না থাকলে আমরা কাছাকাছি সাধারণ মেডিসিন ডাক্তার দেখাতে পারি।"
              : "Do you have chest pain or shortness of breath? If not, we can match you with a nearby General Medicine doctor.",
          lang: language,
          at: new Date().toISOString(),
        },
      ]);
    }, 2200);
  }, [greetingFor, language]);

  const startTextSession = useCallback(async () => {
    setErrorMessage(null);
    setCallActive(false);
    setTextMode(true);
    setSessionId("triage-sample-1");
    setSessionState("ACTIVE");
    setPhase("listening");
    setTurns((prev) => (prev.length > 0 ? prev : [greetingFor(language)]));
  }, [greetingFor, language]);

  const sendTextTurn = useCallback(
    async (text: string) => {
      const cleaned = text.trim();
      if (!cleaned) return;
      const patientEvent: TriageCaptionEvent = {
        role: "patient",
        text: cleaned,
        lang: language,
        at: new Date().toISOString(),
      };
      setTurns((prev) => [...prev, patientEvent]);

      if (isSampleEmergency(cleaned)) {
        setPhase("emergency");
        setCallActive(false);
        setSessionState("EMERGENCY_PATHWAY");
        setEmergencyInstruction(
          language === "bn"
            ? "জরুরি সতর্কতা (ডেমো): বুকে ব্যথা বা শ্বাসকষ্ট বিপজ্জনক লক্ষণ হতে পারে। অনুগ্রহ করে অবিলম্বে ৯৯৯-এ কল করুন অথবা নিকটস্থ হাসপাতালের জরুরি বিভাগে যান।"
            : "Emergency preview alert: Chest pain or severe breathing trouble may be urgent. Call 999 or go to the nearest emergency hospital immediately."
        );
        return;
      }

      const pool = language === "bn" ? SAMPLE_FOLLOWUPS_BN : SAMPLE_FOLLOWUPS_EN;
      const replyText = pool[Math.min(demoStepRef.current, pool.length - 1)];
      demoStepRef.current += 1;
      setTurns((prev) => [
        ...prev,
        {
          role: "assistant",
          text: replyText,
          lang: language,
          at: new Date().toISOString(),
        },
      ]);
    },
    [language]
  );

  const setLanguage = useCallback((lang: Locale) => {
    setLanguageState(lang);
  }, []);

  const setMuted = useCallback((muted: boolean) => {
    setPhase(muted ? "paused" : "listening");
  }, []);

  const pause = useCallback(async () => {
    setPhase("paused");
  }, []);

  const resume = useCallback(async () => {
    setPhase("listening");
  }, []);

  const switchToText = useCallback(() => {
    setCallActive(false);
    setTextMode(true);
    setPhase("listening");
  }, []);

  const finish = useCallback(async (): Promise<string | null> => {
    setCallActive(false);
    setSessionState("SUMMARY_PENDING_REVIEW");
    return sessionId ?? "triage-sample-1";
  }, [sessionId]);

  const end = useCallback(async () => {
    setCallActive(false);
    setPhase("ended");
    setSessionState("ENDED_BY_PATIENT");
  }, []);

  const updateProvider = useCallback((patch: Partial<VoiceProviderConfig>) => {
    setProviderConfig((prev) => ({ ...prev, ...patch }));
  }, []);

  const patientTurnCount = turns.filter((t) => t.role === "patient").length;

  return {
    phase,
    language,
    textMode,
    sessionId,
    sessionState,
    interview,
    turns,
    micLevel,
    callSeconds,
    callActive,
    emergencyInstruction,
    errorMessage,
    loadingResume: false,
    notFound: false,
    voicePlaceholderActive: false,
    audioDevices: [] as Array<{ deviceId: string; label: string }>,
    providerConfig,
    patientTurnCount,
    setLanguage,
    setMuted,
    allowMicrophone,
    startTextSession,
    switchToText,
    sendTextTurn,
    pause,
    resume,
    finish,
    end,
    updateProvider,
  };
}
