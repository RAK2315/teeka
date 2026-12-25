/** Front page of the public copy, which has no server and so cannot place a call. Built with VITE_HOSTED=1. */
export default function Hosted({ onDemo, onReport }: { onDemo(): void; onReport(): void }) {
  return (
    <main className="mx-auto max-w-2xl px-6 pb-24 pt-10" lang="en">
      <p className="font-head text-2xl">Teeka</p>
      <h1 className="mt-12 text-4xl sm:text-5xl">A fire drill for scam calls</h1>
      <p className="mt-4 text-xl text-quiet">
        Teeka runs a fake “digital arrest” call on you in Hindi, Tamil or Bengali, with your consent, then shows you where you gave in.
      </p>

      <button onClick={onDemo} className="mt-10 w-full bg-ink px-6 py-5 text-xl font-semibold text-paper hover:bg-ink/85">Watch a sample drill</button>
      <button onClick={onReport} className="mt-4 w-full border-2 border-ink px-6 py-5 text-xl font-semibold hover:bg-ink/5">See the report</button>
      <p className="mt-4 text-base text-quiet">
        About a minute, in Hindi with English subtitles. This sample comes from a scripted run and has no sound. A recorded live call will replace it.
      </p>

      <section className="mt-14 border-t-2 border-ink pt-8">
        <h2 className="text-3xl">Take a live drill</h2>
        <p className="mt-4">
          Live calls run on your own computer with your own Sarvam key, so your transcript stays with you.{' '}
          <a href="https://github.com/RAK2315/teeka#set-up" className="font-semibold underline underline-offset-4">Setup steps on GitHub</a>
        </p>
        <p className="mt-4">If this ever happens for real, or money has already gone, call the national cyber fraud helpline: 1930.</p>
      </section>
    </main>
  )
}
