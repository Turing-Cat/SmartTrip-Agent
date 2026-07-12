#!/usr/bin/env bash

set -Eeuo pipefail

PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
ENV_FILE="${SMARTTRIP_ENV_FILE:-$PROJECT_ROOT/.env}"
IMAGE_NAME="${SMARTTRIP_IMAGE_NAME:-smarttrip-agent:local}"
CONTAINER_NAME="${SMARTTRIP_CONTAINER_NAME:-smarttrip-agent}"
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
  VITE_AMAP_MAP_KEY
  AMAP_JS_SECURITY_CODE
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

echo "正在构建 Docker 镜像 $IMAGE_NAME ..."
docker build \
  --build-arg "AMAP_BROWSER_ID=$VITE_AMAP_MAP_KEY" \
  -t "$IMAGE_NAME" \
  "$PROJECT_ROOT"

if docker container inspect "$CONTAINER_NAME" >/dev/null 2>&1; then
  echo "正在替换旧容器 $CONTAINER_NAME ..."
  docker rm -f "$CONTAINER_NAME" >/dev/null
fi

echo "正在启动容器 $CONTAINER_NAME ..."
docker run -d \
  --name "$CONTAINER_NAME" \
  -p "$HOST_PORT:8000" \
  --env-file "$ENV_FILE" \
  "$IMAGE_NAME" >/dev/null

echo "SmartTrip 已启动：http://127.0.0.1:$HOST_PORT"
echo "查看日志：docker logs -f $CONTAINER_NAME"
