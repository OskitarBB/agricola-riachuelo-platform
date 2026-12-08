# Reporte de avance (Maestro Web §23.2)

**Tareas:** T-W00 a T-W19 (web completa) y API `/api/v1` de la app (Maestro App v2.0 §15) · **Fecha:** 05/10/2026
· **Avance estimado:** ~90 % (falta lo que depende de credenciales y datos reales, ver «Preguntas abiertas»).

## Qué hice

- **Modelo de datos completo** (Anexo B) en 8 apps: cuentas, campo, monitoreo, evidencias, ia, revisión,
  notificaciones y auditoría. Incluye migraciones, admin `/gestion/` (Anexo G.1) y, en Supabase, RLS en todas las
  tablas y REVOKE a `anon`/`authenticated` después de cada `migrate`.
- **API de la app** `/api/v1` (§15): registro, login con celular, refresh con rotación y lista negra, logout, perfil,
  cambio y pedido de contraseña, bootstrap de catálogos, sincronización idempotente (sesiones, pasadas,
  secuencias, incidencias), ticket firmado de Cloudinary y confirmación de fotos con verificación de firma.
  También acepta el formato multipart de la app actual (ADR-W-003). Los errores siguen `ApiErrorBody` con
  `traceId`. JWT y `X-Device-Id`; un celular revocado queda bloqueado en cualquier llamada.
- **Web de revisión** (Anexo D): ingreso con bloqueo por intentos, cambio de contraseña obligatorio, panel con
  indicadores, bandeja HTMX con refresco cada 15 s, caso con visor (zoom, arrastre, pellizco, pantalla completa,
  cajas de la IA, foto original), decisión y corrección con historial, mapa Leaflet, plano de hileras, sesiones con
  galería, reportes CSV, avisos, estado de la IA, usuarios, celulares, destinatarios y auditoría.
- **Diseño**: paleta de la app (verde y dorado), tipografía Inter local y logo de Agrícola Riachuelo. Incluye
  pantalla de carga al ingresar, barra de progreso, transiciones entre vistas (View Transitions), animaciones de
  entrada y contadores. También botones con onda y sonido (se pueden silenciar), avisos flotantes y diálogos de
  confirmación propios. Es responsive en PC (1440), tablet (1024) y celular (390): las tablas pasan a tarjetas y
  el menú a barra horizontal.
- **Actividad en vivo** (ADR-W-002): ingresos desde la app, cuentas nuevas, sesiones sincronizadas o cerradas,
  casos nuevos y decisiones. Aparecen en la campana, el panel y los avisos con sonido, y el contador de pendientes
  se actualiza.
- **worker_ia**: cola con `SELECT … FOR UPDATE SKIP LOCKED`, reintentos con espera y recuperación de tareas
  trabadas. Encola las fotos que quedaron sin tarea y recarga el detector si cambia el modelo activo. Hay tres
  detectores: `simulado`, `onnx` (YOLOv8/11 con NMS, o YOLO26/v10 end2end; con letterbox y recortes) y `yolo`
  (ultralytics). Los avisos de WhatsApp van por plantilla Cloud API o se imprimen en consola.
- **Errores por consola**: una línea por petición con `traceId` (LENTA si pasa 1,5 s), errores de la API con su
  código, errores del navegador reenviados al servidor, resumen al arrancar, chequeos de Django
  (`riachuelo.E00x/W00x`) y el comando `python manage.py diagnostico [--red]`.
- **Cloudinary simulado** para desarrollo (ADR-W-001) y **datos de demostración**: 3 lotes, 576 fotos, casos en
  todos los estados, avisos enviados y con error, y una tarea con error.
- **Arranque en Windows** con `iniciar.bat` (crea `.venv`, `.env` con clave, migra, carga la demo, revisa la
  configuración y abre el worker y la web), además de `scripts/iniciar.sh`.

## Archivos creados o modificados

Todo el repositorio, salvo `.gitignore` (actualizado). Lo principal: `config/`, las 8 apps de dominio, `api/`,
`web/` (vistas, plantillas, `static/web/{app.css, app.js, caso.js, mapa.js, iconos.svg, vendor/, sonidos/, img/,
fuentes/}`), `ia/inference/`, `simulador/`, `diagnostico/`, `docs/`, `scripts/`, `iniciar.bat`, `.env.example`,
`requirements*.txt`, `README.md`, `AGENTS.md` y `CLAUDE.md`.

## Migraciones

Iniciales en todas las apps, más `auditoria/0003_tabla_cache.py`, que crea la tabla de caché en la misma base.
`makemigrations --check` no detecta cambios.

## Pruebas

| Comando | Resultado |
|---|---|
| `python manage.py check` | sin observaciones |
| `python manage.py check --deploy` (configuración piloto) | solo `riachuelo.W005`: faltan los pesos del modelo |
| `python manage.py makemigrations --check --dry-run` | No changes detected |
| `python manage.py test` en PostgreSQL 16 | **128 pruebas OK**: 66 de referencia del Anexo F + 30 de la API + 11 de IA/ONNX/worker + 6 del simulador + 15 extras |
| `python manage.py test` en SQLite | 128 OK (3 omitidas: RLS y concurrencia, solo PostgreSQL) |
| `medir_rendimiento` con 100 000 fotos sintéticas | bandeja 45–61 ms (6 consultas), caso 103 ms, mapa 268 ms con 5 000 puntos, plano 18 ms, panel 15 ms |

Las pruebas extras también verifican W-01 (sin recursos externos), W-17 (sin JavaScript en línea), que todos los
íconos usados existan en el sprite y que los estáticos referenciados existan.

## Capturas o evidencia

`docs/img/web/`: ingreso, panel, bandeja, caso (PC y celular), validación 422, atajos, mapa, plano, usuarios,
tablet y actividad en vivo. La sesión creada por la «app simulada» aparece en la web junto con su caso. También
se probó el flujo completo por HTTP contra la laptop: login → bootstrap → sesión → pasada → secuencia → ticket →
subida → confirmación → worker → caso → decisión → aviso.

## Supuestos (W-04)

1. **Acciones de auditoría nuevas**: `INGRESO_APP`, `CUENTA_REGISTRADA`, `SESION_RECIBIDA`, `SESION_CERRADA`,
   `PASADA_RECIBIDA`, `CAPTURA_CONFIRMADA` y `CONTRASENA_CAMBIADA_APP`. Alimentan la actividad en vivo.
2. **Código `NOT_FOUND`** (404) para `GET /captures/{id}` inexistente, que el contrato no define.
3. **Rutas nuevas**: `/actividad/` (permiso `dashboard.ver`), `/diagnostico/error-cliente/` (CSRF, máximo 30 por
   minuto por IP) y `/dev/…` (solo dev: Cloudinary simulado).
