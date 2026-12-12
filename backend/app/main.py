"""FastAPI application entry point for ShopEasy RAG Customer Support Chatbot."""

from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.models.schemas import HealthResponse
from app.routes.chat import router as chat_router
from app.routes.documents import router as documents_router
from app.services.embedding_service import embedding_service
from app.services.ingestion_service import load_sample_policies_if_empty
from app.services.llm_service import llm_service
from app.services.vector_store import vector_store
from app.utils.config import logger, settings


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings.ensure_directories()
    logger.info("Starting %s v%s...", settings.app_name, settings.app_version)
    embedding_service.load_model()
    if settings.auto_load_sample_policies:
        load_sample_policies_if_empty()
    yield
    logger.info("Shutting down %s.", settings.app_name)


app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description=(
        "Retrieval-Augmented Generation (RAG) API for ShopEasy customer support. "
        "Answers strictly from uploaded company policy documents."
    ),
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(documents_router)
app.include_router(chat_router)


@app.get("/api/health", response_model=HealthResponse, tags=["Health"])
async def health_check() -> HealthResponse:
    """Return backend, embedding model, FAISS store, and LLM status."""
    provider, model_name, configured = llm_service.resolve_active_mode()
    return HealthResponse(
        status="healthy" if embedding_service.is_loaded else "degraded",
        embedding_model=embedding_service.model_name,
        embedding_model_loaded=embedding_service.is_loaded,
        vector_store_chunks=vector_store.total_chunks(),
        indexed_documents=vector_store.total_documents(),
        llm_provider=provider,
        llm_model=model_name,
        llm_configured=configured,
        similarity_threshold=settings.similarity_threshold,
    )
