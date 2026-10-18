import time
from decimal import Decimal
from typing import Any, Dict, Optional, Tuple
import httpx

from app.core.config import settings
from app.core.exceptions import ModelInvocationException
from app.models.ai_core import AIModel


class LLMResult:
    """Kết quả phản hồi của mô hình LLM cùng các chỉ số đo lường thực nghiệm."""

    def __init__(
        self,
        generated_text: str,
        latency_ms: float,
        prompt_tokens: int,
        completion_tokens: int,
        estimated_cost: Decimal,
        raw_response: Optional[Dict[str, Any]] = None,
    ):
        self.generated_text = generated_text
        self.latency_ms = latency_ms
        self.prompt_tokens = prompt_tokens
        self.completion_tokens = completion_tokens
        self.estimated_cost = estimated_cost
        self.raw_response = raw_response or {}


class LLMClient:
    """
    Tầng giao tiếp thống nhất hỗ trợ cả Local LLM (Ollama) và Cloud LLM (OpenAI, Gemini).
    Theo dõi chính xác: Latency (ms), Số Token tiêu thụ, Chi phí ước tính (USD).
    """

    @classmethod
    def generate(
        cls,
        model: AIModel,
        system_prompt: str,
        compiled_prompt: str,
        temperature: float = 0.4,
        max_tokens: int = 1000,
    ) -> LLMResult:
        start_time = time.perf_counter()
        provider = model.provider.lower().strip()

        try:
            if provider == "ollama":
                text, p_tokens, c_tokens = cls._call_ollama(
                    model_code=model.model_code,
                    system_prompt=system_prompt,
                    user_prompt=compiled_prompt,
                    temperature=temperature,
                    max_tokens=max_tokens,
                )
            elif provider == "openai":
                text, p_tokens, c_tokens = cls._call_openai(
                    model_code=model.model_code,
                    system_prompt=system_prompt,
                    user_prompt=compiled_prompt,
                    temperature=temperature,
                    max_tokens=max_tokens,
                )
            elif provider in ("google", "gemini"):
                text, p_tokens, c_tokens = cls._call_gemini(
                    model_code=model.model_code,
                    system_prompt=system_prompt,
                    user_prompt=compiled_prompt,
                    temperature=temperature,
                    max_tokens=max_tokens,
                )
            else:
                raise ModelInvocationException(
                    message=f"Nhà cung cấp mô hình '{model.provider}' hiện chưa được hỗ trợ."
                )

            end_time = time.perf_counter()
            latency_ms = round((end_time - start_time) * 1000, 2)

            # Tính chi phí dựa trên đơn giá token cấu hình trong bảng ai_models
            in_cost = (Decimal(p_tokens) * model.input_cost_per_1m) / Decimal("1000000")
            out_cost = (Decimal(c_tokens) * model.output_cost_per_1m) / Decimal("1000000")
            estimated_cost = round(in_cost + out_cost, 6)

            return LLMResult(
                generated_text=text,
                latency_ms=latency_ms,
                prompt_tokens=p_tokens,
                completion_tokens=c_tokens,
                estimated_cost=estimated_cost,
            )

        except Exception as e:
            if isinstance(e, ModelInvocationException):
                raise e
            raise ModelInvocationException(
                message=f"Lỗi khi thực thi mô hình {model.model_code} ({model.provider}): {str(e)}"
            )

    @classmethod
    def _call_ollama(
        cls,
        model_code: str,
        system_prompt: str,
        user_prompt: str,
        temperature: float,
        max_tokens: int,
    ) -> Tuple[str, int, int]:
        """Gọi Local LLM thông qua REST endpoint của Ollama."""
        url = f"{settings.OLLAMA_BASE_URL.rstrip('/')}/api/generate"
        payload = {
            "model": model_code,
            "system": system_prompt,
            "prompt": user_prompt,
            "stream": False,
            "options": {
                "temperature": temperature,
                "num_predict": max_tokens,
            },
        }
        try:
            with httpx.Client(timeout=90.0) as client:
                res = client.post(url, json=payload)
                if res.status_code == 200:
                    data = res.json()
                    text = data.get("response", "").strip()
                    prompt_tokens = data.get("prompt_eval_count", len(user_prompt) // 4)
                    completion_tokens = data.get("eval_count", len(text) // 4)
                    return text, prompt_tokens, completion_tokens
                raise ModelInvocationException(
                    message=f"Ollama trả về mã lỗi HTTP {res.status_code}: {res.text}"
                )
        except httpx.ConnectError:
            raise ModelInvocationException(
                message=f"Không thể kết nối đến Ollama tại {settings.OLLAMA_BASE_URL}. Vui lòng kiểm tra ứng dụng Ollama đã được khởi động chưa."
            )
        except Exception as e:
            if isinstance(e, ModelInvocationException):
                raise e
            raise ModelInvocationException(
                message=f"Lỗi khi gọi mô hình Ollama ({model_code}): {str(e)}"
            )

    @classmethod
    def _call_openai(
        cls,
        model_code: str,
        system_prompt: str,
        user_prompt: str,
        temperature: float,
        max_tokens: int,
    ) -> Tuple[str, int, int]:
        """Gọi OpenAI API (GPT-4o-mini, GPT-4o...)."""
        if not settings.OPENAI_API_KEY or "your_" in settings.OPENAI_API_KEY:
            raise ModelInvocationException(
                message="Chưa cấu hình OPENAI_API_KEY hợp lệ trong file .env. Vui lòng cập nhật API key để sử dụng OpenAI."
            )

        try:
            from openai import OpenAI

            client = OpenAI(api_key=settings.OPENAI_API_KEY)
            response = client.chat.completions.create(
                model=model_code,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                temperature=temperature,
                max_tokens=max_tokens,
            )
            text = response.choices[0].message.content or ""
            p_tokens = response.usage.prompt_tokens if response.usage else len(user_prompt) // 4
            c_tokens = response.usage.completion_tokens if response.usage else len(text) // 4
            return text.strip(), p_tokens, c_tokens
        except Exception as e:
            raise ModelInvocationException(
                message=f"Lỗi khi gọi OpenAI API ({model_code}): {str(e)}"
            )

    @classmethod
    def _call_gemini(
        cls,
        model_code: str,
        system_prompt: str,
        user_prompt: str,
        temperature: float,
        max_tokens: int,
    ) -> Tuple[str, int, int]:
        """Gọi Google Gemini API (gemini-flash-latest, gemini-3.8-flash...)."""
        if not settings.GEMINI_API_KEY or "your_" in settings.GEMINI_API_KEY:
            raise ModelInvocationException(
                message="Chưa cấu hình GEMINI_API_KEY hợp lệ trong file .env. Vui lòng cập nhật API key để sử dụng Google Gemini."
            )

        try:
            from google import genai
            from google.genai import types

            client = genai.Client(api_key=settings.GEMINI_API_KEY)
            full_prompt = f"System: {system_prompt}\n\nUser: {user_prompt}"
            # Vô hiệu hóa thinking budget để toàn bộ token được dùng cho bài viết tiếp thị hoàn chỉnh
            config = types.GenerateContentConfig(
                temperature=temperature,
                max_output_tokens=max(max_tokens, 2048),
                thinking_config=types.ThinkingConfig(thinking_budget=0),
            )

            # Tự động map model code sang phiên bản hiện hành nếu model cũ bị deprecated
            actual_model = model_code
            if "1.5" in model_code or "2.5" in model_code:
                actual_model = "gemini-flash-latest"

            try:
                response = client.models.generate_content(
                    model=actual_model,
                    contents=full_prompt,
                    config=config,
                )
            except Exception as model_err:
                # Nếu model cụ thể không tìm thấy, thử lại với gemini-flash-latest
                if actual_model != "gemini-flash-latest":
                    response = client.models.generate_content(
                        model="gemini-flash-latest",
                        contents=full_prompt,
                        config=config,
                    )
                else:
                    raise model_err

            text = response.text or ""
            usage = getattr(response, "usage_metadata", None)
            p_tokens = getattr(usage, "prompt_token_count", len(full_prompt) // 4) or (len(full_prompt) // 4)
            c_tokens = getattr(usage, "candidates_token_count", len(text) // 4) or (len(text) // 4)
            return text.strip(), p_tokens, c_tokens
        except Exception as e:
            if isinstance(e, ModelInvocationException):
                raise e
            raise ModelInvocationException(
                message=f"Lỗi khi gọi Google Gemini API ({model_code}): {str(e)}"
            )
