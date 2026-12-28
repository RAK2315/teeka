import { useEffect, useReducer, useRef, useState } from 'react'
import Call from './Call'
import { doseFor, mark } from './card'
import Check from './Check'
import Consent, { type Choice } from './Consent'
import { api, getConfig, liveCall, replayCall, type Golden } from './drivers'
import Guess from './Guess'
import Helper from './Helper'
import Home, { SCENARIOS } from './Home'
import Hosted from './Hosted'
import { LANGUAGES, load, translator, type Language, type Ui } from './i18n'
import Invited from './Invited'
import ReportPage from './Report'
import type { CallDriver, Report, Scenario } from './types'

const HOSTED = import.meta.env.VITE_HOSTED === '1'

type Screen =
  | { at: 'landing' }
  | { at: 'invited'; scenario: Scenario }
  | { at: 'home'; first?: Scenario }
  | { at: 'consent'; scenario: Scenario }
  | { at: 'check' }
  | { at: 'help' }
  | { at: 'call'; driver: CallDriver; mock: boolean; speaks?: Language; answered?: boolean; typing?: boolean }
  | { at: 'guess'; report: Report }
  | { at: 'report'; report: Report; replay: boolean; note?: string }

// /?invite=ta&call=investment is the link a son or daughter sends. It opens in the parent's language.
const query = new URLSearchParams(location.search)
const invite = LANGUAGES.find((l) => l.code.slice(0, 2) === query.get('invite'))?.code
const invitedTo: Scenario = SCENARIOS.find((s) => s === query.get('call')) ?? 'digital_arrest'

const START: Screen = invite ? { at: 'invited', scenario: invitedTo } : { at: HOSTED && location.hash !== '#card' ? 'landing' : 'home' }

export default function App() {
  const [language, setLanguage] = useState<Language>(invite ?? 'hi-IN')
  const [english, setEnglish] = useState(HOSTED && (!invite || invite === 'en-IN'))
  const [screen, setScreen] = useState<Screen>(START)
  const [demo, setDemo] = useState<Golden | null>(null)
  const [, redraw] = useReducer((n: number) => n + 1, 0)
  const [helper, setHelper] = useState(false)
  const loading = useRef(false)
  const typed = useRef(false) // somebody who typed one call types the next one too
  const isDemo = location.pathname.replace(/\/$/, '') === '/demo'

  const ui: Ui = english ? 'en' : (language.slice(0, 2) as Ui)
  const t = translator(ui)

  useEffect(() => { document.documentElement.lang = ui; void load(ui).then(redraw, () => {}) }, [ui])
  // Every screen starts at its top, except that a link to one section (/#parents) opens there.
  const section = useRef(START.at === 'landing' ? location.hash.slice(1) : '')
  useEffect(() => {
    const to = section.current && document.getElementById(section.current)
    section.current = ''
    if (to) to.scrollIntoView({ behavior: 'instant' })
    else scrollTo(0, 0)
  }, [screen.at])
  // A sleeping server takes a while to wake, so knock as soon as somebody arrives.
  useEffect(() => { if (!isDemo) getConfig().then((c) => setHelper(c.helper), () => {}) }, [isDemo])

  // golden: the parent gives in. held: the parent holds firm.
  const playDemo = async (reportOnly = location.hash === '#report', name = ['held', 'family'].find((n) => n === new URLSearchParams(location.search).get('call')) ?? 'golden') => {
    if (loading.current) return // a second click while the first is still loading would restart the call
    loading.current = true
    const golden: Golden = await fetch(`/replay/${name}.json`).then((r) => r.json()).finally(() => { loading.current = false })
    setDemo(golden)
    // /demo#report opens the sample report directly
    if (reportOnly) return setScreen({ at: 'report', report: golden.report, replay: true, note: golden.note })
    setScreen({ at: 'call', driver: replayCall(golden), mock: golden.placeholder, speaks: golden.report.language, answered: HOSTED && !isDemo })
  }
  useEffect(() => {
    if (isDemo) void playDemo()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  const start = async ({ sid, persona, typing }: Choice) => {
    typed.current = !!typing
    await api(`/sessions/${sid}/consent`, 'POST', { agreed: true })
    const { public: hosted } = await getConfig()
    setScreen({ at: 'call', driver: liveCall(sid, hosted, persona, typing), mock: !!persona, typing })
  }
  const go = (to: Screen) => {
    if (isDemo) history.replaceState(null, '', '/')
    setScreen(to)
  }
  const home = () => go({ at: 'home' })
  const finished = (report: Report) => {
    if (demo && report.id === demo.report.id) return setScreen({ at: 'report', report, replay: true, note: demo.note })
    if (report.mystery && !report.retry && report.verdict.kind !== 'nothing_said') return setScreen({ at: 'guess', report })
    const dose = doseFor(report)
    if (dose) mark(report.scenario, dose)
    setScreen({ at: 'report', report, replay: false })
  }

  if (screen.at === 'call')
    return <Call t={t} language={screen.speaks ?? language} driver={screen.driver} mock={screen.mock} answered={screen.answered} typing={screen.typing} onReport={finished} onLeave={demo && HOSTED ? () => go(START) : home} />
  if (screen.at === 'guess')
    return <Guess t={t} english={english} report={screen.report} onAgain={home} onReport={() => setScreen({ at: 'report', report: screen.report, replay: false })} />
  if (screen.at === 'report')
    return <ReportPage t={t} english={english} onEnglish={setEnglish} report={screen.report} replay={screen.replay} note={screen.note} onAgain={home} onRetry={(sid) => start({ sid, persona: screen.report.mock ? 'resistant' : undefined, typing: typed.current })} />
  if (isDemo && location.pathname.startsWith('/demo')) return null
  const help = helper ? () => setScreen({ at: 'help' }) : undefined
  if (screen.at === 'landing')
    return <Hosted t={t} onTry={home} onCheck={() => setScreen({ at: 'check' })} onHelp={help} onPractise={(scenario) => setScreen({ at: 'consent', scenario })} onPlay={(name, report) => void playDemo(report, name)} />
  if (screen.at === 'invited')
    return <Invited t={t} english={english} onEnglish={setEnglish} onStart={() => setScreen({ at: 'consent', scenario: screen.scenario })} />
  if (screen.at === 'help')
    return <Helper t={t} language={language} english={english} onEnglish={setEnglish} onBack={home} />
  if (screen.at === 'check')
    return <Check t={t} language={language} english={english} onEnglish={setEnglish} onBack={home} onPractise={(first) => setScreen({ at: 'home', first })} onHelp={help} />
  if (screen.at === 'consent')
    return <Consent t={t} language={language} english={english} onEnglish={setEnglish} scenario={screen.scenario} onStart={start} onBack={home} onDemo={() => void playDemo(false, 'golden')} />
  return <Home t={t} language={language} onLanguage={setLanguage} english={english} onEnglish={setEnglish} first={screen.first}
    onNext={(scenario) => setScreen({ at: 'consent', scenario })} onDemo={() => void playDemo(false, 'golden')} onCheck={() => setScreen({ at: 'check' })} onHelp={help} onHome={HOSTED ? () => setScreen({ at: 'landing' }) : undefined} />
}
