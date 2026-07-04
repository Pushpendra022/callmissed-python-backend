from pydantic import BaseModel, Field, field_validator
from typing import Literal, Optional

class ImageRequest(BaseModel):
    prompt: str = Field(..., description="The prompt describing the image to generate")
    response_format: Literal["url", "b64_json"] = Field(
        default="url", 
        description="Desired response format: 'url' (serves a local file path) or 'b64_json' (base64 string)"
    )

    @field_validator("prompt")
    @classmethod
    def validate_prompt(cls, v: str) -> str:
        if not v or v.strip() == "":
            raise ValueError("Prompt cannot be empty or whitespace.")
        return v

class ImageResponse(BaseModel):
    url: Optional[str] = Field(default=None, description="Relative URL of the generated image served locally")
    b64_json: Optional[str] = Field(default=None, description="Base64 encoded data URI of the generated image")
