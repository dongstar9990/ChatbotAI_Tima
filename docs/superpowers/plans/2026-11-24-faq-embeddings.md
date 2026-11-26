# FAQ Embeddings Implementation Plan

> **For agentic workers:** Use `superpowers:executing-plans` to implement this plan task-by-task.

**Goal:** Add a bulk-managed FAQ store whose question embeddings retrieve answer context for the existing chatbot prompt.

**Architecture:** Store FAQ questions, answers, and OpenAI question embeddings in PostgreSQL. Bulk create and item management APIs maintain the records and embeddings. Chat requests embed the current question, rank stored questions by cosine similarity, and pass the best answer as context to the existing system prompt; when nothing passes a minimum similarity threshold, preserve the current prompt behavior.

**Tech Stack:** FastAPI, Pydantic v2, SQLAlchemy async, PostgreSQL, existing OpenAI async client.

**Spec:** Approved in conversation on 2026-11-24.

## Global Constraints

- FAQ creation accepts a JSON array in one request; do not require one request per FAQ or expose a single-item create route.
- Embeddings are generated from the question text.
- Retrieved answers become context in the existing overall prompt; OpenAI writes the natural response.
- No FAQ match means the existing chatbot behavior continues.
- FAQ create, update, and delete routes require `X-FAQ-Admin-Key` matching `FAQ_ADMIN_API_KEY`.
- Preserve the existing chatbot prompt and conversation flow.

## Review Focus

- Empty and duplicate items in a bulk request must not leave partial, confusing records.
- FAQ edits must regenerate the question embedding when the question changes.
- Irrelevant FAQ answers must not be injected when similarity is below the chosen threshold.
- OpenAI embedding errors must not break ordinary chat; fall back to the existing generation flow.
- Large FAQ collections may make in-process cosine ranking slow; keep the initial solution appropriate for a small knowledge base.

## Files

- Create `app/models/faq.py` for FAQ persistence.
- Create `app/schemas/faq.py` for bulk and item request/response schemas.
- Create `app/services/faq_services.py` for CRUD, embedding generation, and cosine ranking.
- Create `app/api/faq.py` for bulk creation and item management routes.
- Modify `app/api/__init__.py` to register the FAQ router.
- Modify `app/services/chatbot_services.py` to retrieve FAQ context and incorporate it into the existing prompt.
- Create `migrations/004_create_faq.sql` for the table.

## Tasks

1. Add the FAQ table and SQL migration; store embeddings as JSON-compatible numeric arrays to avoid requiring a new PostgreSQL extension.
2. Add schemas and service functions. Bulk creation accepts a list, generates question embeddings, and persists all items; item update regenerates embeddings if the question changes.
3. Add endpoints for bulk creation, listing, retrieving, updating, and deleting FAQs.
4. Add semantic retrieval to both the synchronous chat path and unanswered-conversation path. Inject only a sufficiently similar FAQ answer into the current system prompt, while leaving existing prompt rules and fallback generation intact.
5. Review the diff and perform syntax/static verification without running tests unless requested.
