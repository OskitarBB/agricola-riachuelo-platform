#!/usr/bin/env bash
# deploy/respaldo/respaldar.sh — Respaldo de la base del piloto (Supabase) con pg_dump, desde el VPS.
#
#   bash /srv/riachuelo/deploy/respaldo/respaldar.sh        (como root; el timer de systemd lo corre los domingos)
#
# Qué hace:
#   1) lee DATABASE_URL de deploy/.env.piloto sin mostrarla: la parte en variables PG* dentro de un archivo temporal
#      con permisos 600 que se pasa a Docker con --env-file (nada secreto queda en la línea de comandos ni en «ps»);
#   2) con un contenedor efímero de la imagen oficial postgres:17-alpine (--rm, 0,5 CPU, 512 MB) comprueba la versión
#      del servidor y ejecuta pg_dump en formato custom (-Fc) del esquema public, sin dueños ni permisos;
#   3) valida el archivo con pg_restore --list (otro contenedor sin red) y cuenta las tablas (hoy 41);
#   4) lo guarda en /srv/riachuelo/respaldos/AAAA/riachuelo_AAAA-MM-DD_HHMM.dump (600, carpetas 700, hora de Lima)
#      con su .sha256, aplica la retención (8 semanales + 3 mensuales) y, si se configuró, copia fuera del VPS (rclone);
#   5) escribe una línea en respaldos/respaldo.log, actualiza respaldos/ultimo_estado.json, exporta los logs de la
#      semana (exportar_logs.sh; si falla no cuenta como falla del respaldo) y avisa por Telegram.
# Sale con código ≠ 0 si el respaldo falla. No toca la base (solo lee), ni los contenedores web/worker, ni Traefik,
# ni nada fuera de /srv/riachuelo/respaldos y /srv/riachuelo/logs. Detalle: deploy/respaldo/LEEME.md.
#
# Por qué el cliente 17 sirve: pg_dump puede leer servidores de su misma versión mayor o anteriores (Supabase usa 15
# o 17), pero no posteriores. Si el servidor fuera 18 o más, el script se detiene y pide cambiar RESPALDO_IMAGEN.
set -euo pipefail
umask 077
# shellcheck source=comun.sh
source "$(dirname "${BASH_SOURCE[0]}")/comun.sh"

INICIO="$(date +%s)"
IMAGEN="$(config RESPALDO_IMAGEN postgres:17-alpine)"
SEMANALES="$(entero RESPALDO_SEMANALES 8 1)"
MENSUALES="$(entero RESPALDO_MENSUALES 3 0)"
TIEMPO_MAX="$(entero RESPALDO_TIMEOUT 1800 60)"
# Tope: la unidad de systemd da 70 min en total (pg_dump + validación + rclone + logs).
if [ "$TIEMPO_MAX" -gt 2400 ]; then aviso "RESPALDO_TIMEOUT=$TIEMPO_MAX es mayor que 2400 s; uso 2400"; TIEMPO_MAX=2400; fi
TABLAS_ESPERADAS="$(entero RESPALDO_TABLAS_ESPERADAS 41 1)"
TABLAS_MIN="$(entero RESPALDO_TABLAS_MIN 30 1)"
ESPACIO_MIN_MB="$(entero RESPALDO_ESPACIO_MIN_MB 500 0)"
EXPORTAR_LOGS="$(config RESPALDO_EXPORTAR_LOGS 1)"
RCLONE_DESTINO="$(config RESPALDO_RCLONE_DESTINO "")"

nombrar() {
  FECHA="$(ahora_local '%Y-%m-%d_%H%M')"
  ANIO="$(ahora_local '%Y')"
  NOMBRE="riachuelo_${FECHA}.dump"
  CONTENEDOR="riachuelo-respaldo-$(ahora_local '%Y%m%d-%H%M%S')"
}
nombrar

