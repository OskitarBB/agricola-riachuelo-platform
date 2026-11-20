# diagramas.py — figuras SVG (arquitectura, flujo de negocio, estados del caso y despliegue).

DEFS = """<defs>
<marker id="fl" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
<path d="M0 0 10 5 0 10z" fill="#475467"/></marker>
<marker id="flv" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
<path d="M0 0 10 5 0 10z" fill="#1f6b3a"/></marker>
</defs>"""


def caja(x, y, w, h, titulo, sub="", fondo="#fff", borde="#98a2b3", color="#1d2939", r=8, tam=11, sub_tam=8.5, grueso=700, sub_color="#475467"):
    s = f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{fondo}" stroke="{borde}" stroke-width="1.3"/>'
    if sub:
        lineas = sub.split("|")
        cy = y + h / 2 - (len(lineas) * (sub_tam + 2)) / 2 - 1
        s += f'<text x="{x + w / 2}" y="{cy}" text-anchor="middle" font-size="{tam}" font-weight="{grueso}" fill="{color}">{titulo}</text>'
        for i, l in enumerate(lineas):
            s += (f'<text x="{x + w / 2}" y="{cy + (i + 1) * (sub_tam + 2.5) + 1}" text-anchor="middle" '
                  f'font-size="{sub_tam}" fill="{sub_color}">{l}</text>')
    else:
        s += (f'<text x="{x + w / 2}" y="{y + h / 2 + tam / 3}" text-anchor="middle" font-size="{tam}" '
              f'font-weight="{grueso}" fill="{color}">{titulo}</text>')
    return s


def flecha(x1, y1, x2, y2, txt="", punteada=False, color="#475467", dx=0, dy=-5, marcador="fl", tam=8, ancla="middle"):
    d = ' stroke-dasharray="5 4"' if punteada else ""
    s = (f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{color}" stroke-width="1.4"{d} '
         f'marker-end="url(#{marcador})"/>')
    if txt:
        mx, my = (x1 + x2) / 2 + dx, (y1 + y2) / 2 + dy
        s += f'<text x="{mx}" y="{my}" text-anchor="{ancla}" font-size="{tam}" fill="#344054">{txt}</text>'
    return s


def svg(w, h, cuerpo):
    return (f'<svg viewBox="0 0 {w} {h}" xmlns="http://www.w3.org/2000/svg" font-family="Inter, sans-serif">'
            f'{DEFS}{cuerpo}</svg>')


