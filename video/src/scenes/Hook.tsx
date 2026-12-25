import { AbsoluteFill, Audio, OffthreadVideo, staticFile } from "remotion";
import { Phone } from "../lib/Phone";
import { Reveal } from "../lib/Text";
import { c, display } from "../theme";

// The real ringing screen, with the scammer's three claims arriving as the voice reaches them.
const LINES = [
  { at: 5.9, text: "“This is the police.”" },
  { at: 8.4, text: "“Your parcel had drugs in it.”" },
  { at: 11.0, text: "“Tell no one.”" },
];

export function Hook() {
  return (
    <AbsoluteFill style={{ background: c.ink, flexDirection: "row", alignItems: "center", paddingLeft: 230, paddingBottom: 120, gap: 140 }}>
      <Phone width={375} at={0}>
        <OffthreadVideo src={staticFile("clips/ringing.main.mp4")} muted style={{ width: "100%", height: "100%" }} />
      </Phone>
      <div style={{ fontFamily: display, fontWeight: 600, fontSize: 76, lineHeight: 1.2, color: c.paper, letterSpacing: "-0.01em" }}>
        {LINES.map((l, i) => (
          <Reveal key={l.at} at={l.at} style={{ marginTop: i ? 34 : 0 }}>
            <span style={{ color: i === 2 ? "#ff8a7d" : c.paper, whiteSpace: "nowrap" }}>{l.text}</span>
          </Reveal>
        ))}
      </div>
      <Audio src={staticFile("sfx/ring.wav")} volume={0.5} />
    </AbsoluteFill>
  );
}
