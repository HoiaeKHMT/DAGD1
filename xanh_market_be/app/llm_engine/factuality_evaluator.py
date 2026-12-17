import re
import unicodedata
import uuid
from typing import Any, Dict, List, Optional, Set, Tuple
from app.models.farm_product import EvidenceItem, Product


# Các từ nối/từ phổ thông tiếng Việt không mang ý nghĩa đối chiếu chuyên môn
_STOPWORDS: Set[str] = {
    "anh", "bạn", "bằng", "bên", "bởi", "các", "cách", "cái", "cần", "càng",
    "câu", "cây", "chất", "chỉ", "chiếc", "cho", "chưa", "chúng", "chuyên",
    "còn", "cùng", "cũng", "của", "dành", "dưới", "đang", "đạt", "đầu", "đây",
    "đến", "đều", "để", "đó", "được", "đưa", "giá", "giữa", "hãy", "hiện",
    "hoặc", "hơn", "hợp", "khi", "không", "kỹ", "làm", "lại", "lên", "loại",
    "lúc", "luôn", "lượng", "lượt", "mang", "màu", "một", "mỗi", "mới", "này",
    "nên", "nếu", "ngày", "ngay", "ngọt", "người", "nhà", "nhiều", "như",
    "những", "nổi", "nơi", "phải", "phần", "qua", "quả", "rất", "rằng", "rồi",
    "sạch", "sau", "sản", "sẽ", "số", "tại", "tất", "theo", "thêm", "thì",
    "thời", "thực", "tiếp", "toàn", "trái", "trên", "trong", "trước", "từ",
    "từng", "tự", "và", "vài", "vẫn", "vào", "về", "vì", "với", "vừa", "xuống",
}


