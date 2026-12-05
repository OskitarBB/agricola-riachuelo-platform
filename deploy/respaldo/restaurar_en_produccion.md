# Restaurar la base del piloto desde un respaldo (procedimiento MANUAL de emergencia)

> **Advertencia.** Esto cambia la base que usa el piloto. Solo se hace cuando la base actual está perdida o dañada
> (proyecto de Supabase borrado o inaccesible, datos borrados por error, corrupción) y **no hay otra salida**.
> Todo lo registrado entre la fecha del respaldo y el incidente **se pierde** (hasta 7 días, SLA-09).
> **Nunca** se restaura encima de la base en uso: siempre en un **proyecto de Supabase nuevo** y luego se cambia
> `DATABASE_URL`. El proyecto viejo no se borra (queda como evidencia y como plan B).

Meta del SLA-09: servicio restablecido en **≤ 4 horas**. Tiempo estimado de este procedimiento: **1 a 1,5 horas**
(tabla al final). Todo se ejecuta como root en el VPS, salvo lo que dice «en el panel de Supabase».

## 0. Doble confirmación (antes de tocar nada)

1. **Abrir un INC P1** en Jira con el síntoma y la hora de inicio (sirve para medir el SLA-09).
2. **Confirmación 1 — el diagnóstico:** el responsable comprueba que el problema es la base y no otra cosa:
   `cd /srv/riachuelo/deploy && docker compose exec web python manage.py comprobar_bd` y
   `docker compose exec web python manage.py diagnostico --red`. Si Supabase solo está **pausado**, se **reanuda en el
   panel** y no se restaura nada.
3. **Confirmación 2 — la decisión:** una segunda persona del equipo revisa el diagnóstico y aprueba por escrito en el INC
   «restaurar el respaldo `<archivo>` en un proyecto nuevo, aceptando perder lo posterior a `<fecha>`».
   Sin las dos confirmaciones no se sigue.

## 1. Congelar y respaldar el estado actual

```bash
systemctl stop riachuelo-respaldo.timer                  # que no corra un respaldo automático a mitad del proceso
cd /srv/riachuelo/deploy && docker compose stop worker   # que no se generen avisos ni análisis nuevos

# Respaldo de lo que haya ahora (aunque esté dañado: es evidencia y permite recuperar algo después).
# RESPALDO_SEMANALES=100 evita que la retención borre respaldos viejos durante la emergencia.
RESPALDO_SEMANALES=100 bash /srv/riachuelo/deploy/respaldo/respaldar.sh || echo "Sin respaldo del estado actual (base inaccesible): anotarlo en el INC"

# Copia de las variables actuales (contiene secretos: carpeta 700 de root, nunca a git)
cp /srv/riachuelo/deploy/.env.piloto /srv/riachuelo/respaldos/env.piloto.antes-restauracion
chmod 600 /srv/riachuelo/respaldos/env.piloto.antes-restauracion
# Tiene secretos: al cerrar el INC de la restauración, bórrala con  shred -u /srv/riachuelo/respaldos/env.piloto.antes-restauracion
```

## 2. Elegir el respaldo y comprobarlo

```bash
tail -n 15 /srv/riachuelo/respaldos/respaldo.log          # los OK, con fecha, tablas y sha256
ARCHIVO=/srv/riachuelo/respaldos/2026/riachuelo_2026-12-06_0330.dump   # ← el elegido (anterior al daño)
bash /srv/riachuelo/deploy/respaldo/probar_restauracion.sh "$ARCHIVO"  # sha256, restauración de prueba y conteos
```

Debe terminar en «Resultado: OK». Anota en el INC el archivo y los conteos de filas del informe (sirven para comparar
al final). Si dice FALLA, probar con el respaldo anterior.

## 3. Crear el proyecto nuevo (en el panel de Supabase)

1. Proyecto nuevo, por ejemplo `riachuelo-piloto-r1`, en **São Paulo (sa-east-1)**, en la misma cuenta u organización
   del piloto. Contraseña de la base **solo letras y números, ≥ 24 caracteres** (guardarla en el gestor de contraseñas).
2. Comprobar que su PostgreSQL es de la **misma versión mayor** que la del respaldo (`version_servidor` en
   `respaldo.log`/`ultimo_estado.json`; en el panel: Settings → Infrastructure).
3. Aplicar la configuración manual de `simdpcvar-documentacion/00-contexto/11-base-de-datos-supabase.md` §4: Data API
   desactivada (o `public` fuera de *Exposed schemas*), SSL obligatorio, sin altas en Auth, **sin crear tablas**.
4. Copiar la cadena **Connect → Direct → Session pooler (puerto 5432)**. No usar el 6543.

## 4. Restaurar en el proyecto nuevo

Las credenciales van en un archivo temporal con permisos 600, no en la línea de comandos:

