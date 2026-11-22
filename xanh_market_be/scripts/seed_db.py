import json
import os
import sys
import uuid
from datetime import datetime, timezone
from decimal import Decimal
from urllib.parse import urlparse
import psycopg2
from psycopg2.extensions import ISOLATION_LEVEL_AUTOCOMMIT

# Thêm đường dẫn thư mục gốc vào sys.path để import được app
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.core.config import settings
from app.core.database import engine, SessionLocal
from app.models.base import Base
from app.models.farm_product import Farm, Product, EvidenceItem
from app.models.ai_core import AIModel, PromptTemplate, GenerationRun, RunEvidence
from app.models.workflow import ContentRevision, PublishedPost

MOCK_DIR = os.path.join(os.path.dirname(__file__), "mock_data")


def load_json(filename: str):
    path = os.path.join(MOCK_DIR, filename)
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def ensure_database_exists():
    """Tự động kết nối database 'postgres' mặc định để tạo database 'xanh_market_db' nếu chưa có."""
    db_url = settings.DATABASE_URL.replace("+psycopg2", "")
    parsed = urlparse(db_url)
    target_db = parsed.path.lstrip("/") or "xanh_market_db"

    # URL trỏ vào database quản trị mặc định 'postgres'
    admin_url = db_url.rsplit("/", 1)[0] + "/postgres"

    print(f"0. Kiểm tra Database '{target_db}' trên PostgreSQL...")
    try:
        conn = psycopg2.connect(admin_url)
        conn.set_isolation_level(ISOLATION_LEVEL_AUTOCOMMIT)
        cursor = conn.cursor()
        cursor.execute("SELECT 1 FROM pg_database WHERE datname = %s", (target_db,))
        exists = cursor.fetchone()
        if not exists:
            print(f"   -> Database '{target_db}' chưa tồn tại. Đang tự động tạo mới...")
            cursor.execute(f'CREATE DATABASE "{target_db}"')
            print(f"   -> Đã tạo thành công Database '{target_db}'!")
        else:
            print(f"   -> Database '{target_db}' đã tồn tại sẵn.")
        cursor.close()
        conn.close()
    except Exception as e:
        print(f"   -> Lưu ý khi kiểm tra/tạo database: {e}")


