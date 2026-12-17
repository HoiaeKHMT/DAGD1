import { z } from 'zod'
import type { AiModel, Evidence, Farm, Product, ProductDetail, PromptTemplate } from '../../types/api'
import { blankToNull, dateTime, decimal, evidencePayload, metadataJson, optional, required, textContent, uuid, type Choice } from '../../schemas/catalog'
import { formatPrice, formatTime, localDateTime } from '../../utils/format'
import type { Definition } from './Catalog'

const strong = (value: string) => <strong className="record-name">{value}</strong>
export const evidenceTypes: Choice[] = [
  { value: 'cultivation_diary', label: 'Nhật ký canh tác' },
  { value: 'iot_sensor', label: 'Cảm biến IoT' },
  { value: 'harvest_event', label: 'Sự kiện thu hoạch' },
  { value: 'quality_cert', label: 'Chứng nhận chất lượng' },
  { value: 'image_meta', label: 'Metadata hình ảnh' },
]
const evidenceLabel = (value: string) => evidenceTypes.find(choice => choice.value === value)?.label ?? value

export const farmDefinition: Definition<Farm> = {
  key: 'farms', title: 'Danh sách nông trại', singular: 'nông trại', name: farm => farm.name,
  columns: [
    { title: 'Nông trại', render: farm => strong(farm.name) },
    { title: 'Địa điểm', render: farm => farm.location },
    { title: 'Tiêu chuẩn', render: farm => farm.standards || '—' },
  ],
  fields: () => [
    { name: 'name', label: 'Tên nông trại', rule: required(255) },
    { name: 'location', label: 'Địa điểm', rule: required(500) },
    { name: 'standards', label: 'Tiêu chuẩn (tùy chọn)', rule: optional(255) },
  ],
  values: farm => ({ name: farm.name, location: farm.location, standards: farm.standards ?? '' }),
  payload: values => ({ ...values, standards: blankToNull(values.standards) }),
  details: farm => [['Mã định danh', farm.id], ['Tên nông trại', farm.name], ['Địa điểm', farm.location], ['Tiêu chuẩn', farm.standards]],
  deleteWarning: 'Xóa nông trại có thể xóa sản phẩm, bằng chứng và lịch sử nội dung liên quan. Chỉ thực hiện khi đã kiểm tra dữ liệu.',
}

export function productDefinition(farmChoices: Choice[]): Definition<Product, ProductDetail> {
  return {
    key: 'products', title: 'Danh sách sản phẩm', singular: 'sản phẩm', name: product => product.name,
    columns: [
      { title: 'Sản phẩm', render: product => strong(product.name) },
      { title: 'SKU', render: product => product.sku },
      { title: 'Nông trại', render: product => farmChoices.find(farm => farm.value === product.farm_id)?.label ?? product.farm_id },
      { title: 'Giá bán', render: product => formatPrice(product.price) },
    ],
    fields: () => [
      { name: 'farm_id', label: 'Nông trại', type: 'select', choices: [{ value: '', label: 'Chọn nông trại' }, ...farmChoices], rule: uuid },
      { name: 'name', label: 'Tên sản phẩm', rule: required(255) },
      { name: 'sku', label: 'SKU', rule: required(100) },
      { name: 'price', label: 'Giá bán (VND)', type: 'decimal', rule: decimal(10, 2) },
    ],
    values: product => ({ farm_id: product.farm_id, name: product.name, sku: product.sku, price: String(product.price) }),
    payload: values => values,
    details: product => [
      ['Mã định danh', product.id], ['Sản phẩm', product.name], ['SKU', product.sku],
      ['Nông trại', product.farm?.name ?? product.farm_id], ['Giá bán', formatPrice(product.price)], ['Tổng bằng chứng', product.total_evidences],
    ],
    deleteWarning: 'Xóa sản phẩm có thể xóa bằng chứng và lịch sử nội dung của sản phẩm.',
  }
}

