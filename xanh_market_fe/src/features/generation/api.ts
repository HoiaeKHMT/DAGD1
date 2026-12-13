import { request } from '../../services/api'
import type { Decimal } from '../../types/api'

export interface GenerationInput {
  product_id: string
  model_id: string
  template_id: string
  evidence_ids: string[]
  parameters: { temperature: number; max_tokens: number }
}

export interface GroundedClaim {
  claim: string
  evidence_id?: string | null
  is_verified?: boolean
  confidence?: number | null
  verification_label?: string | null
}

export interface GenerationRun {
  run_id: string
  product_id: string
  model_id: string
  template_id: string
  parameters?: Record<string, unknown> | null
  generated_text: string
  grounded_claims?: GroundedClaim[] | null
  factuality_score?: number | null
  latency_ms?: number | null
  prompt_tokens?: number | null
  completion_tokens?: number | null
  estimated_cost?: Decimal | null
  status: string
  reviewer?: string | null
  review_notes?: string | null
  created_at: string
  evidences?: { evidence_id: string; is_cited?: boolean }[] | null
  initial_revision_id?: string | null
}

export interface Revision {
  edited_content: string
  edit_distance: number
  edit_ratio: number
  id: string
  version_no: number
  updated_by: string
  updated_at: string
}

export const generate = (body: GenerationInput) =>
  request<GenerationRun>('POST', '/generation-runs', { body, timeout: 180_000, redactServerError: true })

export const listRunRevisions = (runId: string, signal: AbortSignal) =>
  request<Revision[]>('GET', `/generation-runs/${encodeURIComponent(runId)}/revisions`, { signal })

export interface BatchComparison {
  batch_id: string
  total_models: number
  runs: (Pick<GenerationRun, 'run_id' | 'model_id' | 'status' | 'generated_text' | 'latency_ms' | 'factuality_score' | 'estimated_cost'> & {
    model_code: string
    is_local: boolean
  })[]
}

export type ComparisonInput = Omit<GenerationInput, 'model_id'> & { model_ids: string[] }

export const compareModels = (body: ComparisonInput) =>
  request<BatchComparison>('POST', '/generation-runs/batch-compare', { body, timeout: 240_000, redactServerError: true })
