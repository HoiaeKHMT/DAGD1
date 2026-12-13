import { z } from 'zod'
import type { Payload } from '../services/catalog'

export interface Choice { value: string; label: string }
export interface Field {
  name: string
  label: string
  type?: 'textarea' | 'select' | 'datetime-local' | 'decimal'
  choices?: Choice[]
  initial?: string
  rule: z.ZodString | z.ZodType<string, string>
  help?: string
}

export const required = (max?: number) => {
  const rule = z.string().trim().min(1, 'Vui lòng nhập giá trị.')
  return max ? rule.max(max, `Tối đa ${max} ký tự.`) : rule
}
export const optional = (max: number) => z.string().trim().max(max, `Tối đa ${max} ký tự.`)
export const textContent = z.string().refine(value => value.trim().length > 0, 'Vui lòng nhập nội dung.')
export const uuid = z.uuid('Vui lòng chọn một bản ghi.')
export const dateTime = z.string().refine(value => value !== '' && Number.isFinite(Date.parse(value)), 'Vui lòng nhập thời gian hợp lệ.')
export const decimal = (whole: number, fraction: number) =>
  z.string().trim().refine(value => new RegExp(`^\\d{1,${whole}}(?:\\.\\d{1,${fraction}})?$`).test(value),
    `Nhập số không âm, tối đa ${whole} chữ số nguyên và ${fraction} chữ số thập phân. Dùng dấu chấm.`)

function isObject(value: unknown): value is Record<string, unknown> {
  return typeof value === 'object' && value !== null && !Array.isArray(value)
}

export const metadataJson = z.string().refine(value => {
  if (!value.trim()) return true
  try { return isObject(JSON.parse(value)) } catch { return false }
}, 'Metadata phải là một đối tượng JSON.')

export const commonEvidence = z.object({
  batch_code: z.string().max(100).nullable().optional(),
  evidence_type: required(50),
  recorded_at: z.iso.datetime({ offset: true }),
  title: required(255),
  content_text: textContent,
  metadata: z.record(z.string(), z.unknown()).nullable().optional(),
})

export type Values = Record<string, string>
export const blankToNull = (value: string) => value.trim() || null
export const evidencePayload = (values: Values, editing: boolean): Payload => ({
  ...(editing ? {} : { batch_code: blankToNull(values.batch_code) }),
  evidence_type: values.evidence_type,
  recorded_at: new Date(values.recorded_at).toISOString(),
  title: values.title,
  content_text: values.content_text,
  metadata: values.metadata.trim() ? JSON.parse(values.metadata) : null,
})

export function parseEvidenceBatch(value: string) {
  let data: unknown
  try { data = JSON.parse(value) } catch { throw new Error('JSON không hợp lệ.') }
  const result = z.array(commonEvidence.strict()).min(1, 'Nhập ít nhất một bằng chứng.').safeParse(data)
  if (!result.success) {
    const issue = result.error.issues[0]
    throw new Error(`${issue.path.length ? `Vị trí ${issue.path.join('.')} — ` : ''}${issue.message}`)
  }
  return result.data
}