def seed_database():
    print("=" * 60)
    print("Bắt đầu nạp dữ liệu mẫu (Seed Database) cho Xanh Market AI CMS...")
    print("=" * 60)

    # 0. Tự động tạo Database nếu chưa có
    ensure_database_exists()

    # 1. Khởi tạo toàn bộ các bảng trong CSDL theo thiết kế ERD
    print("1. Tạo các bảng CSDL theo thiết kế ERD (9 bảng)...")
    try:
        Base.metadata.create_all(bind=engine)
        print("   -> Tạo bảng thành công!")
    except Exception as e:
        print(f"   -> Lỗi khi tạo bảng trong PostgreSQL: {e}")
        return

    db = SessionLocal()

    try:
        # 2. Seed Farms
        farms_data = load_json("farms.json")
        for f in farms_data:
            fid = uuid.UUID(f["id"])
            if not db.get(Farm, fid):
                farm = Farm(
                    id=fid,
                    name=f["name"],
                    location=f["location"],
                    standards=f.get("standards"),
                )
                db.add(farm)
        db.commit()
        print(f"2. Nạp thành công {len(farms_data)} Nông trại.")

        # 3. Seed Products
        products_data = load_json("products.json")
        for p in products_data:
            pid = uuid.UUID(p["id"])
            if not db.get(Product, pid):
                prod = Product(
                    id=pid,
                    farm_id=uuid.UUID(p["farm_id"]),
                    name=p["name"],
                    sku=p["sku"],
                    price=Decimal(str(p["price"])),
                )
                db.add(prod)
        db.commit()
        print(f"3. Nạp thành công {len(products_data)} Sản phẩm nông sản.")

        # 4. Seed Evidence Items
        evidences_data = load_json("evidence_items.json")
        for e in evidences_data:
            eid = uuid.UUID(e["id"])
            if not db.get(EvidenceItem, eid):
                evi = EvidenceItem(
                    id=eid,
                    product_id=uuid.UUID(e["product_id"]),
                    batch_code=e.get("batch_code"),
                    evidence_type=e["evidence_type"],
                    recorded_at=datetime.fromisoformat(e["recorded_at"].replace("Z", "+00:00")),
                    title=e["title"],
                    content_text=e["content_text"],
                    metadata=e.get("metadata"),
                )
                db.add(evi)
        db.commit()
        print(f"4. Nạp thành công {len(evidences_data)} Bằng chứng xác thực (Evidence Items).")

        # 5. Seed AI Models
        models_data = load_json("ai_models.json")
        for m in models_data:
            mid = uuid.UUID(m["id"])
            if not db.get(AIModel, mid):
                model = AIModel(
                    id=mid,
                    model_code=m["model_code"],
                    provider=m["provider"],
                    is_local=m["is_local"],
                    input_cost_per_1m=Decimal(str(m["input_cost_per_1m"])),
                    output_cost_per_1m=Decimal(str(m["output_cost_per_1m"])),
                )
                db.add(model)
        db.commit()
        print(f"5. Nạp thành công {len(models_data)} Mô hình AI (Local Ollama & Cloud API).")

        # 6. Seed Prompt Templates
        templates_data = load_json("prompt_templates.json")
        for t in templates_data:
            tid = uuid.UUID(t["id"])
            if not db.get(PromptTemplate, tid):
                tpl = PromptTemplate(
                    id=tid,
                    title=t["title"],
                    version=t.get("version", "1.0.0"),
                    target_channel=t["target_channel"],
                    system_prompt=t["system_prompt"],
                    prompt_template=t["prompt_template"],
                )
                db.add(tpl)
        db.commit()
        print(f"6. Nạp thành công {len(templates_data)} Prompt Templates đa kênh.")

        # 7. Seed Sample Benchmark Data (1 Run cho Local Ollama, 1 Run cho Cloud GPT-4o-mini)
        sample_run_local_id = uuid.UUID("aaaaaaaa-1111-2222-3333-000000000001")
        if not db.get(GenerationRun, sample_run_local_id):
            run_local = GenerationRun(
                id=sample_run_local_id,
                product_id=uuid.UUID("8f3bca12-1b12-4f33-8a9d-b4f74950ab99"),
                model_id=uuid.UUID("11111111-aaaa-bbbb-cccc-000000000001"),  # Qwen2.5 Local
                template_id=uuid.UUID("44444444-aaaa-bbbb-cccc-000000000004"),
                parameters={"temperature": 0.4, "max_tokens": 1000},
                compiled_prompt="Viết bài cho Cà chua bi Cherry Socola...",
                generated_text="🍅 Vị ngọt đậm đà từ tâm huyết nhà màng Đà Lạt!\nSáng sớm nay lúc 6h00, lứa Cà chua bi Cherry Socola đầu tiên vụ Đông của Nông trại Xanh Đà Lạt đã chính thức được thu hoạch thủ công. Từng quả đạt độ ngọt Brix 9.2%.",
                grounded_claims=[
                    {"claim": "Thu hoạch lúc 6h00 sáng thủ công tại vườn", "is_verified": True, "confidence": 0.98},
                    {"claim": "Độ ngọt brix đạt 9.2%", "is_verified": True, "confidence": 0.95},
                ],
                factuality_score=0.965,
                latency_ms=2150.0,
                prompt_tokens=420,
                completion_tokens=260,
                estimated_cost=Decimal("0.00"),
                reviewer="manager_huong",
                review_notes="Đã đối chiếu thông tin brix 9.2% và giờ thu hoạch, nội dung đạt chuẩn truyền thông.",
                status="PUBLISHED",
                created_at=datetime(2026, 10, 15, 10, 0, tzinfo=timezone.utc),
            )
            db.add(run_local)
            db.flush()

            db.add(RunEvidence(run_id=run_local.id, evidence_id=uuid.UUID("e4eaaaf2-d142-11e1-b3e4-080027620cdd"), is_cited=True))
            db.add(RunEvidence(run_id=run_local.id, evidence_id=uuid.UUID("f5fbbbf3-d142-11e1-b3e4-080027620cde"), is_cited=True))

            # Rev 1 (bản gốc)
            rev1 = ContentRevision(
                run_id=run_local.id,
                version_no=1,
                edited_content=run_local.generated_text,
                edit_distance=0,
                edit_ratio=0.0,
                updated_by="system_ai",
            )
            db.add(rev1)
            db.flush()

            # Rev 2 (bản đã chỉnh sửa của Operator)
            rev2 = ContentRevision(
                run_id=run_local.id,
                version_no=2,
                edited_content="🍅 [Xanh Market x Đà Lạt Farm] Vị ngọt đậm đà từ nhà màng hữu cơ!\nSáng sớm nay lúc 6h00, mẻ Cà chua bi Cherry Socola đầu mùa đã được thu hái thủ công. Độ ngọt tự nhiên Brix đạt chuẩn 9.2%. Đặt hàng ngay hôm nay!",
                edit_distance=35,
                edit_ratio=0.075,
                updated_by="operator_linh",
            )
            db.add(rev2)
            db.flush()

            # Published post
            post = PublishedPost(
                revision_id=rev2.id,
                published_channel="facebook_fanpage",
                external_post_url="https://facebook.com/xanhmarket/posts/1029384756",
            )
            db.add(post)
            db.commit()
            print("7. Nạp thành công dữ liệu thực nghiệm mẫu (Runs, Revisions, Published Posts).")

        print("=" * 60)
        print("HOÀN TẤT NẠP DỮ LIỆU SEED! HỆ THỐNG ĐÃ SẴN SÀNG CHẠY.")
        print("=" * 60)

    except Exception as ex:
        db.rollback()
        print(f"Lỗi khi nạp dữ liệu: {ex}")
    finally:
        db.close()


if __name__ == "__main__":
    seed_database()
