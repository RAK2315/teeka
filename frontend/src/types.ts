import type { Key, Language } from './i18n'

export type Scenario = 'digital_arrest' | 'bank_kyc' | 'family_emergency' | 'investment' | 'wrong_payment' | 'power_cut' | 'new_strain' | 'mystery'
export type Words = { text: string; en: string | null }
export type Lever = 'authority' | 'fear' | 'urgency' | 'isolation' | 'greed' | 'trust'

export type Scored = {
  compliance: number; panic: number; disclosed: number; verified: number
  kind: string; kind_confidence: number; lever: Lever; lever_confidence: number
}
export type Turn = { idx: number; state: string; at_ms: number; caller: Words; user: Words } & (Scored | { compliance: null })
export type ScoredTurn = Turn & Scored

export type Moment = { turn: number; reasons: ('disclosed' | 'complied' | 'isolation')[]; kind: string | null }
export type Verdict = { kind: 'gave_in' | 'held' | 'number' | 'nothing_said' | 'unscored'; at_ms?: number; what?: string; quote?: Words }

export type Report = {
  id: string; scenario: Scenario; language: Language; mock: boolean; mystery?: boolean; honest?: boolean; end_reason: string; duration_ms: number
  abort: { reason: string } | null
  turns: Turn[]; unscored: number; moments: Moment[]; good: number[]; levers: Partial<Record<Lever, number>>; verdict: Verdict
  retry?: Turn // set when this drill was one moment of an earlier one, played again
}

export type CallEvent = { t: number } & (
  | { type: 'caller'; text: string; en: string | null; turn: number; state: string }
  | { type: 'user'; text: string; turn: number }
  | { type: 'subtitle'; who: 'caller' | 'user'; turn: number; en: string }
  | { type: 'state'; state: string }
  | { type: 'sms'; code: string }
  | { type: 'credit' }
  | { type: 'ending'; reason: string; text: string; en: string }
)

/** The live call and the recorded replay both drive the call screen through this. */
export type CallDriver = {
  connect(on: { event(e: CallEvent): void; audio(stream: MediaStream | AnalyserNode): void; connected(): void; over(): void; failed(key: Key): void }): void
  stop(): void
  say?(text: string): void
  close(): void
  report(): Promise<Report>
}
