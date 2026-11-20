# Fuente de la documentación en PDF (v1.6.1)

- `build.py` arma `Documentacion_del_sistema_y_guia_de_pruebas.pdf`: portada + índice + capítulos (`contenido.py`,
  estilos en `base.py`, figuras SVG en `diagramas.py`). Chrome (Playwright) imprime el HTML y PyMuPDF numera las páginas.
  Uso: `python build.py salida.pdf` (necesita `playwright`, `pymupdf`, Google Chrome y la fuente Inter instalada; el
  logo va en `../assets/logo.png`, o ajusta la ruta).
- `manuales.py` corrige los manuales v1.6 sin rehacerlos: tapa textos con el color del fondo y estampa recuadros nuevos
  (cuentas de prueba, aprobación sin rol). Lee los PDF originales de la v1.6; cambia `WEB_IN` y `APP_IN` si los mueves.
- Nada de esto contiene secretos, IP, rutas del servidor ni números de chat.
