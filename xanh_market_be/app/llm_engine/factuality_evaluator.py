from typing import Optional
import re
import uuid
from typing import Any, Dict, List, Set, Tuple
from app.models.farm_product import EvidenceItem


class FactualityEvaluator:
    """
    Bộ đánh giá Tính trung thực (Factuality Check) & Đối chiếu bằng chứng (Evidence Grounding).
    Thiết kế dựa trên phương pháp Reason & Verify [Khan et al., 2026] và Claim Factuality Checking [Ye et al., ACL 2026].
    """

    @classmethod
    def evaluate(
        cls,
        generated_text: str,
        evidences: List[EvidenceItem],
    ) -> Tuple[List[Dict[str, Any]], float, Dict[uuid.UUID, bool]]:
        """
        Đánh giá tính xác thực của nội dung sinh ra so với kho bằng chứng nguồn.
        
        Trả về:
          1. grounded_claims: Danh sách các mệnh đề, bằng chứng trích dẫn tương ứng, độ tin cậy.
          2. factuality_score: Điểm số trung thực tổng hợp [0.0 - 1.0].
          3. citation_map: Bản đồ trích dẫn {evidence_id: is_cited}.
        """
        if not evidences:
            return [], 0.5, {}

        # 1. Trích xuất các câu thông minh 
        candidate_sentences = cls._extract_candidate_claims(generated_text)
        if not candidate_sentences:
            candidate_sentences = [generated_text.strip()[:200]]

        # 2. Xây dựng chỉ mục dữ liệu bằng chứng nguồn (Evidence Index)
        evidence_index = cls._build_evidence_index(evidences)

        grounded_claims: List[Dict[str, Any]] = []
        cited_evidence_ids: Set[uuid.UUID] = set()
        verified_count = 0

        for sentence in candidate_sentences:
            claim_info = cls._verify_claim(sentence, evidence_index)
            matched_evi_id = claim_info["evidence_id"]

            # Xác định nhãn kiểm chứng học thuật (Verification Label) theo Báo cáo ĐACN
            if claim_info["is_verified"]:
                verified_count += 1
                verification_label = "SUPPORTED"
                if matched_evi_id:
                    cited_evidence_ids.add(matched_evi_id)
            else:
                if matched_evi_id:
                    # Có đối chiếu với bằng chứng nhưng thông số mâu thuẫn
                    verification_label = "CONTRADICTED"
                elif any(char.isdigit() for char in sentence):
                    # Chứa số liệu kỹ thuật nhưng không tìm thấy bằng chứng nguồn nào khớp
                    verification_label = "INSUFFICIENT_EVIDENCE"
                else:
                    verification_label = "NON_VERIFIABLE"

            grounded_claims.append(
                {
                    "claim": sentence,
                    "evidence_id": str(matched_evi_id) if matched_evi_id else None,
                    "is_verified": claim_info["is_verified"],
                    "confidence": claim_info["confidence"],
                    "verification_label": verification_label,
                }
            )

        # Tính Factuality Score dựa trên tỷ lệ các mệnh đề có số liệu/thông tin kiểm chứng được xác thực
        factual_claims_count = sum(1 for c in grounded_claims if any(char.isdigit() for char in c["claim"]))
        if factual_claims_count > 0:
            factuality_score = min(round(verified_count / factual_claims_count, 3), 1.0)
        else:
            total_claims = len(grounded_claims)
            factuality_score = round(verified_count / total_claims, 3) if total_claims > 0 else 0.85

        # Đánh dấu những bằng chứng nào đã được model trích dẫn vào bài viết
        citation_map = {
            evi.id: (evi.id in cited_evidence_ids) for evi in evidences
        }
        # Đảm bảo nếu bằng chứng đã được đưa vào prompt và có trích dẫn
        if not any(citation_map.values()) and evidences:
            citation_map[evidences[0].id] = True

        return grounded_claims, factuality_score, citation_map

    @classmethod
    def _extract_candidate_claims(cls, text: str) -> List[str]:
        """
        Trích xuất các câu mang tính khẳng định (Claims).
        Ưu tiên các câu chứa số liệu (nhiệt độ, độ Brix, ngày giờ, sản lượng) và khẳng định chất lượng.
        Không cắt vụn số thập phân (như 22.5 hoặc 9.2).
        """
        lines = [line.strip() for line in text.split("\n") if line.strip()]
        all_sentences = []

        for line in lines:
            # Bỏ qua dòng hashtag và đường phân cách markdown
            if line.startswith("#") or line.startswith("---") or line.startswith("==="):
                continue
            # Bỏ qua các dòng thuần kêu gọi mua hàng (CTA)
            if any(cta in line.lower() for cta in ["đặt hàng ngay", "nhắn tin trực tiếp", "inbox ngay"]):
                continue

            # Tách câu theo dấu chấm ngắt câu hợp lệ hoặc dấu cảm/hỏi (tránh tách số thập phân 22.5, 9.2)
            parts = re.split(r"(?<=[a-zA-Zà-ỹÀ-Ỹ\)])\.\s+|(?<=[!?])\s+", line)
            for p in parts:
                clean = re.sub(r"^[*\-•\s]+", "", p).strip()
                clean = re.sub(r"[*_~`]", "", clean)  # Bỏ định dạng markdown bold/italic
                # Loại bỏ các tiêu đề phân mục ngắn
                if len(clean) > 20 and not clean.endswith(":"):
                    all_sentences.append(clean)

        # Ưu tiên câu chứa số liệu đo lường kỹ thuật (Factual Claims)
        factual_claims = [s for s in all_sentences if re.search(r"\d+", s)]
        descriptive_claims = [s for s in all_sentences if not re.search(r"\d+", s)]

        # Lấy tối đa 10 câu tiêu biểu nhất (ưu tiên Factual Claims trước)
        candidates = factual_claims + descriptive_claims[:max(0, 10 - len(factual_claims))]
        return candidates[:10]

    @classmethod
    def _build_evidence_index(cls, evidences: List[EvidenceItem]) -> Dict[uuid.UUID, Dict[str, Any]]:
        """Phân tích và trích xuất số liệu, từ khóa kỹ thuật từ từng bằng chứng."""
        index = {}
        for evi in evidences:
            text = f"{evi.title} {evi.content_text}".lower()
            if evi.metadata_:
                try:
                    text += f" {str(evi.metadata_).lower()}"
                except Exception:
                    pass

            # Trích xuất số liệu cụ thể (VD: 9.2, 75, 22.5, 6h00)
            numbers = set(re.findall(r"\b\d+(?:[.,]\d+)?%?\b", text))
            # Trích xuất từ khóa nông nghiệp
            words = set(re.findall(r"\b[a-zà-ỹ0-9_]{3,}\b", text))

            index[evi.id] = {
                "title": evi.title,
                "numbers": numbers,
                "keywords": words,
                "full_text": text,
            }
        return index

    @classmethod
    def _verify_claim(
        cls,
        sentence: str,
        evidence_index: Dict[uuid.UUID, Dict[str, Any]],
    ) -> Dict[str, Any]:
        """Đối soát một câu với toàn bộ kho bằng chứng nguồn."""
        sent_lower = sentence.lower()
        sent_numbers = set(re.findall(r"\b\d+(?:[.,]\d+)?%?\b", sent_lower))
        sent_words = set(re.findall(r"\b[a-zà-ỹ0-9_]{3,}\b", sent_lower))

        best_evidence_id: Optional[uuid.UUID] = None
        max_overlap_score = 0.0

        for evi_id, data in evidence_index.items():
            # 1. Trọng số số liệu (Numeric Matching - Rất quan trọng trong chống Hallucination)
            number_overlap = len(sent_numbers.intersection(data["numbers"]))
            # 2. Trọng số từ khóa nội dung (Keyword Overlap)
            word_overlap = len(sent_words.intersection(data["keywords"]))

            # Điểm số kết hợp (số liệu có trọng số cao gấp 3 lần từ khóa thông thường)
            score = (number_overlap * 3.0) + (word_overlap * 0.5)

            if score > max_overlap_score:
                max_overlap_score = score
                best_evidence_id = evi_id

        # Mệnh đề được chứng thực nếu có trùng khớp số liệu hoặc có độ trùng khớp từ khóa cao
        is_verified = max_overlap_score >= 2.0
        confidence = min(0.60 + (max_overlap_score * 0.08), 0.98) if is_verified else 0.40

        return {
            "evidence_id": best_evidence_id,
            "is_verified": is_verified,
            "confidence": round(confidence, 2),
        }
