import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { Eye } from 'lucide-react'
import { EmptyState, ErrorState, LoadingState } from '../../components/States'
import { Modal } from '../../components/ui/Modal'
import { evidenceTypes } from '../catalog/definitions'
import { useCatalogList } from '../../hooks/useCatalog'
import { evidences } from '../../services/catalog'
import type { Evidence } from '../../types/api'
import { formatTime } from '../../utils/format'

export function EvidenceDialog({ productId, id, onClose }: { productId: string; id: string; onClose: () => void }) {
  const query = useQuery({
    queryKey: ['catalog', 'evidences', 'detail', id],
    queryFn: ({ signal }) => evidences(productId).detail(id, signal),
  })
  const item = query.data
  return <Modal title="Chi tiết bằng chứng" onClose={onClose}>
    {query.isPending ? <LoadingState /> : query.isError ? <ErrorState error={query.error} retry={() => void query.refetch()} /> :
      item && <dl className="record-detail">
        <div><dt>Tiêu đề</dt><dd>{item.title}</dd></div>
        <div><dt>ID bằng chứng</dt><dd>{item.id}</dd></div>
        <div><dt>Loại</dt><dd>{evidenceTypeLabel(item.evidence_type)}</dd></div>
        <div><dt>Ghi nhận</dt><dd>{formatTime(item.recorded_at)}</dd></div>
        {item.batch_code && <div><dt>Mã lô</dt><dd>{item.batch_code}</dd></div>}
        <div><dt>Nội dung nguồn</dt><dd>{item.content_text}</dd></div>
        {item.metadata && <div><dt>Metadata nguồn</dt><dd><pre>{JSON.stringify(item.metadata, null, 2)}</pre></dd></div>}
      </dl>}
  </Modal>
}

function evidenceTypeLabel(type: string) {
  return evidenceTypes.find(item => item.value === type)?.label ?? type
}

export function EvidencePicker({ productId, selected, onToggle }: {
  productId: string
  selected: ReadonlyMap<string, Evidence>
  onToggle: (evidence: Evidence) => void
}) {
  const [kind, setKind] = useState('')
  const [search, setSearch] = useState('')
  const [page, setPage] = useState(1)
  const [detail, setDetail] = useState('')
  const list = useCatalogList('evidences', evidences(productId), { evidence_type: kind || undefined, page, limit: 20 }, productId)
  const keyword = search.trim().toLocaleLowerCase('vi')
  const visible = list.data?.items.filter(item => [item.title, item.content_text, item.batch_code].some(value =>
    value?.toLocaleLowerCase('vi').includes(keyword),
  ))
  return <>
    <div className="generation-fields">
      <label className="field">Loại bằng chứng
        <select aria-label="Loại bằng chứng" value={kind} onChange={event => { setKind(event.target.value); setPage(1) }}>
          <option value="">Tất cả loại</option>
          {evidenceTypes.map(item => <option value={item.value} key={item.value}>{item.label}</option>)}
        </select>
      </label>
      <label className="field">Tìm trên trang hiện tại
        <input value={search} onChange={event => setSearch(event.target.value)} placeholder="Tiêu đề, nội dung hoặc mã lô" />
      </label>
    </div>
    <p role="status" className="tag">Đã chọn {selected.size} bằng chứng</p>
    {list.isPending ? <LoadingState /> : list.isError ? <ErrorState error={list.error} retry={() => void list.refetch()} /> :
      visible?.length ? <ul className="generation-evidence-list">
        {visible.map(item => <li key={item.id}>
          <label>
            <input type="checkbox" checked={selected.has(item.id)} onChange={() => onToggle(item)} aria-label={`Chọn ${item.title}`} />
            <span><strong>{item.title}</strong><small>{evidenceTypeLabel(item.evidence_type)} · {formatTime(item.recorded_at)}{item.batch_code && ` · Lô ${item.batch_code}`}</small></span>
          </label>
          <button type="button" className="icon-button bordered" aria-label={`Xem ${item.title}`} onClick={() => setDetail(item.id)}><Eye size={17}/></button>
        </li>)}
      </ul> : <EmptyState message={list.data?.total || kind ? 'Không có bằng chứng phù hợp với bộ lọc.' : 'Sản phẩm chưa có bằng chứng. Hãy thêm dữ liệu nguồn trong mục Bằng chứng.'}/>}
    {list.data && list.data.total > list.data.limit && <div className="pagination">
      <button type="button" className="button secondary" onClick={() => setPage(page - 1)} disabled={page === 1}>Trang trước</button>
      <span>Trang {page} / {Math.ceil(list.data.total / list.data.limit)}</span>
      <button type="button" className="button secondary" onClick={() => setPage(page + 1)} disabled={page * list.data.limit >= list.data.total}>Trang sau</button>
    </div>}
    {detail && <EvidenceDialog productId={productId} id={detail} onClose={() => setDetail('')}/>}
  </>
}
