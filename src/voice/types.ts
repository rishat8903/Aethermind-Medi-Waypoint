import type { Locale } from "../i18n/config";

export type VoiceProviderId = "static_preview" | "browser_preview";

export interface VoiceProviderConfig {
  provider: VoiceProviderId;
  speakerEnabled?: boolean;
  selectedDeviceId?: string;
}

export interface ProviderCredentials {
  sessionRef: string;
  provider?: string;
  token: string;
  expiresAt?: string;
}

export type VoiceSessionState =
  | "permission_prompt"
  | "permission_denied"
  | "unsupported_browser"
  | "connecting"
  | "ringing"
  | "connected"
  | "listening"
  | "paused"
  | "thinking"
  | "speaking"
  | "reconnecting"
  | "connection_lost"
  | "ended"
  | "emergency";

export interface TriageCaptionEvent {
  role: "patient" | "assistant";
  text: string;
  lang: Locale;
  at: string;
  translation?: { text: string; lang: Locale; machine: true };
}

export interface TriageDraftSummary {
  sessionId: string;
  patientWords: string;
  chiefComplaint: string;
  duration: string;
  severity: string;
  additionalNotes: string;
  redFlagStatus: string;
  suggestedSpecialtyBn: string;
  suggestedSpecialtyEn: string;
  turnCount: number;
}

export type VoiceClientEventMap = {
  state: VoiceSessionState;
  caption: TriageCaptionEvent;
  level: number;
  error: { code: string; message: string };
};

export type Unsubscribe = () => void;

export interface VoiceClient {
  connect(creds: ProviderCredentials, stream?: MediaStream | null): Promise<void>;
  on<K extends keyof VoiceClientEventMap>(
    event: K,
    cb: (payload: VoiceClientEventMap[K]) => void
  ): Unsubscribe;
  setLanguage(lang: Locale): void;
  setMuted?(muted: boolean): void;
  pause(): void;
  resume(): void;
  end(): Promise<void>;
}
