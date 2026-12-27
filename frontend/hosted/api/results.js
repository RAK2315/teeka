// The public count: how many people held firm and how many gave in.
//
// A result is added only when the person presses "Add my result", and only if the call server confirms that the call
// really happened and how it ended, so nobody can send a made-up result. What is kept is one empty file per call,
// named with a one-way hash of the call's random id and "held" or "gave_in". No name, no words, no time of day.
import { createHash } from 'node:crypto'
import { list, put } from '@vercel/blob'

const SERVER = process.env.TEEKA_SERVER ?? 'https://teeka-calls.onrender.com'
const FINISHED = ['completed', 'resisted', 'timeout']

export async function GET() {
  const n = { held: 0, gave_in: 0 }
  let cursor
  do {
    const page = await list({ prefix: 'results/', limit: 1000, cursor })
    for (const { pathname } of page.blobs) n[pathname.split('.').pop()]++
    cursor = page.hasMore ? page.cursor : undefined
  } while (cursor)
  return Response.json(n, { headers: { 'cache-control': 'public, max-age=0, s-maxage=60' } })
}

export function outcome(report) {
  if (report.mock || report.retry || report.mystery || !report.verdict) return null
  if (report.verdict.kind === 'gave_in' || report.verdict.kind === 'number') return 'gave_in'
  return report.verdict.kind === 'held' && FINISHED.includes(report.end_reason) ? 'held' : null
}

export async function POST(request) {
  const id = new URL(request.url).searchParams.get('session') ?? ''
  if (!/^[0-9a-f]{32}$/.test(id)) return Response.json({ detail: 'no such session' }, { status: 422 })
  const res = await fetch(`${SERVER}/api/sessions/${id}/report`)
  const result = res.ok ? outcome(await res.json()) : null
  if (!result) return Response.json({ detail: 'nothing to count' }, { status: 422 })
  const name = createHash('sha256').update(id).digest('hex').slice(0, 32)
  await put(`results/${name}.${result}`, '-', { access: 'private', addRandomSuffix: false, allowOverwrite: true })
  return Response.json({ ok: true })
}
