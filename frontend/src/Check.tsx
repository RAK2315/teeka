import { useEffect, useRef, useState } from 'react'
import { toWav } from './audio'
import { EnglishToggle } from './Consent'
import { api, speak } from './drivers'
import { translator, type Key, type Language, type T, type Ui } from './i18n'
import type { Scenario } from './types'

type Sign = { name: 'threat' | 'secrecy' | 'rush' | 'money' | 'secret_code' | 'link'; p: number }
type Result = { level: 'strong' | 'some' | 'none'; scam: number; signs: Sign[]; drill: Scenario; text: string; why: string | null }
type Way = 'photo' | 'voice' | 'text'

const ERRORS: Key[] = ['err_check_limit', 'err_too_large', 'err_wrong_type', 'err_nothing_read', 'err_check_failed']
const LIMIT = 30_000

/** Is this real? A letter, message or call from life, checked for the signs scammers leave. */
export default function Check({ t, language, english, onEnglish, onBack, onPractise, onHelp }: {
  t: T; language: Language; english: boolean; onEnglish(v: boolean): void; onBack(): void; onPractise(s: Scenario): void; onHelp?(): void
}) {
  const [way, setWay] = useState<Way>('photo')
  const [busy, setBusy] = useState(false)
  const [recording, setRecording] = useState(false)
  const [pasted, setPasted] = useState('')
  const [result, setResult] = useState<Result | null>(null)
  const [error, setError] = useState<Key | null>(null)
  const recorder = useRef<MediaRecorder | null>(null)
  const speech = useRef<HTMLAudioElement | null>(null)
  const heading = useRef<HTMLHeadingElement>(null)

  useEffect(() => () => {
    recorder.current?.stream.getTracks().forEach((track) => track.stop())
    speech.current?.pause()
  }, [])
  useEffect(() => { if (result) { scrollTo(0, 0); heading.current?.focus() } }, [result])

  const run = async (ask: () => Promise<Result>) => {
    setBusy(true)
    setError(null)
    try { setResult(await ask()) } catch (e) {
      const said = (e as Error).message
      setError(ERRORS.find((k) => k === `err_${said === 'limit' ? 'check_limit' : said}`) ?? 'err_check_failed')
    }
    setBusy(false)
  }
  const send = (kind: 'document' | 'voice', body: Blob) => run(() => api<Result>(`/check/${kind}?language=${language}`, 'POST', body))

  const record = async () => {
    setError(null)
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true })
      const chunks: Blob[] = []
      const r = (recorder.current = new MediaRecorder(stream))
      const limit = setTimeout(() => r.state === 'recording' && r.stop(), LIMIT - 500)
      r.ondataavailable = (e) => chunks.push(e.data)
      r.onstop = async () => {
        clearTimeout(limit)
        stream.getTracks().forEach((track) => track.stop())
        setRecording(false)
        setBusy(true)
        try { await send('voice', await toWav(new Blob(chunks))) } catch { setBusy(false); setError('err_nothing_read') }
      }
      r.start()
      setRecording(true)
    } catch { setError('mic_error') }
  }

  const listen = async () => {
    const own = translator(language.slice(0, 2) as Ui) // spoken in the person's language, even with English on screen
    const said = [own(`check_${result!.level}`), result!.why, own('check_do_1'), own('check_do_2')].filter(Boolean).join(' ')
    speech.current?.pause()
    try {
      setError(null)
      speech.current = new Audio(URL.createObjectURL(await speak(language, said.slice(0, 600))))
      await speech.current.play()
    } catch { setError('err_check_failed') }
  }

  const strong = 'min-h-14 w-full bg-ink px-6 py-4 text-xl font-semibold text-paper hover:bg-ink/85 disabled:opacity-50'
  const outline = 'min-h-14 w-full border-2 border-ink px-6 py-3 text-lg font-semibold hover:bg-ink/5'

  return (
    <main className="mx-auto max-w-2xl px-6 pb-24 pt-10">
      <header className="flex flex-wrap items-center justify-between gap-x-6">
        <button onClick={onBack} className="min-h-11 underline underline-offset-4">← {t('back')}</button>
        <EnglishToggle on={english} set={onEnglish} t={t} />
      </header>

      {!result && <>
        <h1 className="mt-10 text-4xl sm:text-5xl">{t('check_title')}</h1>
        <p className="mt-4 text-xl text-quiet">{t('check_intro')}</p>

        <div role="tablist" className="mt-10 grid grid-cols-3 border-2 border-ink">
          {(['photo', 'voice', 'text'] as Way[]).map((w) => (
            <button key={w} role="tab" aria-selected={way === w} disabled={busy || recording} onClick={() => { setWay(w); setError(null) }}
              className={`min-h-14 px-2 py-3 font-semibold ${way === w ? 'bg-ink text-paper' : 'hover:bg-ink/5'}`}>{t(`check_${w}`)}</button>
          ))}
        </div>

        <div className="mt-8" role="tabpanel">
          {way === 'photo' && <>
            <label className={`block cursor-pointer text-center has-focus-visible:outline-3 has-focus-visible:outline-offset-3 ${strong} ${busy ? 'pointer-events-none opacity-50' : ''}`}>
              {t('check_choose')}
              <input type="file" accept="image/png,image/jpeg,application/pdf" className="sr-only" disabled={busy}
                onChange={(e) => { const file = e.target.files?.[0]; e.target.value = ''; if (file) void send('document', file) }} />
            </label>
            <button disabled={busy} onClick={() => run(async () => api<Result>(`/check/document?language=${language}`, 'POST', await (await fetch('/sample-notice.png')).blob()))}
              className="mt-4 min-h-11 underline underline-offset-4">{t('check_sample')}</button>
          </>}
          {way === 'voice' && <>
            <p className="mb-5 text-xl">{t('check_say')}</p>
            {recording
              ? <button onClick={() => recorder.current?.stop()} className={`${strong} bg-alarm hover:bg-alarm/90`}><span className="live-dot mr-3 inline-block size-3 rounded-full bg-paper" />{t('check_finish')}</button>
              : <button onClick={record} disabled={busy} className={strong}>{t('check_record')}</button>}
          </>}
          {way === 'text' && (
            <form onSubmit={(e) => { e.preventDefault(); void run(() => api<Result>('/check/text', 'POST', { language, text: pasted })) }}>
              <textarea value={pasted} onChange={(e) => setPasted(e.target.value)} rows={6} maxLength={6000} required aria-label={t('check_paste')} placeholder={t('check_paste')}
                className="w-full border-2 border-ink bg-transparent p-4 text-lg placeholder:text-quiet" />
              <button disabled={busy || !pasted.trim()} className={`mt-4 ${strong}`}>{t('check_go')}</button>
            </form>
          )}
        </div>
        {busy && <p role="status" className="reading mt-8 text-xl font-semibold">{t('check_working')}</p>}
        {error && <p role="alert" className="mt-6 text-lg font-semibold text-alarm">{t(error)}</p>}
        <p className="mt-10 border-t border-rule pt-5 text-base text-quiet">{t('check_privacy')}</p>
      </>}

      {result && <>
        <div className={`mt-8 px-6 py-8 text-paper sm:px-8 ${result.level === 'strong' ? 'bg-alarm' : 'bg-ink'}`}>
          <h1 ref={heading} tabIndex={-1} className="text-3xl outline-none sm:text-5xl" data-testid="check-verdict">{t(`check_${result.level}`)}</h1>
          {result.why && <p lang={language} className="mt-5 text-xl leading-relaxed">{result.why}</p>}
        </div>

        {result.signs.length > 0 && <section className="mt-12">
          <h2 className="text-2xl">{t('check_signs')}</h2>
          <ul className="mt-4 border-t border-rule">
            {result.signs.map((s) => (
              <li key={s.name} className="flex items-baseline justify-between gap-4 border-b border-rule py-4">
                <span className="text-xl font-semibold">{t(`sign_${s.name}`)}</span>
                <span className="shrink-0 text-base tabular-nums text-quiet">{t('sure', { p: s.p > 0.99 ? '>99%' : `${Math.round(s.p * 100)}%` })}</span>
              </li>
            ))}
          </ul>
        </section>}

        <section className="mt-12 border-l-4 border-calm pl-6">
          <h2 className="text-2xl">{t('check_todo')}</h2>
          <ol className="mt-4 space-y-3 text-xl">
            {(['check_do_1', 'check_do_2', 'check_do_3'] as const).map((k, i) => <li key={k} className="flex gap-4"><span className="font-head text-quiet">{i + 1}</span>{t(k)}</li>)}
          </ol>
          <p className="mt-5">{t('helpline')}</p>
        </section>

        <div className="mt-12 grid gap-4">
          <button onClick={listen} className={outline}>{t('check_listen')}</button>
          {result.level !== 'none' && <button onClick={() => onPractise(result.drill)} className={strong}>{t('check_practise')}</button>}
          {onHelp && result.level !== 'none' && <button onClick={onHelp} className={outline}>{t('help_link')}</button>}
          <button onClick={() => { setResult(null); setPasted('') }} className={outline}>{t('check_another')}</button>
        </div>
        {error && <p role="alert" className="mt-6 font-semibold text-alarm">{t(error)}</p>}
        <details className="mt-10 border-t border-rule pt-4">
          <summary className="min-h-11 cursor-pointer font-semibold">{t('check_read')}</summary>
          <p className="mt-3 whitespace-pre-line text-quiet">{result.text}</p>
        </details>
      </>}
    </main>
  )
}
