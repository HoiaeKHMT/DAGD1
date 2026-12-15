import { useRef, useState, type FormEvent } from 'react'
import { useIsMutating, useMutation, useQuery } from '@tanstack/react-query'
import { ArrowLeft, ArrowRight, LoaderCircle, Sparkles } from 'lucide-react'
import { z } from 'zod'
import { Link } from 'react-router-dom'
import { EmptyState, ErrorState, LoadingState } from '../components/States'
import { EvidencePicker } from '../features/generation/EvidencePicker'
import { GenerationResult } from '../features/generation/GenerationResult'
import { compareModels, generate, type GenerationInput } from '../features/generation/api'
import { useCatalogOptions } from '../hooks/useCatalog'
import { farms, models, products, templates } from '../services/catalog'
import type { Evidence } from '../types/api'
import { formatPrice } from '../utils/format'
import './generation.css'
import './workflow.css'

const steps = ['Thiết lập yêu cầu', 'Chọn bằng chứng', 'Sinh nội dung']
const generationKey = ['generation', 'create']
const setup = z.object({
  product: z.guid('Chọn một sản phẩm.'),
  template: z.guid('Chọn một mẫu prompt.'),
  temperature: z.string().trim().min(1, 'Nhập temperature.').pipe(z.coerce.number<string>().min(0, 'Temperature phải từ 0 đến 2.').max(2, 'Temperature phải từ 0 đến 2.')),
  maxTokens: z.string().trim().min(1, 'Nhập số token tối đa.').pipe(z.coerce.number<string>().int('Nhập số nguyên.').min(50, 'Số token tối đa phải từ 50 đến 8192.').max(8192, 'Số token tối đa phải từ 50 đến 8192.')),
})

