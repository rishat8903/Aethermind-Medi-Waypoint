import { generateProvisionalCode } from "./provisionalCode";
import { createIntentIdempotencyKey } from "../api/client";
import type { EmergencyMinimumPayload } from "./queue";

export type OfflineItemKind =
  | "patient_create"
  | "standard_referral"
  | "emergency_referral"
  | "referral_action";

export type UnifiedSyncState =
  | "SAVED_LOCAL"
  | "PENDING_SYNC"
  | "SYNCING"
  | "SYNCED"
  | "FAILED"
  | "AUTH_REQUIRED";

export type SyncErrorKind =
  | "network_unavailable"
  | "auth_required"
  | "permission_denied"
  | "validation_rejected"
  | "conflict"
  | "server_unavailable"
  | "decryption_key_unavailable"
  | "unknown";

export const PERMANENT_ERROR_KINDS: ReadonlySet<SyncErrorKind> = new Set([
  "validation_rejected",
  "permission_denied",
  "conflict",
  "decryption_key_unavailable",
]);

export interface OfflinePatientPayload {
  given_name: string;
  family_name?: string;
  name_bn?: string;
  sex: "male" | "female" | "other" | "unknown";
  estimated_age?: number | null;
  birth_date?: string | null;
  phone?: string | null;
  area_id?: string | null;
  identifiers?: Array<{ system: string; value: string; verified?: boolean }>;
}

export interface OfflineStandardReferralPayload {
  patient_id: string;
  patient_system_id?: string | null;
  receiver_facility_id: string;
  receiver_practitioner_id?: string | null;
  encounter_id?: string | null;
  urgency: "routine" | "urgent" | "emergency";
  reason: string;
  summary?: Record<string, unknown>;
}

export interface OfflineReferralActionPayload {
  referral_id: string;
  action: "acknowledge" | "decline" | "start" | "record_outcome" | "request_consent" | "close" | "close_with_exception";
  expected_version?: number | null;
  body?: Record<string, unknown>;
}

export type UnifiedPayload =
  | OfflinePatientPayload
  | OfflineStandardReferralPayload
  | EmergencyMinimumPayload
  | OfflineReferralActionPayload;

export interface DecryptedUnifiedItem<T extends UnifiedPayload = UnifiedPayload> {
  queueId: string;
  kind: OfflineItemKind;
  idempotencyKey: string;
  ownerUserId: string;
  facilityId: string;
  provisionalCode?: string | null;
  tempEntityRef?: string | null;
  targetReferralId?: string | null;
  dependsOnQueueId?: string | null;
  sequenceOrder: number;
  createdAtDevice: string;
  syncState: UnifiedSyncState;
  attempts: number;
  lastAttemptAt?: string | null;
  nextRetryAt?: string | null;
  errorKind?: SyncErrorKind | null;
  lastErrorKind?: SyncErrorKind | null;
  lastErrorCode?: string | null;
  payload: T;
}

export interface SyncedReceipt {
  queueId: string;
  kind: OfflineItemKind;
  ownerUserId: string;
  facilityId: string;
  provisionalCode?: string | null;
  serverId?: string | null;
  serverReferenceCode?: string | null;
  serverSystemId?: string | null;
  reconciledPartial?: boolean;
  syncedAt: string;
}

export interface UnifiedTransportResponse {
  status: number;
  body: Record<string, unknown>;
  errorCode?: string;
}

export type UnifiedTransportFn = (item: DecryptedUnifiedItem) => Promise<UnifiedTransportResponse>;

export class UnifiedOfflineQueueStore {
  private items: DecryptedUnifiedItem[] = [];
  private receipts: SyncedReceipt[] = [];
  private listeners = new Set<() => void>();
  private seq = 1;

  private notify() {
    this.listeners.forEach((fn) => fn());
  }

  subscribe(listener: () => void): () => void {
    this.listeners.add(listener);
    return () => {
      this.listeners.delete(listener);
    };
  }