4. **Contraseña de las cuentas demo** `Demo2026`, igual a la del backend simulado de la app (el Anexo G decía
   `Demo2026!`).
5. **Subida multipart** de la app v1 aceptada de forma transitoria (ADR-W-003).
6. **Coordenadas, segmentos y marcadores del piloto son ficticios** hasta recibir los reales.
7. HSTS solo para el dominio de la plataforma: se silenciaron `security.W005` y `W021` porque otros subdominios
   del dominio de Hostinger pueden no tener HTTPS.
8. `MODEL_PATH` relativo se resuelve desde la carpeta del proyecto.

## Preguntas abiertas (lo que falta para el 100 %)

| Necesito | Para qué |
|---|---|
| `DATABASE_URL` de Supabase (Session pooler, puerto 5432) | Pasar de SQLite o PostgreSQL local a la base del piloto. `migrate` aplica RLS solo |
| `CLOUDINARY_URL` y crear las transformaciones `miniatura` y `revision` | Fotos reales firmadas (`diagnostico --red` las prueba) |
| WhatsApp Cloud API: token permanente, phone number ID, versión de Graph y plantilla `caso_confirmado` aprobada (6 parámetros) | Envío real de avisos |
| Pesos YOLO entrenados (`best.pt` o `.onnx`), clases en orden, `imgsz`, umbrales y si conviene recortes | Activar `IA_DETECTOR=onnx` |
| Contornos GeoJSON reales de los lotes y códigos reales de segmentos y marcadores | Mapa y plano exactos |
| Números de los destinatarios con consentimiento | Avisos del piloto |
| Datos del hosting (VPS o Python en Hostinger) | Despliegue con gunicorn y el worker como servicio |

## Riesgos o deuda

- La app debe migrar al ticket v2.0 antes del piloto con 3 celulares. En multipart cada foto (unos 4 MB) pasa por
  el servidor.
- Detector `yolo` (ultralytics) tiene licencia AGPL-3.0 (R-A6): se recomienda `onnx`.
- En SQLite la web y el worker comparten un archivo: sirve para la vista previa, no para el piloto.
- Los maestros (`MAESTRO_WEB.md` y `MAESTRO_APP_MOVIL.md`) deben copiarse a `docs/` desde el proyecto.

---

## Actualización 05/10/2026 — Arquitectura de datos y seguridad de la base

- **Qué hice.** Escribí `docs/ARQUITECTURA_DATOS.md`: qué va en Supabase, Cloudinary y el servidor; modelo de 38
  tablas con diagrama; correspondencia con el capítulo X del informe; integridad; seguridad en capas; casillas del
  panel de Supabase y de Cloudinary; capacidad medida; respaldo y retención. Además:
  - CHECK de estados y rangos en 17 modelos (`config/restricciones.py`, migraciones `0002_restricciones_check`);
  - trigger de auditoría de solo inserción (`auditoria/migrations/0004`);
  - revocaciones ampliadas a la Data API;
  - comandos `respaldo` y `mantenimiento`;
  - chequeos nuevos en `diagnostico` (TLS, trigger, CHECK, espacio).
  - ADR-W-004.
- **Migraciones.** `0002_restricciones_check` en cuentas, campo, monitoreo, evidencias, ia, revision y
  notificaciones, y `auditoria/0004_auditoria_solo_insercion`.
- **Pruebas.** 131 OK en PostgreSQL y 131 OK en SQLite (5 omitidas, solo para PostgreSQL). Se verificó que el
  respaldo de `respaldo` se restaura con `pg_restore` y conserva datos y trigger. Con 100 000 fotos la base mide
  unos 103 MB.
- **Supuestos.** El usuario de conexión sigue siendo el dueño de las tablas (`postgres`, Maestro §28.4). Un rol
  dedicado queda como mejora futura. La vía de mantenimiento de la auditoría solo la usa `sembrar_demo` en dev.
- **Pendiente recordado.** Pasar el detector de `simulado` a `onnx` cuando llegue el modelo YOLO entrenado (pesos,
  clases, `imgsz`, umbrales). Los pasos están en `ia/inference/weights/LEEME.md`.


---

## Actualización 05/10/2026 — Alta de cuentas desde la web y tipos de cuenta (ADR-W-005)

- **Qué hice.** En **Administración → Usuarios** agregué «Nueva cuenta»: el administrador crea cuentas activas con
  contraseña temporal (se muestra una vez, con botón «Copiar») y cambio obligatorio al primer ingreso. Primero se
  elige el tipo: **Plataforma web** (especialista, supervisor y/o administrador) o **App móvil** (operador de
  campo). Se agregó la tarjeta «Reglas de las cuentas». Las reglas se aplican en el servidor
  (`cuentas.services.validate_roles`): «Operador de campo» va solo y no se combina con roles de la web, también al
  aprobar solicitudes y al cambiar roles. El login explica cómo se obtiene una cuenta. La pantalla de cambio de
  contraseña rotula «Contraseña temporal» cuando corresponde. Django Admin ya no crea usuarios (W-03).
- **Archivos.** `cuentas/services.py` (`validate_roles`, `account_kind`, `create_account`,
  `_generate_temporary_password`), `cuentas/validators.py` (`PHONE_RE` compartido), `cuentas/admin.py`,
  `api/v1/serializers.py` (usa `PHONE_RE`), `web/forms.py` (`NuevaCuentaForm`), `web/views.py`
  (`usuario_nuevo`), `web/urls.py`, `web/messages.py`, `web/templates/web/usuarios.html`, `login.html`,
  `cambiar_contrasena.html`, `web/static/web/app.js`, `app.css`, pruebas y `docs/adr/ADR-W-005`.
- **Migraciones.** Ninguna (usa `users`, `user_roles` y `audit_events`).
- **Pruebas.** `check` sin problemas, `makemigrations --check` sin cambios y **149 pruebas OK** en PostgreSQL
  (16 nuevas: alta web y app, roles mezclados, correo repetido o pendiente, permisos, primer ingreso con la temporal,
  Django Admin). Revisión en navegador a 1440 px y 390 px sin errores de consola.
- **Supuestos (W-04).** Ruta `/administracion/usuarios/nueva/`, acción de auditoría `CUENTA_CREADA` y textos nuevos
  definidos en esta entrega a pedido del equipo; deben pasar al Maestro Web en su próxima versión.
- **Preguntas abiertas.** ¿El aviso de privacidad debe aceptarse también en la web para las cuentas creadas por el
  administrador? (En la app se acepta al registrarse.)

---

## Actualización 07/10/2026 — Gestión de catálogos desde la web (ADR-W-006)

