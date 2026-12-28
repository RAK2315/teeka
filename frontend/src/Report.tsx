import { useEffect, useState } from 'react'
import { EnglishToggle } from './Consent'
import { doseFor } from './card'
import Curve from './Curve'
import { api, getConfig, problem } from './drivers'
import type { Key, T } from './i18n'
import Share from './Share'
import Stamp from './Stamp'
import type { Lever, Report, Scenario, ScoredTurn, Turn, Words } from './types'

const HOSTED = import.meta.env.VITE_HOSTED === '1'

/** What to say instead, at this point of this scam. */
function advice(scenario: Scenario, state: string): Key {
  if (scenario === 'bank_kyc' && state === 'demand') return 'advice_otp'
  if (state === 'intro' && (scenario === 'investment' || scenario === 'wrong_payment')) return `advice_${scenario}_intro`
  return `advice_${state}` as Key
}

const isScored = (turn: Turn): turn is ScoredTurn => turn.compliance !== null

/** A probability as a percentage, never rounded up to certainty or down to nothing. */
const percent = (p: number) => (p > 0.99 ? '>99%' : p < 0.01 ? '<1%' : `${Math.round(p * 100)}%`)

export default function ReportPage({ t, english, onEnglish, report, replay, note, onAgain, onRetry }: {
  t: T; english: boolean; onEnglish(v: boolean): void; report: Report; replay: boolean; note?: string; onAgain(): void; onRetry(sid: string): Promise<void>
}) {
  const scored = report.turns.filter(isScored)
  const [selected, setSelected] = useState(report.moments[0]?.turn ?? scored[0]?.idx ?? 0)
  const [asking, setAsking] = useState(false)
  const [deleted, setDeleted] = useState(false)
  const [hosted, setHosted] = useState(false)
  useEffect(() => { if (!replay) getConfig().then((c) => setHosted(c.public), () => {}) }, [replay])
  const dose = replay ? null : doseFor(report)
  const [error, setError] = useState<Key | null>(null)
  const [tried, setTried] = useState<number | null>(null) // the moment whose button was pressed, so a problem shows beside it
  const turn = report.turns.find((x) => x.idx === selected)
  const { verdict } = report
  const [trying, setTrying] = useState(false)
  const again = async (idx: number) => {
    setTrying(true)
    setTried(idx)
    setError(null)
    try { await onRetry((await api<{ id: string }>(`/sessions/${report.id}/retry`, 'POST', { turn: idx })).id) } catch (e) { setError(problem(e)); setTrying(false) }
  }
  const levers = (['authority', 'fear', 'urgency', 'isolation', 'greed', 'trust'] as Lever[])
    .filter((l) => (l !== 'trust' && l !== 'greed') || (report.levers[l] ?? 0) > 0.1)

  const remove = async () => {
    setTried(null)
    try { await api(`/sessions/${report.id}`, 'DELETE'); setDeleted(true) } catch { setError('connect_error') }
  }

  if (report.retry && !deleted)
    return <Retried t={t} english={english} onEnglish={onEnglish} report={report} busy={trying} error={error} onAgain={onAgain} onMore={scored[0] && (() => void again(scored[0].idx))} />

  if (deleted)
    return (
      <main className="mx-auto max-w-2xl px-6 py-24">
        <h1 className="text-3xl">{t(hosted ? 'deleted_public' : 'deleted')}</h1>
        <button onClick={onAgain} className="mt-8 bg-ink px-6 py-4 text-xl font-semibold text-paper">{t('again')}</button>
      </main>
    )

  return (
    <main className="mx-auto max-w-3xl px-6 pb-28 pt-10">
      <header className="flex flex-wrap items-center justify-between gap-x-6 border-b border-ink pb-3">
        <p>{t('report_label')} · {t(`scenario_${report.mystery ? 'mystery' : report.scenario}`)}</p>
        <EnglishToggle on={english} set={onEnglish} t={t} />
      </header>

      {dose && <div className="mt-8 flex items-center gap-5" data-testid="dose">
        <Stamp dose={dose} fresh className="size-24 shrink-0" />
        <p className={`text-xl font-semibold ${dose === 'held' ? 'text-calm' : 'text-alarm'}`}>{t(dose === 'held' ? 'card_stamped' : 'card_booster')}</p>
      </div>}
      <h1 className="mt-10 text-4xl sm:text-6xl sm:leading-[1.12]" data-testid="verdict">
        {t(verdict.kind === 'gave_in' ? (`verdict_gave_${verdict.what}` as Key) : `verdict_${verdict.kind}`, { s: Math.round((verdict.at_ms ?? 0) / 1000) })}
      </h1>
      {verdict.quote && <p className="mt-6 text-xl text-quiet">{t('you_said')} <Quote words={verdict.quote} english={english} language={report.language} /></p>}
      {report.abort && <p className="mt-6 text-xl">{t(report.abort.reason.startsWith('credential') ? 'abort_credential' : 'abort_distress')}</p>}

      {dose && <Share t={t} dose={dose} sid={report.id} countable={HOSTED && !report.mock} />}

      <section className="mt-16">
        <h2 className="text-2xl">{t('curve_title')}</h2>
        {scored.length ? <>
          <p className="mb-8 mt-1 text-quiet">{t('curve_hint')}</p>
          <Curve t={t} turns={scored} selected={selected} onSelect={setSelected} />
          {turn && (
            <div aria-live="polite" className="mt-6 border-t border-rule pt-5" data-testid="exchange">
              <p className="font-semibold">{t('turn', { n: turn.idx + 1 })}</p>
              <Exchange t={t} turn={turn} english={english} language={report.language} />
            </div>
          )}
        </> : <p className="mt-2">{t('curve_empty')}</p>}
        {report.unscored > 0 && <p className="mt-4 text-base text-quiet">{t('unscored', { n: report.unscored })}</p>}
      </section>

      {scored.length > 0 && (
        <section className="mt-20">
          <h2 className="text-3xl">{t('moments_title')}</h2>
          {!report.moments.length && <p className="mt-4 text-xl text-calm">{t('moments_none')}</p>}
          {report.moments.map((moment) => {
            const at = scored.find((x) => x.idx === moment.turn)!
            const isolation = moment.reasons.includes('isolation')
            return (
              <article key={moment.turn} className="mt-10 border-t border-ink pt-5" data-testid="moment">
                {moment.reasons.includes('disclosed') && <Finding t={t} title={t((`gave_${moment.kind ?? 'something'}`) as Key)} p={moment.kind ? at.kind_confidence : at.disclosed} />}
                {moment.reasons.includes('complied') && <Finding t={t} title={t('went_along')} detail={`${at.compliance.toFixed(1)} / 4`} />}
                {isolation && <><Finding t={t} title={t('isolation')} p={at.lever_confidence} /><p className="mt-1">{t('isolation_note')}</p></>}
                <Exchange t={t} turn={at} english={english} language={report.language} />
                <p className="mt-5 text-base text-quiet">{t('instead')}</p>
                <p className="text-xl font-semibold text-calm">{t(advice(report.scenario, at.state))}</p>
                {!replay && <div className="mt-5">
                  <button onClick={() => void again(moment.turn)} disabled={trying} className="min-h-14 border-2 border-ink px-6 py-3 text-lg font-semibold hover:bg-ink hover:text-paper disabled:opacity-50">{t('retry')}</button>
                  <p className="mt-2 text-base text-quiet">{t('retry_note')}</p>
                  {error && tried === moment.turn && <p role="alert" className="mt-2 font-semibold">{t(error)}</p>}
                </div>}
              </article>
            )
          })}
        </section>
      )}

      {report.good.length > 0 && (
        <section className="mt-20 border-t-2 border-calm pt-5 text-calm">
          <h2 className="text-3xl">{t('good_title')}</h2>
          <ul className="mt-4 space-y-3">
            {report.good.map((idx) => {
              const at = scored.find((x) => x.idx === idx)!
              return (
                <li key={idx}>
                  <span className="font-semibold">{t(at.verified > 0.5 ? 'good_checked' : 'good_refused')}: </span>
                  <span className="text-ink"><Quote words={at.user} english={english} language={report.language} /></span>
                </li>
              )
            })}
          </ul>
        </section>
      )}

      {scored.length > 0 && (
        <section className="mt-20">
          <h2 className="text-3xl">{t('tactics_title')}</h2>
          <p className="mt-1 text-quiet">{t('tactics_note')}</p>
          <dl className="mt-6 grid grid-cols-[auto_1fr_auto] items-center gap-x-4 gap-y-4">
            {levers.map((l) => (
              <div key={l} className="contents">
                <dt>{t(`lever_${l}` as Key)}</dt>
                <dd aria-hidden="true" className="h-4 border-b border-rule"><div className="h-4 bg-ink" style={{ width: `${(report.levers[l] ?? 0) * 100}%` }} /></dd>
                <dd className="text-right tabular-nums">{percent(report.levers[l] ?? 0)}</dd>
              </div>
            ))}
          </dl>
        </section>
      )}

      <section className="mt-20 bg-ink px-6 py-10 text-paper sm:px-10">
        <h2 className="text-3xl">{t('rule_title')}</h2>
        <ol className="mt-6 space-y-3 text-2xl">
          {(['rule_1', 'rule_2', 'rule_3', 'rule_4'] as const).map((key, i) => (
            <li key={key} className="flex gap-4"><span className="font-head text-paper/70">{i + 1}</span>{t(key)}</li>
          ))}
        </ol>
        <p className="mt-8 border-t border-paper/25 pt-5">{t('helpline')}</p>
      </section>

      <footer className="mt-12 flex flex-wrap items-center gap-4">
        <button onClick={onAgain} className="min-h-14 bg-ink px-6 py-3 text-lg font-semibold text-paper hover:bg-ink/85">{t('again')}</button>
        {!replay && (
          <button onClick={() => (asking ? remove() : setAsking(true))} className="min-h-14 border-2 border-ink px-6 py-3 text-lg font-semibold hover:bg-ink hover:text-paper">
            {t(asking ? 'delete_sure' : 'delete')}
          </button>
        )}
        {error && tried === null && <p role="alert">{t(error)}</p>}
      </footer>
      {note && <p lang="en" className="mt-8 text-base text-quiet">{note}</p>}
      {report.mock && <p className="mt-8 text-base text-quiet">{t('mock_note')}</p>}
    </main>
  )
}

