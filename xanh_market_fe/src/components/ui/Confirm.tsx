import { AlertDialog } from 'radix-ui'
import { ErrorState } from '../States'

export function Confirm({ name, warning, busy, error, onCancel, onConfirm }: {
  name: string; warning?: string; busy: boolean; error: unknown; onCancel: () => void; onConfirm: () => void
}) {
  return <AlertDialog.Root open onOpenChange={(open) => { if (!open && !busy) onCancel() }}>
    <AlertDialog.Portal>
      <AlertDialog.Overlay className="modal-overlay" />
      <AlertDialog.Content className="modal-content" onEscapeKeyDown={(event) => { if (busy) event.preventDefault() }}>
        <AlertDialog.Title className="modal-title">Xóa {name}?</AlertDialog.Title>
        <AlertDialog.Description className="muted">{warning ?? 'Bản ghi sẽ bị xóa khỏi hệ thống.'}</AlertDialog.Description>
        {error != null && <ErrorState error={error} />}
        <div className="dialog-actions">
          <AlertDialog.Cancel className="button secondary" disabled={busy}>Hủy</AlertDialog.Cancel>
          <button type="button" className="button danger" onClick={onConfirm} disabled={busy}>{busy ? 'Đang xóa…' : 'Xóa bản ghi'}</button>
        </div>
      </AlertDialog.Content>
    </AlertDialog.Portal>
  </AlertDialog.Root>
}
