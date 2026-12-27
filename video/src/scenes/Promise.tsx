import { AbsoluteFill, interpolate, random } from "remotion";
import { ramp, Ripples, Words } from "../lib/Kinetic";
import { Rise, useSec } from "../lib/Text";
import { Wall } from "../lib/Wall";
import { c, display, sans } from "../theme";

// The warnings everyone forwards pile up, then fear blows them away. What is left is practice, and the name.
const CARDS = [
  { t: 0.55, x: 250, y: 150, r: -7, text: "Never share your OTP!" },
  { t: 0.85, x: 1130, y: 120, r: 5, text: "Police never arrest you on a call" },
  { t: 1.15, x: 610, y: 330, r: -3, text: "Forwarded many times: BEWARE" },
  { t: 1.45, x: 170, y: 560, r: 6, text: "Don't pick up unknown numbers" },
  { t: 1.75, x: 1060, y: 540, r: -5, text: "Don't click any link!!" },
];
const BLOW = 2.9;
const SWAP = 7.4;

export function Promise() {
  const s = useSec();
  const beat = s > BLOW && s < 5.2 ? Math.max(0, Math.sin((s - BLOW) * 9)) ** 6 : 0;
  const gone = ramp(s, SWAP - 0.25, SWAP, 1, 0);
  return (
    <AbsoluteFill style={{ background: c.paper, color: c.ink, overflow: "hidden" }}>
      <Wall day />
      {s < SWAP && (
        <AbsoluteFill style={{ opacity: gone }}>
          <AbsoluteFill style={{ background: c.alarm, opacity: (0.04 + 0.14 * beat) * ramp(s, BLOW, BLOW + 0.2) * ramp(s, 5.0, 5.4, 1, 0) }} />
          {CARDS.map((k, i) => {
            const e = ramp(s, k.t, k.t + 0.35);
            const b = interpolate(s, [BLOW + i * 0.06, BLOW + 0.75 + i * 0.06], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp", easing: (x) => x * x });
            const away = Math.sign(k.x - 700) * (900 + random(i) * 500);
            return (
              <div key={k.text} style={{ position: "absolute", left: k.x, top: k.y, opacity: Math.min(1, e * 2) * (1 - b), transform: `translate(${away * b}px, ${(1 - e) * 60 - 260 * b}px) rotate(${k.r + 50 * b * Math.sign(away)}deg) scale(${1.25 - 0.25 * e})`, background: "#fff", borderRadius: 22, padding: "26px 38px", boxShadow: "0 16px 40px -12px rgb(40 25 15 / .35)", fontFamily: sans, fontWeight: 600, fontSize: 42, whiteSpace: "nowrap" }}>
                <span style={{ color: c.alarm, marginRight: 16 }}>⚠</span>{k.text}
              </div>
            );
          })}
          {s >= BLOW + 0.2 && s < 5.2 && (
            <AbsoluteFill style={{ justifyContent: "center", alignItems: "center", paddingBottom: 90, transform: `scale(${1 + 0.03 * beat})` }}>
              <Words at={BLOW + 0.6} text="Scared people forget." hot={["Scared"]} hotColor={c.alarm} style={{ fontFamily: display, fontWeight: 600, fontSize: 150 }} />
            </AbsoluteFill>
          )}
          {s >= 5.2 && (
            <AbsoluteFill style={{ justifyContent: "center", alignItems: "center", paddingBottom: 90 }}>
              <Words at={5.25} per={0.16} text="So let her practise." hot={["practise."]} hotColor={c.calm} style={{ fontFamily: display, fontWeight: 600, fontSize: 150 }} />
            </AbsoluteFill>
          )}
        </AbsoluteFill>
      )}
      {s >= SWAP && (
        <AbsoluteFill style={{ justifyContent: "center", alignItems: "center", paddingBottom: 90 }}>
          <div style={{ position: "absolute", left: 960, top: 440 }}>
            <Ripples times={[8.65, 8.9, 9.15, 11.9]} color={c.calm} from={120} to={1050} dur={2.2} width={5} />
          </div>
          <div style={{ display: "flex", fontFamily: display, fontWeight: 600, fontSize: 280, lineHeight: 1.05, letterSpacing: "-0.03em" }}>
            {[..."Teeka"].map((ch, i) => {
              const e = ramp(s, 8.45 + i * 0.07, 8.95 + i * 0.07);
              return <span key={i} style={{ display: "inline-block", opacity: Math.min(1, e * 2), transform: `translateY(${(1 - e) * 170}px) rotate(${(1 - e) * (i % 2 ? 16 : -16)}deg)` }}>{ch}</span>;
            })}
          </div>
          <Rise at={10.0} dy={26} style={{ fontFamily: sans, fontSize: 58, color: c.ink2, marginTop: 12 }}>
            <span style={{ color: c.calm, fontWeight: 600 }}>टीका</span> is Hindi for vaccine
          </Rise>
          <Rise at={11.7} dy={26} style={{ fontFamily: sans, fontWeight: 600, fontSize: 46, marginTop: 34, background: c.ink, color: c.paper, padding: "14px 38px 16px", borderRadius: 60 }}>A fire drill for scam calls</Rise>
        </AbsoluteFill>
      )}
    </AbsoluteFill>
  );
}
