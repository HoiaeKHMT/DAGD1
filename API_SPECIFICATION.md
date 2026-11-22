# TÀI LIỆU ĐẶC TẢ API (RESTful API SPECIFICATION)
## Đề tài: Nghiên cứu và phát triển giải pháp dựa trên bằng chứng hỗ trợ tạo nội dung truyền thông sản phẩm nông nghiệp bằng mô hình ngôn ngữ lớn (Xanh Market)

---

## 1. TỔNG QUAN HỆ THỐNG

### 1.1. Mục tiêu
Hệ thống cung cấp giao diện lập trình ứng dụng (RESTful API) phục vụ quy trình làm việc khép kín (**Grounded AI-Assisted Content Workflow: Draft → Edit → Approve → Publish**):
1. **Quản lý dữ liệu nông hộ & Bằng chứng nguồn (Evidence Pool):** Nhật ký canh tác, thông số cảm biến IoT, chứng nhận tiêu chuẩn, sự kiện thu hoạch.
2. **Quản lý Model & Prompt Template:** Cấu hình các mô hình Local LLM (Ollama/vLLM) và Cloud LLM (OpenAI, Gemini...), quản lý các mẫu prompt theo kênh truyền thông.
3. **Quy trình sinh nội dung có bằng chứng & Đối sánh A/B (Grounded Generation & Batch Compare):** Gắn nhãn bằng chứng được trích dẫn (citation), đo lường độ chính xác (factuality score), thời gian phản hồi (latency), chi phí (token cost), hỗ trợ chạy song song nhiều model cùng lúc để so sánh.
4. **Quy trình hiệu đính & Phê duyệt (Human-in-the-loop & Approval Flow):** Theo dõi lịch sử phiên bản (`edit_distance`, `edit_ratio` so với bản AI gốc), kiểm soát duyệt bài theo trạng thái (`DRAFT` → `IN_REVIEW` → `APPROVED`/`REJECTED` → `PUBLISHED`).
5. **Xuất bản & Thống kê đối sánh (Publishing & Evaluation Benchmark):** Đăng tải lên đa kênh và cung cấp số liệu benchmark phục vụ đánh giá khoa học: `Quality × Latency × Cost × Human Edit Effort`.

### 1.2. Quy ước chung
- **Base URL:** `https://api.xanhmarket.vn/api/v1` (hoặc `http://localhost:8000/api/v1` ở môi trường dev)
- **Định dạng dữ liệu:** `application/json; charset=utf-8`
- **Mã định danh (ID):** UUID v4
- **Định dạng thời gian:** ISO 8601 (`YYYY-MM-DDTHH:mm:ss.sssZ`)
- **Authentication:** Bearer Token (JWT) qua Header: `Authorization: Bearer <access_token>`

### 1.3. Cấu trúc Response chuẩn
```json
// Thành công
{
  "success": true,
  "data": { ... },
  "message": "Thao tác thành công",
  "timestamp": "2026-10-18T10:00:00.000Z"
}

// Lỗi
{
  "success": false,
  "error": {
    "code": "INVALID_INPUT",
    "message": "Thông tin đầu vào không hợp lệ",
    "details": [ ... ]
  },
  "timestamp": "2026-10-18T10:00:00.000Z"
}
```

---

## 2. DANH SÁCH MODULE & ENDPOINTS

| Module | Chức năng chính | Bảng CSDL tương ứng |
| :--- | :--- | :--- |
| **1. Farms & Products** | Quản lý nông trại và thông tin sản phẩm nông sản | `FARMS`, `PRODUCTS` |
| **2. Evidence Items** | Quản lý kho bằng chứng nguồn (Nhật ký, IoT, Chứng nhận...) | `EVIDENCE_ITEMS` |
| **3. AI Models** | Quản lý registry các mô hình Local & Cloud | `AI_MODELS` |
| **4. Prompt Templates** | Quản lý mẫu câu lệnh theo từng kênh truyền thông | `PROMPT_TEMPLATES` |
| **5. Generation Runs** | Khởi chạy sinh nội dung đơn lẻ & chạy thử song song nhiều mô hình (A/B Test) | `GENERATION_RUNS`, `RUN_EVIDENCES` |
| **6. Content Revisions & Approval** | Human-in-the-loop: Lưu lịch sử sửa đổi, tính Edit Distance & Ratio so với bản gốc AI, duyệt bài | `CONTENT_REVISIONS`, `GENERATION_RUNS.status` |
| **7. Publishing** | Xuất bản bài viết đã được duyệt lên các kênh tiếp thị | `PUBLISHED_POSTS` |
| **8. Benchmark & Analytics** | Đánh giá tổng hợp Local vs Cloud (Latency, Cost, Edit Burden) | Tất cả bảng liên quan |

