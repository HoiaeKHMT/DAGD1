import { useId } from 'react'
import { zodResolver } from '@hookform/resolvers/zod'
import { useForm } from 'react-hook-form'
import { z } from 'zod'
import { type Field, type Values } from '../schemas/catalog'
import { ErrorState } from './States'

export function RecordForm({ fields, values, onSave, onCancel, busy, error }: {
  fields: Field[]; values?: Values; onSave: (values: Values) => void; onCancel: () => void; busy: boolean; error: unknown
}) {
  const formId = useId()
  const entries = fields.map(field => [field.name, field.rule] as const)
  const schema = z.object(Object.fromEntries(entries))
  const defaults = Object.fromEntries(fields.map(field => [field.name, values?.[field.name] ?? field.initial ?? '']))
  const { handleSubmit, register, formState: { errors } } = useForm<Values>({
    defaultValues: defaults,
    resolver: zodResolver(schema),
  })
  return <form onSubmit={handleSubmit(onSave)} className="record-form" noValidate>
    {fields.map(field => {
      const issue = errors[field.name]?.message
      const id = `${formId}-${field.name}`
      const descriptions = [field.help && `${id}-help`, issue && `${id}-issue`].filter(Boolean).join(' ')
      const attributes = { ...register(field.name), id, 'aria-invalid': Boolean(issue), 'aria-describedby': descriptions || undefined }
      return <div className="field" key={field.name}>
        <label htmlFor={id}>{field.label}</label>
        {field.type === 'textarea' ? <textarea rows={4} {...attributes} />
          : field.type === 'select' ? <select {...attributes}>{field.choices?.map(choice => <option value={choice.value} key={choice.value}>{choice.label}</option>)}</select>
          : <input type={field.type === 'datetime-local' ? 'datetime-local' : 'text'}
            inputMode={field.type === 'decimal' ? 'decimal' : undefined}
            step={field.type === 'datetime-local' ? '0.001' : undefined} {...attributes} />}
        {field.help && <small id={`${id}-help`} className="muted">{field.help}</small>}
        {issue && <small id={`${id}-issue`} className="validation" role="alert">{issue}</small>}
      </div>
    })}
    {error != null && <ErrorState error={error} />}
    <div className="dialog-actions">
      <button type="button" className="button secondary" onClick={onCancel} disabled={busy}>Hủy</button>
      <button type="submit" className="button primary" disabled={busy}>{busy ? 'Đang lưu…' : 'Lưu bản ghi'}</button>
    </div>
  </form>
}