class FactualityEvaluator:
    """
    Bộ đánh giá Tính trung thực (Factuality Check) & Đối chiếu bằng chứng (Evidence Grounding).
    Thiết kế dựa trên nguyên tắc đối chiếu số liệu, khe thông số kỹ thuật (metric slots)
    và ngưỡng liên quan tối thiểu để tránh gán nhầm bằng chứng hoặc báo mâu thuẫn giả.
    """

    # Định nghĩa các khe thông số kỹ thuật kèm từ khóa nhận diện và biểu thức trích giá trị
    _METRIC_SPECS: List[Dict[str, Any]] = [
        {
            "name": "brix",
            "cues": ("brix", "độ ngọt", "độ đường", "khúc xạ"),
            "pattern": re.compile(
                r"(?:brix|độ ngọt|độ đường)[^0-9\n]{0,20}?(\d+(?:[.,]\d+)?)\b(?!\s*(?:quả|trái|mẫu|lần|ngày|hộp|gói|túi|kg|g)\b)\s*%?"
                r"|(\d+(?:[.,]\d+)?)\s*%?\s*(?:độ\s+)?brix",
                re.IGNORECASE,
            ),
            "unit_type": "float",
        },
        {
            "name": "temp_c",
            "cues": ("nhiệt độ", "°c", "độ c"),
            "pattern": re.compile(
                r"(?:nhiệt độ)[^0-9\n]{0,25}?(\d+(?:[.,]\d+)?)\s*°?\s*c?"
                r"|(\d+(?:[.,]\d+)?)\s*°\s*c",
                re.IGNORECASE,
            ),
            "unit_type": "float",
        },
        {
            "name": "humidity_pct",
            "cues": ("độ ẩm",),
            "pattern": re.compile(
                r"(\d+(?:[.,]\d+)?)\s*%\s*độ\s+ẩm"
                r"|(?:độ\s+ẩm)[^0-9,\n]{0,30}?(\d+(?:[.,]\d+)?)\s*%?",
                re.IGNORECASE,
            ),
            "unit_type": "float",
        },
        {
            "name": "light_lux",
            "cues": ("lux", "quang hợp", "ánh sáng"),
            "pattern": re.compile(
                r"(\d{1,3}(?:[.,\s]\d{3})+|\d+(?:[.,]\d+)*)\s*lux"
                r"|(?:quang hợp|ánh sáng)[^0-9\n]{0,20}?(\d{1,3}(?:[.,\s]\d{3})+|\d+(?:[.,]\d+)*)",
                re.IGNORECASE,
            ),
            "unit_type": "int",
        },
        {
            "name": "yield_kg",
            "cues": ("sản lượng", "thu hoạch", "mẻ"),
            "pattern": re.compile(
                r"(?:sản lượng|thu hoạch)[^0-9\n]{0,25}?(\d+(?:[.,]\d+)?)\s*(tấn|kg)\b",
                re.IGNORECASE,
            ),
            "unit_type": "weight_kg",
        },
        {
            "name": "pack_weight_g",
            "cues": (),
            "pattern": re.compile(
                r"(?:định lượng|đóng gói|hộp|túi|gói)[^0-9\n]{0,20}?(\d+(?:[.,]\d+)?)\s*(kg|g|gram)\b"
                r"|\b(\d+(?:[.,]\d+)?)\s*(g|gram)\b",
                re.IGNORECASE,
            ),
            "unit_type": "weight_g",
        },
        {
            "name": "isolation_days",
            "cues": ("ngưng", "cách ly", "trước thu hoạch", "trước ngày thu hoạch"),
            "pattern": re.compile(
                r"(?:ngưng[^0-9\n]{0,40}|cách ly[^0-9\n]{0,20}|trước(?:\s+ngày)?\s+thu\s+hoạch[^0-9\n]{0,15})(\d+)\s*ngày",
                re.IGNORECASE,
            ),
            "unit_type": "int",
        },
        {
            "name": "harvest_time",
            "cues": ("thu hái", "thu hoạch", "hái"),
            "pattern": re.compile(
                r"\b(\d{1,2})\s*[h:]\s*(\d{2})\b"
                r"|\b(\d{1,2})\s*giờ(?:\s*(\d{1,2})\s*(?:phút)?)?\b"
                r"|\b(\d{1,2})h(?=\s*(?:sáng|chiều|tối|trưa))",
                re.IGNORECASE,
            ),
            "unit_type": "time",
        },
    ]

    _PRICE_CUE_RE = re.compile(r"\b(?:giá|niêm yết|vnd|vnđ|đồng)\b|\d\s*đ\b|₫", re.IGNORECASE)
    _PRICE_VALUE_RE = re.compile(
        r"(\d{1,3}(?:[.,\s]\d{3})+|\d+(?:[.,]\d+)?)\s*(?:vnd|vnđ|đồng|đ\b|₫)",
        re.IGNORECASE,
    )

    @classmethod
    def evaluate(
        cls,
        generated_text: str,
        evidences: List[EvidenceItem],
        product: Optional[Product] = None,
    ) -> Tuple[List[Dict[str, Any]], float, Dict[uuid.UUID, bool]]:
        """
        Đánh giá tính xác thực của nội dung sinh ra so với kho bằng chứng nguồn và thông tin sản phẩm.

        Trả về:
          1. grounded_claims: Danh sách các mệnh đề, bằng chứng trích dẫn tương ứng, độ tin cậy.
          2. factuality_score: Điểm số trung thực tổng hợp [0.0 - 1.0].
          3. citation_map: Bản đồ trích dẫn {evidence_id: is_cited}.
        """
        if not evidences and not product:
            return [], 0.5, {}

        candidate_sentences = cls._extract_candidate_claims(generated_text)
        if not candidate_sentences and generated_text.strip():
            candidate_sentences = [generated_text.strip()[:200]]

        evidence_index = cls._build_evidence_index(evidences)
        product_facts = cls._build_product_facts(product)

        grounded_claims: List[Dict[str, Any]] = []
        cited_evidence_ids: Set[uuid.UUID] = set()

        for sentence in candidate_sentences:
            claim_info = cls._verify_claim(sentence, evidence_index, product_facts)
            matched_evi_id = claim_info["evidence_id"]
            label = claim_info["verification_label"]

            if label == "SUPPORTED" and claim_info.get("supporting_evidence_ids"):
                cited_evidence_ids.update(claim_info["supporting_evidence_ids"])

            grounded_claims.append(
                {
                    "claim": sentence,
                    "evidence_id": str(matched_evi_id) if matched_evi_id else None,
                    "is_verified": claim_info["is_verified"],
                    "confidence": claim_info["confidence"],
                    "verification_label": label,
                }
            )

        factuality_score = cls._compute_factuality_score(grounded_claims)

        # Kiểm tra toàn văn bản để đánh dấu những bằng chứng thực sự được nhắc tới
        citation_map = cls._build_citation_map(generated_text, evidences, evidence_index, cited_evidence_ids)
        return grounded_claims, factuality_score, citation_map

    @classmethod
    def _compute_factuality_score(cls, grounded_claims: List[Dict[str, Any]]) -> float:
        """Tính điểm trung thực dựa trên các mệnh đề có thể kiểm chứng (bỏ qua câu marketing chung)."""
        verifiable = [c for c in grounded_claims if c["verification_label"] != "NON_VERIFIABLE"]
        if not verifiable:
            return 0.85

        supported = sum(1 for c in verifiable if c["verification_label"] == "SUPPORTED")
        contradicted = sum(1 for c in verifiable if c["verification_label"] == "CONTRADICTED")
        raw_score = (supported - 0.5 * contradicted) / len(verifiable)
        return round(max(0.0, min(raw_score, 1.0)), 3)

    @classmethod
    def _build_citation_map(
        cls,
        generated_text: str,
        evidences: List[EvidenceItem],
        evidence_index: Dict[uuid.UUID, Dict[str, Any]],
        cited_evidence_ids: Set[uuid.UUID],
    ) -> Dict[uuid.UUID, bool]:
        """Xác định bằng chứng nào thực sự được trích dẫn trong toàn bộ bài viết."""
        full_tokens = cls._extract_tokens(generated_text)
        citation_map: Dict[uuid.UUID, bool] = {}

        for evi in evidences:
            if evi.id in cited_evidence_ids:
                citation_map[evi.id] = True
                continue
            data = evidence_index[evi.id]
            num_overlap = len(full_tokens["numbers"].intersection(data["numbers"]))
            kw_overlap = len(full_tokens["keywords"].intersection(data["keywords"]))
            citation_map[evi.id] = (num_overlap >= 1 and kw_overlap >= 1) or kw_overlap >= 3

        return citation_map

    @classmethod
    def _extract_candidate_claims(cls, text: str) -> List[str]:
        """
        Trích xuất các câu mang tính khẳng định (Claims).
        Ưu tiên các câu chứa số liệu (nhiệt độ, độ Brix, ngày giờ, sản lượng) và khẳng định chất lượng.
        Không cắt vụn số thập phân (như 22.5 hoặc 9.2).
        """
        lines = [line.strip() for line in text.split("\n") if line.strip()]
        all_sentences: List[str] = []

        for line in lines:
            if line.startswith("#") or line.startswith("---") or line.startswith("==="):
                continue
            if any(cta in line.lower() for cta in ["đặt hàng ngay", "nhắn tin trực tiếp", "inbox ngay"]):
                continue

            clean_line = re.sub(r"[*_~`]", "", line)
            line_no_bullet = re.sub(r"[\u2010-\u2015\u2212]", "-", re.sub(r"^[*\-•\s]+", "", clean_line).strip())
            # Bỏ qua dòng phân cảnh kịch bản video (VD: "Phân cảnh 1: ...", "Tên phân cảnh: ... (00:00 - 00:10)", "- 4-20s | ...")
            if (
                re.match(r"^(?:tên\s+)?(?:phân\s+cảnh|cảnh|scene|kết\s+thúc|mở\s+đầu|outro)\b", line_no_bullet, re.IGNORECASE)
                or re.search(r"\(\s*\d+\s*-\s*\d+\s*(?:giây|s|phút)\s*\)$", line_no_bullet, re.IGNORECASE)
                or re.search(r"\(\s*\d{1,2}:\d{2}\s*-\s*\d{1,2}:\d{2}\s*\)\s*(?:[:\-].*)?$", line_no_bullet)
                or re.match(r"^\[?\s*\d+\s*-\s*\d+\s*(?:giây|s|phút)\b", line_no_bullet, re.IGNORECASE)
            ):
                continue

            parts = re.split(r"(?<=[a-zA-Zà-ỹÀ-Ỹ\)%])\.\s+|(?<=[!?])\s+", clean_line)
            for p in parts:
                clean = re.sub(r"^[*\-•\s]+", "", p).strip()
                if len(clean) <= 20 or clean.endswith(":"):
                    continue
                # Bỏ qua dòng tiêu đề mục đứng độc lập (kể cả dạng đánh số '1. ...', '2.1. ...' hoặc emoji '1️⃣ ...') khi phần chữ không chứa số và không kết thúc câu
                heading_no_emoji = re.sub(r"[0-9#*]\ufe0f?\u20e3", "", clean).strip()
                heading_body = re.sub(r"^\d{1,2}(?:\.\d{1,2})*\.?\s+", "", heading_no_emoji)
                if len(parts) == 1 and not re.search(r"\d+", heading_body) and heading_body[-1:] not in (".", "!", "?"):
                    continue
                all_sentences.append(clean)

        factual_claims = [s for s in all_sentences if re.search(r"\d+", s)]
        descriptive_claims = [s for s in all_sentences if not re.search(r"\d+", s)]

        candidates = factual_claims + descriptive_claims[:max(0, 25 - len(factual_claims))]
        return candidates[:25]

    @classmethod
    def _normalize_text(cls, text: str) -> str:
        # Chuẩn hóa NFC và đổi các dấu gạch nối Unicode (‑, –, —) về '-' để khớp mã như VG-LD-2026-089
        normalized = unicodedata.normalize("NFC", text).lower()
        return re.sub(r"[\u2010-\u2015\u2212]", "-", normalized)

    @classmethod
    def _normalize_number_str(cls, raw: str) -> Optional[str]:
        """Chuẩn hóa số nguyên/thập phân/nghìn (vd: '45.000' -> '45000', '9,2' -> '9.2')."""
        cleaned = raw.strip().rstrip("%")
        if re.fullmatch(r"\d{1,3}(?:[.,\s]\d{3})+", cleaned):
            return re.sub(r"[.,\s]", "", cleaned)
        cleaned = cleaned.replace(",", ".")
        try:
            val = float(cleaned)
            return str(int(val)) if val.is_integer() else f"{val:g}"
        except ValueError:
            return None

    @classmethod
    def _extract_tokens(cls, text: str) -> Dict[str, Any]:
        """Trích xuất ngày, giờ, số đã chuẩn hóa, từ khóa chuyên môn và các khe thông số."""
        # Loại bỏ emoji phím số (1️⃣, 2️⃣, ...) để không nhận nhầm làm số liệu thực tế
        norm = re.sub(r"[0-9#*]\ufe0f?\u20e3", " ", cls._normalize_text(text))

        dates: Set[str] = set()
        for day, month in re.findall(r"\b(\d{1,2})/(\d{1,2})(?:/\d{2,4})?\b", norm):
            dates.add(f"{int(day):02d}/{int(month):02d}")
        for day, month in re.findall(r"\bngày\s+(\d{1,2})\s+tháng\s+(\d{1,2})(?:\s+năm\s+\d{4})?\b", norm):
            dates.add(f"{int(day):02d}/{int(month):02d}")

        times: Set[str] = set()
        time_patterns = [
            r"\b(\d{1,2})\s*[h:]\s*(\d{2})\b",
            r"(?<![:h\d])(\d{1,2})\s*giờ(?:\s*(\d{1,2})\s*(?:phút)?)?\b",
            r"\b(\d{1,2})h(?=\s*(?:sáng|chiều|tối|trưa))",
        ]
        for tp in time_patterns:
            for match in re.findall(tp, norm):
                if isinstance(match, tuple):
                    h_str = match[0]
                    m_str = match[1] or "0"
                else:
                    h_str, m_str = match, "0"
                if int(h_str) <= 23 and int(m_str) <= 59:
                    times.add(f"{int(h_str):02d}:{int(m_str):02d}")

        # Loại bỏ ngày/giờ khỏi bản sao trước khi bắt số thường để tránh tách nhầm 15/10 -> 15, 10
        stripped = re.sub(r"\b\d{1,2}/\d{1,2}(?:/\d{2,4})?\b", " ", norm)
        stripped = re.sub(r"\bngày\s+\d{1,2}\s+tháng\s+\d{1,2}(?:\s+năm\s+\d{4})?\b", " ", stripped)
        for tp in time_patterns:
            stripped = re.sub(tp, " ", stripped)

        numbers: Set[str] = set()
        num_pattern = r"(?<![a-zA-Zà-ỹÀ-Ỹ\d/:-])(\d+(?:[.,]\d+)*)(?=(?:\s*(?:%|°c|°|kg|gram|g|lux|m|km|cm|mm|ha|lít|ml|phút|giờ|ngày|tháng|năm|tuần|quả|trái|hộp|gói|túi))?(?![a-zA-Z\d]))"
        for m in re.findall(num_pattern, stripped, flags=re.IGNORECASE):
            n = cls._normalize_number_str(m)
            if n:
                numbers.add(n)

        raw_words = re.findall(r"\b[a-zà-ỹ]{3,}\b", norm)
        keywords = {w for w in raw_words if w not in _STOPWORDS}

        metrics = cls._extract_metrics(stripped, raw_time_text=norm)
        return {
            "dates": dates,
            "times": times,
            "numbers": numbers,
            "keywords": keywords,
            "metrics": metrics,
        }

    @classmethod
    def _extract_metrics(cls, norm_text: str, raw_time_text: Optional[str] = None) -> Dict[str, str]:
        """Trích xuất giá trị chuẩn hóa cho từng khe thông số kỹ thuật (tách trên chuỗi đã bỏ ngày/giờ trừ harvest_time)."""
        extracted: Dict[str, str] = {}
        for spec in cls._METRIC_SPECS:
            name = spec["name"]
            target_text = (raw_time_text or norm_text) if name == "harvest_time" else norm_text
            if spec["cues"] and not any(cue in target_text for cue in spec["cues"]):
                continue
            match = spec["pattern"].search(target_text)
            if not match:
                continue
            unit_type = spec["unit_type"]

            if unit_type == "time":
                hour = match.group(1) or match.group(3) or match.group(5)
                minute = match.group(2) or match.group(4) or "0"
                if hour and int(hour) <= 23 and int(minute) <= 59:
                    extracted[name] = f"{int(hour):02d}:{int(minute):02d}"
            elif unit_type == "weight_kg":
                val_raw = match.group(1)
                unit = (match.group(2) or "kg").lower()
                num = cls._normalize_number_str(val_raw) if val_raw else None
                if num:
                    kgs = float(num) * 1000 if unit == "tấn" else float(num)
                    extracted[name] = str(int(kgs)) if kgs.is_integer() else f"{kgs:g}"
            elif unit_type == "weight_g":
                val_raw = match.group(1) or match.group(3)
                unit = (match.group(2) or match.group(4) or "g").lower()
                num = cls._normalize_number_str(val_raw) if val_raw else None
                if num:
                    grams = float(num) * 1000 if unit == "kg" else float(num)
                    extracted[name] = str(int(grams)) if grams.is_integer() else f"{grams:g}"
            else:
                val_raw = next((g for g in match.groups() if g), None)
                num = cls._normalize_number_str(val_raw) if val_raw else None
                if num:
                    extracted[name] = num

        return extracted

    @classmethod
    def _build_evidence_index(cls, evidences: List[EvidenceItem]) -> Dict[uuid.UUID, Dict[str, Any]]:
        """Phân tích và trích xuất số liệu, khe thông số và từ khóa từ từng bằng chứng."""
        index: Dict[uuid.UUID, Dict[str, Any]] = {}
        for evi in evidences:
            parts = [evi.title or "", evi.content_text or ""]
            if evi.batch_code:
                parts.append(evi.batch_code)
            if evi.metadata_:
                parts.append(str(evi.metadata_))
            combined = " ".join(parts)
            tokens = cls._extract_tokens(combined)
            # Chỉ giữ harvest_time cho bằng chứng loại harvest_event để tránh ảnh chụp/nhật ký khác gây mâu thuẫn giả
            if evi.evidence_type != "harvest_event":
                tokens["metrics"].pop("harvest_time", None)

            if evi.recorded_at:
                from datetime import timedelta, timezone
                vn_tz = timezone(timedelta(hours=7))
                local_dt = (evi.recorded_at if evi.recorded_at.tzinfo else evi.recorded_at.replace(tzinfo=timezone.utc)).astimezone(vn_tz)
                tokens["dates"].add(f"{local_dt.day:02d}/{local_dt.month:02d}")
                tokens["times"].add(f"{local_dt.hour:02d}:{local_dt.minute:02d}")
                tokens["numbers"].add(str(local_dt.year))
            # Bổ sung thông số trực tiếp từ metadata có cấu trúc nếu có
            if isinstance(evi.metadata_, dict):
                cls._merge_structured_metadata(tokens, evi.metadata_)

            index[evi.id] = {
                "title": evi.title,
                **tokens,
            }
        return index

    @classmethod
    def _merge_structured_metadata(cls, tokens: Dict[str, Any], meta: Dict[str, Any]) -> None:
        key_map = {
            "brix": "brix",
            "temp_c": "temp_c",
            "humidity_pct": "humidity_pct",
            "isolation_days": "isolation_days",
            "yield_kg": "yield_kg",
        }
        for meta_key, metric_name in key_map.items():
            if meta_key in meta and meta[meta_key] is not None:
                norm_val = cls._normalize_number_str(str(meta[meta_key]))
                if norm_val:
                    tokens["metrics"][metric_name] = norm_val
                    tokens["numbers"].add(norm_val)

    @classmethod
    def _build_product_facts(cls, product: Optional[Product]) -> Dict[str, Any]:
        """Trích xuất dữ liệu gốc từ sản phẩm và nông trại (giá, tên, SKU, địa điểm, chuẩn canh tác)."""
        if not product:
            return {
                "price": None,
                "keywords": set(),
                "name_keywords": set(),
                "sku": "",
                "farm_name": "",
                "farm_location": "",
                "standards": [],
            }

        text_parts = [product.name or "", product.sku or ""]
        farm_name = ""
        farm_location = ""
        standards_list: List[str] = []

        if getattr(product, "farm", None):
            farm = product.farm
            farm_name = cls._normalize_text(farm.name or "").strip()
            farm_location = cls._normalize_text(farm.location or "").strip()
            raw_standards = cls._normalize_text(farm.standards or "")
            standards_list = [s.strip() for s in re.split(r"[,;/]+", raw_standards) if len(s.strip()) >= 3]
            text_parts.extend([farm.name or "", farm.location or "", farm.standards or ""])

        tokens = cls._extract_tokens(" ".join(text_parts))
        name_tokens = cls._extract_tokens(product.name or "")
        price_str = None
        if product.price is not None:
            price_str = cls._normalize_number_str(f"{float(product.price):.0f}")

        return {
            "price": price_str,
            "keywords": tokens["keywords"],
            "name_keywords": name_tokens["keywords"],
            "sku": cls._normalize_text(product.sku or "").strip(),
            "farm_name": farm_name,
            "farm_location": farm_location,
            "standards": standards_list,
        }

    @classmethod
    def _count_product_fact_hits(cls, norm_sent: str, product_facts: Dict[str, Any]) -> int:
        """Đếm số thông tin định danh/chuẩn canh tác của sản phẩm & nông trại xuất hiện trong câu."""
        hits = 0
        if product_facts.get("sku") and product_facts["sku"] in norm_sent:
            hits += 2
        if product_facts.get("farm_name") and product_facts["farm_name"] in norm_sent:
            hits += 1
        if product_facts.get("farm_location") and product_facts["farm_location"] in norm_sent:
            hits += 1
        for std in product_facts.get("standards", []):
            if std in norm_sent:
                hits += 1
        return hits

    @classmethod
    def _verify_claim(
        cls,
        sentence: str,
        evidence_index: Dict[uuid.UUID, Dict[str, Any]],
        product_facts: Dict[str, Any],
    ) -> Dict[str, Any]:
        """
        Đối soát một mệnh đề với kho bằng chứng nguồn và thông tin sản phẩm.
        Chỉ gắn evidence_id khi có liên kết thực sự (trùng thông số/số liệu có ngữ cảnh hoặc nhiều từ khóa chuyên môn).
        """
        clean_sentence = re.sub(r"^\d{1,2}\.\s+", "", sentence.strip())
        claim_tokens = cls._extract_tokens(clean_sentence)
        norm_sent = cls._normalize_text(clean_sentence)

        claim_numbers: Set[str] = set(claim_tokens["numbers"])
        claim_dates: Set[str] = set(claim_tokens["dates"])
        claim_times: Set[str] = set(claim_tokens["times"])
        claim_metrics: Dict[str, str] = claim_tokens["metrics"]
        has_factual_values = bool(claim_numbers or claim_dates or claim_times or claim_metrics)

        # 1. Kiểm tra giá sản phẩm (nếu câu nhắc tới giá bán)
        price_matched = False
        price_contradicted = False
        if product_facts["price"] and cls._PRICE_CUE_RE.search(norm_sent):
            price_match = cls._PRICE_VALUE_RE.search(norm_sent)
            if price_match:
                claimed_price = cls._normalize_number_str(price_match.group(1))
                if claimed_price == product_facts["price"]:
                    price_matched = True
                    claim_numbers.discard(claimed_price)
                elif claimed_price:
                    price_contradicted = True

        if price_contradicted:
            return {
                "evidence_id": None,
                "is_verified": False,
                "confidence": 0.90,
                "verification_label": "CONTRADICTED",
            }

        # 2. Chấm điểm liên kết & kiểm tra mâu thuẫn trên từng bằng chứng
        best_support_id: Optional[uuid.UUID] = None
        best_support_score = 0.0
        supporting_evidence_ids: Set[uuid.UUID] = set()
        covered_numbers: Set[str] = set()
        covered_dates: Set[str] = set()
        covered_times: Set[str] = set()

        conflict_candidates: List[Tuple[uuid.UUID, Set[str]]] = []
        matched_metric_names: Set[str] = set()

        product_name_kws = product_facts.get("name_keywords", set())

        for evi_id, data in evidence_index.items():
            matched_nums = claim_numbers.intersection(data["numbers"])
            matched_dates = claim_dates.intersection(data["dates"])
            matched_times = claim_times.intersection(data["times"])
            shared_kws = claim_tokens["keywords"].intersection(data["keywords"])
            kw_overlap = len(shared_kws)
            distinctive_kw_overlap = len(shared_kws - product_name_kws)

            # Kiểm tra từng khe thông số kỹ thuật cùng loại
            metric_matches = 0
            evi_conflicts: Set[str] = set()
            for m_name, m_val in claim_metrics.items():
                if m_name in data["metrics"]:
                    if data["metrics"][m_name] == m_val:
                        metric_matches += 1
                        matched_metric_names.add(m_name)
                    else:
                        evi_conflicts.add(m_name)

            if evi_conflicts:
                conflict_candidates.append((evi_id, evi_conflicts))

            # Điều kiện tối thiểu để coi bằng chứng có liên quan tới mệnh đề
            numeric_hits = len(matched_nums) + len(matched_dates) + len(matched_times) + metric_matches
            has_numeric_link = numeric_hits >= 1 and (kw_overlap >= 1 or metric_matches >= 1)
            has_strong_text_link = (not has_factual_values) and (
                distinctive_kw_overlap >= 4 or (distinctive_kw_overlap >= 3 and len(claim_tokens["keywords"]) <= 10)
            )

            if not (has_numeric_link or has_strong_text_link):
                continue

            supporting_evidence_ids.add(evi_id)
            covered_numbers.update(matched_nums)
            covered_dates.update(matched_dates)
            covered_times.update(matched_times)

            score = (metric_matches * 4.0) + (len(matched_nums) * 3.0) + (len(matched_dates) * 2.5) + (len(matched_times) * 2.5) + (kw_overlap * 0.6)
            if score > best_support_score:
                best_support_score = score
                best_support_id = evi_id

        # 3. Chỉ báo mâu thuẫn nếu có khe thông số sai lệch mà không có bằng chứng nào khác khớp đúng khe đó
        conflict_evi_id = None
        max_real_conflicts = 0
        for evi_id, evi_conflicts in conflict_candidates:
            unresolved_conflicts = evi_conflicts - matched_metric_names
            if len(unresolved_conflicts) > max_real_conflicts:
                max_real_conflicts = len(unresolved_conflicts)
                conflict_evi_id = evi_id

        if conflict_evi_id is not None:
            return {
                "evidence_id": conflict_evi_id,
                "supporting_evidence_ids": set(),
                "is_verified": False,
                "confidence": 0.90,
                "verification_label": "CONTRADICTED",
            }

        # 4. Kiểm tra tất cả số liệu còn lại trong câu có được xác thực hết chưa
        if has_factual_values:
            remaining_nums = claim_numbers - covered_numbers
            remaining_dates = claim_dates - covered_dates
            remaining_times = claim_times - covered_times

            # Nếu câu có số nhưng tất cả số liệu đều đã được xác thực bởi evidence và/hoặc product.price
            if (best_support_id is not None or price_matched) and not (remaining_nums or remaining_dates or remaining_times):
                conf = min(0.75 + (best_support_score * 0.04) + (0.1 if price_matched else 0.0), 0.98)
                return {
                    "evidence_id": best_support_id,
                    "supporting_evidence_ids": supporting_evidence_ids,
                    "is_verified": True,
                    "confidence": round(conf, 2),
                    "verification_label": "SUPPORTED",
                }

            # Số liệu không khớp/chưa có trong bằng chứng đã chọn -> thiếu căn cứ, KHÔNG gắn nhầm evidence_id
            return {
                "evidence_id": None,
                "supporting_evidence_ids": set(),
                "is_verified": False,
                "confidence": 0.35,
                "verification_label": "INSUFFICIENT_EVIDENCE",
            }

        # 5. Câu mô tả định tính không chứa số liệu
        if best_support_id is not None:
            conf = min(0.70 + (best_support_score * 0.05), 0.92)
            return {
                "evidence_id": best_support_id,
                "supporting_evidence_ids": supporting_evidence_ids,
                "is_verified": True,
                "confidence": round(conf, 2),
                "verification_label": "SUPPORTED",
            }

        product_fact_hits = cls._count_product_fact_hits(norm_sent, product_facts)
        if product_fact_hits >= 2:
            conf = min(0.75 + (product_fact_hits * 0.04), 0.92)
            return {
                "evidence_id": None,
                "supporting_evidence_ids": set(),
                "is_verified": True,
                "confidence": round(conf, 2),
                "verification_label": "SUPPORTED",
            }

        return {
            "evidence_id": None,
            "supporting_evidence_ids": set(),
            "is_verified": False,
            "confidence": 0.50,
            "verification_label": "NON_VERIFIABLE",
        }