- **Qué hice.** Nueva sección **Administración → Catálogos** para administrador y supervisor (permiso
  `catalogos.gestionar`):
  - lotes con conteos, alta y edición;
  - hileras en bloque con segmento de hilera completa y marcadores de inicio y fin;
  - «Completar hileras sin segmento»;
  - por hilera: plantas, segmentos (alta, edición en línea, «Dividir en segmentos» con vista previa) y marcadores
    (alta y edición, posición, segmento, coordenadas opcionales);
  - desactivar y reactivar en cascada; nunca se borra.
  Reglas en `campo/services.py` (IDs generados y no reutilizados, rangos, solapes, códigos únicos, auditoría). El
  bootstrap de la app filtra segmentos y marcadores inactivos; el plano dibuja solo segmentos activos y conserva el
  conteo de casos; Django Admin ya no borra catálogos.
- **Archivos.** `campo/models.py`, `campo/migrations/0003_catalogo_activo.py`, `campo/services.py` (nuevo),
  `campo/admin.py`, `campo/tests/test_catalogos.py` (nuevo), `api/v1/views.py` (bootstrap), `api/tests/test_api.py`,
  `web/permissions.py`, `web/forms.py`, `web/views.py`, `web/urls.py`, `web/queries.py`, `web/messages.py`,
  `web/templates/web/base.html`, `catalogos.html`, `catalogo_lote.html`, `catalogo_hilera.html`,
  `web/static/web/app.js`, `app.css`, `web/tests/test_views.py`, `docs/adr/ADR-W-006`, `docs/INTEGRACION_APP.md`.
- **Migraciones.** `campo/0003_catalogo_activo` (dos columnas `active` con valor por defecto true; sin tablas nuevas).
- **Pruebas.** `check` sin problemas, `makemigrations --check` sin cambios, **170 pruebas OK** en PostgreSQL y en
  SQLite (21 nuevas: IDs y choques con inactivos, alta en bloque, validaciones, división, cascadas, auditoría,
  bootstrap sin inactivos y con `catalogVersion` nuevo, sincronización con catálogo desactivado, permisos, plano,
  Django Admin). La bandeja sigue en 6 consultas. Revisión en navegador a 1440 px y 390 px, sin errores de consola
  ni desplazamiento horizontal.
- **Decisiones del equipo (sección 10 del traspaso).** Editan administrador y supervisor; el contorno del lote sigue
  en `/gestion/`; la importación CSV queda para cuando lleguen los marcadores reales.
- **Supuestos (W-04).** Códigos automáticos: segmento completo «Hxx completa», marcadores «Hxx inicio» y «Hxx fin»;
  al dividir, «Hxx S{i}», «Hxx S{i} inicio» (INICIO el primero, INTERMEDIO los demás) y «Hxx fin».

---

## Actualización 08/10/2026 — Herramientas para entrenar y activar el modelo YOLO

- **Qué hice.** Herramientas para pasar de fotos etiquetadas a un `modelo.onnx` listo para el worker, sin cambiar el
  contrato del worker ni la base:
  - `tools/ia/entrenar_yolo_colab.ipynb`: entrenamiento en Google Colab (GPU T4) con datos en Google Drive, reanuda
    si Colab se desconecta, exporta a ONNX y verifica.
  - `tools/ia/cortar_mosaicos.py`: junta datasets propios y públicos, renombra clases, divide train/val/test por
    grupo (secuencia) y corta recortes de 1280 px con la misma rejilla del worker (`ia.inference.onnx.tiles`).
  - `tools/ia/verificar_onnx.py`: analiza fotos completas con `DetectorOnnx.analizar_imagen` (el mismo código del
    worker), mide aciertos por foto y por caja, barre umbrales, mide tiempos e imprime la configuración para
    `/gestion/` con el sha256.
  - `python manage.py exportar_dataset --modo fotos|revisados`: baja fotos del piloto (orientadas, sin EXIF) para
    etiquetar y, en modo revisados, convierte las decisiones del especialista en etiquetas (confirmado → cajas de la
    IA menos las rechazadas; confirmado sin cajas → foto sin etiqueta para dibujarla; descartado → negativa). Solo
    lectura.
  - `ia/inference/onnx.py`: `analyze()` ahora delega en `analizar_imagen(img)` (mismo comportamiento) para que la
    verificación fuera del servidor use exactamente el código de producción.
- **Archivos.** `ia/inference/onnx.py`, `ia/management/commands/exportar_dataset.py` (nuevo),
  `ia/tests/test_exportar_dataset.py` (nuevo), `tools/ia/` (nuevo: LEEME.md, cortar_mosaicos.py, verificar_onnx.py,
  entrenar_yolo_colab.ipynb).
- **Migraciones.** Ninguna.
- **Pruebas.** `check` sin problemas, `makemigrations --check` sin cambios, **174 pruebas OK** (4 nuevas). Verificado
  con Ultralytics 8.4: YOLO26n exportado a ONNX con salida cruda (1, 84, 8400) da las mismas cajas que Ultralytics
  (±4 px); la salida sin NMS (1, 300, 6) también se lee. Un modelo de 2 clases entrenado con datos sintéticos pasó
  por cortar_mosaicos → entrenamiento → ONNX → verificar_onnx con 12 recortes por foto de 4000 × 3000 (unos 0,75 s
  por foto en 2 núcleos).
- **Dependencias (W-21).** Ninguna nueva en la plataforma. Ultralytics, onnx y onnxslim solo se instalan en Colab
  (entrenamiento); el worker sigue con onnxruntime y numpy.
- **Supuestos (W-04).** Clases de la v1: `chanchito_blanco`, `melaza_fumagina` (en ese orden). Tiling de producción
  `{"tile": 1280, "overlap": 0.2}`.

---

## Actualización 08/10/2026 (tarde) — v1.3: cuentas, alertas automáticas de la IA, mapa satelital y «Ubicar plaga» (ADR-W-007)

- **Qué hice.**
  - **Usuarios → Editar** (solo administrador): nombre, correo de ingreso, celular, código y asignar contraseña
    (con «cambiarla al ingresar»). Cambiar correo o contraseña cierra la sesión de la app. En `/gestion/` esos campos
    quedan de solo lectura.
  - **Alertas**: estados `CONFIRMADO_POR_IA` (la IA confirma sola si alguna caja alcanza el umbral del modelo y se
    avisa por WhatsApp sin esperar al especialista) y `POSIBLE_PLAGA` (decisión del especialista, sin WhatsApp).
    Umbral `auto_confirm_threshold` por modelo en `/gestion/` → Modelos de IA, **vacío = apagado**. La bandeja abre
    en «Por revisar» (pendientes + confirmados por IA); panel, tablero, plano, mapa y atajos (P) actualizados.
  - **Mapa satelital** del fundo (Esri World Imagery + nombres, OSM como alternativa), centrado en
    14°01'40.1"S 75°41'57.2"W: lotes sombreados con área y perímetro, hileras, puntos con nombre, medir distancias y
    distancia entre lotes. Administrador y supervisor dibujan contornos, marcan inicio y fin de hileras (pasa sola a
    la siguiente) y colocan puntos.
  - **API** `GET /api/v1/mobile/pest-reports` para «Ubicar plaga» y acceso del especialista a la app solo para eso
    (las rutas de monitoreo le responden 403).
