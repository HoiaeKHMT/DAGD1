import { useState, type ReactNode } from 'react'
import { useQuery } from '@tanstack/react-query'
import { ChevronLeft, ChevronRight, Eye, Pencil, Plus, RefreshCw, Trash2 } from 'lucide-react'
import { RecordForm } from '../../components/RecordForm'
import { EmptyState, ErrorState, LoadingState } from '../../components/States'
import { Confirm } from '../../components/ui/Confirm'
import { Modal } from '../../components/ui/Modal'
import { useCatalogList, useCatalogMutations } from '../../hooks/useCatalog'
import type { Filters, Payload, Resource } from '../../services/catalog'
import type { Field, Values } from '../../schemas/catalog'

type Row = { id: string }
type Action = { mode: 'create' } | { mode: 'detail' | 'edit' | 'delete'; id: string; name: string }

export interface Definition<T extends Row, D extends Row = T> {
  key: string
  title: string
  singular: string
  name: (row: T) => string
  columns: { title: string; render: (row: T) => ReactNode }[]
  fields: (editing: boolean) => Field[]
  values: (record: D) => Values
  payload: (values: Values, editing: boolean) => Payload
  details: (record: D) => [string, ReactNode][]
  deleteWarning?: string
  paged?: boolean
}

export function Catalog<T extends Row, D extends Row>({ definition, api, filters, scope, extra }: {
  definition: Definition<T, D>; api: Resource<T, D>; filters: Filters; scope?: string; extra?: ReactNode
}) {
  const [page, setPage] = useState(1)
  const [action, setAction] = useState<Action>()
  const list = useCatalogList(definition.key, api, { ...filters, ...(definition.paged === false ? {} : { page, limit: 20 }) }, scope)
  const recordId = action?.mode === 'detail' || action?.mode === 'edit' ? action.id : undefined
  const record = useQuery({
    queryKey: ['catalog', definition.key, 'detail', recordId],
    enabled: recordId !== undefined,
    queryFn: ({ signal }) => api.detail(recordId!, signal),
  })
  const { save, remove } = useCatalogMutations(api)
  const close = () => { setAction(undefined); save.reset(); remove.reset() }
  const result = list.data
  const editing = action?.mode === 'edit'
  const deleteRecord = () => {
    if (action?.mode !== 'delete') return
    remove.mutate(action.id, { onSuccess: () => {
      if (result?.items.length === 1 && page > 1) setPage(page - 1)
      close()
    } })
  }

  return <section className="panel" aria-label={definition.title}>
    <div className="panel-header">
      <div><h2>{definition.title}</h2><p className="muted">{result ? `${result.total} bản ghi` : 'Danh sách bản ghi'}</p></div>
      <div className="toolbar">
        {extra}
        <button className="icon-button bordered" type="button" aria-label="Tải lại danh sách" disabled={list.isFetching} onClick={() => void list.refetch()}>
          <RefreshCw size={17} className={list.isFetching ? 'animate-spin' : ''} />
        </button>
        <button className="button primary" type="button" onClick={() => setAction({ mode: 'create' })}><Plus size={18}/> Thêm {definition.singular}</button>
      </div>
    </div>
    {list.isPending ? <LoadingState /> : list.isError ? <ErrorState error={list.error} retry={() => void list.refetch()} />
      : result && (result.items.length === 0 ? <EmptyState /> : <div className="table-scroll">
        <table>
          <thead><tr>{definition.columns.map(column => <th key={column.title} scope="col">{column.title}</th>)}<th scope="col" className="table-actions-heading">Thao tác</th></tr></thead>
          <tbody>{result.items.map(row => {
            const name = definition.name(row)
            return <tr key={row.id}>
              {definition.columns.map(column => <td key={column.title}>{column.render(row)}</td>)}
              <td><div className="row-actions">
                <button type="button" className="icon-button" aria-label={`Xem ${name}`} onClick={() => setAction({ mode: 'detail', id: row.id, name })}><Eye size={18}/></button>
                <button type="button" className="icon-button" aria-label={`Sửa ${name}`} onClick={() => setAction({ mode: 'edit', id: row.id, name })}><Pencil size={16}/></button>
                <button type="button" className="icon-button destructive" aria-label={`Xóa ${name}`} onClick={() => setAction({ mode: 'delete', id: row.id, name })}><Trash2 size={16}/></button>
              </div></td>
            </tr>
          })}</tbody>
        </table>
      </div>)}
    {definition.paged !== false && result && <div className="pagination">
      <span>Trang {result.page} / {Math.max(1, Math.ceil(result.total / result.limit))}</span>
      <button className="icon-button bordered" type="button" aria-label="Trang trước" disabled={page <= 1} onClick={() => setPage(page - 1)}><ChevronLeft size={18}/></button>
      <button className="icon-button bordered" type="button" aria-label="Trang sau" disabled={page * result.limit >= result.total} onClick={() => setPage(page + 1)}><ChevronRight size={18}/></button>
    </div>}
    {action?.mode === 'delete' && <Confirm name={action.name} warning={definition.deleteWarning} busy={remove.isPending} error={remove.error} onCancel={close} onConfirm={deleteRecord} />}
    {action && action.mode !== 'delete' && <Modal title={action.mode === 'create' ? `Thêm ${definition.singular}` : action.mode === 'edit' ? `Sửa ${definition.singular}` : action.name} onClose={close} busy={save.isPending}>
      {action.mode !== 'create' && record.isPending && <LoadingState />}
      {action.mode !== 'create' && record.isError && <ErrorState error={record.error} retry={() => void record.refetch()} />}
      {action.mode === 'detail' && record.data && <dl className="record-detail">
        {definition.details(record.data).map(([label, value]) => <div key={label}><dt>{label}</dt><dd>{value ?? '—'}</dd></div>)}
      </dl>}
      {(action.mode === 'create' || (editing && record.data)) && <RecordForm
        fields={definition.fields(editing)} values={editing && record.data ? definition.values(record.data) : undefined}
        busy={save.isPending} error={save.error} onCancel={close}
        onSave={values => save.mutate({ id: editing ? recordId : undefined, body: definition.payload(values, editing) }, { onSuccess: close })}
      />}
    </Modal>}
  </section>
}