def arquitectura():
    c = ""
    # zonas
    c += '<rect x="8" y="30" width="200" height="330" rx="12" fill="#f6fbf7" stroke="#93c5a2" stroke-dasharray="6 4"/>'
    c += '<text x="108" y="22" text-anchor="middle" font-size="9.5" font-weight="800" fill="#14532d" letter-spacing="1">EN EL CAMPO · SIN INTERNET</text>'
    c += '<rect x="250" y="30" width="235" height="330" rx="12" fill="#f2f4f7" stroke="#98a2b3"/>'
    c += '<text x="367" y="22" text-anchor="middle" font-size="9.5" font-weight="800" fill="#344054" letter-spacing="1">SERVIDOR EN LA NUBE (VPS)</text>'
    c += '<rect x="525" y="30" width="167" height="330" rx="12" fill="#fdf8ee" stroke="#e7c873"/>'
    c += '<text x="608" y="22" text-anchor="middle" font-size="9.5" font-weight="800" fill="#8a6408" letter-spacing="1">SERVICIOS EXTERNOS</text>'
    # campo
    c += caja(38, 50, 140, 52, "Cámara 1", "foto + control de calidad", "#fff", "#1f6b3a")
    c += caja(28, 160, 160, 70, "Controlador", "sesión, órdenes, GPS|guarda todo (SQLite)", "#1f6b3a", "#14532d", "#fff", sub_color="#d9efe0")
    c += caja(38, 290, 140, 52, "Cámara 2", "foto + control de calidad", "#fff", "#1f6b3a")
    c += flecha(108, 155, 108, 106, "Wi-Fi local", True, "#1f6b3a", 30, 2, "flv")
    c += flecha(108, 235, 108, 286, "Wi-Fi local", True, "#1f6b3a", 30, 2, "flv")
    c += '<text x="108" y="252" text-anchor="middle" font-size="7.5" fill="#14532d"> </text>'
    # servidor
    c += caja(275, 48, 185, 40, "Traefik · HTTPS", "certificado Let's Encrypt", "#fff", "#667085", tam=10)
    c += caja(275, 120, 185, 78, "Web + API (Django)", "páginas HTMX y /api/v1|gunicorn · contenedor «web»", "#fff", "#1d5fd1", "#1849a9")
    c += caja(275, 246, 185, 72, "Worker (Django)", "IA YOLO (ONNX) · avisos|papelera · contenedor «worker»", "#fff", "#6941c6", "#53389e")
    c += flecha(367, 92, 367, 116)
    c += '<text x="367" y="345" text-anchor="middle" font-size="8" fill="#475467">Docker · usuario sin privilegios · disco de solo lectura</text>'
    # externos
    c += caja(545, 60, 128, 58, "Supabase", "PostgreSQL · datos", "#fff", "#1f6b3a", "#14532d")
    c += caja(545, 160, 128, 58, "Cloudinary", "fotos privadas", "#fff", "#b8860b", "#8a6408")
    c += caja(545, 262, 128, 58, "Telegram", "Bot API · avisos", "#fff", "#1d5fd1", "#1849a9")
    # flechas
    c += flecha(190, 182, 271, 150, "datos (HTTPS + JWT)", False, dx=-2, dy=-12, tam=7.5)
    c += '<path d="M190 222 H515 L541 204" fill="none" stroke="#475467" stroke-width="1.4" marker-end="url(#fl)"/>'
    c += '<text x="300" y="236" text-anchor="middle" font-size="8" fill="#344054">foto directa con ticket firmado</text>'
    c += flecha(462, 140, 541, 92, "datos", False, dx=4, dy=-4)
    c += flecha(462, 166, 541, 176, "firma tickets / URLs", False, dx=0, dy=-6, tam=7.5)
    c += flecha(462, 272, 541, 210, "descarga foto", False, dx=8, dy=12, tam=7.5)
    c += flecha(462, 296, 541, 291, "avisos", False, dy=-5)
    c += flecha(440, 244, 440, 202, "", False)
    c += '<text x="446" y="214" text-anchor="start" font-size="7.5" fill="#344054">cola ai_tasks</text>'
    # personas
    c += '<rect x="250" y="380" width="442" height="46" rx="10" fill="#fff" stroke="#d0d5dd"/>'
    c += ('<text x="471" y="399" text-anchor="middle" font-size="10" font-weight="800" fill="#1d2939">Personas</text>'
          '<text x="471" y="414" text-anchor="middle" font-size="8.3" fill="#475467">Navegador (HTTPS): administrador · especialista · supervisor'
          '   |   Telegram: jefe de fundo · supervisor de zona</text>')
    c += '<path d="M262 380 V68 H271" fill="none" stroke="#98a2b3" stroke-width="1.4" marker-end="url(#fl)"/>'
    c += '<text x="8" y="440" font-size="8" fill="#667085">Líneas punteadas: red local del campo (sin internet). Líneas sólidas: internet con HTTPS.</text>'
    return svg(700, 446, c)


