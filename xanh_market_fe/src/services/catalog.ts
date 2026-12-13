import { request } from './api'
import type { AiModel, Evidence, Farm, Page, Product, ProductDetail, PromptTemplate } from '../types/api'

export type Filters = Record<string, string | number | boolean | undefined>
export type Payload = Record<string, unknown>

export interface Resource<T, D = T> {
  list: (params: Filters, signal: AbortSignal) => Promise<Page<T>>
  detail: (id: string, signal: AbortSignal) => Promise<D>
  create: (body: Payload) => Promise<T>
  update: (id: string, body: Payload) => Promise<T>
  remove: (id: string) => Promise<{ id: string }>
}

function resource<T, D = T>(collection: string, itemRoot = collection, paged = true): Resource<T, D> {
  const item = (id: string) => `${itemRoot}/${encodeURIComponent(id)}`
  return {
    list: async (params, signal) => {
      if (paged) return request<Page<T>>('GET', collection, { params, signal })
      const items = await request<T[]>('GET', collection, { params, signal })
      return { items, total: items.length, page: 1, limit: items.length || 1 }
    },
    detail: (id, signal) => request<D>('GET', item(id), { signal }),
    create: (body) => request<T>('POST', collection, { body }),
    update: (id, body) => request<T>('PUT', item(id), { body }),
    remove: (id) => request<{ id: string }>('DELETE', item(id)),
  }
}

export const farms = resource<Farm>('/farms')
export const products = resource<Product, ProductDetail>('/products')
export const models = resource<AiModel>('/ai-models', '/ai-models', false)
export const templates = resource<PromptTemplate>('/prompt-templates', '/prompt-templates', false)
export const evidences = (productId: string) => resource<Evidence>(
  `/products/${encodeURIComponent(productId)}/evidences`, '/evidences',
)
export const createEvidenceBatch = (productId: string, items: Payload[]) =>
  request<Evidence[]>('POST', `/products/${encodeURIComponent(productId)}/evidences/batch`, { body: { evidences: items } })

export async function listOptions<T>(api: Resource<T, unknown>, signal: AbortSignal) {
  const all: T[] = []
  for (let page = 1; ; page++) {
    const result = await api.list({ page, limit: 100 }, signal)
    all.push(...result.items)
    if (result.items.length === 0 || page * result.limit >= result.total) return all
  }
}
