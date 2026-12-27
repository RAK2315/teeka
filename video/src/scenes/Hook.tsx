import { AbsoluteFill, Audio, OffthreadVideo, Sequence, staticFile } from "remotion";
import { frames } from "../config";
import { ramp, Ripples, Slam, useJolt } from "../lib/Kinetic";
import { Phone } from "../lib/Phone";
import { useSec } from "../lib/Text";
import { Wall } from "../lib/Wall";
import { c, display } from "../theme";

// The real ringing screen. It shakes on each ring; the scammer's three claims hit as the voice reaches them, and the
// room gets redder each time.
const RINGS = [0.1, 0.7, 3.1, 3.7];
const LINES = [
  { at: 5.9, text: "“This is the police.”" },
  { at: 8.4, text: "“Your parcel had drugs in it.”" },
  { at: 11.0, text: "“Tell no one.”" },
];

export function Hook() {
  const s = useSec();
  const ringing = RINGS.some((t) => s > t && s < t + 0.4);
  const shake = ringing ? Math.sin(s * 95) * 2.2 : 0;
  const jolt = useJolt(LINES.map((l) => l.at + 0.1), 14);
  const heat = LINES.reduce((h, l) => h + ramp(s, l.at, l.at + 0.4) * 0.2, 0);
  // Centre stage while it rings, then it makes room for the claims.
  const x = ramp(s, 4.9, 5.7, 545, 0);
  return (
    <AbsoluteFill style={{ background: c.ink, overflow: "hidden" }}>
      <Wall />
      <AbsoluteFill style={{ background: c.alarm, opacity: heat * 0.45 }} />
      <AbsoluteFill style={{ transform: jolt }}>
        <div style={{ position: "absolute", left: 230 + 200 + x, top: 430 }}>
          <Ripples times={RINGS} color={c.alarm} from={190} to={760} dur={2} width={4} />
        </div>
        <div style={{ position: "absolute", left: 230 + x, top: 48, transform: `rotate(${shake}deg)` }}>
          <Phone width={390} at={0}>
            <OffthreadVideo src={staticFile("clips/ringing.main.mp4")} muted style={{ width: "100%", height: "100%" }} />
          </Phone>
        </div>
        <div style={{ position: "absolute", left: 735, top: 230, fontFamily: display, fontWeight: 600, fontSize: 74, lineHeight: 1.15, color: c.paper }}>
          {LINES.map((l, i) => (
            <Slam key={l.at} at={l.at} tilt={[-1.5, 1, -1.5][i]!} style={{ transformOrigin: "0 50%", marginTop: i ? 46 : 0, whiteSpace: "nowrap", fontSize: i === 2 ? 124 : 74, color: i === 2 ? "#ff8a7d" : c.paper }}>{l.text}</Slam>
          ))}
        </div>
      </AbsoluteFill>
      {[0.1, 3.1].map((t) => (
        <Sequence key={t} from={frames(t)} layout="none"><Audio src={staticFile("sfx/ring.wav")} volume={t < 1 ? 0.5 : 0.14} /></Sequence>
      ))}
    </AbsoluteFill>
  );
}
