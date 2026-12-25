import { useEffect, useRef, useState } from 'react'
import type { T } from './i18n'
import type { ScoredTurn } from './types'

const TOP = 28
const HEIGHT = 340
const LEVELS = [0, 1, 2, 3, 4] as const

/** The pressure curve: how far the user gave in at each turn, 0 to 4. */
export default function Curve({ t, turns, selected, onSelect }: { t: T; turns: ScoredTurn[]; selected: number; onSelect(idx: number): void }) {
  const box = useRef<HTMLDivElement>(null)
  const [width, setWidth] = useState(720)
  useEffect(() => {
    const observer = new ResizeObserver(([entry]) => setWidth(entry.contentRect.width))
    observer.observe(box.current!)
    return () => observer.disconnect()
  }, [])

  const base = TOP + HEIGHT
  const left = 100 // clear of the level names
  const right = width - 14
  const x = (i: number) => (turns.length === 1 ? width / 2 : left + (i * (right - left)) / (turns.length - 1))
  const y = (score: number) => base - (score / 4) * HEIGHT
  const points = turns.map((turn, i) => [x(i), y(turn.compliance)] as const)
  const line = smooth(points)
  const first = turns.findIndex((turn) => turn.compliance >= 3 || turn.disclosed > 0.5)

  return (
    <div ref={box}>
      <svg width={width} height={base + 40} role="group" aria-label={t('curve_title')} className="block overflow-visible">
        {LEVELS.map((level) => (
          <g key={level}>
            <line x1={0} x2={width} y1={y(level)} y2={y(level)} stroke={level === 0 ? 'var(--color-ink)' : 'var(--color-rule)'} strokeWidth={1} />
            <text x={0} y={y(level) - 7} fontSize={14} fill="var(--color-quiet)">{t(`level_${level}`)}</text>
          </g>
        ))}
        {points.length > 1 && <>
          <path className="curve-after" d={`${line} L${points.at(-1)![0]},${base} L${points[0][0]},${base} Z`} fill="var(--color-alarm)" opacity={0.12} />
          <path className="curve-line" d={line} pathLength={1} fill="none" stroke="var(--color-alarm)" strokeWidth={4} strokeLinecap="round" strokeLinejoin="round" />
        </>}
        <g className="curve-after">
          {first >= 0 && <line x1={points[first][0]} x2={points[first][0]} y1={points[first][1]} y2={base} stroke="var(--color-alarm)" strokeWidth={1.5} strokeDasharray="3 5" />}
          {turns.map((turn, i) => {
            const held = turn.compliance <= 1.5
            const on = turn.idx === selected
            return (
              <g key={turn.idx} role="button" tabIndex={0} aria-pressed={on} aria-label={`${t('turn', { n: turn.idx + 1 })}: ${turn.compliance.toFixed(1)} / 4`}
                className="cursor-pointer" onClick={() => onSelect(turn.idx)}
                onKeyDown={(e) => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); onSelect(turn.idx) } }}>
                <circle cx={points[i][0]} cy={points[i][1]} r={24} fill="transparent" />
                <circle cx={points[i][0]} cy={points[i][1]} r={on ? 10 : 7} fill={on ? (held ? 'var(--color-calm)' : 'var(--color-alarm)') : 'var(--color-paper)'}
                  stroke={held ? 'var(--color-calm)' : 'var(--color-alarm)'} strokeWidth={3.5} />
                <text x={points[i][0]} y={base + 26} textAnchor="middle" fontSize={15} fontWeight={on ? 600 : 400} fill="var(--color-ink)">{turn.idx + 1}</text>
              </g>
            )
          })}
        </g>
      </svg>
    </div>
  )
}

/** Smooth, but never above or below the real points between two turns (monotone cubic). */
function smooth(p: (readonly [number, number])[]): string {
  if (p.length < 2) return ''
  const slope = p.slice(1).map((q, i) => (q[1] - p[i][1]) / (q[0] - p[i][0]))
  const m = p.map((_, i) => {
    if (i === 0) return slope[0]
    if (i === p.length - 1) return slope[i - 1]
    return slope[i - 1] * slope[i] <= 0 ? 0 : (2 * slope[i - 1] * slope[i]) / (slope[i - 1] + slope[i])
  })
  return p.slice(1).reduce((d, q, i) => {
    const third = (q[0] - p[i][0]) / 3
    return `${d} C${p[i][0] + third},${p[i][1] + m[i] * third} ${q[0] - third},${q[1] - m[i + 1] * third} ${q[0]},${q[1]}`
  }, `M${p[0][0]},${p[0][1]}`)
}
