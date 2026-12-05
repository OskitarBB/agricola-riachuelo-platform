#!/usr/bin/env bash
# deploy/respaldo/probar_restauracion.sh — Prueba que un respaldo se puede restaurar (CP-W68, SLA-09).
#
#   bash /srv/riachuelo/deploy/respaldo/probar_restauracion.sh                       # el último respaldo
#   bash /srv/riachuelo/deploy/respaldo/probar_restauracion.sh /ruta/archivo.dump    # uno en particular
#
# Qué hace: verifica el sha256 del archivo, levanta un PostgreSQL efímero y AISLADO (contenedor
# «riachuelo-restauracion-prueba», imagen postgres:17-alpine, sin red y sin puertos publicados, 0,5 CPU, 512 MB),
# restaura el respaldo con pg_restore, cuenta las tablas y las filas de las tablas clave, comprueba el trigger de
# auditoría, mide el tiempo y deja el informe en /srv/riachuelo/respaldos/pruebas_restauracion.log.
# Al terminar elimina SOLO ese contenedor (y su volumen anónimo). Nunca se conecta a Supabase; de .env.piloto solo
# lee RESPALDO_IMAGEN y, si hay falla, los datos del webhook de Jira (RESPALDO_JIRA_WEBHOOK_URL/_TOKEN).
# Sale con código ≠ 0 si la restauración no es completa.
set -euo pipefail
umask 077
# shellcheck source=comun.sh
source "$(dirname "${BASH_SOURCE[0]}")/comun.sh"

IMAGEN="$(config RESPALDO_IMAGEN postgres:17-alpine)"   # misma imagen que respaldar.sh (entorno o .env.piloto)
CONTENEDOR="riachuelo-restauracion-prueba"
BASE="restauracion_prueba"
TABLAS_CLAVE=(users field_lots monitoring_sessions captures review_cases human_reviews notifications audit_events)
# Errores de pg_restore que no afectan los datos: el esquema public ya existe en una base nueva, y
# «transaction_timeout» solo existe desde PostgreSQL 17 (aparece si se restaura en un servidor más antiguo).
INOFENSIVOS='schema "public" already exists|unrecognized configuration parameter "transaction_timeout"'

if [ "$(id -u)" -ne 0 ] && [ -z "${RESPALDO_RAIZ:-}" ]; then
  echo "Ejecuta como root (o define RESPALDO_RAIZ para una prueba en seco)." >&2; exit 1
fi
RAIZ_REAL="$(carpeta_segura "$RAIZ" respaldos)"
INFORME="$RAIZ_REAL/pruebas_restauracion.log"
TMP_DIR="$(mktemp -d)"

quitar_contenedor() {
  if docker ps -a --format '{{.Names}}' | grep -qx "$CONTENEDOR"; then
    docker rm -f -v "$CONTENEDOR" >/dev/null 2>&1 || true
  fi
}
trap 'quitar_contenedor; rm -rf -- "$TMP_DIR"' EXIT

exec 9>"$RAIZ_REAL/.bloqueo"
flock -n 9 || { echo "Hay un respaldo o una prueba en curso (bloqueo $RAIZ_REAL/.bloqueo). Intenta más tarde." >&2; exit 3; }