export default function GenerationPage({ batch = false }: { batch?: boolean }) {
  const [comparedModels, setComparedModels] = useState<string[]>([])
  const [step, setStep] = useState(0)
  const [farmId, setFarmId] = useState('')
  const [draft, setDraft] = useState({ product: '', model: '', template: '', temperature: '0.4', maxTokens: '1000' })
  const [issue, setIssue] = useState('')
  const [selection, setSelection] = useState(() => new Map<string, Evidence>())
  const inFlight = useRef(false)
  const farmsQuery = useCatalogOptions('farms', farms)
  const productsQuery = useCatalogOptions('products', products)
  const modelsQuery = useCatalogOptions('models', models)
  const templatesQuery = useCatalogOptions('templates', templates)
  const product = useQuery({
    queryKey: ['catalog', 'products', 'detail', draft.product],
    enabled: Boolean(draft.product),
    queryFn: ({ signal }) => products.detail(draft.product, signal),
  })
  const mutation = useMutation({
    mutationKey: generationKey,
    mutationFn: async ({ body, modelIds }: { body: Omit<GenerationInput, 'model_id'>; modelIds: string[] }) => batch
      ? { kind: 'batch' as const, result: await compareModels({ ...body, model_ids: modelIds }) }
      : { kind: 'single' as const, result: await generate({ ...body, model_id: modelIds[0] }) },
  })
  const busy = useIsMutating({ mutationKey: generationKey }) > 0
  const catalogs = [farmsQuery, productsQuery, modelsQuery, templatesQuery]
  const failure = catalogs.find(query => query.isError)
  const availableProducts = productsQuery.data?.filter(item => !farmId || item.farm_id === farmId) ?? []
  const model = modelsQuery.data?.find(item => item.id === draft.model)
  const template = templatesQuery.data?.find(item => item.id === draft.template)

  function setField(field: keyof typeof draft, value: string) {
    setDraft(previous => ({ ...previous, [field]: value }))
    setIssue('')
    if (field === 'product') setSelection(new Map())
    mutation.reset()
  }

  function validateSetup() {
    const parsed = setup.safeParse(draft)
    if (!parsed.success) {
      setIssue(parsed.error.issues[0].message)
      return
    }
    const modelIds = batch ? comparedModels : draft.model ? [draft.model] : []
    if (modelIds.length < (batch ? 2 : 1) || !modelIds.every(id => modelsQuery.data?.some(item => item.id === id))) {
      setIssue(batch ? 'Chọn ít nhất hai mô hình khác nhau.' : 'Chọn một mô hình AI.')
      return
    }
    if (product.data?.id !== draft.product || !template) {
      setIssue('Hãy kiểm tra lại sản phẩm, mô hình AI và mẫu prompt.')
      return
    }
    return { ...parsed.data, modelIds }
  }

  function toggleEvidence(item: Evidence) {
    if (item.product_id !== draft.product) {
      setIssue('Bằng chứng này không thuộc sản phẩm đã chọn.')
      return
    }
    setSelection(previous => {
      const next = new Map(previous)
      if (next.has(item.id)) next.delete(item.id)
      else next.set(item.id, item)
      return next
    })
    setIssue('')
    mutation.reset()
  }

  function evidenceIds() {
    if (!selection.size) {
      setIssue('Chọn ít nhất một bằng chứng để tiếp tục.')
      return
    }
    if ([...selection.values()].some(item => item.product_id !== draft.product)) {
      setIssue('Có bằng chứng không thuộc sản phẩm đã chọn.')
      return
    }
    return [...selection.keys()]
  }

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (busy || inFlight.current || mutation.isSuccess) return
    const values = validateSetup()
    if (!values) { setStep(0); return }
    const evidence_ids = evidenceIds()
    if (!evidence_ids) { setStep(1); return }
    inFlight.current = true
    try {
      await mutation.mutateAsync({
        modelIds: values.modelIds,
        body: {
          product_id: values.product, template_id: values.template, evidence_ids,
          parameters: { temperature: values.temperature, max_tokens: values.maxTokens },
        },
      })
    } catch {
      // The mutation exposes the normalized error to the user.
    } finally {
      inFlight.current = false
    }
  }

  function goBack() {
    setIssue('')
    setStep(step - 1)
  }

  return <>
    <div className="page-heading"><h1>{batch ? 'So sánh mô hình' : 'Tạo nội dung'}</h1><p>{batch ? 'Dùng cùng sản phẩm, prompt, tham số và bằng chứng để đối sánh các mô hình. Backend xử lý từng mô hình theo thứ tự.' : 'Chọn dữ liệu nguồn cho sản phẩm rồi xem nội dung AI và kết quả đối chiếu theo từng khẳng định.'}</p></div>
    <ol className="generation-steps" aria-label="Tiến trình tạo nội dung">
      {steps.map((label, index) => <li key={label} aria-current={step === index ? 'step' : undefined} data-complete={step > index}>
        <span>{index + 1}</span>{label}
      </li>)}
    </ol>
    {catalogs.some(query => query.isPending) ? <LoadingState /> : failure
      ? <ErrorState error={failure.error} retry={() => { void Promise.all(catalogs.map(query => query.refetch())) }} />
      : <section className="panel generation-section" aria-label={steps[step]}>
        <h2>{steps[step]}</h2>
        {step === 0 && <form className="record-form" noValidate onSubmit={event => {
          event.preventDefault()
          if (validateSetup()) { setIssue(''); setStep(1) }
        }}>
          <div className="generation-fields">
            <label className="field">Nông trại
              <select aria-label="Nông trại" value={farmId} onChange={event => { setFarmId(event.target.value); setField('product', '') }}>
                <option value="">Tất cả nông trại</option>
                {farmsQuery.data?.map(item => <option key={item.id} value={item.id}>{item.name}</option>)}
              </select>
            </label>
            <label className="field">Sản phẩm
              <select aria-label="Sản phẩm" value={draft.product} onChange={event => setField('product', event.target.value)}>
                <option value="">Chọn sản phẩm</option>
                {availableProducts.map(item => <option key={item.id} value={item.id}>{item.name} ({item.sku})</option>)}
              </select>
            </label>
          </div>
          {!availableProducts.length && <EmptyState message="Chưa có sản phẩm trong phạm vi đã chọn." />}
          {draft.product && (product.isPending ? <LoadingState /> : product.isError ? <ErrorState error={product.error} retry={() => void product.refetch()} />
            : product.data && <div className="notice"><strong>{product.data.name}</strong>
              <p>SKU {product.data.sku} · {formatPrice(product.data.price)}{product.data.total_evidences != null && ` · ${product.data.total_evidences} bằng chứng`}</p>
              {product.data.farm && <p>{product.data.farm.name} · {product.data.farm.location}</p>}
            </div>)}
          <div className="generation-fields">
            {batch ? <fieldset className="field"><legend>Mô hình đối sánh</legend><div className="workflow-checks">
              {modelsQuery.data?.map(item => <label key={item.id}><input type="checkbox" checked={comparedModels.includes(item.id)} onChange={event => {
                setComparedModels(previous => event.target.checked ? [...previous, item.id] : previous.filter(id => id !== item.id))
                setIssue('')
                mutation.reset()
              }}/>{item.model_code} ({item.provider})</label>)}
              {(modelsQuery.data?.length ?? 0) < 2 && <p className="muted">Cần ít nhất hai mô hình trong Cấu hình AI.</p>}
            </div></fieldset> : <label className="field">Mô hình AI
              <select aria-label="Mô hình AI" value={draft.model} onChange={event => setField('model', event.target.value)}>
                <option value="">Chọn mô hình</option>
                {modelsQuery.data?.map(item => <option key={item.id} value={item.id}>{item.model_code} ({item.provider})</option>)}
              </select>
            </label>}
            <label className="field">Mẫu prompt
              <select aria-label="Mẫu prompt" value={draft.template} onChange={event => setField('template', event.target.value)}>
                <option value="">Chọn mẫu prompt</option>
                {templatesQuery.data?.map(item => <option key={item.id} value={item.id}>{item.title} · v{item.version}</option>)}
              </select>
            </label>
            <label className="field">Temperature
              <input type="number" min="0" max="2" step="any" value={draft.temperature} onChange={event => setField('temperature', event.target.value)} />
            </label>
            <label className="field">Số token tối đa yêu cầu
              <input type="number" min="50" max="8192" step="1" value={draft.maxTokens} onChange={event => setField('maxTokens', event.target.value)} />
            </label>
          </div>
          {template && <p className="muted">Kênh {template.target_channel} · Phiên bản {template.version}</p>}
          {issue && <p className="validation" role="alert">{issue}</p>}
          <div className="dialog-actions"><button type="submit" className="button primary">Chọn bằng chứng <ArrowRight size={17}/></button></div>
        </form>}
        {step === 1 && <>
          <p className="muted">Chọn nguồn thuộc sản phẩm {product.data?.name} để gửi vào prompt.</p>
          <EvidencePicker key={draft.product} productId={draft.product} selected={selection} onToggle={toggleEvidence} />
          {issue && <p className="validation" role="alert">{issue}</p>}
          <div className="dialog-actions">
            <button type="button" className="button secondary" onClick={goBack}><ArrowLeft size={17}/> Quay lại</button>
            <button type="button" className="button primary" onClick={() => { if (evidenceIds()) { setIssue(''); setStep(2) } }}>Xem yêu cầu <ArrowRight size={17}/></button>
          </div>
        </>}
        {step === 2 && <form onSubmit={event => void submit(event)} className="record-form">
          <dl className="generation-metadata">
            <div><dt>Sản phẩm</dt><dd>{product.data?.name}</dd></div>
            <div><dt>Mô hình</dt><dd>{batch ? comparedModels.map(id => modelsQuery.data?.find(item => item.id === id)?.model_code ?? id).join(', ') : model?.model_code}</dd></div>
            <div><dt>Mẫu prompt</dt><dd>{template?.title} · v{template?.version}</dd></div>
            <div><dt>Nguồn đã chọn</dt><dd>{selection.size} bằng chứng</dd></div>
          </dl>
          <ul className="generation-source-summary">{[...selection.values()].map(item => <li key={item.id}>{item.title}</li>)}</ul>
          {busy && <p role="status" className="generation-title muted"><LoaderCircle size={18} className="animate-spin"/> Đang chờ Backend sinh nội dung…</p>}
          {mutation.isError && <ErrorState error={mutation.error} />}
          <div className="dialog-actions">
            <button type="button" className="button secondary" onClick={goBack} disabled={busy}><ArrowLeft size={17}/> Quay lại</button>
            {mutation.isSuccess
              ? <button type="button" className="button secondary" onClick={() => { mutation.reset(); setStep(0) }}>Thiết lập lượt mới</button>
              : <button type="submit" className="button primary" disabled={busy}><Sparkles size={17}/> {busy ? 'Đang sinh nội dung…' : batch ? 'Chạy đối sánh' : 'Sinh nội dung'}</button>}
          </div>
        </form>}
      </section>}
    {step === 2 && mutation.data?.kind === 'single' && <GenerationResult key={mutation.data.result.run_id} run={mutation.data.result} model={model} template={template} selected={selection} />}
    {step === 2 && mutation.data?.kind === 'batch' && <section className="generation-results" aria-label="Kết quả so sánh">
      <h2>Kết quả đối sánh</h2><p className="muted">{mutation.data.result.total_models} mô hình · {mutation.data.result.batch_id}</p>
      <div className="workflow-cards">{mutation.data.result.runs.map(run => <article key={run.run_id} className="panel workflow-panel workflow-report">
        <h3 className="record-name">{run.model_code}</h3><span className="tag">{run.is_local ? 'Local' : 'Cloud'} · {run.status}</span>
        {run.status === 'FAILED' ? <p className="validation">Mô hình không sinh được nội dung. Hãy kiểm tra cấu hình hoặc phản hồi của nhà cung cấp.</p> : <>
          <dl className="generation-metadata">
            <div><dt>Độ trễ</dt><dd>{run.latency_ms ?? '—'} ms</dd></div>
            <div><dt>Factuality theo quy tắc</dt><dd>{run.factuality_score ?? '—'}</dd></div>
            <div><dt>Chi phí ước tính</dt><dd>{run.estimated_cost ?? '—'} USD</dd></div>
          </dl><p className="workflow-text">{run.generated_text || 'Backend trả nội dung rỗng.'}</p>
          <Link className="button secondary" to={`/content?run=${encodeURIComponent(run.run_id)}`}>Mở lượt sinh</Link>
        </>}
      </article>)}</div>
    </section>}
  </>
}
