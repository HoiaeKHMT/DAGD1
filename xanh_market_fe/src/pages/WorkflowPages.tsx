import { useState, type FormEvent } from 'react'
import { useQuery } from '@tanstack/react-query'
import { Link, useSearchParams } from 'react-router-dom'
import { EmptyState, ErrorState, LoadingState } from '../components/States'
import { Modal } from '../components/ui/Modal'
import { useCatalogOptions } from '../hooks/useCatalog'
import { products } from '../services/catalog'
import { formatTime } from '../utils/format'
import { listRunRevisions, type GenerationRun, type Revision } from '../features/generation/api'
import { addRevision, getDiff, getRun, listPublished, listRuns, publishRevision, runStatuses, setApproval, type RunStatus } from '../features/workflow/api'
import { useWorkflowWrite } from '../features/workflow/useWorkflowWrite'
import './workflow.css'

type Mode = 'content' | 'review' | 'publish'
const labels: Record<RunStatus, string> = {
  DRAFT: 'Bản nháp', IN_REVIEW: 'Chờ duyệt', APPROVED: 'Đã duyệt', REJECTED: 'Từ chối', PUBLISHED: 'Đã ghi nhận xuất bản', FAILED: 'Thất bại',
}
const statusLabel = (status: string) => labels[status as RunStatus] ?? status
const percent = (value: number) => `${(value * 100).toLocaleString('vi-VN', { maximumFractionDigits: 2 })}%`
const modeTitles: Record<Mode, string> = { content: 'Quản lý nội dung', review: 'Kiểm duyệt', publish: 'Xuất bản' }
const defaultStatus: Record<Mode, string> = { content: '', review: 'IN_REVIEW', publish: 'APPROVED' }

function Pager({ page, total, onPage }: { page: number; total: number; onPage: (page: number) => void }) {
  const last = Math.max(1, Math.ceil(total / 20))
  if (last === 1 && page === 1) return null
  return <div className="pagination">
    <button type="button" className="button secondary" disabled={page <= 1} onClick={() => onPage(page - 1)}>Trang trước</button>
    <span>Trang {page} / {last}</span>
    <button type="button" className="button secondary" disabled={page >= last} onClick={() => onPage(page + 1)}>Trang sau</button>
  </div>
}

function RevisionEditor({ run, revisions }: { run: GenerationRun; revisions: Revision[] }) {
  const latest = revisions.at(-1)
  const [text, setText] = useState(latest?.edited_content ?? run.generated_text)
  const [editor, setEditor] = useState('')
  const [base, setBase] = useState('')
  const [target, setTarget] = useState('')
  const mutation = useWorkflowWrite((body: { edited_content: string; updated_by: string }) => addRevision(run.run_id, body), 'Đã lưu phiên bản và gửi duyệt')
  const diffReady = base !== target && revisions.some(item => item.id === base) && revisions.some(item => item.id === target)
  const diff = useQuery({
    queryKey: ['workflow', 'diff', run.run_id, base, target],
    enabled: diffReady,
    queryFn: ({ signal }) => getDiff(target, base, signal),
  })
  const onSave = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    if (!mutation.isPending && text.trim() && editor.trim()) mutation.mutate({ edited_content: text, updated_by: editor.trim() })
  }
  return <>
    <form className="record-form" onSubmit={onSave}>
      <label className="field">Người biên tập<input required maxLength={100} value={editor} onChange={event => setEditor(event.target.value)} /></label>
      <label className="field">Nội dung hiệu đính<textarea aria-label="Nội dung hiệu đính" rows={10} required value={text} onChange={event => setText(event.target.value)} /></label>
      <p className="muted">Lưu sẽ tạo một phiên bản mới và chuyển lượt sinh sang chờ duyệt.</p>
      {mutation.isError && <ErrorState error={mutation.error} />}
      <div><button className="button primary" disabled={!text.trim() || !editor.trim() || mutation.isPending}>{mutation.isPending ? 'Đang lưu…' : 'Lưu phiên bản'}</button></div>
    </form>
    <details><summary>So sánh hai phiên bản</summary>
      {revisions.length < 2 ? <EmptyState message="Cần ít nhất hai phiên bản để so sánh." /> : <>
        <div className="workflow-tools">
          <label className="field">Phiên bản gốc<select aria-label="Phiên bản gốc" value={base} onChange={event => setBase(event.target.value)}><option value="">Chọn phiên bản</option>{revisions.map(item => <option key={item.id} value={item.id}>v{item.version_no}</option>)}</select></label>
          <label className="field">Phiên bản đối chiếu<select aria-label="Phiên bản đối chiếu" value={target} onChange={event => setTarget(event.target.value)}><option value="">Chọn phiên bản</option>{revisions.map(item => <option key={item.id} value={item.id}>v{item.version_no}</option>)}</select></label>
        </div>
        {base && base === target && <p className="validation">Chọn hai phiên bản khác nhau.</p>}
        {diffReady && (diff.isPending ? <LoadingState /> : diff.isError ? <ErrorState error={diff.error} retry={() => void diff.refetch()} /> : <>
          <p>Khoảng cách {diff.data.edit_distance} · Tỷ lệ sửa {percent(diff.data.edit_ratio)}</p>
          <pre className="workflow-text">{diff.data.diff_text || 'Không có thay đổi dạng văn bản.'}</pre>
        </>)}
      </>}
    </details>
  </>
}

