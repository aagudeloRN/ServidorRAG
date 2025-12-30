from ..core.limiter import limiter
from fastapi import APIRouter, HTTPException, Depends, Request
from typing import List, Optional, Any
from ..config import get_settings
from ..conversation import get_history, new_conversation_id, append_entry
from ..rag_client import run_query_with_decomposition, run_query_with_decomposition_stream
from ..schemas import QueryRequest, QueryResponse
from ..auth.dependencies import get_optional_user
import json
from sse_starlette.sse import EventSourceResponse
from fastapi.responses import StreamingResponse
from services.common.reference_utils import build_references

router = APIRouter(tags=["Query"])
settings = get_settings()

@router.post("/query", response_model=QueryResponse)
@limiter.limit("10/minute")
async def query_rag(request: Request, payload: QueryRequest, current_user: dict = Depends(get_optional_user)):
    conversation_id = payload.conversation_id or new_conversation_id()
    history = get_history(conversation_id)

    # Use decomposition if enabled
    result = await run_query_with_decomposition(
        question=payload.question,
        conversation_id=conversation_id,
        mode=payload.mode,
        chunk_top_k=payload.chunk_top_k,
        enable_rerank=payload.enable_rerank,
        enable_decomposition=payload.enable_decomposition,
    )
    
    answer_text = result["answer"]
    references = build_references(payload.question, history)

    append_entry(conversation_id, payload.question, answer_text)
    updated_history = get_history(conversation_id)

    # Return response
    return QueryResponse(
        answer=result["answer"], # Changed 'answer' to 'result["answer"]'
        conversation_id=conversation_id,
        references=references,
        usage=result.get("usage"), # Changed 'usage' to 'result.get("usage")'
        history=updated_history, # Changed 'history' to 'updated_history'
        sub_queries_used=result.get("sub_queries_used"),
    )


@router.post("/query/stream")
async def query_rag_stream(
    payload: QueryRequest,
    current_user: dict = Depends(get_optional_user)
):
    """
    Streaming endpoint que envía eventos de progreso en tiempo real via SSE.
    """

    async def event_generator():
        conversation_id = payload.conversation_id or new_conversation_id()
        history = get_history(conversation_id)
        
        # Helper for SSE format
        def sse_event(event_type: str, data: Any):
            return f"data: {json.dumps({'type': event_type, 'data': data})}\n\n"

        try:
            async for event in run_query_with_decomposition_stream(
                question=payload.question,
                conversation_id=conversation_id,
                mode=payload.mode,
                chunk_top_k=payload.chunk_top_k,
                enable_rerank=payload.enable_rerank,
                enable_decomposition=payload.enable_decomposition
            ):
                # Pass through events from generator
                yield f"data: {json.dumps(event)}\n\n"
                
                # If done, we need to save history and build references
                if event["type"] == "done":
                    final_data = event["data"]
                    
                    # Build references
                    references = build_references(payload.question, history)
                    final_data["references"] = references
                    
                    # Save to history
                    append_entry(
                        conversation_id, 
                        payload.question, 
                        final_data["answer"]
                    )
                    
                    # Re-yield done event with references included
                    yield f"data: {json.dumps(event)}\n\n"

        except Exception as e:
            yield sse_event("error", str(e))

    return StreamingResponse(event_generator(), media_type="text/event-stream")