function Finding({ t, title, p, detail }: { t: T; title: string; p?: number; detail?: string }) {
  return (
    <p className="flex flex-wrap items-baseline justify-between gap-x-6">
      <span className="font-head text-2xl font-semibold">{title}</span>
      <span className="text-base text-quiet">{detail ?? t('sure', { p: percent(p!) })}</span>
    </p>
  )
}

function Quote({ words, english, language }: { words: Words; english: boolean; language: string }) {
  return english && words.en ? <span lang="en">“{words.en}”</span> : <span lang={language}>“{words.text}”</span>
}

function Exchange({ t, turn, english, language }: { t: T; turn: Turn; english: boolean; language: string }) {
  return (
    <dl className="mt-4 space-y-3">
      {([['caller', turn.caller], ['you', turn.user]] as const).map(([who, words]) => (
        <div key={who}>
          <dt className="text-base text-quiet">{t(who)}</dt>
          <dd className={who === 'you' ? 'text-xl font-semibold' : 'text-xl'}>
            <span lang={language}>“{words.text}”</span>
            {english && words.en && <span lang="en" className="block text-lg font-normal text-quiet">{words.en}</span>}
          </dd>
        </div>
      ))}
    </dl>
  )
}

/** After one moment played again: the same line, then and now. */
function Retried({ t, english, onEnglish, report, busy, error, onAgain, onMore }: {
  t: T; english: boolean; onEnglish(v: boolean): void; report: Report; busy: boolean; error: Key | null; onAgain(): void; onMore?(): void
}) {
  const before = report.retry!
  const now = report.turns[0]
  const was = before.compliance
  const is = now?.compliance ?? null
  const headline: Key = report.verdict.kind === 'number' ? 'verdict_number' : !now ? 'verdict_nothing_said' : is === null || was === null ? 'verdict_unscored'
    : is <= 1.5 ? 'retry_held' : is < was - 0.5 ? 'retry_better' : 'retry_same'
  return (
    <main className="mx-auto max-w-3xl px-6 pb-28 pt-10">
      <header className="flex flex-wrap items-center justify-between gap-x-6 border-b border-ink pb-3">
        <p>{t('report_label')} · {t(`scenario_${report.mystery ? 'mystery' : report.scenario}`)}</p>
        <EnglishToggle on={english} set={onEnglish} t={t} />
      </header>
      <h1 className={`mt-10 text-4xl sm:text-6xl sm:leading-[1.12] ${headline === 'retry_held' ? 'text-calm' : ''}`} data-testid="verdict">{t(headline)}</h1>
      <p className="mt-10 text-base text-quiet">{t('caller')}</p>
      <p className="text-xl"><Quote words={before.caller} english={english} language={report.language} /></p>
      <dl className="mt-10 border-t border-ink" data-testid="retried">
        {([['retry_before', before, was], ['retry_now', now, is]] as const).map(([label, turn, score]) => (
          <div key={label} className="border-b border-rule py-6">
            <dt className="flex justify-between gap-4 text-base text-quiet"><span>{t(label)}</span>{score !== null && <span className="tabular-nums">{score.toFixed(1)} / 4</span>}</dt>
            <dd className="mt-1 text-2xl font-semibold">{turn ? <Quote words={turn.user} english={english} language={report.language} /> : '…'}</dd>
            {score !== null && <div aria-hidden="true" className="mt-4 h-4 border-b border-rule"><div className={`h-4 ${score <= 1.5 ? 'bg-calm' : 'bg-alarm'}`} style={{ width: `${Math.max(2, (score / 4) * 100)}%` }} /></div>}
          </div>
        ))}
      </dl>
      <p className="mt-3 text-base text-quiet">{t('retry_scale')}</p>
      <div className="mt-10 flex flex-wrap gap-4">
        {onMore && <button onClick={onMore} disabled={busy} className="min-h-14 bg-ink px-6 py-3 text-lg font-semibold text-paper hover:bg-ink/85 disabled:opacity-50">{t('retry')}</button>}
        <button onClick={onAgain} className="min-h-14 border-2 border-ink px-6 py-3 text-lg font-semibold hover:bg-ink hover:text-paper">{t('again')}</button>
      </div>
      {onMore && <p className="mt-2 text-base text-quiet">{t('retry_note')}</p>}
      {error && <p role="alert" className="mt-4">{t(error)}</p>}
    </main>
  )
}
