import { AbsoluteFill, Sequence } from "remotion";
import fail from "../../public/clips/gives_in.report.json";
import pass from "../../public/clips/holds_firm.report.json";
import { frames } from "../config";
import { Footage } from "../lib/Footage";
import type { Clip } from "../lib/clip";
import { ramp, Ripples, Slam, useJolt } from "../lib/Kinetic";
import { useSec } from "../lib/Text";
import { c, display, sans } from "../theme";

const failed = fail as unknown as Clip;
const passed = pass as unknown as Clip;
const curveBox = { x: 230, y: 40, width: 740, height: 500 };

/** The real report of the first call: the verdict, the climbing curve, then the first slip and the better reply. */
export function Report() {
  const m = failed.marks;
  const advice = m.advice!.box!; // "Say this instead" sits just above it
  return (
    <Footage
      clip={failed}
      end={13.6}
      cuts={[{ at: 0, from: 0.5 }, { at: 3, from: 4.1 }, { at: 7.4, from: 9.1 }]}
      spots={[
        { t0: 0.9, t1: 2.8, box: m.verdict!.box! },
        { t0: 4.4, t1: 6.9, box: curveBox },
        { t0: 8.5, t1: 10.7, box: { x: 240, y: 36, width: 720, height: advice.y - 28 - 20 - 36 } },
        { t0: 10.75, t1: 13.2, box: { x: 240, y: advice.y - 24, width: 720, height: 54 } },
      ]}
    />
  );
}

/** The second call's real report, then what happens to a number that is read out. */
const CUT = 5.4;
export function Held() {
  const s = useSec();
  return (
    <AbsoluteFill>
      <Footage clip={passed} end={CUT + 0.3} cuts={[{ at: 0, from: 0.5 }, { at: 2.2, from: 4.1 }]} spots={[{ t0: 0.4, t1: 2, box: passed.marks.verdict!.box! }, { t0: 3.5, t1: 5.1, box: curveBox }]} />
      <Sequence from={frames(CUT)}><AbsoluteFill style={{ opacity: ramp(s, CUT, CUT + 0.25) }}><Cutoff /></AbsoluteFill></Sequence>
    </AbsoluteFill>
  );
}

function Cutoff() {
  const s = useSec();
  const at = 2.65; // "cut the call right there"
  const jolt = useJolt([at], 26, 0.45);
  return (
    <AbsoluteFill style={{ background: c.ink, color: c.paper, overflow: "hidden" }}>
      <AbsoluteFill style={{ background: c.alarm, opacity: ramp(s, at, at + 0.06) * ramp(s, at + 0.06, at + 0.7, 0.9, 0.12) }} />
      <AbsoluteFill style={{ transform: jolt, justifyContent: "center", alignItems: "center", paddingBottom: 80 }}>
        <div style={{ position: "absolute", left: 960, top: 420 }}><Ripples times={[at, at + 0.15]} color={c.paper} from={80} to={1100} dur={1.2} width={8} /></div>
        <div style={{ display: "flex", gap: 26 }}>
          {[..."147563"].map((d, i) => {
            const said = 0.45 + i * 0.55;
            const e = ramp(s, said, said + 0.25);
            const cut = ramp(s, at + 0.5 + i * 0.06, at + 0.75 + i * 0.06);
            return (
              <div key={i} style={{ width: 170, height: 230, borderRadius: 26, background: "rgb(244 241 234 / .1)", display: "grid", placeItems: "center", fontFamily: sans, fontWeight: 600, fontSize: 140, position: "relative" }}>
                {said < at && <span style={{ opacity: e * (1 - cut), transform: `scale(${1.6 - 0.6 * e})` }}>{d}</span>}
                <span style={{ position: "absolute", width: 74, height: 74, borderRadius: "50%", background: "#7fd0a3", transform: `scale(${cut})` }} />
              </div>
            );
          })}
        </div>
        <div style={{ height: 170, marginTop: 50 }}>
          <Slam at={at} tilt={-2} style={{ fontFamily: display, fontWeight: 600, fontSize: 130 }}>Call ended.</Slam>
        </div>
      </AbsoluteFill>
    </AbsoluteFill>
  );
}
