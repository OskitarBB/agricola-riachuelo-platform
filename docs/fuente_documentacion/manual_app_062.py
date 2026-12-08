# manual_app_062.py — Manual de la app 0.6.2: agrega el recuadro «Pedir soporte desde la app» (SC-11, ADR 0013) en el
# espacio libre de la página 35 (capítulo 19, Problemas frecuentes) sin rehacer el PDF. El recuadro se dibuja en HTML
# (caja_soporte_062.html) y se convierte a PDF vectorial con Playwright; luego se superpone con pypdf.
#   uso: python manual_app_062.py <Manual_de_usuario_App_Movil.pdf v1.6.2> <caja_soporte_062.html> <salida.pdf>
import logging
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright
from pypdf import PdfReader, PdfWriter, Transformation

ENTRADA, HTML, SALIDA = Path(sys.argv[1]), Path(sys.argv[2]).resolve(), Path(sys.argv[3])
ANCHO, ALTO, X, ARRIBA, PAGINA = 510, 252, 43.5, 464, 34  # puntos; PAGINA en base 0 (= página 35)
caja = SALIDA.with_name("caja_soporte_062.pdf")
with sync_playwright() as p:
    nav = p.chromium.launch()
    pag = nav.new_page()
    pag.goto(HTML.as_uri())
    pag.pdf(path=str(caja), width=f"{ANCHO / 72:.4f}in", height=f"{ALTO / 72:.4f}in", print_background=True,
            prefer_css_page_size=True)
    nav.close()
logging.disable(logging.WARNING)  # el PDF original tiene fuentes con mapas ToUnicode irregulares (solo avisos)
w = PdfWriter(clone_from=PdfReader(ENTRADA))
hoja = w.pages[PAGINA]
hoja.merge_transformed_page(PdfReader(caja).pages[0],
                            Transformation().translate(X, float(hoja.mediabox.height) - ARRIBA - ALTO))
w.add_metadata({"/Title": "Manual de usuario · App móvil (0.6.2: Soporte)"})
w.write(SALIDA)
caja.unlink()
print("ok:", SALIDA)
