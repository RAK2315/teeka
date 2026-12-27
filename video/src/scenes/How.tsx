import type { ReactNode } from "react";
import { AbsoluteFill } from "remotion";
import { CALL1 } from "../calls";
import { ramp, Words } from "../lib/Kinetic";
import { useSec } from "../lib/Text";
import { Wall } from "../lib/Wall";
import { c, display, ease, sans } from "../theme";

// The four models of a call, one full screen each, on one long strip the camera slides along as the voice names them;
// then it pulls back to show the loop. The figures are the first call's real Prism scores.
const AT = [0, 1.7, 3.75, 6.55, 8.6]; // opening line, Saaras, 105B, Bulbul, Prism
const BACK = 10.75;
const MORE = [["Managed Agents", "find new scams daily"], ["Voice Agents", "talk you through it"], ["Document AI", "reads a scary letter"], ["Dictate", "takes your story"], ["Token Factory", "explains the signs"], ["Translate", "subtitles"], ["Voice cloning", "with consent"]] as const;
const [, slip, secret] = CALL1.turns;

export function How() {
  const s = useSec();
  let x = 0;
  for (let i = 1; i < AT.length; i++) x += ramp(s, AT[i]! - 0.25, AT[i]! + 0.45, 0, 1920, ease.soft);
  const back = ramp(s, BACK, BACK + 0.9, 0, 1, ease.soft);
  const scale = 1 - 0.78 * back;
  return (
    <AbsoluteFill style={{ background: c.ink, overflow: "hidden" }}>
      <Wall />
      <div style={{ position: "absolute", left: 0, top: 0, width: 1920 * 5, height: 1080, display: "flex", transformOrigin: "0 0", transform: `translate(${-x * (1 - back) + back * (115 - 1920 * scale)}px, ${back * 235}px) scale(${scale})` }}>
        <Panel bg="transparent" radius={0}>
          {back === 0 && <Wall day />}
          <Words at={0.15} per={0.13} text="Four Sarvam models. One call." hot={["One", "call."]} hotColor={c.alarm} style={{ fontFamily: display, fontWeight: 600, fontSize: 150, color: c.ink, width: 1250, lineHeight: 1.1, position: "relative", opacity: 1 - back }} />
        </Panel>
        <Panel bg="#23302b" name="Saaras" job="hears you" radius={back * 90}><Saaras s={s - AT[1]!} /></Panel>
        <Panel bg={c.alarm} name="Sarvam 105B" job="writes his next line" radius={back * 90}><Brain s={s - AT[2]!} /></Panel>
        <Panel bg="#3b2f1c" name="Bulbul" job="gives him a voice" radius={back * 90}><Bulbul s={s - AT[3]!} /></Panel>
        <Panel bg={c.calm} name="Prism" job="scores every reply" radius={back * 90}><Prism s={s - AT[4]!} /></Panel>
      </div>
      {back > 0 && (
        <AbsoluteFill style={{ opacity: ramp(s, BACK + 0.5, BACK + 0.9) }}>
          <div style={{ position: "absolute", left: 0, right: 0, top: 76, textAlign: "center", fontFamily: display, fontWeight: 600, fontSize: 92, color: c.paper }}>Every reply, all four.</div>
          <svg width={1920} height={1080} style={{ position: "absolute" }}>
            <path d="M 1610 505 C 1610 660, 310 660, 310 515" fill="none" stroke={c.paper} strokeWidth={6} strokeDasharray="16 18" strokeDashoffset={-s * 90} strokeLinecap="round" />
            <path d="M 288 545 L 310 511 L 332 545" fill="none" stroke={c.paper} strokeWidth={6} strokeLinecap="round" strokeLinejoin="round" />
          </svg>
          <div style={{ position: "absolute", left: 100, right: 100, top: 700, textAlign: "center", fontFamily: sans, color: c.paper }}>
            <div style={{ fontWeight: 600, fontSize: 40 }}>And seven more around the call</div>
            <div style={{ display: "flex", flexWrap: "wrap", justifyContent: "center", gap: 18, marginTop: 28 }}>
              {MORE.map(([name, job], i) => {
                const e = ramp(s, BACK + 0.7 + i * 0.06, BACK + 1.05 + i * 0.06);
                return <span key={name} style={{ opacity: e, transform: `translateY(${(1 - e) * 24}px)`, background: "rgb(244 241 234 / .13)", borderRadius: 40, padding: "12px 28px 14px", fontSize: 31 }}><b style={{ fontWeight: 600 }}>{name}</b> {job}</span>;
              })}
            </div>
          </div>
        </AbsoluteFill>
      )}
    </AbsoluteFill>
  );
}

function Panel({ bg, name, job, radius, children }: { bg: string; name?: string; job?: string; radius: number; children: ReactNode }) {
  return (
    <div style={{ width: 1920, height: 1080, flexShrink: 0, padding: radius ? radius * 0.6 : 0 }}>
      <div style={{ width: "100%", height: "100%", background: bg, borderRadius: radius, color: c.paper, position: "relative", overflow: "hidden", display: "flex", alignItems: "center", paddingLeft: 150, paddingBottom: name ? 0 : 60 }}>
        {name && (
          <div style={{ width: 760, flexShrink: 0, paddingBottom: 60 }}>
            <div style={{ fontFamily: display, fontWeight: 600, fontSize: name.length > 8 ? 128 : 170, lineHeight: 1.05 }}>{name}</div>
            <div style={{ fontFamily: sans, fontWeight: 600, fontSize: 62, marginTop: 22 }}>{job}</div>
          </div>
        )}
        {children}
      </div>
    </div>
  );
}

