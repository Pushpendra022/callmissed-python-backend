from fastapi import APIRouter, Depends
from app.schemas.image import ImageRequest, ImageResponse
from app.services.callmissed import CallMissedService, get_callmissed_service

router = APIRouter(prefix="/image", tags=["image"])

@router.post("", response_model=ImageResponse)
async def image_endpoint(
    request: ImageRequest,
    service: CallMissedService = Depends(get_callmissed_service)
):
    """
    POST /image endpoint.
    Generates an image from a text prompt using the 'flux-2-klein-9b' model.
    Returns the image either as a base64 encoded string or a local URL route.
    """
    result = await service.generate_image(
        prompt=request.prompt,
        response_format=request.response_format
    )
    return ImageResponse(
        url=result.get("url"),
        b64_json=result.get("b64_json")
    )
