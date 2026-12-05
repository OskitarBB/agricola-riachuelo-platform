# Respaldo semanal automático de la base (VPS)

Cada **domingo a las 03:30 (hora de Lima)** el VPS saca una copia de la base del piloto (Supabase) con `pg_dump`, la
valida, la guarda en `/srv/riachuelo/respaldos/` y avisa por Telegram. Cubre el **SLA-09** (respaldo semanal, pérdida
máxima de 7 días) y, con `probar_restauracion.sh`, el caso de prueba **CP-W68** («restaurar respaldo»).

Por qué hace falta: el plan Free de Supabase **no tiene respaldos** (el panel dice «No backups») y
`docker compose exec web python manage.py respaldo` **no funciona** dentro del contenedor (la imagen no trae `pg_dump`
y su disco es de solo lectura). Aquí `pg_dump` corre en un contenedor efímero de la imagen oficial `postgres:17-alpine`.

## Archivos

| Archivo | Qué es |
|---|---|
| `respaldar.sh` | El respaldo. Lo ejecuta el timer; también se puede correr a mano |
| `probar_restauracion.sh` | Restaura un respaldo en un PostgreSQL de prueba aislado y deja el informe (CP-W68) |
| `exportar_logs.sh` | Guarda comprimidos los logs de la semana de `web` y `worker` (lo llama `respaldar.sh`) |
| `comun.sh` | Funciones compartidas (no se ejecuta solo) |
| `riachuelo-respaldo.service` · `riachuelo-respaldo.timer` | Unidades de systemd: qué ejecutar y cuándo |
| `instalar_respaldo.sh` | Instala, actualiza o quita (`--desinstalar`) las dos unidades |
| `restaurar_en_produccion.md` | Procedimiento **manual** de emergencia para recuperar el piloto |

## Qué hace cada domingo

1. Lee `DATABASE_URL` de `deploy/.env.piloto` **sin mostrarla**: la separa en variables `PG*` dentro de un archivo
   temporal con permisos 600 que se pasa a Docker con `--env-file` (no queda en la línea de comandos ni en `ps`).
2. Levanta un contenedor efímero `riachuelo-respaldo-<fecha>` (`postgres:17-alpine`, `--rm`, 0,5 CPU, 512 MB, sin
   capacidades de Linux, disco de solo lectura salvo la carpeta de salida) que:
   comprueba la versión del servidor y ejecuta
   `pg_dump --format=custom --no-owner --no-privileges --schema=public`.
3. Valida el archivo con `pg_restore --list` en otro contenedor **sin red** y cuenta las tablas (hoy **41**; menos de
   30 = falla; un número distinto de 41 = advertencia).
4. Lo guarda como `/srv/riachuelo/respaldos/AAAA/riachuelo_AAAA-MM-DD_HHMM.dump` (permisos 600, carpetas 700, hora
   de Lima) junto a su `.sha256`.
5. Aplica la retención: conserva los **8 más recientes** (semanales) y, de los más antiguos, el último de cada mes
   durante **3 meses** (mensuales): unos 5 meses hacia atrás con 11 archivos. Solo borra archivos con ese nombre
   exacto dentro de `/srv/riachuelo/respaldos` (comprueba la ruta real; nunca sigue enlaces).
6. Si se configuró `RESPALDO_RCLONE_DESTINO`, copia el archivo fuera del VPS con `rclone`. Si no, lo anota: **la copia
   está solo en el VPS**.
7. Exporta los logs de la semana a `/srv/riachuelo/logs/AAAA-MM-DD.log.gz` (12 semanas). Si esto falla, el respaldo
   no se marca como fallido.
8. Escribe una línea en `respaldos/respaldo.log`, actualiza `respaldos/ultimo_estado.json` y avisa por Telegram
   (resumen si salió bien; paso, motivo y último respaldo bueno si falló).

Dos respaldos no pueden correr a la vez (bloqueo con `flock`; el segundo sale con código 3). Si algo falla, el script
termina con código distinto de 0 y systemd marca la unidad como fallida.

## Qué NO toca

- La base: `pg_dump` solo lee. Nunca restaura sobre Supabase (eso es manual, ver `restaurar_en_produccion.md`).
- Los contenedores `riachuelo-web-1` y `riachuelo-worker-1` (no se reinician), Traefik, OpenClaw, `memory-api`,
  `apuestas-*` ni otros timers.
- Docker: no hay `prune` de ningún tipo. Solo crea y elimina sus propios contenedores efímeros
  (`riachuelo-respaldo-*` y `riachuelo-restauracion-prueba`). La primera vez descarga la imagen `postgres:17-alpine`.