---

## 3. CHI TIẾT CÁC ENDPOINTS

### MODULE 1: NÔNG TRẠI & SẢN PHẨM (FARMS & PRODUCTS)

#### 1.1. Quản lý Trang trại (Farms)
- **`GET /farms`**: Lấy danh sách trang trại (hỗ trợ phân trang `page`, `limit`, tìm kiếm `search`).
- **`POST /farms`**: Thêm mới trang trại.
- **`GET /farms/{farm_id}`**: Xem chi tiết trang trại.
- **`PUT /farms/{farm_id}`**: Cập nhật thông tin trang trại.
- **`DELETE /farms/{farm_id}`**: Xóa trang trại.

##### Request Body mẫu: `POST /farms`
```json
{
  "name": "Nông trại Hữu cơ Xanh Đà Lạt",
  "location": "Lạc Dương, Lâm Đồng",
  "standards": "VietGAP, GlobalGAP, Organic USDA"
}
```

#### 1.2. Quản lý Sản phẩm (Products)
- **`GET /products`**: Danh sách sản phẩm (filter theo `farm_id`, `keyword`).
- **`POST /products`**: Tạo sản phẩm mới gắn với `farm_id`.
- **`GET /products/{product_id}`**: Xem chi tiết sản phẩm và tóm tắt số lượng bằng chứng sẵn có.
- **`PUT /products/{product_id}`**: Cập nhật sản phẩm.
- **`DELETE /products/{product_id}`**: Xóa sản phẩm.

##### Request Body mẫu: `POST /products`
```json
{
  "farm_id": "9b1deb4d-3b7d-4bad-9bdd-2b0d7b3dcb6d",
  "name": "Cà chua bi Cherry Socola",
  "sku": "XM-DALAT-TOMATO-01",
  "price": 65000.00
}
```

---

### MODULE 2: BẰNG CHỨNG NGUỒN (EVIDENCE ITEMS)
Quản lý các nguồn thông tin xác thực để đưa vào prompt context (grounding data), hạn chế hallucination của LLM.

#### 2.1. Lấy danh sách bằng chứng của sản phẩm
- **Endpoint:** `GET /products/{product_id}/evidences`
- **Query Params:**
  - `evidence_type`: Lọc theo loại (`cultivation_diary`, `iot_sensor`, `harvest_event`, `quality_cert`, `image_meta`)
  - `from_date`, `to_date`: Khoảng thời gian ghi nhận (`recorded_at`)
  - `page`, `limit`: Phân trang

##### Response mẫu: `200 OK`
```json
{
  "success": true,
  "data": {
    "total": 2,
    "items": [
      {
        "id": "e4eaaaf2-d142-11e1-b3e4-080027620cdd",
        "product_id": "8f3bca12-1b12-4f33-8a9d-b4f74950ab99",
        "batch_code": "BATCH-20261015-01",
        "evidence_type": "iot_sensor",
        "recorded_at": "2026-10-15T08:30:00Z",
        "title": "Chỉ số vi khí hậu nhà màng ngày 15/10",
        "content_text": "Nhiệt độ trung bình 22.5°C, độ ẩm 75%, cường độ sáng đạt 45000 lux, nồng độ brix mẫu ngẫu nhiên đạt 9.2%.",
        "metadata": {
          "sensor_node": "NODE-04A",
          "brix": 9.2,
          "humidity_avg": 75
        }
      },
      {
        "id": "f5fbbbf3-d142-11e1-b3e4-080027620cde",
        "product_id": "8f3bca12-1b12-4f33-8a9d-b4f74950ab99",
        "batch_code": "BATCH-20261017-01",
        "evidence_type": "harvest_event",
        "recorded_at": "2026-10-17T06:00:00Z",
        "title": "Thu hoạch lứa đầu tiên vụ Đông",
        "content_text": "Thu hái thủ công sáng sớm lúc 6h00, phân loại loại 1 tại vườn, đóng gói hộp giấy thân thiện môi trường.",
        "metadata": {
          "yield_kg": 250
        }
      }
    ]
  }
}
```

