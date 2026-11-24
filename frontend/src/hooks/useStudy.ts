import { useQuery } from '@tanstack/react-query'
import { getStudy } from '@/api/endpoints'
import type { Study } from '@/types'

export function useStudy(id?: string) {
  const query = useQuery<Study, Error>({
    queryKey: ['study', id],
    queryFn: () => {
      if (!id) throw new Error('Study ID is required')
      return getStudy(id)
    },
    enabled: Boolean(id),
    refetchInterval: (query) => {
      const data = query.state.data
      return data?.status === 'processing' ? 3000 : false
    },
  })

  return {
    study: query.data,
    isLoading: query.isLoading,
    isError: query.isError,
    error: query.error,
    refetch: query.refetch,
  }
}
