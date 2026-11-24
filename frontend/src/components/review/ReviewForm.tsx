import { useState, useEffect } from 'react'
import { CheckCircle2, XCircle, HelpCircle, Save, Edit3 } from 'lucide-react'
import { createReview, updateReview } from '@/api/endpoints'
import type { Review } from '@/types'
import { clsx } from 'clsx'

interface ReviewFormProps {
  studyId: string
  existingReview?: Review
  onSuccess: () => void
}

type Decision = 'approved' | 'rejected' | 'needs_review'

export function ReviewForm({ studyId, existingReview, onSuccess }: ReviewFormProps) {
  const [decision, setDecision] = useState<Decision | null>(
    (existingReview?.decision as Decision) || null,
  )
  const [notes, setNotes] = useState(existingReview?.notes || '')
  const [isEditing, setIsEditing] = useState(!existingReview)
  const [isSubmitting, setIsSubmitting] = useState(false)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    if (existingReview) {
      setDecision(existingReview.decision as Decision)
      setNotes(existingReview.notes || '')
      setIsEditing(false)
    } else {
      setIsEditing(true)
    }
  }, [existingReview])

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!decision) {
      setError('Please select a decision (Approve, Reject, or Needs Review).')
      return
    }

    setIsSubmitting(true)
    setError(null)

    try {
      if (existingReview?.id) {
        await updateReview(existingReview.id, {
          decision,
          notes,
        })
      } else {
        await createReview(studyId, {
          decision,
          notes,
        })
      }
      setIsEditing(false)
      onSuccess()
    } catch (err: any) {
      setError(err?.response?.data?.detail || err?.message || 'Failed to submit review.')
    } finally {
      setIsSubmitting(false)
    }
  }

  const decisionDisplay = {
    approved: {
      label: 'Approved',
      badge: 'bg-green-100 text-green-800 border-green-200',
      icon: <CheckCircle2 className="h-5 w-5 text-green-600" />,
    },
    rejected: {
      label: 'Rejected',
      badge: 'bg-red-100 text-red-800 border-red-200',
      icon: <XCircle className="h-5 w-5 text-red-600" />,
    },
    needs_review: {
      label: 'Needs Review',
      badge: 'bg-yellow-100 text-yellow-800 border-yellow-200',
      icon: <HelpCircle className="h-5 w-5 text-yellow-600" />,
    },
  }

  if (existingReview && !isEditing) {
    const config = decisionDisplay[existingReview.decision as Decision] || decisionDisplay.needs_review
    return (
      <div className="card space-y-4">
        <div className="flex items-center justify-between">
          <h3 className="text-base font-semibold text-gray-900">Radiologist Review</h3>
          <button
            type="button"
            onClick={() => setIsEditing(true)}
            className="btn-secondary text-xs py-1 px-2.5"
          >
            <Edit3 className="h-3.5 w-3.5" />
            Edit Review
          </button>
        </div>

        <div className={clsx('flex items-center gap-3 p-3 rounded-lg border', config.badge)}>
          {config.icon}
          <div>
            <p className="text-sm font-semibold capitalize">Status: {config.label}</p>
            <p className="text-xs text-gray-500">
              Reviewed on {new Date(existingReview.created_at).toLocaleString()}
            </p>
          </div>
        </div>

        {existingReview.notes && (
          <div>
            <label className="text-xs font-medium text-gray-500 uppercase tracking-wider">
              Clinical Notes
            </label>
            <p className="mt-1 text-sm text-gray-700 bg-gray-50 p-3 rounded-md border border-gray-100 whitespace-pre-wrap">
              {existingReview.notes}
            </p>
          </div>
        )}
      </div>
    )
  }

  return (
    <div className="card space-y-4">
      <div className="flex items-center justify-between border-b border-gray-100 pb-3">
        <h3 className="text-base font-semibold text-gray-900">
          {existingReview ? 'Update Radiologist Review' : 'Radiologist Review & Sign-off'}
        </h3>
        {existingReview && (
          <button
            type="button"
            onClick={() => setIsEditing(false)}
            className="text-xs text-gray-500 hover:text-gray-700"
          >
            Cancel
          </button>
        )}
      </div>

      {error && (
        <div className="rounded-md bg-red-50 p-3 text-xs text-red-700 border border-red-200">
          {error}
        </div>
      )}

      <form onSubmit={handleSubmit} className="space-y-4">
        <div>
          <label className="label">Clinical Decision</label>
          <div className="grid grid-cols-3 gap-2">
            <button
              type="button"
              onClick={() => setDecision('approved')}
              className={clsx(
                'flex flex-col items-center justify-center p-3 rounded-lg border text-sm font-medium transition-all',
                decision === 'approved'
                  ? 'bg-green-50 border-green-500 text-green-700 ring-2 ring-green-500/20'
                  : 'bg-white border-gray-200 text-gray-600 hover:bg-gray-50',
              )}
            >
              <CheckCircle2 className="h-5 w-5 mb-1 text-green-600" />
              <span>Approve</span>
            </button>

            <button
              type="button"
              onClick={() => setDecision('rejected')}
              className={clsx(
                'flex flex-col items-center justify-center p-3 rounded-lg border text-sm font-medium transition-all',
                decision === 'rejected'
                  ? 'bg-red-50 border-red-500 text-red-700 ring-2 ring-red-500/20'
                  : 'bg-white border-gray-200 text-gray-600 hover:bg-gray-50',
              )}
            >
              <XCircle className="h-5 w-5 mb-1 text-red-600" />
              <span>Reject</span>
            </button>

            <button
              type="button"
              onClick={() => setDecision('needs_review')}
              className={clsx(
                'flex flex-col items-center justify-center p-3 rounded-lg border text-sm font-medium transition-all',
                decision === 'needs_review'
                  ? 'bg-yellow-50 border-yellow-500 text-yellow-700 ring-2 ring-yellow-500/20'
                  : 'bg-white border-gray-200 text-gray-600 hover:bg-gray-50',
              )}
            >
              <HelpCircle className="h-5 w-5 mb-1 text-yellow-600" />
              <span>Needs Review</span>
            </button>
          </div>
        </div>

        <div>
          <label htmlFor="notes" className="label">
            Diagnostic Notes & Observations
          </label>
          <textarea
            id="notes"
            rows={3}
            value={notes}
            onChange={(e) => setNotes(e.target.value)}
            placeholder="Add radiologist interpretation notes, correlation with patient history, or guidance..."
            className="input resize-none"
          />
        </div>

        <button
          type="submit"
          disabled={isSubmitting || !decision}
          className="btn-primary w-full justify-center"
        >
          <Save className="h-4 w-4" />
          {isSubmitting ? 'Saving Review...' : 'Submit Final Review'}
        </button>
      </form>
    </div>
  )
}