#### 2.2. Thêm bằng chứng mới (Đơn lẻ & Hàng loạt)
- **Endpoint thêm đơn lẻ:** `POST /products/{product_id}/evidences`
- **Endpoint thêm hàng loạt (Batch):** `POST /products/{product_id}/evidences/batch`
- **Request Body đơn lẻ:**
```json
{
  "batch_code": "BATCH-20261014-01",
  "evidence_type": "cultivation_diary",
  "recorded_at": "2026-10-14T14:00:00Z",
  "title": "Bón phân hữu cơ trùn quế đợt cuối",
  "content_text": "Sử dụng hoàn toàn phân trùn quế vi sinh tự ủ, ngưng mọi hoạt động xử lý sinh học trước thu hoạch 7 ngày.",
  "metadata": {
    "supervisor": "Kỹ sư Nguyễn Văn A",
    "fertilizer_type": "Organic Vermicompost"
  }
}
```
- **Request Body hàng loạt:**
```json
{
  "evidences": [
    {
      "batch_code": "BATCH-20261014-01",
      "evidence_type": "cultivation_diary",
      "recorded_at": "2026-10-14T14:00:00Z",
      "title": "Bón phân hữu cơ trùn quế đợt cuối",
      "content_text": "Sử dụng hoàn toàn phân trùn quế vi sinh tự ủ...",
      "metadata": { "supervisor": "Kỹ sư Nguyễn Văn A" }
    },
    {
      "batch_code": "BATCH-20261015-01",
      "evidence_type": "iot_sensor",
      "recorded_at": "2026-10-15T08:30:00Z",
      "title": "Chỉ số vi khí hậu nhà màng ngày 15/10",
      "content_text": "Nhiệt độ 22.5°C, độ ẩm 75%, brix 9.2%...",
      "metadata": { "brix": 9.2 }
    }
  ]
}
```

#### 2.3. Cập nhật / Xóa bằng chứng
- **`PUT /evidences/{evidence_id}`**: Sửa nội dung bằng chứng.
- **`DELETE /evidences/{evidence_id}`**: Xóa bằng chứng.

---

### MODULE 3: QUẢN LÝ MÔ HÌNH AI (AI MODELS REGISTRY)
Phục vụ nhu cầu cấu hình và thử nghiệm đối sánh mô hình Local (tự host: Ollama, vLLM, llama.cpp) và Cloud (OpenAI, Gemini, Anthropic).

#### 3.1. Danh sách mô hình AI
- **Endpoint:** `GET /ai-models`
- **Query Params:** `is_local` (boolean - true/false), `provider` (`openai`, `google`, `ollama`, `vllm`)

##### Response mẫu: `200 OK`
```json
{
  "success": true,
  "data": [
    {
      "id": "11111111-aaaa-bbbb-cccc-000000000001",
      "model_code": "qwen2.5-7b-instruct-q4",
      "provider": "ollama",
      "is_local": true,
      "input_cost_per_1m": 0.00,
      "output_cost_per_1m": 0.00
    },
    {
      "id": "22222222-aaaa-bbbb-cccc-000000000002",
      "model_code": "gpt-4o-mini",
      "provider": "openai",
      "is_local": false,
      "input_cost_per_1m": 0.15,
      "output_cost_per_1m": 0.60
    }
  ]
}
```

#### 3.2. Thêm mô hình AI mới
- **Endpoint:** `POST /ai-models`
- **Request Body:**
```json
{
  "model_code": "gemini-1.5-flash",
  "provider": "google",
  "is_local": false,
  "input_cost_per_1m": 0.075,
  "output_cost_per_1m": 0.30
}
```

#### 3.3. Cập nhật chi phí/thông số mô hình
- **`PUT /ai-models/{model_id}`**: Cập nhật giá token hoặc thông số.
- **`DELETE /ai-models/{model_id}`**: Xóa mô hình.

---

### MODULE 4: MẪU PROMPT (PROMPT TEMPLATES)
Quản lý các mẫu prompt được thiết kế theo văn phong và kênh phân phối tiếp thị (Facebook, TikTok script, Website blog, Zalo OA).

#### 4.1. Danh sách Prompt Template
- **Endpoint:** `GET /prompt-templates`
- **Query Params:** `target_channel` (`facebook`, `website`, `tiktok_script`, `zalo_oa`)

