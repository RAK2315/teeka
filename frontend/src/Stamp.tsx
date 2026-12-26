import type { Dose } from './card'

/** A rubber stamp for a dose taken, or the empty ring where one will go. */
export default function Stamp({ dose, n, fresh = false, className = 'size-24' }: { dose?: Dose; n?: number; fresh?: boolean; className?: string }) {
  if (!dose)
    return (
      <svg viewBox="0 0 100 100" className={className} aria-hidden="true">
        <circle cx="50" cy="50" r="42" fill="none" stroke="currentColor" strokeWidth="2.5" strokeDasharray="5 7" opacity=".45" />
        <text x="50" y="63" textAnchor="middle" fontSize="38" fontWeight="600" fill="currentColor" opacity=".45">{n}</text>
      </svg>
    )
  return (
    <svg viewBox="0 0 100 100" className={`${className} ${fresh ? 'stamped' : ''} ${dose === 'held' ? 'text-calm' : 'text-alarm'}`} style={{ rotate: dose === 'held' ? '-9deg' : '7deg' }} aria-hidden="true">
      <circle cx="50" cy="50" r="45" fill="none" stroke="currentColor" strokeWidth="5" />
      <circle cx="50" cy="50" r="36" fill="currentColor" />
      {dose === 'held'
        ? <path d="M32 51l13 13 24-28" fill="none" stroke="#f4f1e8" strokeWidth="8" strokeLinecap="round" strokeLinejoin="round" />
        : <path d="M66 41a18 18 0 1 0 2 14M68 30v13H55" fill="none" stroke="#f4f1e8" strokeWidth="7" strokeLinecap="round" strokeLinejoin="round" />}
      {/* worn ink */}
      <g fill="none" stroke="#f4f1e8" strokeWidth="1.6" opacity=".55"><path d="M10 30l14 5M78 80l9 3M20 76l10-3M72 14l8 7M47 3l2 9" /></g>
    </svg>
  )
}