function ReviewForm({ run }: { run: GenerationRun }) {
  const [reviewer, setReviewer] = useState('')
  const [notes, setNotes] = useState('')
  const mutation = useWorkflowWrite((status: 'APPROVED' | 'REJECTED') => setApproval(run.run_id, { status, reviewer: reviewer.trim(), review_notes: notes.trim() }), 'Đã cập nhật kết quả kiểm duyệt')
  if (run.status !== 'IN_REVIEW') return <p className="notice">Chỉ xử lý lượt sinh đang chờ duyệt.</p>
  return <div className="record-form">
    <p className="muted">Kết quả kiểm duyệt được lưu theo lượt sinh. Hãy đọc phiên bản mới nhất phía trên trước khi quyết định.</p>
    <label className="field">Người duyệt<input maxLength={100} value={reviewer} onChange={event => setReviewer(event.target.value)} /></label>
    <label className="field">Ghi chú kiểm duyệt<textarea aria-label="Ghi chú kiểm duyệt" rows={3} value={notes} onChange={event => setNotes(event.target.value)} /></label>
    {mutation.isError && <ErrorState error={mutation.error} />}
    <div className="workflow-tools">
      <button type="button" className="button primary" disabled={!reviewer.trim() || mutation.isPending} onClick={() => mutation.mutate('APPROVED')}>Phê duyệt</button>
      <button type="button" className="button secondary" disabled={!reviewer.trim() || mutation.isPending} onClick={() => mutation.mutate('REJECTED')}>Từ chối</button>
    </div>
  </div>
}

function safeUrl(value: string) {
  try {
    const url = new URL(value)
    return ['https:', 'http:'].includes(url.protocol) && !url.username && !url.password ? url.href : null
  } catch {
    return null
  }
}

function PublishForm({ run, revisions }: { run: GenerationRun; revisions: Revision[] }) {
  const latest = revisions.at(-1)
  const [selected, setSelected] = useState(latest?.id ?? '')
  const [channel, setChannel] = useState('')
  const [url, setUrl] = useState('')
  const [confirm, setConfirm] = useState(false)
  const target = revisions.find(item => item.id === selected)
  const valid = Boolean(target && channel.trim() && (!url.trim() || safeUrl(url.trim())))
  const mutation = useWorkflowWrite(() => publishRevision(selected, { published_channel: channel.trim(), external_post_url: url.trim() || null }), 'Đã ghi nhận xuất bản')
  if (!['APPROVED', 'PUBLISHED'].includes(run.status)) return <p className="notice">Cần lượt sinh đã duyệt trước khi ghi nhận xuất bản.</p>
  return <>
    <form className="record-form" onSubmit={event => { event.preventDefault(); if (valid) { mutation.reset(); setConfirm(true) } }}>
      <p className="muted">Màn này lưu kênh và đường dẫn bài đã được đăng. Trạng thái duyệt của Backend áp dụng theo lượt sinh.</p>
      <label className="field">Phiên bản ghi nhận<select aria-label="Phiên bản ghi nhận" value={selected} onChange={event => setSelected(event.target.value)}><option value="">Chọn phiên bản</option>
        {revisions.map(item => <option key={item.id} value={item.id}>v{item.version_no}</option>)}
      </select></label>
      <label className="field">Kênh xuất bản<input required maxLength={50} value={channel} onChange={event => setChannel(event.target.value)} placeholder="Ví dụ website_cms" /></label>
      <label className="field">URL bài đã đăng (tùy chọn)<input type="url" maxLength={1000} value={url} onChange={event => setUrl(event.target.value)} /></label>
      {url.trim() && !safeUrl(url.trim()) && <p className="validation">Nhập đường dẫn HTTP hoặc HTTPS hợp lệ.</p>}
      <div><button className="button primary" disabled={!valid || mutation.isPending}>Ghi nhận xuất bản</button></div>
    </form>
    {confirm && target && <Modal title="Xác nhận ghi nhận xuất bản" description={`Lưu v${target.version_no} cho kênh ${channel.trim()}.`} onClose={() => setConfirm(false)} busy={mutation.isPending}>
      {mutation.isError && <ErrorState error={mutation.error} />}
      <div className="dialog-actions">
        <button type="button" className="button secondary" disabled={mutation.isPending} onClick={() => setConfirm(false)}>Hủy</button>
        <button type="button" className="button primary" disabled={!valid || mutation.isPending} onClick={() => mutation.mutate(undefined, { onSuccess: () => { setConfirm(false); setChannel(''); setUrl('') } })}>Xác nhận ghi nhận</button>
      </div>
    </Modal>}
  </>
}

