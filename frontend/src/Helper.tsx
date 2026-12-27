import { useEffect, useRef, useState } from 'react'
import type { ConversationAgent } from '@sarvam/voice-agents-sdk/browser'
import { EnglishToggle } from './Consent'
import { helperRoute, problem } from './drivers'
import { load, translator, type Key, type Language, type T, type Ui } from './i18n'
import Waveform from './Waveform'

const CAP = 300
const NAMES: Record<Language, string> = {
  'hi-IN': 'Hindi', 'bn-IN': 'Bengali', 'ta-IN': 'Tamil', 'te-IN': 'Telugu', 'mr-IN': 'Marathi', 'gu-IN': 'Gujarati', 'kn-IN': 'Kannada', 'ml-IN': 'Malayalam', 'pa-IN': 'Punjabi', 'od-IN': 'Odia', 'en-IN': 'English',
}
type Line = { who: 'helper' | 'you'; text: string }
/** Long numbers never reach the screen, even if somebody says one. */
const hide = (text: string) => text.replace(/\p{Nd}(?:[\s-]?\p{Nd}){5,}/gu, '••••••')

/** Somebody has just had a worrying call. A calm voice asks what happened and says what to do next. */
export default function Helper({ t, language, english, onEnglish, onBack }: { t: T; language: Language; english: boolean; onEnglish(v: boolean): void; onBack(): void }) {
  const [phase, setPhase] = useState<'before' | 'connecting' | 'live' | 'after'>('before')
  const [lines, setLines] = useState<Line[]>([])
  const [sound, setSound] = useState<AnalyserNode | null>(null)
  const [left, setLeft] = useState(CAP)
  const [error, setError] = useState<Key | null>(null)
  const agent = useRef<ConversationAgent | null>(null)
  const gone = useRef(false)

  const hangUp = () => { const a = agent.current; agent.current = null; void a?.stop().catch(() => {}) }
  useEffect(() => { gone.current = false; return () => { gone.current = true; hangUp() } }, [])
  useEffect(() => {
    if (phase !== 'live') return
    const from = performance.now()
    const id = setInterval(() => {
      const now = Math.max(0, CAP - Math.floor((performance.now() - from) / 1000))
      setLeft(now)
      if (!now) hangUp()
    }, 250)
    return () => clearInterval(id)
  }, [phase])

  const start = async () => {
    setPhase('connecting')
    setError(null)
    setLines([])
    setLeft(CAP)
    const failed = (key: Key) => { hangUp(); if (!gone.current) { setError(key); setPhase('before') } }
    try { (await navigator.mediaDevices.getUserMedia({ audio: true })).getTracks().forEach((track) => track.stop()) } catch { return failed('mic_error') }
    try {
      const own = language.slice(0, 2) as Ui
      const [sdk] = await Promise.all([import('@sarvam/voice-agents-sdk/browser'), load(own)])
      if (gone.current) return
      const hello = translator(own)('help_hello')
      const audio = new sdk.BrowserAudioInterface(16000)
      const call = new sdk.ConversationAgent({
        ...helperRoute(),
        apiKey: '', // our server adds the key
        audioInterface: audio,
        config: {
          org_id: 'teeka', workspace_id: 'teeka', app_id: 'helper', // the server fills in the real ones
          user_identifier: 'visitor', user_identifier_type: 'custom', interaction_type: sdk.InteractionType.CALL,
          input_sample_rate: 16000, output_sample_rate: 16000,
          initial_language_name: NAMES[language] as never, initial_bot_message: hello,
        },
        transcriptCallback: async (m) => {
          const who = String(m.role) === 'user' ? 'you' : 'helper'
          if (m.content?.trim()) setLines((all) => [...all, { who, text: hide(m.content) }])
        },
        // The helper can end the call too. The SDK then leaves the microphone on, so always hang up here.
        endCallback: async () => { hangUp(); if (!gone.current) setPhase((p) => (p === 'live' ? 'after' : p)) },
      })
      agent.current = call
      await call.start()
      if (!(await call.waitForConnect(15))) return failed('connect_error')
      if (gone.current) return hangUp()
      // The SDK plays the voice itself, so listen in on its output for the waveform.
      const { playbackContext, outputGainNode } = audio as unknown as { playbackContext?: AudioContext; outputGainNode?: GainNode }
      if (playbackContext && outputGainNode) {
        const analyser = playbackContext.createAnalyser()
        analyser.fftSize = 512
        outputGainNode.connect(analyser)
        setSound(analyser)
      }
      setLines((all) => [{ who: 'helper', text: hello }, ...all]) // spoken first, but Sarvam sends no text for it
      setPhase('live')
    } catch (e) {
      failed((e as Error).name === 'RateLimitError' ? 'help_limit' : problem(e))
    }
  }

  const helper = lines.findLast((l) => l.who === 'helper')
  const mine = lines.at(-1)?.who === 'you' ? lines.at(-1) : undefined

  if (phase === 'connecting' || phase === 'live')
    return (
      <div className="on-dark flex min-h-dvh flex-col bg-calm text-paper">
        <p className="bg-ink px-4 py-3 text-center text-lg font-semibold">{t('help_banner')}</p>
        <main className="mx-auto flex w-full max-w-xl flex-1 flex-col items-center px-6 pb-10 pt-[8vh] text-center">
          <h1 className="text-3xl sm:text-4xl">{t('help_title')}</h1>
          <p className="mt-2 text-lg text-paper/85">{phase === 'connecting' ? t('connecting') : <><span className="tabular-nums">{Math.floor(left / 60)}:{String(left % 60).padStart(2, '0')}</span> {t('time_left')}</>}</p>
          <Waveform stream={sound} pretend={false} />
          <div aria-live="polite" className="mt-8 flex w-full flex-1 flex-col justify-center" lang={language}>
            {helper && <p className="text-2xl font-semibold leading-relaxed" data-testid="helper-line">{helper.text}</p>}
            {mine && <p className="mt-6 border-t border-paper/25 pt-4 text-paper/90">{t('you')}: {mine.text}</p>}
          </div>
          <button onClick={() => { hangUp(); setPhase(phase === 'live' ? 'after' : 'before') }} className="sticky bottom-4 mt-8 min-h-16 w-full rounded-full bg-paper px-6 text-2xl font-semibold text-ink hover:brightness-95">{t('help_end')}</button>
        </main>
      </div>
    )

  const after = phase === 'after'
  return (
    <main className="mx-auto max-w-2xl px-6 pb-24 pt-10">
      <header className="flex flex-wrap items-center justify-between gap-x-6">
        <button onClick={onBack} className="min-h-11 underline underline-offset-4">← {t('back')}</button>
        <EnglishToggle on={english} set={onEnglish} t={t} />
      </header>
      <h1 className="mt-10 text-4xl sm:text-5xl">{t(after ? 'check_todo' : 'help_title')}</h1>
      {!after && <p className="mt-4 text-xl text-quiet">{t('help_intro')}</p>}

      <a href="tel:1930" className="mt-8 block rounded-2xl border-2 border-alarm px-5 py-4 text-lg font-semibold text-alarm hover:bg-alarm hover:text-paper">{t('help_1930')}</a>

      {after
        ? <ol className="mt-8 space-y-3 text-xl">
            {(['check_do_1', 'check_do_2', 'check_do_3'] as const).map((k, i) => <li key={k} className="flex gap-4"><span className="font-head text-quiet">{i + 1}</span>{t(k)}</li>)}
          </ol>
        : <ul className="mt-8 list-disc space-y-3 pl-6 text-lg">
            <li>{t('help_ai')}</li><li>{t('help_numbers')}</li><li>{t('help_data')}</li>
          </ul>}

      {error && <p role="alert" className="mt-8 text-lg font-semibold text-alarm">{t(error)}</p>}
      <button onClick={() => void start()} className={`mt-10 min-h-16 w-full rounded-full px-6 text-2xl font-semibold ${after ? 'border-2 border-ink hover:bg-ink/5' : 'bg-calm text-paper hover:brightness-115'}`}>{t(after ? 'help_again' : 'help_start')}</button>
    </main>
  )
}
