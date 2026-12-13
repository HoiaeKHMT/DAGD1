import axios from 'axios'
import type { ApiEnvelope } from '../types/api'

export const apiBaseUrl = (import.meta.env.VITE_API_BASE_URL?.trim() || 'http://localhost:8000/api/v1').replace(/\/+$/, '')
const client = axios.create({ baseURL: apiBaseUrl, timeout: 15000 })

class ApiError extends Error {
  constructor(message: string, readonly code?: string, readonly status?: number) {
    super(message)
  }
}

function normalize(error: unknown): ApiError {
  if (error instanceof ApiError) return error
  if (axios.isAxiosError<{ error?: { code?: string; message?: string }; detail?: unknown }>(error)) {
    const response = error.response
    if (!response) {
      return new ApiError(error.code === 'ECONNABORTED'
        ? 'API phản hồi quá thời gian chờ. Hãy kiểm tra kết quả trước khi gửi lại.'
        : 'Không kết nối được API. Kiểm tra Backend, địa chỉ API và cấu hình CORS.')
    }
    const data = response.data
    const message = data?.error?.message ?? (typeof data?.detail === 'string' ? data.detail : 'Yêu cầu API thất bại.')
    return new ApiError(message, data?.error?.code, response.status)
  }
  return new ApiError('Không đọc được phản hồi từ API.')
}

export function errorMessage(error: unknown): string {
  const failure = normalize(error)
  const label = [failure.status, failure.code].filter(Boolean).join(' · ')
  return label ? `${failure.message} (${label})` : failure.message
}

export async function request<T>(method: 'GET' | 'POST' | 'PUT' | 'PATCH' | 'DELETE', url: string, options?: {
  params?: Record<string, string | number | boolean | undefined>
  body?: object
  signal?: AbortSignal
  timeout?: number
  redactServerError?: boolean
}): Promise<T> {
  try {
    const response = await client.request<ApiEnvelope<T>>({ method, url, params: options?.params, data: options?.body, signal: options?.signal, timeout: options?.timeout })
    const payload = response.data
    if (payload?.success !== true || payload.data == null) {
      throw new ApiError(payload?.error?.message ?? 'Phản hồi API thiếu dữ liệu hợp lệ.', payload?.error?.code, response.status)
    }
    return payload.data
  } catch (error) {
    if (axios.isCancel(error)) throw error
    const failure = normalize(error)
    if (options?.redactServerError && (failure.code === 'MODEL_INVOCATION_FAILED' || (failure.status ?? 0) >= 500)) {
      const message = failure.code === 'MODEL_INVOCATION_FAILED'
        ? 'Không thể sinh nội dung. Hãy kiểm tra cấu hình hoặc thời gian phản hồi của mô hình.'
        : 'Backend gặp lỗi khi sinh nội dung.'
      throw new ApiError(message, failure.code, failure.status)
    }
    throw failure
  }
}

export async function requestCsv(url: string, params: Record<string, string | undefined>): Promise<Blob> {
  try {
    const response = await client.get<string>(url, { params, responseType: 'text', transformResponse: [value => value] })
    if (!String(response.headers['content-type']).toLowerCase().includes('text/csv')) {
      throw new ApiError('API không trả về tệp CSV.', undefined, response.status)
    }
    return new Blob([response.data], { type: 'text/csv;charset=utf-8' })
  } catch (error) {
    if (axios.isAxiosError(error) && typeof error.response?.data === 'string') {
      try { error.response.data = JSON.parse(error.response.data) } catch { /* Preserve non-JSON errors. */ }
    }
    throw normalize(error)
  }
}
