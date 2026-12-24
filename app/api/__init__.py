from fastapi import APIRouter, Depends

from app.api import conversation, message , chatbot ,channel_accounts, faq
from app.core.security import require_api_bearer_token

api_router = APIRouter(dependencies=[Depends(require_api_bearer_token)])

api_router.include_router(conversation.router)

api_router.include_router(message.router)

api_router.include_router(chatbot.router)

api_router.include_router(channel_accounts.router)

api_router.include_router(faq.router)
