#!/usr/bin/env bash
# Ping a /api/health del backend en Render (mantiene despiertos Render y Neon).
# Uso: scripts_db/ping_render.sh [URL]   (por defecto, la URL pública del backend)
set -u
URL="${1:-https://infocampus-backend.onrender.com/api/health}"

# Hasta 3 intentos de 60 s (el arranque en frío de Render puede tardar).
CODE=$(curl -s -o /dev/null -w '%{http_code}' --max-time 60 \
  --retry 2 --retry-delay 10 --retry-all-errors "$URL")

if [ "$CODE" = "200" ]; then
  echo "OK: $URL respondió 200"
else
  echo "ERROR: $URL no respondió 200 (código recibido: ${CODE:-ninguno}). Revisa que el servicio de Render esté activo." >&2
  exit 1
fi
