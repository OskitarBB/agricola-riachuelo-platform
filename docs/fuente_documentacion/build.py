# build.py — arma la «Documentación del sistema y guía de pruebas» (portada + índice + capítulos) y numera páginas.
import base64
import re
import sys
from pathlib import Path

import fitz
from playwright.sync_api import sync_playwright

from base import CSS, E, cabecera, icono
import contenido as C

AQUI = Path(__file__).parent
SALIDA = Path(sys.argv[1] if len(sys.argv) > 1 else AQUI / "Documentacion_del_sistema_y_guia_de_pruebas.pdf")
_LOGO = AQUI / "logo.png" if (AQUI / "logo.png").exists() else AQUI.parent / "assets" / "logo.png"
LOGO = base64.b64encode(_LOGO.read_bytes()).decode()
INTER = "/usr/share/fonts/opentype/inter/Inter-Regular.otf"
INTER_B = "/usr/share/fonts/opentype/inter/Inter-Bold.otf"
FR = fitz.Font(fontfile=INTER)
FB = fitz.Font(fontfile=INTER_B)
PIE = "Documentación del sistema y guía de pruebas"

PORTADA = f"""<!doctype html><html><head><meta charset="utf-8"><style>
@page {{ size: A4; margin: 0; }}
html, body {{ margin: 0; -webkit-print-color-adjust: exact; print-color-adjust: exact; }}
body {{ font-family: 'Inter', sans-serif; }}
.p {{ position: relative; width: 210mm; height: 297mm; overflow: hidden; color: #fff;
     background: radial-gradient(ellipse 80% 60% at 85% 10%, rgba(214,158,24,.55), rgba(214,158,24,0) 60%),
                 linear-gradient(170deg, #1f6b3a 0%, #145a30 35%, #0c3a1f 70%, #071f11 100%); }}
.franja {{ position: absolute; left: 0; top: 0; bottom: 0; width: 7mm; background: linear-gradient(#d9a520, #8cc43c); }}
.c1 {{ position: absolute; right: -40mm; top: -40mm; width: 115mm; height: 115mm; border-radius: 50%; background: rgba(255,255,255,.06); }}
.c2 {{ position: absolute; right: 2mm; top: 132mm; width: 78mm; height: 78mm; border-radius: 50%; background: rgba(255,255,255,.06); }}
.logo {{ position: absolute; left: 20mm; top: 20mm; width: 70mm; }}
.kick {{ position: absolute; left: 20mm; top: 98mm; font-size: 8.2pt; font-weight: 800; letter-spacing: .25em; color: #b9e3a1; }}
h1 {{ position: absolute; left: 20mm; top: 104mm; margin: 0; font-size: 30pt; line-height: 1.12; font-weight: 800; letter-spacing: -.015em; }}
h1 span {{ color: #f7cf6a; }}
.sub {{ position: absolute; left: 20mm; top: 160mm; width: 160mm; font-size: 10.5pt; line-height: 1.6; color: #e7f1e9; }}
.chips {{ position: absolute; left: 20mm; top: 192mm; width: 172mm; display: flex; flex-wrap: wrap; gap: 6px; }}
.chips span {{ font-size: 8pt; font-weight: 700; padding: 4px 10px; border-radius: 999px; border: 1px solid rgba(255,255,255,.4);
              background: rgba(255,255,255,.1); }}
.pie {{ position: absolute; left: 20mm; right: 18mm; bottom: 18mm; border-top: 1px solid rgba(255,255,255,.25); padding-top: 3mm;
        display: flex; justify-content: space-between; font-size: 7.8pt; color: #dfeee2; line-height: 1.45; }}
.pie b {{ color: #fff; }} .pie .d {{ text-align: right; }}
</style></head><body><div class="p"><div class="franja"></div><div class="c1"></div><div class="c2"></div>
<img class="logo" src="data:image/png;base64,{LOGO}">
<div class="kick">PARA QUIENES EVALÚAN EL SISTEMA</div>
<h1>Documentación del sistema<br>y <span>guía de pruebas</span></h1>
<div class="sub">Qué hace el sistema, cuál es su flujo de negocio, cómo está construida su infraestructura, cómo cumple cada
requerimiento, qué solicitudes de cambio lo justifican y cómo verificarlo paso a paso con las cuentas de prueba.</div>
<div class="chips"><span>Cuentas de prueba</span><span>Flujo de negocio</span><span>Infraestructura</span>
<span>RF01–RF11 · RNF01–RNF07 · RN-01–RN-06</span><span>Historias de usuario</span><span>Solicitudes de cambio</span>
<span>Casos de prueba</span><span>Seguridad</span></div>
<div class="pie"><div><b>Agrícola Riachuelo S.A.C.</b> · Sistema de monitoreo fitosanitario de la vid<br>Curso Integrador II · SIMDPCVAR</div>
<div class="d"><b>Noviembre 2026</b><br>Web v1.6.1 · App 0.6.1</div></div></div></body></html>"""