PASO="inicio"
TERMINADO=0
ENV_TMP=""
TMP_DIR=""
DIR_CURSO=""
VERSION="?"
TABLAS="?"
TAMANO=0
SHA=""
FINAL=""
BORRADOS=0
CONSERVADOS=0
COPIA="omitida"
LOGS="omitido"
ADVERTENCIAS=""

agregar_advertencia() { ADVERTENCIAS="${ADVERTENCIAS:+$ADVERTENCIAS; }$1"; aviso "$1"; }
legible() { numfmt --to=iec --suffix=B "$1" 2>/dev/null || echo "${1} B"; }
duracion() { echo $(( $(date +%s) - INICIO )); }

# ------------------------------------------------------------------ estado (log, JSON y Telegram)
escribir_estado() { # escribir_estado RESULTADO MENSAJE
  local json="$RAIZ_REAL/ultimo_estado.json"
  RESULTADO="$1" MENSAJE="$2" FECHA_LOCAL="$(ahora_local '%Y-%m-%dT%H:%M:%S%z')" FECHA_UTC="$(date -u '+%Y-%m-%dT%H:%M:%SZ')" \
  ARCHIVO="${FINAL#"$RAIZ_REAL"/}" TAMANO="$TAMANO" SHA="$SHA" TABLAS="$TABLAS" DURACION="$(duracion)" \
  VERSION="$VERSION" IMAGEN="$IMAGEN" PASO="$PASO" COPIA="$COPIA" LOGS="$LOGS" BORRADOS="$BORRADOS" \
  CONSERVADOS="$CONSERVADOS" ADVERTENCIAS="$ADVERTENCIAS" \
  python3 - "$json" <<'PY' || aviso "No se pudo escribir ultimo_estado.json"
import json, os, sys
ruta = sys.argv[1]
e = os.environ
previo = {}
try:
    with open(ruta, encoding="utf-8") as f:
        previo = json.load(f)
except Exception:
    pass
num = lambda k: int(e[k]) if e.get(k, "").isdigit() else None
estado = {
    "resultado": e["RESULTADO"],
    "fecha": e["FECHA_LOCAL"],
    "fecha_utc": e["FECHA_UTC"],
    "archivo": e["ARCHIVO"] or None,
    "tamano_bytes": num("TAMANO"),
    "sha256": e["SHA"] or None,
    "tablas": num("TABLAS"),
    "duracion_s": num("DURACION"),
    "version_servidor": e["VERSION"],
    "imagen": e["IMAGEN"],
    "paso": e["PASO"],
    "mensaje": e["MENSAJE"],
    "advertencias": e["ADVERTENCIAS"] or None,
    "copia_externa": e["COPIA"],
    "logs": e["LOGS"],
    "retencion": {"borrados": num("BORRADOS"), "conservados": num("CONSERVADOS")},
}
if e["RESULTADO"] == "OK":
    estado["ultimo_ok"] = {"fecha": estado["fecha"], "archivo": estado["archivo"], "sha256": estado["sha256"]}
else:
    estado["ultimo_ok"] = previo.get("ultimo_ok")
tmp = ruta + ".tmp"
with open(tmp, "w", encoding="utf-8") as f:
    json.dump(estado, f, ensure_ascii=False, indent=2)
    f.write("\n")
os.chmod(tmp, 0o600)
os.replace(tmp, ruta)
PY
}

ultimo_ok() { # texto del último respaldo bueno, sacado del JSON
  python3 - "$RAIZ_REAL/ultimo_estado.json" <<'PY' 2>/dev/null || echo "desconocido"
import json, sys
u = (json.load(open(sys.argv[1], encoding="utf-8")).get("ultimo_ok") or {})
print(f"{u.get('fecha', '?')} ({u.get('archivo', '?')})" if u else "ninguno registrado")
PY
}

linea_log() { printf '%s\n' "$1" >> "$RAIZ_REAL/respaldo.log"; chmod 600 "$RAIZ_REAL/respaldo.log"; }

