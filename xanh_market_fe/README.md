# Xanh Market Frontend

Nguyên mẫu quản trị tiếng Việt cho UC01–UC10. Giao diện dùng API FastAPI của repository và đọc dữ liệu từ PostgreSQL qua Backend.

## Yêu cầu

- Node.js 20.19+ trong nhánh 20, hoặc 22.12 trở lên. Môi trường kiểm tra dùng Node.js 24.11.0 và npm 11.6.1.
- Python và PostgreSQL cho Backend. Có thể dùng một database phát triển riêng hoặc API nội bộ đã được Người 2 cấp quyền sử dụng.
- Dùng `package-lock.json` để cài lại phiên bản đã kiểm tra.

## Chạy Backend

Tại thư mục gốc repository, với PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r .\xanh_market_be\requirements.txt
Set-Location .\xanh_market_be
$env:DATABASE_URL = 'postgresql+psycopg2://USER:PASSWORD@127.0.0.1:5432/DEV_DB'
$env:DEBUG = 'false'
..\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Thay URL bằng kết nối PostgreSQL phát triển được cấp. Nếu đã có môi trường ảo và cấu hình hợp lệ, dùng lại chúng. Database phải tồn tại trước khi chạy; lifespan Backend tạo các bảng còn thiếu. Kiểm tra `http://localhost:8000/api/v1/farms` để xác minh kết nối dữ liệu. UC01–UC04 có thể bắt đầu từ database trống, theo thứ tự nông trại → sản phẩm → bằng chứng. Seed là tùy chọn chỉ dành cho database thử nghiệm riêng.

Client gọi mặc định `http://localhost:8000/api/v1`. Backend hiện cho phép CORS từ `http://localhost:5173` và `http://127.0.0.1:5173`; nếu đổi origin cần xác nhận cấu hình với Người 2. API hiện tại chưa gắn JWT. Các khóa provider LLM chỉ thuộc cấu hình Backend. UC05 cần mô hình hoạt động và xác nhận chi phí trước khi chạy LLM thật.

## Chạy Frontend

Mở terminal khác tại thư mục gốc repository:

```powershell
Set-Location .\xanh_market_fe
npm.cmd ci --strict-peer-deps
npm.cmd run dev
```

Mở [http://localhost:5173](http://localhost:5173). Nếu dùng API khác, khai báo `VITE_API_BASE_URL` trong `.env.local` theo [.env.example](.env.example) rồi khởi động lại Vite. Biến `VITE_*` được đóng gói công khai trong client, chỉ đặt địa chỉ API tại đây.

## Kiểm tra và bản build

```powershell
npm.cmd run typecheck
npm.cmd run lint
npm.cmd run build
npm.cmd run preview
```

Dừng dev server trước preview vì cả hai dùng cổng 5173. Đặt SPA fallback về `index.html` nếu phục vụ bản build trên web server khác.

## Phạm vi giao diện

| Mục | Thao tác |
| --- | --- |
| Nông trại | Liệt kê, tìm kiếm, phân trang, xem, thêm, sửa, xóa |
| Sản phẩm | Lọc theo nông trại, tìm tên/SKU, phân trang, xem và CRUD |
| Bằng chứng | Chọn sản phẩm, lọc loại và ngày, phân trang, xem, thêm, sửa, xóa, nhập lô JSON |
| Cấu hình AI | CRUD registry model và mẫu prompt, lọc provider, môi trường hoặc kênh |

Mã lô của bằng chứng và phiên bản mẫu prompt hỗ trợ nhập và chỉnh sửa trực tiếp trên giao diện. Mở **Tạo nội dung** tại `/generate` cho UC05. Các mục So sánh mô hình, Quản lý nội dung, Kiểm duyệt, Xuất bản và Thống kê đã mở. Xuất bản lưu kênh và URL của bài đã đăng. Đối sánh chạy tuần tự trên Backend và thống kê hiển thị chỉ số do API tổng hợp.
