import { useEffect, useState } from 'react'
import { readCard } from './card'
import { EnglishToggle } from './Consent'
import { getConfig, type Strain } from './drivers'
import { LANGUAGES, type Language, type T, type Ui } from './i18n'
import Invite from './Invite'
import Stamp from './Stamp'
import Now from './Now'
import type { Scenario } from './types'

export const SCENARIOS = ['digital_arrest', 'bank_kyc', 'family_emergency', 'investment', 'wrong_payment', 'power_cut', 'mystery'] as const satisfies Scenario[]

/** The vaccine card is the menu: each practice call is a dose, and the card shows which ones worked. */
export default function Home({ t, language, onLanguage, english, onEnglish, first, onNext, onDemo, onCheck, onHelp, onHome }: {
  t: T; language: Language; onLanguage(l: Language): void; english: boolean; onEnglish(v: boolean): void
  first?: Scenario; onNext(s: Scenario): void; onDemo(): void; onCheck(): void; onHelp?(): void; onHome?(): void
}) {
  const [card] = useState(readCard)
  const [chosen, choose] = useState<Scenario>(() => first ?? SCENARIOS.find((s) => card[s] === 'booster') ?? SCENARIOS.find((s) => !card[s]) ?? 'digital_arrest')
  const [strain, setStrain] = useState<Strain | null>(null)
  useEffect(() => { getConfig().then((c) => setStrain(c.strain), () => {}) }, [])
  const doses: Scenario[] = strain ? ['new_strain', ...SCENARIOS] : [...SCENARIOS]
  const ui = english ? 'en' : (language.slice(0, 2) as Ui)
  return (
    <main className="mx-auto max-w-2xl px-5 pb-40 pt-6 sm:pb-16">
      <header className="flex flex-wrap items-center justify-between gap-x-6 gap-y-1">
        {onHome ? <button onClick={onHome} className="min-h-11 font-head text-2xl font-semibold">Teeka</button> : <p className="font-head text-2xl font-semibold">Teeka</p>}
        <EnglishToggle on={english} set={onEnglish} t={t} />
      </header>

      <section aria-labelledby="card" className="mt-4 overflow-hidden rounded-2xl border-2 border-ink bg-white/60">
        <div className="on-dark bg-ink px-5 py-5 text-paper sm:px-7">
          <h1 id="card" className="text-3xl sm:text-4xl">{t('card_title')}</h1>
          <p className="mt-2 text-paper/80">{t('card_intro')}</p>
        </div>

        <label className="flex flex-wrap items-center justify-between gap-x-4 gap-y-1 border-b border-rule px-5 py-3 sm:px-7">
          <span className="font-semibold">{t('language')}</span>
          <select name="language" value={language} onChange={(e) => onLanguage(e.target.value as Language)} className="min-h-12 rounded-lg border-2 border-ink bg-paper px-3 text-xl font-semibold">
            {LANGUAGES.map((l) => <option key={l.code} value={l.code} lang={l.code}>{l.name}</option>)}
          </select>
        </label>

        <fieldset className="grid grid-cols-2">
          <legend className="sr-only">{t('choose')}</legend>
          {doses.map((s, i) => (
            <label key={s} className={`relative flex cursor-pointer flex-col items-center gap-2 border-rule px-3 pb-4 pt-5 text-center has-focus-visible:outline-3 has-focus-visible:-outline-offset-4 ${i === doses.length - 1 && i % 2 === 0 ? 'col-span-2' : i % 2 ? '' : 'border-r'} ${i < doses.length - (doses.length % 2 || 2) ? 'border-b' : ''} ${chosen === s ? 'bg-dose' : 'hover:bg-ink/4'}`}>
              <input type="radio" name="scenario" value={s} checked={chosen === s} onChange={() => choose(s)} className="absolute left-3 top-3 size-5 accent-ink" />
              <Stamp dose={card[s]} n={i + 1} className="size-20 sm:size-24" />
              <span className="text-lg font-semibold leading-tight">{s === 'new_strain' ? strain!.name[ui] : t(`scenario_${s}`)}</span>
              {s === 'new_strain' && <span className="rounded-full bg-ink px-3 py-0.5 text-base text-paper">{t('scenario_new_strain')}</span>}
              <span className={`text-base leading-tight ${card[s] === 'held' ? 'text-calm' : card[s] ? 'text-alarm' : 'text-quiet'}`}>{t(card[s] === 'held' ? 'dose_held' : card[s] ? 'dose_booster' : 'dose_new')}</span>
            </label>
          ))}
        </fieldset>
        <p className="border-t border-rule px-5 py-4 sm:px-7" aria-live="polite">
          {chosen === 'new_strain' ? <>{strain?.who[ui]} {strain && <a href={strain.source.url} target="_blank" rel="noreferrer" title={strain.source.title} className="underline underline-offset-4">{t('new_strain_from')} ↗</a>}</> : t(`scenario_${chosen}_who`)}
        </p>
      </section>

      {/* On a phone the call button stays in reach of a thumb. */}
      <div className="fixed inset-x-0 bottom-0 z-10 border-t border-rule bg-paper px-5 py-4 sm:static sm:mt-6 sm:border-0 sm:p-0">
        <button onClick={() => onNext(chosen)} className="mx-auto flex min-h-16 w-full max-w-2xl items-center justify-center gap-4 rounded-full bg-calm px-6 text-2xl font-semibold text-paper hover:brightness-115">
          <Handset /> {t('call_me')}
        </button>
      </div>

      <details className="group mt-6 rounded-xl border-2 border-ink">
        <summary className="flex min-h-14 cursor-pointer list-none items-center justify-between gap-4 px-5 py-3 text-lg font-semibold [&::-webkit-details-marker]:hidden">
          {t('invite_link')}<span aria-hidden="true" className="text-2xl transition-transform group-open:rotate-45">+</span>
        </summary>
        <div className="px-5 pb-6">
          <p className="mb-5">{t('invite_intro')}</p>
          <Invite t={t} language={language} />
        </div>
      </details>

      <div className="mt-3 grid gap-3">
        <button onClick={onCheck} className="flex min-h-14 w-full items-center justify-between gap-4 rounded-xl border-2 border-ink px-5 py-3 text-left text-lg font-semibold hover:bg-ink hover:text-paper">
          {t('check_link')}<span aria-hidden="true">→</span>
        </button>
        {onHelp && <button onClick={onHelp} className="flex min-h-14 w-full items-center justify-between gap-4 rounded-xl border-2 border-ink px-5 py-3 text-left text-lg font-semibold hover:bg-ink hover:text-paper">
          {t('help_link')}<span aria-hidden="true">→</span>
        </button>}
        <div className="flex flex-wrap items-center justify-between gap-x-6 text-base">
          <button onClick={onDemo} className="min-h-11 underline underline-offset-4">{t('watch_demo')}</button>
          <p className="text-quiet">{t('card_where')}</p>
        </div>
      </div>

      <Now t={t} language={language} english={english} onPractise={onNext} />
    </main>
  )
}

const Handset = () => (
  <svg viewBox="0 0 24 24" className="size-7" fill="currentColor" aria-hidden="true">
    <path d="M6.6 10.8a15 15 0 0 0 6.6 6.6l2.2-2.2a1 1 0 0 1 1-.25 11.4 11.4 0 0 0 3.6.57 1 1 0 0 1 1 1V20a1 1 0 0 1-1 1A17 17 0 0 1 3 4a1 1 0 0 1 1-1h3.5a1 1 0 0 1 1 1c0 1.25.2 2.45.57 3.57a1 1 0 0 1-.25 1z" />
  </svg>
)
