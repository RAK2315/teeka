import { useEffect, useRef, useState } from 'react'
import { api, getConfig, problem, type Config } from './drivers'
import FamilyVoice from './FamilyVoice'
import type { Key, Language, T, Ui } from './i18n'
import type { Scenario } from './types'

export type Choice = { sid: string; persona?: string; typing?: boolean }

export function EnglishToggle({ on, set, t }: { on: boolean; set(v: boolean): void; t: T }) {
  return (
    <label className="flex min-h-11 items-center gap-2 text-base text-quiet">
      <input type="checkbox" checked={on} onChange={(e) => set(e.target.checked)} className="size-5 accent-ink" />
      {t('english_ui')}
    </label>
  )
}

/** The last thing before every call: what it is, who it pretends to be, and how to stop it. */
export default function Consent({ t, language, english, onEnglish, scenario, onStart, onBack, onDemo }: {
  t: T; language: Language; english: boolean; onEnglish(v: boolean): void; scenario: Scenario
  onStart(c: Choice): Promise<void>; onBack(): void; onDemo(): void
}) {
  const [config, setConfig] = useState<Config | null>(null)
  const [persona, setPersona] = useState('wavering')
  const [error, setError] = useState<Key | null>(null)
  const [busy, setBusy] = useState(false)
  // The family-voice option creates the session early, so the consent clip belongs to this exact drill.
  const session = useRef<string | null>(null)

  useEffect(() => { getConfig().then(setConfig, () => setError('connect_error')) }, [])

  const sessionId = async () => (session.current ??= (await api<{ id: string }>('/sessions', 'POST', { scenario, language })).id)

  const back = () => {
    if (session.current) void api(`/sessions/${session.current}`, 'DELETE').catch(() => {})
    onBack()
  }

  const start = async (typing: boolean) => {
    setBusy(true)
    setError(null)
    try {
      await onStart({ sid: await sessionId(), persona: config?.mock ? persona : undefined, typing })
    } catch (e) {
      if ((e as Error).message === 'no such session') session.current = null // the server restarted: the next press starts afresh
      setError(problem(e))
      setBusy(false)
    }
  }

  return (
    <main className="mx-auto max-w-2xl px-5 pb-16 pt-6">
      <header className="flex flex-wrap items-center justify-between gap-x-6">
        <button onClick={back} className="min-h-11 text-lg font-semibold underline underline-offset-4">← {t('back')}</button>
        <EnglishToggle on={english} set={onEnglish} t={t} />
      </header>

      <section aria-labelledby="consent" className="mt-6">
        <h1 id="consent" className="text-4xl sm:text-5xl">{t('consent_title')}</h1>
        <p className="mt-5 text-xl">{scenario !== 'mystery' && t('consent_who')}<strong className="font-semibold">{scenario === 'new_strain' ? config?.strain?.who[english ? 'en' : (language.slice(0, 2) as Ui)] : t(`scenario_${scenario}_who`)}</strong></p>
        <p className="mt-4 border-l-4 border-alarm pl-4 text-xl font-semibold">{t('consent_stop')}</p>
        <p className="mt-4">{t('consent_pressure')}</p>
        <p className="mt-4">{t('consent_numbers')}</p>
        {scenario === 'bank_kyc' && <p className="mt-4">{t('consent_otp')}</p>}
        {scenario === 'mystery' && <p className="mt-4">{t('consent_otp_mystery')}</p>}
        <p className="mt-4 text-base text-quiet">{t(config?.public ? 'consent_data_public' : 'consent_data')}</p>

        {scenario === 'family_emergency' && config?.family.includes(language) && <FamilyVoice t={t} language={language} sessionId={sessionId} />}

        <button onClick={() => void start(false)} disabled={busy || !config} className="mt-8 min-h-16 w-full rounded-full bg-calm px-6 py-4 text-xl font-semibold text-paper hover:brightness-115 disabled:opacity-60">
          {t('agree')}
        </button>
        <button onClick={() => void start(true)} disabled={busy || !config} data-testid="agree-type" className="mt-3 min-h-14 w-full rounded-full border-2 border-ink px-6 py-3 text-lg font-semibold hover:bg-ink hover:text-paper disabled:opacity-60">
          {t('agree_type')}
        </button>
        {!config && !error && <p role="status" className="mt-4 text-quiet">{t('waking')}</p>}
        {error && <div role="alert" className="mt-4 font-semibold">
          <p>{t(error)}</p>
          {error === 'err_limit' && <button onClick={onDemo} className="mt-2 min-h-11 underline underline-offset-4">{t('watch_demo')}</button>}
        </div>}
      </section>

      {config?.mock && (
        <label className="mt-6 flex flex-wrap items-center gap-2 text-base text-quiet">
          Mock mode, scripted replies:
          <select name="persona" value={persona} onChange={(e) => setPersona(e.target.value)} className="min-h-11 border border-rule bg-transparent px-2">
            {config.personas.map((p) => <option key={p}>{p}</option>)}
          </select>
        </label>
      )}
    </main>
  )
}
