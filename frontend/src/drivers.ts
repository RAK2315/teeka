import { PipecatClient } from '@pipecat-ai/client-js'
import { SmallWebRTCTransport } from '@pipecat-ai/small-webrtc-transport'
import { WebSocketTransport } from '@pipecat-ai/websocket-transport'
import type { Key, Ui } from './i18n'
import type { CallDriver, CallEvent, Report } from './types'

/** Empty when this page and the server are the same site, which is how it runs on your own computer. */
const SERVER = (import.meta.env.VITE_API ?? '').replace(/\/$/, '')
const JUDGE = new URLSearchParams(location.search).get('judge') ?? ''

/** The newest practice call, written from an official warning and approved by a person. */
export type Strain = { name: Record<Ui, string>; who: Record<Ui, string>; source: { url: string; title: string; date: string } }
export type Config = { mock: boolean; public: boolean; strain: Strain | null; helper: boolean; family: string[]; personas: string[] }
let config: Promise<Config> | undefined
/** Asked once. A server that was asleep gets time to wake up. */
export const getConfig = () => (config ??= wake().catch((e) => { config = undefined; throw e }))
async function wake(): Promise<Config> {
  for (let tries = 0; ; tries++) {
    try { return await api<Config>('/config') } catch (e) { if (!SERVER || tries >= 14) throw e }
    await new Promise((done) => setTimeout(done, 5000))
  }
}

export const problem = (e: unknown): Key => (({ limit: 'err_limit', busy: 'err_busy' }) as Record<string, Key>)[(e as Error).message] ?? 'connect_error'

export async function api<R>(path: string, method = 'GET', body?: unknown): Promise<R> {
  const raw = body instanceof Blob
  const res = await fetch(`${SERVER}/api${path}`, {
    method,
    headers: { ...(body && !raw ? { 'content-type': 'application/json' } : {}), ...(JUDGE ? { 'x-teeka-judge': JUDGE } : {}) },
    body: raw ? body : body ? JSON.stringify(body) : undefined,
  })
  const data = await res.json().catch(() => ({}))
  if (!res.ok) throw new Error(typeof data.detail === 'string' ? data.detail : `HTTP ${res.status}`)
  return data
}

/** Sound comes back as a file, not as JSON. */
export async function speak(language: string, text: string): Promise<Blob> {
  const res = await fetch(`${SERVER}/api/check/speak`, {
    method: 'POST', headers: { 'content-type': 'application/json', ...(JUDGE ? { 'x-teeka-judge': JUDGE } : {}) }, body: JSON.stringify({ language, text }),
  })
  if (!res.ok) throw new Error(`HTTP ${res.status}`)
  return res.blob()
}

/** Where the helper's SDK asks for a call address: our server, which holds the key. */
export const helperRoute = () => ({ baseUrl: `${SERVER || location.origin}/api/helper/`, customHeaders: JUDGE ? { 'x-teeka-judge': JUDGE } : undefined })

export function liveCall(sid: string, hosted: boolean, persona?: string, typing = false): CallDriver {
  let client: PipecatClient | undefined
  let audio: HTMLAudioElement | undefined
  let closed = false
  const socket = hosted ? new WebSocketTransport({ recorderSampleRate: 16000, playerSampleRate: 24000 }) : undefined
  return {
    connect(on) {
      let done = false
      const over = () => { if (!done && !closed) { done = true; on.over() } }
      // Hang up too: without that, a caller nobody can answer goes on talking behind the error.
      const fail = (key: 'mic_error' | 'connect_error') => { if (!done && !closed) { done = closed = true; audio?.pause(); void client?.disconnect().catch(() => {}); on.failed(key) } }
      client = new PipecatClient({
        transport: socket ?? new SmallWebRTCTransport(),
        enableMic: !typing,
        enableCam: false,
        callbacks: {
          onServerMessage: (e: CallEvent) => { if (!closed) on.event(e) },
          onTrackStarted: (track, participant) => {
            if (track.kind !== 'audio' || participant?.local || closed) return
            const stream = new MediaStream([track])
            audio = new Audio()
            audio.srcObject = stream
            void audio.play()
            on.audio(stream)
          },
          onDeviceError: () => fail('mic_error'),
          onDisconnected: over,
        },
      })
      const query = new URLSearchParams({ ...(persona && { persona }), ...(typing && { typing: '1' }) })
      const url = new URL(`${SERVER}/api/sessions/${sid}/${hosted ? 'ws' : 'offer'}?${query}`, location.href).href
      client.connect(hosted ? { wsUrl: url.replace(/^http/, 'ws') } : { webrtcRequestParams: { endpoint: url } }).then(() => {
        if (closed) return
        // The transport plays the caller itself and offers no stream, so borrow its analyser for the waveform.
        const player = (socket as unknown as { _mediaManager?: { _wavStreamPlayer?: { analyser?: AnalyserNode } } })?._mediaManager?._wavStreamPlayer
        if (player?.analyser) on.audio(player.analyser)
        on.connected()
      }, () => fail('connect_error'))
    },
    stop: () => client?.sendClientMessage('stop'),
    say: (text) => client?.sendClientMessage('say', { text }),
    close() { closed = true; audio?.pause(); void client?.disconnect() },
    report: () => api<Report>(`/sessions/${sid}/report`),
  }
}

export type Golden = { audio: string; placeholder: boolean; note?: string; duration_ms: number; events: CallEvent[]; report: Report }

/** Plays a recorded drill through the same screen. No microphone, no server, no key. */
export function replayCall(golden: Golden): CallDriver {
  const audio = new Audio(golden.audio)
  let frame = 0
  let finish = () => {}
  return {
    connect(on) {
      let next = 0
      finish = () => { cancelAnimationFrame(frame); audio.pause(); finish = () => {}; on.over() }
      const tick = () => {
        const now = audio.currentTime * 1000
        while (next < golden.events.length && golden.events[next].t <= now) on.event(golden.events[next++])
        if (audio.ended || now >= golden.duration_ms) return finish()
        frame = requestAnimationFrame(tick)
      }
      audio.play().then(() => {
        const capture = (audio as HTMLAudioElement & { captureStream?(): MediaStream }).captureStream
        if (capture) on.audio(capture.call(audio))
        on.connected()
        tick()
      }, () => on.failed('connect_error'))
    },
    stop: () => finish(),
    close() { cancelAnimationFrame(frame); audio.pause() },
    report: async () => golden.report,
  }
}
