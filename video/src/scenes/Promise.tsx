import { AbsoluteFill, interpolate } from "remotion";
import { Reveal, Rise, useSec } from "../lib/Text";
import { c, display, sans } from "../theme";

// A thought, then the name. The first card leaves before the second arrives.
const SWAP = 7.35;

export function Promise() {
  const s = useSec();
  const first = interpolate(s, [SWAP - 0.3, SWAP], [1, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  return (
    <AbsoluteFill style={{ background: c.paper, color: c.ink, justifyContent: "center", alignItems: "center", textAlign: "center" }}>
      {first > 0 && (
        <AbsoluteFill style={{ opacity: first, justifyContent: "center", alignItems: "center", paddingBottom: 70, fontFamily: display, fontWeight: 600, fontSize: 92, lineHeight: 1.22 }}>
          <Reveal at={0.7}>A warning is easy to hear.</Reveal>
          <Reveal at={2.7}>It’s hard to remember</Reveal>
          <Reveal at={2.8}>when you’re scared.</Reveal>
        </AbsoluteFill>
      )}
      {s >= SWAP && (
        <div style={{ paddingBottom: 90 }}>
          <Reveal at={8.6} style={{ fontFamily: display, fontWeight: 600, fontSize: 230, lineHeight: 1.1, letterSpacing: "-0.03em" }}>Teeka</Reveal>
          <Rise at={10.2} style={{ fontFamily: sans, fontSize: 52, color: c.ink2, marginTop: 18 }}>
            <span style={{ color: c.alarm, fontWeight: 600 }}>टीका</span> is Hindi for vaccine
          </Rise>
          <Rise at={11.8} style={{ fontFamily: sans, fontWeight: 600, fontSize: 52, marginTop: 14 }}>A fire drill for scam calls</Rise>
        </div>
      )}
    </AbsoluteFill>
  );
}
