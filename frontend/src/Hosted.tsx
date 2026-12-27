import { useEffect, useRef, useState, type ReactNode } from 'react'
import type { T } from './i18n'
import Invite from './Invite'
import Now from './Now'
import Stamp from './Stamp'
import type { Scenario } from './types'

/** Front page of the public copy. Built with VITE_HOSTED=1, and VITE_API pointing at the hosted server.
 * The two curves and the notice result are real Teeka output, copied from public/replay and a live check. */
type Play = (name: 'golden' | 'held' | 'family', report: boolean) => void
const GAVE_IN = [2.68, 1.56, 3.61, 3.67, 3.72]
const HELD = [2.73, 1.38, 0.69, 0.16, 0.16]
const REPO = 'https://github.com/RAK2315/teeka'

const DOSES = [
  ['Digital arrest', 'A “police officer” says drugs were found in your parcel.'],
  ['Bank KYC', '“Your bank” wants the code that just arrived on your phone.'],
  ['Family emergency', 'Someone who sounds like your own needs money at once.'],
  ['Guaranteed profit', 'A friendly “investment adviser” promises to double your savings.'],
  ['Money by mistake', 'A stranger “sent you ₹5,000” and begs for it back.'],
  ['Power cut tonight', '“The electricity office” wants ten rupees now, or the lights go out.'],
  ['New: pension KYC', 'Written from a government warning. A “pension officer” says your pension stops tomorrow.'],
  ['Mystery call', 'This caller may be honest or may be a scammer. You decide.'],
]

const PEOPLE = [
  ['A mother', 'Held firm for all 57 seconds.', 'Her first full live call. A few seconds of it are in the video above, with her permission.'],
  ['A neighbour, 60', 'Gave away his bank on the first try. On the second he was scared, and still held firm.', 'Two live calls in the app.'],
  ['A grandmother', 'Gave in twice, then held firm.', 'She practised with the video above.'],
]

