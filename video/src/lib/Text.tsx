import type { CSSProperties, ReactNode } from "react";
import { interpolate, useCurrentFrame } from "remotion";
import { ease, FPS } from "../theme";

// Ease-out only, no overshoot, nothing drifts once it has arrived. Times are seconds of the parent sequence.
export const useSec = () => useCurrentFrame() / FPS;

/** 0 to 1 between t0 and t0 + dur, eased out. */
export const useIn = (t0: number, dur = 0.5, easing = ease.out) =>
  interpolate(useSec(), [t0, t0 + dur], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp", easing });

/** Fade plus a 14 px rise. */
export function Rise({ at, dy = 14, dur = 0.5, children, style }: { at: number; dy?: number; dur?: number; children: ReactNode; style?: CSSProperties }) {
  const e = useIn(at, dur);
  return <div style={{ ...style, opacity: e, transform: `translateY(${(1 - e) * dy}px)` }}>{children}</div>;
}

/** A headline line revealed upward from behind a mask; still once it is in. */
export function Reveal({ at, dur = 0.65, children, style }: { at: number; dur?: number; children: ReactNode; style?: CSSProperties }) {
  const e = useIn(at, dur);
  return (
    <div style={{ overflow: "hidden", paddingBottom: "0.14em", marginBottom: "-0.14em", ...style }}>
      <div style={{ transform: `translateY(${(1 - e) * 105}%)`, opacity: Math.min(1, e * 2.5) }}>{children}</div>
    </div>
  );
}