- **Archivos.** `cuentas/services.py`, `cuentas/models.py`, `cuentas/admin.py`, `cuentas/tests/test_editar_cuentas.py`
  (nuevo), `revision/models.py`, `revision/services.py`, `revision/tests/test_alertas_ia.py` (nuevo), `ia/models.py`,
  `notificaciones/models.py`, `notificaciones/services.py`, `notificaciones/whatsapp.py`, `campo/models.py`,
  `campo/services.py`, `campo/tests/test_mapa_satelital.py` (nuevo), `api/permissions.py` (nuevo), `api/v1/views.py`,
  `api/v1/urls.py`, `api/tests/test_ubicar_plaga.py` (nuevo), `web/views.py`, `web/urls.py`, `web/forms.py`,
  `web/queries.py`, `web/messages.py`, `web/templatetags/web_tags.py`, plantillas `usuario_editar.html` (nueva),
  `usuarios.html`, `mapa.html`, `dashboard.html`, `plano.html`, `partials/panel_decision.html`, `web/static/web/mapa.js`,
  `caso.js`, `app.css`, `config/settings.py`, `.env.example`, `deploy/env.piloto.plantilla`, `docs/adr/ADR-W-007`,
  `docs/INTEGRACION_APP.md`.
- **Migraciones.** `campo/0004_puntos_del_fundo` (tabla `points_of_interest`), `ia/0003_umbral_auto_y_estados_v13`
  (columna `auto_confirm_threshold`, CHECK), `revision/0003_estados_ia_y_posible_plaga` y
  `notificaciones/0003_aviso_confirmado_por_ia` (`review` nulo, tipo de aviso nuevo, CHECK actualizados).
- **Pruebas.** `check` sin problemas, `makemigrations --check` sin cambios, **203 pruebas OK** (29 nuevas). La bandeja
  sigue en 6 consultas. Probado en navegador (Playwright, 1440 px y 390 px): dibujar contorno, marcar hilera con paso
  automático a la siguiente, colocar punto, medir y distancia entre lotes, sin errores de JavaScript ni desplazamiento
  horizontal (las teselas no cargan en el entorno de prueba por no tener internet).
- **Dependencias (W-21).** Ninguna nueva. Teselas externas: Esri World Imagery (sin clave, con atribución).
- **Supuestos (W-04).** Alertas visibles en la app: confirmados (IA y especialista), posibles plagas y casos en
  revisión; «Posible plaga» no envía WhatsApp; el supervisor sigue sin app.


## v1.3.1 — 09/10/2026 · Triage de la IA, limpieza de fotos y miniaturas (ADR-W-008)

- **Qué se hizo.**
  - **Miniaturas**: las URLs firmadas llevan el tamaño en la propia URL (`c_limit,w_400,q_auto` y `w_1600`); ya no
    dependen de las transformaciones con nombre de Cloudinary (las de antes respondían 400 y quedaron en la caché).
  - **Triage en tres franjas**: `model_configs.review_threshold` (nuevo) y `auto_confirm_threshold`. Debajo del umbral
    de revisión la tarea queda `DESCARTADO_POR_IA` y no se abre caso; en medio, el especialista; desde el umbral
    automático, «Confirmado por IA». Comando `python manage.py aplicar_triage --revision 0.50 --auto 0.85 [--simular]`.
  - **Limpieza de fotos** (solo administrador): «Eliminar sesión» en Sesiones y Administración → Limpieza de fotos
    (descartadas por la IA de más de N días). Borra base, Cloudinary (con reintento del worker) y avisa a los
    celulares por `GET /api/v1/mobile/deleted-captures`; lo borrado responde 410 si un celular intenta subirlo.
  - **Avisos**: con WhatsApp en modo consola se ve «Simulado (no enviado)».
- **Migraciones.** `ia/0004_triage_tres_franjas` (columna `review_threshold`, estado `DESCARTADO_POR_IA`, CHECK) y
  `evidencias/0003_fotos_eliminadas` (tablas `deleted_captures` y `deleted_sessions`).
- **Pruebas.** `check` sin problemas, `makemigrations --check` sin cambios, **223 pruebas OK** (20 nuevas). Con la app
  0.5.1: jest 144, simulado 9/9, red local 9/9, integración 32/32 (2 pasos nuevos de limpieza).
- **Cambio de regla.** R-11 / RN-09: la evidencia se puede borrar solo con la limpieza del administrador (ADR-W-008).


## v1.3.2 — 09/10/2026 · Página «Descartadas por la IA»

- **Qué se hizo.** Las fotos que la IA descarta (indicio débil bajo el umbral de revisión, o sin indicios) ya se ven
  en la web: Casos → pestaña **«Descartadas por la IA»** (`/casos/descartadas-ia/`, permiso `bandeja.ver`). Una fila
  por foto sin caso, con miniatura, resultado, ubicación, fecha y confianza máxima; filtros por resultado, lote, fechas
  y orden. Al abrir la foto se ve la confianza frente al umbral de revisión y el botón «Abrir caso para revisión» para
  rescatar un falso negativo (la foto sale de la lista al tener caso). Los contadores «Sin indicios» y «Descartado por
  la IA» del panel enlazan a la lista filtrada. La bandeja principal muestra debajo de los casos la franja
  **«Descartadas por la IA»** (total y últimas 8 miniaturas, con los filtros de lote y fechas), cargada aparte con HTMX
  para que la bandeja siga en 6 consultas; y el filtro «Estado» tiene la opción «Descartadas por la IA».
- **Migraciones.** Ninguna. **API de la app.** Sin cambios: «Ubicar plaga» sigue mostrando solo confirmados,
  posibles plagas y casos en revisión.
- **Pruebas.** `check` sin problemas, `makemigrations --check` sin cambios, **231 pruebas OK** (8 nuevas). La bandeja
  sigue en 6 consultas.


## v1.3.3 — 09/10/2026 · La IA decide por lugar con las dos cámaras (ADR-W-009)

