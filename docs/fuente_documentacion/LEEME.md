# Fuente de la documentación en PDF (v1.6.1)

- `build.py` arma `Documentacion_del_sistema_y_guia_de_pruebas.pdf`: portada + índice + capítulos (`contenido.py`,
  estilos en `base.py`, figuras SVG en `diagramas.py`). Chrome (Playwright) imprime el HTML y PyMuPDF numera las páginas.
  Uso: `python build.py salida.pdf` (necesita `playwright`, `pymupdf`, Google Chrome y la fuente Inter instalada; el
  logo va en `../assets/logo.png`, o ajusta la ruta).
- `manuales.py` corrige los manuales v1.6 sin rehacerlos: tapa textos con el color del fondo y estampa recuadros nuevos
  (cuentas de prueba, aprobación sin rol). Lee los PDF originales de la v1.6; cambia `WEB_IN` y `APP_IN` si los mueves.
- Nada de esto contiene secretos, IP, rutas del servidor ni números de chat.

## v1.6.2 (28/11/2026): manuales para la auditoría y entregable integrador

- `manuales_v162.py` + `paginas_acceso.py` arman los manuales **v1.6.2** a partir de los PDF v1.6.1 (sácalos con
  `git show 630e4c5:web/manuales/Manual_de_usuario_Plataforma_Web.pdf > web_v161.pdf`, igual el de la app). Insertan la
  página 3 «Acceso para evaluadores» / «Descargar la app y cuentas de prueba» (enlace de ingreso, cuentas, enlace y QR
  del APK de Expo), renumeran pies e índice quitando el texto viejo (redacción de PyMuPDF), cambian la versión de la
  portada y estampan recuadros en los capítulos 6, 18 y 19 (web) y 3 (app). Uso:
  `python manuales_v162.py web_v161.pdf app_v161.pdf carpeta_salida` (necesita `playwright`, `pymupdf`, `qrcode`,
  Google Chrome y la fuente Inter). Si cambia el APK, actualiza `APK_URL` en `paginas_acceso.py` y `datos_entregable.py`.
- `entregable_integrador.py` + `datos_entregable.py` llenan el formato del curso «ENTREGABLE INTEGRADOR» (Hoja2: casos
  de prueba; Hoja3: RF, RNF, HU, reglas, control de cambios y recomendaciones del auditor) y agregan «LEEME» y
  «Trazabilidad». Uso: `python entregable_integrador.py plantilla.xlsx salida.xlsx`. `entregable_a_md.py` genera la
  versión Markdown sin contraseñas para el repositorio público de documentación.
- Estos archivos sí contienen la contraseña de las cuentas de prueba (la misma que ya está en los manuales PDF).
