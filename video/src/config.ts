import voice from "../public/voice/voice.json";
import { FPS } from "./theme";

// The voice leads: each sentence is its own file and plays whole at `at` (beat seconds). The checks below fail the
// build on overlapping or crowded sentences, a sentence that runs past its beat, or a cut that is too long.
type BeatDef = { n: number; id: string; sec: number; at: number[]; capTop?: Array<[number, number]>; captions?: boolean; noCap?: number[] };
const MIN_PAUSE = 0.3;
const TAIL = 0.5;
const MAX_SEC = 125;
export const XFADE = 0.3;

const DEFS: BeatDef[] = [
  { n: 1, id: "hook", sec: 13.2, at: [1.5, 6.95] },
  { n: 2, id: "promise", sec: 14, at: [0.5, 7.65] },
  { n: 3, id: "consent", sec: 13, at: [0.5, 7.4] },
];

export type Placed = { i: number; start: number; seconds: number; end: number; file: string; caption: string };
export type Beat = Omit<BeatDef, "at"> & { sentences: Placed[] };

export const BEATS: Beat[] = DEFS.map(({ at, ...b }) => {
  const lines = voice.filter((v) => v.beat === b.id);
  if (lines.length !== at.length) throw new Error(`beat ${b.id}: ${lines.length} sentences, ${at.length} times`);
  const sentences = lines.map((v, i) => ({ i, start: at[i]!, seconds: v.seconds, end: at[i]! + v.seconds, file: `voice/${v.id}.wav`, caption: v.text }));
  sentences.forEach((s, i) => {
    const limit = i + 1 < sentences.length ? sentences[i + 1]!.start - MIN_PAUSE : b.sec - TAIL;
    if (s.end > limit + 0.001) throw new Error(`beat ${b.id}: sentence ${i + 1} ends at ${s.end.toFixed(2)}, must end by ${limit.toFixed(2)}`);
  });
  return { ...b, sentences };
});

export const TOTAL_SEC = BEATS.reduce((s, b) => s + b.sec, 0);
if (TOTAL_SEC > MAX_SEC) throw new Error(`the cut is ${TOTAL_SEC.toFixed(1)} s, over ${MAX_SEC}`);
export const beat = (n: number) => BEATS.find((b) => b.n === n)!;
export const startOf = (n: number) => BEATS.filter((b) => b.n < n).reduce((s, b) => s + b.sec, 0);
export const frames = (sec: number) => Math.round(sec * FPS);
