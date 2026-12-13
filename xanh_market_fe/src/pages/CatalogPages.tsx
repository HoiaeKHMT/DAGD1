import { useState, type FormEvent } from 'react'
import { FileJson, Search } from 'lucide-react'
import { useMutation, useQueryClient } from '@tanstack/react-query'
import { toast } from 'sonner'
import { EmptyState, ErrorState, LoadingState } from '../components/States'
import { Modal } from '../components/ui/Modal'
import { Catalog } from '../features/catalog/Catalog'
import { evidenceDefinition, evidenceTypes, farmDefinition, modelDefinition, productDefinition, templateDefinition } from '../features/catalog/definitions'
import { useCatalogOptions } from '../hooks/useCatalog'
import { parseEvidenceBatch } from '../schemas/catalog'
import { errorMessage } from '../services/api'
import { createEvidenceBatch, evidences, farms, models, products, templates } from '../services/catalog'

function Heading({ title, text }: { title: string; text: string }) {
  return <div className="page-heading"><h1>{title}</h1><p>{text}</p></div>
}

function SearchField({ label, value, onChange }: { label: string; value: string; onChange: (value: string) => void }) {
  return <label className="search-field">
    <Search size={17} aria-hidden />
    <input aria-label={label} placeholder={label} value={value} onChange={event => onChange(event.target.value)} />
  </label>
}

export function FarmsPage() {
  const [search, setSearch] = useState('')
  return <>
    <Heading title="Nông trại" text="Quản lý địa điểm, tiêu chuẩn và nguồn cung nông sản." />
    <div className="filters"><SearchField label="Tìm tên hoặc địa điểm" value={search} onChange={setSearch}/></div>
    <Catalog key={search.trim()} definition={farmDefinition} api={farms} filters={{ search: search.trim() || undefined }}/>
  </>
}

export function ProductsPage() {
  const choices = useCatalogOptions('farms', farms)
  const [keyword, setKeyword] = useState('')
  const [farmId, setFarmId] = useState('')
  const farmChoices = choices.data?.map(farm => ({ value: farm.id, label: farm.name })) ?? []
  const activeFarm = farmChoices.some(farm => farm.value === farmId) ? farmId : ''
  return <>
    <Heading title="Sản phẩm" text="Xem thông tin sản phẩm, giá bán và nông trại cung cấp." />
    {choices.isPending ? <LoadingState /> : choices.isError ? <ErrorState error={choices.error} retry={() => void choices.refetch()} />
      : farmChoices.length === 0 ? <div className="notice">Thêm một nông trại trước khi tạo sản phẩm.</div> : <>
        <div className="filters">
          <SearchField label="Tìm tên hoặc SKU" value={keyword} onChange={setKeyword}/>
          <div className="filter-label"><label htmlFor="product-farm">Nông trại</label><select id="product-farm" value={activeFarm} onChange={event => setFarmId(event.target.value)}>
            <option value="">Tất cả nông trại</option>
            {farmChoices.map(farm => <option value={farm.value} key={farm.value}>{farm.label}</option>)}
          </select></div>
        </div>
        <Catalog key={JSON.stringify([activeFarm, keyword.trim()])} definition={productDefinition(farmChoices)} api={products}
          filters={{ farm_id: activeFarm || undefined, keyword: keyword.trim() || undefined }}/>
      </>}
  </>
}

function BatchEvidence({ productId, onClose }: { productId: string; onClose: () => void }) {
  const [value, setValue] = useState('')
  const [validation, setValidation] = useState('')
  const cache = useQueryClient()
  const mutation = useMutation({
    mutationFn: (items: ReturnType<typeof parseEvidenceBatch>) => createEvidenceBatch(productId, items),
    onSuccess: async (items) => {
      toast.success(`Đã thêm ${items.length} bằng chứng`)
      await cache.invalidateQueries({ queryKey: ['catalog'] })
      onClose()
    },
    onError: error => toast.error(errorMessage(error)),
  })
  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setValidation('')
    mutation.reset()
    try {
      mutation.mutate(parseEvidenceBatch(value))
    } catch (error) {
      setValidation(error instanceof Error ? error.message : 'Không đọc được dữ liệu.')
    }
  }
  return <Modal title="Nhập bằng chứng hàng loạt" description="Dán mảng JSON. Mỗi phần tử cần evidence_type, recorded_at (ISO 8601 có múi giờ), title và content_text." onClose={onClose} busy={mutation.isPending}>
    <form onSubmit={submit} className="record-form">
      <div className="field"><label htmlFor="evidence-json">Dữ liệu JSON</label><textarea id="evidence-json" rows={9} value={value} onChange={event => setValue(event.target.value)} spellCheck={false} aria-invalid={Boolean(validation)} aria-describedby={validation ? "evidence-json-error" : undefined} /></div>
      {validation && <p id="evidence-json-error" className="validation" role="alert">{validation}</p>}
      {mutation.isError && <ErrorState error={mutation.error}/>}
      <div className="dialog-actions">
        <button type="button" className="button secondary" disabled={mutation.isPending} onClick={onClose}>Hủy</button>
        <button type="submit" className="button primary" disabled={mutation.isPending}>{mutation.isPending ? 'Đang nhập…' : 'Nhập bằng chứng'}</button>
      </div>
    </form>
  </Modal>
}

