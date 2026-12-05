#!/usr/bin/env bash
# deploy/respaldo/comun.sh — Funciones que comparten respaldar.sh, probar_restauracion.sh y exportar_logs.sh.
# No se ejecuta solo: los otros scripts lo cargan con «source». Nunca imprime secretos.
#
# Variables opcionales (los valores por defecto son los de producción en el VPS). Se leen primero del entorno y,
# si no están, de deploy/.env.piloto; así las pruebas en seco pueden apuntar a carpetas de prueba:
#   RESPALDO_RAIZ       carpeta de los respaldos (su último nombre debe ser «respaldos»)   /srv/riachuelo/respaldos
#   RESPALDO_ENV_FILE   archivo de secretos del piloto                                    deploy/.env.piloto
#   RESPALDO_IMAGEN     imagen oficial con pg_dump, pg_restore y psql                     postgres:17-alpine
#   RESPALDO_TZ         zona horaria de los nombres de archivo y del log                  America/Lima

# shellcheck disable=SC2034  # RAIZ, AVISO_ESTADO y otras las usan los scripts que cargan este archivo.
RESPALDO_DIR_SCRIPTS="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
DEPLOY_DIR="$(cd "$RESPALDO_DIR_SCRIPTS/.." && pwd)"
RAIZ="${RESPALDO_RAIZ:-/srv/riachuelo/respaldos}"
ENV_FILE="${RESPALDO_ENV_FILE:-$DEPLOY_DIR/.env.piloto}"
ZONA="${RESPALDO_TZ:-America/Lima}"
TELEGRAM_API="${RESPALDO_TELEGRAM_API:-https://api.telegram.org}"

# ------------------------------------------------------------------ mensajes y fechas
ahora_local() { TZ="$ZONA" date "+$1"; }
info() { printf '%s  %s\n' "$(ahora_local '%F %T')" "$*"; }
aviso() { printf '%s  AVISO: %s\n' "$(ahora_local '%F %T')" "$*" >&2; }

# Quita de un texto lo que no debe salir del VPS (usuario del pooler con la ref del proyecto, URLs de conexión,
# tokens de bots) y lo deja en una sola línea de 300 caracteres como máximo.
sanear() {
  tr '\n\r\t' '   ' | sed -E \
    -e 's#postgres(ql)?://[^[:space:]]*#<url-oculta>#g' \
    -e 's#postgres\.[A-Za-z0-9]{6,}#postgres.<ref>#g' \
    -e 's#db\.[a-z0-9]{15,}\.supabase\.co#db.<ref>.supabase.co#g' \
    -e 's#bot[0-9]+:[A-Za-z0-9_-]{20,}#bot<token>#g' \
    -e 's#https://[^[:space:]]*/automation/webhooks/[^[:space:]]*#<webhook-oculto>#g' \
    -e 's/  +/ /g' | cut -c1-300
}

# ------------------------------------------------------------------ configuración
# valor_env NOMBRE → valor en .env.piloto (gana la última línea; sin comillas ni \r). Vacío si no está.
valor_env() {
  [ -r "$ENV_FILE" ] || return 0
  { grep -E "^$1=" "$ENV_FILE" || true; } | tail -n1 | cut -d= -f2- \
    | sed -e 's/\r$//' -e 's/^"\(.*\)"$/\1/' -e "s/^'\(.*\)'\$/\1/"
}

# config NOMBRE DEFECTO → variable del entorno; si no, la de .env.piloto; si no, el valor por defecto.
config() {
  local v="${!1:-}"
  [ -n "$v" ] || v="$(valor_env "$1")"
  printf '%s' "${v:-$2}"
}

# entero NOMBRE DEFECTO MINIMO → como config, pero exige un número entero ≥ MINIMO.
entero() {
  local v
  v="$(config "$1" "$2")"
  if ! [[ "$v" =~ ^[0-9]+$ ]] || [ "$v" -lt "$3" ]; then
    aviso "$1=«$v» no es válido (entero ≥ $3); uso $2"
    v="$2"
  fi
  printf '%s' "$v"
}

# ------------------------------------------------------------------ carpetas y borrado seguro
# carpeta_segura RUTA NOMBRE_FINAL → crea la carpeta (700) y devuelve su ruta real. Se niega si la ruta no termina
# en NOMBRE_FINAL (por ejemplo «respaldos») o si es demasiado corta: así un error de configuración jamás apunta
# a «/», a /srv o a /srv/riachuelo.
carpeta_segura() {
  local real
  real="$(realpath -m -- "$1")"
  if [ "$(basename -- "$real")" != "$2" ] || [ "$(tr -cd '/' <<<"$real" | wc -c)" -lt 2 ]; then
    echo "Ruta no permitida para «$2»: $real (debe terminar en /$2 y no estar en la raíz del disco)" >&2
    return 1
  fi
  mkdir -p -- "$real"
  chmod 700 -- "$real"
  printf '%s' "$real"
}