function RunDetail({ id, mode }: { id: string; mode: Mode }) {
  const run = useQuery({ queryKey: ['workflow', 'run', id], queryFn: ({ signal }) => getRun(id, signal) })
  const revisions = useQuery({
    queryKey: ['generation', id, 'revisions'], queryFn: ({ signal }) => listRunRevisions(id, signal), enabled: run.isSuccess,
  })
  if (run.isPending || (run.isSuccess && revisions.isPending)) return <LoadingState />
  if (run.isError) return <ErrorState error={run.error} retry={() => void run.refetch()} />
  if (revisions.isError) return <ErrorState error={revisions.error} retry={() => void revisions.refetch()} />
  if (!revisions.data) return null
  const sorted = [...revisions.data].sort((left, right) => left.version_no - right.version_no)
  const latest = sorted.at(-1)
  return <section className="panel workflow-panel workflow-stack">
    <div className="workflow-report"><h2>Lượt sinh đã chọn</h2><p className="muted">{id}</p><span className="tag">{statusLabel(run.data.status)}</span>
      {run.data.reviewer && <p>Người duyệt: {run.data.reviewer}</p>}{run.data.review_notes && <p>{run.data.review_notes}</p>}</div>
    {latest && <div><h3 className="record-name">Phiên bản mới nhất · v{latest.version_no}</h3><p className="workflow-text">{latest.edited_content}</p></div>}
    <details><summary>Lịch sử phiên bản ({sorted.length})</summary>
      {sorted.length ? sorted.map(item => <details key={item.id}><summary>v{item.version_no} · {item.updated_by} · {formatTime(item.updated_at)}</summary>
        <p>Khoảng cách sửa {item.edit_distance} · Tỷ lệ sửa {percent(item.edit_ratio)}</p><p className="workflow-text">{item.edited_content}</p></details>) : <EmptyState />}
    </details>
    <details><summary>Nội dung AI ban đầu</summary><p className="workflow-text">{run.data.generated_text || 'Không có nội dung.'}</p></details>
    {mode === 'content' && run.data.status !== 'FAILED' && <RevisionEditor key={latest?.id ?? id} run={run.data} revisions={sorted} />}
    {mode === 'review' && <>
      <section className="notice" aria-label="Điểm hỗ trợ kiểm duyệt">
        <h3 className="record-name">Điểm bám nguồn của bản AI gốc</h3>
        <p>{run.data.factuality_score == null
          ? 'Backend chưa trả điểm cho lượt sinh này.'
          : `${run.data.factuality_score.toLocaleString('vi-VN', { maximumFractionDigits: 3 })} / 1`}</p>
        <p className="muted">Điểm do Backend tính theo quy tắc trên bản AI gốc. Bản hiệu đính cần được người duyệt đối chiếu với nguồn.</p>
        {latest && <p>Mức chỉnh sửa của v{latest.version_no} so với bản AI gốc: {percent(latest.edit_ratio)}.</p>}
      </section>
      <ReviewForm run={run.data} />
    </>}
    {mode === 'publish' && <PublishForm key={latest?.id ?? id} run={run.data} revisions={sorted} />}
  </section>
}

