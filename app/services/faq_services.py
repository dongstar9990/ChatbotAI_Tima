import math

from openai import AsyncOpenAI
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import OPENAI_API_KEY
from app.models.faq import FAQ
from app.schemas.faq import FAQInput, FAQUpdate

EMBEDDING_MODEL = "text-embedding-3-small"
FAQ_MATCH_THRESHOLD = 0.55
client = AsyncOpenAI(api_key=OPENAI_API_KEY)


async def create_embeddings(texts: list[str]) -> list[list[float]]:
    response = await client.embeddings.create(model=EMBEDDING_MODEL, input=texts)
    return [item.embedding for item in response.data]


async def bulk_create_faqs(
    db: AsyncSession, items: list[FAQInput]
) -> list[FAQ]:
    embeddings = await create_embeddings([item.question for item in items])
    rows = [
        FAQ(question=item.question, answer=item.answer, question_embedding=embedding)
        for item, embedding in zip(items, embeddings)
    ]
    db.add_all(rows)
    await db.commit()
    for row in rows:
        await db.refresh(row)
    return rows


async def list_faqs(db: AsyncSession, limit: int = 100, offset: int = 0) -> list[FAQ]:
    result = await db.execute(
        select(FAQ).order_by(FAQ.id).limit(limit).offset(offset)
    )
    return list(result.scalars().all())


async def get_faq(db: AsyncSession, faq_id: int) -> FAQ | None:
    return await db.get(FAQ, faq_id)


async def update_faq(
    db: AsyncSession, faq_id: int, data: FAQUpdate
) -> FAQ | None:
    faq = await get_faq(db, faq_id)
    if faq is None:
        return None

    updates = data.model_dump(exclude_unset=True, exclude_none=True)
    if "question" in updates and updates["question"] != faq.question:
        updates["question_embedding"] = (await create_embeddings([updates["question"]]))[0]
    for field, value in updates.items():
        setattr(faq, field, value)
    await db.commit()
    await db.refresh(faq)
    return faq


async def delete_faq(db: AsyncSession, faq_id: int) -> bool:
    faq = await get_faq(db, faq_id)
    if faq is None:
        return False
    await db.delete(faq)
    await db.commit()
    return True


def cosine_similarity(left: list[float], right: list[float]) -> float:
    if len(left) != len(right):
        return 0.0
    denominator = math.sqrt(sum(value * value for value in left)) * math.sqrt(
        sum(value * value for value in right)
    )
    if not denominator:
        return 0.0
    return sum(a * b for a, b in zip(left, right)) / denominator


async def find_relevant_faq(db: AsyncSession, question: str) -> FAQ | None:
    result = await db.execute(select(FAQ).where(FAQ.is_active.is_(True)))
    faqs = result.scalars().all()
    if not faqs:
        return None
    query_embedding = (await create_embeddings([question]))[0]
    ranked = sorted(
        faqs,
        key=lambda faq: cosine_similarity(query_embedding, faq.question_embedding),
        reverse=True,
    )
    best = ranked[0]
    if cosine_similarity(query_embedding, best.question_embedding) < FAQ_MATCH_THRESHOLD:
        return None
    return best
