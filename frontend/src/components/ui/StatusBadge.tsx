import { clsx } from 'clsx'

type StatusValue = 'pending' | 'processing' | 'reviewed' | 'failed' | string

interface StatusBadgeProps {
  status: StatusValue
}

const statusConfig: Record<string, { label: string; className: string }> = {
  pending: {
    label: 'Pending',
    className: 'bg-gray-100 text-gray-700 ring-gray-300',
  },
  processing: {
    label: 'Processing',
    className: 'bg-blue-100 text-blue-700 ring-blue-300 animate-pulse',
  },
  reviewed: {
    label: 'Reviewed',
    className: 'bg-green-100 text-green-700 ring-green-300',
  },
  failed: {
    label: 'Failed',
    className: 'bg-red-100 text-red-700 ring-red-300',
  },
}

/**
 * StatusBadge
 * Pill-shaped badge that visually encodes a study's lifecycle status.
 * Unknown statuses fall back to a neutral gray pill.
 */
export function StatusBadge({ status }: StatusBadgeProps) {
  const config = statusConfig[status] ?? {
    label: status,
    className: 'bg-gray-100 text-gray-600 ring-gray-200',
  }

  return (
    <span
      className={clsx(
        'inline-flex items-center rounded-full px-2.5 py-0.5 text-xs font-medium ring-1 ring-inset',
        config.className,
      )}
    >
      {status === 'processing' && (
        <span className="mr-1.5 h-1.5 w-1.5 rounded-full bg-blue-500 animate-pulse" />
      )}
      {config.label}
    </span>
  )
}
