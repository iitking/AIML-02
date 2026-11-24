import { useState, useEffect, useRef } from 'react'
import { useParams, Link } from 'react-router-dom'
import { useStudy } from '@/hooks/useStudy'
import { useInference } from '@/hooks/useInference'
import { useReview } from '@/hooks/useReview'
import { useStudyStore } from '@/store/studyStore'
import { triggerInference } from '@/api/endpoints'
import client from '@/api/client'
import { DicomViewer } from '@/components/viewer/DicomViewer'
import { PredictionPanel } from '@/components/viewer/PredictionPanel'
import { HeatmapOverlay } from '@/components/viewer/HeatmapOverlay'
import { ReviewForm } from '@/components/review/ReviewForm'
import { StatusBadge } from '@/components/ui/StatusBadge'
import { LoadingSpinner } from '@/components/ui/LoadingSpinner'
import {
  ArrowLeft,
  Play,
  Calendar,
  User,
  Activity,
  Layers,
  AlertCircle,
} from 'lucide-react'

export function StudyDetailPage() {
  const { id } = useParams<{ id: string }>()

  const { study, isLoading: studyLoading, error: studyError, refetch: refetchStudy } =
    useStudy(id)

  const {
    inference,
    isLoading: inferenceLoading,
    refetch: refetchInference,
  } = useInference(id, study?.status)

  const { review, refetch: refetchReview } = useReview(id)

  const { showHeatmap, heatmapOpacity, toggleHeatmap, setHeatmapOpacity } =
    useStudyStore()

  const [showMask, setShowMask] = useState(false)
  const [isTriggering, setIsTriggering] = useState(false)
  const [heatmapBlobUrl, setHeatmapBlobUrl] = useState<string | undefined>()
  const heatmapBlobRef = useRef<string | undefined>()
  const [dicomBlobUrl, setDicomBlobUrl] = useState<string | null>(null)
  const dicomBlobRef = useRef<string | undefined>()

  // Fetch DICOM preview with auth token → Blob URL
  useEffect(() => {
    if (!id) return
    let cancelled = false
    client
      .get(`/studies/${id}/preview`, { responseType: 'blob' })
      .then((res) => {
        if (cancelled) return
        const url = URL.createObjectURL(res.data as Blob)
        if (dicomBlobRef.current) URL.revokeObjectURL(dicomBlobRef.current)
        dicomBlobRef.current = url
        setDicomBlobUrl(url)
      })
      .catch(() => {
        setDicomBlobUrl(null)
      })
    return () => {
      cancelled = true
    }
  }, [id])

  // Fetch heatmap with auth token → Blob URL so canvas can render it cross-origin
  useEffect(() => {
    if (!id || !inference) return
    let cancelled = false
    client
      .get(`/inference/${id}/heatmap`, { responseType: 'blob' })
      .then((res) => {
        if (cancelled) return
        const url = URL.createObjectURL(res.data as Blob)
        // Revoke previous blob URL to avoid memory leak
        if (heatmapBlobRef.current) URL.revokeObjectURL(heatmapBlobRef.current)
        heatmapBlobRef.current = url
        setHeatmapBlobUrl(url)
      })
      .catch(() => {
        // Silently fail — DicomViewer renders without heatmap
      })
    return () => {
      cancelled = true
    }
  }, [id, inference])

  const handleRunInference = async () => {
    if (!id) return
    setIsTriggering(true)
    try {
      await triggerInference(id)
      await refetchStudy()
      await refetchInference()
    } catch (err) {
      console.error('Failed to trigger inference:', err)
    } finally {
      setIsTriggering(false)
    }
  }

  const handleReviewSuccess = () => {
    refetchReview()
    refetchStudy()
  }

  if (studyLoading) {
    return (
      <div className="py-20">
        <LoadingSpinner label="Loading DICOM study details..." size="lg" />
      </div>
    )
  }

  if (studyError || !study) {
    return (
      <div className="card max-w-lg mx-auto text-center py-12 my-10 space-y-4">
        <AlertCircle className="mx-auto h-10 w-10 text-red-500" />
        <h2 className="text-lg font-bold text-gray-900">Study Not Found</h2>
        <p className="text-xs text-gray-500">
          The requested study ID could not be retrieved from Orthanc PACS or database.
        </p>
        <Link to="/studies" className="btn-secondary inline-flex text-xs">
          <ArrowLeft className="h-3.5 w-3.5" /> Back to Studies
        </Link>
      </div>
    )
  }

  // Construct DICOM preview URL — fetched as authenticated blob (see useEffect above)
  // dicomImageUrl kept for fallback only; dicomBlobUrl is used for the viewer

  return (
    <div className="space-y-6">
      {/* Top Header & Breadcrumbs */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div className="flex items-center gap-3">
          <Link
            to="/studies"
            className="p-1.5 rounded-md hover:bg-gray-100 text-gray-500 transition-colors"
            title="Back to Studies"
          >
            <ArrowLeft className="h-5 w-5" />
          </Link>
          <div>
            <div className="flex items-center gap-2">
              <h1 className="text-xl font-bold text-gray-900">
                Patient: {study.patient_id}
              </h1>
              <StatusBadge status={study.status} />
            </div>
            <p className="text-xs text-gray-500 mt-0.5 font-mono">
              Study ID: {study.id}
            </p>
          </div>
        </div>

        {/* Trigger Analysis Button */}
        {study.status !== 'processing' && (
          <button
            type="button"
            disabled={isTriggering}
            onClick={handleRunInference}
            className="btn-primary self-start sm:self-auto text-xs"
          >
            <Play className="h-3.5 w-3.5" />
            {isTriggering
              ? 'Triggering AI Pipeline...'
              : inference
              ? 'Re-run AI Analysis'
              : 'Run AI Diagnostic'}
          </button>
        )}
      </div>

      {/* Main Two-Column Layout */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
        {/* LEFT COLUMN: DICOM Viewer + Overlays Control (7 cols) */}
        <div className="lg:col-span-7 space-y-4">
          <div className="card p-4 space-y-4">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2 text-sm font-semibold text-gray-800">
                <Layers className="h-4 w-4 text-primary-600" />
                <span>Interactive Radiograph Viewer</span>
              </div>
              <span className="text-xs text-gray-400">
                Modality: {study.modality || 'CR'}
              </span>
            </div>

            {/* Canvas Viewer */}
            <DicomViewer
              imageUrl={dicomBlobUrl}
              heatmapB64={inference ? heatmapBlobUrl : undefined}
              showHeatmap={showHeatmap}
              opacity={heatmapOpacity}
            />

            {/* Overlay Controls */}
            <HeatmapOverlay
              showHeatmap={showHeatmap}
              onToggleHeatmap={toggleHeatmap}
              opacity={heatmapOpacity}
              onOpacityChange={setHeatmapOpacity}
              hasHeatmap={Boolean(inference)}
              showMask={showMask}
              onToggleMask={() => setShowMask(!showMask)}
              hasMask={Boolean(inference)}
            />
          </div>
        </div>

        {/* RIGHT COLUMN: Study Meta + Predictions + Review Form (5 cols) */}
        <div className="lg:col-span-5 space-y-4">
          {/* Study Metadata Card */}
          <div className="card p-4 space-y-3">
            <h3 className="text-sm font-semibold text-gray-900 border-b border-gray-100 pb-2">
              Clinical Context
            </h3>
            <div className="grid grid-cols-2 gap-3 text-xs">
              <div>
                <span className="text-gray-400 block flex items-center gap-1">
                  <User className="h-3 w-3" /> Patient Identifier
                </span>
                <span className="font-semibold text-gray-800">
                  {study.patient_id}
                </span>
              </div>
              <div>
                <span className="text-gray-400 block flex items-center gap-1">
                  <Activity className="h-3 w-3" /> Modality
                </span>
                <span className="font-semibold text-gray-800">
                  {study.modality}
                </span>
              </div>
              <div>
                <span className="text-gray-400 block flex items-center gap-1">
                  <Calendar className="h-3 w-3" /> Acquired Date
                </span>
                <span className="font-semibold text-gray-800">
                  {new Date(study.created_at).toLocaleDateString()}
                </span>
              </div>
              <div>
                <span className="text-gray-400 block">Status</span>
                <StatusBadge status={study.status} />
              </div>
            </div>
            {study.description && (
              <p className="text-xs text-gray-500 bg-gray-50 p-2 rounded">
                {study.description}
              </p>
            )}
          </div>

          {/* AI Predictions Panel */}
          {study.status === 'processing' ? (
            <div className="card py-8 text-center space-y-2">
              <LoadingSpinner label="AI deep neural network analysis is running in background worker..." />
              <p className="text-xs text-gray-400">
                Polling status automatically every 3 seconds.
              </p>
            </div>
          ) : (
            <PredictionPanel
              result={inference ?? null}
              loading={inferenceLoading}
            />
          )}

          {/* Radiologist Review Form & Decision */}
          <ReviewForm
            studyId={study.id}
            existingReview={review}
            onSuccess={handleReviewSuccess}
          />
        </div>
      </div>
    </div>
  )
}
