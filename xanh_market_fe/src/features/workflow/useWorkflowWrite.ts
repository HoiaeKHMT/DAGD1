import { useMutation, useQueryClient } from '@tanstack/react-query'
import { toast } from 'sonner'

export function useWorkflowWrite<T, V>(mutationFn: (input: V) => Promise<T>, message: string) {
  const cache = useQueryClient()
  return useMutation({
    mutationFn,
    onSuccess: async () => {
      await Promise.all([
        cache.invalidateQueries({ queryKey: ['workflow'] }),
        cache.invalidateQueries({ queryKey: ['generation'] }),
      ])
      toast.success(message)
    },
  })
}
