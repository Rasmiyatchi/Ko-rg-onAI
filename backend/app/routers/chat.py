"""AI Agronom chat (kept by owner decision 2026-12-01: unrestricted, not part of TZ MVP-1 modules).

Runs through the backend so the Gemini key never reaches the browser. Provider errors are mapped
to codes — raw provider messages are never returned.
"""

from __future__ import annotations

import logging
from typing import Literal

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from app.config import get_settings
from app.deps import api_error, enforce_rate, get_current_user
from app.engines.gemini import make_client
from app.engines.keypool import KeyPool, NoKeyAvailable
from app.models import User
from app.services import runtime_settings as rs

router = APIRouter(prefix="/api", tags=["chat"])
log = logging.getLogger("korgon.chat")

SYSTEM_INSTRUCTION = (
    "Siz Ko'rg'on AI platformasining tajribali agronomi va o'simlikshunos olimisiz. "
    "Fermerlarga qisqa, aniq va foydali maslahatlar bering. Foydalanuvchi qaysi tilda yozsa, "
    "o'sha tilda javob bering (o'zbek lotin, o'zbek kirill yoki rus)."
)


class ChatTurn(BaseModel):
    role: Literal["user", "model"]
    text: str = Field(max_length=4000)


class ChatIn(BaseModel):
    message: str = Field(min_length=1, max_length=4000)
    history: list[ChatTurn] = Field(default_factory=list, max_length=40)


@router.post("/chat")
def chat(body: ChatIn, user: User = Depends(get_current_user)):
    s = get_settings()
    if not rs.get("chat_enabled"):
        raise api_error(404, "chat_disabled")
    enforce_rate(f"chat:{user.id}", rs.get("rate_chat_per_min"), 60)
    pool = KeyPool()
    if s.diagnosis_engine == "mock" and not len(pool):
        return {"text": "MOCK: Gemini kaliti sozlanmagan. Bu sinov javobi.", "mock": True}
    if not (len(pool) and s.effective_chat_model):
        raise api_error(503, "chat_unavailable")

    from google.genai import errors, types

    history = [types.Content(role=t.role, parts=[types.Part.from_text(text=t.text)]) for t in body.history[-40:]]

    def ask(key: str) -> str:
        session = make_client(key, 60).chats.create(
            model=s.effective_chat_model,
            config=types.GenerateContentConfig(system_instruction=SYSTEM_INSTRUCTION),
            history=history,
        )
        return session.send_message(body.message).text or ""

    try:
        return {"text": pool.run(ask)}  # same key failover as the diagnosis engine
    except NoKeyAvailable:
        raise api_error(503, "busy") from None
    except errors.APIError as exc:
        log.warning("chat provider error %s", exc.code)
        raise api_error(502, "chat_failed") from None
    except Exception:  # noqa: BLE001
        log.exception("chat failed")
        raise api_error(502, "chat_failed") from None