def indice(paginas):
    filas = "".join(f'<tr><td class="n">{n}</td><td class="t">{E(t)}</td><td class="p">{paginas.get(n, "")}</td></tr>'
                    for n, t in TITULOS)
    cab = cabecera(None, "", "Contenido", "verde", "indice", "", sin_salto=True)
    return cab + f'<table class="toc"><tbody>{filas}</tbody></table></section>'


def cuerpo(paginas):
    caps = "".join(f() for f in C.CAPITULOS)
    return (f'<!doctype html><html lang="es"><head><meta charset="utf-8"><style>{CSS}</style></head><body>'
            f'{indice(paginas)}{caps}</body></html>')


TITULOS = []


def titulos():
    html = "".join(f() for f in C.CAPITULOS)
    return [(int(n), t) for n, t in re.findall(r'data-cap="(\d+)" data-titulo="([^"]+)"', html)]


def pdf(html, ruta, browser):
    page = browser.new_page()
    page.set_content(html, wait_until="load")
    page.evaluate("document.fonts.ready")
    page.pdf(path=str(ruta), format="A4", print_background=True, prefer_css_page_size=True)
    page.close()


def paginas_de_capitulos(ruta):
    doc = fitz.open(ruta)
    res = {}
    for i, p in enumerate(doc):
        txt = p.get_text()
        m = re.search(r"CAPÍTULO (\d+)", txt)
        if m and int(m.group(1)) not in res:
            res[int(m.group(1))] = i + 2  # +1 base 1, +1 portada
    return res


def numerar(ruta_cuerpo, ruta_portada, salida):
    doc = fitz.open(ruta_portada)
    doc.insert_pdf(fitz.open(ruta_cuerpo))
    total = len(doc)
    for i in range(1, total):
        p = doc[i]
        w, h = p.rect.width, p.rect.height
        y = h - 24
        p.insert_font(fontname="InterB", fontfile=INTER_B)
        p.insert_font(fontname="InterR", fontfile=INTER)
        p.insert_text((40, y), "Agrícola Riachuelo", fontname="InterB", fontsize=6.8, color=(0.12, 0.42, 0.23))
        ancho = FB.text_length("Agrícola Riachuelo", fontsize=6.8)
        p.insert_text((40 + ancho, y), f" · {PIE}", fontname="InterR", fontsize=6.8, color=(0.2, 0.25, 0.33))
        num = f"{i + 1} / {total}"
        p.insert_text((w - 40 - FR.text_length(num, fontsize=6.8), y), num, fontname="InterR",
                      fontsize=6.8, color=(0.2, 0.25, 0.33))
    doc.set_metadata({"title": "Documentación del sistema y guía de pruebas", "author": "Equipo SIMDPCVAR",
                      "subject": "Agrícola Riachuelo · Sistema de monitoreo fitosanitario de la vid"})
    doc.save(salida, garbage=4, deflate=True)
    return total


if __name__ == "__main__":
    TITULOS[:] = titulos()
    tmp = AQUI / "tmp"
    tmp.mkdir(exist_ok=True)
    with sync_playwright() as pw:
        b = pw.chromium.launch(executable_path="/usr/bin/google-chrome")
        pdf(PORTADA, tmp / "portada.pdf", b)
        pdf(cuerpo({}), tmp / "cuerpo.pdf", b)
        pags = paginas_de_capitulos(tmp / "cuerpo.pdf")
        pdf(cuerpo(pags), tmp / "cuerpo.pdf", b)
        pags2 = paginas_de_capitulos(tmp / "cuerpo.pdf")
        assert pags == pags2, (pags, pags2)
        b.close()
    total = numerar(tmp / "cuerpo.pdf", tmp / "portada.pdf", SALIDA)
    print("páginas:", total, pags)