function ProductEvidence({ productId }: { productId: string }) {
  const [type, setType] = useState('')
  const [from, setFrom] = useState('')
  const [to, setTo] = useState('')
  const [batch, setBatch] = useState(false)
  const fromDate = from ? new Date(from).toISOString() : undefined
  const toDate = to ? new Date(to).toISOString() : undefined
  const reversed = Boolean(fromDate && toDate && fromDate > toDate)
  return <>
    <div className="filters">
      <div className="filter-label"><label htmlFor="evidence-type">Loại bằng chứng</label>
        <select id="evidence-type" value={type} onChange={event => setType(event.target.value)}>
          <option value="">Tất cả loại</option>
          {evidenceTypes.map(item => <option value={item.value} key={item.value}>{item.label}</option>)}
        </select>
      </div>
      <label className="filter-label">Từ thời điểm<input type="datetime-local" value={from} onChange={event => setFrom(event.target.value)}/></label>
      <label className="filter-label">Đến thời điểm<input type="datetime-local" value={to} onChange={event => setTo(event.target.value)}/></label>
    </div>
    {reversed ? <p className="validation" role="alert">Thời điểm bắt đầu phải trước hoặc bằng thời điểm kết thúc.</p> :
      <Catalog key={JSON.stringify([type, fromDate, toDate])} definition={evidenceDefinition} api={evidences(productId)} scope={productId}
        filters={{ evidence_type: type || undefined, from_date: fromDate, to_date: toDate }}
        extra={<button className="button secondary" type="button" onClick={() => setBatch(true)}><FileJson size={17}/> Nhập JSON</button>}/>}
    {batch && <BatchEvidence productId={productId} onClose={() => setBatch(false)} />}
  </>
}

export function EvidencePage() {
  const choices = useCatalogOptions('products', products)
  const [productId, setProductId] = useState('')
  const activeProduct = choices.data?.some(product => product.id === productId) ? productId : ''
  return <>
    <Heading title="Bằng chứng" text="Quản lý nhật ký, số liệu và chứng nhận theo từng sản phẩm." />
    {choices.isPending ? <LoadingState /> : choices.isError ? <ErrorState error={choices.error} retry={() => void choices.refetch()} />
      : <><div className="filters">
        <div className="filter-label"><label htmlFor="evidence-product">Sản phẩm</label>
          <select id="evidence-product" value={activeProduct} onChange={event => setProductId(event.target.value)}>
            <option value="">Chọn sản phẩm</option>
            {choices.data.map(product => <option value={product.id} key={product.id}>{product.name} ({product.sku})</option>)}
          </select>
        </div>
      </div>
      {activeProduct ? <ProductEvidence key={activeProduct} productId={activeProduct} /> :
        <div className="panel"><EmptyState message={choices.data.length ? 'Chọn sản phẩm để xem bằng chứng.' : 'Thêm sản phẩm trước khi quản lý bằng chứng.'}/></div>}
      </>}
  </>
}

export function AiPage() {
  const [tab, setTab] = useState<'models' | 'templates'>('models')
  const [provider, setProvider] = useState('')
  const [environment, setEnvironment] = useState('')
  const [channel, setChannel] = useState('')
  return <>
    <Heading title="Cấu hình AI" text="Quản lý danh mục mô hình, giá token và mẫu prompt theo kênh." />
    <div className="tabs" role="group" aria-label="Nhóm cấu hình">
      <button type="button" aria-pressed={tab === 'models'} onClick={() => setTab('models')}>Mô hình AI</button>
      <button type="button" aria-pressed={tab === 'templates'} onClick={() => setTab('templates')}>Mẫu prompt</button>
    </div>
    {tab === 'models' ? <>
      <div className="filters">
        <SearchField label="Lọc theo nhà cung cấp" value={provider} onChange={setProvider}/>
        <div className="filter-label"><label htmlFor="model-environment">Môi trường</label><select id="model-environment" value={environment} onChange={event => setEnvironment(event.target.value)}>
          <option value="">Tất cả môi trường</option><option value="local">Local</option><option value="cloud">Cloud</option>
        </select></div>
      </div>
      <Catalog key={JSON.stringify(['models', provider.trim(), environment])} definition={modelDefinition} api={models}
        filters={{ provider: provider.trim() || undefined, is_local: environment ? environment === 'local' : undefined }}/>
    </> : <>
      <div className="filters"><SearchField label="Lọc theo mã kênh" value={channel} onChange={setChannel}/></div>
      <Catalog key={`templates-${channel.trim()}`} definition={templateDefinition} api={templates} filters={{ target_channel: channel.trim() || undefined }}/>
    </>}
  </>
}
