import { Dialog } from 'radix-ui'
import { X } from 'lucide-react'
import { useId, type ReactNode } from 'react'

export function Modal({ title, description, children, onClose, busy = false }: {
  title: string; description?: string; children: ReactNode; onClose: () => void; busy?: boolean
}) {
  const descriptionId = useId()
  return <Dialog.Root open onOpenChange={(open) => { if (!open && !busy) onClose() }}>
    <Dialog.Portal>
      <Dialog.Overlay className="modal-overlay" />
      <Dialog.Content className="modal-content" aria-describedby={description ? descriptionId : undefined}
        onEscapeKeyDown={(event) => { if (busy) event.preventDefault() }}
        onPointerDownOutside={(event) => event.preventDefault()}>
        <Dialog.Title className="modal-title">{title}</Dialog.Title>
        {description && <Dialog.Description id={descriptionId} className="muted">{description}</Dialog.Description>}
        <Dialog.Close className="icon-button modal-close" aria-label="Đóng" disabled={busy}><X size={20}/></Dialog.Close>
        {children}
      </Dialog.Content>
    </Dialog.Portal>
  </Dialog.Root>
}