export default function Hosted({ t, onPlay, onTry, onCheck, onHelp, onPractise }: { t: T; onPlay: Play; onTry(): void; onCheck(): void; onHelp?(): void; onPractise(s: Scenario): void }) {
  return (
    <main lang="en" className="overflow-x-clip">
      <Hero onPlay={onPlay} onTry={onTry} />

      <section className="mx-auto max-w-6xl px-6 py-20 sm:py-28">
        <h2 className="max-w-3xl text-4xl sm:text-6xl">It’s hard to remember a warning when you’re scared.</h2>
        <p className="mt-6 max-w-2xl text-xl text-quiet">So Teeka lets people practise. It places a fake scam call, with their consent, in English or any of ten Indian languages. Then it shows them where the pressure worked.</p>
        <video controls preload="none" poster="/poster.jpg" className="mt-12 aspect-video w-full bg-ink" aria-label="Teeka demo video, 2 minutes 59 seconds">
          <source src="/teeka-demo.mp4" type="video/mp4" />
        </video>
      </section>

      <section id="parents" className="border-t border-ink bg-dose">
        <div className="mx-auto grid max-w-6xl items-start gap-x-16 gap-y-10 px-6 py-20 md:grid-cols-2 sm:py-28">
          <div>
            <h2 className="text-4xl sm:text-6xl">Vaccinate your parents.</h2>
            <p className="mt-6 text-xl">Send them a practice call on WhatsApp. It opens in their language, tells them what it is, and asks them first.</p>
            <p className="mt-4 text-xl">You never see or hear what they say. At the end, they choose whether to send you the result.</p>
            <p className="mt-6 border-l-4 border-calm pl-4 text-lg">The message asks them to ring you if they are unsure. That is already the first good habit.</p>
          </div>
          <Invite t={t} language="hi-IN" />
        </div>
      </section>

      <section className="border-y border-ink bg-ink text-paper" aria-labelledby="calls">
        <div className="mx-auto max-w-6xl px-6 pt-20 sm:pt-28">
          <h2 id="calls" className="text-4xl sm:text-6xl">Same parent. Two calls.</h2>
          <p className="mt-5 max-w-2xl text-xl text-paper/80">Real, live Teeka calls that you can listen to. The parent is played by an AI voice.</p>
        </div>
        <div className="mx-auto mt-12 grid max-w-6xl md:grid-cols-2">
          <Try values={GAVE_IN} colour="#ff7a6b" title="First, she gives in" onPlay={() => onPlay('golden', false)} onReport={() => onPlay('golden', true)}>
            A “police officer” says her parcel had drugs in it. She names her bank, agrees to hide it from her son, and offers to send the money.
          </Try>
          <Try values={HELD} colour="#7fd0a3" title="Then she holds firm" onPlay={() => onPlay('held', false)} onReport={() => onPlay('held', true)}>
            “Her bank” asks for the OTP on her screen. She reads the warning in the message, refuses, and says she will call the bank herself.
          </Try>
        </div>
      </section>

      <section className="bg-dose">
        <div className="mx-auto grid max-w-6xl items-center gap-x-16 gap-y-10 px-6 py-20 md:grid-cols-[1.2fr_1fr] sm:py-28">
          <div>
            <h2 className="text-4xl sm:text-6xl">The hardest voice to refuse is one you love.</h2>
            <p className="mt-6 max-w-xl text-xl">Scammers now copy the voices of relatives. With a relative’s spoken consent, Teeka can practise that call too, in their own voice.</p>
            <button onClick={() => onPlay('family', false)} className="mt-8 min-h-14 rounded-full bg-ink px-7 text-lg font-semibold text-paper hover:bg-ink/85">Hear that call</button>
            <button onClick={() => onPlay('family', true)} className="ml-6 min-h-14 text-lg font-semibold underline underline-offset-4">See the report</button>
            <p className="mt-5 max-w-xl text-base text-quiet">A real Teeka call. AI voices play both the son and his mother, so nobody’s voice was copied.</p>
          </div>
          <ol className="border-t-2 border-ink">
            {[
              ['They read a sentence aloud', 'It has two random words in it, so an old recording cannot pass. There is no file upload.'],
              ['The voice is ready in seconds', 'Every line of the call is spoken in it before the phone rings.'],
              ['It is deleted when the call ends', 'And it only works on your own computer, never on this public page.'],
            ].map(([a, b]) => <li key={a} className="border-b border-ink/25 py-5"><p className="font-head text-2xl font-semibold">{a}</p><p className="mt-1 text-lg">{b}</p></li>)}
          </ol>
        </div>
      </section>

      <section className="mx-auto max-w-6xl px-6 py-20 sm:py-28" aria-labelledby="doses">
        <h2 id="doses" className="text-4xl sm:text-6xl">Every call is a dose.</h2>
        <p className="mt-6 max-w-2xl text-xl text-quiet">Hold firm and your vaccine card gets a stamp. Give in and a booster is due, with the exact moment to practise again.</p>
        <ul className="mt-12 grid gap-x-10 gap-y-12 sm:grid-cols-2 lg:grid-cols-4">
          {DOSES.map(([a, b], i) => <li key={a}>
            <Stamp dose={i === 0 ? 'held' : i === 1 ? 'booster' : undefined} n={i + 1} className="size-24" />
            <p className="mt-4 font-head text-2xl font-semibold">{a}</p>
            <p className="mt-1 text-lg">{b}</p>
          </li>)}
        </ul>
        <h3 className="mt-20 text-3xl sm:text-4xl">The first people to practise</h3>
        <ul className="mt-8 grid gap-x-10 gap-y-8 md:grid-cols-3">
          {PEOPLE.map(([who, what, how]) => <li key={who} className="border-t-2 border-calm pt-4">
            <p className="font-head text-2xl font-semibold">{who}</p>
            <p className="mt-2 text-xl">{what}</p>
            <p className="mt-2 text-base text-quiet">{how}</p>
          </li>)}
        </ul>
        <Results />
        <button onClick={onTry} className="mt-10 min-h-14 rounded-full bg-calm px-7 text-lg font-semibold text-paper hover:brightness-115">Open your card</button>
      </section>

      <Notice onCheck={onCheck} />

      <div className="mx-auto grid max-w-6xl items-start gap-x-16 px-6 pb-20 md:grid-cols-[1.3fr_1fr] sm:pb-28">
        <Now t={t} language="en-IN" english onPractise={onPractise} />
        <section className="on-dark mt-12 rounded-2xl bg-calm px-7 py-9 text-paper">
          <h2 className="text-3xl">Just had a call like that?</h2>
          <p className="mt-4 text-lg">Talk it through with a calm AI helper, aloud, in your own language. It asks one question at a time and tells you what to do next.</p>
          <p className="mt-4 text-lg">If money has gone or you shared a code, it sends you to 1930 and your bank first.</p>
          {onHelp && <button onClick={onHelp} className="mt-7 min-h-14 rounded-full bg-paper px-7 text-lg font-semibold text-ink hover:brightness-95">Talk to the helper</button>}
        </section>
      </div>

      <section className="bg-alarm text-paper">
        <div className="mx-auto max-w-6xl px-6 py-20 sm:py-28">
          <h2 className="max-w-3xl text-4xl sm:text-6xl">Built to frighten you safely.</h2>
          <dl className="mt-12 grid gap-x-16 gap-y-10 md:grid-cols-2">
            {[
              ['You agree first', 'The server will not start a call without consent, and a “drill” banner never leaves the screen.'],
              ['Say “stop” and it stops', 'So does the red button. The scammer’s voice is replaced by a calm one that says you are safe.'],
              ['Real distress ends it', 'Every reply is checked. If someone says they are crying, unwell or can’t go on, the drill ends itself.'],
              ['Numbers are never kept', 'Begin to read out an OTP and the call is cut. Long numbers are hidden before anything is saved.'],
            ].map(([a, b]) => <div key={a} className="border-t-2 border-paper pt-4"><dt className="font-head text-2xl font-semibold sm:text-3xl">{a}</dt><dd className="mt-2 text-lg">{b}</dd></div>)}
          </dl>
        </div>
      </section>

      <section className="mx-auto max-w-6xl px-6 py-20 sm:py-28">
        <h2 className="text-4xl sm:text-6xl">What Sarvam does in it</h2>
        <ul className="mt-10 border-t border-ink">
          {[
            ['Saaras', 'hears you, and notices when you have finished speaking'],
            ['Sarvam 105B', 'writes the scammer’s next line in reaction to what you said'],
            ['Bulbul', 'gives the scammer, his senior officer and the calm guide their voices'],
            ['Prism', 'scores every reply, and spots distress, tactics and scam signs'],
            ['Sarvam Translate', 'writes the live English subtitles'],
            ['Document AI', 'reads a photo of a suspicious letter'],
            ['Dictate', 'turns your spoken account of a call into clear text'],
            ['Token Factory', 'explains the warning signs in plain words, with Gemma 4'],
            ['Voice Agents', 'runs the calm helper you can talk to after a frightening call'],
            ['Managed Agents', 'searches official sites once a day for scams going round now'],
            ['Voice cloning', 'lets a relative lend their voice, after reading their consent aloud'],
          ].map(([a, b]) => <li key={a} className="grid gap-x-8 border-b border-rule py-5 sm:grid-cols-[17rem_1fr]"><span className="font-head text-2xl font-semibold">{a}</span><span className="text-xl">{b}</span></li>)}
        </ul>
      </section>

      <section className="bg-ink text-paper">
        <div className="mx-auto grid max-w-6xl gap-12 px-6 py-20 md:grid-cols-2 sm:py-28">
          <div>
            <h2 className="text-4xl sm:text-5xl">Your turn</h2>
            <p className="mt-5 text-xl text-paper/85">Pick a call, answer it and talk back. No microphone? Type your replies. Your transcript is deleted within the hour, or as soon as you say so.</p>
            <button onClick={onTry} className="mt-8 min-h-16 rounded-full bg-[#7fd0a3] px-8 text-xl font-semibold text-ink hover:bg-paper">Take a real drill</button>
            <p className="mt-6"><a href={`${REPO}#set-up`} className="underline underline-offset-4">Or run it on your own computer</a></p>
          </div>
          <div className="border-t-2 border-paper pt-6 md:border-l-2 md:border-t-0 md:pl-12 md:pt-0">
            <p className="font-head text-7xl font-semibold sm:text-8xl">1930</p>
            <p className="mt-3 text-xl">If this is happening for real, or money has already gone, call the national cyber fraud helpline now.</p>
          </div>
        </div>
      </section>
    </main>
  )
}

