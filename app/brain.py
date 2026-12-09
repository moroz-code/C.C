import httpx
from .config import OLLAMA_BASE_URL, OLLAMA_MODEL
from .db import get_history, get_memories
from .personality import SYSTEM_PERSONALITY


class ModelUnavailable(RuntimeError):
    pass


async def generate_reply() -> str:
    memories = get_memories(limit=15)
    memory_block = "\n".join(f"- {item['content']}" for item in memories)
    system = SYSTEM_PERSONALITY
    if memory_block:
        system += "\n\nПАМЯТЬ О СОБЕСЕДНИКЕ (используй только уместные факты):\n" + memory_block

    messages = [{"role": "system", "content": system}]
    messages.extend(
        {"role": item["role"], "content": item["content"]}
        for item in get_history(limit=24)
    )
    payload = {
        "model": OLLAMA_MODEL,
        "messages": messages,
        "stream": False,
        "options": {"temperature": 0.85, "num_ctx": 4096, "num_predict": 420}
    }

    try:
        async with httpx.AsyncClient(timeout=httpx.Timeout(180.0, connect=8.0)) as client:
            response = await client.post(f"{OLLAMA_BASE_URL}/api/chat", json=payload)
            response.raise_for_status()
            data = response.json()
        answer = data.get("message", {}).get("content", "").strip()
        if not answer:
            raise ModelUnavailable("Модель вернула пустой ответ.")
        return answer
    except (httpx.HTTPError, ValueError, KeyError) as exc:
        raise ModelUnavailable(
            "Не удалось связаться с локальной моделью. Проверь, что Ollama запущена и модель загружена."
        ) from exc
