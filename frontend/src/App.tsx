import { useEffect, useState } from 'react'
import Call from './Call'
import Consent, { type Choice } from './Consent'
import Hosted from './Hosted'
import { api, liveCall, replayCall, type Golden } from './drivers'
import { translator, type Language, type Ui } from './i18n'
import ReportPage from './Report'
import type { CallDriver, Report } from './types'

const HOSTED = import.meta.env.VITE_HOSTED === '1'

type Screen =
  | { at: 'consent' }
  | { at: 'call'; driver: CallDriver; mock: boolean }
  | { at: 'report'; report: Report; replay: boolean }

export default function App() {
  const [language, setLanguage] = useState<Language>('hi-IN')
  const [english, setEnglish] = useState(HOSTED)
  const [screen, setScreen] = useState<Screen>({ at: 'consent' })
  const [demo, setDemo] = useState<Golden | null>(null)
  const isDemo = location.pathname.replace(/\/$/, '') === '/demo'

  const ui: Ui = english ? 'en' : (language.slice(0, 2) as Ui)
  const t = translator(ui)

  useEffect(() => { document.documentElement.lang = ui }, [ui])
  useEffect(() => { scrollTo(0, 0) }, [screen.at])

  const playDemo = async (reportOnly = location.hash === '#report') => {
    const golden: Golden = demo ?? await fetch('/replay/golden.json').then((r) => r.json())
    setDemo(golden)
    setLanguage(golden.report.language)
    // /demo#report opens the sample report directly
    if (reportOnly) return setScreen({ at: 'report', report: golden.report, replay: true })
    setScreen({ at: 'call', driver: replayCall(golden), mock: golden.placeholder })
  }
  useEffect(() => {
    if (isDemo) void playDemo()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  const start = async ({ sid, persona }: Choice) => {
    await api(`/sessions/${sid}/consent`, 'POST', { agreed: true })
    setScreen({ at: 'call', driver: liveCall(sid, persona), mock: !!persona })
  }
  const home = () => {
    if (isDemo) history.replaceState(null, '', '/')
    setScreen({ at: 'consent' })
  }

  if (screen.at === 'call')
    return <Call t={t} language={language} driver={screen.driver} mock={screen.mock}
      onReport={(report) => setScreen({ at: 'report', report, replay: !!demo && report.id === demo.report.id })} onLeave={home} />
  if (screen.at === 'report')
    return <ReportPage t={t} english={english} onEnglish={setEnglish} report={screen.report} replay={screen.replay} onAgain={home} />
  if (isDemo && location.pathname.startsWith('/demo')) return null
  if (HOSTED) return <Hosted onDemo={() => void playDemo(false)} onReport={() => void playDemo(true)} />
  return <Consent t={t} language={language} onLanguage={setLanguage} english={english} onEnglish={setEnglish} onStart={start} onDemo={() => void playDemo(false)} />
}