#### 4.2. Tạo mới Prompt Template
- **Endpoint:** `POST /prompt-templates`
- **Request Body:**
```json
{
  "title": "Bài viết truyền thông Facebook - Tập trung minh chứng canh tác",
  "version": "1.0.0",
  "target_channel": "facebook",
  "system_prompt": "Bạn là chuyên gia truyền thông nông sản sạch cho Xanh Market. Chỉ sử dụng thông tin có trong phần BẰNG CHỨNG để viết bài. Không phóng đại, không bịa đặt số liệu.",
  "prompt_template": "Viết bài Facebook hấp dẫn cho sản phẩm: {{product_name}} của {{farm_name}}.\nCác bằng chứng xác thực thu thập được:\n{{evidence_list}}\n\nYêu cầu cấu trúc:\n1. Tiêu đề lôi cuốn có emoji nông sản.\n2. Nội dung chính: Nhấn mạnh quá trình chăm sóc dựa trên các bằng chứng cụ thể trên.\n3. Trích dẫn rõ ràng số liệu (độ ngọt, thời gian thu hoạch, tiêu chuẩn).\n4. Lời kêu gọi hành động (CTA) mua hàng tại Xanh Market."
}
```

#### 4.3. Cập nhật & Xóa Template
- **`GET /prompt-templates/{template_id}`**
- **`PUT /prompt-templates/{template_id}`**
- **`DELETE /prompt-templates/{template_id}`**

---

### MODULE 5: SINH NỘI DUNG & ĐỐI CHIẾU BẰNG CHỨNG (GENERATION RUNS)
Đây là hạt nhân của đề tài, thực thi **Input Contract** và sinh bài viết gắn kèm kiểm tra **Factuality & Citation Grounding**.

> **Quy ước trạng thái vòng đời bài viết (`status` trong bảng `GENERATION_RUNS`):**
> - `DRAFT`: Vừa khởi tạo và gọi LLM sinh bài viết thành công (mặc định ban đầu).
> - `FAILED`: Lỗi trong quá trình gọi LLM (quá tải token, model offline, timeout...).
> - `IN_REVIEW`: Đã có Operator vào hiệu đính/chỉnh sửa nội dung (khi tạo revision mới).
> - `APPROVED`: Được Trưởng nhóm / Reviewer phê duyệt nội dung.
> - `REJECTED`: Bị từ chối duyệt (cần chỉnh sửa lại hoặc chạy sinh lại).
> - `PUBLISHED`: Đã chính thức xuất bản lên các kênh truyền thông.

#### 5.1. Khởi chạy sinh nội dung đơn lẻ (Run Generation)
- **Endpoint:** `POST /generation-runs`
- **Mô tả:** Hệ thống nhận danh sách bằng chứng được chọn (`evidence_ids`), nạp vào template, gọi LLM, tính toán số token, chi phí ước tính, thời gian chạy và đánh giá độ trung thực (Factuality Check / Hallucination detection). Mặc định sau khi sinh thành công, bản ghi được gán `status = "DRAFT"` và tự động khởi tạo revision đầu tiên (`version_no = 1`).

##### Request Body:
```json
{
  "product_id": "8f3bca12-1b12-4f33-8a9d-b4f74950ab99",
  "model_id": "11111111-aaaa-bbbb-cccc-000000000001",
  "template_id": "33333333-aaaa-bbbb-cccc-000000000003",
  "evidence_ids": [
    "e4eaaaf2-d142-11e1-b3e4-080027620cdd",
    "f5fbbbf3-d142-11e1-b3e4-080027620cde"
  ],
  "parameters": {
    "temperature": 0.4,
    "top_p": 0.9,
    "max_tokens": 1000
  }
}
```

##### Response mẫu: `201 Created`
```json
{
  "success": true,
  "data": {
    "run_id": "99999999-bbbb-cccc-dddd-000000000009",
    "product_id": "8f3bca12-1b12-4f33-8a9d-b4f74950ab99",
    "model_id": "11111111-aaaa-bbbb-cccc-000000000001",
    "template_id": "33333333-aaaa-bbbb-cccc-000000000003",
    "parameters": {
      "temperature": 0.4,
      "top_p": 0.9,
      "max_tokens": 1000
    },
    "compiled_prompt": "Viết bài Facebook hấp dẫn cho sản phẩm: Cà chua bi Cherry Socola...",
    "generated_text": "🍅 Vị ngọt đậm đà từ tâm huyết nhà màng Đà Lạt!\nSáng sớm nay lúc 6h00, lứa Cà chua bi Cherry Socola đầu tiên vụ Đông của Nông trại Xanh Đà Lạt đã chính thức được thu hoạch thủ công...",
    "grounded_claims": [
      {
        "claim": "Thu hoạch lúc 6h00 sáng thủ công tại vườn",
        "evidence_id": "f5fbbbf3-d142-11e1-b3e4-080027620cde",
        "is_verified": true,
        "confidence": 0.98
      },
      {
        "claim": "Độ ngọt brix đạt 9.2%",
        "evidence_id": "e4eaaaf2-d142-11e1-b3e4-080027620cdd",
        "is_verified": true,
        "confidence": 0.95
      }
    ],
    "factuality_score": 0.965,
    "latency_ms": 1820.5,
    "prompt_tokens": 420,
    "completion_tokens": 285,
    "estimated_cost": 0.00,
    "reviewer": null,
    "review_notes": null,
    "status": "DRAFT",
    "created_at": "2026-10-18T10:15:30Z",
    "evidences": [
      {
        "evidence_id": "e4eaaaf2-d142-11e1-b3e4-080027620cdd",
        "is_cited": true
      },
      {
        "evidence_id": "f5fbbbf3-d142-11e1-b3e4-080027620cde",
        "is_cited": true
      }
    ],
    "initial_revision_id": "77777777-ffff-aaaa-bbbb-111111111111"
  }
}
```