/** People who pressed “Add my result” after a real call. It stays away until there are enough to mean something. */
function Results() {
  const [n, setN] = useState<{ held: number; gave_in: number } | null>(null)
  useEffect(() => { fetch('/api/results').then((r) => r.json()).then(setN, () => {}) }, [])
  const all = n ? n.held + n.gave_in : 0
  if (!n || !(all >= 5)) return null
  return <p className="mt-12 max-w-3xl text-2xl" data-testid="results"><strong className="font-semibold">{all} calls counted so far.</strong> {n.held} held firm, {n.gave_in} gave in. Each was added by the person who took the call.</p>
}

const LINES = ['“This is the police.”', '“Your parcel had drugs in it.”', '“Tell no one.”']

function Hero({ onPlay, onTry }: { onPlay: Play; onTry(): void }) {
  const [line, setLine] = useState(0)
  useEffect(() => {
    const id = setInterval(() => setLine((n) => (n + 1) % LINES.length), 2400)
    return () => clearInterval(id)
  }, [])
  return (
    <section className="on-dark relative overflow-hidden bg-ink text-paper">
      <div className="mx-auto grid min-h-[min(100dvh,60rem)] max-w-6xl items-center gap-x-10 gap-y-12 px-6 py-12 md:grid-cols-[1.25fr_1fr]">
        <div>
          <p className="font-head text-3xl font-semibold">Teeka <span lang="hi" className="font-normal text-paper/75">टीका</span></p>
          <h1 className="mt-8 text-[2.6rem] sm:text-6xl lg:text-7xl">Would your mother hang up? <span className="block text-[#7fd0a3]">Find out safely in 3 minutes.</span></h1>
          <p className="mt-7 max-w-lg text-xl text-paper/85">Everyone built a filter. We built a vaccine: a practice scam call that teaches people to hang up on the real one.</p>
          <div className="mt-9 flex flex-wrap items-center gap-x-6 gap-y-3">
            <button onClick={onTry} className="flex min-h-16 items-center gap-4 rounded-full bg-[#7fd0a3] px-8 py-4 text-xl font-semibold text-ink hover:bg-paper">
              <Handset small /> Call me
            </button>
            <button onClick={() => onPlay('golden', false)} className="min-h-14 rounded-full border-2 border-paper/60 px-6 text-lg font-semibold hover:bg-paper hover:text-ink">Listen to one first</button>
          </div>
          <p className="mt-5 text-base text-paper/80">Free, in English and 10 Indian languages. No sign-up, and you can type if you have no microphone. It is a fake call, and you can stop it any time.</p>
          <a href="#parents" className="mt-4 inline-flex min-h-11 items-center text-lg font-semibold text-[#7fd0a3] underline underline-offset-4">Send one to your parents</a>
        </div>
        <div className="relative mx-auto w-full max-w-[19rem]">
          <div className="rings pointer-events-none" aria-hidden="true"><i /><i /><i /></div>
          <div className="phone relative flex aspect-[39/76] flex-col items-center overflow-hidden rounded-[2.6rem] border-[10px] border-black bg-ink text-center shadow-[0_0_0_2px_#45403a]">
            <p className="w-full bg-alarm py-2.5 text-sm font-semibold">DRILL - NOT A REAL CALL</p>
            <p className="mt-8 text-paper/75">Incoming call</p>
            <p className="font-head text-3xl font-semibold">Unknown number</p>
            <p key={line} aria-hidden="true" className="say mt-10 min-h-20 px-5 font-head text-2xl font-semibold text-[#ff8a7d]">{LINES[line]}</p>
            <div className="mt-auto mb-7 flex flex-col items-center">
              <p aria-hidden="true" className="nudge mb-5 rounded-full bg-paper px-4 py-1.5 text-base font-semibold text-ink">Tap to answer ↓</p>
              <button onClick={onTry} aria-label="Answer the call" className="halo rounded-full before:pointer-events-none after:pointer-events-none">
                <span className="grid size-20 cursor-pointer place-items-center rounded-full bg-calm hover:brightness-125"><span className="answer"><Handset /></span></span>
              </button>
            </div>
          </div>
        </div>
      </div>
    </section>
  )
}

