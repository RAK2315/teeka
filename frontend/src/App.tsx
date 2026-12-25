import { useEffect, useRef, useState } from 'react'
import Call from './Call'
import Check from './Check'
import Consent, { type Choice } from './Consent'
import Hosted from './Hosted'
import { api, liveCall, replayCall, type Golden } from './drivers'
import { translator, type Language, type Ui } from './i18n'
import ReportPage from './Report'
import type { CallDriver, Report, Scenario } from './types'

const HOSTED = import.meta.env.VITE_HOSTED === '1'

type Screen =
  | { at: 'consent'; first?: Scenario }
  | { at: 'check' }
  | { at: 'call'; driver: CallDriver; mock: boolean; answered?: boolean }
  | { at: 'report'; report: Report; replay: boolean; note?: string }

export default function App() {
  const [language, setLanguage] = useState<Language>('hi-IN')
  const [english, setEnglish] = useState(HOSTED)
  const [screen, setScreen] = useState<Screen>({ at: 'consent' })
  const [demo, setDemo] = useState<Golden | null>(null)
  const loading = useRef(false)
  const isDemo = location.pathname.replace(/\/$/, '') === '/demo'

  const ui: Ui = english ? 'en' : (language.slice(0, 2) as Ui)
  const t = translator(ui)

  useEffect(() => { document.documentElement.lang = ui }, [ui])
  useEffect(() => { scrollTo(0, 0) }, [screen.at])

  // golden: the parent gives in. held: the parent holds firm.
  const playDemo = async (reportOnly = location.hash === '#report', name = new URLSearchParams(location.search).get('call') === 'held' ? 'held' : 'golden') => {
    if (loading.current) return // a second click while the first is still loading would restart the call
    loading.current = true
    const golden: Golden = await fetch(`/replay/${name}.json`).then((r) => r.json()).finally(() => { loading.current = false })
    setDemo(golden)
    setLanguage(golden.report.language)
    // /demo#report opens the sample report directly
    if (reportOnly) return setScreen({ at: 'report', report: golden.report, replay: true, note: golden.note })
    setScreen({ at: 'call', driver: replayCall(golden), mock: golden.placeholder, answered: HOSTED && !isDemo })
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
    return <Call t={t} language={language} driver={screen.driver} mock={screen.mock} answered={screen.answered}
      onReport={(report) => { const replay = !!demo && report.id === demo.report.id; setScreen({ at: 'report', report, replay, note: replay ? demo.note : undefined }) }} onLeave={home} />
  if (screen.at === 'report')
    return <ReportPage t={t} english={english} onEnglish={setEnglish} report={screen.report} replay={screen.replay} note={screen.note} onAgain={home} onRetry={(sid) => start({ sid, persona: screen.report.mock ? 'resistant' : undefined })} />
  if (isDemo && location.pathname.startsWith('/demo')) return null
  if (HOSTED) return <Hosted onPlay={(name, report) => void playDemo(report, name)} />
  if (screen.at === 'check')
    return <Check t={t} language={language} english={english} onEnglish={setEnglish} onBack={home} onPractise={(first) => setScreen({ at: 'consent', first })} />
  return <Consent t={t} language={language} onLanguage={setLanguage} english={english} onEnglish={setEnglish} first={screen.first} onStart={start} onDemo={() => void playDemo(false, 'golden')} onCheck={() => setScreen({ at: 'check' })} />
}
