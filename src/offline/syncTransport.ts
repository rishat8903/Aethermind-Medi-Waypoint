import { ApiError, type createApiClient } from "../api/client";
import type { EmergencyMinimumPayload } from "./queue";
import type {
  DecryptedUnifiedItem,
  OfflinePatientPayload,
  OfflineReferralActionPayload,
  OfflineStandardReferralPayload,
  UnifiedTransportFn,
  UnifiedTransportResponse,
} from "./unifiedQueue";

export type ApiClientLike = Pick<ReturnType<typeof createApiClient>, "get" | "post">;

function asRecord(value: unknown): Record<string, unknown> {
  return value && typeof value === "object" && !Array.isArray(value)
    ? (value as Record<string, unknown>)
    : {};
}

export function createUnifiedSyncTransport(api: ApiClientLike): UnifiedTransportFn {
  return async (item: DecryptedUnifiedItem): Promise<UnifiedTransportResponse> => {
    try {
      if (item.kind === "patient_create") {
        const payload = item.payload as OfflinePatientPayload;
        const res = await api.post<Record<string, unknown>>("/patients/", {
          idempotencyKey: item.idempotencyKey,
          body: payload,
        });
        return { status: res.status, body: asRecord(res.data) };
      }

      if (item.kind === "standard_referral") {
        const payload = item.payload as OfflineStandardReferralPayload;
        const res = await api.post<Record<string, unknown>>("/referrals/", {
          idempotencyKey: item.idempotencyKey,
          body: {
            ...payload,
            provisional_code: item.provisionalCode ?? undefined,
            idempotency_key: item.idempotencyKey,
          },
        });
        return { status: res.status, body: asRecord(res.data) };
      }

      if (item.kind === "emergency_referral") {
        const payload = item.payload as EmergencyMinimumPayload;
        if (!payload.receiver_facility_id) {
          return {
            status: 400,
            body: { error: { code: "validation_error", message: "receiver_missing" } },
            errorCode: "validation_error",
          };
        }
        const res = await api.post<Record<string, unknown>>("/referrals/emergency", {
          idempotencyKey: item.idempotencyKey,
          body: {
            ...payload,
            facility_id: payload.receiver_facility_id,
            provisional_code: item.provisionalCode ?? undefined,
          },
        });
        return { status: res.status, body: asRecord(res.data) };
      }

      const payload = item.payload as OfflineReferralActionPayload;
      const res = await api.post<Record<string, unknown>>(
        `/referrals/${encodeURIComponent(payload.referral_id)}/actions/${encodeURIComponent(payload.action)}`,
        {
          idempotencyKey: item.idempotencyKey,
          expectedVersion: payload.expected_version ?? undefined,
          body: payload.body ?? {},
        }
      );
      return { status: res.status, body: asRecord(res.data) };
    } catch (err) {
      if (err instanceof ApiError) {
        return { status: err.status, body: asRecord(err.rawBody), errorCode: err.code };
      }
      throw err;
    }
  };
}
