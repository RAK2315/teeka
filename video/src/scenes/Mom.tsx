import { AbsoluteFill, OffthreadVideo, staticFile } from "remotion";
import { ramp, Ripples, Slam, useJolt, Words } from "../lib/Kinetic";
import { useSec } from "../lib/Text";
import { Wall } from "../lib/Wall";
import { c, display, sans } from "../theme";

// A real person's first full call, filmed on a phone and shown with her permission: hands only, no sound. The clip cuts
// to Teeka's green "you did not give in" screen at SAFE, and the stamp lands on it.
const SAFE = 2.4;

export function Mom() {
  const s = useSec();
  const jolt = useJolt([SAFE + 0.15], 16);
  const e = ramp(s, 0, 0.6);
  return (
    <AbsoluteFill style={{ background: c.ink, color: c.paper, overflow: "hidden" }}>
      <Wall />
      <AbsoluteFill style={{ transform: jolt }}>
        <div style={{ position: "absolute", left: 90, top: 90, width: 1080, height: 800, borderRadius: 40, overflow: "hidden", boxShadow: "0 28px 60px -18px rgb(0 0 0 / .7)", transform: `translateY(${(1 - e) * 60}px) rotate(${-1.2 * e}deg)` }}>
          <OffthreadVideo src={staticFile("clips/mom.mp4")} muted style={{ width: "100%", height: "100%" }} />
        </div>
        <div style={{ position: "absolute", left: 1500, top: 640 }}><Ripples times={[SAFE + 0.15, SAFE + 0.35]} color="#7fd0a3" from={90} to={620} dur={1.3} width={7} /></div>
        <div style={{ position: "absolute", left: 1235, top: 180, width: 640 }}>
          <Words at={0.35} per={0.14} text="A real mother." hot={["real"]} hotColor="#f0c987" style={{ fontFamily: display, fontWeight: 600, fontSize: 84, lineHeight: 1.2, whiteSpace: "nowrap", flexWrap: "nowrap" }} />
          <Words at={0.95} per={0.14} text="Her first call." hot={[]} hotColor="#f0c987" style={{ fontFamily: display, fontWeight: 600, fontSize: 84, lineHeight: 1.2, whiteSpace: "nowrap", flexWrap: "nowrap" }} />
          <div style={{ marginTop: 90 }}>
            <Slam at={SAFE + 0.15} tilt={-4} style={{ display: "inline-block", transformOrigin: "0 50%", whiteSpace: "nowrap", fontFamily: display, fontWeight: 600, fontSize: 100, color: "#7fd0a3", border: "9px solid #7fd0a3", borderRadius: 22, padding: "0 36px 14px" }}>Held firm</Slam>
          </div>
        </div>
      </AbsoluteFill>
      <div style={{ position: "absolute", right: 70, top: 40, fontFamily: sans, fontSize: 28, opacity: 0.85 * ramp(s, 0.3, 0.7) }}>Filmed on 27 December. Shown with her permission.</div>
    </AbsoluteFill>
  );
}
