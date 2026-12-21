"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import type { Locale } from "../../i18n/config";

/**
 * Musa'id voice over a Vapi web call: Vapi hears (speech-to-text) and speaks (its voice),
 * Musa'id's backend decides every reply. The Vapi assistant's own model is replaced for
 * these calls by one told to stay silent, and `say` interrupts anything it still starts.
 * Vapi streams audio over WebRTC, so it works in browsers without Google speech (Brave).
 */
type VapiLike = {
  start(assistantId: string, overrides?: Record<string, unknown>): Promise<unknown>;
  stop(): void | Promise<void>;
  say(message: string, endCallAfterSpoken?: boolean, interruptionsEnabled?: boolean, interruptAssistantEnabled?: boolean): void;
  on(event: string, cb: (...args: never[]) => void): void;
  removeAllListeners?(): void;
};

type VapiMessage = { type?: string; role?: string; transcriptType?: string; transcript?: string };

export interface VapiVoiceCredentials {
  public_key: string;
  assistant_id: string;
}

function musaidCallOverrides(lang: Locale): Record<string, unknown> {
  return {
    firstMessage: "",
    firstMessageMode: "assistant-waits-for-user",
    transcriber: { provider: "11labs", model: "scribe_v2_realtime", language: lang },
    // Musa'id is the brain: keep the Vapi model from answering on its own.
    model: {
      provider: "openai",
      model: "gpt-4o-mini",
      maxTokens: 50,
      messages: [
        {
          role: "system",
          content: "You are muted. Another system answers the user. Reply with exactly one period character: . Never say anything else.",
        },
      ],
    },
    // Do not send these calls to the triage webhook.
    serverMessages: [],
    metadata: { source: "musaid" },
    variableValues: { language: lang === "en" ? "English" : "Bangla" },
  };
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
  loadCredentials,
}: {
  voiceLang: Locale;
  onFinalTranscript: (transcript: string) => void;
  loadCredentials: () => Promise<VapiVoiceCredentials>;
}) {
  const [supported, setSupported] = useState(false);
  const [listening, setListening] = useState(false);
  const [interimText, setInterimText] = useState("");
  const [voiceError, setVoiceError] = useState<string | null>(null);

  const vapiRef = useRef<VapiLike | null>(null);
  const finalCallbackRef = useRef(onFinalTranscript);
  const credsRef = useRef(loadCredentials);

  useEffect(() => {
    finalCallbackRef.current = onFinalTranscript;
    credsRef.current = loadCredentials;
  }, [onFinalTranscript, loadCredentials]);

  const teardown = useCallback(() => {
    const vapi = vapiRef.current;
    vapiRef.current = null;
    if (!vapi) return;
    vapi.removeAllListeners?.();
    try {
      void vapi.stop();
    } catch {
      // already closed
    }
  }, []);

  useEffect(() => {
    setSupported(typeof window !== "undefined" && Boolean(navigator.mediaDevices?.getUserMedia));
    return () => {
      teardown();
      stopSpeaking();
    };
  }, [teardown]);

  const stopListening = useCallback(() => {
    teardown();
    setListening(false);
    setInterimText("");
  }, [teardown]);

  const startListening = useCallback(async () => {
    stopSpeaking();
    teardown();
    setVoiceError(null);
    setInterimText("");
    setListening(true);

    const bn = voiceLang === "bn";
    const fail = (message: string, detail?: unknown) => {
      if (detail !== undefined) console.warn("[voice] Vapi:", detail);
      teardown();
      setListening(false);
      setInterimText("");
      setVoiceError(message);
    };

    try {
      const [{ default: Vapi }, creds] = await Promise.all([
        import("@vapi-ai/web") as unknown as Promise<{ default: new (key: string) => VapiLike }>,
        credsRef.current(),
      ]);
      const vapi = new Vapi(creds.public_key);
      vapiRef.current = vapi;

      vapi.on("call-end", () => {
        if (vapiRef.current !== vapi) return;
        vapiRef.current = null;
        setListening(false);
        setInterimText("");
      });
      vapi.on("message", ((m: VapiMessage) => {
        if (vapiRef.current !== vapi || m?.type !== "transcript" || m.role !== "user") return;
        const text = (m.transcript ?? "").trim();
        if (!text) return;
        if (m.transcriptType === "partial") {
          setInterimText(text);
          return;
        }
        setInterimText("");
        finalCallbackRef.current(text);
      }) as never);
      vapi.on("error", ((err: unknown) => {
        if (vapiRef.current !== vapi) return;
        const detail = JSON.stringify(err ?? "");
        if (/meeting has ended|ejection|ended/i.test(detail)) {
          stopListening();
          return;
        }
        if (/krisp|audio-processor|audio-observer/i.test(detail)) return; // non-fatal audio notices
        fail(
          bn ? "ভয়েস সংযোগ বিচ্ছিন্ন হয়েছে। আবার মাইকে ক্লিক করুন।" : "Voice connection dropped. Tap the mic to try again.",
          err,
        );
      }) as never);

      await vapi.start(creds.assistant_id, musaidCallOverrides(voiceLang));
    } catch (err) {
      const denied = err instanceof DOMException && err.name === "NotAllowedError";
      fail(
        denied
          ? bn
            ? "মাইক্রোফোনের অনুমতি দেওয়া হয়নি। ব্রাউজারে মাইক চালু করুন অথবা চ্যাট আইকনে ক্লিক করে লিখুন।"
            : "Microphone access was blocked. Allow microphone permission or tap the chat icon to type."
          : bn
            ? "ভয়েস চালু করা যায়নি। আবার চেষ্টা করুন অথবা লিখে কমান্ড দিন।"
            : "Could not start voice. Try again or type your command.",
        err,
      );
    }
  }, [voiceLang, teardown, stopListening]);

  /** Speak a Musa'id reply in the Vapi voice during a call; the browser voice is the fallback when no call is open. */
  const speak = useCallback((text: string, lang: Locale) => {
    const vapi = vapiRef.current;
    if (vapi && text.trim()) {
      vapi.say(text.trim(), false, true, true);
      return;
    }
    speakText(text, lang);
  }, []);

  return {
    supported,
    listening,
    interimText,
    voiceError,
    setVoiceError,
    startListening,
    stopListening,
    speak,
  };
}
