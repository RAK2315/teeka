import { AbsoluteFill, random } from "remotion";
import { ramp, Ripples, useJolt, Words } from "../lib/Kinetic";
import { useSec } from "../lib/Text";
import { Wall } from "../lib/Wall";
import { c, display, sans } from "../theme";

// Scam calls fly at a filter. Most stop; some always get through and hit the person. Then the person is protected
// instead, and the same calls bounce off. The end card holds still.
const WALL = 860;
const YOU = { x: 1480, y: 610 };
const GUARD = 5.35;
const END = 7.5;
const DOTS = Array.from({ length: 74 }, (_, i) => ({ t: -1.2 + i * 0.11, y: 260 + random(`y${i}`) * 700, through: i % 6 === 2 }));

export function Close() {
  const s = useSec();
  const hits = DOTS.filter((d) => d.through).map((d) => d.t + 1.75).filter((t) => t < GUARD && t > 0);
  const jolt = useJolt(hits, 9, 0.25);
  const sore = hits.reduce((v, t) => Math.max(v, s >= t ? 1 - (s - t) / 0.4 : 0), 0);
  const guard = ramp(s, GUARD, GUARD + 0.5);
  const out = ramp(s, END - 0.3, END, 1, 0);
  return (
    <AbsoluteFill style={{ background: c.paper, overflow: "hidden", color: c.ink }}>
      {s < END && (
        <AbsoluteFill style={{ opacity: out, background: c.ink, color: c.paper }}>
          <Wall />
          <AbsoluteFill style={{ transform: jolt }}>
            {DOTS.map((d, i) => {
              const u = s - d.t;
              if (u < 0) return null;
              const toWall = u / 1.05;
              let x = -40 + (WALL + 20) * Math.min(1, toWall);
              let y = d.y;
              let o = 1;
              if (toWall > 1) {
                const v = (u - 1.05) / 0.7;
                if (!d.through) { x = WALL - 24 - 60 * v; y = d.y + 220 * v * v; o = 1 - v; }
                else {
                  const reach = guard > 0 ? 1 - 215 / (YOU.x - WALL) : 1;
                  if (v < reach) { x = WALL + (YOU.x - WALL) * v; y = d.y + (YOU.y - d.y) * v; }
                  else { const w = v - reach; x = WALL + (YOU.x - WALL) * (reach - w * 1.4); y = d.y + (YOU.y - d.y) * reach + (d.y < YOU.y ? -1 : 1) * w * 420; o = guard > 0 ? 1 - w * 1.3 : 0; }
                }
              }
              if (o <= 0) return null;
              return <div key={i} style={{ position: "absolute", left: x - 15, top: y - 15, width: 30, height: 30, borderRadius: "50%", background: c.alarm, opacity: o, boxShadow: `-26px 0 24px -8px ${c.alarm}` }} />;
            })}
            <div style={{ position: "absolute", left: WALL, top: 235, width: 16, height: 760, borderRadius: 16, background: `repeating-linear-gradient(${c.paper} 0 26px, transparent 26px 44px)`, opacity: 1 - guard * 0.75 }} />
            <div style={{ position: "absolute", left: YOU.x, top: YOU.y }}>
              <Ripples times={[GUARD, GUARD + 0.2, GUARD + 0.45, GUARD + 1.1]} color="#7fd0a3" from={180} to={900} dur={1.6} width={7} />
              <div style={{ position: "absolute", left: -200, top: -200, width: 400, height: 400, borderRadius: "50%", border: "14px solid #7fd0a3", background: "rgb(127 208 163 / .14)", transform: `scale(${0.4 + 0.6 * guard})`, opacity: guard }} />
              <svg width={220} height={240} viewBox="0 0 110 120" style={{ position: "absolute", left: -110, top: -125 }} fill={guard > 0.3 ? "#7fd0a3" : sore > 0 ? `color-mix(in srgb, ${c.alarm} ${Math.round(sore * 100)}%, ${c.paper})` : c.paper}>
                <circle cx="55" cy="34" r="25" /><path d="M10 116 C10 80 30 68 55 68 C80 68 100 80 100 116 Z" />
              </svg>
            </div>
          </AbsoluteFill>
          <div style={{ position: "absolute", left: 0, right: 0, top: 70, display: "flex", justifyContent: "center", fontFamily: display, fontWeight: 600, fontSize: 112 }}>
            {s < 3.55 && <Words at={0.7} per={0.15} text="Some always get through." hot={["through."]} hotColor="#ff8a7d" style={{ opacity: ramp(s, 3.3, 3.5, 1, 0) }} />}
            {s >= 3.55 && s < GUARD - 0.02 && <Words at={3.65} per={0.12} text="Everyone built a filter." style={{ opacity: ramp(s, GUARD - 0.2, GUARD - 0.03, 1, 0) }} />}
            {s >= GUARD - 0.02 && <Words at={GUARD} per={0.12} text="We built a vaccine." hot={["vaccine."]} hotColor="#7fd0a3" />}
          </div>
        </AbsoluteFill>
      )}
      {s >= END - 0.3 && (
        <AbsoluteFill style={{ opacity: 1 - out, justifyContent: "center", alignItems: "center", textAlign: "center" }}>
          <Wall day />
          <AbsoluteFill style={{ justifyContent: "center", alignItems: "center" }}>
          <div style={{ fontFamily: display, fontWeight: 600, fontSize: 250, letterSpacing: "-0.03em", lineHeight: 1 }}>Teeka</div>
          <div style={{ fontFamily: sans, fontWeight: 600, fontSize: 56, marginTop: 34 }}>A fire drill for scam calls</div>
          <div style={{ fontFamily: sans, fontWeight: 600, fontSize: 50, marginTop: 64, background: c.calm, color: c.paper, padding: "16px 44px 18px", borderRadius: 60 }}>teeka-scam-drill.vercel.app</div>
          <div style={{ fontFamily: sans, fontSize: 40, marginTop: 34, color: c.ink2 }}>github.com/RAK2315/teeka, built with Sarvam AI</div>
          </AbsoluteFill>
        </AbsoluteFill>
      )}
    </AbsoluteFill>
  );
}