#### 5.2. Chạy đối sánh đa mô hình đồng thời (A/B Testing & Benchmark Runner)
- **Endpoint:** `POST /generation-runs/batch-compare`
- **Mô tả:** Phục vụ nghiên cứu thực nghiệm: Operator chọn cùng 1 bộ bằng chứng (`evidence_ids`) và mẫu câu lệnh (`template_id`), nhưng gửi kèm danh sách nhiều mô hình (`model_ids`, ví dụ: `[Ollama-Qwen, GPT-4o-mini]`). Backend kích hoạt chạy bất đồng bộ/song song và trả về kết quả đối sánh cạnh nhau để người dùng so sánh độ chính xác và tốc độ.

##### Request Body:
```json
{
  "product_id": "8f3bca12-1b12-4f33-8a9d-b4f74950ab99",
  "model_ids": [
    "11111111-aaaa-bbbb-cccc-000000000001",
    "22222222-aaaa-bbbb-cccc-000000000002"
  ],
  "template_id": "33333333-aaaa-bbbb-cccc-000000000003",
  "evidence_ids": [
    "e4eaaaf2-d142-11e1-b3e4-080027620cdd",
    "f5fbbbf3-d142-11e1-b3e4-080027620cde"
  ],
  "parameters": {
    "temperature": 0.4,
    "max_tokens": 1000
  }
}
```

##### Response mẫu: `201 Created`
```json
{
  "success": true,
  "data": {
    "batch_id": "batch-10101010-bbbb-cccc",
    "total_models": 2,
    "runs": [
      {
        "run_id": "run-local-0001",
        "model_id": "11111111-aaaa-bbbb-cccc-000000000001",
        "model_code": "qwen2.5-7b-instruct-q4",
        "is_local": true,
        "latency_ms": 2100.0,
        "factuality_score": 0.94,
        "estimated_cost": 0.00,
        "status": "DRAFT",
        "generated_text": "..."
      },
      {
        "run_id": "run-cloud-0002",
        "model_id": "22222222-aaaa-bbbb-cccc-000000000002",
        "model_code": "gpt-4o-mini",
        "is_local": false,
        "latency_ms": 910.5,
        "factuality_score": 0.97,
        "estimated_cost": 0.00035,
        "status": "DRAFT",
        "generated_text": "..."
      }
    ]
  }
}
```

#### 5.3. Xem chi tiết kết quả sinh nội dung
- **Endpoint:** `GET /generation-runs/{run_id}`
- **Mô tả:** Lấy thông tin đầy đủ về prompt, output, trạng thái duyệt hiện tại, danh sách claim đã kiểm chứng, citation map và các revision liên quan.

#### 5.4. Danh sách lịch sử các lượt sinh nội dung
- **Endpoint:** `GET /generation-runs`
- **Query Params:** `product_id`, `model_id`, `status` (`DRAFT`, `IN_REVIEW`, `APPROVED`, `REJECTED`, `PUBLISHED`), `from_date`, `to_date`, `page`, `limit`

---

### MODULE 6: QUẢN LÝ LỊCH SỬ CHỈNH SỬA & DUYỆT BÀI (CONTENT REVISIONS & APPROVAL FLOW)
Phục vụ cơ chế **Human-in-the-loop**: Operator duyệt và sửa draft do AI tạo ra. Hệ thống tự động tính toán khoảng cách chỉnh sửa (`edit_distance`) và tỷ lệ can thiệp (`edit_ratio`) để phục vụ nghiên cứu khoa học.

