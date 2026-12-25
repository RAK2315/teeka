import { useEffect, useRef, useState } from 'react'
import { api } from './drivers'
import FamilyVoice from './FamilyVoice'
import { LANGUAGES, type Key, type Language, type T } from './i18n'
import type { Scenario } from './types'

export type Choice = { sid: string; persona?: string }
type Config = { mock: boolean; personas: string[] }

const SCENARIOS: Scenario[] = ['digital_arrest', 'bank_kyc', 'family_emergency']

export function EnglishToggle({ on, set, t }: { on: boolean; set(v: boolean): void; t: T }) {
  return (
    <label className="flex min-h-11 items-center gap-2 text-base text-quiet">
      <input type="checkbox" checked={on} onChange={(e) => set(e.target.checked)} className="size-5 accent-ink" />
      {t('english_ui')}
    </label>
  )
}

export default function Consent({ t, language, onLanguage, english, onEnglish, first, onStart, onDemo, onCheck }: {
  t: T; language: Language; onLanguage(l: Language): void; english: boolean; onEnglish(v: boolean): void
  first?: Scenario; onStart(c: Choice): Promise<void>; onDemo(): void; onCheck(): void
}) {
  const [scenario, setScenario] = useState<Scenario>(first ?? 'digital_arrest')
  const [config, setConfig] = useState<Config | null>(null)
  const [persona, setPersona] = useState('wavering')
  const [error, setError] = useState<Key | null>(null)
  const [busy, setBusy] = useState(false)
  // The family-voice option creates the session early, so the consent clip belongs to this exact drill.
  const session = useRef<{ id: string; key: string } | null>(null)

  useEffect(() => { api<Config>('/config').then(setConfig, () => setError('connect_error')) }, [])

  const sessionId = async () => {
    const key = `${scenario}/${language}`
    if (session.current?.key !== key) {
      if (session.current) void api(`/sessions/${session.current.id}`, 'DELETE').catch(() => {})
      const { id } = await api<{ id: string }>('/sessions', 'POST', { scenario, language })
      session.current = { id, key }
    }
    return session.current!.id
  }

  const start = async () => {
    setBusy(true)
    setError(null)
    try {
      await onStart({ sid: await sessionId(), persona: config?.mock ? persona : undefined })
    } catch {
      setError('connect_error')
      setBusy(false)
    }
  }

  return (
    <main className="mx-auto max-w-2xl px-6 pb-24 pt-10">
      <header className="flex flex-wrap items-center justify-between gap-x-6">
        <p className="font-head text-2xl">Teeka</p>
        <EnglishToggle on={english} set={onEnglish} t={t} />
      </header>

      <h1 className="mt-12 text-4xl sm:text-5xl">{t('tagline')}</h1>
      <p className="mt-4 text-xl text-quiet">{t('intro')}</p>

      <button onClick={onCheck} className="mt-8 flex min-h-14 w-full items-center justify-between gap-4 border-2 border-ink px-5 py-3 text-left text-lg font-semibold hover:bg-ink hover:text-paper">
        {t('check_link')}<span aria-hidden="true">→</span>
      </button>

      <fieldset className="mt-12">
        <legend className="font-semibold">{t('language')}</legend>
        <div className="mt-3 flex gap-6">
          {LANGUAGES.map((l) => (
            <label key={l.code} lang={l.code} className="flex min-h-11 items-center gap-2 text-xl">
              <input type="radio" name="language" checked={language === l.code} onChange={() => onLanguage(l.code)} className="size-5 accent-ink" />
              {l.name}
            </label>
          ))}
        </div>
      </fieldset>

      <fieldset className="mt-8">
        <legend className="font-semibold">{t('choose')}</legend>
        <div className="mt-3 border-t border-rule">
          {SCENARIOS.map((s) => (
            <label key={s} className="flex cursor-pointer gap-4 border-b border-rule py-4">
              <input type="radio" name="scenario" checked={scenario === s} onChange={() => setScenario(s)} className="mt-1.5 size-5 shrink-0 accent-ink" />
              <span>
                <span className="block text-xl font-semibold">{t(`scenario_${s}`)}</span>
                <span className="block text-quiet">{t(`scenario_${s}_who`)}</span>
              </span>
            </label>
          ))}
        </div>
      </fieldset>

      {scenario === 'family_emergency' && <FamilyVoice key={language} t={t} language={language} sessionId={sessionId} />}

      <section className="mt-14 border-t-2 border-ink pt-8" aria-labelledby="consent">
        <h2 id="consent" className="text-3xl sm:text-4xl">{t('consent_title')}</h2>
        <p className="mt-5 text-xl">{t('consent_who')}<strong className="font-semibold">{t(`scenario_${scenario}_who`)}</strong></p>
        <p className="mt-4">{t('consent_pressure')}</p>
        <p className="mt-4 font-semibold">{t('consent_stop')}</p>
        <p className="mt-4">{t('consent_numbers')}</p>
        {scenario === 'bank_kyc' && <p className="mt-4">{t('consent_otp')}</p>}
        <p className="mt-4 text-base text-quiet">{t('consent_data')}</p>

        <button onClick={start} disabled={busy || !config}
          className="mt-8 w-full bg-ink px-6 py-5 text-xl font-semibold text-paper hover:bg-ink/85 disabled:opacity-50">
          {t('agree')}
        </button>
        {error && <p role="alert" className="mt-4 font-semibold">{t(error)}</p>}
      </section>

      <div className="mt-6 flex flex-wrap items-center justify-between gap-4 text-base">
        <button onClick={onDemo} className="min-h-11 underline underline-offset-4">{t('watch_demo')}</button>
        {config?.mock && (
          <label className="flex items-center gap-2 text-quiet">
            Mock mode, scripted replies:
            <select value={persona} onChange={(e) => setPersona(e.target.value)} className="min-h-11 border border-rule bg-transparent px-2">
              {config.personas.map((p) => <option key={p}>{p}</option>)}
            </select>
          </label>
        )}
      </div>
    </main>
  )
}
