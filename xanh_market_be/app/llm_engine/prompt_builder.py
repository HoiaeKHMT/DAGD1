import json
from typing import List
from app.models.farm_product import Product, EvidenceItem, Farm
from app.models.ai_core import PromptTemplate


class PromptBuilder:
    """
    Tầng biên soạn Prompt Contract từ Dữ liệu Nông trại & Bằng chứng xác thực.
    Đảm bảo mô hình LLM nhận đầy đủ ngữ cảnh nguồn (Grounding Data) theo đúng định dạng.
    """

    # Chỉ dẫn phong cách theo từng kênh truyền thông
    CHANNEL_GUIDELINES = {
        "facebook": (
            "Kênh: Facebook Fanpage.\n"
            "Phong cách: Thu hút, gần gũi, sử dụng emoji nông sản sinh động, phân đoạn rõ ràng bằng gạch đầu dòng.\n"
            "Cấu trúc: Hook mở đầu hấp dẫn -> Câu chuyện chăm sóc/thu hoạch có minh chứng -> Số liệu độ ngọt/chất lượng -> Lời kêu gọi hành động (CTA) mua hàng kèm hashtag #XanhMarket #NongSanSach."
        ),
        "website": (
            "Kênh: Bài viết Website / Blog chuyên sâu.\n"
            "Phong cách: Chuyên nghiệp, chuẩn SEO, tường thuật chi tiết quy trình canh tác và giá trị dinh dưỡng.\n"
            "Cấu trúc: Tiêu đề H1/H2 rõ ràng, trích dẫn minh bạch xuất xứ nông trại và các chứng nhận tiêu chuẩn."
        ),
        "tiktok_script": (
            "Kênh: Kịch bản video ngắn TikTok / Reels (thời lượng 45 - 60 giây).\n"
            "Phong cách: Nhịp điệu nhanh, hook thị giác trong 3 giây đầu.\n"
            "Cấu trúc: Phân định rõ cột [Hình ảnh/Cảnh quay tại vườn] và [Lời thoại/Voiceover], làm nổi bật khoảnh khắc thu hái thực tế."
        ),
        "zalo_oa": (
            "Kênh: Bản tin Zalo OA chăm sóc khách hàng thân thiết.\n"
            "Phong cách: Trang trọng, súc tích, tập trung thông báo lứa thu hoạch mới nhất và số lượng giới hạn trong ngày."
        ),
    }

    @staticmethod
    def format_evidence_list(evidences: List[EvidenceItem]) -> str:
        """Định dạng danh sách bằng chứng nguồn thành cấu trúc Grounded Data rõ ràng cho LLM."""
        if not evidences:
            return "Không có dữ liệu bằng chứng cụ thể."

        formatted_items = []
        for idx, evi in enumerate(evidences, 1):
            time_str = evi.recorded_at.strftime("%d/%m/%Y %H:%M") if evi.recorded_at else "N/A"
            meta_str = ""
            if evi.metadata_:
                try:
                    meta_str = f"\n   + Thông số kỹ thuật/Metadata: {json.dumps(evi.metadata_, ensure_ascii=False)}"
                except Exception:
                    pass

            item_text = (
                f"--- BẰNG CHỨNG #{idx} ---\n"
                f"- ID: {evi.id}\n"
                f"- Phân loại: {evi.evidence_type}\n"
                f"- Thời gian ghi nhận: {time_str}\n"
                f"- Tiêu đề: {evi.title}\n"
                f"- Nội dung xác thực: {evi.content_text}{meta_str}"
            )
            formatted_items.append(item_text)

        return "\n\n".join(formatted_items)

    @classmethod
    def compile_prompt(
        cls,
        template: PromptTemplate,
        product: Product,
        evidences: List[EvidenceItem],
    ) -> str:
        """
        Thay thế các biến template như {{product_name}}, {{farm_name}}, {{evidence_list}}...
        Đồng thời gắn kèm các nguyên tắc Grounded Generation chống Hallucination.
        """
        farm: Farm = product.farm
        farm_name = farm.name if farm else "Nông trại Đối tác Xanh Market"
        farm_location = farm.location if farm else "Lâm Đồng, Việt Nam"
        standards = farm.standards if (farm and farm.standards) else "VietGAP / Tiêu chuẩn canh tác an toàn"
        price_str = f"{product.price:,.0f} VND" if product.price else "Liên hệ bộ phận CSKH"

        evidence_text = cls.format_evidence_list(evidences)
        channel_guide = cls.CHANNEL_GUIDELINES.get(
            template.target_channel.lower(),
            f"Kênh tiếp thị: {template.target_channel}.",
        )

        prompt = template.prompt_template
        replacements = {
            "{{product_name}}": product.name,
            "{{product_sku}}": product.sku,
            "{{product_price}}": price_str,
            "{{farm_name}}": farm_name,
            "{{farm_location}}": farm_location,
            "{{standards}}": standards,
            "{{evidence_list}}": evidence_text,
            "{{target_channel}}": template.target_channel,
            "{{channel_guidelines}}": channel_guide,
        }

        for placeholder, value in replacements.items():
            prompt = prompt.replace(placeholder, str(value))

        # Bổ sung chỉ dẫn Grounding nếu template chưa có
        if "BẰNG CHỨNG" not in prompt:
            prompt += f"\n\n[DỮ LIỆU BẰNG CHỨNG NGUỒN]:\n{evidence_text}"

        return prompt
