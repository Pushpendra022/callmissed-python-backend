import base64
import os
import uuid
import logging
from openai import AsyncOpenAI, APIError, AuthenticationError, RateLimitError, BadRequestError
from app.config import get_settings
from app.utils.errors import CallMissedException

logger = logging.getLogger("callmissed-wrapper")

class CallMissedService:
    def __init__(self):
        settings = get_settings()
        self.api_key = settings.callmissed_api_key
        self.base_url = settings.callmissed_base_url
        self.client = AsyncOpenAI(
            api_key=self.api_key,
            base_url=self.base_url
        )
        
    def _map_openai_error(self, exc: Exception) -> CallMissedException:
        """
        Maps OpenAI exceptions to standardized CallMissedExceptions.
        Ensures internal API keys or detailed stack traces aren't leaked.
        """
        msg = str(exc).lower()
        if isinstance(exc, AuthenticationError):
            return CallMissedException(
                status_code=403,
                code="invalid_api_key",
                message="Forbidden: The provided CallMissed API key is invalid or has expired."
            )
        elif isinstance(exc, RateLimitError):
            return CallMissedException(
                status_code=429,
                code="rate_limit_exceeded",
                message="Too Many Requests: Upstream CallMissed API rate limits exceeded."
            )
        elif isinstance(exc, BadRequestError):
            if "image" in msg or "format" in msg or "unsupported_image_input" in msg:
                return CallMissedException(
                    status_code=400,
                    code="unsupported_image_input",
                    message="Bad Request: The uploaded image format is invalid or unsupported."
                )
            elif "balance" in msg or "funds" in msg or "credit" in msg or "402" in msg:
                return CallMissedException(
                    status_code=402,
                    code="insufficient_funds",
                    message="Payment Required: CallMissed API balance is insufficient to complete the request."
                )
            return CallMissedException(
                status_code=400,
                code="bad_request",
                message=f"Bad Request: {str(exc)}"
            )
        elif isinstance(exc, APIError):
            status = getattr(exc, "status_code", 502)
            if status == 402:
                return CallMissedException(
                    status_code=402,
                    code="insufficient_funds",
                    message="Payment Required: CallMissed API balance is insufficient to complete the request."
                )
            elif status == 403:
                return CallMissedException(
                    status_code=403,
                    code="invalid_api_key",
                    message="Forbidden: The provided CallMissed API key is invalid or has expired."
                )
            elif status == 429:
                return CallMissedException(
                    status_code=429,
                    code="rate_limit_exceeded",
                    message="Too Many Requests: Upstream CallMissed API rate limits exceeded."
                )
            return CallMissedException(
                status_code=status if status else 502,
                code="upstream_api_error",
                message="Bad Gateway: The upstream AI provider returned an error."
            )
        else:
            # Fallback for generic connections or system errors
            return CallMissedException(
                status_code=500,
                code="internal_server_error",
                message="An unexpected error occurred while communicating with CallMissed."
            )

    async def chat_completion(self, message: str, history: list, stream: bool = True):
        """
        Creates a chat completion using model: kimi-k2.7-code.
        Yields content chunks if streaming, else yields the entire message.
        """
        formatted_messages = []
        for h in history:
            formatted_messages.append({"role": h.role, "content": h.content})
        formatted_messages.append({"role": "user", "content": message})
        
        try:
            if stream:
                response = await self.client.chat.completions.create(
                    model="kimi-k2.7-code",
                    messages=formatted_messages,
                    stream=True
                )
                async for chunk in response:
                    if chunk.choices and chunk.choices[0].delta.content:
                        yield chunk.choices[0].delta.content
            else:
                response = await self.client.chat.completions.create(
                    model="kimi-k2.7-code",
                    messages=formatted_messages,
                    stream=False
                )
                yield response.choices[0].message.content
        except Exception as e:
            logger.error(f"Upstream chat completion error: {str(e)}")
            raise self._map_openai_error(e)

    async def generate_image(self, prompt: str, response_format: str = "url") -> dict:
        """
        Generates an image using model: flux-2-klein-9b.
        If format is 'url', it saves the generated base64 image locally and returns the path.
        """
        try:
            # Always request b64_json from upstream to handle local saving cleanly
            response = await self.client.images.generate(
                model="flux-2-klein-9b",
                prompt=prompt,
                response_format="b64_json"
            )
            
            img_item = response.data[0]
            b64_data = img_item.b64_json
            
            if response_format == "b64_json":
                return {"b64_json": f"data:image/png;base64,{b64_data}"}
            else:
                # Save base64 image locally to allow serving it as static file
                filename = f"{uuid.uuid4()}.png"
                media_dir = "static/media"
                os.makedirs(media_dir, exist_ok=True)
                filepath = os.path.join(media_dir, filename)
                
                image_bytes = base64.b64decode(b64_data)
                with open(filepath, "wb") as f:
                    f.write(image_bytes)
                
                return {"url": f"/static/media/{filename}"}
                
        except Exception as e:
            logger.error(f"Upstream image generation error: {str(e)}")
            raise self._map_openai_error(e)

    async def vision_completion(self, image_base64: str, question: str) -> str:
        """
        Processes image contents with a question using model: kimi-k2.7-code.
        Accepts raw base64 data (with or without data URI prefix).
        """
        # Ensure it has the proper data URI schema
        if not image_base64.startswith("data:image/"):
            # Check if it starts with standard formats or default to png
            image_base64 = f"data:image/png;base64,{image_base64}"
            
        try:
            response = await self.client.chat.completions.create(
                model="kimi-k2.7-code",
                messages=[
                    {
                        "role": "user",
                        "content": [
                            {"type": "text", "text": question},
                            {
                                "type": "image_url",
                                "image_url": {
                                    "url": image_base64
                                }
                            }
                        ]
                    }
                ],
                stream=False
            )
            return response.choices[0].message.content
        except Exception as e:
            logger.error(f"Upstream vision completion error: {str(e)}")
            raise self._map_openai_error(e)

# Singleton dependency getter
_service_instance = None

def get_callmissed_service() -> CallMissedService:
    global _service_instance
    if _service_instance is None:
        _service_instance = CallMissedService()
    return _service_instance
