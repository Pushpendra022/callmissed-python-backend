import base64
from fastapi import APIRouter, Request, Depends, HTTPException, UploadFile, File, Form
from fastapi.exceptions import RequestValidationError
from pydantic import ValidationError
from app.schemas.vision import VisionJSONRequest, VisionResponse
from app.utils.errors import CallMissedException
from app.services.callmissed import CallMissedService, get_callmissed_service

router = APIRouter(prefix="/vision", tags=["vision"])

@router.post("", response_model=VisionResponse)
async def vision_endpoint(
    request: Request,
    image: UploadFile = File(None),
    question: str = Form(None),
    service: CallMissedService = Depends(get_callmissed_service)
):
    """
    POST /vision endpoint.
    Accepts:
      - JSON body containing base64 encoded image ('image') and query ('question')
      - OR multipart/form-data containing an uploaded file ('image') and query ('question')
    Uses the 'kimi-k2.7-code' model to answer questions about the image.
    """
    content_type = request.headers.get("content-type", "")

    if "application/json" in content_type:
        try:
            body = await request.json()
            json_req = VisionJSONRequest(**body)
            # Ensure image base64 has data URL prefix
            image_base64 = (
                f"data:image/png;base64,{json_req.image}" if not json_req.image.startswith("data:") else json_req.image
            )
            question = json_req.question
            if not question.strip():
                raise CallMissedException(
                    status_code=400,
                    code="validation_error",
                    message="Question must not be empty."
                )
        except (ValidationError, Exception) as e:
            raise CallMissedException(
                status_code=400,
                code="validation_error",
                message=f"Invalid JSON payload: {str(e)}"
            )
    elif "multipart/form-data" in content_type:
        try:
            if not image or not question:
                raise CallMissedException(
                    status_code=400,
                    code="validation_error",
                    message="Both 'image' and 'question' are required."
                )
            # Validate uploaded file is an image
            if not image.content_type.startswith("image/"):
                raise CallMissedException(
                    status_code=400,
                    code="unsupported_image_input",
                    message="Uploaded file is not a supported image type."
                )
            image_bytes = await image.read()
            image_base64 = f"data:{image.content_type};base64,{base64.b64encode(image_bytes).decode('utf-8')}"
        except CallMissedException:
            raise
        except Exception as e:
            raise CallMissedException(
                status_code=400,
                code="validation_error",
                message=f"Invalid multipart request payload: {str(e)}"
            )
    else:
        raise CallMissedException(
            status_code=415,
            code="unsupported_media_type",
            message="Unsupported Content-Type. Must use 'application/json' or 'multipart/form-data'."
        )

    answer = await service.vision_completion(image_base64=image_base64, question=question)
    return VisionResponse(answer=answer)