# borrar_dentro RAIZ_REAL ARCHIVO → borra el ARCHIVO solo si es un archivo normal (no enlace) cuya ruta real está
# dentro de RAIZ_REAL. Es la única forma en que estos scripts borran algo.
borrar_dentro() {
  local raiz="$1" f="$2" real
  [ -n "$raiz" ] && [ "$raiz" != "/" ] || { aviso "Raíz vacía o «/»: no borro nada"; return 1; }
  [ -e "$f" ] || return 0
  if [ -L "$f" ] || [ ! -f "$f" ]; then aviso "No borro $f: no es un archivo normal"; return 1; fi
  real="$(realpath -e -- "$f")" || return 1
  case "$real" in
    "$raiz"/*) rm -f -- "$real" ;;
    *) aviso "No borro $real: está fuera de $raiz"; return 1 ;;
  esac
}

# ------------------------------------------------------------------ Telegram
# avisar_telegram TEXTO → deja en AVISO_ESTADO «enviado», «omitido» (sin token o sin RESPALDO_TELEGRAM_CHAT_ID) o
# «falla». Nunca hace fallar al que lo llama. El token va por la entrada estándar de curl (-K -), no por la línea
# de comandos, para que no aparezca en «ps».
# shellcheck disable=SC2034
AVISO_ESTADO="omitido"
avisar_telegram() {
  local token chat codigo
  token="$(valor_env TELEGRAM_BOT_TOKEN)"
  chat="$(config RESPALDO_TELEGRAM_CHAT_ID "")"
  if [ -z "$token" ] || [ -z "$chat" ]; then AVISO_ESTADO="omitido"; return 0; fi
  if ! command -v curl >/dev/null; then AVISO_ESTADO="falla"; aviso "No está curl: no se envió el aviso"; return 0; fi
  codigo="$(printf 'url = "%s/bot%s/sendMessage"\n' "$TELEGRAM_API" "$token" \
    | curl -sS -o /dev/null -w '%{http_code}' --max-time 20 -K - \
        --data-urlencode "chat_id=$chat" --data-urlencode "text=$1" \
        --data-urlencode "disable_web_page_preview=true" 2>/dev/null || true)"
  if [ "$codigo" = "200" ]; then AVISO_ESTADO="enviado"; else AVISO_ESTADO="falla"; aviso "Telegram respondió «${codigo:-sin respuesta}»"; fi
  return 0
}

# ------------------------------------------------------------------ Jira (webhook entrante de Jira Automation)
# avisar_jira EVENTO PASO MENSAJE [ARCHIVO TAMANO TABLAS ULTIMO_BUENO] → envía un JSON saneado al webhook de la
# regla «Respaldo: resultado desde el VPS» (documentación: 00-contexto/14-… §5.3). EVENTO es respaldo_ok,
# respaldo_fallido o restauracion_fallida. Deja en JIRA_ESTADO «enviado», «omitido» (sin RESPALDO_JIRA_WEBHOOK_URL
# o sin RESPALDO_JIRA_WEBHOOK_TOKEN en .env.piloto) o «falla». Nunca hace fallar al que lo llama. La URL y el
# token van por la entrada estándar de curl (-K -), nunca en la línea de comandos. Ojo: Jira responde 200 aunque el
# token sea incorrecto (AUTO-1720); la prueba real es el registro de auditoría de la regla en Jira.
# shellcheck disable=SC2034
JIRA_ESTADO="omitido"
avisar_jira() {
  local url token cuerpo codigo
  url="$(config RESPALDO_JIRA_WEBHOOK_URL "")"
  token="$(config RESPALDO_JIRA_WEBHOOK_TOKEN "")"
  if [ -z "$url" ] || [ -z "$token" ]; then JIRA_ESTADO="omitido"; return 0; fi
  if ! command -v curl >/dev/null; then JIRA_ESTADO="falla"; aviso "No está curl: no se avisó a Jira"; return 0; fi
  cuerpo="$(mktemp)"
  EVENTO="$1" PASO_J="$2" MENSAJE_J="$(printf '%s' "$3" | sanear)" ARCHIVO_J="${4:-}" TAMANO_J="${5:-}" \
  TABLAS_J="${6:-}" ULTIMO_J="$(printf '%s' "${7:-}" | sanear)" FECHA_J="$(ahora_local '%Y-%m-%d %H:%M %z')" \
  python3 - "$cuerpo" <<'PY' || { rm -f -- "$cuerpo"; JIRA_ESTADO="falla"; return 0; }
import json, os, sys
e = os.environ
with open(sys.argv[1], "w", encoding="utf-8") as f:
    json.dump({"evento": e["EVENTO"], "paso": e["PASO_J"], "mensaje": e["MENSAJE_J"][:300],
               "archivo": e["ARCHIVO_J"], "tamano": e["TAMANO_J"], "tablas": e["TABLAS_J"],
               "ultimo_bueno": e["ULTIMO_J"], "fecha": e["FECHA_J"], "sistema": "SIMDPCVAR"}, f, ensure_ascii=False)
PY
  codigo="$(printf 'url = "%s"\nheader = "X-Automation-Webhook-Token: %s"\n' "$url" "$token" \
    | curl -sS -o /dev/null -w '%{http_code}' --max-time 20 -K - -X POST \
        -H 'Content-Type: application/json' --data "@$cuerpo" 2>/dev/null || true)"
  rm -f -- "$cuerpo"
  case "$codigo" in 2??) JIRA_ESTADO="enviado" ;; *) JIRA_ESTADO="falla"; aviso "Jira respondió «${codigo:-sin respuesta}»" ;; esac
  return 0
}
