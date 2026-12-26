import { useEffect, useState } from 'react'
import { api } from './drivers'
import type { Language, T } from './i18n'
import type { Scenario } from './types'

type Scam = { name: string; how: string; giveaway: string; url: string; title: string; date: string; drill: Scenario | null }

/** New strains: what officials are warning about now. The section stays away if the list cannot be loaded. */
export default function Now({ t, language, english, onPractise }: { t: T; language: Language; english: boolean; onPractise(s: Scenario): void }) {
  const [list, setList] = useState<{ checked: number; scams: Scam[] } | null>(null)
  const code = english ? 'en-IN' : language
  useEffect(() => {
    let current = true
    api<{ checked: number; scams: Scam[] }>(`/scams?language=${code}`).then((l) => { if (current) setList(l) }, () => {})
    return () => { current = false }
  }, [code])
  if (!list?.scams.length) return null
  const day = (d: Date) => d.toLocaleDateString(code, { day: 'numeric', month: 'long' })
  return (
    <section aria-labelledby="now" className="mt-12">
      <h2 id="now" className="text-3xl">{t('now_title')}</h2>
      <p className="mt-2 text-base text-quiet">{t('now_intro')} {t('now_checked', { date: day(new Date(list.checked * 1000)) })}</p>
      <div className="mt-5 border-t-2 border-ink" data-testid="now">
        {list.scams.map((s) => (
          <details key={s.url + s.name} className="group border-b border-rule">
            <summary className="flex min-h-14 cursor-pointer list-none items-center justify-between gap-4 py-3 text-xl font-semibold [&::-webkit-details-marker]:hidden">
              {s.name}<span aria-hidden="true" className="text-2xl transition-transform group-open:rotate-45">+</span>
            </summary>
            <div className="pb-6">
              <p>{s.how}</p>
              <p className="mt-4 border-l-4 border-calm pl-4"><span className="block text-base text-quiet">{t('now_giveaway')}</span><span className="font-semibold">{s.giveaway}</span></p>
              <div className="mt-4 flex flex-wrap items-center gap-x-6 gap-y-2">
                {s.drill && <button onClick={() => onPractise(s.drill!)} className="min-h-12 rounded-full bg-ink px-5 font-semibold text-paper hover:bg-ink/85">{t('check_practise')}</button>}
                <a href={s.url} target="_blank" rel="noreferrer" title={s.title} className="flex min-h-11 items-center text-base underline underline-offset-4">{t('now_source')}: {new URL(s.url).hostname.replace('www.', '')}{s.date && `, ${day(new Date(s.date))}`} ↗</a>
              </div>
            </div>
          </details>
        ))}
      </div>
    </section>
  )
}
