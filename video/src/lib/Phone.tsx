import type { ReactNode } from "react";
import { ease } from "../theme";
import { useIn } from "./Text";

/** A plain phone drawn in code. `width` is the screen's width; the screen keeps the capture's 390 x 844 shape. */
export function Phone({ width, at, children }: { width: number; at: number; children: ReactNode }) {
  const e = useIn(at, 0.8, ease.out);
  return (
    <div style={{ opacity: e, transform: `translateY(${(1 - e) * 24}px) scale(${0.985 + 0.015 * e})`, padding: 12, borderRadius: 58, background: "#0c0b0a", boxShadow: "0 0 0 2px #45403a, 0 28px 60px -18px rgb(0 0 0 / .55)" }}>
      <div style={{ width, height: (width * 844) / 390, borderRadius: 46, overflow: "hidden", position: "relative" }}>{children}</div>
    </div>
  );
}