- **Qué se hizo.** Las dos fotos de una secuencia (mismo lugar) se deciden juntas con la regla «basta una cámara»:
  un solo caso por lugar, anclado en la foto de mayor confianza; si la otra cámara llega después y ve más, pasa a ser
  la principal y puede confirmar el caso. Las dos bajas → el lugar se descarta. Una sola foto → tres franjas como
  antes. La foto de la otra cámara no sale sola en «Descartadas por la IA», no la borra la limpieza y su página lleva
  al caso del lugar; el caso muestra qué vio la IA en la otra cámara. `aplicar_triage` une los casos pendientes
  duplicados de un mismo lugar.
- **Migraciones.** Ninguna. **App.** Sin cambios.
- **Pruebas.** `check` sin problemas, `makemigrations --check` sin cambios, **239 pruebas OK** (8 nuevas).


## v1.4.1 — 30/10/2026 · Pulido de interfaz (solo `web/static/web/app.css`)

- **Qué se hizo.** Una pasada de pulido sobre los estilos comunes, así que mejoran las 26 pantallas sin tocar
  plantillas, JavaScript ni lógica. Los colores de estado no cambian (W-12).
  - **Tipografía:** títulos y etiquetas de los indicadores en líneas parejas (`text-wrap: balance`) y párrafos sin
    una palabra suelta al final (`pretty`). Cifras del mismo ancho en tablas, insignias, paginación y pies de foto.
    Las listas desplegables con texto largo terminan en «…».
  - **Superficies:** radios concéntricos en el panel de actividad (18 px) y en el filtro de periodo del panel
    (20 px). Borde interior tenue en las fotos de la galería y de «Descartadas por la IA».
  - **Interacción:**
    - Presión de botones a `scale(.96)`; antes había 0,94, que es menos de 0,95.
    - Área de toque de 48 px en los botones de icono, sin cambiar cómo se ven, y botón «cerrar» de los avisos más
      fácil de tocar.
    - En pantallas táctiles: sin efectos de «levantar» que quedaban pegados después de tocar, botones chicos de
      40 px y pestañas, paginación y controles del visor de 44 px.
    - Campos y botones deshabilitados sin brillo ni sombra.
  - **Movimiento:** el ícono de sonido cambia con un fundido (escala 0,25→1, opacidad y desenfoque) en vez de
    aparecer de golpe. La salida de los avisos flotantes es más sutil que su entrada.
- **Migraciones.** Ninguna. **App.** Sin cambios. **Dependencias.** Ninguna (W-21).
- **Pruebas.**
  - `check` sin problemas (solo el aviso W008 de clave temporal en dev) y `makemigrations --check` sin cambios.
  - **257 pruebas OK.**
  - Capturas antes y después en PC (1440) y celular (390) de ingreso, panel, bandeja, caso, sesiones, plano y
    usuarios: sin regresiones.
  - Se verificaron en el navegador los estilos calculados y el cambio de ícono.
- **No aplicado (para decidir).**
  - Alineación óptica de botones con ícono: hay botones con el ícono a la izquierda y otros a la derecha, y el CSS no
    los distingue; habría que marcarlos en las plantillas.
  - Cambiar los bordes de las tarjetas por sombra-anillo: toca muchos estados de hover.


## v1.5 — 05/11/2026 · Avisos por Telegram, papelera de fotos y rediseño (ADR-W-011, ADR-W-012)

- **Telegram (ADR-W-011).** Canal por destinatario: con «chat de Telegram» el aviso llega por Telegram con la foto (cajas
  de la IA dibujadas), el lugar, la fecha y los botones «Ver caso» y «Cómo llegar»; sin chat, por WhatsApp como antes.
  Lo envía solo el worker, con reintentos y sin exponer el token. Comando `python manage.py telegram estado|chats|prueba`
  y guía en `docs/TELEGRAM.md`. Cambia DW-26 (antes sin foto), a pedido de Oscar.
- **Papelera (ADR-W-012).** El administrador manda una foto a la papelera desde la foto, el caso o la miniatura de la
  sesión. Sale de todas las listas y de la app, no se analiza ni se decide; se restaura o se borra para siempre (a mano,
  «Vaciar la papelera» o sola a los 30 días con el worker). Pantalla Administración → Papelera.
- **Rediseño con apple-design + auditoría de dos subagentes** (movimiento y diseño visual), solo CSS/JS propios:
  - Bandeja sin parpadeo en el sondeo de 15 s; cajas de la IA visibles enseguida en el visor; zoom del trackpad
    proporcional; latido «En vivo» sin repintar la cabecera; barra de progreso con transform.
  - Avisos y diálogo con salida suave (el diálogo atrapa el foco); entrada de páginas en un solo movimiento;
    animaciones infinitas decorativas limitadas.
  - Contraste AA (`--texto-3`), h1 fluido, KPIs en rejilla pareja, radios unificados, tablas-tarjeta del celular
    ordenadas, botón de borrar en contorno rojo, menú del celular sin hueco y toques de 44 px.
  - Ícono propio para «Limpieza de fotos».
- **Migraciones.** `notificaciones/0004_canal_telegram` y `evidencias/0004_papelera` (aditivas).
  **App.** Sin cambios (la papelera usa el mismo `/mobile/deleted-captures` al borrar para siempre).
  **Dependencias.** Ninguna nueva (Pillow y requests ya estaban, W-21).
- **Pruebas.** `check` sin problemas (solo W008 de dev), `makemigrations --check` sin cambios, **282 pruebas OK**
  (25 nuevas: `notificaciones/tests/test_telegram.py`, `evidencias/tests/test_papelera.py`). La bandeja sigue en
  6 consultas. Capturas antes/después en PC y celular sin errores de JavaScript.

## v1.5.1 — 05/11/2026 · Solo Telegram y papelera en la bandeja

- **WhatsApp retirado** (pedido de Oscar): se borró `notificaciones/whatsapp.py` y las variables `WHATSAPP_*`.
  - Los destinatarios necesitan el chat de Telegram; el celular queda solo como contacto.
  - Se actualizaron textos de la web, el diagnóstico (`diagnostico --red` prueba el token del bot), `.env.example`, la
    plantilla del VPS, el README y los documentos vivos.
  - Migración `notificaciones/0005_solo_telegram`: pasa a Telegram los avisos de WhatsApp pendientes, o los anula si el
    destinatario no tiene chat.
  - Quedan como historial las migraciones anteriores, los ADR viejos y este reporte.
- **Botón de papelera también en la bandeja y en «Descartadas por la IA»** (solo administrador).
- **Pruebas.** `check` y `makemigrations --check` sin problemas, **284 pruebas OK**.

