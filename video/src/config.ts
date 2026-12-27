import voice from "../public/voice/voice.json";
import helper from "../public/clips/helper.loud.json";
import { CALL1, CALL2, lengthOf } from "./calls";
import { FPS } from "./theme";

// The voice leads: each sentence is its own file and plays whole at `at` (beat seconds). The checks below fail the
// build on overlapping or crowded sentences, a sentence that runs past its beat, or a cut that is too long.
type BeatDef = { n: number; id: string; sec: number; at: number[]; capTop?: Array<[number, number]>; captions?: boolean; noCap?: number[]; quiet?: boolean; talk?: [number, number] }; // talk: other speech in the beat, so the music stays low; quiet: a filmed call, so the music steps aside
const MIN_PAUSE = 0.3;
const TAIL = 0.5;
const MAX_SEC = 179.5;
export const XFADE = 0.3;

// The calm helper's real reply plays at this second of its beat.
export const HELPER = { at: 10.75, seconds: helper.seconds };

const DEFS: BeatDef[] = [
  { n: 1, id: "hook", sec: 13.2, at: [1.5, 6.95] },
  { n: 2, id: "promise", sec: 14, at: [0.5, 7.65] },
  { n: 3, id: "consent", sec: 11.5, at: [0.4, 7.2] },
  { n: 4, id: "call1", sec: lengthOf(CALL1), at: [], quiet: true },
  { n: 5, id: "report", sec: 13.4, at: [0.6, 7.8] },
  { n: 6, id: "call2", sec: lengthOf(CALL2), at: [0.3], quiet: true },
  { n: 7, id: "held", sec: 5.9, at: [0.2] },
  { n: 8, id: "mom", sec: 5, at: [0.3] },
  { n: 9, id: "more", sec: HELPER.at + HELPER.seconds + 0.45, at: [0.25, 6.8], talk: [HELPER.at, HELPER.at + HELPER.seconds] },
  { n: 10, id: "how", sec: 13.4, at: [0.5] },
  { n: 11, id: "close", sec: 11.3, at: [0.5], captions: false },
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