- Nada fuera de `/srv/riachuelo/respaldos`, `/srv/riachuelo/logs` y las dos unidades
  `/etc/systemd/system/riachuelo-respaldo.{service,timer}`.
- No publica puertos. No necesita UFW.

## Instalación (una vez, como root en el VPS)

```bash
# 1. Traer los scripts (en el VPS no se edita código: solo git pull)
cd /srv/riachuelo && git status --short        # debe salir vacío
git pull

# 2. (Opcional, recomendado) Avisos por Telegram: anota el chat de quien recibirá los avisos.
#    El comando lista los chats que escribieron al bot (la persona debe escribirle primero).
cd /srv/riachuelo/deploy && docker compose exec web python manage.py telegram
nano /srv/riachuelo/deploy/.env.piloto
#    agrega al final:  RESPALDO_TELEGRAM_CHAT_ID=<número del chat>
#    (no hace falta actualizar.sh: el respaldo lee el archivo cada vez)

# 3. Descargar la imagen ahora y no a las 03:30
docker pull postgres:17-alpine

# 4. Instalar el timer (se puede repetir sin problema)
bash /srv/riachuelo/deploy/respaldo/instalar_respaldo.sh
```

### Prueba inmediata (hazla el mismo día)

```bash
systemctl start riachuelo-respaldo.service          # tarda segundos o pocos minutos
journalctl -u riachuelo-respaldo -n 50 --no-pager    # debe terminar en «Listo en …s»
ls -la /srv/riachuelo/respaldos/$(date +%Y)/
tail -n 3 /srv/riachuelo/respaldos/respaldo.log
cat /srv/riachuelo/respaldos/ultimo_estado.json

# Probar que se puede restaurar (CP-W68): restaura en un PostgreSQL de prueba aislado y lo elimina al final
bash /srv/riachuelo/deploy/respaldo/probar_restauracion.sh
tail -n 12 /srv/riachuelo/respaldos/pruebas_restauracion.log
```

Si la primera ejecución falla, el mensaje dice el paso (`credenciales`, `pg_dump`, `validacion`…) y el motivo. Lo más
común: `DATABASE_URL` con el puerto 6543 o con comillas, Supabase pausado, o un servidor PostgreSQL 18 (el mensaje
indica qué imagen usar: `RESPALDO_IMAGEN=postgres:18-alpine` en `.env.piloto`).

### Alternativa con cron (si se prefiere a systemd)

No instales las dos cosas a la vez. El cron del VPS usa UTC, así que domingo 03:30 Lima = 08:30 UTC:

```bash
cat > /etc/cron.d/riachuelo-respaldo <<'CRON'
# Respaldo semanal de la base del piloto: domingo 03:30 Lima = 08:30 UTC
30 8 * * 0 root nice -n 10 ionice -c3 bash /srv/riachuelo/deploy/respaldo/respaldar.sh >> /srv/riachuelo/respaldos/cron.log 2>&1
CRON
chmod 644 /etc/cron.d/riachuelo-respaldo
```

Con cron no hay `Persistent=true`: si el VPS está apagado el domingo a esa hora, ese respaldo no se hace.

## Cuándo corre y por qué

`OnCalendar=Sun *-*-* 08:30:00 UTC` = **domingo 03:30 en Lima** (UTC−5, sin horario de verano), con hasta 10 min de
variación (`RandomizedDelaySec`). Se eligió el domingo de madrugada porque:

- el domingo no hay horario de soporte (lunes a sábado 06:00–14:00) y normalmente no hay monitoreo de campo: la base
  está quieta y el respaldo recoge la semana completa;
- queda a más de 27 horas del trabajo pesado del otro sistema del VPS (**lunes 07:00 Lima**), que compite por la
  única vCPU; el lunes temprano es justamente lo que hay que evitar;
- si falla, queda el domingo para reaccionar antes de que empiece la semana de trabajo.

`Persistent=true` hace que, si el VPS estaba apagado a esa hora, el respaldo corra al encender. Para ver el próximo:
`systemctl list-timers riachuelo-respaldo.timer`. Antes de instalar conviene mirar que no coincida con otro timer:
`systemctl list-timers --all` (solo lectura).

## Cómo saber si falló

| Señal | Dónde |
|---|---|
| Mensaje «FALLÓ el respaldo semanal» | Telegram (si se configuró `RESPALDO_TELEGRAM_CHAT_ID`) |
| Línea `| FALLA |` con el paso y el motivo | `tail /srv/riachuelo/respaldos/respaldo.log` |
| `"resultado": "FALLA"` y la fecha de `ultimo_ok` | `cat /srv/riachuelo/respaldos/ultimo_estado.json` |
| Unidad en rojo (`failed`) | `systemctl status riachuelo-respaldo.service` (también con el usuario de auditoría) |
| Detalle completo | `journalctl -u riachuelo-respaldo --since "-8 days" --no-pager` |