> ⚠️ **QUY ƯỚC QUAN TRỌNG - CHỐT CỨNG GỐC SO SÁNH (GROUND BASELINE):**
> `edited_content` của tất cả các phiên bản chỉnh sửa (`version_no >= 2`) **LUÔN LUÔN được so khớp trực tiếp với bản gốc ban đầu của AI** (`generated_text` trong bảng `GENERATION_RUNS`, tương ứng `version_no = 1`).
> 
> **Lý do khoa học:** Mục tiêu cốt lõi của đề tài là đo lường **Human Editing Effort (Gánh nặng chỉnh sửa)** thực tế đối với mô hình AI. Nếu so khớp giữa các phiên bản trung gian (ví dụ Version 3 so với Version 2), `edit_ratio` sẽ bị giảm giả tạo (chỉ còn ~2-3%), làm méo mó số liệu đo lường chất lượng mô hình ở API `/analytics/model-benchmarks`.
> - **`edit_distance`**: Khoảng cách chỉnh sửa Levenshtein (ký tự hoặc Word Levenshtein) giữa $T_{\text{edited}}$ và $T_{\text{generated\_raw}}$.
> - **`edit_ratio`**: Tỷ lệ chỉnh sửa chuẩn hóa = $\frac{\text{edit\_distance}}{\max(\text{len}(T_{\text{edited}}), \text{len}(T_{\text{generated\_raw}}))}$.

#### 6.1. Danh sách phiên bản chỉnh sửa của một Run
- **Endpoint:** `GET /generation-runs/{run_id}/revisions`

##### Response mẫu: `200 OK`
```json
{
  "success": true,
  "data": [
    {
      "id": "rev-1111-2222-3333",
      "run_id": "99999999-bbbb-cccc-dddd-000000000009",
      "version_no": 1,
      "edited_content": "Bản gốc do AI sinh ra (chưa chỉnh sửa)...",
      "edit_distance": 0,
      "edit_ratio": 0.0,
      "updated_by": "system_ai",
      "updated_at": "2026-10-18T10:15:30Z"
    },
    {
      "id": "rev-4444-5555-6666",
      "run_id": "99999999-bbbb-cccc-dddd-000000000009",
      "version_no": 2,
      "edited_content": "Bản sau khi Operator biên tập lại câu từ và hashtag...",
      "edit_distance": 42,
      "edit_ratio": 0.085,
      "updated_by": "operator_linh",
      "updated_at": "2026-10-18T10:22:15Z"
    }
  ]
}
```

#### 6.2. Tạo phiên bản chỉnh sửa mới (Save Edit Draft)
- **Endpoint:** `POST /generation-runs/{run_id}/revisions`
- **Mô tả:** Operator lưu nội dung đã biên tập.
  - Backend tự động tính `edit_distance` và `edit_ratio` bằng cách so khớp với **`generated_text` gốc của Run**.
  - Backend tự động cập nhật trạng thái của `GENERATION_RUNS` tương ứng sang **`IN_REVIEW`**.

##### Request Body:
```json
{
  "edited_content": "🍅 [Xanh Market x Farm Đà Lạt] Vị ngọt tự nhiên từ giống Cà chua bi Cherry Socola!\nSáng nay, mẻ cà chua đầu tiên đã được thu hoạch tinh tuyển lúc 6h00...",
  "updated_by": "operator_linh"
}
```

##### Response mẫu: `201 Created`
```json
{
  "success": true,
  "data": {
    "id": "rev-4444-5555-6666",
    "run_id": "99999999-bbbb-cccc-dddd-000000000009",
    "version_no": 2,
    "edit_distance": 42,
    "edit_ratio": 0.085,
    "updated_by": "operator_linh",
    "updated_at": "2026-10-18T10:22:15Z",
    "run_status": "IN_REVIEW"
  }
}
```

#### 6.3. So sánh Diff giữa 2 phiên bản
- **Endpoint:** `GET /revisions/{revision_id}/diff?compare_with={target_revision_id}`
- **Mô tả:** Trả về diff dạng delta text/line diff để hiển thị trực quan phần người dùng đã sửa đổi trên UI.

#### 6.4. Phê duyệt hoặc từ chối bài viết (Approval Action)
- **Endpoint:** `PATCH /generation-runs/{run_id}/status`
- **Mô tả:** Thực hiện bước duyệt bài trong quy trình: `draft → edit → approve → publish`. Cho phép Quản lý/Reviewer phê duyệt hoặc yêu cầu sửa đổi/từ chối.

##### Request Body:
```json
{
  "status": "APPROVED",
  "reviewer": "manager_huong",
  "review_notes": "Đã đối chiếu thông tin brix 9.2% và giờ thu hoạch, nội dung đạt chuẩn truyền thông."
}
```
*(Ghi chú: Giá trị hợp lệ của `status`: `APPROVED`, `REJECTED`, `IN_REVIEW`)*

