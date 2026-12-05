# manuales_v162.py — Manuales v1.6.2 para la auditoría: parte de los PDF v1.6.1 (commit 630e4c5), inserta la página
# «Acceso para evaluadores» (web) / «Descargar la app y cuentas de prueba» (app) como página 3, renumera pies e índice,
# corrige la versión de la portada y estampa recuadros nuevos (textos en paginas_acceso.py).
#   uso: python manuales_v162.py <web_v161.pdf> <app_v161.pdf> <carpeta_salida>
import sys
from pathlib import Path

import pymupdf as fitz
from playwright.sync_api import sync_playwright

import paginas_acceso as P

WEB_IN, APP_IN, OUT = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
TMP = Path(__file__).parent / "tmp"
TMP.mkdir(exist_ok=True)
OUT.mkdir(parents=True, exist_ok=True)

FONTS = "/usr/share/fonts/opentype/inter/"
F_REG, F_MED, F_BOLD = FONTS + "Inter-Regular.otf", FONTS + "Inter-Medium.otf", FONTS + "Inter-Bold.otf"
FR, FM, FB = fitz.Font(fontfile=F_REG), fitz.Font(fontfile=F_MED), fitz.Font(fontfile=F_BOLD)
GRIS_PIE, VERDE = (0x21 / 255, 0x25 / 255, 0x22 / 255), (0x1f / 255, 0x6b / 255, 0x3a / 255)
GRIS_INDICE = (0x3f / 255, 0x4f / 255, 0x45 / 255)
VERSION_NUEVA = "Web v1.6.2 · App 0.6.1"


def fuentes(p):
    p.insert_font(fontname="InterR", fontfile=F_REG)
    p.insert_font(fontname="InterM", fontfile=F_MED)
    p.insert_font(fontname="InterB", fontfile=F_BOLD)


def color_en(p, x, y):
    pix = p.get_pixmap(clip=fitz.Rect(x, y, x + 1, y + 1), dpi=72)
    r, g, b = pix.pixel(0, 0)[:3]
    return (r / 255, g / 255, b / 255)


def quitar_texto(p, rect):
    """Elimina el texto original (no solo lo tapa) para que no quede en la capa de texto ni en las búsquedas."""
    p.add_redact_annot(rect, fill=False)
    p.apply_redactions(images=fitz.PDF_REDACT_IMAGE_NONE, graphics=fitz.PDF_REDACT_LINE_ART_NONE,
                       text=fitz.PDF_REDACT_TEXT_REMOVE)


def tapar(p, rect, muestra):
    color = color_en(p, *muestra)
    quitar_texto(p, rect)
    p.draw_rect(rect, color=None, fill=color, overlay=True)


def tapar_degradado(p, rect, fila_y):
    quitar_texto(p, rect)
    clip = fitz.Rect(rect.x0, fila_y, rect.x1, fila_y + 0.5)
    pix = p.get_pixmap(clip=clip, dpi=288)
    franja = fitz.Pixmap(fitz.csRGB, fitz.IRect(0, 0, pix.width, 1), False)
    for x in range(pix.width):
        franja.set_pixel(x, 0, pix.pixel(x, 0)[:3])
    p.insert_image(rect, pixmap=franja, keep_proportion=False, overlay=True)


def texto_der(p, x_der, y_base, texto, font, nombre, size, color):
    p.insert_text((x_der - font.text_length(texto, fontsize=size), y_base), texto, fontname=nombre, fontsize=size, color=color)


def pie(p, titulo, num, total):
    """Pie igual al de los manuales: «Agrícola Riachuelo · Manual de usuario · …» y «n / total»."""
    fuentes(p)
    y = 825.6
    p.insert_text((42.5, y), "Agrícola Riachuelo", fontname="InterB", fontsize=7.39, color=VERDE)
    x = 42.5 + FB.text_length("Agrícola Riachuelo", fontsize=7.39)
    p.insert_text((x, y), f" · Manual de usuario · {titulo}", fontname="InterR", fontsize=7.39, color=GRIS_PIE)
    texto_der(p, 552.7, y, f"{num} / {total}", FR, "InterR", 7.39, GRIS_PIE)


