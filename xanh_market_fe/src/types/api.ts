export type Decimal = number | string

export interface ApiEnvelope<T> {
  success: boolean
  data?: T | null
  message?: string | null
  error?: { code: string; message: string; details?: unknown[] | null } | null
  timestamp: string
}

export interface Page<T> {
  total: number
  items: T[]
  page: number
  limit: number
}

export interface Farm {
  id: string
  name: string
  location: string
  standards: string | null
}

export interface Product {
  id: string
  farm_id: string
  name: string
  sku: string
  price: Decimal
}

export interface ProductDetail extends Product {
  farm: Farm | null
  total_evidences: number | null
}

export interface Evidence {
  id: string
  product_id: string
  batch_code: string | null
  evidence_type: string
  recorded_at: string
  title: string
  content_text: string
  metadata: Record<string, unknown> | null
}

export interface AiModel {
  id: string
  model_code: string
  provider: string
  is_local: boolean
  input_cost_per_1m: Decimal
  output_cost_per_1m: Decimal
}

export interface PromptTemplate {
  id: string
  title: string
  version: string
  target_channel: string
  system_prompt: string
  prompt_template: string
}