## v1.6 — 14/11/2026 · Ayuda y manuales, destinatarios guiados, auditoría con contexto y cabeceras de seguridad (ADR-W-013)

Para entregar la web a los ingenieros de sistemas que la probarán (como administradores, con datos reales) y pasar la
auditoría de seguridad.

- **Ayuda en cada pantalla.**
  - `web/ayudas.py` tiene los pasos exactos y «Si algo no funciona» de cada página.
  - El recuadro plegable «Cómo se usa esta página» aparece arriba del contenido (etiqueta `{% ayuda_pagina %}`, sin
    consultas).
- **Página «Ayuda y manuales»** (`/ayuda/`, Administrador, Especialista y Supervisor).
  - Tres PDF en `web/manuales/`, servidos solo con sesión iniciada: manual de la web (43 págs.), manual de la app
    (35 págs.) y documentación del sistema con la guía de pruebas (17 págs.).
  - Los PDF tienen capturas reales con flechas y pasos numerados. La guía de pruebas lleva 53 casos (CP-W y CP-A)
    ligados a RF01–RF11 y RNF01–RNF07.
  - Los PDF no traen datos de la infraestructura.
- **Destinatarios guiados.**
  - Pasos en la página y enlace al bot.
  - «Buscar chats» lista quién escribió al bot en las últimas 24 h, y «Usar este chat» llena el formulario.
  - «Enviar prueba» queda en la auditoría como `DESTINATARIO_PRUEBA`.
  - Mensajes claros si se escribe un celular o un @usuario en lugar del número de chat, o si se guarda sin
    consentimiento o inactivo.
  - Franja roja cuando nadie puede recibir avisos.
  - Los errores de Telegram se explican en español (`explicar_error`).
- **Auditoría con contexto.**
  - Tres tarjetas: para qué sirve, cómo leer una fila y garantías.
  - Filtro por categoría y descripción de cada acción (`web/auditoria_textos.py`).
  - El ID de la entidad es un enlace que muestra toda su historia.
- **Django Admin fuera de la vista.** Se quitaron los enlaces «Gestión» y «Gestionar modelos»; la ruta sigue solo para
  superusuario.
- **Seguridad.**
  - Content-Security-Policy y Permissions-Policy (`CabecerasSeguridadMiddleware`), cookie CSRF `HttpOnly` y HSTS de un
    año por defecto con HTTPS.
  - HTMX sin `eval`: `allowEval:false` y `data-solo-visible` en lugar de filtros `[...]`.
  - El proxy quita la cabecera `Server`.
  - Recorrido de todas las páginas sin violaciones de CSP.
- **Migraciones.** Ninguna. **App.** Sin cambios. **Dependencias.** Ninguna (W-21).
- **Pruebas.**
  - `check` y `makemigrations --check` sin problemas.
  - **307 pruebas OK** (23 nuevas en `web/tests/test_ayuda.py`).
  - La bandeja sigue en 6 consultas.
- **Pendiente (fuera del código).**
  - Rotar las claves de la base de datos y de las fotos que se vieron en una captura de pantalla.
  - Poner privados los dos repositorios de GitHub.

## v1.6.1 — 14/11/2026 · Aprobar cuentas de la app sin elegir rol y documentación con cuentas de prueba (ADR-W-014)

- **Usuarios.** Las solicitudes que llegan desde la app se aprueban como «Operador de campo» sin casillas de rol (la
  vista ignora cualquier `roles` enviado). «Roles» en Todas las cuentas solo aparece en cuentas de la web y solo ofrece
  Especialista, Supervisor y Administrador (`RolesWebForm`); mensajes `ROLES_CUENTA_APP` y `ROLES_SOLO_WEB`.
  Ayuda de la página actualizada.
- **Manuales (web/manuales).**
  - Documentación del sistema y guía de pruebas rehecha (33 págs.): cuentas de prueba, flujo de negocio,
    infraestructura y ecosistema, herramientas, RF/RNF/RN contra el sistema actual, historias de usuario HU01–HU17,
    solicitudes de cambio SC-02 a SC-09, guías CP-W/CP-A (nuevos CP-W35, CP-W36, CP-A21) y trazabilidad.
  - Manuales de la web y de la app: recuadro «Cuentas de prueba» y textos de aprobación sin rol.
  - Fuente del PDF en `docs/fuente_documentacion/`.
- **Migraciones.** Ninguna. **App.** Sin cambios. **Dependencias.** Ninguna.
- **Pruebas.** **307 pruebas OK** (2 actualizadas en `web/tests/test_views.py`).
- **Pendiente.** Crear o verificar en el piloto las cuentas de prueba (testeador@… con los 3 roles de la web y
  testeador2@… como operador), activas y sin contraseña temporal.

## v1.6.2 — 19/11/2026 · Enlace «Reportar un problema» al portal de soporte (Jira Service Management)

- **Qué.** Enlace al portal de soporte del servicio (14.7.10 del informe) en dos lugares: una tarjeta «¿Algo no
  funciona?» con el botón «Reportar un problema» en **Ayuda y manuales**, y el enlace «Reportar un problema» en el **pie
  de página** de todas las pantallas. Abre en otra pestaña (`target="_blank" rel="noopener"`). La tarjeta explica cuándo
  elegir INC o una solicitud SOL, qué anotar y el horario de atención (lunes a sábado, 06:00–14:00, hora de Lima).
- **Configuración.** Nueva variable `SOPORTE_URL` (por defecto el portal del piloto en Jira; vacía = no se muestra el
  enlace) en `config/settings.py`, `.env.example` y `deploy/env.piloto.plantilla`. Se expone en
  `web/context_processors.py` como constante: **sin consultas nuevas** (la bandeja sigue en 6).
- **Archivos.** `config/settings.py`, `web/context_processors.py`, `web/templates/web/base.html`,
  `web/templates/web/ayuda.html`, `web/tests/test_ayuda.py`, `.env.example`, `deploy/env.piloto.plantilla`.
- **Reglas.** W-01 y W-17 (solo HTML, sin JavaScript en línea ni CDN); el enlace externo no requiere cambios de CSP.
- **Migraciones.** Ninguna. **App.** Sin cambios. **Dependencias.** Ninguna.
- **Pruebas.** `check` sin problemas, `makemigrations --check` sin cambios y **309 pruebas OK** (13 omitidas; 2 nuevas en
  `ReportarUnProblema`: la Ayuda y el pie enlazan al portal; sin `SOPORTE_URL` no aparece el enlace).
- **Despliegue.** `git pull && bash deploy/actualizar.sh` en el VPS. Si se cambia el portal, definir `SOPORTE_URL` en
  `.env.piloto`.

## Operación — 04/12/2026 · Respaldo semanal automático de la base en el VPS (SLA-09, CP-W68)

