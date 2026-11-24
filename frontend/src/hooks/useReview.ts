import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { getReview, createReview, updateReview } from '@/api/endpoints'
import type { Review } from '@/types'

export function useReview(studyId?: string) {
  const queryClient = useQueryClient()

  const query = useQuery<Review, Error>({
    queryKey: ['review', studyId],
    queryFn: () => {
      if (!studyId) throw new Error('Study ID is required')
      return getReview(studyId)
    },
    enabled: Boolean(studyId),
    retry: false,
  })

  const createMutation = useMutation({
    mutationFn: (body: { decision: string; notes?: string }) => {
      if (!studyId) throw new Error('Study ID is required')
      return createReview(studyId, body)
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['review', studyId] })
      queryClient.invalidateQueries({ queryKey: ['study', studyId] })
      queryClient.invalidateQueries({ queryKey: ['studies'] })
    },
  })

  const updateMutation = useMutation({
    mutationFn: ({ reviewId, body }: { reviewId: string; body: Partial<Review> }) => {
      return updateReview(reviewId, body)
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['review', studyId] })
      queryClient.invalidateQueries({ queryKey: ['study', studyId] })
      queryClient.invalidateQueries({ queryKey: ['studies'] })
    },
  })

  return {
    review: query.data,
    isLoading: query.isLoading,
    isError: query.isError,
    error: query.error,
    refetch: query.refetch,
    createReview: createMutation.mutateAsync,
    updateReview: updateMutation.mutateAsync,
    isSubmitting: createMutation.isPending || updateMutation.isPending,
  }
}
