#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
if ! command -v docker >/dev/null 2>&1 || ! docker compose version >/dev/null 2>&1; then
  echo "Не найден Docker Compose. Установи Docker Engine и Compose plugin, затем запусти ./start.sh снова."
  exit 1
fi
if [ ! -f .env ]; then
  if ! command -v openssl >/dev/null 2>&1; then
    echo "Нужен openssl. Установи его: sudo apt install openssl"
    exit 1
  fi
  APP_PASSWORD="$(openssl rand -hex 12)"
  SECRET_KEY="$(openssl rand -hex 32)"
  cat > .env <<EOF
APP_PASSWORD=${APP_PASSWORD}
SECRET_KEY=${SECRET_KEY}
APP_PORT=8000
COOKIE_SECURE=false
OLLAMA_MODEL=qwen3:1.7b
EOF
  echo
  echo "Пароль C.C. (сохрани его): ${APP_PASSWORD}"
  echo
fi
docker compose up -d --build
echo "Жду запуска Ollama..."
for attempt in $(seq 1 30); do
  if docker compose exec -T ollama ollama list >/dev/null 2>&1; then break; fi
  sleep 2
done
MODEL="$(grep '^OLLAMA_MODEL=' .env | cut -d= -f2- || true)"
MODEL="${MODEL:-qwen3:1.7b}"
echo "Скачиваю модель ${MODEL}..."
docker compose exec -T ollama ollama pull "${MODEL}"
echo "Готово. Проверка: curl http://127.0.0.1:8000/api/health"
echo "Приложение доступно только через localhost; смотри README.md для SSH-туннеля."
