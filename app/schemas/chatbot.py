from pydantic import BaseModel, Field
from typing import Literal, Optional


class ChatMessageRequest(BaseModel):
    conversation_id: Optional[int] = None
    external_conversation_id: Optional[str] = Field(None, max_length=255)
    channel_account_id: Optional[int] = None
    external_message_id: Optional[str] = Field(None, max_length=255)
    sender_id: str
    content: str = ""
    image_url: Optional[str] = Field(None, max_length=8192)
    image_base64: Optional[str] = Field(None, max_length=20_000_000)
    image_mime_type: Literal["image/jpeg", "image/png", "image/webp", "image/gif"] = "image/jpeg"


class ChatMessageResponse(BaseModel):
    conversation_id: int
    replies: list[str]
    # messages: list[dict]


class UnansweredReplyError(BaseModel):
    conversation_id: int
    reason: str


class UnansweredReplyResponse(BaseModel):
    scanned: int
    replied: int
    skipped: int
    failed: int
    errors: list[UnansweredReplyError] = Field(default_factory=list)
