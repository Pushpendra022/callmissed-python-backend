from pydantic import BaseModel, Field, field_validator
from typing import Optional

class VisionJSONRequest(BaseModel):
    image: str = Field(
        ..., 
        description="Base64 encoded image string, optionally prefixed with 'data:image/...;base64,'"
    )
    question: str = Field(..., description="The query/question about the image contents")

    @field_validator("image")
    @classmethod
    def validate_image(cls, v: str) -> str:
        if not v or v.strip() == "":
            raise ValueError("Image data cannot be empty.")
        return v

    @field_validator("question")
    @classmethod
    def validate_question(cls, v: str) -> str:
        if not v or v.strip() == "":
            raise ValueError("Question cannot be empty or whitespace.")
        return v

class VisionResponse(BaseModel):
    answer: str = Field(..., description="The text response from the model")