```bash
umask 077
nano /srv/riachuelo/respaldos/.restaurar.env
#   PGHOST=aws-0-sa-east-1.pooler.supabase.com
#   PGPORT=5432
#   PGUSER=postgres.<ref-del-proyecto-NUEVO>
#   PGPASSWORD=<contraseña del proyecto NUEVO>
#   PGDATABASE=postgres
#   PGSSLMODE=require

# 4.1 Comprobar que es el proyecto NUEVO y que está vacío (debe responder 0)
docker run --rm --env-file /srv/riachuelo/respaldos/.restaurar.env postgres:17-alpine \
  psql -XAt -c "SELECT count(*) FROM pg_tables WHERE schemaname = 'public'"
```

**Si responde algo distinto de 0, PARA:** probablemente es la base del piloto o un proyecto equivocado.
Revisa `PGUSER` (la ref) antes de seguir.

```bash
# 4.2 Restaurar (minutos con el tamaño actual)
docker run --rm --name riachuelo-restauracion-produccion \
  --env-file /srv/riachuelo/respaldos/.restaurar.env \
  -v "$ARCHIVO:/respaldo/archivo.dump:ro" postgres:17-alpine \
  pg_restore --no-owner --no-privileges -d postgres /respaldo/archivo.dump
# Errores aceptables: «schema "public" already exists» y, si el servidor es anterior a 17,
# «unrecognized configuration parameter "transaction_timeout"». Cualquier otro error: anotar y revisar.

# 4.3 Comprobar las tablas (41 hoy)
docker run --rm --env-file /srv/riachuelo/respaldos/.restaurar.env postgres:17-alpine \
  psql -XAt -c "SELECT count(*) FROM pg_tables WHERE schemaname = 'public'"

# 4.4 Borrar el archivo de credenciales
shred -u /srv/riachuelo/respaldos/.restaurar.env
```

## 5. Apuntar la plataforma al proyecto nuevo

```bash
nano /srv/riachuelo/deploy/.env.piloto
#   DATABASE_URL=postgresql://postgres.<ref-NUEVA>:<contraseña-NUEVA>@aws-0-sa-east-1.pooler.supabase.com:5432/postgres
bash /srv/riachuelo/deploy/actualizar.sh
```

`actualizar.sh` reinicia web y worker; al arrancar, `migrate` vuelve a aplicar RLS y el `REVOKE` a `anon` y
`authenticated` (no hay migraciones pendientes si el código es el mismo) y al final corre el `diagnostico`.

## 6. Verificar

1. `curl -s https://monitoreo.agricolariachuelo.org/api/v1/health` → `{"status":"UP"}`.
2. `cd /srv/riachuelo/deploy && docker compose ps` → web *healthy*, worker *Up*.
3. `docker compose exec web python manage.py diagnostico --red` sin errores (RLS, trigger, permisos, TLS).
4. Entrar a la web con una cuenta real; revisar Panel, bandeja y un caso. Comparar los conteos con el informe del paso 2.
5. En la app: sincronizar un celular. Lo que los celulares **aún no habían subido** se sube solo (los ID son
   idempotentes); lo que ya estaba subido después de la fecha del respaldo **se perdió** y hay que registrarlo en el INC.
   Las fotos de esos días siguen en Cloudinary, pero sin registro en la base.

## 7. Volver a la normalidad

```bash
systemctl start riachuelo-respaldo.service && journalctl -u riachuelo-respaldo -n 30 --no-pager   # respaldo del proyecto nuevo
systemctl start riachuelo-respaldo.timer
```

- Restringir la red del proyecto nuevo a la IP del VPS (pendiente conocido) y revisar UptimeRobot.
- Cerrar el INC con: hora de inicio, hora de servicio restablecido, respaldo usado y datos perdidos (evidencia SLA-09).
- El proyecto viejo se conserva al menos 30 días; luego se decide si se borra.
- Si se arrepienten antes de usar el nuevo: restaurar `respaldos/env.piloto.antes-restauracion` a
  `deploy/.env.piloto` y `bash deploy/actualizar.sh`.

## Tiempo estimado frente a la meta (≤ 4 h)

| Paso | Tiempo |
|---|---|
| 0. Diagnóstico y doble confirmación | 15–30 min |
| 1. Congelar y respaldar lo actual | 5 min |
| 2. Elegir y probar el respaldo | 5 min |
| 3. Proyecto nuevo y su configuración | 15–20 min |
| 4. Restaurar y comprobar | 5–15 min (base de pocos MB; más si crece) |
| 5. Cambiar `DATABASE_URL` y `actualizar.sh` | 5 min |
| 6. Verificar | 15–20 min |
| **Total** | **≈ 1 a 1,5 h** |

El mayor riesgo para las 4 horas no es técnico: es que nadie con acceso root y al panel de Supabase esté disponible.
Ensayar este procedimiento una vez (con un proyecto de prueba, nunca con el del piloto) y anotar el tiempo real.