##### Response mẫu: `200 OK`
```json
{
  "success": true,
  "data": {
    "run_id": "99999999-bbbb-cccc-dddd-000000000009",
    "status": "APPROVED",
    "reviewer": "manager_huong",
    "review_notes": "Đã đối chiếu thông tin brix 9.2% và giờ thu hoạch, nội dung đạt chuẩn truyền thông.",
    "updated_at": "2026-10-18T10:25:00Z"
  },
  "message": "Nội dung bài viết đã được phê duyệt"
}
```

---

### MODULE 7: XUẤT BẢN ĐA KÊNH (PUBLISHED POSTS)
Quản lý việc xuất bản phiên bản đã được duyệt (`revision_id`) lên các nền tảng mạng xã hội hoặc kênh tiếp thị.

> **Quy ước quan hệ nghiệp vụ ($1 \to N$):** Một phiên bản nội dung đã được phê duyệt (`CONTENT_REVISIONS`) có thể được xuất bản nhiều lần lên các kênh khác nhau (`facebook_fanpage`, `website_cms`, `zalo_oa`...) và lưu vết đường dẫn công bố thực tế tương ứng.

#### 7.1. Xuất bản bài viết (Publish Post)
- **Endpoint:** `POST /revisions/{revision_id}/publish`
- **Mô tả:** Xuất bản phiên bản được chỉ định. Hệ thống sẽ:
  1. Kiểm tra bài viết đã được duyệt (`status == "APPROVED"` hoặc đang ở `PUBLISHED` khi đăng thêm kênh tiếp theo) trước khi xuất bản.
  2. Tạo bản ghi mới trong bảng `PUBLISHED_POSTS`.
  3. Tự động đồng bộ cập nhật `status` của `GENERATION_RUNS` tương ứng sang **`PUBLISHED`**.

##### Request Body:
```json
{
  "published_channel": "facebook_fanpage",
  "external_post_url": "https://facebook.com/xanhmarket/posts/1029384756"
}
```

##### Response mẫu: `201 Created`
```json
{
  "success": true,
  "data": {
    "id": "pub-8888-9999-aaaa-bbbb",
    "revision_id": "rev-4444-5555-6666",
    "run_id": "99999999-bbbb-cccc-dddd-000000000009",
    "published_channel": "facebook_fanpage",
    "external_post_url": "https://facebook.com/xanhmarket/posts/1029384756",
    "published_at": "2026-10-18T10:30:00Z",
    "run_status": "PUBLISHED"
  }
}
```

#### 7.2. Lịch sử bài viết đã xuất bản
- **Endpoint:** `GET /published-posts`
- **Query Params:** `channel`, `from_date`, `to_date`, `page`, `limit`

---

### MODULE 8: ĐÁNH GIÁ & ĐỐI SÁNH KHOA HỌC (BENCHMARK & EVALUATION)
Cung cấp dữ liệu phục vụ nghiên cứu theo tiêu chí: **Quality (Factuality) × Latency × Cost × Edit Burden**.

#### 8.1. Thống kê đối sánh giữa các Mô hình AI
- **Endpoint:** `GET /analytics/model-benchmarks`
- **Query Params:**
  - `start_date`, `end_date`
  - `channel` (optional)
  - `product_id` (optional)

##### Response mẫu: `200 OK`
```json
{
  "success": true,
  "data": {
    "time_range": {
      "from": "2026-10-01T00:00:00Z",
      "to": "2026-10-18T23:59:59Z"
    },
    "metrics": [
      {
        "model_id": "11111111-aaaa-bbbb-cccc-000000000001",
        "model_code": "qwen2.5-7b-instruct-q4",
        "provider": "ollama",
        "is_local": true,
        "total_runs": 85,
        "avg_latency_ms": 2150.4,
        "avg_factuality_score": 0.924,
        "avg_edit_ratio": 0.142,
        "avg_edit_distance": 58.6,
        "total_cost_usd": 0.00
      },
      {
        "model_id": "22222222-aaaa-bbbb-cccc-000000000002",
        "model_code": "gpt-4o-mini",
        "provider": "openai",
        "is_local": false,
        "total_runs": 90,
        "avg_latency_ms": 940.2,
        "avg_factuality_score": 0.968,
        "avg_edit_ratio": 0.078,
        "avg_edit_distance": 31.2,
        "total_cost_usd": 0.045
      }
    ]
  }
}
```

