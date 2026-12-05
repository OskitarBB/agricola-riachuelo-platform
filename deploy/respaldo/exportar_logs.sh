#!/usr/bin/env bash
# deploy/respaldo/exportar_logs.sh — Guarda comprimidos los logs de la última semana de web y worker.
#
#   bash /srv/riachuelo/deploy/respaldo/exportar_logs.sh [semanal|despliegue|manual]
#   (respaldar.sh lo llama con «semanal»; actualizar.sh con «despliegue» ANTES de recrear los contenedores,
#    porque al recrearlos Docker borra sus logs)
#
# Escribe /srv/riachuelo/logs/AAAA-MM-DD_HHMM_<motivo>.log.gz (permisos 600, carpeta 700) con
# «docker compose logs --since 168h --timestamps web worker» y borra los de más de 12 semanas (RESPALDO_LOGS_SEMANAS).
# Solo lee los logs del proyecto «riachuelo»: no reinicia ni toca contenedores. Docker guarda como máximo
# 10 MB × 3 por contenedor (docker-compose.yml), así que en una semana muy activa el archivo puede empezar después
# de 7 días atrás. Los logs pueden tener correos y direcciones IP: no se suben a git ni se comparten.
set -euo pipefail
umask 077
# shellcheck source=comun.sh
source "$(dirname "${BASH_SOURCE[0]}")/comun.sh"

LOGS_RAIZ="${RESPALDO_LOGS_RAIZ:-/srv/riachuelo/logs}"
SEMANAS="$(entero RESPALDO_LOGS_SEMANAS 12 1)"

if [ "$(id -u)" -ne 0 ] && [ -z "${RESPALDO_LOGS_RAIZ:-}" ]; then
  echo "Ejecuta como root (o define RESPALDO_LOGS_RAIZ para una prueba en seco)." >&2; exit 1
fi
LOGS_REAL="$(carpeta_segura "$LOGS_RAIZ" logs)"
MOTIVO="${1:-manual}"
[[ "$MOTIVO" =~ ^[a-z]{1,20}$ ]] || { echo "Motivo no válido: «$MOTIVO» (usa semanal, despliegue o manual)" >&2; exit 1; }
DESTINO="$LOGS_REAL/$(ahora_local '%Y-%m-%d_%H%M')_$MOTIVO.log.gz"
PARCIAL="$DESTINO.parcial"
ERR="$(mktemp)"
trap 'rm -f -- "$ERR"; borrar_dentro "$LOGS_REAL" "$PARCIAL" || true' EXIT

cd "$DEPLOY_DIR"
[ -f docker-compose.yml ] || { echo "No encuentro $DEPLOY_DIR/docker-compose.yml" >&2; exit 1; }
# Docker solo acepta h, m y s en --since («7d» da «failed to parse value as time or duration»): 7 días = 168h.
docker compose logs --no-color --timestamps --since 168h web worker 2>"$ERR" | gzip -6 > "$PARCIAL" \
  || { echo "docker compose logs falló: $(tail -n 3 "$ERR" | sanear)" >&2; exit 1; }
gzip -t "$PARCIAL"
mv -- "$PARCIAL" "$DESTINO"
chmod 600 -- "$DESTINO"
echo "Logs guardados: $DESTINO ($(stat -c %s "$DESTINO") bytes comprimidos)"

# Retención: se borran solo archivos AAAA-MM-DD[_HHMM_motivo].log.gz de esta carpeta cuya fecha (del nombre) sea
# anterior al corte.
CORTE="$(TZ="$ZONA" date -d "-$((SEMANAS * 7)) days" '+%Y-%m-%d')"
BORRADOS=0
for f in "$LOGS_REAL"/[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]*.log.gz; do
  [ -e "$f" ] || continue
  [[ "$(basename -- "$f")" =~ ^[0-9]{4}-[0-9]{2}-[0-9]{2}(_[0-9]{4}_[a-z]{1,20})?\.log\.gz$ ]] || continue
  fecha="$(basename -- "$f")"; fecha="${fecha:0:10}"
  if [[ "$fecha" < "$CORTE" ]] && borrar_dentro "$LOGS_REAL" "$f"; then BORRADOS=$((BORRADOS + 1)); fi
done
echo "Retención de logs: $SEMANAS semanas (antes de $CORTE); borrados: $BORRADOS"
