import { EnglishToggle } from './Consent'
import type { T } from './i18n'

/** What a parent sees first when they open the link: who it is from, what it is, and that asking first is right. */
export default function Invited({ t, english, onEnglish, onStart }: { t: T; english: boolean; onEnglish(v: boolean): void; onStart(): void }) {
  return (
    <main className="mx-auto max-w-2xl px-5 pb-16 pt-6">
      <header className="flex flex-wrap items-center justify-between gap-x-6">
        <p className="font-head text-2xl font-semibold">Teeka</p>
        <EnglishToggle on={english} set={onEnglish} t={t} />
      </header>
      <h1 className="mt-8 text-4xl sm:text-5xl">{t('invited_title')}</h1>
      <p className="mt-6 text-xl">{t('invited_intro')}</p>
      <p className="mt-4 text-xl">{t('invited_private')}</p>
      <p className="mt-6 border-l-4 border-calm pl-4 text-xl font-semibold">{t('invited_ask')}</p>
      <button onClick={onStart} data-testid="invited-start" className="mt-10 min-h-16 w-full rounded-full bg-calm px-6 py-4 text-2xl font-semibold text-paper hover:brightness-115">{t('invited_start')}</button>
    </main>
  )
}
