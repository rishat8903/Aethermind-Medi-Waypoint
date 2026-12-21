import React, { useEffect, useRef, useState } from "react";
import { Mic, MicOff, Phone, PhoneOff } from "lucide-react";
import { CallBlob } from "../../components/VoiceCall/CallBlob";
import type { Locale } from "../../i18n/config";
import type { ProviderCredentials } from "../../voice/types";
import { VapiVoiceClient } from "../../voice/vapiClient";
import { buttonVariants } from "../../components/ui/button";

type Turn = { role: "user" | "model"; text: string };
type Draft = { sleep?: number | null; activity?: number | null; meal?: string | null };
type Result = { emergency: string } | { reply: string; draft: Draft };

export function WellnessAudit({ locale, topic, opening, onTurn, onReview }: {
  topic?: string;
  opening: string;
  locale: Locale;
  onTurn: <T>(payload: { turns: Turn[] } | { voice: true }) => Promise<T>;
  onReview: (draft: Draft, meal: string) => void;
}) {
  const bn = locale === "bn";
  const [turns, setTurns] = useState<Turn[]>([]);
  const [draft, setDraft] = useState<Draft>({});
  const [text, setText] = useState("");
  const [partial, setPartial] = useState("");
  const [error, setError] = useState("");
  const [urgent, setUrgent] = useState("");
  const [pending, setPending] = useState(false);
  const [retryable, setRetryable] = useState(false);
  const [muted, setMuted] = useState(false);
  const [level, setLevel] = useState(0);
  const [phase, setPhase] = useState<"off" | "connecting" | "listening" | "speaking">("off");
  const client = useRef<VapiVoiceClient | null>(null);
  const history = useRef<Turn[]>([]);
  const generation = useRef(0);
  const timer = useRef<ReturnType<typeof setTimeout> | undefined>(undefined);
  const log = useRef<HTMLDivElement>(null);
  const fallback = bn ? "কল সংযোগ হয়নি। লিখে চালিয়ে যান।" : "Call unavailable. You can continue by typing.";

  useEffect(() => () => {
    generation.current++;
    clearTimeout(timer.current);
    void client.current?.end();
    client.current = null;
  }, []);
  useEffect(() => { if (log.current) log.current.scrollTop = log.current.scrollHeight; }, [turns, partial]);

  function hangUp() {
    const call = client.current;
    client.current = null;
    clearTimeout(timer.current);
    setPhase("off");
    setMuted(false);
    setLevel(0);
    setPartial("");
    void call?.end();
  }

  async function send(value?: string) {
    const id = ++generation.current;
    const previous = history.current.at(-1);
    const messages: Turn[] = value === undefined ? history.current
      : previous?.role === "user" && previous.text.length + value.length < 1500
      ? [...history.current.slice(0, -1), { role: "user", text: `${previous.text} ${value}` }]
      : [...history.current, { role: "user", text: value }];
    history.current = messages;
    setTurns(messages);
    setPending(true);
    setRetryable(false);
    setError("");
    setDraft({});
    try {
      const result = await onTurn<Result>({ turns: messages });
      // A new speech segment supersedes the old reply, never an emergency.
      if ("emergency" in result) {
        generation.current++;
        hangUp();
        setPending(false);
        setUrgent(result.emergency);
        return;
      }
      if (generation.current !== id) return;
      history.current = [...messages, { role: "model", text: result.reply }];
      setTurns(history.current);
      setDraft(result.draft);
      try {
        client.current?.speakReply(result.reply);
      } catch {
        setError(bn ? "অডিও চালানো যায়নি। উত্তরটি উপরে পড়ুন।" : "Audio playback failed. Read the reply above.");
      }
    } catch (err) {
      if (generation.current !== id) return;
      const status = err instanceof Error && "status" in err ? Number(err.status) : 0;
      if (status === 401 || status === 403) {
        hangUp();
        setError(bn ? "লগইন ও সম্মতি পরীক্ষা করুন।" : "Check your login and wellness consent.");
        return;
      }
      setRetryable(true);
      setError((bn ? "উত্তর পাওয়া যায়নি। আবার চেষ্টা করুন।" : "No reply received. Retry your last message.") + (status ? ` (HTTP ${status})` : ""));
    } finally {
      if (generation.current === id) setPending(false);
    }
  }

  async function start() {
    if (client.current) return;
    const call = new VapiVoiceClient(locale);
    client.current = call;
    setPhase("connecting");
    setError("");
    function fail() {
      if (client.current !== call) return;
      hangUp();
      setError(fallback);
    }
    timer.current = setTimeout(fail, 30000);
    call.on("state", state => {
      if (client.current !== call) return;
      if (state === "ended") hangUp();
      if (state === "connected" || state === "listening" || state === "speaking") {
        clearTimeout(timer.current);
        setPhase(state === "speaking" ? "speaking" : "listening");
      }
    });
    call.on("error", fail);
    call.on("level", value => {
      if (client.current === call) setLevel(value);
    });
    call.on("interim", caption => {
      if (client.current === call) setPartial(caption?.role === "patient" ? caption.text : "");
    });
    call.on("caption", caption => {
      if (client.current === call && caption.role === "patient") void send(caption.text);
    });
    try {
      const credentials = await onTurn<ProviderCredentials>({ voice: true });
      if (client.current !== call) return;
      if (history.current.length && credentials.assistantOverrides) {
        credentials.assistantOverrides.firstMessage = bn
          ? "আমি শুনছি। আগের কথায় ফিরে আসি।"
          : "I'm listening. Let's pick up where we left off.";
      }
      await call.connect(credentials);
    } catch { fail(); }
  }

  if (urgent) return <p role="alert" className="font-semibold text-signal">{urgent}</p>;
  return (
    <section className="grid min-w-0 gap-3 rounded-panel bg-indigo-wash p-5">
      <h3 className="m-0 font-serif text-subheading">{topic || (bn ? "স্বাস্থ্য নিয়ে কথা বলুন" : "Talk about your day")}</h3>
      <p className="m-0 text-dense">{bn ? "এটি স্বয়ংক্রিয় সহায়ক। কথোপকথন এআই প্রক্রিয়া করে। কল শুরু করলে Vapi আপনার অডিও প্রক্রিয়া করবে।" : "This automated assistant uses AI to process your conversation. Starting a call sends audio to Vapi."}</p>
      {phase !== "off" && (
        <div className="grid place-items-center">
          <CallBlob phase={pending ? "thinking" : phase === "connecting" ? "ringing" : phase} level={level} />
        </div>
      )}
      <div ref={log} role="log" className="grid max-h-72 gap-2 overflow-y-auto">
        <span>{opening}</span>
        {turns.map((turn, i) => <p key={i} className={`m-0 max-w-[90%] rounded-panel p-3 [overflow-wrap:anywhere] ${turn.role === "user" ? "ms-auto bg-brand text-brand-foreground" : "bg-surface"}`}>{turn.text}</p>)}
        {partial && <span>{partial}</span>}
      </div>
      <div className="flex flex-wrap items-center gap-3">
        {phase !== "off" && phase !== "connecting" && (
          <button type="button" className={buttonVariants({variant: "secondary"})}
            aria-pressed={muted} onClick={() => {
              client.current?.setMuted(!muted);
              setMuted(!muted);
            }}>
            {muted ? <MicOff size={16}/> : <Mic size={16}/>}
            {muted ? (bn ? "মাইক চালু করুন" : "Unmute") : (bn ? "মাইক বন্ধ করুন" : "Mute")}
          </button>
        )}
        <button type="button" className={buttonVariants({variant: "secondary"})} disabled={phase === "off" && pending} onClick={phase === "off" ? start : hangUp}>
          {phase === "off" ? <Phone size={16}/> : <PhoneOff size={16}/>}
          {phase === "off" ? (bn ? "কল শুরু করুন" : "Start voice call") : (bn ? "কল শেষ করুন" : "End call")}
        </button>
        <span role="status">{pending ? (bn ? "ভাবছি…" : "Thinking…") : phase === "off" ? "" : ({connecting: bn ? "সংযোগ হচ্ছে…" : "Connecting…", speaking: bn ? "বলছি…" : "Speaking…", listening: bn ? "শুনছি…" : "Listening…"})[phase]}</span>
      </div>
      {turns.length >= 60 ? (
        <button type="button" className={buttonVariants()} onClick={() => {
          hangUp();
          history.current = [];
          setTurns([]);
          setDraft({});
          setError("");
        }}>{bn ? "নতুন কথোপকথন" : "Start a new conversation"}</button>
      ) : <form className="flex flex-wrap gap-2" onSubmit={e => {
        e.preventDefault();
        if (!pending && text.trim()) { void send(text.trim()); setText(""); }
      }}>
        <input className="min-h-11 min-w-0 flex-1 rounded-control border border-line bg-surface px-3" maxLength={1500} value={text} onChange={e => setText(e.target.value)} aria-label={bn ? "বার্তা" : "Message"} placeholder={bn ? "এখানে লিখুন…" : "Type a message…"}/>
        <button className={buttonVariants()} disabled={pending || !text.trim()}>{bn ? "পাঠান" : "Send"}</button>
      </form>}
      {error && <span role="alert">{error}</span>}
      {retryable && !pending && (
        <button type="button" className={buttonVariants({variant: "secondary"})} onClick={() => void send()}>
          {bn ? "আবার চেষ্টা করুন" : "Retry last message"}
        </button>
      )}
      {(draft.sleep != null || draft.activity != null || draft.meal) && <button type="button" className={buttonVariants({variant:"secondary"})} onClick={() => { hangUp(); onReview(draft, draft.meal || ""); setDraft({}); setError(bn ? "নিচে খসড়া দেখে সংরক্ষণ করুন।" : "Review the draft below before saving."); }}>
        {bn ? "ফর্মে খসড়া নিন" : "Fill review form"}
      </button>}
    </section>
  );
}
