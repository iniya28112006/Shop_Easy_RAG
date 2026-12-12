"""Customer chat API endpoint."""

from __future__ import annotations

import time

from fastapi import APIRouter, HTTPException, status

from app.models.schemas import ChatRequest, ChatResponse
from app.services.llm_service import llm_service
from app.services.retrieval_service import retrieval_service
from app.utils.config import logger

router = APIRouter(prefix="/api", tags=["Chat"])


@router.post("/chat", response_model=ChatResponse)
async def chat_with_policies(payload: ChatRequest) -> ChatResponse:
    """Answer a customer question strictly from retrieved ShopEasy policy chunks."""
    question = payload.question.strip()
    if not question:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Question must not be empty.",
        )

    start_time = time.perf_counter()

    retrieval = retrieval_service.retrieve(
        query=question,
        top_k=payload.top_k,
        similarity_threshold=payload.similarity_threshold,
    )

    answer, found, llm_mode = llm_service.generate_answer(question, retrieval)
    elapsed_ms = round((time.perf_counter() - start_time) * 1000, 2)

    citations = retrieval.to_citations() if found else []
    logger.info(
        "Chat response | found=%s | sources=%d | conflict=%s | time_ms=%.2f | mode=%s",
        found,
        len(citations),
        retrieval.conflict_detected,
        elapsed_ms,
        llm_mode,
    )

    return ChatResponse(
        answer=answer,
        found=found,
        sources=citations,
        retrieval_threshold=retrieval.threshold_used,
        max_similarity_score=retrieval.max_similarity_score,
        conflict_detected=retrieval.conflict_detected,
        response_time_ms=elapsed_ms,
        llm_mode=llm_mode,
    )
