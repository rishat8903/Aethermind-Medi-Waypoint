import type { Locale } from "../i18n/config";
import type {
  ProviderCredentials,
  Unsubscribe,
  VoiceClient,
  VoiceClientEventMap,
} from "./types";

/**
 * Vapi web call adapter (MASTERPLAN D-22, Q-05, SECURITY §8.1).
 *
 * Only the random `sessionRef` and language-matching PII-free call overrides
 * (firstMessage, transcriber language, variableValues) are passed to Vapi so
 * Bangla and English calls transcribe and open accurately. No name, phone,
 * record ID, or system prompt is ever sent from the browser (D-08).
 */
type VapiLike = {
  start(
    assistantId: string,
    overrides?: Record<string, unknown>,
    squad?: unknown,
    workflow?: unknown,
    workflowOverrides?: unknown,
    options?: Record<string, unknown>,
  ): Promise<unknown>;
  stop(): void | Promise<void>;
  say(message: string, endCallAfterSpoken: boolean, interruptionsEnabled: boolean): void;
  setMuted(muted: boolean): void;
  on(event: string, cb: (...args: never[]) => void): void;
  removeAllListeners?(): void;
};

type VapiMessage = {
  type?: string;
  role?: string;
  transcriptType?: string;
  transcript?: string;
};

const FALLBACK_FIRST_MESSAGES: Record<Locale, string> = {
  en: "Hello, welcome to Medi-Waypoint. I am your automated health guide, not a doctor. What symptoms are you experiencing today?",
  bn: "আসসালামু আলাইকুম, মেডি-ওয়েপয়েন্টে স্বাগতম। আমি আপনার স্বাস্থ্য নির্দেশিকা, ডাক্তার নই। আপনার কী সমস্যা হচ্ছে? একটু বিস্তারিত বলুন।",
};

const NON_FATAL_ERROR_TYPES = new Set([
  "audio-processing-setup-error",
  "audio-processor-recovery-error",
  "audio-observer-setup-error",
  "local-audio-level-observer-error",
]);

/** Language of a caption line, from its script: Vapi may speak either language whatever the page language is. */
export function captionLanguage(text: string): Locale {
  const bangla = (text.match(/[\u0980-\u09FF]/g) ?? []).length;
  const latin = (text.match(/[A-Za-z]/g) ?? []).length;
  if (bangla === 0 && latin === 0) return "bn";
  return bangla >= latin ? "bn" : "en";
}

function describeVapiError(err: unknown): { type: string; detail: string; isNormalEnd: boolean; isNonFatal: boolean } {
  if (!err || typeof err !== "object") {
    const detail = String(err ?? "").trim();
    return {
      type: "",
      detail,
      isNormalEnd: /meeting has ended|ejection|ended/i.test(detail),
      isNonFatal: false,
    };
  }
  const obj = err as Record<string, unknown>;
  const type = typeof obj.type === "string" ? obj.type : "";
  const nested = obj.error && typeof obj.error === "object" ? (obj.error as Record<string, unknown>) : null;
  const detail = String(
    obj.errorMsg ??
      obj.message ??
      nested?.errorMsg ??
      nested?.message ??
      nested?.msg ??
      (typeof obj.error === "string" ? obj.error : "") ??
      "",
  ).trim();
  const keys = Object.keys(obj);
  const isEmpty = keys.length === 0 && !detail;
  const isNormalEnd =
    isEmpty ||
    /meeting has ended|ejection|left meeting|call ended|ended by/i.test(detail) ||
    type === "ejection";
  const isNonFatal = NON_FATAL_ERROR_TYPES.has(type) || /krisp|audio processor|audio-observer/i.test(detail);
  return { type, detail, isNormalEnd, isNonFatal };
}

function buildFallbackOverrides(creds: ProviderCredentials, lang: Locale): Record<string, unknown> {
  return {
    metadata: { session_ref: creds.sessionRef },
    firstMessage: FALLBACK_FIRST_MESSAGES[lang],
    transcriber: {
      provider: "11labs",
      model: "scribe_v2_realtime",
      language: lang,
    },
    variableValues: {
      language: lang === "en" ? "English" : "Bangla",
    },
  };
}

export class VapiVoiceClient implements VoiceClient {
  private vapi: VapiLike | null = null;
  private lang: Locale;
  private ended = false;
  private lastFinalByRole: { patient: string; assistant: string } = { patient: "", assistant: "" };
  private listeners: {
    [K in keyof VoiceClientEventMap]: Set<(payload: VoiceClientEventMap[K]) => void>;
  } = { state: new Set(), caption: new Set(), interim: new Set(), level: new Set(), error: new Set() };

  constructor(
    initialLanguage: Locale = "bn",
    private readonly loadSdk: () => Promise<{ default: new (key: string) => VapiLike }> = () =>
      import("@vapi-ai/web") as unknown as Promise<{ default: new (key: string) => VapiLike }>,
  ) {
    this.lang = initialLanguage;
  }

  private emit<K extends keyof VoiceClientEventMap>(event: K, payload: VoiceClientEventMap[K]) {
    for (const cb of this.listeners[event]) cb(payload);
  }

