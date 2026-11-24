import { useEffect, useRef, useState, useCallback } from 'react'
import { ZoomIn, ZoomOut, RotateCcw } from 'lucide-react'

interface DicomViewerProps {
  imageUrl: string | null
  heatmapB64?: string
  showHeatmap: boolean
  opacity: number
}

const MIN_SCALE = 0.5
const MAX_SCALE = 3
const SCALE_STEP = 0.25

/**
 * DicomViewer
 *
 * Renders a grayscale medical image on an HTML5 <canvas> element.
 * When showHeatmap=true and heatmapB64 is provided, the heatmap PNG is
 * drawn on top using ctx.globalAlpha = opacity for transparency blending.
 *
 * Controls:
 *  • Zoom in / Zoom out / Reset zoom buttons
 *  • Mouse wheel zoom (optional)
 */
export function DicomViewer({
  imageUrl,
  heatmapB64,
  showHeatmap,
  opacity,
}: DicomViewerProps) {
  const canvasRef = useRef<HTMLCanvasElement>(null)
  const [scale, setScale] = useState(1)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const drawImages = useCallback(async () => {
    const canvas = canvasRef.current
    if (!canvas || !imageUrl) return

    const ctx = canvas.getContext('2d')
    if (!ctx) return

    setLoading(true)
    setError(null)

    try {
      // Draw base image
      const baseImg = new Image()
      await new Promise<void>((resolve, reject) => {
        baseImg.onload = () => resolve()
        baseImg.onerror = () => reject(new Error('Failed to load DICOM image'))
        baseImg.src = imageUrl
      })

      canvas.width = baseImg.naturalWidth
      canvas.height = baseImg.naturalHeight

      ctx.clearRect(0, 0, canvas.width, canvas.height)
      ctx.globalAlpha = 1
      ctx.drawImage(baseImg, 0, 0)

      // Overlay heatmap
      if (showHeatmap && heatmapB64) {
        const heatmapImg = new Image()
        await new Promise<void>((resolve, reject) => {
          heatmapImg.onload = () => resolve()
          heatmapImg.onerror = () => reject(new Error('Failed to load heatmap'))
          heatmapImg.src =
          heatmapB64.startsWith('http') ||
          heatmapB64.startsWith('blob:') ||
          heatmapB64.startsWith('/') ||
          heatmapB64.startsWith('data:')
            ? heatmapB64
            : `data:image/png;base64,${heatmapB64}`
        })
        ctx.globalAlpha = opacity
        ctx.drawImage(heatmapImg, 0, 0, canvas.width, canvas.height)
        ctx.globalAlpha = 1
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unknown error')
    } finally {
      setLoading(false)
    }
  }, [imageUrl, heatmapB64, showHeatmap, opacity])

  useEffect(() => {
    drawImages()
  }, [drawImages])

  const clampedScale = (s: number) =>
    Math.min(MAX_SCALE, Math.max(MIN_SCALE, s))

  const handleWheel = (e: React.WheelEvent<HTMLDivElement>) => {
    e.preventDefault()
    setScale((prev) => clampedScale(prev - e.deltaY * 0.001))
  }

  if (!imageUrl) {
    return (
      <div className="flex flex-col items-center justify-center h-80 rounded-xl border-2 border-dashed border-gray-300 bg-gray-900 text-gray-400">
        <svg
          className="mb-3 h-12 w-12 opacity-40"
          fill="none"
          viewBox="0 0 24 24"
          stroke="currentColor"
        >
          <path
            strokeLinecap="round"
            strokeLinejoin="round"
            strokeWidth={1}
            d="M4 16l4.586-4.586a2 2 0 012.828 0L16 16m-2-2l1.586-1.586a2 2 0 012.828 0L20 14m-6-6h.01M6 20h12a2 2 0 002-2V6a2 2 0 00-2-2H6a2 2 0 00-2 2v12a2 2 0 002 2z"
          />
        </svg>
        <p className="text-sm">No image available</p>
      </div>
    )
  }

  return (
    <div className="rounded-xl bg-black overflow-hidden border border-gray-700">
      {/* Toolbar */}
      <div className="flex items-center gap-2 bg-gray-900 px-3 py-2 border-b border-gray-700">
        <button
          onClick={() => setScale((s) => clampedScale(s + SCALE_STEP))}
          className="rounded p-1 text-gray-300 hover:bg-gray-700 transition-colors"
          title="Zoom in"
        >
          <ZoomIn className="h-4 w-4" />
        </button>
        <button
          onClick={() => setScale((s) => clampedScale(s - SCALE_STEP))}
          className="rounded p-1 text-gray-300 hover:bg-gray-700 transition-colors"
          title="Zoom out"
        >
          <ZoomOut className="h-4 w-4" />
        </button>
        <button
          onClick={() => setScale(1)}
          className="rounded p-1 text-gray-300 hover:bg-gray-700 transition-colors"
          title="Reset zoom"
        >
          <RotateCcw className="h-4 w-4" />
        </button>
        <span className="ml-auto text-xs text-gray-500">
          {Math.round(scale * 100)}%
        </span>
        {showHeatmap && (
          <span className="rounded bg-orange-600 px-2 py-0.5 text-xs text-white font-medium">
            AI Heatmap
          </span>
        )}
      </div>

      {/* Canvas area */}
      <div
        className="relative flex items-center justify-center overflow-auto bg-black"
        style={{ maxHeight: 520 }}
        onWheel={handleWheel}
      >
        {loading && (
          <div className="absolute inset-0 flex items-center justify-center bg-black/60 z-10">
            <span className="text-sm text-gray-300 animate-pulse">
              Loading image…
            </span>
          </div>
        )}
        {error && (
          <div className="absolute inset-0 flex items-center justify-center bg-black/80 z-10">
            <span className="text-sm text-red-400">{error}</span>
          </div>
        )}
        <canvas
          ref={canvasRef}
          style={{
            transform: `scale(${scale})`,
            transformOrigin: 'center center',
            transition: 'transform 0.15s ease',
            display: 'block',
            maxWidth: '100%',
          }}
          aria-label="DICOM medical image viewer"
        />
      </div>
    </div>
  )
}