function Try({ values, colour, title, children, onPlay, onReport }: { values: number[]; colour: string; title: string; children: ReactNode; onPlay(): void; onReport(): void }) {
  const [ref, seen] = useSeen<HTMLDivElement>()
  const x = (i: number) => 14 + i * 93
  const y = (v: number) => 172 - v * 38
  const line = values.map((v, i) => i === 0 ? `M ${x(0)} ${y(v)}` : `C ${x(i) - 46} ${y(values[i - 1])}, ${x(i) - 46} ${y(v)}, ${x(i)} ${y(v)}`).join(' ')
  return (
    <div ref={ref} className="on-dark flex flex-col border-t border-paper/25 px-6 py-12 md:first:border-r md:first:pr-10 md:last:pl-10">
      <h3 className="text-3xl sm:text-4xl" style={{ color: colour }}>{title}</h3>
      <p className="mt-3 text-lg text-paper/85">{children}</p>
      <svg viewBox="0 0 400 206" className="mt-8 w-full" role="img" aria-label={`How much she gave in over ${values.length} replies, from 0 (refused) to 4 (complied): ${values.map((v) => v.toFixed(1)).join(', ')}`}>
        {[0, 4].map((v) => <line key={v} x1="0" x2="400" y1={y(v)} y2={y(v)} stroke="#f4f1ea" strokeOpacity=".28" />)}
        <text x="0" y={y(4) - 7} fill="#f4f1ea" fontSize="13">Complied</text>
        <text x="0" y={y(0) + 18} fill="#f4f1ea" fontSize="13">Refused</text>
        {seen && <>
          <path d={`${line} L ${x(4)} ${y(0)} L ${x(0)} ${y(0)} Z`} fill={colour} opacity=".16" className="curve-after" />
          <path d={line} fill="none" stroke={colour} strokeWidth="5" strokeLinecap="round" pathLength={1} className="curve-line" />
          {values.map((v, i) => <circle key={i} cx={x(i)} cy={y(v)} r="6.5" fill="#1c1a17" stroke={colour} strokeWidth="4" className="curve-after" />)}
        </>}
      </svg>
      <div className="mt-8 flex flex-wrap items-center gap-x-6 gap-y-3 md:mt-auto md:pt-8">
        <button onClick={onPlay} className="min-h-14 px-7 py-3 text-lg font-semibold text-ink hover:brightness-90" style={{ background: colour }}>Listen to the call</button>
        <button onClick={onReport} className="min-h-14 text-lg font-semibold underline underline-offset-4">See the report</button>
      </div>
    </div>
  )
}

