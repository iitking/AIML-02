import { create } from 'zustand'

interface StudyState {
  selectedStudyId: string | null
  showHeatmap: boolean
  heatmapOpacity: number
  setSelectedStudy: (id: string | null) => void
  toggleHeatmap: () => void
  setHeatmapOpacity: (opacity: number) => void
}

export const useStudyStore = create<StudyState>()((set) => ({
  selectedStudyId: null,
  showHeatmap: false,
  heatmapOpacity: 0.4,
  setSelectedStudy: (id) => set({ selectedStudyId: id }),
  toggleHeatmap: () => set((state) => ({ showHeatmap: !state.showHeatmap })),
  setHeatmapOpacity: (opacity) => set({ heatmapOpacity: opacity }),
}))
