# manuales.py — corrige los manuales en PDF sin rehacerlos: tapa textos con el color de fondo y estampa recuadros
# nuevos (HTML → PDF vectorial, con texto seleccionable) en los espacios libres.
import sys
from pathlib import Path

import fitz
from playwright.sync_api import sync_playwright

AQUI = Path(__file__).parent
TMP = AQUI / "tmp"
TMP.mkdir(exist_ok=True)
UP = Path("/mnt/user-data/uploads")
WEB_IN = UP / "71a9f7b9-Manual_de_usuario_Plataforma_Web.pdf"
APP_IN = UP / "7a4ec53c-Manual_de_usuario_App_Movil.pdf"
OUT = Path(sys.argv[1] if len(sys.argv) > 1 else AQUI)

CSS = """
@page { margin: 0; }
* { box-sizing: border-box; }
html, body { margin: 0; padding: 0; background: transparent; -webkit-print-color-adjust: exact; print-color-adjust: exact; }
body { font-family: 'Inter', sans-serif; color: #1d2939; font-size: 9.3pt; line-height: 1.45; }
h2 { font-size: 12.2pt; font-weight: 800; color: #14532d; margin: 0 0 7px; display: flex; align-items: center; gap: 7px; }
h2 .n { display: inline-flex; width: 17px; height: 17px; border-radius: 4px; background: #1f6b3a; color: #fff;
        font-size: 8pt; align-items: center; justify-content: center; }
h2.azul { color: #1849a9; } h2.azul .n { background: #1d5fd1; }
.cred { border: 1.5px solid #1f6b3a; border-radius: 12px; overflow: hidden; margin: 0 0 8px; }
.cred .cab { background: linear-gradient(90deg,#14532d,#1f6b3a); color: #fff; padding: 6px 12px; display: flex;
             justify-content: space-between; align-items: center; }
.cred .cab b { font-size: 9.8pt; } .cred .cab span { font-size: 7.4pt; opacity: .92; }
.cred .cuerpo { padding: 8px 12px 9px; background: #f6fbf7; }
.fila { display: grid; grid-template-columns: 80px 1fr; align-items: center; gap: 8px; margin: 0 0 5px; }
.k { font-size: 7.2pt; font-weight: 800; text-transform: uppercase; letter-spacing: .06em; color: #14532d; }
.v { font-family: 'DejaVu Sans Mono', monospace; font-size: 10.5pt; font-weight: 700; color: #101828; background: #fff;
     border: 1px dashed #93c5a2; border-radius: 6px; padding: 3px 9px; white-space: nowrap; }
.v.chico { font-size: 9pt; }
.cred.app { border-color: #1d5fd1; } .cred.app .cab { background: linear-gradient(90deg,#1849a9,#1d5fd1); }
.cred.app .cuerpo { background: #f3f7fe; } .cred.app .k { color: #1849a9; } .cred.app .v { border-color: #9dbcf2; }
.chip { display: inline-block; font-size: 7.2pt; font-weight: 700; padding: 1.5px 8px; border-radius: 999px; border: 1px solid #d0d5dd;
        background: #fff; color: #344054; margin-right: 3px; }
.nota { border-radius: 10px; padding: 8px 12px 8px 34px; position: relative; font-size: 8.7pt; margin: 0 0 8px; }
.nota::before { position: absolute; left: 11px; top: 8px; width: 15px; height: 15px; border-radius: 50%; color: #fff;
                font-weight: 800; font-size: 9pt; text-align: center; line-height: 15px; }
.nota .t { font-weight: 800; display: block; margin-bottom: 1px; }
.info { background: #eef4fe; border: 1px solid #c9dbfa; } .info::before { content: "i"; background: #1d5fd1; } .info .t { color: #1849a9; }
.aviso { background: #fff8e6; border: 1px solid #f5dc9a; } .aviso::before { content: "!"; background: #c58a00; } .aviso .t { color: #8a5a00; }
ul { margin: 2px 0 0; padding-left: 15px; } li { margin: 0 0 2px; }
.linea { white-space: nowrap; }
.chipop { display: inline-flex; align-items: center; gap: 5px; font-size: 6.2pt; font-weight: 600; color: #14532d; background: #ecf7ef;
          border: 1px solid #b7e2c4; border-radius: 999px; padding: 2px 8px; }
"""


