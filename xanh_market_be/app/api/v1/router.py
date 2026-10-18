from fastapi import APIRouter

from app.api.v1.farms import router as farms_router
from app.api.v1.products import router as products_router
from app.api.v1.evidences import router as evidences_router
from app.api.v1.ai_models import router as ai_models_router
from app.api.v1.prompt_templates import router as prompt_templates_router
from app.api.v1.generation_runs import router as generation_runs_router
from app.api.v1.revisions_publish import router as revisions_publish_router
from app.api.v1.analytics import router as analytics_router

api_router = APIRouter()

# Đăng ký 8 sub-routers tương ứng với 8 modules trong API_SPECIFICATION.md
api_router.include_router(farms_router)
api_router.include_router(products_router)
api_router.include_router(evidences_router)
api_router.include_router(ai_models_router)
api_router.include_router(prompt_templates_router)
api_router.include_router(generation_runs_router)
api_router.include_router(revisions_publish_router)
api_router.include_router(analytics_router)