#### 8.2. Xuất dữ liệu nghiệm thu (Export Benchmark Dataset)
- **Endpoint:** `GET /analytics/export-dataset`
- **Query Params:** `format` (`json` hoặc `csv`)
- **Mô tả:** Xuất trọn vẹn tập dữ liệu kiểm thử gồm các cặp: *(Evidence Context, Compiled Prompt, Generated Text, Final Edited Text, Edit Distance, Factuality Score, Latency, Cost)* phục vụ báo cáo Đồ án Chuyên ngành & Đồ án Tốt nghiệp.

---

## 4. BẢNG MÃ LỖI (HTTP STATUS CODES & BUSINESS ERROR CODES)

| HTTP Code | Error Code | Giải thích |
| :--- | :--- | :--- |
| `400 Bad Request` | `VALIDATION_ERROR` | Dữ liệu đầu vào sai định dạng hoặc thiếu trường bắt buộc |
| `401 Unauthorized` | `UNAUTHORIZED` | Token xác thực hết hạn hoặc không hợp lệ |
| `403 Forbidden` | `PERMISSION_DENIED` | Không có quyền thao tác trên tài nguyên này |
| `404 Not Found` | `RESOURCE_NOT_FOUND` | Không tìm thấy Trang trại / Sản phẩm / Bằng chứng / Run / Revision tương ứng |
| `422 Unprocessable` | `MODEL_INVOCATION_FAILED` | Mô hình LLM không phản hồi hoặc gặp lỗi runtime (Ollama offline, OpenAI Quota Exceeded) |
| `422 Unprocessable` | `INVALID_EVIDENCE_SELECTION`| Bằng chứng chọn không thuộc về sản phẩm được chỉ định |
| `500 Internal Error`| `INTERNAL_SERVER_ERROR` | Lỗi máy chủ chưa được kiểm soát |

---

## 5. MÔ HÌNH DỮ LIỆU ĐỐI ỨNG (MAPPING VỚI THIẾT KẾ ERD & USE CASE)

| Entity trong ERD | Bảng Database | Thuộc tính mới bổ sung | Use Case tương ứng | API Resource tương ứng |
| :--- | :--- | :--- | :--- | :--- |
| **FARMS** | `farms` | `id`, `name`, `location`, `standards` | UC-01: Quản lý Nông trại | `/api/v1/farms` |
| **PRODUCTS** | `products` | `id`, `farm_id`, `name`, `sku`, `price` | UC-02: Quản lý Sản phẩm | `/api/v1/products` |
| **EVIDENCE_ITEMS** | `evidence_items` | **`batch_code`** (Mã lô/đợt thu hoạch) | UC-03: Quản lý Bằng chứng | `/api/v1/products/{id}/evidences`, `/api/v1/evidences` |
| **PROMPT_TEMPLATES**| `prompt_templates` | **`version`** (Phiên bản câu lệnh: 1.0.0...) | UC-04: Cấu hình Prompt | `/api/v1/prompt-templates` |
| **AI_MODELS** | `ai_models` | `model_code`, `provider`, `is_local`, `costs` | UC-04: Cấu hình Mô hình | `/api/v1/ai-models` |
| **GENERATION_RUNS** | `generation_runs` | **`parameters`** ($\theta$), **`reviewer`**, **`review_notes`** | UC-05: Sinh đơn lẻ, UC-06: Batch Compare, UC-08: Duyệt bài | `/api/v1/generation-runs`, `/api/v1/generation-runs/{id}/status` |
| **RUN_EVIDENCES** | `run_evidences` | `run_id`, `evidence_id`, `is_cited` | UC-05: Gắn nhãn bằng chứng | Nhúng trong body và response của `/api/v1/generation-runs` |
| **CONTENT_REVISIONS**| `content_revisions` | `version_no`, `edit_distance`, `edit_ratio` | UC-07: Biên tập (Human-in-the-loop) | `/api/v1/generation-runs/{run_id}/revisions`, `/api/v1/revisions` |
| **PUBLISHED_POSTS** | `published_posts` | **Quan hệ $1 \to N$ từ Revisions** | UC-09: Xuất bản đa kênh | `/api/v1/revisions/{id}/publish`, `/api/v1/published-posts` |
| **BENCHMARK DATA** | *Tổng hợp CSDL* | $\text{Quality} \times \text{Latency} \times \text{Cost} \times \text{Edit Burden}$ | UC-10: Thống kê & Xuất Dataset | `/api/v1/analytics/model-benchmarks`, `/api/v1/analytics/export-dataset` |
