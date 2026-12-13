import { lazy, StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import { BrowserRouter, Link, Route, Routes } from 'react-router-dom'
import { QueryClientProvider } from '@tanstack/react-query'
import { Toaster } from 'sonner'
import { AdminLayout } from '../layouts/AdminLayout'
import { queryClient } from '../lib/query'
import { Overview } from '../pages/Overview'
import './styles.css'

const GenerationPage = lazy(() => import('../pages/GenerationPage'))
const WorkflowPage = lazy(() => import('../pages/WorkflowPages'))
const AnalyticsPage = lazy(() => import('../pages/AnalyticsPage'))
const catalog = () => import('../pages/CatalogPages')
const FarmsPage = lazy(() => catalog().then(module => ({ default: module.FarmsPage })))
const ProductsPage = lazy(() => catalog().then(module => ({ default: module.ProductsPage })))
const EvidencePage = lazy(() => catalog().then(module => ({ default: module.EvidencePage })))
const AiPage = lazy(() => catalog().then(module => ({ default: module.AiPage })))

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <QueryClientProvider client={queryClient}>
      <BrowserRouter>
        <Routes>
          <Route element={<AdminLayout />}>
            <Route index element={<Overview />} />
            <Route path="farms" element={<FarmsPage />} />
            <Route path="products" element={<ProductsPage />} />
            <Route path="evidence" element={<EvidencePage />} />
            <Route path="ai" element={<AiPage />} />
            <Route path="generate" element={<GenerationPage key="generate" />} />
            <Route path="compare" element={<GenerationPage key="compare" batch />} />
            <Route path="content" element={<WorkflowPage key="content" mode="content" />} />
            <Route path="review" element={<WorkflowPage key="review" mode="review" />} />
            <Route path="publish" element={<WorkflowPage key="publish" mode="publish" />} />
            <Route path="analytics" element={<AnalyticsPage />} />
            <Route path="*" element={<div className="page-heading"><h1>Trang không khả dụng</h1><Link to="/" className="button primary">Về tổng quan</Link></div>} />
          </Route>
        </Routes>
      </BrowserRouter>
      <Toaster position="bottom-right" richColors closeButton toastOptions={{ closeButtonAriaLabel: 'Đóng thông báo' }} />
    </QueryClientProvider>
  </StrictMode>,
)