- **Qué.** Nueva carpeta `deploy/respaldo/`: un timer de systemd (`riachuelo-respaldo`, domingo 03:30 Lima = 08:30 UTC)
  ejecuta `respaldar.sh`, que hace `pg_dump -Fc --schema=public --no-owner --no-privileges` con un contenedor efímero
  `postgres:17-alpine` (0,5 CPU, 512 MB), valida con `pg_restore --list` (41 tablas), guarda en
  `/srv/riachuelo/respaldos/AAAA/riachuelo_AAAA-MM-DD_HHMM.dump` (600/700) con `.sha256`, aplica retención
  (8 semanales + 3 mensuales), copia opcional con `rclone`, exporta los logs de la semana (`exportar_logs.sh`,
  12 semanas), escribe `respaldo.log` y `ultimo_estado.json` y avisa por Telegram. `probar_restauracion.sh` restaura
  en un PostgreSQL aislado y deja el informe para CP-W68. `restaurar_en_produccion.md`: procedimiento manual de
  emergencia (proyecto nuevo de Supabase, ≤ 4 h). Reemplaza en el VPS a `manage.py respaldo`, que no funciona dentro
  del contenedor (sin `pg_dump` y con disco de solo lectura).
- **Seguridad.** `DATABASE_URL` no aparece en la línea de comandos ni en los logs (variables `PG*` en un archivo 600
  pasado con `--env-file`; el token de Telegram va por la entrada estándar de `curl`). El borrado por retención solo
  actúa sobre nombres exactos dentro de la carpeta de respaldos y nunca sigue enlaces. No toca web/worker, Traefik ni
  otros sistemas del VPS; sin `prune`.
- **Configuración.** Nuevas variables opcionales `RESPALDO_TELEGRAM_CHAT_ID` y `RESPALDO_RCLONE_DESTINO` en
  `deploy/env.piloto.plantilla`. `/logs/` agregado a `.gitignore` y `.dockerignore` (los logs exportados no van a git
  ni a la imagen).
- **Archivos.** `deploy/respaldo/` (`respaldar.sh`, `probar_restauracion.sh`, `exportar_logs.sh`, `comun.sh`,
  `instalar_respaldo.sh`, `riachuelo-respaldo.service`, `riachuelo-respaldo.timer`, `LEEME.md`,
  `restaurar_en_produccion.md`), `deploy/env.piloto.plantilla`, `deploy/LEEME.md`, `.gitignore`, `.dockerignore`.
- **Migraciones.** Ninguna. **App.** Sin cambios. **Código Python.** Sin cambios. **Dependencias.** Ninguna en la
  imagen; en el VPS se descarga `postgres:17-alpine`.
- **Pruebas.** `bash -n` y `shellcheck` sin advertencias en los 5 scripts; prueba en seco con un `docker` falso
  (38 comprobaciones: nombres, permisos, sha256, retención, log, JSON, Telegram, fallas de `pg_dump`, servidor 18,
  validación, tiempo máximo, bloqueo, rutas peligrosas y prueba de restauración). Falta la prueba real en el VPS.
- **Despliegue.** En el VPS: `cd /srv/riachuelo && git pull && bash deploy/respaldo/instalar_respaldo.sh`, luego
  `systemctl start riachuelo-respaldo.service` y `bash deploy/respaldo/probar_restauracion.sh` (deploy/respaldo/LEEME.md).
- **Segunda iteración (05/12/2026, tras la revisión independiente: 88/100, sin bloqueantes).**
  Retención por **semana ISO** (el más reciente de cada una de las últimas 8 semanas + el último de cada mes de
  3 meses; nunca se borra nada de menos de 8 días, así las pruebas manuales no desplazan el historial). Aviso a
  **Jira** por webhook entrante (`avisar_jira` en `comun.sh`; eventos `respaldo_ok`, `respaldo_fallido`,
  `restauracion_fallida`; variables `RESPALDO_JIRA_WEBHOOK_URL`/`_TOKEN`, comentadas en la plantilla; `jira=` en
  `respaldo.log`). `exportar_logs.sh` nombra `AAAA-MM-DD_HHMM_<motivo>.log.gz` y **`actualizar.sh` exporta los logs
  antes de recrear los contenedores** (si falla, sigue). `desinstalar.sh` quita el timer y advierte que borra los
  respaldos. `TimeoutStartSec=70min` y tope de 2400 s para `RESPALDO_TIMEOUT`; `--init` en los `docker run`; rc 137
  distingue memoria de tiempo; `probar_restauracion.sh` lee `RESPALDO_IMAGEN` de `.env.piloto` y limita
  `pg_restore` a 1 h; `sanear` oculta `db.<ref>.supabase.co` y URLs de webhook; se rechaza la conexión directa
  (solo IPv6 en Free); `curl` deja de ser obligatorio; `deploy/respaldo/` fuera de la imagen (`.dockerignore`).
  Pruebas: `bash -n` y `shellcheck` sin advertencias nuevas; prueba en seco con **PostgreSQL real** (cliente y
  servidor 16 portables detrás de un `docker` falso): respaldo de 41 tablas, falla de `pg_dump` → `jira=enviado`,
  retención con 19 archivos (15 conservados, 4 borrados, enlace simbólico y archivo ajeno intactos), restauración
  completa (41/41 tablas, filas y trigger de auditoría) y con sha256 alterado → FALLA + aviso a Jira, exportación de
  logs con motivo y retención, y sin fugas de la contraseña ni del token en archivos o salidas.
  Sigue faltando la prueba real en el VPS (la ejecuta el propietario).
- **Instalación y prueba real en el VPS (05/12/2026, 04:38 Lima).** `git pull` (`59094b9`), `docker pull
  postgres:17-alpine` e `instalar_respaldo.sh`: timer activo (próximo: domingo 06/12, 08:30 UTC). Primer respaldo
  manual **OK**: `riachuelo_2026-12-05_0438.dump`, 399 KB, 41 tablas, servidor PostgreSQL 17.11, 8 s.
  `probar_restauracion.sh` **OK (evidencia CP-W68)**: 41/41 tablas, filas clave (users 12, field_lots 13,
  monitoring_sessions 10, captures 255, review_cases 59, human_reviews 6, notifications 20, audit_events 1148),
  trigger de auditoría presente, 0 errores, restauración 4 s y prueba completa 22 s (meta SLA-09 ≤ 4 h).
  **Falla encontrada:** `logs=falla`, porque `docker compose logs --since 7d` no es válido (Docker solo acepta h, m y s:
  «failed to parse value as time or duration: "7d"»); la prueba en seco no lo detectó porque usaba un `docker` falso.
  **Corrección:** `--since 168h` en `exportar_logs.sh` (y en `LEEME.md`). Sin cambios de Python, migraciones ni
  imagen: en el VPS basta `git pull` (no hace falta reinstalar el timer ni `actualizar.sh`). Coincidencia revisada:
  el mantenimiento mensual de otro sistema del VPS (primer domingo, 08:30 UTC) solo borra sus propias imágenes,
  imágenes colgantes y caché de build vieja; no afecta a `postgres:17-alpine` ni al respaldo (8 s), así que el
  horario se mantiene.

