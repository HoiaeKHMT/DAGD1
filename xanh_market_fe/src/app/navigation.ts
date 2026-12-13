import { BarChart3, CheckCheck, ClipboardList, FileSearch, GitCompareArrows, LayoutDashboard, Megaphone, Settings2, Sparkles, Sprout, Warehouse } from 'lucide-react'

export const navigation = [
  { path: '/', label: 'Tổng quan', icon: LayoutDashboard, group: 'Không gian quản trị' },
  { path: '/farms', label: 'Nông trại', icon: Sprout, group: 'Dữ liệu & cấu hình' },
  { path: '/products', label: 'Sản phẩm', icon: Warehouse, group: 'Dữ liệu & cấu hình' },
  { path: '/evidence', label: 'Bằng chứng', icon: FileSearch, group: 'Dữ liệu & cấu hình' },
  { path: '/ai', label: 'Cấu hình AI', icon: Settings2, group: 'Dữ liệu & cấu hình' },
  { path: '/generate', label: 'Tạo nội dung', icon: Sparkles, group: 'Quy trình nội dung' },
  { path: '/compare', label: 'So sánh mô hình', icon: GitCompareArrows, group: 'Quy trình nội dung' },
  { path: '/content', label: 'Quản lý nội dung', icon: ClipboardList, group: 'Quy trình nội dung' },
  { path: '/review', label: 'Kiểm duyệt', icon: CheckCheck, group: 'Quy trình nội dung' },
  { path: '/publish', label: 'Xuất bản', icon: Megaphone, group: 'Quy trình nội dung' },
  { path: '/analytics', label: 'Thống kê', icon: BarChart3, group: 'Quy trình nội dung' },
]
