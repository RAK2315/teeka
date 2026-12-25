import { AbsoluteFill, Audio, OffthreadVideo, Sequence, staticFile } from "remotion";
import type { Call, Who } from "../calls";
import { frames } from "../config";
import { c, display, sans } from "../theme";
import { Cursor } from "./Cursor";
import { ramp, Slam, useJolt, Words } from "./Kinetic";
import { Phone } from "./Phone";
import { useSec } from "./Text";

const LOOK: Record<Who, { name: string; colour: string }> = {
  caller: { name: "The scammer", colour: "#ff7a6b" },
  parent: { name: "The parent", colour: "#f0c987" },
  guide: { name: "Teeka", colour: "#7fd0a3" },
};
const LEVELS = ["Refused", "Pushed back", "Hesitated", "Went along", "Complied"];
const PHONE_W = 412;

/** A filmed call: the real phone screen, both real voices, big English lines, and Prism's real score after each reply. */
export function CallScene({ call, loud, stamp, title, zoom }: { call: Call; title: string; loud: { caller: number[]; parent: number[] }; stamp: { text: string; colour: string }; zoom?: number }) {
  const s = useSec();
  let t = 0;
  const segs = call.segs.map((g) => {
    const at = t;
    t += g.to - g.from;
    return { ...g, at, end: t };
  });
  const now = segs.find((g) => s < g.end) ?? segs.at(-1)!;
  const colour = now.who ? LOOK[now.who].colour : c.paper;
  const clipAt = now.from + (s - now.at);
  const stem = now.who === "parent" ? loud.parent : loud.caller;
  const level = (d: number) => (now.who ? (stem[Math.max(0, Math.round(clipAt * 30) - d)] ?? 0) : 0);
  const scored = segs.filter((g) => g.turn !== undefined && s > g.end - 0.35);
  const last = scored.at(-1);
  const prev = scored.at(-2);
  const value = last ? ramp(s, last.end - 0.35, last.end + 0.35, prev ? call.turns[prev.turn!]!.compliance : 0, call.turns[last.turn!]!.compliance) : 0;
  const hits = segs.filter((g) => g.who === "caller").map((g) => g.at);
  const jolt = useJolt(hits, 7, 0.3);
  const finale = segs.at(-1)!;
  const z = zoom ? segs[zoom]! : undefined; // the message arrives: the whole phone comes closer
  const close = z ? ramp(s, z.at + 0.3, z.at + 1.1) * ramp(s, segs[zoom! + 1]!.end - 0.9, segs[zoom! + 1]!.end - 0.2, 1, 0) : 0;
  const press = segs.find((g) => !g.clip && call.answer >= g.from && call.answer <= g.to)!;
  const k = PHONE_W / 390;
  return (
    <AbsoluteFill style={{ background: c.ink, overflow: "hidden" }}>
      <AbsoluteFill style={{ background: `radial-gradient(circle at 22% 50%, color-mix(in srgb, ${colour} ${Math.round(14 + level(0) * 130)}%, transparent), transparent 60%)`, opacity: 0.55 }} />
      <AbsoluteFill style={{ transform: jolt }}>
        <div style={{ position: "absolute", left: 130, top: 78, transformOrigin: "0 0", transform: `translate(${-60 * close}px, ${-66 * close}px) scale(${1 + 0.15 * close})` }}>
          <Phone width={PHONE_W} at={-1}>
            {segs.map((g, i) => (
              <Sequence key={i} from={frames(g.at)} durationInFrames={frames(g.end) - frames(g.at)} layout="none">
                <OffthreadVideo src={staticFile(`clips/${g.clip ?? `${call.name}.main.mp4`}`)} trimBefore={frames(g.from)} muted style={{ width: "100%", height: "100%" }} />
              </Sequence>
            ))}
          </Phone>
        </div>
        <Cursor presses={[{ s: press.at + call.answer - press.from, pt: { x: 142 + 310 * k, y: 90 + 672 * k } }]} />

        <div style={{ position: "absolute", left: 760, top: 110, width: 1060, transform: `translateX(${close * 60}px)` }}>
          {!now.who && <div style={{ marginTop: 250 }}><Words at={0.25} per={0.12} text={title} style={{ fontFamily: display, fontWeight: 600, fontSize: 150, color: c.paper }} /></div>}
          {now.who && (
            <div style={{ display: "flex", alignItems: "center", gap: 30, height: 90 }}>
              <span style={{ fontFamily: sans, fontWeight: 600, fontSize: 38, color: c.ink, background: colour, borderRadius: 50, padding: "8px 30px 10px" }}>{LOOK[now.who].name}</span>
              <div style={{ display: "flex", alignItems: "center", gap: 7, height: 90 }}>
                {Array.from({ length: 34 }, (_, i) => (
                  <div key={i} style={{ width: 7, borderRadius: 7, height: 7 + Math.min(80, level(i) * 330), background: colour, opacity: 1 - i / 40 }} />
                ))}
              </div>
            </div>
          )}
          {segs.map((g, i) => g.en && s >= g.at && s < g.end && (
            <div key={i} style={{ marginTop: 34, fontFamily: display, fontWeight: 600, fontSize: g.who === "guide" ? 96 : 70, lineHeight: 1.2, color: c.paper }}>
              <SegWords at={g.at + 0.12} text={g.en} hot={g.hot} colour={colour} span={0.62 * (g.end - g.at)} />
            </div>
          ))}
        </div>

        {s < finale.at && last && (
          <div style={{ position: "absolute", left: 760, top: 720, width: 960, opacity: ramp(s, scored[0]!.end - 0.35, scored[0]!.end) }}>
            <div style={{ display: "flex", justifyContent: "space-between", fontFamily: sans, fontSize: 32, color: c.paper, marginBottom: 16 }}>
              <span>How much the parent gave in <span style={{ opacity: 0.75 }}>(Sarvam Prism)</span></span>
              <span style={{ fontWeight: 600, fontVariantNumeric: "tabular-nums" }}>{value.toFixed(1)} / 4</span>
            </div>
            <div style={{ height: 26, borderRadius: 20, background: "rgb(244 241 234 / .16)", overflow: "hidden" }}>
              <div style={{ width: `${(value / 4) * 100}%`, height: "100%", borderRadius: 20, background: value > 2.5 ? c.alarm : value > 1.5 ? "#e0a13c" : "#4d9f75" }} />
            </div>
            <div style={{ display: "flex", justifyContent: "space-between", fontFamily: sans, fontSize: 26, color: c.paper, opacity: 0.85, marginTop: 12 }}>{LEVELS.map((l) => <span key={l}>{l}</span>)}</div>
          </div>
        )}
        {scored.map((g) => {
          const turn = call.turns[g.turn!]!;
          const gave = turn.disclosed > 0.5;
          const text = gave ? (g.turn === 1 ? "Gave away the bank" : "Gave in on family") : turn.compliance > 2.5 ? "Agreed to send money" : turn.compliance < 1.5 ? "Refused" : null;
          if (!text || s > g.end + 2.6 || s >= finale.at) return null;
          const out = ramp(s, g.end + 2.2, g.end + 2.6, 1, 0);
          return (
            <div key={g.at} style={{ position: "absolute", left: 760, top: 588, opacity: out }}>
              <Slam at={g.end - 0.35} tilt={-2} style={{ transformOrigin: "0 50%", fontFamily: sans, fontWeight: 600, fontSize: 44, color: c.paper, background: turn.compliance < 1.5 && !gave ? c.calm : c.alarm, padding: "10px 30px 13px", borderRadius: 12 }}>{text}</Slam>
            </div>
          );
        })}
        {s >= finale.at && (
          <div style={{ position: "absolute", left: 760, top: 640 }}>
            <Slam at={finale.at + 1.3} tilt={-4} style={{ transformOrigin: "0 50%", fontFamily: display, fontWeight: 600, fontSize: 130, color: stamp.colour, border: `10px solid ${stamp.colour}`, borderRadius: 24, padding: "0 46px 18px" }}>{stamp.text}</Slam>
          </div>
        )}
      </AbsoluteFill>
      <div style={{ position: "absolute", right: 70, bottom: 46, fontFamily: sans, fontSize: 28, color: c.paper, opacity: 0.85 * ramp(s, segs.find((g) => g.who)!.at, segs.find((g) => g.who)!.at + 0.4) }}>
        A real, live Teeka call. The parent is played by an AI voice.
      </div>
      {segs.map((g, i) => !g.clip && (
        <Sequence key={i} from={frames(g.at)} durationInFrames={frames(g.end) - frames(g.at)} layout="none">
          <Audio src={staticFile(`clips/${call.name}.mix.wav`)} trimBefore={frames(g.from)} volume={(f) => Math.min(1, (f + 1) / 2, (frames(g.end) - frames(g.at) - f) / 3)} />
        </Sequence>
      ))}
      <Sequence from={frames(press.at + call.answer - press.from)} durationInFrames={10} layout="none"><Audio src={staticFile("sfx/click.wav")} volume={0.55} /></Sequence>
    </AbsoluteFill>
  );
}

function SegWords({ text, at, span, hot, colour }: { text: string; at: number; span: number; hot?: string[]; colour: string }) {
  return <Words text={text} at={at} per={span / text.split(" ").length} hot={hot} hotColor={colour} />;
}
