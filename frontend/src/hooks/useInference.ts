import { useQuery } from '@tanstack/react-query'
import { getInferenceResult } from '@/api/endpoints'
import type { InferenceResult } from '@/types'

export function useInference(studyId?: string, studyStatus?: string) {
  const query = useQuery<InferenceResult, Error>({
    queryKey: ['inference', studyId],
    queryFn: () => {
      if (!studyId) throw new Error('Study ID is required')
      return getInferenceResult(studyId)
    },
    enabled: Boolean(studyId),
    refetchInterval: () => {
      return studyStatus === 'processing' ? 3000 : false
    },
    retry: 1,
  })

  return {
    inference: query.data,
    isLoading: query.isLoading,
    isError: query.isError,
    error: query.error,
    refetch: query.refetch,
  }
}
