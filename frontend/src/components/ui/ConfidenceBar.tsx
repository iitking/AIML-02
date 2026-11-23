import { clsx } from 'clsx'

interface ConfidenceBarProps {
  label: string
  confidence: number // 0 – 1
  highlight?: boolean
}

/**
 * ConfidenceBar
 * Renders a labeled progress bar whose color encodes severity:
 *   • < 0.30  → green  (low finding)
 *   • 0.30–0.60 → yellow/orange  (moderate)
 *   • > 0.60  → red  (high finding)
 */
export function ConfidenceBar({ label, confidence, highlight = false }: ConfidenceBarProps) {
  const pct = Math.min(100, Math.max(0, Math.round(confidence * 100)))

  const barColor =
    confidence < 0.3
      ? 'bg-green-500'
      : confidence < 0.6
      ? 'bg-yellow-500'
      : 'bg-red-500'

  const textColor =
    confidence < 0.3
      ? 'text-green-700'
      : confidence < 0.6
      ? 'text-yellow-700'
      : 'text-red-700'

  return (
    <div
      className={clsx(
        'rounded-md p-2 transition-colors',
        highlight ? 'bg-red-50 border border-red-200' : 'hover:bg-gray-50',
      )}
    >
      <div className="flex items-center justify-between mb-1 gap-2">
        <span className="text-xs font-medium text-gray-700 truncate">{label}</span>
        <div className="flex items-center gap-1 flex-shrink-0">
          {highlight && (
            <span className="text-xs font-semibold text-red-600 bg-red-100 px-1.5 py-0.5 rounded">
              High Finding
            </span>
          )}
          <span className={clsx('text-xs font-bold w-10 text-right', textColor)}>
            {pct}%
          </span>
        </div>
      </div>
      <div className="h-2 w-full rounded-full bg-gray-200 overflow-hidden">
        <div
          className={clsx('h-full rounded-full transition-all duration-500', barColor)}
          style={{ width: `${pct}%` }}
          role="progressbar"
          aria-valuenow={pct}
          aria-valuemin={0}
          aria-valuemax={100}
          aria-label={`${label}: ${pct}%`}
        />
      </div>
    </div>
  )
}
