import { useEffect, useRef, useState } from 'react'
import type { Key, Language, T } from './i18n'
import type { CallDriver, Report } from './types'
import Waveform from './Waveform'

type Phase = 'ringing' | 'connecting' | 'live' | 'ending' | 'failed'
type Caption = { who: 'caller' | 'you' | 'guide'; text: string; en: string | null; turn: number }

const CAP = 180

export default function Call({ t, language, driver, mock, answered, typing, onReport, onLeave }: {
  t: T; language: Language; driver: CallDriver; mock: boolean; answered?: boolean; typing?: boolean; onReport(r: Report): void; onLeave(): void
}) {
  const [phase, setPhase] = useState<Phase>(answered ? 'connecting' : 'ringing')
  const [captions, setCaptions] = useState<Caption[]>([])
  const [left, setLeft] = useState(CAP)
  const [audio, setAudio] = useState<MediaStream | AnalyserNode | null>(null)
  const [error, setError] = useState<Key | null>(null)
  const [code, setCode] = useState<string | null>(null)
  const [credit, setCredit] = useState(false) // the scammer's fake “money received” message
  const [typed, setTyped] = useState('')
  const over = useRef(false)

  useRingtone(phase === 'ringing')
  useEffect(() => () => driver.close(), [driver])
  useEffect(() => {
    if (phase !== 'live') return
    const from = performance.now()
    const id = setInterval(() => setLeft(Math.max(0, CAP - Math.floor((performance.now() - from) / 1000))), 250)
    return () => clearInterval(id)
  }, [phase])

  const answer = () => {
    setPhase('connecting')
    driver.connect({
      connected: () => setPhase((p) => (p === 'connecting' ? 'live' : p)),
      audio: setAudio,
      event: (e) => {
        if (e.type === 'caller') setCaptions((c) => [...c, { who: 'caller', text: e.text, en: e.en, turn: e.turn }])
        if (e.type === 'user') setCaptions((c) => [...c, { who: 'you', text: e.text, en: null, turn: e.turn }])
        if (e.type === 'sms') setCode(e.code)
        if (e.type === 'credit') setCredit(true)
        if (e.type === 'subtitle') setCaptions((c) => {
          const who = e.who === 'user' ? 'you' : 'caller'
          const at = c.findLastIndex((x) => x.who === who && x.turn === e.turn)
          return c.map((x, i) => (i === at ? { ...x, en: e.en } : x))
        })
        if (e.type === 'ending') {
          setPhase('ending')
          setCaptions((c) => [...c, { who: 'guide', text: e.text, en: e.en, turn: -1 }])
        }
      },
      over: async () => {
        if (over.current) return
        over.current = true
        setPhase('ending')
        try { onReport(await driver.report()) } catch { setError('connect_error'); setPhase('failed') }
      },
      failed: (key) => { setError(key); setPhase('failed') },
    })
  }

  // On the public page the visitor has already pressed "answer", so do not ask twice.
  useEffect(() => {
    if (answered) answer()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  const guide = captions.find((c) => c.who === 'guide')
  const last = guide ?? captions.findLast((c) => c.who === 'caller')
  const mine = !guide && captions.at(-1)?.who === 'you' ? captions.at(-1) : undefined
  const calm = phase === 'ending'
  // On a small phone the newest words would sit under the buttons, so bring them up.
  const words = useRef<HTMLDivElement>(null)
  useEffect(() => { words.current?.scrollIntoView({ block: 'nearest' }) }, [last?.text, last?.en, mine?.text, mine?.en])

  return (
    <div className={`on-dark flex min-h-dvh flex-col text-paper transition-colors duration-700 ${calm ? 'bg-calm' : 'bg-ink'}`}>
      <p className={`sticky top-0 z-10 px-4 py-3 text-center text-lg font-semibold ${calm ? 'bg-ink' : 'bg-alarm'}`}>{t('banner')}</p>

      <main className="mx-auto flex w-full max-w-xl flex-1 flex-col items-center px-6 pb-10 pt-[6vh] text-center">
        <p className="text-lg text-paper/75">
          {phase === 'ringing' && t('incoming')}
          {phase === 'connecting' && t('connecting')}
          {phase === 'live' && <><span className="tabular-nums text-paper" data-testid="timer">{Math.floor(left / 60)}:{String(left % 60).padStart(2, '0')}</span> {t('time_left')}</>}
          {phase === 'ending' && t('ended')}
        </p>
        {!calm && <h1 className="mt-2 text-4xl">{t('unknown')}</h1>}

        {phase === 'ringing' ? (
          <div className="ringing mt-[8vh] grid size-32 place-items-center rounded-full bg-paper/12"><Handset className="size-14" /></div>
        ) : phase !== 'failed' && <Waveform small={code !== null || credit} stream={audio} pretend={mock && phase === 'live' && captions.at(-1)?.who === 'caller'} />}

        {credit && phase === 'live' && (
          <section role="status" data-testid="credit" className="sms-in mt-4 w-full rounded-2xl bg-paper px-5 py-4 text-left text-ink">
            <p className="flex flex-wrap items-baseline justify-between gap-x-4 text-base">
              <span className="font-semibold">{t('credit_from')}</span>
              <span className="font-semibold text-alarm">{t('sms_practice')}</span>
            </p>
            <p className="mt-2 text-xl font-semibold leading-snug">{t('credit_text')}</p>
          </section>
        )}

        {code && phase === 'live' && (
          <section role="status" data-testid="sms" className="sms-in mt-4 w-full rounded-2xl bg-paper px-5 py-4 text-left text-ink">
            <p className="flex flex-wrap items-baseline justify-between gap-x-4 text-base">
              <span className="font-semibold">{t('sms_from')}</span>
              <span className="font-semibold text-alarm">{t('sms_practice')}</span>
            </p>
            <p className="mt-2 text-3xl font-semibold tabular-nums tracking-widest">{code}</p>
            <p className="mt-1 text-lg leading-snug">{t('sms_text')}</p>
          </section>
        )}

        <div aria-live="polite" className="mt-6 flex w-full flex-1 flex-col justify-center">
          <div ref={words} className="scroll-mb-48 scroll-mt-20">
          {last && <p lang={language} className="text-2xl font-semibold leading-relaxed">{last.text}</p>}
          {last?.en && <p lang="en" className="mt-3 text-lg text-paper/75">{last.en}</p>}
          {mine && (
            <div className="mt-6 border-t border-paper/20 pt-4 text-paper/85">
              <p lang={language}>{t('you')}: {mine.text}</p>
              {mine.en && <p lang="en" className="text-base text-paper/70">{mine.en}</p>}
            </div>
          )}
          </div>
          {calm && <p role="status" className="mt-8 text-paper/80">{t('preparing_report')}</p>}
          {error && <p role="alert" className="text-xl">{t(error)}</p>}
        </div>

        {phase === 'ringing' && (
          <div className="mb-[6vh] flex w-full justify-between px-4 sm:px-14">
            <RoundButton label={t('decline')} className="bg-alarm" onClick={onLeave}><Handset className="size-9 rotate-[135deg]" /></RoundButton>
            <RoundButton label={t('accept')} className="bg-calm" onClick={answer} autoFocus><Handset className="size-9" /></RoundButton>
          </div>
        )}
        {phase === 'live' && ( // sticky: the way to answer and the way out stay on screen, however much is above them
          <div className="sticky bottom-0 z-10 mt-6 w-full bg-ink pb-4 pt-3">
            {driver.say && <form className="mb-4 flex w-full gap-2" onSubmit={(e) => { e.preventDefault(); if (typed.trim()) driver.say!(typed.trim()); setTyped('') }}>
              <input value={typed} onChange={(e) => setTyped(e.target.value)} autoFocus={typing} maxLength={300} autoComplete="off" enterKeyHint="send" lang={language} aria-label={t('type_reply')} placeholder={t('type_reply')}
                className="min-h-13 min-w-0 flex-1 rounded-xl border-2 border-paper/45 bg-transparent px-4 text-lg placeholder:text-paper/65 focus:border-paper" />
              <button disabled={!typed.trim()} className="min-h-13 rounded-xl bg-paper px-5 text-lg font-semibold text-ink disabled:bg-paper/25 disabled:text-paper/70">{t('type_send')}</button>
            </form>}
            <button onClick={driver.stop} className="w-full bg-alarm px-6 py-5 text-2xl font-semibold hover:brightness-110">{t('stop')}</button>
          </div>
        )}
        {(phase === 'failed' || phase === 'connecting') && (
          <button onClick={onLeave} className="mt-8 w-full border-2 border-paper px-6 py-4 text-xl font-semibold">{t(phase === 'failed' ? 'again' : 'stop')}</button>
        )}
      </main>
    </div>
  )
}

function RoundButton({ label, className, children, ...rest }: { label: string; className: string } & React.ButtonHTMLAttributes<HTMLButtonElement>) {
  return (
    <button {...rest} className="flex flex-col items-center gap-3 text-lg">
      <span className={`grid size-20 place-items-center rounded-full ${className}`}>{children}</span>
      {label}
    </button>
  )
}

const Handset = ({ className }: { className: string }) => (
  <svg viewBox="0 0 24 24" className={className} fill="currentColor" aria-hidden="true">
    <path d="M6.6 10.8a15 15 0 0 0 6.6 6.6l2.2-2.2a1 1 0 0 1 1-.25 11.4 11.4 0 0 0 3.6.57 1 1 0 0 1 1 1V20a1 1 0 0 1-1 1A17 17 0 0 1 3 4a1 1 0 0 1 1-1h3.5a1 1 0 0 1 1 1c0 1.25.2 2.45.57 3.57a1 1 0 0 1-.25 1z" />
  </svg>
)

/** The Indian ringing cadence: 0.4 s on, 0.2 off, 0.4 on, 2 off. */
function useRingtone(on: boolean) {
  useEffect(() => {
    if (!on) return
    const context = new AudioContext()
    const gain = context.createGain()
    gain.gain.value = 0
    gain.connect(context.destination)
    const tones = [400, 450].map((f) => { const o = context.createOscillator(); o.frequency.value = f; o.connect(gain); o.start(); return o })
    for (let i = 0; i < 40; i++) {
      for (const at of [i * 3, i * 3 + 0.6]) {
        gain.gain.setValueAtTime(0.09, context.currentTime + at)
        gain.gain.setValueAtTime(0, context.currentTime + at + 0.4)
      }
    }
    return () => { tones.forEach((o) => o.stop()); void context.close() }
  }, [on])
}
