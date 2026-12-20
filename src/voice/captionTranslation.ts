import type { CaptionTranslation, TriageTurnReply } from "../api/queries/types";
import type { Locale } from "../i18n/config";
import { captionLanguage } from "./vapiClient";
import type { TriageCaptionEvent, VoiceClient } from "./types";

type Post = <T>(path: string, body?: unknown) => Promise<T>;

export interface BindCallCaptionsOptions {
  client: VoiceClient;
  uiLanguage: Locale;
  getSessionId: () => string | null;
  post: Post;
  setTurns: (update: (prev: TriageCaptionEvent[]) => TriageCaptionEvent[]) => void;
  onEmergency?: (instruction: string) => void;
}

function normalizeChunk(text: string): string {
  return text.replace(/\s+/g, " ").trim();
}

function mergeUtteranceText(existing: string, incoming: string): string {
  const a = normalizeChunk(existing);
  const b = normalizeChunk(incoming);
  if (!a) return b;
  if (!b) return a;
  if (a.toLowerCase() === b.toLowerCase()) return a;
  if (a.toLowerCase().endsWith(b.toLowerCase())) return a;
  if (b.toLowerCase().startsWith(a.toLowerCase())) return b;
  return `${a} ${b}`;
}

/**
 * Call captions (D-22):
 * - Merges consecutive finalized chunks from the same speaker into a single smooth bubble so sentences
 *   never break across multiple chat cards.
 * - Replaces the initial backend greeting cleanly when Vapi speaks its opening line so two greetings
 *   do not stack at the top of the call.
 * - Fetches machine translation ONLY when the caption language differs from the user's selected UI
 *   language (debounced per merged bubble so half-sentences are never translated prematurely).
 * - Syncs finalized patient & assistant turns to the backend (`/voice-turns`) so summaries, reports,
 *   and deterministic red-flag emergency checks (INV-8) work reliably even when webhooks cannot reach localhost.
 */
export function bindCallCaptions(opts: BindCallCaptionsOptions): { unbind: () => void; flush: () => Promise<void> } {
  const { client, uiLanguage, getSessionId, post, setTurns, onEmergency } = opts;

  let seq = 0;
  let activeTurn: { id: string; role: "patient" | "assistant"; text: string; lang: Locale; at: string } | null = null;
  let hasReceivedFirstCaption = false;
  let translateTimer: ReturnType<typeof setTimeout> | null = null;
  let syncTimer: ReturnType<typeof setTimeout> | null = null;
  let pendingSync: { role: "patient" | "assistant"; text: string; lang: Locale } | null = null;
  const inFlightSyncs = new Set<Promise<void>>();
  let unmounted = false;

  const syncTurnNow = (turn: { role: "patient" | "assistant"; text: string; lang: Locale }): Promise<void> => {
    const id = getSessionId();
    if (!id || !turn.text.trim()) return Promise.resolve();
    const promise = post<TriageTurnReply>(`/triage/sessions/${id}/voice-turns`, {
      role: turn.role,
      text: turn.text,
      language_detected: turn.lang,
    })
      .then((reply) => {
        if (!unmounted && reply.response_policy === "emergency") {
          onEmergency?.(reply.text || "Go to the nearest emergency hospital immediately.");
        }
      })
      .catch(() => undefined)
      .finally(() => {
        inFlightSyncs.delete(promise);
      });
    inFlightSyncs.add(promise);
    return promise;
  };

  const flushSync = async (): Promise<void> => {
    if (syncTimer) {
      clearTimeout(syncTimer);
      syncTimer = null;
    }
    if (pendingSync) {
      const toSend = pendingSync;
      pendingSync = null;
      await syncTurnNow(toSend);
    }
    if (inFlightSyncs.size > 0) {
      await Promise.allSettled([...inFlightSyncs]);
    }
  };

  const scheduleSync = (turn: { role: "patient" | "assistant"; text: string; lang: Locale }) => {
    pendingSync = { ...turn };
    if (syncTimer) clearTimeout(syncTimer);
    syncTimer = setTimeout(() => {
      syncTimer = null;
      if (pendingSync) {
        const toSend = pendingSync;
        pendingSync = null;
        void syncTurnNow(toSend);
      }
    }, 550);
  };

  const scheduleTranslate = (turnId: string, text: string, lang: Locale) => {
    if (translateTimer) clearTimeout(translateTimer);
    // Only translate when the spoken caption is in a DIFFERENT language from the page's active UI language.
    if (lang === uiLanguage) return;
    const id = getSessionId();
    if (!id || text.trim().length < 3) return;
    translateTimer = setTimeout(() => {
      translateTimer = null;
      if (unmounted) return;
      post<CaptionTranslation>(`/triage/sessions/${id}/translate`, { text, source: lang })
        .then((tr) => {
          if (unmounted || !tr.text) return;
          const translation = { text: tr.text, lang: tr.lang, machine: true as const };
          setTurns((prev) => prev.map((x) => (x.id === turnId ? { ...x, translation } : x)));
        })
        .catch(() => undefined);
    }, 450);
  };

  const offCaption = client.on("caption", (c) => {
    const incomingText = normalizeChunk(c.text);
    if (!incomingText) return;

    const isFirstCaption = !hasReceivedFirstCaption;
    hasReceivedFirstCaption = true;

    // If speaker changed, flush the previous speaker's turn to backend immediately.
    if (activeTurn && activeTurn.role !== c.role && pendingSync) {
      const prevSync = pendingSync;
      pendingSync = null;
      if (syncTimer) {
        clearTimeout(syncTimer);
        syncTimer = null;
      }
      void syncTurnNow(prevSync);
    }

    const isMergingSameRole = Boolean(activeTurn && activeTurn.role === c.role);
    const turnId = isMergingSameRole ? activeTurn!.id : `cap-${++seq}`;
    const mergedText = isMergingSameRole ? mergeUtteranceText(activeTurn!.text, incomingText) : incomingText;
    const mergedLang = captionLanguage(mergedText);
    const turnAt = isMergingSameRole ? activeTurn!.at : c.at;

    activeTurn = { id: turnId, role: c.role, text: mergedText, lang: mergedLang, at: turnAt };

    const nextBubble: TriageCaptionEvent = {
      id: turnId,
      role: c.role,
      text: mergedText,
      lang: mergedLang,
      at: turnAt,
    };

    setTurns((prev) => {
      // Replace the initial backend greeting bubble when Vapi speaks its opening line so two greetings don't stack.
      if (isFirstCaption && prev.length === 1 && prev[0]?.role === "assistant" && !prev[0].id && c.role === "assistant") {
        return [nextBubble];
      }

      const existingIdx = prev.findIndex((x) => x.id === turnId);
      if (existingIdx !== -1) {
        const existing = prev[existingIdx];
        const updated: TriageCaptionEvent = {
          ...existing,
          ...nextBubble,
          translation: mergedLang === uiLanguage ? undefined : existing.translation,
        };
        return [...prev.slice(0, existingIdx), updated, ...prev.slice(existingIdx + 1)];
      }

      return [...prev, nextBubble];
    });

    scheduleTranslate(turnId, mergedText, mergedLang);
    scheduleSync({ role: c.role, text: mergedText, lang: mergedLang });
  });

  return {
    unbind: () => {
      unmounted = true;
      offCaption();
      if (translateTimer) clearTimeout(translateTimer);
      if (syncTimer) clearTimeout(syncTimer);
    },
    flush: flushSync,
  };
}
