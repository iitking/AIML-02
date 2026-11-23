import { useState } from 'react'
import { X, AlertTriangle } from 'lucide-react'

/**
 * DisclaimerBanner
 *
 * Full-width warning banner displayed at the top of every page.
 * FOR EDUCATIONAL USE ONLY — NOT FOR CLINICAL DIAGNOSIS OR TREATMENT.
 *
 * The banner is dismissible within a session but re-appears on page refresh
 * because it uses local component state (not persisted storage).
 */
export function DisclaimerBanner() {
  const [dismissed, setDismissed] = useState(false)

  if (dismissed) return null

  return (
    <div
      role="alert"
      aria-label="Educational use disclaimer"
      className="relative w-full bg-gradient-to-r from-orange-600 to-red-600 text-white px-4 py-3 shadow-md z-50"
    >
      <div className="max-w-7xl mx-auto flex items-start gap-3">
        <AlertTriangle className="h-5 w-5 mt-0.5 flex-shrink-0" aria-hidden="true" />
        <div className="flex-1 min-w-0">
          <p className="font-bold text-sm sm:text-base">
            ⚠️ FOR EDUCATIONAL USE ONLY — NOT FOR CLINICAL DIAGNOSIS OR TREATMENT
          </p>
          <p className="text-orange-100 text-xs sm:text-sm mt-0.5">
            This is a research prototype. AI predictions must be verified by a qualified
            radiologist before any clinical decision. This system is{' '}
            <strong>NOT FDA-cleared</strong> and <strong>NOT CE-marked</strong>.
          </p>
        </div>
        <button
          onClick={() => setDismissed(true)}
          className="flex-shrink-0 rounded p-1 hover:bg-white/20 transition-colors focus:outline-none focus:ring-2 focus:ring-white"
          aria-label="Dismiss disclaimer banner"
        >
          <X className="h-4 w-4" />
        </button>
      </div>
    </div>
  )
}
