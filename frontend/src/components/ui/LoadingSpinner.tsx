import { Loader2 } from 'lucide-react'
import { clsx } from 'clsx'

interface LoadingSpinnerProps {
  label?: string
  size?: 'sm' | 'md' | 'lg'
  className?: string
}

const sizeMap = {
  sm: 'h-4 w-4',
  md: 'h-6 w-6',
  lg: 'h-10 w-10',
}

/**
 * LoadingSpinner
 * Centered spinner with an optional descriptive label.
 */
export function LoadingSpinner({
  label,
  size = 'md',
  className,
}: LoadingSpinnerProps) {
  return (
    <div
      role="status"
      aria-label={label ?? 'Loading'}
      className={clsx(
        'flex flex-col items-center justify-center gap-2 p-6',
        className,
      )}
    >
      <Loader2
        className={clsx('animate-spin text-primary-600', sizeMap[size])}
        aria-hidden="true"
      />
      {label && (
        <p className="text-sm text-gray-500">{label}</p>
      )}
    </div>
  )
}
