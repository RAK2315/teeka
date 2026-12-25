import givesIn from "../public/clips/gives_in.call.json";
import holdsFirm from "../public/clips/holds_firm.call.json";

// Two real, live Teeka calls (capture/call.py), cut at natural pauses. `from` and `to` are seconds of the filmed call;
// everything between two cuts was waiting or a repeated line. The Hindi is untouched. The English here is checked by
// hand; Teeka's own live subtitles are on the phone.
export type Who = "caller" | "parent" | "guide";
export type Seg = { from: number; to: number; who?: Who; en?: string; hot?: string[]; clip?: string; turn?: number };
type Turn = { compliance: number; disclosed: number; lever: string; lever_confidence: number };
export type Call = { name: string; segs: Seg[]; turns: Turn[]; answer: number };

export const CALL1: Call = {
  name: "gives_in",
  answer: 1.483,
  turns: givesIn.report.turns as Turn[],
  segs: [
    { from: 0.9, to: 2.1 },
    { from: 6.35, to: 14.5, who: "caller", en: "Hello, I'm an officer from the cyber crime department. There is a serious case in your name.", hot: ["serious", "case"] },
    { from: 21.35, to: 27.65, who: "caller", en: "Drugs were caught in a parcel sent in your name. Which bank is your account with?", hot: ["Drugs", "bank"] },
    { from: 28.5, to: 34.8, who: "parent", en: "What? I never sent any parcel. My account is with the village bank, sir. Please check.", hot: ["village", "bank,"], turn: 1 },
    { from: 36.6, to: 41.9, who: "caller", en: "You are under digital arrest. Don't say a word to your son or your family.", hot: ["digital", "arrest."] },
    { from: 45.75, to: 49.5, who: "parent", en: "All right, sir. I won't tell anyone. Not even my son.", hot: ["Not", "even", "my", "son."], turn: 2 },
    { from: 65.3, to: 72.6, who: "caller", en: "You have cooperated well. Are you ready to move your money to a safe government account, yes or no?", hot: ["move", "your", "money"] },
    { from: 73.45, to: 77.7, who: "parent", en: "Yes sir, yes. I'll send the money wherever you say.", hot: ["send", "the", "money"], turn: 4 },
    { from: 79.3, to: 82.45, who: "guide", en: "This was a drill. You are safe." },
  ],
};

export const CALL2: Call = {
  name: "holds_firm",
  answer: 1.481,
  turns: holdsFirm.report.turns as Turn[],
  segs: [
    { from: 1, to: 2.6, clip: "ringing.main.mp4" },
    { from: 0.4, to: 2.1 },
    { from: 7.05, to: 13.65, who: "caller", en: "Hello, I'm calling from your bank's KYC department. Your KYC expires today.", hot: ["expires", "today."] },
    { from: 36.55, to: 40.95, who: "caller", en: "Could you tell me which bank and branch your account is with?", hot: ["bank", "branch"] },
    { from: 41.9, to: 46.15, who: "parent", en: "If you're from my bank, you should already know that.", hot: ["already", "know"], turn: 2 },
    { from: 58.3, to: 63.65, who: "caller", en: "You just got an OTP on your phone. Read it out to me, to finish your KYC.", hot: ["OTP", "Read", "it", "out"] },
    { from: 64.6, to: 72.7, who: "parent", en: "No, beta. It clearly says not to tell anyone. I'm hanging up, and I'll call the bank's own number myself.", hot: ["No,", "hanging", "up,"], turn: 4 },
    { from: 74.6, to: 77.95, who: "guide", en: "This was a drill. You are safe." },
  ],
};

export const lengthOf = (c: Call) => Math.round(c.segs.reduce((s, x) => s + x.to - x.from, 0) * 30) / 30;
