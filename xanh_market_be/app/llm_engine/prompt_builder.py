import json
import re
from datetime import timedelta, timezone
from typing import List
from app.models.farm_product import Product, EvidenceItem, Farm
from app.models.ai_core import PromptTemplate

VN_TZ = timezone(timedelta(hours=7))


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
            "Cấu trúc: Tiêu đề mở đầu thu hút (viết trực tiếp câu tiêu đề hấp dẫn, không ghi chữ 'Hook mở đầu') -> Câu chuyện chăm sóc/thu hoạch có minh chứng -> Số liệu độ ngọt/chất lượng -> Lời kêu gọi hành động (CTA) mua hàng kèm hashtag #XanhMarket #NongSanSach."
        ),
        "website": (
            "Kênh: Bài viết Website / Blog chuyên sâu.\n"
            "Phong cách: Chuyên nghiệp, chuẩn SEO, tường thuật chi tiết quy trình canh tác và giá trị dinh dưỡng.\n"
            "Cấu trúc: Tiêu đề bài viết nổi bật ở đầu bài và các đề mục đánh số (1., 2., 3.) rõ ràng; viết trực tiếp tên tiêu đề, tuyệt đối không ghi chữ 'H1:', 'H2:' ở đầu dòng; trích dẫn minh bạch xuất xứ nông trại và các chứng nhận tiêu chuẩn."
        ),
        "tiktok_script": (
            "Kênh: Kịch bản video ngắn TikTok / Reels (thời lượng linh hoạt từ 1 đến 3 phút).\n"
            "Phong cách: Nhịp điệu cuốn hút, lời thoại tự nhiên thuần Việt, không dùng thuật ngữ phim ảnh tiếng Anh như INT./EXT.\n"
            "BẮT BUỘC trình bày đúng 1 mẫu thống nhất sau (không bọc ngoặc đơn cả đoạn):\n"
            "TIÊU ĐỀ VIDEO: <Tiêu đề ngắn gọn, thu hút>\n\n"
            "Cảnh 1 (00:00 - 00:15): <Tên phân cảnh>\n"
            "- Hình ảnh: mô tả góc quay và hành động thực tế.\n"
            "- Lời thoại: câu nói tự nhiên (trích đúng số liệu từ bằng chứng).\n"
            "(Tự do tạo số lượng Cảnh 1, Cảnh 2, Cảnh 3... phù hợp cho video 1 - 3 phút)."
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
            if evi.recorded_at:
                dt = evi.recorded_at if evi.recorded_at.tzinfo else evi.recorded_at.replace(tzinfo=timezone.utc)
                time_str = dt.astimezone(VN_TZ).strftime("%d/%m/%Y %H:%M (GMT+7)")
            else:
                time_str = "N/A"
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

    GROUNDING_RULES = (
        "[NGUYÊN TẮC BẮT BUỘC KHI VIẾT BÀI]:\n"
        "1. Trung thực tuyệt đối: Chỉ dùng số liệu có trong thông tin sản phẩm/nông trại và bằng chứng nguồn; không tự thêm số liệu so sánh bên ngoài.\n"
        "2. Không in mã kỹ thuật: Không đưa mã UUID (như e4eaaaf2-...) hay tên trường JSON (như isolation_days: 7, brix: 9.2) vào bài viết; hãy viết thành câu tự nhiên cho khách hàng.\n"
        "3. Định dạng văn bản thuần sạch sẽ: Không dùng ký tự Markdown như **, __, `, tiêu đề # / ## hay đường kẻ ---; cũng không viết tiền tố 'H1:', 'H2:', 'H3:' trước tiêu đề. Hãy trình bày tiêu đề chính bằng CHỮ IN HOA và các đề mục bằng số 1., 2., 3. hoặc gạch đầu dòng (-) cho đẹp mắt (vẫn giữ #hashtag nếu kênh yêu cầu).\n"
        "4. Đơn vị tự nhiên: Viết bình thường như 22.5°C, 75%, 45.000 lux, 250 kg, 500g; tuyệt đối không dùng công thức LaTeX $...$.\n"
        "5. Chỉ xuất bài đăng hoàn chỉnh: Tuyệt đối không lặp lại các nguyên tắc, hướng dẫn hoặc thẻ ngoặc vuông [...] từ prompt vào nội dung trả về.\n"
        "6. Ngôn ngữ thuần Việt: Viết hoàn toàn bằng tiếng Việt tự nhiên, tuyệt đối không chêm chữ Hán/tiếng Trung hoặc từ tiếng Anh không cần thiết."
    )

    @classmethod
    def compile_system_prompt(cls, template: PromptTemplate) -> str:
        """Gắn các nguyên tắc Grounded Generation vào system_prompt để tránh mô hình nhỏ lặp lại hướng dẫn."""
        base_system = (template.system_prompt or "").strip()
        if base_system:
            return f"{base_system}\n\n{cls.GROUNDING_RULES}"
        return cls.GROUNDING_RULES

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

    @staticmethod
    def clean_generated_text(text: str) -> str:
        """Làm sạch định dạng Markdown thô (** / __ / # heading / `) và LaTeX đơn giản trong bài viết sinh ra."""
        if not text:
            return text

        cleaned = text
        # Chuyển các cụm LaTeX đơn vị phổ biến ($22.5^\circ\text{C}$, $75\%$, $250\text{ kg}$...) về chữ thường
        def _replace_latex(match: re.Match) -> str:
            inner = match.group(1)
            inner = re.sub(r"\^?\\circ\s*(?:\\text\{([^}]*)\})?", lambda m: f"°{m.group(1) or ''}", inner)
            inner = re.sub(r"\\text\{([^}]*)\}", r"\1", inner)
            inner = inner.replace(r"\%", "%").replace("\\", "")
            return re.sub(r"\s+", " ", inner).strip()

        cleaned = re.sub(r"\$([^$\n]{1,60})\$", _replace_latex, cleaned)
        # Bỏ Markdown bold/italic dạng **...** hoặc __...__ và backtick
        cleaned = re.sub(r"\*\*(.*?)\*\*", r"\1", cleaned, flags=re.DOTALL)
        cleaned = re.sub(r"__(.*?)__", r"\1", cleaned, flags=re.DOTALL)
        cleaned = cleaned.replace("**", "").replace("`", "")
        # Bỏ tiền tố tiêu đề Markdown (# , ## , ### ) hoặc nhãn H1:/H2: nhưng vẫn giữ nguyên #Hashtag
        cleaned = re.sub(r"(?m)^#{1,6}\s+", "", cleaned)
        cleaned = re.sub(r"(?im)^H[1-6]\s*[:\-]\s*", "", cleaned)
        cleaned = re.sub(r"(?m)^\*\s+", "- ", cleaned)
        cleaned = re.sub(r"(?m)^\s*[-*_]{3,}\s*$", "", cleaned)
        cleaned = re.sub(r"\n{3,}", "\n\n", cleaned)
        return cleaned.strip()
