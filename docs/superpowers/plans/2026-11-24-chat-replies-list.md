# Chat Replies List Implementation Plan

**Goal:** Return one to four contextual reply sentences as a list, with the first answering the customer and later sentences adding relevant detail or a natural prompt to continue.

**Architecture:** Ask the existing OpenAI chat completion for a JSON object containing a `replies` array. Store/send a numbered text rendering as the single customer message, while `/api/v1/chat` returns `conversation_id` and the structured `replies` array without a `reply` field.

**Constraints:** Preserve loan eligibility, safety, and information-collection rules; only one follow-up question per turn; retain the existing single-message transport behavior. Do not run tests unless requested.

**Files:** Modify `app/services/chatbot_services.py` and `app/schemas/chatbot.py`; `app/api/chatbot.py` consumes the new list result; update OpenAPI through the response schema.
