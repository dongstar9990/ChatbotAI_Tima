import secrets
from typing import Annotated

from fastapi import APIRouter, Body, Depends, Header, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import FAQ_ADMIN_API_KEY
from app.core.db import get_db
from app.schemas.faq import (
    FAQBulkCreateResponse,
    FAQInput,
    FAQRead,
    FAQUpdate,
)
from app.services.faq_services import (
    bulk_create_faqs,
    delete_faq,
    get_faq,
    list_faqs,
    update_faq,
)

router = APIRouter(prefix="/faqs", tags=["faqs"])


def require_faq_admin(
    api_key: str | None = Header(None, alias="X-FAQ-Admin-Key"),
) -> None:
    if not FAQ_ADMIN_API_KEY:
        raise HTTPException(
            status_code=503, detail="FAQ_ADMIN_API_KEY chưa được cấu hình"
        )
    if not api_key or not secrets.compare_digest(api_key, FAQ_ADMIN_API_KEY):
        raise HTTPException(status_code=401, detail="FAQ admin key không hợp lệ")


@router.post("/bulk", response_model=FAQBulkCreateResponse, status_code=201)
async def create_faqs(
    data: Annotated[list[FAQInput], Body(min_length=1, max_length=100)],
    db: AsyncSession = Depends(get_db),
    _: None = Depends(require_faq_admin),
):
    try:
        items = await bulk_create_faqs(db, data)
    except Exception as exc:
        await db.rollback()
        raise HTTPException(status_code=500, detail="Không thể lưu danh sách FAQ") from exc
    return FAQBulkCreateResponse(items=items)


@router.get("/", response_model=list[FAQRead])
async def get_faqs(
    limit: int = Query(100, ge=1, le=500),
    offset: int = Query(0, ge=0),
    db: AsyncSession = Depends(get_db),
):
    return await list_faqs(db, limit=limit, offset=offset)


@router.get("/{faq_id}", response_model=FAQRead)
async def get_faq_by_id(faq_id: int, db: AsyncSession = Depends(get_db)):
    faq = await get_faq(db, faq_id)
    if faq is None:
        raise HTTPException(status_code=404, detail="FAQ not found")
    return faq


@router.patch("/{faq_id}", response_model=FAQRead)
async def patch_faq(
    faq_id: int,
    data: FAQUpdate,
    db: AsyncSession = Depends(get_db),
    _: None = Depends(require_faq_admin),
):
    faq = await update_faq(db, faq_id, data)
    if faq is None:
        raise HTTPException(status_code=404, detail="FAQ not found")
    return faq


@router.delete("/{faq_id}", status_code=status.HTTP_204_NO_CONTENT)
async def remove_faq(
    faq_id: int,
    db: AsyncSession = Depends(get_db),
    _: None = Depends(require_faq_admin),
):
    if not await delete_faq(db, faq_id):
        raise HTTPException(status_code=404, detail="FAQ not found")