fallar() { # fallar MENSAJE → registra la falla, avisa y sale con 1
  local msg
  msg="$(printf '%s' "$1" | sanear)"
  TERMINADO=1
  aviso "Respaldo FALLIDO en el paso «$PASO»: $msg"
  if [ -n "${RAIZ_REAL:-}" ]; then
    local previo
    previo="$(ultimo_ok)"
    escribir_estado "FALLA" "$msg"
    avisar_telegram "$(printf 'Riachuelo: FALLÓ el respaldo semanal de la base\nPaso: %s\n%s\nÚltimo respaldo bueno: %s\nRevisar en el VPS: journalctl -u riachuelo-respaldo -n 50' "$PASO" "$msg" "$previo")"
    avisar_jira respaldo_fallido "$PASO" "$msg" "" "" "" "$previo"
    linea_log "$(ahora_local '%F %T %z') | FALLA | paso=$PASO | $msg | $(duracion)s | aviso=$AVISO_ESTADO | jira=$JIRA_ESTADO"
  fi
  exit 1
}

limpiar() {
  local codigo=$?
  [ -n "$ENV_TMP" ] && rm -f -- "$ENV_TMP"
  [ -n "$TMP_DIR" ] && rm -rf -- "$TMP_DIR"
  docker rm -f "$CONTENEDOR" "$CONTENEDOR-verificacion" >/dev/null 2>&1 || true
  if [ -n "$DIR_CURSO" ] && [ -n "${RAIZ_REAL:-}" ]; then
    borrar_dentro "$RAIZ_REAL" "$DIR_CURSO/$NOMBRE.parcial" || true
  fi
  if [ "$codigo" -ne 0 ] && [ "$TERMINADO" -eq 0 ]; then
    TERMINADO=1
    trap - EXIT
    ( fallar "error inesperado (código $codigo)" ) || true
  fi
  exit "$codigo"
}

# ------------------------------------------------------------------ 0. preparación
PASO="preparacion"
if [ "$(id -u)" -ne 0 ] && [ -z "${RESPALDO_RAIZ:-}" ]; then
  echo "Ejecuta como root (o define RESPALDO_RAIZ para una prueba en seco)." >&2; exit 1
fi
RAIZ_REAL="$(carpeta_segura "$RAIZ" respaldos)" || exit 1
trap limpiar EXIT

exec 9>"$RAIZ_REAL/.bloqueo"
if ! flock -n 9; then
  TERMINADO=1
  echo "Ya hay un respaldo o una prueba de restauración en curso (bloqueo $RAIZ_REAL/.bloqueo). No hago nada." >&2
  exit 3
fi

info "Respaldo de la base del piloto → $RAIZ_REAL/$ANIO/$NOMBRE"
for c in docker python3 flock sha256sum timeout; do
  command -v "$c" >/dev/null || fallar "Falta el programa «$c» en el VPS"
done
[ -r "$ENV_FILE" ] || fallar "No encuentro el archivo de secretos $ENV_FILE"
docker info >/dev/null 2>&1 || fallar "Docker no responde (docker info)"

DISPONIBLE_MB="$(df -Pm "$RAIZ_REAL" | awk 'NR==2 {print $4}')"
if [ "${DISPONIBLE_MB:-0}" -lt "$ESPACIO_MIN_MB" ]; then
  fallar "Quedan ${DISPONIBLE_MB} MB libres en el disco (mínimo $ESPACIO_MIN_MB MB)"
