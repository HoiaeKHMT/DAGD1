import { ArrowRight, Database, FileSearch, RefreshCw, Settings2, Sprout, Warehouse } from 'lucide-react'
import { Link } from 'react-router-dom'
import { useCatalogList } from '../hooks/useCatalog'
import { apiBaseUrl } from '../services/api'
import { farms, models, products } from '../services/catalog'
import { ErrorState } from '../components/States'

const shortcuts = [
  { title: 'Nông trại', text: 'Quản lý nguồn cung và tiêu chuẩn.', to: '/farms', icon: Sprout },
  { title: 'Sản phẩm', text: 'Danh mục nông sản, SKU và giá bán.', to: '/products', icon: Warehouse },
  { title: 'Bằng chứng', text: 'Dữ liệu nguồn theo từng sản phẩm.', to: '/evidence', icon: FileSearch },
  { title: 'Cấu hình AI', text: 'Danh mục mô hình và mẫu prompt.', to: '/ai', icon: Settings2 },
]

export function Overview() {
  const farmList = useCatalogList('farms', farms, { page: 1, limit: 20 })
  const productList = useCatalogList('products', products, { page: 1, limit: 20 })
  const modelList = useCatalogList('models', models, {})
  const probes = [farmList, productList, modelList]
  const failed = probes.find(probe => probe.isError)
  const loading = probes.some(probe => probe.isFetching)
  const retry = () => { void Promise.all(probes.map(probe => probe.refetch())) }

  return <>
    <section className="hero">
      <div className="hero-copy">
        <h1>Tổng quan Xanh Market</h1>
        <p>Quản lý dữ liệu nông sản và nguồn bằng chứng phục vụ quy trình tạo nội dung.</p>
        <Link className="button hero-button" to="/evidence"><FileSearch size={18}/> Mở kho bằng chứng <ArrowRight size={17}/></Link>
      </div>
      <div className="field-lines" aria-hidden="true"><i/><i/><i/><i/><i/><i/><i/></div>
    </section>
    <section className="overview-section">
      <div className="section-heading"><h2>Dữ liệu quản trị</h2><span>Đọc trực tiếp từ API</span></div>
      <div className="summary-grid">
        {[{ label: 'Nông trại', query: farmList }, { label: 'Sản phẩm', query: productList }, { label: 'Mô hình AI', query: modelList }].map(({ label, query }) =>
          <div className="metric" key={label}><span>{label}</span><strong>
            {query.isPending ? '…' : query.isError ? '—' : query.data.total}
          </strong></div>
        )}
      </div>
    </section>
    <section className="overview-section">
      <div className="section-heading"><h2>Truy cập nhanh</h2></div>
      <div className="shortcut-grid">{shortcuts.map(({ icon: Icon, ...item }) =>
        <Link to={item.to} className="shortcut" key={item.to}>
          <span className="shortcut-icon"><Icon size={20}/></span><span><strong>{item.title}</strong><small>{item.text}</small></span><ArrowRight size={17}/>
        </Link>)}</div>
    </section>
    <section className="connection panel">
      <div className="panel-header">
        <div><h2><Database size={17}/> Kết nối Backend</h2><code>{apiBaseUrl}</code></div>
        <button className="button secondary" type="button" disabled={loading} onClick={retry}><RefreshCw size={16}/> Kiểm tra lại</button>
      </div>
      {loading ? <p className="connection-status muted" role="status">Đang kiểm tra các API dữ liệu…</p>
        : failed ? <ErrorState error={failed.error}/>
          : <p className="connection-status connected" role="status">Đọc được danh sách nông trại, sản phẩm và mô hình.</p>}
    </section>
  </>
}