export const evidenceDefinition: Definition<Evidence> = {
  key: 'evidences', title: 'Bằng chứng của sản phẩm', singular: 'bằng chứng', name: evidence => evidence.title,
  columns: [
    { title: 'Bằng chứng', render: evidence => strong(evidence.title) },
    { title: 'Loại', render: evidence => <span className="tag">{evidenceLabel(evidence.evidence_type)}</span> },
    { title: 'Mã lô', render: evidence => evidence.batch_code ?? '—' },
    { title: 'Ghi nhận', render: evidence => formatTime(evidence.recorded_at) },
  ],
  fields: () => [
    { name: 'title', label: 'Tiêu đề', rule: required(255) },
    { name: 'evidence_type', label: 'Loại bằng chứng', rule: required(50), help: 'Mã loại, ví dụ cultivation_diary hoặc iot_sensor.' },
    { name: 'batch_code', label: 'Mã lô (tùy chọn)', rule: optional(100) },
    { name: 'recorded_at', label: 'Thời gian ghi nhận', type: 'datetime-local', rule: dateTime, help: 'Nhập theo múi giờ của thiết bị.' },
    { name: 'content_text', label: 'Nội dung nguồn', type: 'textarea', rule: textContent },
    { name: 'metadata', label: 'Metadata JSON (tùy chọn)', type: 'textarea', rule: metadataJson },
  ],
  values: evidence => ({
    title: evidence.title, evidence_type: evidence.evidence_type, batch_code: evidence.batch_code ?? '', recorded_at: localDateTime(evidence.recorded_at),
    content_text: evidence.content_text, metadata: evidence.metadata ? JSON.stringify(evidence.metadata, null, 2) : '',
  }),
  payload: evidencePayload,
  details: evidence => [
    ['Mã định danh', evidence.id], ['Loại', evidenceLabel(evidence.evidence_type)], ['Mã lô', evidence.batch_code], ['Ghi nhận', formatTime(evidence.recorded_at)],
    ['Nội dung nguồn', evidence.content_text], ['Metadata', evidence.metadata ? <pre>{JSON.stringify(evidence.metadata, null, 2)}</pre> : null],
  ],
  deleteWarning: 'Xóa bằng chứng có thể làm mất liên kết nguồn của các lượt sinh nội dung đã lưu.',
}

export const modelDefinition: Definition<AiModel> = {
  key: 'models', title: 'Danh sách mô hình', singular: 'mô hình', paged: false, name: model => model.model_code,
  columns: [
    { title: 'Mã mô hình', render: model => strong(model.model_code) },
    { title: 'Nhà cung cấp', render: model => model.provider },
    { title: 'Môi trường', render: model => <span className="tag">{model.is_local ? 'Local' : 'Cloud'}</span> },
    { title: 'Input / Output (USD / 1M token)', render: model => `${model.input_cost_per_1m} / ${model.output_cost_per_1m}` },
  ],
  fields: () => [
    { name: 'model_code', label: 'Mã mô hình', rule: required(100) },
    { name: 'provider', label: 'Nhà cung cấp', rule: required(50), help: 'Adapter gọi mô hình hiện có Ollama, Groq và Google/Gemini.' },
    { name: 'is_local', label: 'Môi trường', type: 'select', initial: 'false', choices: [{value: 'false', label: 'Cloud'}, {value:'true', label: 'Local'}], rule: z.enum(['true','false']) },
    { name: 'input_cost_per_1m', label: 'Giá input (USD / 1M token)', initial: '0', type: 'decimal', rule: decimal(6, 4) },
    { name: 'output_cost_per_1m', label: 'Giá output (USD / 1M token)', initial: '0', type: 'decimal', rule: decimal(6, 4) },
  ],
  values: model => ({
    model_code: model.model_code, provider: model.provider, is_local: String(model.is_local),
    input_cost_per_1m: String(model.input_cost_per_1m), output_cost_per_1m: String(model.output_cost_per_1m),
  }),
  payload: values => ({ ...values, is_local: values.is_local === 'true' }),
  details: model => [['Mã định danh', model.id], ['Model', model.model_code], ['Nhà cung cấp', model.provider], ['Môi trường', model.is_local ? 'Local' : 'Cloud'],
    ['Giá input (USD / 1M token)', model.input_cost_per_1m], ['Giá output (USD / 1M token)', model.output_cost_per_1m]],
}

export const templateDefinition: Definition<PromptTemplate> = {
  key: 'templates', title: 'Danh sách mẫu prompt', singular: 'mẫu prompt', paged: false, name: template => template.title,
  columns: [
    { title: 'Mẫu prompt', render: template => strong(template.title) },
    { title: 'Kênh', render: template => template.target_channel },
    { title: 'Phiên bản', render: template => <span className="tag">{template.version}</span> },
  ],
  fields: () => [
    { name: 'title', label: 'Tiêu đề', rule: required(255) },
    { name: 'version', label: 'Phiên bản', initial: '1.0.0', rule: required(20), help: 'Ví dụ 1.0.0 hoặc 1.1.0.' },
    { name: 'target_channel', label: 'Mã kênh', rule: required(50), help: 'Ví dụ facebook, website, tiktok_script hoặc zalo_oa.' },
    { name: 'system_prompt', label: 'Chỉ dẫn hệ thống', type: 'textarea', rule: textContent },
    { name: 'prompt_template', label: 'Nội dung mẫu prompt', type: 'textarea', rule: textContent },
  ],
  values: template => ({ title: template.title, version: template.version, target_channel: template.target_channel, system_prompt: template.system_prompt, prompt_template: template.prompt_template }),
  payload: values => values,
  details: template => [
    ['Mã định danh', template.id], ['Tiêu đề', template.title], ['Phiên bản', template.version],
    ['Mã kênh', template.target_channel], ['Chỉ dẫn hệ thống', template.system_prompt], ['Nội dung mẫu prompt', template.prompt_template],
  ],
}