fi
if [ -e "$RAIZ_REAL/$ANIO/$NOMBRE" ]; then
  # Ya hubo un respaldo en este mismo minuto (por ejemplo, una prueba manual): se espera al minuto siguiente.
  info "Ya existe $ANIO/$NOMBRE: espero al minuto siguiente para no pisarlo"
  sleep $(( 61 - 10#$(date +%S) ))
  nombrar
  INICIO="$(date +%s)"
  [ ! -e "$RAIZ_REAL/$ANIO/$NOMBRE" ] || fallar "Ya existe $ANIO/$NOMBRE"
fi

DIR_CURSO="$(carpeta_segura "$RAIZ_REAL/.en_curso" .en_curso)" || fallar "No pude crear la carpeta de trabajo"
# Restos de una ejecución interrumpida (solo archivos *.dump.parcial de esta carpeta).
for f in "$DIR_CURSO"/riachuelo_*.dump.parcial; do
  [ -e "$f" ] && borrar_dentro "$RAIZ_REAL" "$f" || true
done
TMP_DIR="$(mktemp -d)"

# ------------------------------------------------------------------ 1. credenciales (sin mostrarlas)
PASO="credenciales"
ENV_TMP="$(mktemp)"
chmod 600 "$ENV_TMP"
DESTINO_BD="$(python3 - "$ENV_FILE" "$ENV_TMP" <<'PY' 2>"$TMP_DIR/cred.err"
import sys
import urllib.parse as u
origen, destino = sys.argv[1], sys.argv[2]
valores = {}
with open(origen, encoding="utf-8") as f:
    for linea in f:
        linea = linea.rstrip("\r\n")
        if "=" in linea and not linea.lstrip().startswith("#"):
            k, v = linea.split("=", 1)
            v = v.strip()
            if len(v) >= 2 and v[0] == v[-1] and v[0] in "\"'":
                v = v[1:-1]
            valores[k.strip()] = v
url = valores.get("DATABASE_URL", "")
if not url:
    sys.exit("Falta DATABASE_URL en .env.piloto")
if "<" in url or "[YOUR-PASSWORD]" in url:
    sys.exit("DATABASE_URL todavía tiene el texto de ejemplo")
try:
    p = u.urlsplit(url)
    puerto = p.port or 5432
except ValueError:
    sys.exit("DATABASE_URL está mal formada (puerto)")
if p.scheme not in ("postgres", "postgresql") or not p.hostname or not p.username:
    sys.exit("DATABASE_URL no tiene la forma postgresql://usuario:clave@host:5432/base")
if p.hostname.startswith("db.") and p.hostname.endswith(".supabase.co"):
    sys.exit("DATABASE_URL usa la conexión directa (db.<ref>.supabase.co, solo IPv6 en el plan Free): usa el Session pooler (aws-0-…pooler.supabase.com:5432)")
if puerto == 6543:
    sys.exit("DATABASE_URL usa el puerto 6543 (Transaction pooler): usa el Session pooler (5432)")
q = dict(u.parse_qsl(p.query))
datos = {
    "PGHOST": p.hostname,
    "PGPORT": str(puerto),
    "PGUSER": u.unquote(p.username),
    "PGPASSWORD": u.unquote(p.password or ""),
    "PGDATABASE": u.unquote(p.path.lstrip("/")) or "postgres",
    "PGSSLMODE": q.get("sslmode") or valores.get("DB_SSLMODE") or "require",
    "PGCONNECT_TIMEOUT": "20",
    "PGAPPNAME": "riachuelo-respaldo",
}
if any("\n" in v or "\r" in v for v in datos.values()):
    sys.exit("DATABASE_URL contiene saltos de línea")
with open(destino, "w", encoding="utf-8") as f:
    for k, v in datos.items():
        f.write(f"{k}={v}\n")
print(f"{p.hostname}:{puerto}")
PY
)" || fallar "$(cat "$TMP_DIR/cred.err")"
info "Servidor: $DESTINO_BD (credenciales en archivo temporal 600, no se muestran)"

# ------------------------------------------------------------------ 2. versión del servidor y pg_dump
PASO="pg_dump"
# shellcheck disable=SC2016  # las variables se expanden dentro del contenedor, no aquí.
# Este guion corre DENTRO del contenedor. PG_MAJOR lo define la imagen oficial (17 en postgres:17-alpine).
GUION_DUMP='set -eu
v="$(psql -XAtq -c "SHOW server_version_num")"
echo "VERSION_SERVIDOR=$v"
mayor=$((v / 10000))
if [ "$mayor" -gt "$PG_MAJOR" ]; then
  echo "El servidor es PostgreSQL $mayor y el cliente es $PG_MAJOR: usa RESPALDO_IMAGEN=postgres:$mayor-alpine" >&2
  exit 20
fi
pg_dump --format=custom --compress=6 --no-owner --no-privileges --schema=public \
  --lock-wait-timeout=60s --file="/salida/$1"'

info "pg_dump con $IMAGEN (contenedor $CONTENEDOR, 0,5 CPU, 512 MB, máx. ${TIEMPO_MAX}s)"
rc=0
timeout --kill-after=30 "$TIEMPO_MAX" docker run --rm --init --name "$CONTENEDOR" \
  --label riachuelo.respaldo=pg_dump \
  --env-file "$ENV_TMP" \
  --cpus 0.5 --memory 512m --memory-swap 512m --cpu-shares 256 --pids-limit 64 \
  --read-only --tmpfs /tmp:size=16m --cap-drop ALL --security-opt no-new-privileges:true \
  -v "$DIR_CURSO:/salida" \
  "$IMAGEN" sh -c "$GUION_DUMP" respaldo "$NOMBRE.parcial" \
  >"$TMP_DIR/dump.out" 2>"$TMP_DIR/dump.err" || rc=$?
rm -f -- "$ENV_TMP"; ENV_TMP=""

NUM="$(sed -n 's/^VERSION_SERVIDOR=\([0-9]\{5,\}\)$/\1/p' "$TMP_DIR/dump.out" | tail -n1)"
[ -n "$NUM" ] && VERSION="$((NUM / 10000)).$((NUM % 10000))"
if [ "$rc" -eq 124 ] || { [ "$rc" -eq 137 ] && [ "$(duracion)" -ge "$TIEMPO_MAX" ]; }; then
  fallar "pg_dump superó el tiempo máximo (${TIEMPO_MAX}s)"
elif [ "$rc" -eq 137 ]; then
  fallar "pg_dump fue detenido a la fuerza antes del tiempo máximo (¿se quedó sin memoria con el tope de 512 MB?)"
elif [ "$rc" -ne 0 ]; then
  fallar "pg_dump terminó con código $rc: $(tail -n 5 "$TMP_DIR/dump.err")"
fi
PARCIAL="$DIR_CURSO/$NOMBRE.parcial"
[ -s "$PARCIAL" ] || fallar "pg_dump no produjo el archivo o está vacío"
info "Servidor PostgreSQL $VERSION · cliente $IMAGEN"

# ------------------------------------------------------------------ 3. validar con pg_restore --list
PASO="validacion"
rc=0
timeout --kill-after=30 600 docker run --rm --init --name "$CONTENEDOR-verificacion" \
  --label riachuelo.respaldo=verificacion --network none \
  --cpus 0.5 --memory 256m --cpu-shares 256 --pids-limit 32 \
  --read-only --tmpfs /tmp:size=16m --cap-drop ALL --security-opt no-new-privileges:true \
  -v "$DIR_CURSO:/salida:ro" \
  "$IMAGEN" pg_restore --list "/salida/$NOMBRE.parcial" \
  >"$TMP_DIR/lista.txt" 2>"$TMP_DIR/lista.err" || rc=$?
[ "$rc" -eq 0 ] || fallar "pg_restore --list no pudo leer el archivo (código $rc): $(tail -n 3 "$TMP_DIR/lista.err")"
TABLAS="$(grep -cE '^[0-9]+; [0-9]+ [0-9]+ TABLE public ' "$TMP_DIR/lista.txt" || true)"
DATOS="$(grep -cE '^[0-9]+; [0-9]+ [0-9]+ TABLE DATA public ' "$TMP_DIR/lista.txt" || true)"
if [ "$TABLAS" -lt "$TABLAS_MIN" ]; then
  fallar "El respaldo tiene $TABLAS tablas (mínimo $TABLAS_MIN, se esperan $TABLAS_ESPERADAS)"
fi
if [ "$TABLAS" -ne "$TABLAS_ESPERADAS" ]; then
  agregar_advertencia "el respaldo tiene $TABLAS tablas y se esperaban $TABLAS_ESPERADAS (¿migraciones nuevas? ajusta RESPALDO_TABLAS_ESPERADAS)"
fi
info "Válido: $TABLAS tablas, $DATOS con datos"

# ------------------------------------------------------------------ 4. guardar, sha256 y retención
PASO="guardado"
DIR_ANIO="$RAIZ_REAL/$ANIO"
mkdir -p -- "$DIR_ANIO"
chmod 700 -- "$DIR_ANIO"
FINAL="$DIR_ANIO/$NOMBRE"
mv -- "$PARCIAL" "$FINAL"
chmod 600 -- "$FINAL"
TAMANO="$(stat -c %s "$FINAL")"
SHA="$(sha256sum "$FINAL" | cut -d' ' -f1)"
printf '%s  %s\n' "$SHA" "$NOMBRE" > "$FINAL.sha256"
chmod 600 -- "$FINAL.sha256"
info "Guardado: $FINAL ($(legible "$TAMANO"), sha256 ${SHA:0:16}…)"

PASO="retencion"
# Se conserva el respaldo más reciente de cada una de las últimas SEMANALES semanas (ISO, lunes a domingo) y, de
# las semanas más antiguas, el último de cada mes hasta MENSUALES meses. Nunca se borra un respaldo de menos de
# 8 días: así varias pruebas manuales en la misma semana no desplazan el historial semanal. Solo se consideran
# archivos con el nombre exacto AAAA/riachuelo_AAAA-MM-DD_HHMM.dump dentro de la raíz.
declare -A CONSERVAR=() MESES=() SEMANAS=()
mapfile -t TODOS < <(find "$RAIZ_REAL" -mindepth 2 -maxdepth 2 -type f -regextype posix-extended \
  -regex '.*/[0-9]{4}/riachuelo_[0-9]{4}-[0-9]{2}-[0-9]{2}_[0-9]{4}\.dump' -printf '%f\t%p\n' | sort -r | cut -f2-)
RECIENTE="$(TZ="$ZONA" date -d '-8 days' '+%Y-%m-%d')"
for f in "${TODOS[@]}"; do
  base="$(basename -- "$f")"
  dia="${base:10:10}"
  mes="${base:10:7}"
  semana="$(date -d "$dia" '+%G-W%V' 2>/dev/null || echo "?")"
  if [[ ! "$dia" < "$RECIENTE" ]]; then
    CONSERVAR["$f"]=1
    SEMANAS["$semana"]=1
  elif [ -n "${SEMANAS[$semana]:-}" ]; then
    :   # esa semana ya tiene su respaldo conservado (el más reciente)
  elif [ "${#SEMANAS[@]}" -lt "$SEMANALES" ]; then
    SEMANAS["$semana"]=1
    CONSERVAR["$f"]=1
  elif [ -z "${MESES[$mes]:-}" ] && [ "${#MESES[@]}" -lt "$MENSUALES" ]; then
    MESES["$mes"]=1
    CONSERVAR["$f"]=1
  fi
done
CONSERVAR["$FINAL"]=1   # el recién creado nunca se borra
for f in "${TODOS[@]}"; do
  [ -n "${CONSERVAR[$f]:-}" ] && continue
  if borrar_dentro "$RAIZ_REAL" "$f"; then
    borrar_dentro "$RAIZ_REAL" "$f.sha256" || true
    BORRADOS=$((BORRADOS + 1))
    info "Retención: borrado ${f#"$RAIZ_REAL"/}"
  fi
done
CONSERVADOS="${#CONSERVAR[@]}"
for d in "$RAIZ_REAL"/[0-9][0-9][0-9][0-9]; do
  [ -d "$d" ] && [ ! -L "$d" ] && rmdir --ignore-fail-on-non-empty -- "$d" 2>/dev/null || true
done
info "Retención: $CONSERVADOS conservados, $BORRADOS borrados ($SEMANALES semanales + $MENSUALES mensuales)"

# ------------------------------------------------------------------ 5. copia fuera del VPS (opcional)
PASO="copia_externa"
if [ -z "$RCLONE_DESTINO" ]; then
  COPIA="omitida"
  agregar_advertencia "sin RESPALDO_RCLONE_DESTINO: la copia está SOLO en el VPS (descárgala con scp)"
elif ! command -v rclone >/dev/null; then
  COPIA="falla"
  agregar_advertencia "RESPALDO_RCLONE_DESTINO está definido pero rclone no está instalado: la copia está SOLO en el VPS"
else
  info "Copiando a $RCLONE_DESTINO/$ANIO/ con rclone"
  if timeout 900 rclone copyto --retries 3 --contimeout 30s --timeout 120s "$FINAL" "$RCLONE_DESTINO/$ANIO/$NOMBRE" 2>"$TMP_DIR/rclone.err" \
     && timeout 120 rclone copyto "$FINAL.sha256" "$RCLONE_DESTINO/$ANIO/$NOMBRE.sha256" 2>>"$TMP_DIR/rclone.err"; then
    COPIA="ok"
  else
    COPIA="falla"
    agregar_advertencia "falló la copia con rclone ($(tail -n 2 "$TMP_DIR/rclone.err" | sanear)): la copia está SOLO en el VPS"
  fi
fi

# ------------------------------------------------------------------ 6. logs de la semana (opcional)
PASO="logs"
if [ "$EXPORTAR_LOGS" = "1" ] && [ -f "$RESPALDO_DIR_SCRIPTS/exportar_logs.sh" ]; then
  if timeout 300 bash "$RESPALDO_DIR_SCRIPTS/exportar_logs.sh" semanal >"$TMP_DIR/logs.out" 2>&1; then
    LOGS="ok"
  else
    LOGS="falla"
    agregar_advertencia "no se exportaron los logs: $(tail -n 2 "$TMP_DIR/logs.out" | sanear)"
  fi
fi

# ------------------------------------------------------------------ 7. registro y aviso
PASO="fin"
TERMINADO=1
DUR="$(duracion)"
escribir_estado "OK" "Respaldo correcto"
TEXTO="$(printf 'Riachuelo: respaldo semanal OK\n%s (%s, %s tablas, %ss)\nPostgreSQL %s · conservados: %s · copia externa: %s' \
  "$NOMBRE" "$(legible "$TAMANO")" "$TABLAS" "$DUR" "$VERSION" "$CONSERVADOS" "$COPIA")"
[ -n "$ADVERTENCIAS" ] && TEXTO="$TEXTO"$'\n'"Advertencias: $ADVERTENCIAS"
avisar_telegram "$TEXTO"
avisar_jira respaldo_ok "fin" "Respaldo correcto${ADVERTENCIAS:+ (advertencias: $ADVERTENCIAS)}" "$ANIO/$NOMBRE" "$(legible "$TAMANO")" "$TABLAS" "$ANIO/$NOMBRE"
COPIA_LOG="copia_externa=$COPIA"
[ "$COPIA" = "ok" ] || COPIA_LOG="$COPIA_LOG (la copia está SOLO en el VPS)"
linea_log "$(ahora_local '%F %T %z') | OK | $ANIO/$NOMBRE | $(legible "$TAMANO") | tablas=$TABLAS | servidor=$VERSION | sha256=$SHA | ${DUR}s | retencion: $CONSERVADOS conservados, $BORRADOS borrados | $COPIA_LOG | logs=$LOGS | aviso=$AVISO_ESTADO | jira=$JIRA_ESTADO"
info "Listo en ${DUR}s. Registro: $RAIZ_REAL/respaldo.log · estado: $RAIZ_REAL/ultimo_estado.json"
