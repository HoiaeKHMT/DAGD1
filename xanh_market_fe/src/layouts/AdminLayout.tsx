import { ChevronRight, Leaf, Menu, X } from 'lucide-react'
import { Dialog } from 'radix-ui'
import { Suspense, useState } from 'react'
import { Link, NavLink, Outlet, useLocation } from 'react-router-dom'
import { navigation } from '../app/navigation'
import { LoadingState } from '../components/States'

function Navigation({ onNavigate }: { onNavigate?: () => void }) {
  const groups = [...new Set(navigation.map(item => item.group))]
  return <>
    <Link to="/" className="brand" onClick={onNavigate}>
      <span className="brand-mark"><Leaf size={23}/></span>
      <span>Xanh Market<small>Quản trị nội dung</small></span>
    </Link>
    <nav aria-label="Điều hướng chính">
      {groups.map(group => <div className="nav-group" key={group}>
        <p>{group}{group === 'Quy trình nội dung' && <small> Các mục mờ chưa tích hợp</small>}</p>
        {navigation.filter(item => item.group === group).map(({ icon: Icon, ...item }) => item.active
          ? <NavLink className="nav-item" to={item.path} end={item.path === '/'} onClick={onNavigate} key={item.path}>
            <Icon size={18}/><span>{item.label}</span>
          </NavLink>
          : <span className="nav-item nav-disabled" aria-disabled="true" key={item.path}><Icon size={18}/><span>{item.label}</span></span>)}
      </div>)}
    </nav>
  </>
}

export function AdminLayout() {
  const [open, setOpen] = useState(false)
  const location = useLocation()
  const current = navigation.find(item => item.path === location.pathname)?.label ?? 'Trang không tồn tại'
  return <div className="app-shell">
    <a href="#main-content" className="skip-link">Đến nội dung</a>
    <aside className="sidebar desktop-sidebar"><Navigation /></aside>
    <div className="workspace">
      <header className="topbar">
        <Dialog.Root open={open} onOpenChange={setOpen}>
          <Dialog.Trigger className="icon-button mobile-menu" aria-label="Mở điều hướng"><Menu size={23}/></Dialog.Trigger>
          <Dialog.Portal>
            <Dialog.Overlay className="modal-overlay"/>
            <Dialog.Content className="sidebar mobile-drawer">
              <Dialog.Title className="sr-only">Điều hướng</Dialog.Title>
              <Dialog.Description className="sr-only">Các mục trong không gian quản trị Xanh Market</Dialog.Description>
              <Dialog.Close className="icon-button drawer-close" aria-label="Đóng điều hướng"><X size={20}/></Dialog.Close>
              <Navigation onNavigate={() => setOpen(false)}/>
            </Dialog.Content>
          </Dialog.Portal>
        </Dialog.Root>
        <nav className="breadcrumb" aria-label="Vị trí trang">
          <Link to="/">Xanh Market</Link><ChevronRight size={14} aria-hidden/><span aria-current="page">{current}</span>
        </nav>
        <span className="environment-label">Môi trường tích hợp</span>
      </header>
      <main id="main-content" className="main-content" tabIndex={-1}><Suspense fallback={<LoadingState />}><Outlet /></Suspense></main>
    </div>
  </div>
}