  on<K extends keyof VoiceClientEventMap>(event: K, cb: (payload: VoiceClientEventMap[K]) => void): Unsubscribe {
    this.listeners[event].add(cb);
    return () => {
      this.listeners[event].delete(cb);
    };
  }

  async connect(creds: ProviderCredentials, stream?: MediaStream | null): Promise<void> {
    // Vapi opens its own microphone; release the permission-probe stream first.
    if (stream) for (const track of stream.getTracks()) track.stop();
    this.ended = false;
    this.lastFinalByRole = { patient: "", assistant: "" };
    this.emit("state", "ringing");
    try {
      const assistantId = creds.assistantId;
      if (!assistantId) throw new Error("missing_assistant");
      const { default: Vapi } = await this.loadSdk();
      if (this.ended) return;
      const vapi = new Vapi(creds.token);
      this.vapi = vapi;

      vapi.on("call-start", () => {
        if (this.ended) return;
        this.emit("state", "connected");
        setTimeout(() => !this.ended && this.emit("state", "listening"), 600);
      });
      vapi.on("speech-start", () => {
        if (!this.ended) this.emit("state", "speaking");
      });
      vapi.on("speech-end", () => {
        if (!this.ended) this.emit("state", "listening");
      });
      vapi.on("volume-level", ((level: number) => {
        if (!this.ended) this.emit("level", Math.max(0, Math.min(1, level)));
      }) as never);

      vapi.on("message", ((m: VapiMessage) => {
        if (this.ended || !m) return;
        // Vapi emits both `transcript` and `transcript[transcriptType="final"]`; listen only to `transcript` to avoid duplicates.
        if (m.type !== "transcript" || !m.transcript) return;
        const text = m.transcript.trim();
        if (!text) return;

        const role = m.role === "user" ? "patient" : "assistant";
        const detectedLang = captionLanguage(text);

        if (m.transcriptType === "partial") {
          this.emit("interim", { role, text, lang: detectedLang });
          return;
        }

        // Clear any live partial line once a final segment arrives.
        this.emit("interim", null);

        // Guard against duplicate consecutive final events carrying the exact same text.
        if (this.lastFinalByRole[role] === text) return;
        this.lastFinalByRole[role] = text;
        this.lastFinalByRole[role === "patient" ? "assistant" : "patient"] = "";

        this.emit("caption", {
          role,
          text,
          lang: detectedLang,
          at: new Date().toISOString(),
        });
      }) as never);

      vapi.on("call-end", () => {
        this.ended = true;
        this.emit("interim", null);
        this.emit("level", 0);
        this.emit("state", "ended");
      });

      vapi.on("error", ((err: unknown) => {
        if (this.ended) return;
        const info = describeVapiError(err);
        if (info.isNonFatal) {
          console.warn("[VapiVoiceClient] non-fatal audio notice:", info.type || info.detail);
          return;
        }
        if (info.isNormalEnd) {
          this.ended = true;
          this.emit("interim", null);
          this.emit("level", 0);
          this.emit("state", "ended");
          return;
        }
        console.warn("[VapiVoiceClient] call interrupted:", info.type, info.detail);
        this.emit("interim", null);
        this.emit("error", {
          code: info.type || "call_error",
          message: info.detail || "The call was interrupted.",
        });
        this.emit("state", "connection_lost");
      }) as never);

      const overrides: Record<string, unknown> = {
        ...buildFallbackOverrides(creds, this.lang),
        ...(creds.assistantOverrides ?? {}),
        metadata: {
          ...((creds.assistantOverrides?.metadata as Record<string, unknown> | undefined) ?? {}),
          session_ref: creds.sessionRef,
        },
      };

      // Disable Krisp WASM client-side noise cancellation (browser WebRTC already applies echo/noise suppression,
      // and Krisp often throws KrispInitError or clips soft Bangla speech).
      const call = await vapi.start(assistantId, overrides, undefined, undefined, undefined, {
        clientSideNoiseCancellationEnabled: false,
      });
      if (this.ended) await vapi.stop();
      else if (call === null) throw new Error("call_start_failed");
    } catch (err) {
      if (this.ended) return;
      const info = describeVapiError(err);
      console.warn("[VapiVoiceClient] call start failed:", info.detail || err);
      this.emit("error", {
        code: "call_start_failed",
        message: info.detail || "Could not start the call.",
      });
      this.emit("state", "connection_lost");
    }
  }

  speakReply(text: string): void {
    if (!this.ended) {
      this.lastFinalByRole.patient = "";
      this.vapi?.say(text, false, true);
    }
  }

  setLanguage(lang: Locale): void {
    this.lang = lang;
  }

  setMuted(muted: boolean): void {
    this.vapi?.setMuted(muted);
  }

  pause(): void {
    this.vapi?.setMuted(true);
    this.emit("state", "paused");
  }

  resume(): void {
    this.vapi?.setMuted(false);
    this.emit("state", "listening");
  }

  /** Stops audio at once (required on emergency, INV-16). */
  async end(): Promise<void> {
    this.ended = true;
    this.emit("interim", null);
    try {
      await this.vapi?.stop();
    } catch {
      // already closed
    }
    this.vapi = null;
    this.emit("level", 0);
    this.emit("state", "ended");
  }
}
