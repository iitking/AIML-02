import { Eye, EyeOff, Layers, Sliders } from 'lucide-react'

interface HeatmapOverlayProps {
  showHeatmap: boolean
  onToggleHeatmap: () => void
  opacity: number
  onOpacityChange: (opacity: number) => void
  hasHeatmap: boolean
  showMask?: boolean
  onToggleMask?: () => void
  hasMask?: boolean
}

export function HeatmapOverlay({
  showHeatmap,
  onToggleHeatmap,
  opacity,
  onOpacityChange,
  hasHeatmap,
  showMask = false,
  onToggleMask,
  hasMask = false,
}: HeatmapOverlayProps) {
  return (
    <div className="card space-y-4">
      <div className="flex items-center justify-between border-b border-gray-100 pb-2">
        <div className="flex items-center gap-2">
          <Layers className="h-4 w-4 text-primary-600" />
          <h4 className="text-sm font-semibold text-gray-900">
            Explainability & Overlays
          </h4>
        </div>
        <span className="text-xs text-gray-400">Grad-CAM + Segmentation</span>
      </div>

      {/* Grad-CAM Heatmap Toggle */}
      <div className="space-y-2">
        <div className="flex items-center justify-between">
          <span className="text-sm font-medium text-gray-700">
            Grad-CAM Heatmap
          </span>
          <button
            type="button"
            disabled={!hasHeatmap}
            onClick={onToggleHeatmap}
            className={`inline-flex items-center gap-1.5 px-3 py-1.5 rounded-md text-xs font-medium transition-colors ${
              !hasHeatmap
                ? 'bg-gray-100 text-gray-400 cursor-not-allowed'
                : showHeatmap
                ? 'bg-orange-600 text-white hover:bg-orange-700'
                : 'bg-gray-200 text-gray-700 hover:bg-gray-300'
            }`}
          >
            {showHeatmap ? (
              <>
                <Eye className="h-3.5 w-3.5" /> Visible
              </>
            ) : (
              <>
                <EyeOff className="h-3.5 w-3.5" /> Hidden
              </>
            )}
          </button>
        </div>

        {/* Heatmap Opacity Slider */}
        {showHeatmap && hasHeatmap && (
          <div className="pt-1">
            <div className="flex items-center justify-between text-xs text-gray-500 mb-1">
              <span className="flex items-center gap-1">
                <Sliders className="h-3 w-3" /> Heatmap Opacity
              </span>
              <span>{Math.round(opacity * 100)}%</span>
            </div>
            <input
              type="range"
              min="0.1"
              max="0.9"
              step="0.05"
              value={opacity}
              onChange={(e) => onOpacityChange(parseFloat(e.target.value))}
              className="w-full h-1.5 bg-gray-200 rounded-lg appearance-none cursor-pointer accent-orange-600"
            />
          </div>
        )}
      </div>

      {/* Segmentation Mask Toggle */}
      {onToggleMask && (
        <div className="border-t border-gray-100 pt-3 flex items-center justify-between">
          <div>
            <span className="text-sm font-medium text-gray-700 block">
              Lung Mask (U-Net)
            </span>
            <span className="text-[11px] text-gray-400">
              Anatomical boundary segmentation
            </span>
          </div>
          <button
            type="button"
            disabled={!hasMask}
            onClick={onToggleMask}
            className={`inline-flex items-center gap-1.5 px-3 py-1.5 rounded-md text-xs font-medium transition-colors ${
              !hasMask
                ? 'bg-gray-100 text-gray-400 cursor-not-allowed'
                : showMask
                ? 'bg-primary-600 text-white hover:bg-primary-700'
                : 'bg-gray-200 text-gray-700 hover:bg-gray-300'
            }`}
          >
            {showMask ? 'Enabled' : 'Disabled'}
          </button>
        </div>
      )}

      {!hasHeatmap && (
        <p className="text-[11px] text-gray-400 italic">
          No Grad-CAM activation map available. Run inference first.
        </p>
      )}
    </div>
  )
}
