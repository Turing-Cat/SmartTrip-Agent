#!/usr/bin/env bash

set -Eeuo pipefail

PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
ENV_FILE="${SMARTTRIP_ENV_FILE:-$PROJECT_ROOT/.env}"
QDRANT_ENV_FILE="${SMARTTRIP_QDRANT_ENV_FILE:-$PROJECT_ROOT/.env.qdrant}"
HOST_PORT="${SMARTTRIP_HOST_PORT:-8000}"

if ! command -v docker >/dev/null 2>&1; then
  echo "错误：未找到 docker 命令，请先安装并启动 Docker。" >&2
  exit 1
fi

if [[ ! -f "$ENV_FILE" ]]; then
  echo "错误：找不到环境文件 $ENV_FILE" >&2
  exit 1
fi

required_variables=(
  DEEPSEEK_API_KEY
  AMAP_KEY
)

for variable in "${required_variables[@]}"; do
  value="$(sed -n "s/^${variable}=//p" "$ENV_FILE" | tail -n 1)"
  value="${value%$'\r'}"
  if [[ "$value" == \"*\" && "$value" == *\" ]]; then
    value="${value:1:${#value}-2}"
  elif [[ "$value" == \'*\' && "$value" == *\' ]]; then
    value="${value:1:${#value}-2}"
  fi
  if [[ -z "$value" ]]; then
    echo "错误：$ENV_FILE 中缺少 $variable。" >&2
    exit 1
  fi
  printf -v "$variable" '%s' "$value"
done

if [[ ! -f "$QDRANT_ENV_FILE" ]]; then
  echo "错误：找不到 Qdrant 环境文件 $QDRANT_ENV_FILE" >&2
  exit 1
fi

required_qdrant_variables=(
  QDRANT__SERVICE__API_KEY
  QDRANT_API_KEY
)

for variable in "${required_qdrant_variables[@]}"; do
  value="$(sed -n "s/^${variable}=//p" "$QDRANT_ENV_FILE" | tail -n 1)"
  value="${value%$'\r'}"
  if [[ -z "$value" ]]; then
    echo "错误：$QDRANT_ENV_FILE 中缺少 $variable。" >&2
    exit 1
  fi
done

export SMARTTRIP_ENV_FILE="$ENV_FILE"
export SMARTTRIP_QDRANT_ENV_FILE="$QDRANT_ENV_FILE"
export SMARTTRIP_WEB_PORT="${SMARTTRIP_WEB_PORT:-$HOST_PORT}"

echo "正在构建并启动 SmartTrip Compose 服务 ..."
docker compose \
  --project-directory "$PROJECT_ROOT" \
  --env-file "$ENV_FILE" \
  up -d --build qdrant backend frontend

echo "SmartTrip 已启动：http://127.0.0.1:$SMARTTRIP_WEB_PORT"
echo "查看服务状态：docker compose ps"
echo "查看日志：docker compose logs -f frontend backend qdrant"