def flujo_negocio():
    carriles = [("Operador", "#eaf5ec", "#1f6b3a"), ("Sistema e IA", "#f4f0fd", "#6941c6"),
                ("Especialista", "#fdf6e3", "#b8860b"), ("Jefe / supervisor", "#eaf1fd", "#1d5fd1")]
    c = ""
    y0, alto = 10, 92
    for i, (n, fondo, borde) in enumerate(carriles):
        y = y0 + i * alto
        c += f'<rect x="4" y="{y}" width="692" height="{alto - 4}" rx="9" fill="{fondo}" stroke="{borde}" stroke-opacity=".45"/>'
        c += (f'<text x="20" y="{y + alto / 2 - 2}" transform="rotate(-90 20 {y + alto / 2 - 2})" text-anchor="middle" '
              f'font-size="7.6" font-weight="800" fill="{borde}">{n.split(" · ")[0]}</text>')
    def b(x, carril, t, s, borde="#98a2b3", w=100, h=56):
        y = y0 + carril * alto + (alto - 4 - h) / 2
        return caja(x, y, w, h, t, s, "#fff", borde, tam=8.8, sub_tam=7.2), (x, y, w, h)
    piezas = {}
    defs = [
        ("prep", 34, 0, "1 Preparar", "catálogos y|3 celulares en Wi-Fi", "#1f6b3a"),
        ("ses", 146, 0, "2 Sesión", "QR + prueba corta|(RF11)", "#1f6b3a"),
        ("cap", 258, 0, "3 Recorrer", "lateral A y B|calidad y repetir", "#1f6b3a"),
        ("sync", 370, 0, "4 Sincronizar", "al volver la señal|(RF04, RF05)", "#1f6b3a"),
        ("ia", 370, 1, "5 Analizar (IA)", "triage: descarta,|revisa o confirma", "#6941c6"),
        ("dec", 482, 2, "6 Decidir", "confirma, posible,|descarta, insuficiente", "#b8860b"),
        ("aviso", 588, 1, "7 Avisar", "Telegram a los|destinatarios del lote", "#6941c6"),
        ("acc", 588, 3, "8 Actuar", "«Ubicar plaga» y|«Cómo llegar»", "#1d5fd1"),
        ("seg", 482, 3, "Seguimiento", "panel, mapa, plano,|reportes CSV", "#1d5fd1"),
    ]
    for k, x, carril, t, s, borde in defs:
        txt, geo = b(x, carril, t, s, borde)
        c += txt
        piezas[k] = geo
    def der(a, bb):
        xa, ya, wa, ha = piezas[a]; xb, yb, wb, hb = piezas[bb]
        return flecha(xa + wa, ya + ha / 2, xb - 3, yb + hb / 2)
    c += der("prep", "ses") + der("ses", "cap") + der("cap", "sync")
    x, y, w, h = piezas["sync"]; c += flecha(x + w / 2, y + h, x + w / 2, piezas["ia"][1] - 3)
    xi, yi, wi, hi = piezas["ia"]; xd, yd, wd, hd = piezas["dec"]
    c += f'<path d="M{xi + wi} {yi + hi / 2 + 8} H{xd + wd / 2} V{yd - 3}" fill="none" stroke="#475467" stroke-width="1.4" marker-end="url(#fl)"/>'
    c += f'<text x="{xi + wi + 6}" y="{yi + hi / 2 + 20}" font-size="7.2" fill="#344054">pendiente</text>'
    xa, ya, wa, ha = piezas["aviso"]
    c += f'<path d="M{xd + wd} {yd + hd / 2} H{xa + wa / 2} V{ya + ha + 3}" fill="none" stroke="#475467" stroke-width="1.4" marker-end="url(#fl)"/>'
    c += f'<text x="{xd + wd + 4}" y="{yd + hd / 2 - 4}" font-size="7.2" fill="#344054">confirmado</text>'
    c += f'<path d="M{xi + wi} {yi + 12} H{xa - 3}" fill="none" stroke="#c11574" stroke-width="1.4" stroke-dasharray="5 3" marker-end="url(#fl)"/>'
    c += f'<text x="{xi + wi + 6}" y="{yi + 6}" font-size="7" fill="#c11574">confirmado por IA (alta confianza · SC-03)</text>'
    c += flecha(xa + wa / 2, ya + ha, xa + wa / 2, piezas["acc"][1] - 3)
    xs, ys, ws, hs = piezas["seg"]
    c += f'<path d="M{xd + wd / 2} {yd + hd} V{ys - 3}" fill="none" stroke="#98a2b3" stroke-width="1.2" stroke-dasharray="3 3" marker-end="url(#fl)"/>'
    return svg(700, y0 + 4 * alto, c)


