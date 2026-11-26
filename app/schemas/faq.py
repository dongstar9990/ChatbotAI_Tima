from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class FAQInput(BaseModel):
    question: str = Field(..., min_length=1, max_length=2000)
    answer: str = Field(..., min_length=1)


class FAQUpdate(BaseModel):
    question: str | None = Field(None, min_length=1, max_length=2000)
    answer: str | None = Field(None, min_length=1)
    is_active: bool | None = None


class FAQRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    question: str
    answer: str
    is_active: bool
    created_at: datetime | None = None
    updated_at: datetime | None = None


class FAQBulkCreateResponse(BaseModel):
    items: list[FAQRead]