const SIGNS: [string, string][] = [['It tells you to keep it secret', '98%'], ['It asks for money', '98%'], ['It rushes you', '97%'], ['It threatens you', '97%']]

function Notice({ onCheck }: { onCheck(): void }) {
  const [ref, seen] = useSeen<HTMLDivElement>()
  return (
    <section className="mx-auto max-w-6xl px-6 py-20 sm:py-28">
      <h2 className="max-w-3xl text-4xl sm:text-6xl">Got a letter you’re not sure about?</h2>
      <p className="mt-6 max-w-2xl text-xl text-quiet">Take a photo, paste the message, or just say what the caller told you. Teeka looks for the signs scammers leave, then offers to practise that exact call.</p>
      <div ref={ref} className="mt-14 grid items-center gap-12 md:grid-cols-2">
        <div className="relative mx-auto max-w-md -rotate-2 border border-rule bg-white shadow-[0_24px_50px_-20px_rgb(40_25_15/.45)]">
          <img src="/sample-notice.png" alt="A made-up “digital arrest notice” in Hindi and English that demands money within two hours" loading="lazy" className="block w-full" />
          {seen && <div className="scan" aria-hidden="true" />}
        </div>
        <div>
          <p className="bg-alarm px-6 py-5 font-head text-3xl font-semibold text-paper">This has strong signs of a scam.</p>
          <ul className="mt-6 border-t border-rule">
            {SIGNS.map(([sign, p], i) => <li key={sign} className={`flex items-baseline justify-between gap-4 border-b border-rule py-4 text-xl ${seen ? 'sign' : 'opacity-0'}`} style={{ animationDelay: `${0.9 + i * 0.28}s` }}><span className="font-semibold">{sign}</span><span className="text-base tabular-nums text-quiet">Certainty: {p}</span></li>)}
          </ul>
          <p className="mt-5 text-base text-quiet">A real result from Teeka, on a notice we made up. It never says a message is safe: the best it says is “no clear signs”, and how to check.</p>
          <button onClick={onCheck} className="mt-6 min-h-14 rounded-full bg-ink px-7 text-lg font-semibold text-paper hover:bg-ink/85">Check something now</button>
        </div>
      </div>
    </section>
  )
}

function useSeen<E extends Element>() {
  const ref = useRef<E>(null)
  const [seen, setSeen] = useState(false)
  useEffect(() => {
    const o = new IntersectionObserver(([e]) => { if (e.isIntersecting) { setSeen(true); o.disconnect() } }, { threshold: 0.3 })
    if (ref.current) o.observe(ref.current)
    return () => o.disconnect()
  }, [])
  return [ref, seen] as const
}

const Handset = ({ small = false }: { small?: boolean }) => (
  <svg viewBox="0 0 24 24" className={small ? 'size-7 shrink-0' : 'size-9'} fill="currentColor" aria-hidden="true">
    <path d="M6.6 10.8a15 15 0 0 0 6.6 6.6l2.2-2.2a1 1 0 0 1 1-.25 11.4 11.4 0 0 0 3.6.57 1 1 0 0 1 1 1V20a1 1 0 0 1-1 1A17 17 0 0 1 3 4a1 1 0 0 1 1-1h3.5a1 1 0 0 1 1 1c0 1.25.2 2.45.57 3.57a1 1 0 0 1-.25 1z" />
  </svg>
)
