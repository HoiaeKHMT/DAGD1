import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { Copy } from 'lucide-react'
import { toast } from 'sonner'
import { ErrorState, LoadingState } from '../../components/States'
import type { AiModel, Evidence, PromptTemplate } from '../../types/api'
import { formatTime } from '../../utils/format'
import { listRunRevisions, type GenerationRun, type GroundedClaim } from './api'
import { EvidenceDialog } from './EvidencePicker'

const labels: Record<string, string> = {
  SUPPORTED: 'Có căn cứ theo quy tắc',
  CONTRADICTED: 'Cảnh báo mâu thuẫn theo quy tắc',
  INSUFFICIENT_EVIDENCE: 'Thiếu căn cứ theo quy tắc',
  NON_VERIFIABLE: 'Không xác minh được theo quy tắc',
}

function claimLabel(claim: GroundedClaim) {
  if (claim.verification_label) return labels[claim.verification_label] ?? claim.verification_label
  if (claim.is_verified === true) return 'Đạt quy tắc đối chiếu'
  if (claim.is_verified === false) return 'Chưa đạt quy tắc đối chiếu'
  return 'API chưa trả nhãn'
}

function noEvidenceHint(claim: GroundedClaim) {
  if (claim.verification_label === 'SUPPORTED' || claim.is_verified === true) {
    return 'Đối chiếu từ hồ sơ sản phẩm / nông trại.'
  }
  if (claim.verification_label === 'NON_VERIFIABLE') {
    return 'Câu giới thiệu / mô tả chung, không gắn bằng chứng.'
  }
  return 'Chưa tìm thấy bằng chứng phù hợp cho khẳng định này.'
}

export function GenerationResult({ run, model, template, selected }: {
  run: GenerationRun
  model?: AiModel
  template?: PromptTemplate
  selected: ReadonlyMap<string, Evidence>
}) {
  const [detail, setDetail] = useState('')
  const revisions = useQuery({
    queryKey: ['generation', run.run_id, 'revisions'],
    queryFn: ({ signal }) => listRunRevisions(run.run_id, signal),
    enabled: Boolean(run.initial_revision_id),
  })
  const initial = revisions.data?.find(item => item.id === run.initial_revision_id)
  const sourceButton = (id: string) => <button type="button" className="source-link" onClick={() => setDetail(id)}>{selected.get(id)?.title ?? id}</button>
  async function copy() {
    try {
      await navigator.clipboard.writeText(run.generated_text)
      toast.success('Đã sao chép nội dung')
    } catch {
      toast.error('Không sao chép tự động được. Hãy chọn văn bản để sao chép.')
    }
  }
  return <div className="generation-results">
    <section className="panel generation-section">
      <div className="generation-title"><h2>Nội dung AI</h2><button type="button" className="button secondary" onClick={() => void copy()} disabled={!run.generated_text}><Copy size={16}/> Sao chép</button></div>
      <p className="generated-text">{run.generated_text || 'Backend trả nội dung rỗng.'}</p>
      <dl className="generation-metadata">
        <div><dt>Mã lượt sinh</dt><dd>{run.run_id}</dd></div>
        <div><dt>Trạng thái</dt><dd>{run.status}</dd></div>
        <div><dt>Mô hình đã yêu cầu</dt><dd>{model?.id === run.model_id ? model.model_code : run.model_id}</dd></div>
        <div><dt>Mẫu prompt đã chọn</dt><dd>{template?.id === run.template_id ? `${template.title} · v${template.version}` : run.template_id}</dd></div>
        <div><dt>Thời điểm tạo</dt><dd>{formatTime(run.created_at)}</dd></div>
        {run.latency_ms != null && <div><dt>Độ trễ do API ghi nhận</dt><dd>{run.latency_ms} ms</dd></div>}
        {run.prompt_tokens != null && <div><dt>Token đầu vào</dt><dd>{run.prompt_tokens}</dd></div>}
        {run.completion_tokens != null && <div><dt>Token đầu ra</dt><dd>{run.completion_tokens}</dd></div>}
        {run.estimated_cost != null && <div><dt>Chi phí ước tính</dt><dd>{run.estimated_cost} USD</dd></div>}
      </dl>
      {run.initial_revision_id && <div className="notice">
        <strong>Revision ban đầu</strong><p>{run.initial_revision_id}</p>
        {revisions.isPending && <LoadingState />}
        {revisions.isError && <ErrorState error={revisions.error} retry={() => void revisions.refetch()} />}
        {initial && <p>Phiên bản {initial.version_no} · {initial.updated_by} · {formatTime(initial.updated_at)}</p>}
        {revisions.isSuccess && !initial && <p>Danh sách revision chưa có ID này.</p>}
      </div>}
    </section>
    <section className="panel generation-section">
      <div className="generation-title"><h2>Đối chiếu khẳng định</h2>{run.factuality_score != null && <span className="tag">Factuality {run.factuality_score.toLocaleString('vi-VN')} / 1</span>}</div>
      <p className="muted">Backend đối chiếu số và từ khóa theo quy tắc. Điểm factuality, nhãn và điểm tin cậy chưa được xác thực độc lập.</p>
      {run.grounded_claims?.length ? <ul className="claim-list">
        {run.grounded_claims.map((claim, index) => <li key={index}>
          <span className={claim.is_verified === false ? 'tag claim-warning' : 'tag'}>{claimLabel(claim)}</span>
          <p>{claim.claim}</p>
          {claim.confidence != null && <small>Điểm tin cậy theo quy tắc {claim.confidence.toLocaleString('vi-VN')} / 1</small>}
          {claim.evidence_id ? <div>Tham chiếu {sourceButton(claim.evidence_id)}</div> : <div className="muted">{noEvidenceHint(claim)}</div>}
        </li>)}
      </ul> : <p className="notice">API chưa trả khẳng định để đối chiếu.</p>}
    </section>
    <section className="panel generation-section">
      <h2>Bằng chứng trong lượt sinh</h2>
      <p className="muted">Cờ trích dẫn phản ánh kết quả gán từ Backend. Backend có thể bật cờ mặc định khi chưa tìm được liên kết đạt ngưỡng.</p>
      {run.evidences?.length ? <ul className="claim-list">
        {run.evidences.map(item => <li key={item.evidence_id}>
          {sourceButton(item.evidence_id)}
          {typeof item.is_cited === 'boolean' && <div className="muted">{item.is_cited ? 'API đánh dấu có trích dẫn' : 'API đánh dấu chưa trích dẫn'}</div>}
        </li>)}
      </ul> : <p className="notice">API chưa trả danh sách bằng chứng của lượt sinh.</p>}
    </section>
    {detail && <EvidenceDialog productId={run.product_id} id={detail} onClose={() => setDetail('')}/>}
  </div>
}
