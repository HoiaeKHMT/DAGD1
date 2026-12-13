import { request, requestCsv } from '../../services/api'
import type { Decimal, Page } from '../../types/api'
import type { GenerationRun } from '../generation/api'

export const runStatuses = ['DRAFT', 'IN_REVIEW', 'APPROVED', 'REJECTED', 'PUBLISHED', 'FAILED'] as const
export type RunStatus = typeof runStatuses[number]

export interface Revision {
  id: string
  version_no: number
  edited_content: string
  edit_distance: number
  edit_ratio: number
  updated_by: string
  updated_at: string
}

export interface RevisionDiff {
  diff_text?: string | null
  edit_distance: number
  edit_ratio: number
}

export interface PublishedPost {
  id: string
  revision_id: string
  run_id?: string | null
  published_channel: string
  external_post_url?: string | null
  published_at: string
}

type Dates = { start_date?: string; end_date?: string }
export interface BenchmarkMetric {
  model_id: string
  model_code: string
  provider: string
  is_local: boolean
  total_runs: number
  avg_latency_ms: number
  avg_factuality_score: number | null
  avg_edit_ratio: number
  avg_edit_distance: number
  total_cost_usd: Decimal
}
interface Benchmark {
  time_range: { from: string; to: string }
  metrics: BenchmarkMetric[]
}

export const listRuns = (params: { status?: string; product_id?: string; page: number; limit: number }, signal: AbortSignal) =>
  request<Page<GenerationRun>>('GET', '/generation-runs', { params, signal })

export const getRun = (id: string, signal: AbortSignal) =>
  request<GenerationRun>('GET', `/generation-runs/${encodeURIComponent(id)}`, { signal })

export const addRevision = (id: string, body: { edited_content: string; updated_by: string }) =>
  request<Revision>('POST', `/generation-runs/${encodeURIComponent(id)}/revisions`, { body })

export const getDiff = (target: string, base: string, signal: AbortSignal) =>
  request<RevisionDiff>('GET', `/revisions/${encodeURIComponent(target)}/diff`, { params: { compare_with: base }, signal })

export const setApproval = (id: string, body: { status: 'APPROVED' | 'REJECTED'; reviewer: string; review_notes: string | null }) =>
  request<{ run_id: string; status: string }>('PATCH', `/generation-runs/${encodeURIComponent(id)}/status`, { body })

export const publishRevision = (id: string, body: { published_channel: string; external_post_url: string | null }) =>
  request<PublishedPost>('POST', `/revisions/${encodeURIComponent(id)}/publish`, { body })

export const listPublished = (params: { channel?: string; from_date?: string; to_date?: string; page: number; limit: number }, signal: AbortSignal) =>
  request<Page<PublishedPost>>('GET', '/published-posts', { params, signal })

export const getBenchmarks = (params: Dates & { product_id?: string; channel?: string }, signal: AbortSignal) =>
  request<Benchmark>('GET', '/analytics/model-benchmarks', { params, signal })

export async function getDataset(format: 'json' | 'csv', dates: Dates) {
  if (format === 'csv') return requestCsv('/analytics/export-dataset', { ...dates, format })
  const rows = await request<unknown[]>('GET', '/analytics/export-dataset', { params: { ...dates, format } })
  return new Blob([JSON.stringify(rows, null, 2)], { type: 'application/json' })
}
