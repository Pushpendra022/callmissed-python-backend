from pydantic import BaseModel, Field, field_validator
from typing import List, Literal

class ChatMessage(BaseModel):
    role: Literal["system", "user", "assistant"] = Field(..., description="Role of the message author")
    content: str = Field(..., description="Content of the message")

    @field_validator("content")
    @classmethod
    def validate_content(cls, v: str) -> str:
        if not v or v.strip() == "":
            raise ValueError("Message content cannot be empty or whitespace.")
        return v

class ChatRequest(BaseModel):
    message: str = Field(..., description="The current user message")
    history: List[ChatMessage] = Field(default=[], description="Previous conversation history")
    stream: bool = Field(default=True, description="Enable Server-Sent Events (SSE) streaming")

    @field_validator("message")
    @classmethod
    def validate_message(cls, v: str) -> str:
        if not v or v.strip() == "":
            raise ValueError("The user message cannot be empty or whitespace.")
        return v

class ChatResponse(BaseModel):
    response: str = Field(..., description="The full response text from the assistant")