def estados():
    c = ""
    c += caja(6, 120, 92, 46, "Foto llega", "al servidor", "#fff", "#98a2b3", tam=9, sub_tam=7.5)
    c += caja(130, 120, 100, 46, "La IA analiza", "worker · YOLO", "#f4f0fd", "#6941c6", "#53389e", tam=9, sub_tam=7.5)
    c += caja(262, 30, 128, 46, "Descartada por la IA", "sin caso · se puede rescatar", "#f2f4f7", "#98a2b3", tam=8.8, sub_tam=7)
    c += caja(262, 120, 128, 46, "Pendiente de revisión", "caso para el especialista", "#fff4e5", "#ef8a17", "#9a4a00", tam=8.8, sub_tam=7)
    c += caja(262, 212, 128, 46, "Confirmado por IA", "aviso · falta el especialista", "#fdeaf3", "#c11574", "#9e165f", tam=8.8, sub_tam=7)
    c += flecha(100, 143, 126, 143)
    c += flecha(232, 136, 258, 60)
    c += flecha(232, 143, 258, 143)
    c += flecha(232, 150, 258, 228)
    c += '<text x="470" y="18" text-anchor="middle" font-size="8.5" font-weight="800" fill="#8a6408" letter-spacing=".8">EL ESPECIALISTA DECIDE</text>'
    est = [("Confirmado por especialista", "aviso por Telegram", "#e7f6ec", "#1f6b3a", "#14532d", 30),
           ("Posible plaga", "sin aviso · visible en la app", "#fdf0e8", "#ef6820", "#9a3f12", 92),
           ("Descartado", "no era plaga", "#f2f4f7", "#667085", "#344054", 154),
           ("Evidencia insuficiente", "volver a fotografiar", "#eef4fe", "#1d5fd1", "#1849a9", 216)]
    for t, s, f, bo, co, y in est:
        c += caja(430, y, 150, 44, t, s, f, bo, co, tam=8.8, sub_tam=7)
        c += flecha(392, 143, 426, y + 22, color="#b8860b")
    c += f'<path d="M326 258 V284 H505 V262" fill="none" stroke="#c11574" stroke-width="1.2" stroke-dasharray="4 3" marker-end="url(#fl)"/>'
    c += '<text x="415" y="296" text-anchor="middle" font-size="7.4" fill="#9e165f">el especialista puede confirmarlo o corregirlo</text>'
    c += f'<path d="M326 28 V10 H120 V116" fill="none" stroke="#667085" stroke-width="1.1" stroke-dasharray="4 3" marker-end="url(#fl)"/>'
    c += '<text x="210" y="7" text-anchor="middle" font-size="7.2" fill="#475467">«Abrir caso para revisión» (rescate manual)</text>'
    c += caja(600, 92, 94, 104, "Corrección", "con motivo;|la anterior queda|en el historial", "#fff", "#d0d5dd", tam=8.6, sub_tam=7)
    return svg(700, 304, c)


def despliegue():
    c = ""
    pasos_web = [("VS Code", "cambios y pruebas"), ("GitHub", "repositorio"), ("VPS", "descarga el código"),
                 ("Docker Compose", "construye, migra|y reinicia"), ("En línea", "web + worker")]
    pasos_app = [("VS Code", "validate: tipos,|lint y Jest"), ("GitHub", "repositorio"), ("Expo EAS", "compila el APK"),
                 ("Enlace / QR", "descarga del .apk"), ("3 celulares", "misma versión")]
    for fila, (nombre, pasos, borde) in enumerate([("WEB", pasos_web, "#1d5fd1"), ("APP", pasos_app, "#1f6b3a")]):
        y = 18 + fila * 78
        c += f'<text x="6" y="{y + 30}" font-size="9" font-weight="800" fill="{borde}">{nombre}</text>'
        for i, (t, s) in enumerate(pasos):
            x = 46 + i * 131
            c += caja(x, y, 112, 50, t, s, "#fff", borde, tam=9, sub_tam=7.2)
            if i:
                c += flecha(x - 19, y + 25, x - 3, y + 25)
    return svg(700, 172, c)