function PublicationHistory() {
  const [channel, setChannel] = useState('')
  const [page, setPage] = useState(1)
  const list = useQuery({ queryKey: ['workflow', 'published', channel, page], queryFn: ({ signal }) => listPublished({ channel: channel.trim() || undefined, page, limit: 20 }, signal) })
  return <section className="panel workflow-panel workflow-stack">
    <h2>Lịch sử ghi nhận xuất bản</h2>
    <div className="workflow-tools"><label className="field">Lọc theo kênh<input value={channel} onChange={event => { setChannel(event.target.value); setPage(1) }} /></label></div>
    {list.isPending ? <LoadingState /> : list.isError ? <ErrorState error={list.error} retry={() => void list.refetch()} /> : list.data.items.length ? <>
      <div className="table-scroll"><table><thead><tr><th>Kênh</th><th>Thời điểm</th><th>Lượt sinh</th><th>Đường dẫn</th></tr></thead><tbody>
        {list.data.items.map(item => { const url = item.external_post_url && safeUrl(item.external_post_url); return <tr key={item.id}>
          <td>{item.published_channel}</td><td>{formatTime(item.published_at)}</td><td>{item.run_id ? <Link className="record-name" to={`/content?run=${encodeURIComponent(item.run_id)}`}>Xem lượt sinh</Link> : '—'}</td>
          <td>{url ? <a className="record-name" href={url} target="_blank" rel="noreferrer">Mở bài viết</a> : item.external_post_url ? 'URL không hợp lệ' : '—'}</td>
        </tr> })}
      </tbody></table></div><Pager page={page} total={list.data.total} onPage={setPage} />
    </> : <><EmptyState message="Chưa có bản ghi xuất bản phù hợp." /><Pager page={page} total={list.data.total} onPage={setPage} /></>}
  </section>
}

export default function WorkflowPage({ mode }: { mode: Mode }) {
  const [params, setParams] = useSearchParams()
  const selected = params.get('run') || ''
  const [status, setStatus] = useState(defaultStatus[mode])
  const [productId, setProductId] = useState('')
  const [page, setPage] = useState(1)
  const catalog = useCatalogOptions('products', products)
  const list = useQuery({
    queryKey: ['workflow', 'runs', status, productId, page],
    queryFn: ({ signal }) => listRuns({ status: status || undefined, product_id: productId || undefined, page, limit: 20 }, signal),
  })
  const options = mode === 'publish' ? ['APPROVED', 'PUBLISHED'] : runStatuses
  return <>
    <div className="page-heading"><h1>{modeTitles[mode]}</h1><p>{mode === 'content' ? 'Xem lịch sử, hiệu đính bản nháp và đối chiếu thay đổi.' : mode === 'review' ? 'Đọc bản hiệu đính và ghi nhận quyết định kiểm duyệt.' : 'Ghi nhận phiên bản đã đăng và theo dõi lịch sử theo kênh.'}</p></div>
    <div className="workflow-stack">
      <div className="workflow-columns">
        <section className="panel workflow-panel workflow-stack">
          <h2>Lượt sinh nội dung</h2>
          <div className="workflow-tools">
            <label className="field">Trạng thái<select aria-label="Trạng thái" value={status} onChange={event => { setStatus(event.target.value); setPage(1) }}>{mode !== 'publish' && <option value="">Tất cả trạng thái</option>}
              {options.map(item => <option key={item} value={item}>{statusLabel(item)}</option>)}</select></label>
            <label className="field">Sản phẩm<select aria-label="Sản phẩm" value={productId} onChange={event => { setProductId(event.target.value); setPage(1) }}><option value="">Tất cả sản phẩm</option>
              {catalog.data?.map(item => <option key={item.id} value={item.id}>{item.name}</option>)}</select></label>
          </div>
          {catalog.isError && <ErrorState error={catalog.error} retry={() => void catalog.refetch()} />}
          {list.isPending ? <LoadingState /> : list.isError ? <ErrorState error={list.error} retry={() => void list.refetch()} /> : <>
            {list.data.items.length ? <ul className="workflow-list">{list.data.items.map(item => <li key={item.run_id}>
              <button type="button" aria-pressed={item.run_id === selected} onClick={() => setParams({ run: item.run_id })}>
                <strong>{catalog.data?.find(row => row.id === item.product_id)?.name ?? item.product_id}</strong>
                <span className="muted">{statusLabel(item.status)} · {formatTime(item.created_at)}</span>
                <small className="muted">{item.run_id}</small>
              </button></li>)}</ul> : <EmptyState message="Chưa có lượt sinh phù hợp." />}
            <Pager page={page} total={list.data.total} onPage={setPage} />
          </>}
        </section>
        {selected ? <RunDetail key={selected} id={selected} mode={mode} /> : <section className="panel"><EmptyState message="Chọn một lượt sinh để xem chi tiết." /></section>}
      </div>
      {mode === 'publish' && <PublicationHistory />}
    </div>
  </>
}
