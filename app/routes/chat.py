import json
from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from app.schemas.chat import ChatRequest, ChatResponse
from app.services.callmissed import CallMissedService, get_callmissed_service

router = APIRouter(prefix="/chat", tags=["chat"])

@router.post("", response_model=None)
async def chat_endpoint(
    request: ChatRequest,
    service: CallMissedService = Depends(get_callmissed_service)
):
    """
    POST /chat endpoint.
    Accepts current user message and conversation history.
    Uses 'kimi-k2.7-code' model and streams responses via Server-Sent Events (SSE).
    """
    if request.stream:
        async def event_generator():
            try:
                # Get the completion result; it may be an async iterator or a coroutine returning one
                completion = service.chat_completion(
                    message=request.message,
                    history=request.history,
                    stream=True
                )
                # If the result is awaitable (coroutine), await it to obtain the async iterator
                if hasattr(completion, "__await__"):
                    completion = await completion
                async for chunk in completion:
                    # Format as standard Server-Sent Events (SSE) payload
                    yield f"data: {json.dumps({'content': chunk})}\n\n"

            except Exception as e:
                # If an error happens midway through streaming, yield error SSE frame
                error_msg = getattr(e, "message", str(e))
                error_code = getattr(e, "code", "streaming_error")
                yield f"data: {json.dumps({'error': {'code': error_code, 'message': error_msg}})}\n\n"
                
        return StreamingResponse(event_generator(), media_type="text/event-stream")
    else:
        # Obtain the completion result, which may be a coroutine returning a string or an async iterator
        completion = service.chat_completion(
            message=request.message,
            history=request.history,
            stream=False
        )
        # Await if it's awaitable
        if hasattr(completion, "__await__"):
            completion = await completion
        # If it's an async iterator, collect all chunks
        if hasattr(completion, "__aiter__"):
            parts = []
            async for chunk in completion:
                parts.append(chunk)
            response_content = "".join(parts)
        else:
            response_content = completion
        return ChatResponse(response=response_content)
