import { CircleAlert, Inbox, LoaderCircle } from 'lucide-react'
import { errorMessage } from '../services/api'

export function LoadingState() {
  return <div className="state muted" role="status"><LoaderCircle size={22} className="animate-spin" /> Đang tải dữ liệu…</div>
}

export function EmptyState({ message = 'Chưa có bản ghi phù hợp.' }: { message?: string }) {
  return <div className="state muted"><Inbox size={27} />{message}</div>
}

export function ErrorState({ error, retry }: { error: unknown; retry?: () => void }) {
  return <div className="state error-state" role="alert">
    <CircleAlert size={22} /><span>{errorMessage(error)}</span>
    {retry && <button type="button" className="button secondary" onClick={retry}>Thử lại</button>}
  </div>
}