def renumerar_pie(p, nuevo, total):
    """Tapa «k / N» del pie original (fondo blanco) y escribe el número nuevo en el mismo lugar."""
    tapar(p, fitz.Rect(515, 817.6, 556, 829), (513, 823))
    fuentes(p)
    texto_der(p, 552.7, 825.6, f"{nuevo} / {total}", FR, "InterR", 7.39, GRIS_PIE)


def renumerar_indice(p, desplazamiento):
    """Suma `desplazamiento` a los números de página del índice (columna derecha, x≈541–553.5)."""
    lineas = []
    for b in p.get_text("dict")["blocks"]:
        for ln in b.get("lines", []):
            t = "".join(s["text"] for s in ln["spans"]).strip()
            x0, y0, x1, y1 = ln["bbox"]
            if t.isdigit() and x0 > 530 and 100 < y0 < 700:
                lineas.append((y0, y1, int(t)))
    for y0, y1, n in lineas:
        tapar(p, fitz.Rect(536, y0 - 0.3, 556, y1 + 0.3), (557, (y0 + y1) / 2))
    fuentes(p)
    for y0, y1, n in lineas:
        texto_der(p, 553.5, y1 - 2.35, str(n + desplazamiento), FM, "InterM", 9.19, GRIS_INDICE)
    return len(lineas), max(y1 for _, y1, _ in lineas)


def version_portada(p):
    r = fitz.Rect(440, 779.0, 541, 791.2)
    tapar_degradado(p, r, 792.0)
    fuentes(p)
    texto_der(p, 538.6, 788.0, VERSION_NUEVA, FR, "InterR", 9.49, (0xcf / 255, 0xe3 / 255, 0xd5 / 255))


def render_pdf(browser, html, ruta, pagina_completa=True, ancho=None):
    page = browser.new_page()
    page.set_content(html, wait_until="load")
    page.evaluate("document.fonts.ready")
    if pagina_completa:
        page.pdf(path=str(ruta), width=f"{P.ANCHO_PT / 72}in", height=f"{P.ALTO_PT / 72}in", print_background=True,
                 prefer_css_page_size=True)
    else:
        alto = page.evaluate("document.querySelector('.estampa').getBoundingClientRect().height") * 0.75 + 2
        page.add_style_tag(content=f"@page {{ size: {ancho}pt {alto}pt; margin: 0; }}")
        page.pdf(path=str(ruta), print_background=True, prefer_css_page_size=True,
                 margin={"top": "0", "bottom": "0", "left": "0", "right": "0"})
        page.close()
        d = fitz.open(ruta)
        r = d[0].rect
        if len(d) != 1:
            raise SystemExit(f"{ruta.name}: el recuadro salió en {len(d)} páginas")
        if abs(r.width - ancho) > 2:
            raise SystemExit(f"{ruta.name}: Chrome giró la página ({r.width:.0f}×{r.height:.0f})")
        return alto
    page.close()
    n = len(fitz.open(ruta))
    if n != 1:
        raise SystemExit(f"{ruta.name}: la página nueva ocupa {n} páginas; acorta el contenido")
    return None


def estampar(p, browser, html, x, y, ancho, alto_max, nombre):
    ruta = TMP / f"{nombre}.pdf"
    alto = render_pdf(browser, html, ruta, pagina_completa=False, ancho=ancho)
    if alto > alto_max + 1:
        raise SystemExit(f"{nombre}: mide {alto:.0f} pt y solo hay {alto_max} pt")
    src = fitz.open(ruta)
    p.show_pdf_page(fitz.Rect(x, y, x + ancho, y + alto), src, 0, keep_proportion=False)
    # los enlaces del recuadro estampado se vuelven a crear como anotaciones (show_pdf_page no los copia)
    esc = ancho / src[0].rect.width
    for ln in src[0].get_links():
        if ln.get("uri"):
            r = ln["from"]
            p.insert_link({"kind": fitz.LINK_URI, "uri": ln["uri"],
                           "from": fitz.Rect(x + r.x0 * esc, y + r.y0 * esc, x + r.x1 * esc, y + r.y1 * esc)})
    return y + alto


