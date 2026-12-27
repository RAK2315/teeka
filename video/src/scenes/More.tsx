import { AbsoluteFill, Audio, Img, Sequence, staticFile } from "remotion";
import helper from "../../public/clips/helper.loud.json";
import { frames, HELPER } from "../config";
import { ramp, Ripples, Slam, useJolt, Words } from "../lib/Kinetic";
import { Phone } from "../lib/Phone";
import { useSec } from "../lib/Text";
import { Wall } from "../lib/Wall";
import { c, display, ease, sans } from "../theme";

// The real card takes its real second stamp, ten languages arrive, then night falls and the calm helper speaks: a real
// reply from a live call in Bengali.
const STAMP = 2.45; // "a stamp"
const TONGUES = 4.15; // "and she can practise in ten"
const NIGHT = 6.6;
const PHONE = 390;
const K = PHONE / 390;
const NAMES = ["हिन्दी", "বাংলা", "தமிழ்", "తెలుగు", "मराठी", "ગુજરાતી", "ಕನ್ನಡ", "മലയാളം", "ਪੰਜਾਬੀ", "ଓଡ଼ିଆ"];
const indic = `${display}, 'Nirmala UI'`;
const SAID = [{ at: 0.05, text: "It's not your fault.", hot: ["fault."] }, { at: 1.75, text: "Call 1930 and your bank, right now.", hot: ["1930", "bank,"] }];

export function More() {
  const s = useSec();
  const night = ramp(s, NIGHT, NIGHT + 0.7, 0, 1, ease.soft);
  const jolt = useJolt([STAMP + 0.2], 14);
  const hit = ramp(s, STAMP, STAMP + 0.25);
  const level = (d: number) => helper.loud[Math.round((s - HELPER.at) * 30) - d] ?? 0;
  return (
    <AbsoluteFill style={{ background: c.ink, overflow: "hidden" }}>
      <Wall />
      <AbsoluteFill style={{ opacity: 1 - night, color: c.ink }}>
        <Wall day />
        <AbsoluteFill style={{ transform: `${jolt} translateX(${-260 * night}px)` }}>
          <div style={{ position: "absolute", left: 190, top: 48 }}>
            <Phone width={PHONE} at={-1}>
              <Img src={staticFile("screens/card-1.png")} style={{ width: "100%", position: "absolute" }} />
              <Img src={staticFile("screens/card-2.png")} style={{ width: "100%", position: "absolute", opacity: s >= STAMP + 0.22 ? 1 : 0 }} />
            </Phone>
            {/* the stamp itself, cut out of the second picture, comes down hard */}
            {s >= STAMP && s < STAMP + 0.25 && (
              <div style={{ position: "absolute", left: 12 + (282 - 41) * K, top: 12 + (427 - 41) * K, width: 82 * K, height: 82 * K, borderRadius: "50%", overflow: "hidden", opacity: hit, transform: `scale(${3.4 - 2.4 * hit}) rotate(${(1 - hit) * -25}deg)` }}>
                <Img src={staticFile("screens/card-2.png")} style={{ width: PHONE, position: "absolute", left: -(282 - 41) * K, top: -(427 - 41) * K }} />
              </div>
            )}
            <div style={{ position: "absolute", left: 12 + 282 * K, top: 12 + 427 * K }}><Ripples times={[STAMP + 0.2, STAMP + 0.35]} color={c.calm} from={50} to={420} dur={1.1} width={7} /></div>
          </div>
          <div style={{ position: "absolute", left: 800, top: 130, width: 1050, fontFamily: display, fontWeight: 600 }}>
            <Words at={0.5} per={0.13} text="Hold firm, get the stamp." hot={["stamp."]} hotColor={c.calm} style={{ fontSize: 104, lineHeight: 1.12 }} />
            <div style={{ display: "flex", flexWrap: "wrap", gap: "22px 26px", marginTop: 74 }}>
              {NAMES.map((n, i) => {
                const e = ramp(s, TONGUES + i * 0.13, TONGUES + 0.35 + i * 0.13);
                return <span key={n} style={{ fontFamily: indic, fontSize: 56, lineHeight: 1.35, background: i % 3 === 1 ? c.calm : c.ink, color: c.paper, borderRadius: 24, padding: "10px 34px", opacity: Math.min(1, e * 2), transform: `translateY(${(1 - e) * 70}px) rotate(${(1 - e) * (i % 2 ? 10 : -10)}deg)` }}>{n}</span>;
              })}
            </div>
          </div>
        </AbsoluteFill>
      </AbsoluteFill>
      {s >= NIGHT && (
        <AbsoluteFill style={{ opacity: night, color: c.paper }}>
          <div style={{ position: "absolute", left: 190, top: 48, transform: `translateY(${(1 - night) * 160}px)` }}>
            <Phone width={PHONE} at={-1}><Img src={staticFile("screens/helper.png")} style={{ width: "100%" }} /></Phone>
          </div>
          {s < HELPER.at - 0.1 && <Words at={NIGHT + 0.5} per={0.13} text="Already had the call? Talk it through." hot={["Talk", "it", "through."]} hotColor="#7fd0a3" style={{ position: "absolute", left: 800, top: 300, width: 980, fontFamily: display, fontWeight: 600, fontSize: 112, lineHeight: 1.14, opacity: ramp(s, HELPER.at - 0.35, HELPER.at - 0.12, 1, 0) }} />}
          {s >= HELPER.at - 0.1 && (
            <div style={{ position: "absolute", left: 800, top: 170, width: 1040 }}>
              <div style={{ display: "flex", alignItems: "center", gap: 30, height: 90, opacity: ramp(s, HELPER.at - 0.1, HELPER.at + 0.2) }}>
                <span style={{ fontFamily: indic, fontWeight: 600, fontSize: 38, color: c.ink, background: "#7fd0a3", borderRadius: 50, padding: "8px 30px 10px", whiteSpace: "nowrap" }}>Teeka&apos;s helper, in Bengali</span>
                <div style={{ display: "flex", alignItems: "center", gap: 7 }}>
                  {Array.from({ length: 30 }, (_, i) => <div key={i} style={{ width: 7, borderRadius: 7, height: 7 + Math.min(80, level(i) * 330), background: "#7fd0a3", opacity: 1 - i / 36 }} />)}
                </div>
              </div>
              {SAID.map((l) => <Words key={l.at} at={HELPER.at + l.at} per={0.22} text={l.text} hot={l.hot} hotColor="#7fd0a3" style={{ marginTop: 44, fontFamily: display, fontWeight: 600, fontSize: 104, lineHeight: 1.14 }} />)}
              <Slam at={HELPER.at + 5.2} tilt={-1.5} style={{ transformOrigin: "0 50%", display: "inline-block", marginTop: 54, fontFamily: sans, fontWeight: 600, fontSize: 44, background: c.calm, borderRadius: 12, padding: "10px 30px 13px" }}>1930 is India&apos;s cybercrime helpline</Slam>
            </div>
          )}
          <div style={{ position: "absolute", right: 70, bottom: 46, fontFamily: sans, fontSize: 28, opacity: 0.85 * ramp(s, HELPER.at, HELPER.at + 0.4) }}>A real, live reply. The worried person is played by an AI voice.</div>
        </AbsoluteFill>
      )}
      <Sequence from={frames(HELPER.at)} layout="none"><Audio src={staticFile("clips/helper.wav")} volume={0.9} /></Sequence>
    </AbsoluteFill>
  );
}
