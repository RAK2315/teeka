import type { Report, Scenario } from './types'

// The vaccine card. It lives in this browser only and holds no words from any call, just which doses were taken.
export type Dose = 'held' | 'booster'
export type Card = Partial<Record<Scenario, Dose>>

const KEY = 'teeka-card'

export function readCard(): Card {
  try { return JSON.parse(localStorage.getItem(KEY) ?? '{}') } catch { return {} }
}

export function mark(scenario: Scenario, dose: Dose) {
  try { localStorage.setItem(KEY, JSON.stringify({ ...readCard(), [scenario]: dose })) } catch { /* private window: the card simply is not kept */ }
}

/** What a finished drill earns. A drill that was stopped early, or that nobody answered, earns nothing either way. */
export function doseFor(report: Report): Dose | null {
  if (report.retry || report.mystery) return null
  if (report.verdict.kind === 'gave_in' || report.verdict.kind === 'number') return 'booster'
  return report.verdict.kind === 'held' && ['completed', 'resisted', 'timeout'].includes(report.end_reason) ? 'held' : null
}
