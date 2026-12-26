import { useEffect, useRef } from 'react'

const BARS = 41

/** Live level of the caller's voice. `pretend` moves it in mock mode, where the audio is silence. */
export default function Waveform({ stream, pretend, small = false }: { stream: MediaStream | AnalyserNode | null; pretend: boolean; small?: boolean }) {
  const bars = useRef<(SVGRectElement | null)[]>([])
  const fake = useRef(pretend)
  useEffect(() => { fake.current = pretend }, [pretend])

  useEffect(() => {
    const levels = new Array<number>(BARS).fill(0)
    let analyser: AnalyserNode | undefined
    let context: AudioContext | undefined
    if (stream instanceof AnalyserNode) analyser = stream // a hosted call plays through the page's own audio graph
    else if (stream?.getAudioTracks().length) {
      context = new AudioContext()
      analyser = context.createAnalyser()
      analyser.fftSize = 512
      context.createMediaStreamSource(stream).connect(analyser)
    }
    const data = new Uint8Array(512)
    let frame = 0
    let last = 0
    const tick = (now: number) => {
      frame = requestAnimationFrame(tick)
      if (now - last < 45) return
      last = now
      let level = 0
      if (analyser) {
        analyser.getByteTimeDomainData(data)
        for (const v of data) level = Math.max(level, Math.abs(v - 128) / 128)
      }
      if (fake.current && level < 0.01) level = 0.15 + 0.5 * Math.abs(Math.sin(now / 170) * Math.sin(now / 530))
      levels.push(level)
      levels.shift()
      levels.forEach((v, i) => {
        const h = 3 + Math.min(1, v * 1.4) * 84
        bars.current[i]?.setAttribute('height', String(h))
        bars.current[i]?.setAttribute('y', String(48 - h / 2))
      })
    }
    frame = requestAnimationFrame(tick)
    return () => { cancelAnimationFrame(frame); void context?.close() }
  }, [stream])

  return (
    <svg viewBox={`0 0 ${BARS * 8} 96`} className={`w-full max-w-sm ${small ? 'mt-3 h-12' : 'mt-10 h-24'}`} aria-hidden="true">
      {Array.from({ length: BARS }, (_, i) => (
        <rect key={i} ref={(el) => { bars.current[i] = el }} x={i * 8 + 2} y={46.5} width={4} height={3} rx={2} fill="currentColor" opacity={0.35 + 0.65 * (i / BARS)} />
      ))}
    </svg>
  )
}