  async enqueueOfflinePatient(params: {
    ownerUserId: string;
    facilityId: string;
    payload: OfflinePatientPayload;
    idempotencyKey?: string;
  }): Promise<DecryptedUnifiedItem<OfflinePatientPayload>> {
    const queueId = createIntentIdempotencyKey();
    const item: DecryptedUnifiedItem<OfflinePatientPayload> = {
      queueId,
      kind: "patient_create",
      idempotencyKey: params.idempotencyKey ?? createIntentIdempotencyKey(),
      ownerUserId: params.ownerUserId,
      facilityId: params.facilityId,
      tempEntityRef: `local-pat-${queueId.slice(0, 8)}`,
      sequenceOrder: this.seq++,
      createdAtDevice: new Date().toISOString(),
      syncState: "SAVED_LOCAL",
      attempts: 0,
      payload: params.payload,
    };
    this.items.unshift(item);
    this.notify();
    return item;
  }

  async enqueueStandardReferral(params: {
    ownerUserId: string;
    facilityId: string;
    facilityShortCode?: string;
    payload: OfflineStandardReferralPayload;
    dependsOnQueueId?: string | null;
    idempotencyKey?: string;
  }): Promise<DecryptedUnifiedItem<OfflineStandardReferralPayload>> {
    const queueId = createIntentIdempotencyKey();
    const shortCode = params.facilityShortCode ?? "SAV";
    const item: DecryptedUnifiedItem<OfflineStandardReferralPayload> = {
      queueId,
      kind: "standard_referral",
      idempotencyKey: params.idempotencyKey ?? createIntentIdempotencyKey(),
      ownerUserId: params.ownerUserId,
      facilityId: params.facilityId,
      provisionalCode: generateProvisionalCode(shortCode, this.seq),
      tempEntityRef: `local-ref-${queueId.slice(0, 8)}`,
      dependsOnQueueId: params.dependsOnQueueId ?? null,
      sequenceOrder: this.seq++,
      createdAtDevice: new Date().toISOString(),
      syncState: "SAVED_LOCAL",
      attempts: 0,
      payload: params.payload,
    };
    this.items.unshift(item);
    this.notify();
    return item;
  }

  async listItemsForUser(userId: string): Promise<DecryptedUnifiedItem[]> {
    return this.items.filter((i) => i.ownerUserId === userId);
  }

  async listSyncedReceiptsForUser(userId: string): Promise<SyncedReceipt[]> {
    return this.receipts.filter((r) => r.ownerUserId === userId);
  }

  async markPendingOffline(userId: string): Promise<void> {
    for (const item of this.items) {
      if (item.ownerUserId === userId && item.syncState === "SYNCING") {
        item.syncState = "PENDING_SYNC";
      }
    }
    this.notify();
  }

  async resumeAfterAuth(userId: string): Promise<number> {
    let count = 0;
    for (const item of this.items) {
      if (item.ownerUserId === userId && item.syncState === "AUTH_REQUIRED") {
        item.syncState = "PENDING_SYNC";
        count += 1;
      }
    }
    if (count > 0) this.notify();
    return count;
  }

  async discardFailedItem(userId: string, queueId: string, _reason?: string): Promise<void> {
    this.items = this.items.filter((i) => !(i.ownerUserId === userId && i.queueId === queueId));
    this.notify();
  }

  async syncForUser(
    userId: string,
    transport: UnifiedTransportFn,
    _opts?: { forceRetry?: boolean }
  ): Promise<void> {
    const mine = this.items.filter((i) => i.ownerUserId === userId);
    for (const item of mine) {
      item.syncState = "SYNCING";
      item.attempts += 1;
      item.lastAttemptAt = new Date().toISOString();
      this.notify();
      try {
        const res = await transport(item);
        if (res.status >= 200 && res.status < 300) {
          this.items = this.items.filter((x) => x.queueId !== item.queueId);
          this.receipts.unshift({
            queueId: item.queueId,
            kind: item.kind,
            ownerUserId: item.ownerUserId,
            facilityId: item.facilityId,
            provisionalCode: item.provisionalCode,
            serverId: typeof res.body.id === "string" ? res.body.id : null,
            serverReferenceCode: typeof res.body.reference_code === "string" ? res.body.reference_code : null,
            serverSystemId: typeof res.body.system_id === "string" ? res.body.system_id : null,
            syncedAt: new Date().toISOString(),
          });
        } else {
          item.syncState = "FAILED";
          item.lastErrorCode = res.errorCode ?? "sync_error";
        }
      } catch {
        item.syncState = "FAILED";
        item.lastErrorKind = "network_unavailable";
      }
      this.notify();
    }
  }
}
