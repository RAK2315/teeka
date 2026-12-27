import { useState } from 'react'
import type { Dose } from './card'
import type { T } from './i18n'
import { PUBLIC_LINK, whatsapp } from './Invite'

/** After a call: tell the family, and join the public count. Both only when the person presses the button. */
export default function Share({ t, dose, sid, countable }: { t: T; dose: Dose; sid: string; countable: boolean }) {
  const [count, setCount] = useState<'ask' | 'busy' | 'done' | 'failed'>('ask')
  const add = async () => {
    setCount('busy')
    setCount(await fetch(`/api/results?session=${sid}`, { method: 'POST' }).then((r) => (r.ok ? 'done' : 'failed'), () => 'failed' as const))
  }
  return (
    <section className="mt-12 grid gap-8 rounded-2xl border-2 border-ink bg-white/60 px-6 py-7 sm:grid-cols-2" data-testid="share">
      <div>
        <h2 className="text-2xl">{t('share_title')}</h2>
        <p className="mt-2 text-base text-quiet">{t('share_intro')}</p>
        <a href={whatsapp(t(dose === 'held' ? 'share_held' : 'share_booster', { link: PUBLIC_LINK }))} target="_blank" rel="noreferrer" className="mt-4 inline-flex min-h-14 items-center rounded-full bg-calm px-6 text-lg font-semibold text-paper hover:brightness-115">{t('invite_send')}</a>
      </div>
      {countable && <div>
        <h2 className="text-2xl">{t('count_title')}</h2>
        <p className="mt-2 text-base text-quiet">{t('count_intro')}</p>
        {count === 'done'
          ? <p role="status" className="mt-4 text-lg font-semibold text-calm">{t('count_done')}</p>
          : <button onClick={() => void add()} disabled={count === 'busy'} className="mt-4 min-h-14 rounded-full border-2 border-ink px-6 text-lg font-semibold hover:bg-ink hover:text-paper disabled:opacity-50">{t('count_yes')}</button>}
        {count === 'failed' && <p role="alert" className="mt-2 text-base">{t('connect_error')}</p>}
      </div>}
    </section>
  )
}
