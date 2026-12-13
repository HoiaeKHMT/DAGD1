import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { toast } from 'sonner'
import { errorMessage } from '../services/api'
import { listOptions, type Filters, type Payload, type Resource } from '../services/catalog'

export function useCatalogList<T>(key: string, api: Resource<T, unknown>, filters: Filters, scope?: string) {
  return useQuery({
    queryKey: ['catalog', key, 'list', scope ?? '', filters],
    queryFn: ({ signal }) => api.list(filters, signal),
  })
}

export function useCatalogOptions<T>(key: string, api: Resource<T, unknown>) {
  return useQuery({
    queryKey: ['catalog', key, 'options'],
    queryFn: ({ signal }) => listOptions(api, signal),
  })
}

export function useCatalogMutations<T>(api: Resource<T, unknown>) {
  const cache = useQueryClient()
  const refresh = () => cache.invalidateQueries({ queryKey: ['catalog'] })
  const save = useMutation({
    mutationFn: ({ id, body }: { id?: string; body: Payload }) => id ? api.update(id, body) : api.create(body),
    onSuccess: async (_, variables) => {
      toast.success(variables.id ? 'Đã lưu thay đổi' : 'Đã thêm bản ghi')
      await refresh()
    },
    onError: (error) => toast.error(errorMessage(error)),
  })
  const remove = useMutation({
    mutationFn: api.remove,
    onSuccess: async () => {
      toast.success('Đã xóa bản ghi')
      await refresh()
    },
    onError: (error) => toast.error(errorMessage(error)),
  })
  return { save, remove }
}