**Regla simple:** si `ultimo_ok` tiene más de 8 días, el SLA-09 está en riesgo. Revisar cada lunes (o cuando no llegue
el aviso del domingo). Un respaldo «OK» con «Advertencias» (por ejemplo, sin copia externa) sigue siendo válido.

## Variables (todas opcionales, en `deploy/.env.piloto`)

| Variable | Por defecto | Para qué |
|---|---|---|
| `RESPALDO_TELEGRAM_CHAT_ID` | vacío = sin aviso | Chat que recibe los avisos. Usa el `TELEGRAM_BOT_TOKEN` que ya existe |
| `RESPALDO_RCLONE_DESTINO` | vacío = solo en el VPS | Remoto de rclone, por ejemplo `cifrado:riachuelo` (ver Riesgos) |
| `RESPALDO_SEMANALES` · `RESPALDO_MENSUALES` | 8 · 3 | Retención: el más reciente de cada una de las últimas 8 semanas ISO + el último de cada mes de 3 meses más; nada de menos de 8 días se borra |
| `RESPALDO_JIRA_WEBHOOK_URL` · `RESPALDO_JIRA_WEBHOOK_TOKEN` | vacías = no avisa a Jira | URL y secreto del disparador «Webhook entrante» de la regla de Jira «Respaldo: resultado desde el VPS». Envía `respaldo_ok`, `respaldo_fallido` y `restauracion_fallida` (ver «Aviso a Jira») |
| `RESPALDO_IMAGEN` | `postgres:17-alpine` | Cambiar solo si Supabase pasa a PostgreSQL 18 o más |
| `RESPALDO_TABLAS_ESPERADAS` · `RESPALDO_TABLAS_MIN` | 41 · 30 | Validación (subir el primero si una migración agrega tablas) |
| `RESPALDO_TIMEOUT` | 1800 s (tope 2400) | Tiempo máximo de `pg_dump` |
| `RESPALDO_ESPACIO_MIN_MB` | 500 | No respalda si queda menos espacio libre |
| `RESPALDO_EXPORTAR_LOGS` · `RESPALDO_LOGS_SEMANAS` | 1 · 12 | Exportación de logs (0 = no exportar) |

Estas variables también llegan a los contenedores web y worker (por el `env_file`), que las ignoran.

## Aviso a Jira (incidente automático si falla)

Con `RESPALDO_JIRA_WEBHOOK_URL` y `RESPALDO_JIRA_WEBHOOK_TOKEN` en `deploy/.env.piloto`, cada ejecución llama al webhook
de Jira Automation con un JSON saneado (`evento`, `paso`, `mensaje`, `archivo`, `tamano`, `tablas`, `ultimo_bueno`,
`fecha`). La regla de Jira abre un **INC P2** si llega `respaldo_fallido` o `restauracion_fallida` y comenta en el
ticket de control «Bitácora de respaldos (SLA-09)» si llega `respaldo_ok`; un vigilante semanal abre un INC si no
llegó nada en 8 días (timer que no corrió o VPS apagado). Diseño completo: documentación del proyecto,
`00-contexto/14-soporte-jira-incidentes-sla-y-logs.md` §5.3. La URL y el token se pasan a curl por la entrada estándar
(nunca en la línea de comandos). **Jira responde 200 aunque el token esté mal**: compruébalo en el registro de auditoría
de la regla. Si la llamada falla, el respaldo no se marca como fallido; el log anota `jira=falla`.

## Logs exportados

`exportar_logs.sh [semanal|despliegue|manual]` guarda `/srv/riachuelo/logs/AAAA-MM-DD_HHMM_<motivo>.log.gz` (600) con
`docker compose logs --since 168h --timestamps web worker` y borra los de más de 12 semanas. Lo llaman `respaldar.sh`
(«semanal») y `deploy/actualizar.sh` («despliegue») **antes** de recrear los contenedores, porque al recrearlos Docker
borra sus logs. Buscar un código de soporte: `zgrep <traceId> /srv/riachuelo/logs/*.log.gz`.

## Versión de PostgreSQL

El script consulta `SHOW server_version_num` antes de respaldar y anota la versión en el log y en el JSON (Supabase
usa PostgreSQL 15 o 17). `pg_dump` sirve para servidores de **su misma versión mayor o anteriores** (lee el catálogo
de versiones viejas), pero no para servidores más nuevos. Por eso el cliente 17 respalda bien un servidor 15 o 17; si
el servidor fuera 18 o más, el script se detiene con un mensaje claro en vez de producir un respaldo dudoso.
Para restaurar conviene un servidor de la **misma versión mayor que el original**. Si se restaura en uno anterior
a 17 puede aparecer `unrecognized configuration parameter "transaction_timeout"`: es inofensivo (es un ajuste de
sesión que solo existe en 17).