def render(browser, html, w, h, nombre):
    page = browser.new_page()
    page.set_content(f'<!doctype html><html><head><meta charset="utf-8"><style>{CSS}</style></head><body>'
                     f'<div style="width:{w}pt">{html}</div></body></html>')
    page.evaluate("document.fonts.ready")
    alto = page.evaluate("document.body.scrollHeight") * 0.75 + 1  # px → pt
    ruta = TMP / f"{nombre}.pdf"
    page.pdf(path=str(ruta), width=f"{w / 72}in", height=f"{max(alto, 10) / 72}in", print_background=True,
             margin={"top": "0", "bottom": "0", "left": "0", "right": "0"})
    page.close()
    if h and alto > h + 1.5:
        raise SystemExit(f"{nombre}: el recuadro mide {alto:.0f} pt y solo hay {h} pt")
    return ruta, alto


def estampar(pagina, browser, html, x, y, w, h, nombre):
    ruta, alto = render(browser, html, w, h, nombre)
    src = fitz.open(ruta)
    pagina.show_pdf_page(fitz.Rect(x, y, x + w, y + alto), src, 0, keep_proportion=False)
    return y + alto


def tapar(pagina, rect, color_en=None):
    """Pinta el rectángulo con el color del fondo, tomado de un punto (x, y) de la misma página."""
    px, py = color_en
    pix = pagina.get_pixmap(clip=fitz.Rect(px, py, px + 1, py + 1), dpi=72)
    r, g, b = pix.pixel(0, 0)[:3]
    pagina.draw_rect(rect, color=None, fill=(r / 255, g / 255, b / 255), overlay=True)


def tapar_degradado(pagina, rect, fila_y):
    """Tapa con una franja que copia, columna por columna, los colores de la fila fila_y (fondos en degradado)."""
    clip = fitz.Rect(rect.x0, fila_y, rect.x1, fila_y + 0.5)
    pix = pagina.get_pixmap(clip=clip, dpi=288)
    franja = fitz.Pixmap(fitz.csRGB, fitz.IRect(0, 0, pix.width, 1), False)
    for x in range(pix.width):
        franja.set_pixel(x, 0, pix.pixel(x, 0)[:3])
    pagina.insert_image(rect, pixmap=franja, keep_proportion=False, overlay=True)


CRED_WEB = """<div class="cred"><div class="cab"><b>Cuenta de prueba · plataforma web</b><span>los 3 roles de la web activos</span></div>
<div class="cuerpo"><div class="fila"><span class="k">Dirección</span><span class="v chico">https://monitoreo.agricolariachuelo.org</span></div>
<div class="fila"><span class="k">Usuario</span><span class="v">testeador@gmail.com</span></div>
<div class="fila"><span class="k">Contraseña</span><span class="v">Tester12345</span></div>
<div style="font-size:8pt;margin-top:5px">Roles activos: <span class="chip">Administrador</span><span class="chip">Especialista fitosanitario</span><span class="chip">Supervisor</span></div></div></div>"""

CRED_APP = """<div class="cred app"><div class="cab"><b>Cuenta de prueba · app móvil</b><span>operador de campo</span></div>
<div class="cuerpo"><div class="fila"><span class="k">Usuario</span><span class="v">testeador2@gmail.com</span></div>
<div class="fila"><span class="k">Contraseña</span><span class="v">Tester12345</span></div>
<div style="font-size:8pt;margin-top:5px">Rol activo: <span class="chip">Operador de campo</span> · controlador, cámaras, sincronizar y «Ubicar plaga».</div></div></div>"""


