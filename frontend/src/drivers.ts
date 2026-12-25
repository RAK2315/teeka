import { PipecatClient } from '@pipecat-ai/client-js'
import { SmallWebRTCTransport } from '@pipecat-ai/small-webrtc-transport'
import type { CallDriver, CallEvent, Report } from './types'

export async function api<R>(path: string, method = 'GET', body?: unknown): Promise<R> {
  const raw = body instanceof Blob
  const res = await fetch(`/api${path}`, {
    method,
    headers: body && !raw ? { 'content-type': 'application/json' } : undefined,
    body: raw ? body : body ? JSON.stringify(body) : undefined,
  })
  const data = await res.json().catch(() => ({}))
  if (!res.ok) throw new Error(typeof data.detail === 'string' ? data.detail : `HTTP ${res.status}`)
  return data
}

export function liveCall(sid: string, persona?: string): CallDriver {
  let client: PipecatClient | undefined
  let audio: HTMLAudioElement | undefined
  let closed = false
  return {
    connect(on) {
      let done = false
      const over = () => { if (!done && !closed) { done = true; on.over() } }
      const fail = (key: 'mic_error' | 'connect_error') => { if (!done && !closed) { done = true; on.failed(key) } }
      client = new PipecatClient({
        transport: new SmallWebRTCTransport(),
        enableMic: true,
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
      const endpoint = new URL(`/api/sessions/${sid}/offer${persona ? `?persona=${persona}` : ''}`, location.href).href
      client.connect({ webrtcRequestParams: { endpoint } }).then(() => { if (!closed) on.connected() }, () => fail('connect_error'))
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
