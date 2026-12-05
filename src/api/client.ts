import type { Locale } from "../i18n/config";

export const KNOWN_ERROR_CODES = new Set([
  "validation_error",
  "not_authenticated",
  "mfa_required",
  "permission_denied",
  "consent_required",
  "csrf_failed",
  "not_found",
  "transition_not_allowed",
  "slot_unavailable",
  "idempotency_conflict",
  "duplicate_candidate",
  "stale_version",
  "sync_pending",
  "rate_limited",
  "fhir_unavailable",
  "provider_unavailable",
]);

export class ApiError extends Error {
  readonly status: number;
  readonly code: string;
  readonly fieldErrors: Record<string, string[]>;
  readonly requestId?: string;
  readonly i18nKey: string;
  readonly rawBody?: unknown;

  constructor(params: {
    status: number;
    code: string;
    message: string;
    fieldErrors?: Record<string, string[]>;
    requestId?: string;
    rawBody?: unknown;
  }) {
    super(params.message);
    this.name = "ApiError";
    this.status = params.status;
    this.code = params.code;
    this.fieldErrors = params.fieldErrors ?? {};
    this.requestId = params.requestId;
    this.i18nKey = KNOWN_ERROR_CODES.has(params.code) ? `error.${params.code}` : "error.generic";
    this.rawBody = params.rawBody;
  }
}

export function createIntentIdempotencyKey(): string {
  return "xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx".replace(/[xy]/g, (c) => {
    const r = (Math.random() * 16) | 0;
    const v = c === "x" ? r : (r & 0x3) | 0x8;
    return v.toString(16);
  });
}

export function readCsrfCookie(): string {
  return "";
}

export interface ApiClientOptions {
  baseUrl?: string;
  getCsrfToken?: () => string;
  getLocale?: () => Locale;
  onUnauthenticated?: () => void;
  onMfaRequired?: () => void;
}

export interface RequestOptions {
  body?: unknown;
  idempotencyKey?: string;
  expectedVersion?: number;
  headers?: Record<string, string>;
}

export interface MockApiClient {
  request: <T = unknown>(
    method: "GET" | "POST" | "PUT" | "PATCH" | "DELETE",
    path: string,
    reqOptions?: RequestOptions
  ) => Promise<{ data: T; status: number }>;
  get: <T = unknown>(path: string, opts?: RequestOptions) => Promise<{ data: T; status: number }>;
  post: <T = unknown>(path: string, opts?: RequestOptions) => Promise<{ data: T; status: number }>;
  patch: <T = unknown>(path: string, opts?: RequestOptions) => Promise<{ data: T; status: number }>;
  delete: <T = unknown>(path: string, opts?: RequestOptions) => Promise<{ data: T; status: number }>;
}
