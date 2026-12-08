# ADR-W-015 — Enlace estable `/soporte/` para que la app móvil abra el portal de soporte

07/12/2026 · Estado: propuesta (aprobación de Oscar) · Plataforma v1.6.3 · App 0.6.2 · Autor: Claude (asistente de
desarrollo) · Solicitud de cambio: SC-11

**Contexto.** Desde v1.6.2 la web enlaza al portal de soporte de Jira Service Management (`SOPORTE_URL`). La app móvil
no tenía ningún acceso a soporte: el operador de campo solo podía avisar por teléfono. Si la app guardara la URL de Jira
dentro del APK, cualquier cambio de portal (otro espacio, otro sitio de Atlassian, otro proveedor) obligaría a compilar
e instalar un APK nuevo en los tres celulares, que además deben llevar la misma versión para emparejarse.

**Decisión.**

1. La web publica `GET /soporte/`, pública y sin sesión, que redirige (302) a `SOPORTE_URL`. Sin `SOPORTE_URL` → 404.
2. El destino sale solo de la configuración del servidor; la vista no lee parámetros de la petición (no es una
   redirección abierta).
3. La app 0.6.2 tiene una pantalla «Soporte» (desde Ajustes y desde el login) que funciona sin internet: muestra el
   horario de atención, los datos del equipo (versión, función, identificador corto) y el último código de error; y
   ofrece «Reportar por correo» (correo ya redactado al canal de correo del portal), «Abrir portal»
   (`<servidor>/soporte/`) y «Exportar diagnóstico».

**Alternativas descartadas.** (a) URL de Jira fija en el APK: rompe con cualquier cambio de portal. (b) Formulario de
soporte dentro de la app que llame a la API de Jira: exigiría guardar credenciales de Jira en el celular o crear un
servicio intermedio; demasiado para el piloto. (c) Subdominio propio (`soporte.…`): requiere DNS y certificado nuevos
sin ganar nada frente a una ruta del mismo dominio.

**Consecuencias.** Sin migraciones ni dependencias. Una excepción más a W-07 (`soporte` en `PUBLIC`), justificada
porque el operador de campo no tiene cuenta en la web. Cambiar de portal = editar `SOPORTE_URL` en `.env.piloto` y
reiniciar. Pruebas en `web/tests/test_ayuda.py` (`EnlaceSoporte`).
