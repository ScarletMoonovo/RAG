"""API 根路由定义。"""

from fastapi import APIRouter

from app.api.routes import chat, documents, health, knowledge_bases, models

# 定义 API 根路由对象，用于统一挂载版本路由。
api_router = APIRouter()

# 逐个挂载业务路由，便于后续按模块扩展。
api_router.include_router(health.router, tags=["health"])
api_router.include_router(models.router, prefix="/models", tags=["models"])
api_router.include_router(knowledge_bases.router, prefix="/knowledge-bases", tags=["knowledge_bases"])
api_router.include_router(documents.router, prefix="/documents", tags=["documents"])
api_router.include_router(chat.router, prefix="/chat", tags=["chat"])
