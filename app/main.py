import hashlib
import hmac
import time
from typing import Optional

from fastapi import Depends, FastAPI, HTTPException, Request, Response
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from . import db
from .brain import ModelUnavailable, generate_reply
from .config import APP_PASSWORD, COOKIE_SECURE, MAX_MESSAGE_LENGTH, SECRET_KEY, SESSION_SECONDS, STATIC_DIR

app = FastAPI(title="C.C. Companion", version="0.1.0")
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


class LoginBody(BaseModel):
    password: str = Field(min_length=1, max_length=256)


class ChatBody(BaseModel):
    message: str = Field(min_length=1, max_length=MAX_MESSAGE_LENGTH)


def make_session() -> str:
    expires = str(int(time.time()) + SESSION_SECONDS)
    signature = hmac.new(SECRET_KEY.encode(), expires.encode(), hashlib.sha256).hexdigest()
    return expires + "." + signature


def valid_session(value: Optional[str]) -> bool:
    if not value or "." not in value or not SECRET_KEY:
        return False
    expires, signature = value.split(".", 1)
    if not expires.isdigit() or int(expires) < int(time.time()):
        return False
    expected = hmac.new(SECRET_KEY.encode(), expires.encode(), hashlib.sha256).hexdigest()
    return hmac.compare_digest(signature, expected)


def require_auth(request: Request) -> None:
    if not valid_session(request.cookies.get("cc_session")):
        raise HTTPException(status_code=401, detail="Нужен вход в приложение.")


@app.on_event("startup")
def startup() -> None:
    if not APP_PASSWORD or not SECRET_KEY:
        raise RuntimeError("Не заданы APP_PASSWORD и SECRET_KEY в .env")
    db.init_db()


@app.get("/")
def index() -> FileResponse:
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/api/health")
def health() -> dict:
    return {"ok": True, "service": "cc-companion"}


@app.get("/api/status")
def status(request: Request) -> dict:
    return {"authenticated": valid_session(request.cookies.get("cc_session"))}


@app.post("/api/login")
def login(body: LoginBody, response: Response) -> dict:
    if not hmac.compare_digest(body.password, APP_PASSWORD):
        raise HTTPException(status_code=401, detail="Неверный пароль.")
    response.set_cookie(
        key="cc_session", value=make_session(), httponly=True, secure=COOKIE_SECURE,
        samesite="strict", max_age=SESSION_SECONDS, path="/"
    )
    return {"ok": True}


@app.post("/api/logout", dependencies=[Depends(require_auth)])
def logout(response: Response) -> dict:
    response.delete_cookie("cc_session", path="/")
    return {"ok": True}


@app.get("/api/history", dependencies=[Depends(require_auth)])
def history() -> dict:
    return {"messages": db.get_history(limit=100)}


@app.get("/api/memories", dependencies=[Depends(require_auth)])
def memories() -> dict:
    return {"memories": db.get_memories(limit=100)}


@app.delete("/api/memories/{memory_id}", dependencies=[Depends(require_auth)])
def remove_memory(memory_id: int) -> dict:
    if not db.delete_memory(memory_id):
        raise HTTPException(status_code=404, detail="Запись не найдена.")
    return {"ok": True}


@app.post("/api/chat", dependencies=[Depends(require_auth)])
async def chat(body: ChatBody) -> dict:
    message = body.message.strip()
    if not message:
        raise HTTPException(status_code=400, detail="Сообщение пустое.")
    db.save_message("user", message)

    lowered = message.lower()
    prefixes = ("запомни:", "запомни ", "сохрани в память:", "не забывай:")
    if lowered.startswith(prefixes):
        memory = message.split(":", 1)[1] if ":" in message else message[len("запомни "):]
        if not memory.strip():
            answer = "Что именно мне запомнить?"
        elif db.add_memory(memory):
            answer = "Хорошо. Сохранила это в памяти. Можешь посмотреть или удалить запись во вкладке «Память»."
        else:
            answer = "Это уже есть в моей памяти."
        db.save_message("assistant", answer)
        return {"reply": answer}

    try:
        answer = await generate_reply()
    except ModelUnavailable as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    db.save_message("assistant", answer)
    return {"reply": answer}
