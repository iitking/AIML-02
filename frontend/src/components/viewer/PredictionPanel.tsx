import { ConfidenceBar } from '@/components/ui/ConfidenceBar'
import { LoadingSpinner } from '@/components/ui/LoadingSpinner'
import type { InferenceResult } from '@/types'
import { Clock, Cpu, AlertCircle } from 'lucide-react'

interface PredictionPanelProps {
  result: InferenceResult | null
  loading: boolean
}

export function PredictionPanel({ result, loading }: PredictionPanelProps) {
  if (loading) {
    return (
      <div className="card">
        <LoadingSpinner label="Running AI inference on DICOM scan..." />
      </div>
    )
  }

  if (!result || !result.predictions || result.predictions.length === 0) {
    return (
      <div className="card text-center py-8 text-gray-500">
        <AlertCircle className="mx-auto h-8 w-8 text-gray-400 mb-2" />
        <p className="text-sm font-medium">No inference results available yet.</p>
        <p className="text-xs text-gray-400 mt-1">
          Trigger analysis or wait for processing to finish.
        </p>
      </div>
    )
  }

  // Sort predictions by confidence descending
  const sortedPredictions = [...result.predictions].sort(
    (a, b) => b.confidence - a.confidence,
  )

  return (
    <div className="card space-y-4">
      {/* Header Info */}
      <div className="border-b border-gray-100 pb-3">
        <div className="flex items-center justify-between">
          <h3 className="text-base font-semibold text-gray-900">
            AI Diagnostic Predictions
          </h3>
          <span className="text-xs bg-primary-50 text-primary-700 px-2.5 py-1 rounded-full font-medium">
            14 Findings
          </span>
        </div>
        <div className="mt-2 flex flex-wrap gap-4 text-xs text-gray-500">
          <div className="flex items-center gap-1.5">
            <Cpu className="h-3.5 w-3.5 text-gray-400" />
            <span>Model: <span className="font-medium text-gray-700">{result.model_version || 'DenseNet121-v1'}</span></span>
          </div>
          <div className="flex items-center gap-1.5">
            <Clock className="h-3.5 w-3.5 text-gray-400" />
            <span>Inference Time: <span className="font-medium text-gray-700">{result.inference_time_ms} ms</span></span>
          </div>
        </div>
      </div>

      {/* Predictions list */}
      <div className="space-y-1.5 max-h-[380px] overflow-y-auto pr-1">
        {sortedPredictions.map((pred, index) => {
          // Top 3 findings highlighted with badge if confidence is notable
          const isTop3 = index < 3
          return (
            <ConfidenceBar
              key={pred.label}
              label={pred.label}
              confidence={pred.confidence}
              highlight={isTop3}
            />
          )
        })}
      </div>

      <div className="pt-2 border-t border-gray-100 text-[11px] text-gray-400 text-center">
        Predictions generated using multi-label classification. Verification required.
      </div>
    </div>
  )
}
