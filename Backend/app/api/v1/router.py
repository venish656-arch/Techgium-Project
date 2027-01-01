from fastapi import APIRouter
from api.v1.health import router as health_router
from api.v1.pipeline import router as pipeline_router
from api.v1.validation import router as validation_router

api_router = APIRouter()
api_router.include_router(health_router)
api_router.include_router(pipeline_router)
api_router.include_router(validation_router)
