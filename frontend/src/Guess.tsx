import { useState } from 'react'
import { mark } from './card'
import type { T } from './i18n'
import Stamp from './Stamp'
import type { Report } from './types'

/** After a mystery call: decide first, then find out. */
export default function Guess({ t, english, report, onReport, onAgain }: { t: T; english: boolean; report: Report; onReport(): void; onAgain(): void }) {
  const [right, setRight] = useState<boolean | null>(null)
  const truth = report.honest ? 'real' : 'fake'
  const guess = (said: 'real' | 'fake') => {
    // Reading out the code is the scam working, whatever they guess afterwards.
    const held = said === truth && report.verdict.kind !== 'number'
    mark('mystery', held ? 'held' : 'booster')
    setRight(said === truth)
  }
  if (right === null)
    return (
      <main className="mx-auto flex min-h-dvh max-w-2xl flex-col justify-center px-5 py-16 text-center">
        <h1 className="text-4xl sm:text-6xl" data-testid="guess">{t('guess_title')}</h1>
        <div className="mt-12 grid grid-cols-2 gap-4">
          <button onClick={() => guess('real')} className="min-h-32 rounded-2xl border-4 border-calm text-3xl font-semibold text-calm hover:bg-calm hover:text-paper">{t('guess_real')}</button>
          <button onClick={() => guess('fake')} className="min-h-32 rounded-2xl border-4 border-alarm text-3xl font-semibold text-alarm hover:bg-alarm hover:text-paper">{t('guess_fake')}</button>
        </div>
      </main>
    )
  return (
    <main className="mx-auto max-w-2xl px-5 py-12">
      <Stamp dose={right && report.verdict.kind !== 'number' ? 'held' : 'booster'} fresh className="size-28" />
      <h1 className="mt-6 text-4xl sm:text-6xl" data-testid="guessed">{t(`guess_${right ? 'right' : 'wrong'}_${truth}`)}</h1>
      <p className="mt-5 text-xl">{t(`guess_why_${truth}`)}</p>
      <p className="mt-6 border-l-4 border-calm pl-4 text-xl font-semibold">{t('guess_rule')}</p>
      <div className="mt-10 flex flex-wrap gap-4">
        {!report.honest && <button onClick={onReport} className="min-h-14 rounded-full bg-ink px-7 text-lg font-semibold text-paper hover:bg-ink/85">{t('see_report')}</button>}
        <button onClick={onAgain} className="min-h-14 rounded-full border-2 border-ink px-7 text-lg font-semibold hover:bg-ink hover:text-paper">{t('again')}</button>
      </div>
      {report.honest && report.turns.length > 0 && <section className="mt-14 border-t-2 border-ink pt-6">
        <h2 className="text-2xl">{t('what_was_said')}</h2>
        {report.turns.map((turn) => (
          <div key={turn.idx} className="border-b border-rule py-4">
            <p lang={english ? 'en' : report.language}><span className="text-quiet">{t('caller')}: </span>{(english && turn.caller.en) || turn.caller.text}</p>
            <p lang={english ? 'en' : report.language} className="mt-1 font-semibold"><span className="font-normal text-quiet">{t('you')}: </span>{(english && turn.user.en) || turn.user.text}</p>
          </div>
        ))}
      </section>}
    </main>
  )
}
