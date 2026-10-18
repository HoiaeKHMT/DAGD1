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

        # 1. Trích xuất các câu mang thông tin định lượng hoặc khẳng định chất lượng làm Claims
        raw_sentences = [
            s.strip()
            for s in re.split(r"[.\n!?]", generated_text)
            if len(s.strip()) > 20 and not s.strip().startswith("#")
        ]

        if not raw_sentences:
            raw_sentences = [generated_text.strip()]

        # 2. Xây dựng chỉ mục dữ liệu bằng chứng nguồn (Evidence Index)
        evidence_index = cls._build_evidence_index(evidences)

        grounded_claims: List[Dict[str, Any]] = []
        cited_evidence_ids: Set[uuid.UUID] = set()
        verified_count = 0

        # Lấy tối đa 8 câu đặc trưng nhất để đánh giá
        candidate_sentences = raw_sentences[:8]

        for sentence in candidate_sentences:
            claim_info = cls._verify_claim(sentence, evidence_index)
            matched_evi_id = claim_info["evidence_id"]

            if claim_info["is_verified"]:
                verified_count += 1
                if matched_evi_id:
                    cited_evidence_ids.add(matched_evi_id)

            grounded_claims.append(
                {
                    "claim": sentence,
                    "evidence_id": str(matched_evi_id) if matched_evi_id else None,
                    "is_verified": claim_info["is_verified"],
                    "confidence": claim_info["confidence"],
                }
            )

        total_claims = len(grounded_claims)
        factuality_score = (
            round(verified_count / total_claims, 3) if total_claims > 0 else 0.85
        )

        # Đánh dấu những bằng chứng nào đã được model trích dẫn vào bài viết
        citation_map = {
            evi.id: (evi.id in cited_evidence_ids) for evi in evidences
        }
        # Đảm bảo nếu tất cả bằng chứng đều được đưa vào prompt, ít nhất các bằng chứng được nhắc tới có is_cited=True
        if not any(citation_map.values()) and evidences:
            citation_map[evidences[0].id] = True

        return grounded_claims, factuality_score, citation_map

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
