import type { ComponentType } from "react";
import { AbsoluteFill, Freeze, interpolate, Sequence, useCurrentFrame } from "remotion";
import { BEATS, frames, startOf, XFADE } from "./config";
import { Captions } from "./lib/Captions";
import { Music, Voice } from "./lib/Sound";
import { Call1, Call2 } from "./scenes/Calls";
import { Close } from "./scenes/Close";
import { Consent } from "./scenes/Consent";
import { Hook } from "./scenes/Hook";
import { How } from "./scenes/How";
import { Mom } from "./scenes/Mom";
import { More } from "./scenes/More";
import { Promise as PromiseScene } from "./scenes/Promise";
import { Held, Report } from "./scenes/Reports";
import { c } from "./theme";

// Beats follow one another with a short crossfade: the new beat fades in over the held last frame of the one before.
const SCENES: Record<string, ComponentType> = { hook: Hook, promise: PromiseScene, consent: Consent, call1: Call1, report: Report, call2: Call2, held: Held, mom: Mom, more: More, how: How, close: Close };

export function Main() {
  return (
    <AbsoluteFill style={{ background: c.paper }}>
      {BEATS.map((b, i) => {
        const S = SCENES[b.id]!;
        const prev = BEATS[i - 1];
        const P = prev && SCENES[prev.id]!;
        return (
          <Sequence key={b.n} from={frames(startOf(b.n))} durationInFrames={frames(b.sec)} name={`${b.n} ${b.id}`}>
            {P && (
              <Sequence durationInFrames={frames(XFADE)} layout="none">
                <Freeze frame={frames(prev.sec) - 1}><P /></Freeze>
              </Sequence>
            )}
            <FadeIn frames={P ? frames(XFADE) : 0}><S /></FadeIn>
            <Voice n={b.n} />
            {b.captions !== false && <Captions n={b.n} />}
          </Sequence>
        );
      })}
      <Music />
    </AbsoluteFill>
  );
}

function FadeIn({ frames: n, children }: { frames: number; children: React.ReactNode }) {
  const f = useCurrentFrame();
  const o = n ? interpolate(f, [0, n], [0, 1], { extrapolateRight: "clamp" }) : 1;
  return <AbsoluteFill style={{ opacity: o }}>{children}</AbsoluteFill>;
}
