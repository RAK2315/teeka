import type { CSSProperties } from "react";
import { interpolate, random } from "remotion";
import { ease } from "../theme";
import { useSec } from "./Text";

const clamp = { extrapolateLeft: "clamp", extrapolateRight: "clamp" } as const;
export const ramp = (s: number, a: number, b: number, from = 0, to = 1, easing = ease.out) => interpolate(s, [a, b], [from, to], { ...clamp, easing });

/** Words that rise in one after another, each with a small tilt that settles. `hot` words take the accent colour. */
export function Words({ text, at, per = 0.07, hot = [], hotColor, style }: { text: string; at: number; per?: number; hot?: string[]; hotColor?: string; style?: CSSProperties }) {
  const s = useSec();
  const pool = [...hot];
  return (
    <div style={{ display: "flex", flexWrap: "wrap", columnGap: "0.26em", ...style }}>
      {text.split(" ").map((w, i) => {
        const t = at + i * per;
        const e = ramp(s, t, t + 0.4);
        const k = pool.indexOf(w);
        if (k >= 0) pool.splice(k, 1);
        return (
          <span key={i} style={{ display: "inline-block", opacity: Math.min(1, e * 1.6), transform: `translateY(${(1 - e) * 0.55}em) rotate(${(1 - e) * 5}deg)`, transformOrigin: "0 100%", color: k >= 0 ? hotColor : undefined }}>
            {w}
          </span>
        );
      })}
    </div>
  );
}

/** Lands hard: starts large and slightly turned, stops dead. For the few lines that should hit. */
export function Slam({ at, children, style, tilt = -2 }: { at: number; children: React.ReactNode; style?: CSSProperties; tilt?: number }) {
  const s = useSec();
  const e = ramp(s, at, at + 0.28);
  return <div style={{ ...style, opacity: Math.min(1, e * 3), transform: `scale(${1.5 - 0.5 * e}) rotate(${tilt * e}deg)`, filter: e < 1 ? `blur(${(1 - e) * 8}px)` : undefined }}>{children}</div>;
}

/** Rings that spread from a point. */
export function Ripples({ times, color, from = 60, to = 420, dur = 1.6, width = 3 }: { times: number[]; color: string; from?: number; to?: number; dur?: number; width?: number }) {
  const s = useSec();
  return (
    <>
      {times.map((t) => {
        if (s < t || s > t + dur) return null;
        const u = ramp(s, t, t + dur);
        const r = from + (to - from) * u;
        return <div key={t} style={{ position: "absolute", left: -r, top: -r, width: 2 * r, height: 2 * r, borderRadius: "50%", border: `${width}px solid ${color}`, opacity: 0.7 * (1 - u) }} />;
      })}
    </>
  );
}

/** A short jolt after each time in `at`. */
export function useJolt(at: number[], size = 10, dur = 0.35) {
  const s = useSec();
  let x = 0;
  let y = 0;
  for (const t of at) {
    if (s < t || s > t + dur) continue;
    const fade = (1 - (s - t) / dur) ** 2 * size;
    x += (random(`x${Math.round(s * 30)}`) - 0.5) * 2 * fade;
    y += (random(`y${Math.round(s * 30)}`) - 0.5) * 2 * fade;
  }
  return `translate(${x}px, ${y}px)`;
}