## Espacio en disco (estimado)

- Base: ≈ 1 KB por foto con su análisis (100 000 fotos ≈ 103 MB, `11-…` §8). El piloto hoy tiene pocos miles de
  registros, así que cada respaldo debería pesar **del orden de 1 a 5 MB** (el formato custom va comprimido). El
  tamaño real queda en `respaldo.log` desde la primera ejecución.
- 11 respaldos conservados: **menos de 60 MB hoy**; con 100 000 fotos, unos 300–500 MB.
- Imagen `postgres:17-alpine`: unos 300 MB, una sola vez.
- Logs: 12 archivos `.log.gz`, normalmente de menos de 5 MB cada uno.

El disco del VPS tiene 48 GB al 50 %: sobra. El script no respalda si quedan menos de 500 MB libres.

## Descargar una copia a la PC

Desde la PC (PowerShell o Git Bash), con el alias del `~/.ssh/config`:

```bash
scp vpsroot:/srv/riachuelo/respaldos/2026/riachuelo_2026-12-06_0330.dump .
scp vpsroot:/srv/riachuelo/respaldos/2026/riachuelo_2026-12-06_0330.dump.sha256 .
# Comprobar que llegó entero (PowerShell): debe coincidir con el .sha256
Get-FileHash -Algorithm SHA256 .\riachuelo_2026-12-06_0330.dump
```

Para ver cuál es el último: `ssh vpsroot 'tail -n 1 /srv/riachuelo/respaldos/respaldo.log'`. Guarda la copia en una
carpeta privada (nunca en un repositorio, ni en el Drive compartido sin cifrar): contiene todos los datos del piloto.

## Riesgos (para que el propietario los apruebe)

1. **Sin copia externa, el respaldo vive en el mismo VPS.** Si se pierde el VPS, se pierden los respaldos. Mitigación:
   descargar una copia por `scp` cada cierto tiempo o configurar `rclone` (idealmente un remoto `crypt` cifrado).
2. **`deploy/desinstalar.sh` borra `/srv/riachuelo` entero, respaldos y logs incluidos.** Antes de ejecutarlo, copiar
   los respaldos fuera.
3. **El respaldo contiene datos personales** (correos, hashes de contraseñas, chats de Telegram, auditoría). Está con
   permisos 600 en una carpeta 700 de root; no compartirlo sin cifrar.
4. **Solo la base.** Las fotos (Cloudinary), el modelo `.onnx` y `deploy/.env.piloto` **no** entran en este respaldo.
   Guardar el `.env.piloto` en un gestor de contraseñas; Cloudinary tiene su propia retención.
5. **Recursos compartidos.** El `pg_dump` usa como máximo 0,5 CPU y 512 MB durante segundos o pocos minutos, de
   madrugada y lejos del lunes 07:00. La imagen nueva ocupa unos 300 MB de disco.
6. **Supabase pausado o credenciales cambiadas** → el respaldo falla y avisa. Si se rota la contraseña de la base, basta
   con actualizar `DATABASE_URL` en `.env.piloto` (el respaldo la lee cada vez).
7. **El aviso de Telegram usa el mismo bot** que los avisos de casos. El chat elegido debe ser de una persona del
   equipo, no de un destinatario de campo.
8. **Pérdida máxima real = 7 días** (lo que pide el SLA-09). Si eso es mucho para el piloto, se puede pasar a diario
   cambiando `OnCalendar` (por ejemplo `*-*-* 08:30:00 UTC`) y subiendo `RESPALDO_SEMANALES`.
9. **Nunca `git clean -x` (ni `-fdx`) en `/srv/riachuelo`:** los respaldos y los logs viven dentro del clon y están en
   `.gitignore`; ese comando los borraría.
10. **Contraseña en `docker inspect`.** Mientras corre el `pg_dump` (segundos), `PGPASSWORD` es visible con `docker inspect`
   solo para root. `PGSSLMODE=require` cifra pero no verifica el certificado; `verify-full` queda como mejora futura.

## Actualizar o quitar

- Tras un `git pull` que cambie los scripts no hay que hacer nada; si cambian el `.service` o el `.timer`, volver a
  ejecutar `bash /srv/riachuelo/deploy/respaldo/instalar_respaldo.sh`.
- Quitar el timer (los respaldos quedan): `bash /srv/riachuelo/deploy/respaldo/instalar_respaldo.sh --desinstalar`.
