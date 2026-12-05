import { generateProvisionalCode } from "./provisionalCode";
import { createIntentIdempotencyKey } from "../api/client";

export type EmergencyQueueState =
  | "QUEUED_LOCAL"
  | "SYNCING"
  | "SYNCED"
  | "CONFLICT"
  | "FAILED";

export interface EmergencyVitalItem {
  code: string;
  value: string;
  unit: string;
}

export interface EmergencyMinimumPayload {
  patient_id?: string | null;
  unverified_description?: string;
  reason: string;
  urgency: "emergency" | "urgent";
  vitals: {
    recorded_at: string;
    items: EmergencyVitalItem[];
  };
  treatment_given: string;
  receiver_facility_id?: string | null;
}

export interface DecryptedQueueItem {
  idempotencyKey: string;
  facilityId: string;
  provisionalCode: string;
  createdAtDevice: string;
  state: EmergencyQueueState;
  attempts: number;
  payload: EmergencyMinimumPayload;
  serverConflictVersion?: Record<string, unknown> | null;
}

export interface SyncTransportResult {
  status: number;
  body: Record<string, unknown>;
}

const STALE_THRESHOLD_MS = 72 * 3600 * 1000;

export class EmergencyQueueStore {
  private items: DecryptedQueueItem[] = [];
  private seqCounter = 1;

  async enqueue(params: {
    facilityId: string;
    facilityShortCode: string;
    payload: EmergencyMinimumPayload;
    idempotencyKey?: string;
  }): Promise<DecryptedQueueItem> {
    const item: DecryptedQueueItem = {
      idempotencyKey: params.idempotencyKey ?? createIntentIdempotencyKey(),
      facilityId: params.facilityId,
      provisionalCode: generateProvisionalCode(params.facilityShortCode, this.seqCounter++),
      createdAtDevice: new Date().toISOString(),
      state: "QUEUED_LOCAL",
      attempts: 0,
      payload: params.payload,
      serverConflictVersion: null,
    };
    this.items.unshift(item);
    return item;
  }

  async listItems(): Promise<DecryptedQueueItem[]> {
    return [...this.items];
  }

  async hasStaleItemsOver72Hours(): Promise<boolean> {
    const now = Date.now();
    return this.items.some((item) => now - Date.parse(item.createdAtDevice) > STALE_THRESHOLD_MS);
  }

  async syncAll(transport: (item: DecryptedQueueItem) => Promise<SyncTransportResult>): Promise<void> {
    for (const item of [...this.items]) {
      if (item.state === "CONFLICT") continue;
      item.state = "SYNCING";
      item.attempts += 1;
      try {
        const res = await transport(item);
        if (res.status >= 200 && res.status < 300) {
          this.items = this.items.filter((x) => x.idempotencyKey !== item.idempotencyKey);
        } else if (res.status === 409) {
          item.state = "CONFLICT";
          item.serverConflictVersion = res.body;
        } else {
          item.state = "FAILED";
        }
      } catch {
        item.state = "FAILED";
      }
    }
  }
}