# ------------------------------------------------------------------ 1. qué respaldo
if [ $# -ge 1 ]; then
  DUMP="$1"
else
  DUMP="$(find "$RAIZ_REAL" -mindepth 2 -maxdepth 2 -type f -regextype posix-extended \
    -regex '.*/[0-9]{4}/riachuelo_[0-9]{4}-[0-9]{2}-[0-9]{2}_[0-9]{4}\.dump' -printf '%f\t%p\n' | sort -r | head -n1 | cut -f2-)"
  [ -n "$DUMP" ] || { echo "No hay respaldos en $RAIZ_REAL. Ejecuta primero respaldar.sh." >&2; exit 1; }
fi
if [ ! -f "$DUMP" ] || [ ! -r "$DUMP" ]; then echo "No puedo leer $DUMP" >&2; exit 1; fi
DUMP="$(realpath -e -- "$DUMP")"
TAMANO="$(stat -c %s "$DUMP")"

SHA_OK="sin archivo .sha256"
if [ -f "$DUMP.sha256" ]; then
  if (cd "$(dirname -- "$DUMP")" && sha256sum -c --status -- "$(basename -- "$DUMP").sha256"); then
    SHA_OK="sí"
  else
    SHA_OK="NO COINCIDE"
  fi
fi

INICIO="$(date +%s)"
echo "Prueba de restauración de $DUMP ($(numfmt --to=iec --suffix=B "$TAMANO" 2>/dev/null || echo "$TAMANO B"))"
echo "  sha256: $SHA_OK"

# ------------------------------------------------------------------ 2. PostgreSQL efímero y aislado
quitar_contenedor   # resto de una prueba anterior con el mismo nombre (solo ese contenedor)
docker run -d --rm --name "$CONTENEDOR" \
  --label riachuelo.respaldo=prueba-restauracion --network none \
  --cpus 0.5 --memory 512m --cpu-shares 256 --pids-limit 200 \
  --security-opt no-new-privileges:true \
  -e POSTGRES_HOST_AUTH_METHOD=trust -e POSTGRES_DB="$BASE" \
  -v "$DUMP:/respaldo/archivo.dump:ro" \
  "$IMAGEN" >/dev/null

# Se espera por TCP local (127.0.0.1): durante su inicialización la imagen solo escucha por socket, así que
# pg_isready por TCP responde cuando el servidor definitivo ya está listo.
LISTO=0
for _ in $(seq 1 60); do
  if docker exec "$CONTENEDOR" pg_isready -q -h 127.0.0.1 -U postgres -d "$BASE" 2>/dev/null; then LISTO=1; break; fi
  sleep "${RESPALDO_ESPERA_S:-2}"
done
RESULTADO="OK"
MOTIVOS=()
[ "$LISTO" -eq 1 ] || { RESULTADO="FALLA"; MOTIVOS+=("el PostgreSQL de prueba no arrancó a tiempo"); }

psql_prueba() { docker exec "$CONTENEDOR" psql -XAtq -h 127.0.0.1 -U postgres -d "$BASE" -c "$1"; }
errores_restore() { grep -E '^pg_restore: error:' "$TMP_DIR/restaurar.err" || true; }

# ------------------------------------------------------------------ 3. restaurar y medir
DUR_RESTAURAR="-"
TOTAL_TABLAS="-"
TABLAS_DUMP="-"
ERRORES=0
IGNORADOS=0
FILAS=""
TRIGGER="-"
VERSION_PRUEBA="-"
if [ "$LISTO" -eq 1 ]; then
  VERSION_PRUEBA="$(psql_prueba 'SHOW server_version' 2>/dev/null || echo '?')"
  TABLAS_DUMP="$(docker exec "$CONTENEDOR" pg_restore --list /respaldo/archivo.dump 2>/dev/null \
    | grep -cE '^[0-9]+; [0-9]+ [0-9]+ TABLE public ' || true)"
  T0="$(date +%s)"
  timeout 3600 docker exec "$CONTENEDOR" pg_restore --no-owner --no-privileges -h 127.0.0.1 -U postgres -d "$BASE" \
    /respaldo/archivo.dump >/dev/null 2>"$TMP_DIR/restaurar.err" || true
  DUR_RESTAURAR="$(( $(date +%s) - T0 ))"
  ERRORES="$(errores_restore | { grep -vcE "$INOFENSIVOS" || true; })"
  IGNORADOS="$(errores_restore | { grep -cE "$INOFENSIVOS" || true; })"
  if [ "$ERRORES" -gt 0 ]; then
    RESULTADO="FALLA"
    MOTIVOS+=("$ERRORES errores de pg_restore: $(errores_restore | { grep -vE "$INOFENSIVOS" || true; } | head -n 2 | sanear)")
  fi

  TOTAL_TABLAS="$(psql_prueba "SELECT count(*) FROM pg_tables WHERE schemaname = 'public'" 2>/dev/null || echo 0)"
  if [ "$TOTAL_TABLAS" != "$TABLAS_DUMP" ] || [ "$TABLAS_DUMP" = "0" ]; then
    RESULTADO="FALLA"; MOTIVOS+=("se restauraron $TOTAL_TABLAS tablas de $TABLAS_DUMP")
  fi
  for t in "${TABLAS_CLAVE[@]}"; do
    existe="$(psql_prueba "SELECT to_regclass('public.$t') IS NOT NULL" 2>/dev/null || echo f)"
    if [ "$existe" = "t" ]; then
      n="$(psql_prueba "SELECT count(*) FROM public.$t" 2>/dev/null || echo '?')"
    else
      n="FALTA"; RESULTADO="FALLA"; MOTIVOS+=("falta la tabla $t")
    fi
    FILAS="${FILAS:+$FILAS }$t=$n"
  done
  TRIGGER="$(psql_prueba "SELECT CASE WHEN count(*) > 0 THEN 'presente' ELSE 'AUSENTE' END FROM pg_trigger WHERE tgname = 'audit_events_solo_insercion'" 2>/dev/null || echo '?')"
  [ "$TRIGGER" = "presente" ] || { RESULTADO="FALLA"; MOTIVOS+=("falta el trigger audit_events_solo_insercion"); }
fi
[ "$SHA_OK" != "NO COINCIDE" ] || { RESULTADO="FALLA"; MOTIVOS+=("el sha256 no coincide: el archivo cambió o está dañado"); }
DUR_TOTAL="$(( $(date +%s) - INICIO ))"

# ------------------------------------------------------------------ 4. informe
quitar_contenedor
{
  echo "=== Prueba de restauración · $(ahora_local '%F %T %z') ==="
  echo "Respaldo:   ${DUMP#"$RAIZ_REAL"/} ($TAMANO bytes) · sha256 verificado: $SHA_OK"
  echo "Destino:    contenedor $CONTENEDOR ($IMAGEN, PostgreSQL $VERSION_PRUEBA), sin red, eliminado al terminar"
  echo "Tablas:     $TOTAL_TABLAS restauradas de $TABLAS_DUMP en el respaldo"
  echo "Filas:      ${FILAS:--}"
  echo "Auditoría:  trigger audit_events_solo_insercion $TRIGGER"
  echo "Errores:    $ERRORES (ignorados por inofensivos: $IGNORADOS)"
  echo "Tiempo:     restauración ${DUR_RESTAURAR}s · prueba completa ${DUR_TOTAL}s (meta SLA-09: servicio restablecido ≤ 4 h)"
  if [ "$RESULTADO" = "OK" ]; then
    echo "Resultado:  OK, el respaldo se restaura completo (evidencia para CP-W68)"
  else
    echo "Resultado:  FALLA: $(IFS=';'; echo "${MOTIVOS[*]}")"
  fi
  echo
} | tee -a "$INFORME"
chmod 600 "$INFORME"
if [ "$RESULTADO" != "OK" ]; then
  avisar_jira restauracion_fallida "prueba_restauracion" "$(IFS=';'; echo "${MOTIVOS[*]}")" "${DUMP#"$RAIZ_REAL"/}" "$TAMANO" "$TOTAL_TABLAS" ""
  echo "Aviso a Jira: $JIRA_ESTADO"
fi
[ "$RESULTADO" = "OK" ]
