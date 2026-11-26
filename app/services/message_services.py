from sqlalchemy import select, func, update, case
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.message import Message
from app.models.conversation import Conversation
from app.schemas.message import MessageCreate, MessageUpdate


def _get_message_direction(sender_type: str) -> int:
    """agent/bot = tin gửi đi (1), customer = tin đến (2)."""
    return 1 if sender_type in {"agent", "bot"} else 2


async def _sync_message_directions(db: AsyncSession) -> None:
    """Đồng bộ message_direction của các message đã tồn tại theo sender_type."""
    await db.execute(
        update(Message)
        .where(Message.sender_type.in_(["agent", "bot"]))
        .values(message_direction=1)
    )
    await db.execute(
        update(Message)
        .where(Message.sender_type == "customer")
        .values(message_direction=2)
    )
    await db.commit()

async def get_message(db: AsyncSession, message_id: int) -> Message | None:
    result = await db.execute(select(Message).where(Message.id == message_id))
    return result.scalar_one_or_none()


async def update_message(
    db: AsyncSession, message_id: int, data: MessageUpdate
) -> Message | None:
    msg = await get_message(db, message_id)
    if not msg:
        return None

    update_data = data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(msg, field, value)

    await db.commit()
    await db.refresh(msg)
    return msg


async def delete_message(db: AsyncSession, message_id: int) -> bool:
    msg = await get_message(db, message_id)
    if not msg:
        return False
    await db.delete(msg)
    await db.commit()
    return True

async def get_message_by_external_id(
    db: AsyncSession, conversation_id: int, external_message_id: str
) -> Message | None:
    result = await db.execute(
        select(Message).where(
            Message.conversation_id == conversation_id,
            Message.external_message_id == external_message_id,
        )
    )
    return result.scalar_one_or_none()


async def upsert_message(db: AsyncSession, data: MessageCreate) -> Message:
    """
    Nếu external_message_id đã tồn tại trong cùng conversation -> update content/status.
    Nếu chưa -> tạo mới. Nếu external_message_id là None -> luôn tạo mới.
    """
    existing = None
    if data.external_message_id:
        existing = await get_message_by_external_id(
            db, data.conversation_id, data.external_message_id
        )

    if existing:
        existing.content = data.content
        existing.status = data.status
        existing.username = data.username
        existing.message_direction = _get_message_direction(data.sender_type)
        await db.commit()
        await db.refresh(existing)
        return existing

    msg = Message(
        conversation_id=data.conversation_id,
        external_message_id=data.external_message_id,
        sender_type=data.sender_type,
        sender_id=data.sender_id,
        username=data.username,
        message_direction=_get_message_direction(data.sender_type),
        message_type=data.message_type,
        content=data.content,
        status=data.status,
    )
    db.add(msg)
    await db.commit()
    await db.refresh(msg)
    return msg


async def list_messages(
    db: AsyncSession,
    conversation_id: int,
    limit: int = 100,
    offset: int = 0,
    sender_type: str | None = None,
) -> tuple[int, list[Message]]:
    """
    Trả về (total, messages) — messages sắp xếp mới nhất trước (DESC).
    Caller cần tự đảo ngược nếu muốn thứ tự cũ -> mới (ví dụ khi build prompt cho LLM).
    """
    filters = [Message.conversation_id == conversation_id]
    if sender_type is not None:
        filters.append(Message.sender_type == sender_type)

    await _sync_message_directions(db)

    count_result = await db.execute(
        select(func.count()).select_from(Message).where(*filters)
    )
    total = count_result.scalar_one()

    result = await db.execute(
        select(Message)
        .where(*filters)
        .order_by(Message.created_at.desc(), Message.id.desc())
        .limit(limit)
        .offset(offset)
    )
    items = result.scalars().all()
    return total, items


async def list_unanswered_conversations(
    db: AsyncSession, limit: int = 100
) -> list[Conversation]:
    """List active conversations whose latest message is from a customer."""
    latest_messages = (
        select(
            Message.conversation_id,
            Message.sender_type,
            func.row_number()
            .over(
                partition_by=Message.conversation_id,
                order_by=(Message.created_at.desc(), Message.id.desc()),
            )
            .label("row_num"),
        )
        .subquery()
    )

    result = await db.execute(
        select(Conversation)
        .join(
            latest_messages,
            latest_messages.c.conversation_id == Conversation.id,
        )
        .where(
            Conversation.status == 1,
            latest_messages.c.row_num == 1,
            latest_messages.c.sender_type == "customer",
        )
        .order_by(Conversation.updated_at.desc(), Conversation.id.desc())
        .limit(limit)
    )
    return list(result.scalars().all())
