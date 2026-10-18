from contextlib import asynccontextmanager
from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, RedirectResponse

from app.core.config import settings
from app.core.exceptions import AppException
from app.schemas.common import APIResponse, ErrorInfo
from app.api.v1.router import api_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Quản lý vòng đời khởi động của ứng dụng (tự động tạo bảng DB nếu chưa có)."""
    try:
        from app.models.base import Base
        from app.core.database import engine
        Base.metadata.create_all(bind=engine)
        print(">>> Database tables initialized successfully.")
    except Exception as e:
        print(f">>> Warning: Could not auto-initialize DB tables at startup: {e}")
    yield


app = FastAPI(
    title=settings.PROJECT_NAME,
    lifespan=lifespan,
    openapi_url="/openapi.json",
    docs_url="/docs",
    redoc_url="/redoc",
)

# CORS Middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(AppException)
async def app_exception_handler(request: Request, exc: AppException):
    """Bắt và chuyển đổi các business exception thành định dạng APIResponse chuẩn."""
    return JSONResponse(
        status_code=exc.status_code,
        content=APIResponse[None](
            success=False,
            data=None,
            message=None,
            error=ErrorInfo(
                code=exc.code,
                message=exc.message,
                details=exc.details,
            ),
        ).model_dump(mode="json", exclude_none=True),
    )


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    """Chuẩn hóa lỗi validation mặc định của FastAPI/Pydantic theo cấu trúc APIResponse."""
    return JSONResponse(
        status_code=status.HTTP_400_BAD_REQUEST,
        content=APIResponse[None](
            success=False,
            data=None,
            message=None,
            error=ErrorInfo(
                code="VALIDATION_ERROR",
                message="Dữ liệu đầu vào không hợp lệ",
                details=exc.errors(),
            ),
        ).model_dump(mode="json", exclude_none=True),
    )


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """Chặn mọi lỗi 500 không lường trước để luôn trả về đúng chuẩn JSON APIResponse."""
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content=APIResponse[None](
            success=False,
            data=None,
            message=None,
            error=ErrorInfo(
                code="INTERNAL_SERVER_ERROR",
                message="Lỗi máy chủ chưa được kiểm soát",
                details=[str(exc)] if settings.DEBUG else [],
            ),
        ).model_dump(mode="json", exclude_none=True),
    )


# Gắn toàn bộ 8 Router Modules qua prefix /api/v1
app.include_router(api_router, prefix=settings.API_V1_PREFIX)


@app.get(f"{settings.API_V1_PREFIX}/docs", include_in_schema=False)
def redirect_api_docs():
    return RedirectResponse(url="/docs")


@app.get("/")
def health_check():
    return {
        "status": "online",
        "project": settings.PROJECT_NAME,
        "docs": "/docs",
    }