const Saaras = ({ s }: { s: number }) => {
  const words = ["मैंने", "तो", "कोई", "पार्सल", "नहीं", "भेजा"];
  const turn = ramp(s, 0.75, 1.5);
  return (
    <div style={{ position: "relative", width: 900, height: 420 }}>
      <div style={{ position: "absolute", inset: 0, display: "flex", alignItems: "center", gap: 13, opacity: 1 - turn }}>
        {Array.from({ length: 40 }, (_, i) => <div key={i} style={{ width: 9, borderRadius: 9, background: "#7fd0a3", height: 20 + Math.abs(Math.sin(s * 9 + i * 0.7) * Math.sin(i * 0.31 + s * 3)) * 300 * (1 - turn) }} />)}
      </div>
      <div style={{ position: "absolute", inset: 0, display: "flex", flexWrap: "wrap", alignContent: "center", columnGap: 26, fontFamily: display, fontWeight: 600, fontSize: 112, lineHeight: 1.45 }}>
        {words.map((w, i) => {
          const e = ramp(s, 0.7 + i * 0.09, 1.1 + i * 0.09);
          return <span key={w} style={{ opacity: e, transform: `translateX(${(1 - e) * -60}px)`, display: "inline-block" }}>{w}</span>;
        })}
      </div>
    </div>
  );
};

const Brain = ({ s }: { s: number }) => {
  const steps = ["Accuse", "Isolate", "Demand money"];
  const at = [0.35, 1.05, 1.75];
  const y = at.slice(1).reduce((v, t) => v + ramp(s, t - 0.15, t + 0.2) * 190, 0);
  return (
    <div style={{ position: "relative", width: 860, height: 560, fontFamily: display, fontWeight: 600, fontSize: 84 }}>
      <div style={{ position: "absolute", left: 36, top: 60, width: 8, height: 400, background: "rgb(244 241 234 / .35)" }} />
      {steps.map((t, i) => {
        const e = ramp(s, at[i]!, at[i]! + 0.35);
        return (
          <div key={t} style={{ position: "absolute", left: 0, top: i * 190 + 12, display: "flex", alignItems: "center", gap: 50 }}>
            <div style={{ width: 80, height: 80, borderRadius: "50%", background: c.paper, transform: `scale(${0.45 + 0.55 * e})` }} />
            <span style={{ opacity: 0.35 + 0.65 * e, transform: `translateX(${(1 - e) * 30}px)` }}>{t}</span>
          </div>
        );
      })}
      <div style={{ position: "absolute", left: 18, top: 30 + y, width: 44, height: 44, borderRadius: "50%", background: c.ink }} />
    </div>
  );
};

const Bulbul = ({ s }: { s: number }) => {
  const talk = s > 0 ? Math.abs(Math.sin(s * 11)) * Math.abs(Math.sin(s * 3.1)) : 0;
  return (
    <div style={{ position: "relative", width: 860, height: 700 }}>
      <div style={{ position: "absolute", left: 430, top: 350 }}>
        <Waves s={s} />
        <div style={{ position: "absolute", left: -130, top: -130, width: 260, height: 260, borderRadius: "50%", background: "#f0c987", transform: `scale(${1 + talk * 0.18})`, display: "grid", placeItems: "center" }}>
          <div style={{ width: 120, height: 14 + talk * 70, borderRadius: 60, background: "#3b2f1c" }} />
        </div>
      </div>
    </div>
  );
};
const Waves = ({ s }: { s: number }) => (
  <>
    {Array.from({ length: 6 }, (_, i) => {
      const u = ((s + 10) * 0.7 + i / 6) % 1;
      return <div key={i} style={{ position: "absolute", left: -(130 + 260 * u), top: -(130 + 260 * u), width: 2 * (130 + 260 * u), height: 2 * (130 + 260 * u), borderRadius: "50%", border: "6px solid #f0c987", opacity: 0.6 * (1 - u) }} />;
    })}
  </>
);

const Prism = ({ s }: { s: number }) => {
  const rows = [
    { t: "Gave something away", v: slip!.disclosed, label: (u: number) => `${Math.round(u * 100)}%` },
    { t: "Being cut off from family", v: secret!.lever_confidence, label: (u: number) => `${Math.round(u * 100)}%` },
    { t: "Went along with him", v: secret!.compliance / 4, label: (u: number) => `${(u * 4).toFixed(1)} / 4` },
  ];
  return (
    <div style={{ width: 860, fontFamily: sans, fontWeight: 600, fontSize: 46 }}>
      {rows.map((r, i) => {
        const u = r.v * ramp(s, 0.2 + i * 0.22, 1.1 + i * 0.22);
        return (
          <div key={r.t} style={{ marginBottom: 54 }}>
            <div style={{ display: "flex", justifyContent: "space-between", marginBottom: 16 }}><span>{r.t}</span><span style={{ fontVariantNumeric: "tabular-nums" }}>{r.label(u)}</span></div>
            <div style={{ height: 40, borderRadius: 30, background: "rgb(244 241 234 / .22)" }}><div style={{ width: `${u * 100}%`, height: "100%", borderRadius: 30, background: c.paper }} /></div>
          </div>
        );
      })}
    </div>
  );
};
