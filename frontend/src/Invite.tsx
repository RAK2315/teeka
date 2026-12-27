import { useEffect, useReducer, useState } from 'react'
import { SCENARIOS } from './Home'
import { LANGUAGES, load, translator, type Language, type T, type Ui } from './i18n'
import type { Scenario } from './types'

/** A link only works where the other person can open it, so it always points at the public page. */
const PAGE = import.meta.env.VITE_HOSTED === '1' ? location.origin : 'https://teeka-scam-drill.vercel.app'

export const whatsapp = (text: string) => `https://wa.me/?text=${encodeURIComponent(text)}`
export const PUBLIC_LINK = PAGE

/** Send a practice call to a parent. The link holds a language and a call, and nothing about anybody. */
export default function Invite({ t, language: first }: { t: T; language: Language }) {
  const [language, setLanguage] = useState<Language>(first)
  const [call, setCall] = useState<Scenario>('digital_arrest')
  const [copied, setCopied] = useState(false)
  const [, redraw] = useReducer((n: number) => n + 1, 0)
  const ui = language.slice(0, 2) as Ui
  useEffect(() => { void load(ui).then(redraw, () => {}) }, [ui])
  const message = translator(ui)('invite_message', { link: `${PAGE}/?invite=${ui}&call=${call}` })
  const copy = () => navigator.clipboard.writeText(message).then(() => { setCopied(true); setTimeout(() => setCopied(false), 2500) }, () => {})
  const field = 'mt-1 min-h-14 w-full rounded-lg border-2 border-ink bg-paper px-3 text-lg font-semibold text-ink'
  return (
    <div data-testid="invite">
      <div className="grid gap-4 sm:grid-cols-2">
        <label className="text-base">{t('invite_language')}
          <select name="invite-language" value={language} onChange={(e) => setLanguage(e.target.value as Language)} className={field}>
            {LANGUAGES.map((l) => <option key={l.code} value={l.code} lang={l.code}>{l.name}</option>)}
          </select>
        </label>
        <label className="text-base">{t('invite_call')}
          <select name="invite-call" value={call} onChange={(e) => setCall(e.target.value as Scenario)} className={field}>
            {SCENARIOS.map((s) => <option key={s} value={s}>{t(`scenario_${s}`)}</option>)}
          </select>
        </label>
      </div>
      <p lang={language} data-testid="invite-message" className="mt-5 whitespace-pre-line break-words rounded-2xl rounded-tl-none border border-rule bg-white px-5 py-4 text-lg text-ink">{message}</p>
      <div className="mt-5 flex flex-wrap items-center gap-x-6 gap-y-3">
        <a href={whatsapp(message)} target="_blank" rel="noreferrer" className="flex min-h-14 items-center rounded-full bg-calm px-7 text-lg font-semibold text-paper hover:brightness-115">{t('invite_send')}</a>
        <button onClick={() => void copy()} className="min-h-14 text-lg font-semibold underline underline-offset-4">{t(copied ? 'invite_copied' : 'invite_copy')}</button>
      </div>
    </div>
  )
}
