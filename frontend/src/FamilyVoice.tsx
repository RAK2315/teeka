import { useEffect, useRef, useState } from 'react'
import { api } from './drivers'
import type { Key, Language, T } from './i18n'

type Stage = 'off' | 'sentence' | 'recording' | 'working' | 'ready'

export default function FamilyVoice({ t, language, sessionId }: { t: T; language: Language; sessionId(): Promise<string> }) {
  const [stage, setStage] = useState<Stage>('off')
  const [sentence, setSentence] = useState('')
  const [error, setError] = useState<Key | null>(null)
  const recorder = useRef<MediaRecorder | null>(null)

  useEffect(() => () => recorder.current?.stream.getTracks().forEach((track) => track.stop()), [])

  const show = async () => {
    setError(null)
    try {
      setSentence((await api<{ sentence: string }>(`/sessions/${await sessionId()}/family/sentence`, 'POST')).sentence)
      setStage('sentence')
    } catch { setError('connect_error') }
  }

  const record = async () => {
    setError(null)
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true })
      const chunks: Blob[] = []
      const r = (recorder.current = new MediaRecorder(stream))
      r.ondataavailable = (e) => chunks.push(e.data)
      r.onstop = () => { stream.getTracks().forEach((track) => track.stop()); void send(new Blob(chunks)) }
      r.start()
      setStage('recording')
    } catch { setError('mic_error') }
  }

  const send = async (clip: Blob) => {
    setStage('working')
    try {
      await api(`/sessions/${await sessionId()}/family/consent`, 'POST', await toWav(clip))
      setStage('ready')
    } catch (e) {
      const key = `err_${(e as Error).message}`
      const known: Key[] = ['err_clip_mismatch', 'err_clip_length', 'err_clip_unreadable', 'err_sentence_expired', 'err_voice_failed']
      setError(known.find((k) => k === key) ?? 'connect_error')
      setStage(key === 'err_sentence_expired' ? 'off' : 'sentence')
    }
  }

  const remove = async () => {
    try {
      await api(`/sessions/${await sessionId()}/family`, 'DELETE')
      setStage('off')
    } catch { setError('connect_error') }
  }

  const button = 'mt-4 min-h-12 border-2 border-ink px-5 py-2 font-semibold hover:bg-ink hover:text-paper'
  return (
    <section className="mt-8 border-l-2 border-ink pl-5">
      <h3 className="text-xl">{t('family_title')}</h3>
      <p className="mt-1 text-quiet">{t('family_why')}</p>
      {stage === 'off' && <><p className="mt-3 font-semibold">{t('family_off')}</p><button className={button} onClick={show}>{t('family_show')}</button></>}
      {(stage === 'sentence' || stage === 'recording') && <>
        <p className="mt-4 text-base text-quiet">{t('family_read')}</p>
        <p lang={language} className="mt-1 text-2xl leading-relaxed">{sentence}</p>
        {stage === 'sentence'
          ? <button className={button} onClick={record}>{t('family_record')}</button>
          : <button className={`${button} bg-ink text-paper`} onClick={() => recorder.current?.stop()}>{t('family_stop')}</button>}
      </>}
      {stage === 'working' && <p role="status" className="mt-4 font-semibold">{t('family_working')}</p>}
      {stage === 'ready' && <><p role="status" className="mt-4 font-semibold text-calm">{t('family_ready')}</p><button className={button} onClick={remove}>{t('family_delete')}</button></>}
      {error && <p role="alert" className="mt-4 font-semibold">{t(error)}</p>}
    </section>
  )
}

/** Browser recordings are webm; Sarvam recommends WAV. */
async function toWav(clip: Blob): Promise<Blob> {
  const rate = 24000
  const context = new OfflineAudioContext(1, 1, rate)
  const pcm = (await context.decodeAudioData(await clip.arrayBuffer())).getChannelData(0)
  const view = new DataView(new ArrayBuffer(44 + pcm.length * 2))
  const text = (at: number, s: string) => [...s].forEach((c, i) => view.setUint8(at + i, c.charCodeAt(0)))
  text(0, 'RIFF'); view.setUint32(4, 36 + pcm.length * 2, true); text(8, 'WAVEfmt ')
  view.setUint32(16, 16, true); view.setUint16(20, 1, true); view.setUint16(22, 1, true)
  view.setUint32(24, rate, true); view.setUint32(28, rate * 2, true); view.setUint16(32, 2, true); view.setUint16(34, 16, true)
  text(36, 'data'); view.setUint32(40, pcm.length * 2, true)
  pcm.forEach((v, i) => view.setInt16(44 + i * 2, Math.max(-1, Math.min(1, v)) * 0x7fff, true))
  return new Blob([view], { type: 'audio/wav' })
}