## v1.6.3 — 07/12/2026 · Enlace estable `/soporte/` para la app y «Código de soporte» en errores y Auditoría (ADR-W-015, SC-11)

- **Qué (1): enlace estable.** Nueva ruta pública `GET /soporte/` que redirige (302) al portal configurado en
  `SOPORTE_URL`. La app móvil 0.6.2 abre esta ruta desde su nueva pantalla «Soporte» en vez de la URL de Jira: si el
  portal cambia, basta con cambiar `SOPORTE_URL` en el servidor, sin otro APK. Sin `SOPORTE_URL` → 404; POST → 405.
  El destino sale solo de la configuración (se ignora `?next=`): no es una redirección abierta. Es pública como
  `login`, así que se agrega a `PUBLIC` en `web/tests/test_views.py` (única excepción permitida a W-07).
- **Qué (2): código de soporte** (cambios C-01, C-02, C-05 y C-06 de `14-soporte-jira-incidentes-sla-y-logs.md` §8
  de la documentación del sistema):
  - **C-01.** `handler500` propio (`web.errors.server_error`): la página 500 muestra «Código de soporte: xxxx» (el
    traceId de la petición) y el enlace «Reportar un problema». Se renderiza sin procesadores de contexto (la base puede
    estar caída) y, si la plantilla fallara, responde texto plano. Las páginas 404 y 403 también muestran el código.
  - **C-02.** El aviso de «Error del servidor» de HTMX agrega «Código de soporte: xxxx» (cabecera `X-Trace-Id`).
  - **C-05.** Auditoría busca también por código de soporte (`trace_id`) y lo muestra bajo la fecha de cada evento; al
    hacer clic se ven todos los eventos de esa misma petición.
  - **C-06.** `GET /api/v1/health` con 200 y rápido se escribe en nivel DEBUG (como los sondeos de la web): el
    registro deja de llenarse con los chequeos de la app y del monitor, y la retención de 12 semanas rinde más.
- **Texto.** En el login, «las fotos que toma la mochila de captura» → «las fotos que toma el soporte de captura» (P-18).
- **Archivos.** `web/views.py`, `web/urls.py`, `web/errors.py`, `config/urls.py`, `diagnostico/middleware.py`,
  `web/static/web/app.js`, `web/templates/500.html`, `web/templates/404.html`, `web/templates/web/403.html`,
  `web/templates/web/auditoria.html`, `web/templates/web/login.html`, `web/tests/test_views.py`,
  `web/tests/test_ayuda.py`, `docs/adr/ADR-W-015-enlace-estable-de-soporte.md`.
- **Reglas.** W-01 y W-17 (el cambio de JavaScript va en `app.js`; `500.html` sigue sin JavaScript); sin consultas
  nuevas en la bandeja (sigue en 6); sin cambios de CSP. C-04 (salud ampliada) y C-07 quedan fuera: necesitan SC-10.
- **Migraciones.** Ninguna (`trace_id` ya existía en `audit_events`). **Dependencias.** Ninguna.
- **App.** 0.6.2 usa `/soporte/` (ver `docs/CAMBIOS.md` de la app).
- **Pruebas.** 10 nuevas: `EnlaceSoporte` (302 sin sesión, ignora `?next=`, 404 sin portal, POST 405, login sin
  «mochila») y `CodigoDeSoporte` (500 con código y enlace, 500 sin código, 404/403 con código, Auditoría por código,
  salud sin registro INFO). Validación en el PC: `check`, `makemigrations --check --dry-run` y `test` (resultado a
  anotar por Oscar al ejecutar).
- **Despliegue (07/12, commit `8ae7a7a`).** `git pull && bash deploy/actualizar.sh` en el VPS: diagnóstico 26 correctos,
  1 aviso (13 lotes sin contorno GeoJSON, ya conocido), 0 errores. La página 404 muestra «Código de soporte:
  0077807dda2d43a6» (C-01 verificado en producción).
- **Ajuste posterior.** `curl -sI …/soporte/` respondió **405**: `curl -I` usa HEAD y la vista solo aceptaba GET.
  Se cambia `require_GET` por `require_safe` (GET y HEAD; POST sigue en 405) y la prueba pasa a
  `test_solo_get_y_head`. Comprobar con
  `curl -s -o /dev/null -w "%{http_code} %{redirect_url}\n" https://monitoreo.agricolariachuelo.org/soporte/` → `302 https://…`.
- **Pruebas en Windows (07/12).** En la PC de Oscar `python manage.py test` dio 319 pruebas con 1 falla y 1 error,
  **ninguno de v1.6.3** (las pruebas nuevas pasaron): dos pruebas antiguas no eran portables a Windows.
  `revision/tests/test_dos_camaras.py` escribía en `/dev/null` (no existe en Windows) → ahora `io.StringIO()`;
  `api/tests/test_api.py::test_bootstrap_excluye_segmentos_y_marcadores_inactivos` comparaba dos `catalogVersion`
  con resolución de milisegundos y en una PC rápida caían en el mismo ms → `time.sleep(0.005)` entre ambas lecturas.
  Solo cambian pruebas; el código desplegado no cambia.

## Documentación — 08/12/2026 · Manual de la app con «Pedir soporte desde la app» (0.6.2)

- **Qué.** `web/manuales/Manual_de_usuario_App_Movil.pdf` (lo sirve Ayuda → Manuales) agrega en el capítulo 19
  (Problemas frecuentes, página 35) el recuadro «Pedir soporte desde la app · nuevo · versión 0.6.2»: dónde está la
  pantalla Soporte, reportar por correo (también sin señal), no borrar los datos del celular ni el código de soporte,
  exportar diagnóstico, abrir el portal y horario de atención. El resto del manual no cambia.
- **Cómo.** `docs/fuente_documentacion/manual_app_062.py` + `caja_soporte_062.html`: el recuadro se dibuja en HTML,
  se convierte a PDF vectorial con Playwright y se superpone con pypdf (sin rehacer el manual).
- **Código.** Sin cambios. **Despliegue.** `git pull && bash deploy/actualizar.sh` para que la Ayuda sirva el PDF nuevo.