def web(browser):
    doc = fitz.open(WEB_IN)
    # p. 4: cuentas de prueba debajo de «Antes de empezar»
    p = doc[3]
    html = ('<h2><span class="n">5</span>Cuentas de prueba para evaluar</h2>' + CRED_WEB +
            '<div class="nota info"><span class="t">Un solo perfil con las funciones de los tres tipos de usuario</span>'
            'La cuenta <b>testeador@gmail.com</b> tiene activos a la vez los roles <b>Administrador</b>, <b>Especialista '
            'fitosanitario</b> y <b>Supervisor</b>. Los permisos se suman, así que con ella puedes usar <b>todas las funciones '
            'de esos tres tipos de usuario</b>: decidir y corregir casos (especialista); panel, mapa, plano, sesiones, reportes, '
            'avisos y catálogos (supervisor); y usuarios, celulares, destinatarios, papelera, limpieza y auditoría '
            '(administrador). En la tabla de la sección 2 tienes marcadas las tres columnas. Por ser administrador también '
            'puede entrar a la app móvil.</div>'
            '<div class="nota aviso"><span class="t">Es una cuenta compartida</span><ul>'
            '<li>No cambies su contraseña ni la bloquees: la usan todos los evaluadores.</li>'
            '<li>Para probar un rol suelto, el bloqueo por intentos o la contraseña temporal, crea una cuenta nueva en '
            '«Usuarios → Nueva cuenta» (capítulo 13).</li>'
            '<li>La app móvil tiene su propia cuenta de prueba: <b>testeador2@gmail.com</b> / <b>Tester12345</b> '
            '(operador de campo; ver el manual de la app).</li>'
            '<li>Para copiar el usuario o la contraseña, selecciona el texto del recuadro.</li></ul></div>')
    estampar(p, browser, html, 48, 384, 500, 420, "web_p4")
    # p. 28: la nota y las casillas de rol de la solicitud (captura) y el paso 1
    p = doc[27]
    tapar_degradado(p, fitz.Rect(86, 540.3, 420, 549.8), 539.6)
    estampar(p, browser, '<div class="linea" style="font-size:5.25pt;color:#667085">sde la app móvil. Al aprobarlas quedan '
             'como «Operador de campo» (solo app); no se elige rol.</div>', 87, 541.2, 330, 9, "web_p28_nota")
    tapar_degradado(p, fitz.Rect(88, 572.5, 368, 591), 591.6)
    estampar(p, browser, '<div style="line-height:1"><span class="chipop">✓ Operador de campo · app móvil</span></div>', 90, 576, 200, 18, "web_p28_chip")
    tapar(p, fitz.Rect(70, 741, 548, 756.5), color_en=(545, 748))
    estampar(p, browser, '<div class="linea" style="font-size:9.1pt">«Solicitudes pendientes»: pulsa «Aprobar» (queda como operador de campo) o «Rechazar».</div>', 72, 741.6, 475, 14, "web_p28_paso1")
    # p. 29: paso 4
    p = doc[28]
    tapar(p, fitz.Rect(70, 71, 548, 87), color_en=(545, 79))
    estampar(p, browser, '<div class="linea" style="font-size:9.1pt">En «Todas las cuentas»: «Roles» (solo web), «Contraseña temporal», «Bloquear» o «Desbloquear».</div>', 72, 72.4, 475, 14, "web_p29_paso4")
    doc.set_metadata({**doc.metadata, "title": "Manual de usuario: plataforma web"})
    doc.save(OUT / "Manual_de_usuario_Plataforma_Web.pdf", garbage=4, deflate=True)


def app(browser):
    doc = fitz.open(APP_IN)
    p = doc[3]
    html = ('<h2 class="azul"><span class="n">4</span>Cuentas de prueba para evaluar</h2>' + CRED_APP +
            '<div class="nota info"><span class="t">Úsala en los tres celulares</span>Inicia sesión con esta cuenta en el '
            'controlador y en las dos cámaras (la primera vez, con internet). Luego elige la función de cada celular '
            '(capítulo 4).</div>'
            '<div class="nota info"><span class="t">¿Y la cuenta de la web?</span><b>testeador@gmail.com</b> / '
            '<b>Tester12345</b> tiene los roles Administrador, Especialista fitosanitario y Supervisor. En la app entra como '
            'administrador: puede monitorear, sincronizar y usar «Ubicar plaga».</div>'
            '<div class="nota aviso"><span class="t">Cuentas compartidas</span>No cambies su contraseña. Si pides una cuenta '
            'nueva con «Crear cuenta», el formulario no pide rol: el administrador la aprueba en la web y queda como '
            '<b>operador de campo</b>. Para copiar el usuario o la contraseña, selecciona el texto del recuadro.</div>')
    estampar(p, browser, html, 48, 222, 500, 560, "app_p4")
    p = doc[5]
    html = ('<div class="nota info" style="margin:0"><span class="t">Cuenta de prueba</span>'
            'Usuario <b>testeador2@gmail.com</b> · contraseña <b>Tester12345</b> (operador de campo). '
            'Las cuentas pedidas con «Crear cuenta» no eligen rol: al aprobarlas quedan como operador de campo.</div>')
    estampar(p, browser, html, 309, 486, 245, 120, "app_p6")
    doc.set_metadata({**doc.metadata, "title": "Manual de usuario: app móvil"})
    doc.save(OUT / "Manual_de_usuario_App_Movil.pdf", garbage=4, deflate=True)


if __name__ == "__main__":
    with sync_playwright() as pw:
        b = pw.chromium.launch(executable_path="/usr/bin/google-chrome")
        web(b)
        app(b)
        b.close()
    print("ok")
