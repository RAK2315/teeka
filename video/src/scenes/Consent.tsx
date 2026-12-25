import clip from "../../public/clips/consent.json";
import { Footage } from "../lib/Footage";
import type { Clip } from "../lib/clip";

// The real consent page, then the real call ringing. The press lands as the voice says "let's pick up".
const take = clip as unknown as Clip;
const m = take.marks as Record<string, { at: number; box: { x: number; y: number; width: number; height: number } }>;
const PRESS = 9.3;

export function Consent() {
  return (
    <Footage
      clip={take}
      end={11.5}
      cuts={[{ at: 0, from: m.agree!.at - PRESS }]}
      spots={[
        { t0: 1.6, t1: 4.6, box: m.title!.box },
        { t0: 4.65, t1: 7.2, box: m.button!.box },
        { t0: 7.3, t1: 8.6, box: m.stop!.box },
      ]}
    />
  );
}
