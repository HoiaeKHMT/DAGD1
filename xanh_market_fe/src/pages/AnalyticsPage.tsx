import { useState } from 'react'
import { useMutation, useQuery } from '@tanstack/react-query'
import { Download } from 'lucide-react'
import { EmptyState, ErrorState, LoadingState } from '../components/States'
import { getBenchmarks, getDataset } from '../features/workflow/api'
import { useCatalogOptions } from '../hooks/useCatalog'
import { products } from '../services/catalog'
import { formatTime } from '../utils/format'
import './workflow.css'

const number = new Intl.NumberFormat('vi-VN', { maximumFractionDigits: 6 })
const ratio = new Intl.NumberFormat('vi-VN', { style: 'percent', maximumFractionDigits: 2 })
function dayBoundary(date: string, end = false) {
  if (!date) return undefined
  const value = new Date(`${date}T${end ? '23:59:59.999' : '00:00:00.000'}`)
  return Number.isFinite(value.getTime()) ? value.toISOString() : undefined
}

export default function AnalyticsPage() {
  const [start, setStart] = useState('')
  const [end, setEnd] = useState('')
  const [channel, setChannel] = useState('')
  const [productId, setProductId] = useState('')
  const invalidRange = Boolean(start && end && start > end)
  const dates = { start_date: dayBoundary(start), end_date: dayBoundary(end, true) }
  const filters = { ...dates, channel: channel.trim() || undefined, product_id: productId || undefined }
  const catalog = useCatalogOptions('products', products)
  const query = useQuery({
    queryKey: ['workflow', 'benchmarks', filters],
    enabled: !invalidRange,
    queryFn: ({ signal }) => getBenchmarks(filters, signal),
  })
  const download = useMutation({
    mutationFn: async (format: 'json' | 'csv') => ({ blob: await getDataset(format, dates), format }),
    onSuccess: ({ blob, format }) => {
      const url = URL.createObjectURL(blob)
      const link = document.createElement('a')
      link.href = url
      link.download = `xanh-market-dataset.${format}`
      link.click()
      setTimeout(() => URL.revokeObjectURL(url), 1000)
    },
  })
  return <>
    <div className="page-heading"><h1>Thống kê</h1><p>Đối chiếu số liệu Backend tổng hợp theo mô hình và tải dữ liệu theo khoảng thời gian.</p></div>
    <div className="workflow-stack">
      <section className="panel workflow-panel workflow-stack">
        <h2>Đối sánh theo mô hình</h2>
        <div className="workflow-tools">
          <label className="field">Từ ngày<input type="date" value={start} onChange={event => setStart(event.target.value)} /></label>
          <label className="field">Đến ngày<input type="date" value={end} min={start || undefined} onChange={event => setEnd(event.target.value)} /></label>
          <label className="field">Kênh prompt<input value={channel} onChange={event => setChannel(event.target.value)} placeholder="Ví dụ website" /></label>
          <label className="field">Sản phẩm<select aria-label="Sản phẩm" value={productId} onChange={event => setProductId(event.target.value)}>
            <option value="">Tất cả sản phẩm</option>{catalog.data?.map(item => <option key={item.id} value={item.id}>{item.name}</option>)}
          </select></label>
        </div>
        {catalog.isError && <ErrorState error={catalog.error} retry={() => void catalog.refetch()} />}
        <p className="muted">Factuality là điểm theo quy tắc. Mức sửa lấy theo revision mới nhất, kể cả v1. Chi phí do Backend ước tính.</p>
        {invalidRange ? <p role="alert" className="validation">Ngày bắt đầu phải trước hoặc bằng ngày kết thúc.</p>
          : query.isPending ? <LoadingState /> : query.isError ? <ErrorState error={query.error} retry={() => void query.refetch()} />
          : !query.data.metrics.length ? <EmptyState message="Chưa có lượt sinh trong phạm vi lọc." /> : <>
            <p className="muted">{formatTime(query.data.time_range.from)} đến {formatTime(query.data.time_range.to)}</p>
            <div className="table-scroll"><table className="workflow-table"><thead><tr>
              <th>Mô hình</th><th>Số lượt</th><th>Độ trễ TB (ms)</th><th>Factuality TB</th><th>Sửa TB</th><th>Khoảng cách sửa TB</th><th>Chi phí (USD)</th>
            </tr></thead><tbody>{query.data.metrics.map(item => <tr key={item.model_id}>
              <td><strong className="record-name">{item.model_code}</strong><br/><small>{item.provider} · {item.is_local ? 'Local' : 'Cloud'}</small></td>
              <td>{number.format(item.total_runs)}</td><td>{number.format(item.avg_latency_ms)}</td>
              <td>{item.avg_factuality_score == null ? '—' : number.format(item.avg_factuality_score)}</td><td>{ratio.format(item.avg_edit_ratio)}</td>
              <td>{number.format(item.avg_edit_distance)}</td><td>{number.format(Number(item.total_cost_usd))}</td>
            </tr>)}</tbody></table></div>
          </>}
      </section>
      <section className="panel workflow-panel workflow-stack">
        <h2>Xuất dữ liệu</h2><p className="muted">API xuất áp dụng khoảng ngày. Tệp có thể chứa prompt, bằng chứng trong prompt và nội dung bài viết.</p>
        {download.isError && <ErrorState error={download.error} />}
        <div className="workflow-tools">
          <button type="button" className="button secondary" disabled={invalidRange || download.isPending} onClick={() => download.mutate('json')}><Download size={17}/> Tải JSON</button>
          <button type="button" className="button secondary" disabled={invalidRange || download.isPending} onClick={() => download.mutate('csv')}><Download size={17}/> Tải CSV</button>
        </div>
      </section>
    </div>
  </>
}
