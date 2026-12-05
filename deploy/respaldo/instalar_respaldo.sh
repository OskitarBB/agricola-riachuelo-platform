#!/usr/bin/env bash
# deploy/respaldo/instalar_respaldo.sh — Instala (o actualiza) el respaldo semanal automático en el VPS.
#
#   bash /srv/riachuelo/deploy/respaldo/instalar_respaldo.sh                  # instalar o actualizar
#   bash /srv/riachuelo/deploy/respaldo/instalar_respaldo.sh --desinstalar    # quitar el timer (los respaldos quedan)
#
# Copia SOLO riachuelo-respaldo.service y riachuelo-respaldo.timer a /etc/systemd/system/, hace daemon-reload,
# activa el timer y muestra cuándo corre. Se puede repetir sin problema (solo copia si cambiaron). No toca otros
# timers (apuestas-*, etc.), ni Docker, ni Traefik, ni los contenedores web/worker.
set -euo pipefail
cd "$(dirname "$0")"
DESTINO="/etc/systemd/system"
UNIDADES=(riachuelo-respaldo.service riachuelo-respaldo.timer)

verde() { printf '\033[32m%s\033[0m\n' "$*"; }
amarillo() { printf '\033[33m%s\033[0m\n' "$*"; }
falla() { printf '\n\033[1;31mERROR: %s\033[0m\n' "$*"; exit 1; }

[ "$(id -u)" -eq 0 ] || falla "Ejecuta como root."
command -v systemctl >/dev/null || falla "No está systemd (systemctl)."

if [ "${1:-}" = "--desinstalar" ]; then
  systemctl disable --now riachuelo-respaldo.timer 2>/dev/null || true
  for u in "${UNIDADES[@]}"; do
    if [ -f "$DESTINO/$u" ]; then rm -f -- "${DESTINO:?}/$u"; echo "  Quitado $DESTINO/$u"; fi
  done
  systemctl daemon-reload
  verde "Timer quitado. Los respaldos de /srv/riachuelo/respaldos NO se borraron."
  exit 0
fi

# El servicio ejecuta esta ruta fija: el repositorio debe estar en /srv/riachuelo.
[ "$(pwd)" = "/srv/riachuelo/deploy/respaldo" ] || amarillo "  ! Estás en $(pwd); el servicio ejecuta /srv/riachuelo/deploy/respaldo/respaldar.sh"
[ -f /srv/riachuelo/deploy/respaldo/respaldar.sh ] || falla "No existe /srv/riachuelo/deploy/respaldo/respaldar.sh (¿hiciste git pull?)."
for c in docker python3 flock; do command -v "$c" >/dev/null || falla "Falta «$c»."; done
command -v curl >/dev/null || amarillo "  ! Falta curl: los avisos a Telegram y Jira no se enviarán (el respaldo sí funciona)."
[ -f /srv/riachuelo/deploy/.env.piloto ] || falla "No existe /srv/riachuelo/deploy/.env.piloto."
bash -n respaldar.sh && bash -n probar_restauracion.sh && bash -n exportar_logs.sh

CAMBIO=0
for u in "${UNIDADES[@]}"; do
  if ! cmp -s "$u" "$DESTINO/$u"; then
    install -m 0644 -o root -g root "$u" "$DESTINO/$u"
    echo "  Instalado $DESTINO/$u"
    CAMBIO=1
  else
    echo "  Sin cambios: $DESTINO/$u"
  fi
done
mkdir -p /srv/riachuelo/respaldos && chmod 700 /srv/riachuelo/respaldos
[ "$CAMBIO" -eq 0 ] || systemctl daemon-reload
systemctl enable --now riachuelo-respaldo.timer >/dev/null
systemctl list-timers riachuelo-respaldo.timer --all --no-pager
verde "Listo: el respaldo corre los domingos a las 03:30 (Lima) = 08:30 UTC."
echo "  Prueba ahora:  systemctl start riachuelo-respaldo.service && journalctl -u riachuelo-respaldo -n 50 --no-pager"
echo "  Quitarlo:      bash $(pwd)/instalar_respaldo.sh --desinstalar"