def nota_indice(p, browser, y, titulo_manual, texto_extra):
    html = P.estampa(P.nota("ok", "Antes del capítulo 1 · página 3",
                            f"<b>{titulo_manual}</b>: {texto_extra}"), 511)
    return estampar(p, browser, html, 42.5, y, 511, 90, f"indice_{titulo_manual[:4]}")


def web(browser):
    doc = fitz.open(WEB_IN)
    total_viejo = len(doc)
    total = total_viejo + 1
    version_portada(doc[0])
    # pies: la página 2 conserva su número; desde la 3 se suma 1 (la página nueva va en la posición 3)
    for i in range(1, total_viejo):
        renumerar_pie(doc[i], i + 1 if i == 1 else i + 2, total)
    _, y_fin = renumerar_indice(doc[1], 1)
    nota_indice(doc[1], browser, y_fin + 22, "Acceso para evaluadores",
                "enlace de ingreso a la web, cuenta de prueba con los tres roles, enlace y QR para descargar la app "
                "móvil (APK) y acciones con efectos reales.")
    # cap. 6 (p. 14 original): la observación es obligatoria al confirmar y en evidencia insuficiente
    estampar(doc[13], browser, P.nota_observacion(), 42.5, 356, 248, 270, "web_p14_obs")
    # cap. 18 (p. 42 original): descargar la app y reportar un problema
    estampar(doc[41], browser, P.recuadro_ayuda_web(), 42.5, 570, 511, 240, "web_p42_ayuda")
    # cap. 19 (p. 43 original): tres problemas más
    estampar(doc[42], browser, P.filas_problemas_web(), 42.8, 562, 511, 245, "web_p43_problemas")
    # página nueva en la posición 3
    ruta = TMP / "web_acceso.pdf"
    render_pdf(browser, P.pagina_web(), ruta)
    doc.insert_pdf(fitz.open(ruta), start_at=2)
    pie(doc[2], "Plataforma web", 3, total)
    doc.set_metadata({**doc.metadata, "title": "Manual de usuario: plataforma web (v1.6.2)",
                      "subject": "Agrícola Riachuelo · Sistema de monitoreo fitosanitario de la vid"})
    salida = OUT / "Manual_de_usuario_Plataforma_Web.pdf"
    doc.save(salida, garbage=4, deflate=True)
    return salida, total


def app(browser):
    doc = fitz.open(APP_IN)
    total_viejo = len(doc)
    total = total_viejo + 1
    version_portada(doc[0])
    for i in range(1, total_viejo):
        renumerar_pie(doc[i], i + 1 if i == 1 else i + 2, total)
    _, y_fin = renumerar_indice(doc[1], 1)
    nota_indice(doc[1], browser, y_fin + 22, "Descargar la app y cuentas de prueba",
                "enlace y QR del APK para Android, pasos de instalación, cuentas de prueba y qué se puede probar con "
                "uno, dos o tres celulares.")
    # cap. 3 (p. 6 original): «En pocas palabras» y paso 1 con el enlace de descarga
    p = doc[5]
    tapar(p, fitz.Rect(158, 136.0, 546, 183.5), (545, 160))
    estampar(p, browser, P.nota_instalar_app_p6(), 159.2, 135.6, 384, 50, "app_p6_pocas")
    tapar(p, fitz.Rect(331, 218.5, 546, 245.5), (545, 232))
    estampar(p, browser, P.paso1_app_p6(), 331.9, 218.6, 212, 30, "app_p6_paso1")
    ruta = TMP / "app_descarga.pdf"
    render_pdf(browser, P.pagina_app(), ruta)
    doc.insert_pdf(fitz.open(ruta), start_at=2)
    pie(doc[2], "App móvil", 3, total)
    doc.set_metadata({**doc.metadata, "title": "Manual de usuario: app móvil (v0.6.1)",
                      "subject": "Agrícola Riachuelo · Sistema de monitoreo fitosanitario de la vid"})
    salida = OUT / "Manual_de_usuario_App_Movil.pdf"
    doc.save(salida, garbage=4, deflate=True)
    return salida, total


if __name__ == "__main__":
    with sync_playwright() as pw:
        b = pw.chromium.launch(executable_path="/usr/bin/google-chrome")
        print(web(b))
        print(app(b))
        b.close()
