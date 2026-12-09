#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"

if [ "$(id -u)" -ne 0 ]; then
  echo "Запусти скрипт от root: sudo ./start.sh"
  exit 1
fi

if ! command -v apt-get >/dev/null 2>&1; then
  echo "Автоустановка рассчитана на Ubuntu/Debian с apt-get."
  exit 1
fi

export DEBIAN_FRONTEND=noninteractive

if ! command -v docker >/dev/null 2>&1; then
  echo "Устанавливаю Docker..."
  apt-get update
  apt-get install -y docker.io
fi

if ! docker compose version >/dev/null 2>&1; then
  echo "Устанавливаю Docker Compose..."
  apt-get update
  apt-get install -y docker-compose-v2
fi

if ! command -v openssl >/dev/null 2>&1; then
  apt-get update
  apt-get install -y openssl
fi

systemctl enable --now docker

if ! docker info >/dev/null 2>&1; then
  echo "Docker установлен, но демон не отвечает. Проверь: systemctl status docker"
  exit 1
fi

if [ ! -f .env ]; then
  APP_PASSWORD="$(openssl rand -hex 12)"
  SECRET_KEY="$(openssl rand -hex 32)"
  cat > .env <<EOF
APP_PASSWORD=${APP_PASSWORD}
SECRET_KEY=${SECRET_KEY}
APP_PORT=8000
COOKIE_SECURE=false
OLLAMA_MODEL=qwen3:1.7b
EOF
  chmod 600 .env
  echo
  echo "Пароль C.C. (сохрани его): ${APP_PASSWORD}"
  echo "Файл .env создан с ограниченными правами."
  echo
fi

docker compose up -d --build
echo "Жду запуска Ollama..."
READY=0
for attempt in $(seq 1 60); do
  if docker compose exec -T ollama ollama list >/dev/null 2>&1; then
    READY=1
    break
  fi
  sleep 2
done

if [ "$READY" -ne 1 ]; then
  echo "Ollama не запустилась за 120 секунд. Проверь логи: docker compose logs ollama"
  exit 1
fi

MODEL="$(grep '^OLLAMA_MODEL=' .env | cut -d= -f2- || true)"
MODEL="${MODEL:-qwen3:1.7b}"
echo "Скачиваю модель ${MODEL}..."
docker compose exec -T ollama ollama pull "${MODEL}"

echo
echo "C.C. готова."
echo "Проверка: curl http://127.0.0.1:8000/api/health"
echo "Сервис доступен только через localhost. Инструкция SSH-доступа — в README.md."
