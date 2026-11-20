# base.py — estilos, íconos y componentes HTML de la «Documentación del sistema y guía de pruebas».
import html

E = html.escape

COLORES = {
    # nombre: (fuerte, oscuro, tinte, borde-tinte)
    "verde": ("#1f6b3a", "#14532d", "#eaf5ec", "#bfe0c8"),
    "rojo": ("#c0392b", "#9b2c22", "#fdecea", "#f5c2bc"),
    "oro": ("#b8860b", "#8a6408", "#fdf6e3", "#f0dca4"),
    "azul": ("#1d5fd1", "#1849a9", "#eaf1fd", "#bcd2f7"),
    "pizarra": ("#344054", "#1d2939", "#eef1f6", "#cdd5df"),
    "teal": ("#0f766e", "#115e59", "#e6f6f4", "#b2e0da"),
    "violeta": ("#6941c6", "#53389e", "#f4f0fd", "#d6ccf5"),
    "naranja": ("#c4561b", "#9a3f12", "#fdf0e8", "#f3cdb3"),
}

CSS = r"""
@page { size: A4; margin: 15mm 14mm 17mm 14mm; }
* { box-sizing: border-box; }
html { -webkit-print-color-adjust: exact; print-color-adjust: exact; }
body { font-family: 'Inter', sans-serif; font-size: 9.3pt; line-height: 1.45; color: #1d2939; margin: 0;
       font-feature-settings: "kern" 1; }
b, strong { font-weight: 700; }
.capitulo { break-before: page; }
.capitulo.sin-salto { break-before: auto; }
.cab { position: relative; overflow: hidden; border-radius: 12px; padding: 13px 20px 15px; color: #fff; margin-bottom: 13px; }
.cab::before { content: ""; position: absolute; right: -40px; top: -70px; width: 210px; height: 210px; border-radius: 50%;
               background: rgba(255,255,255,.08); }
.cab::after { content: ""; position: absolute; right: 80px; top: 40px; width: 120px; height: 120px; border-radius: 50%;
              background: rgba(255,255,255,.05); }
.cab .kicker { font-size: 7pt; font-weight: 800; letter-spacing: .14em; text-transform: uppercase; opacity: .95; }
.cab .kicker .chip { margin-left: 6px; letter-spacing: .02em; text-transform: none; background: rgba(255,255,255,.2);
                     color: #fff; border: 0; font-weight: 700; }
.cab h1 { margin: 4px 0 0; font-size: 18.5pt; font-weight: 800; letter-spacing: -.01em; display: flex; align-items: center; gap: 10px; }
.cab h1 svg { width: 21px; height: 21px; stroke: #fff; fill: none; stroke-width: 2; flex: none; }
.pocas { display: flex; gap: 14px; border-left: 4px solid; border-radius: 0 10px 10px 0; padding: 9px 14px; margin: 0 0 14px; }
.pocas .lbl { font-size: 6.6pt; font-weight: 800; letter-spacing: .12em; text-transform: uppercase; white-space: nowrap; padding-top: 2px; }
.pocas .txt { font-size: 10pt; line-height: 1.5; }
h2 { font-size: 12pt; font-weight: 800; color: #14532d; margin: 15px 0 7px; display: flex; align-items: center; gap: 8px;
     break-after: avoid; }
h2 .n { display: inline-flex; align-items: center; justify-content: center; width: 17px; height: 17px; border-radius: 4px;
        color: #fff; font-size: 8pt; font-weight: 800; flex: none; }
h3 { font-size: 10pt; font-weight: 800; color: #1d2939; margin: 10px 0 4px; break-after: avoid; }
p { margin: 0 0 7px; }
ul, ol { margin: 0 0 7px; padding-left: 16px; }
li { margin: 0 0 2.5px; }
table { width: 100%; border-collapse: separate; border-spacing: 0; font-size: 8.1pt; line-height: 1.38; margin: 0 0 10px;
        border: 1px solid #e4e7ec; border-radius: 9px; overflow: hidden; }
thead { display: table-header-group; }
tr { break-inside: avoid; }
th { text-align: left; color: #fff; font-weight: 700; font-size: 7.6pt; padding: 6px 8px; vertical-align: bottom; }
td { padding: 5.5px 8px; vertical-align: top; border-top: 1px solid #eaecf0; }
tbody tr:nth-child(even) td { background: #f9fafb; }
td.cod { font-weight: 800; white-space: nowrap; }
.chip { display: inline-block; font-size: 7pt; font-weight: 700; padding: 1.5px 7px; border-radius: 999px; white-space: nowrap;
        border: 1px solid transparent; line-height: 1.5; }
.c-ok { background: #e7f6ec; color: #146c2e; border-color: #b7e2c4; }
.c-sc { background: #fef4dc; color: #8a5a00; border-color: #f2d58c; }
.c-ac { background: #e8f0fd; color: #1849a9; border-color: #bcd2f7; }
.c-nu { background: #f4f0fd; color: #53389e; border-color: #d6ccf5; }
.c-gr { background: #f2f4f7; color: #344054; border-color: #d0d5dd; }
.c-ro { background: #fdecea; color: #9b2c22; border-color: #f5c2bc; }
.nota { border-radius: 10px; padding: 9px 13px 9px 36px; margin: 8px 0 11px; position: relative; break-inside: avoid; font-size: 8.8pt; }
.nota::before { position: absolute; left: 12px; top: 8px; width: 15px; height: 15px; border-radius: 50%; color: #fff;
                font-weight: 800; font-size: 9pt; text-align: center; line-height: 15px; }
.nota .t { font-weight: 800; display: block; margin-bottom: 1px; }
.nota.info { background: #eef4fe; border: 1px solid #c9dbfa; } .nota.info::before { content: "i"; background: #1d5fd1; }
.nota.info .t { color: #1849a9; }
.nota.aviso { background: #fff8e6; border: 1px solid #f5dc9a; } .nota.aviso::before { content: "!"; background: #c58a00; }
.nota.aviso .t { color: #8a5a00; }
.nota.ok { background: #ecf7ef; border: 1px solid #bfe0c8; } .nota.ok::before { content: "✓"; background: #1f6b3a; }
.nota.ok .t { color: #14532d; }
.nota.mal { background: #fdecea; border: 1px solid #f5c2bc; } .nota.mal::before { content: "×"; background: #c0392b; }
.nota.mal .t { color: #9b2c22; }
.dos { display: grid; grid-template-columns: 1fr 1fr; gap: 14px; }
.tres { display: grid; grid-template-columns: 1fr 1fr 1fr; gap: 10px; }
.tarjeta { border: 1px solid #e4e7ec; border-radius: 10px; padding: 9px 12px; background: #fff; break-inside: avoid; }
.tarjeta h4 { margin: 0 0 3px; font-size: 9pt; font-weight: 800; color: #14532d; }
.tarjeta p, .tarjeta li { font-size: 8.3pt; }
.fig { margin: 4px 0 6px; break-inside: avoid; text-align: center; }
.fig svg { width: 100%; height: auto; }
.pie-fig { font-size: 7.6pt; color: #667085; margin: 2px 0 10px; }
.mono, code { font-family: 'DejaVu Sans Mono', monospace; font-size: 8pt; }
.cred { border: 1.5px solid #1f6b3a; border-radius: 12px; overflow: hidden; break-inside: avoid; margin: 0 0 10px; }
.cred .cab-c { background: linear-gradient(90deg,#14532d,#1f6b3a); color: #fff; padding: 7px 13px; display: flex;
               justify-content: space-between; align-items: center; }
.cred .cab-c b { font-size: 10pt; } .cred .cab-c span { font-size: 7.5pt; opacity: .9; }
.cred .cuerpo { padding: 9px 13px 10px; background: #f6fbf7; }
.cred .fila { display: grid; grid-template-columns: 70px 1fr; align-items: center; gap: 8px; margin: 0 0 5px; }
.cred .fila .k { font-size: 7.3pt; font-weight: 800; text-transform: uppercase; letter-spacing: .06em; color: #14532d; }
.cred .fila .v { font-family: 'DejaVu Sans Mono', monospace; font-size: 10pt; font-weight: 700; color: #101828; white-space: nowrap;
                 background: #fff; border: 1px dashed #93c5a2; border-radius: 6px; padding: 3px 9px; }
.cred .fila .v.chico { font-size: 8pt; }
.cred .roles { margin-top: 6px; font-size: 8.2pt; }
.cred.app { border-color: #1d5fd1; } .cred.app .cab-c { background: linear-gradient(90deg,#1849a9,#1d5fd1); }
.cred.app .cuerpo { background: #f3f7fe; } .cred.app .fila .k { color: #1849a9; } .cred.app .fila .v { border-color: #9dbcf2; }
.pasos { counter-reset: p; list-style: none; padding: 0; }
.pasos > li { counter-increment: p; position: relative; padding-left: 27px; margin-bottom: 7px; break-inside: avoid; }
.pasos > li::before { content: counter(p); position: absolute; left: 0; top: 0; width: 19px; height: 19px; border-radius: 50%;
                      background: #1f6b3a; color: #fff; font-weight: 800; font-size: 8pt; text-align: center; line-height: 19px; }
.pasos > li b.t { display: block; color: #14532d; }
.sc { border: 1px solid #e4e7ec; border-radius: 11px; margin: 0 0 12px; overflow: hidden; break-inside: avoid-page; }
.sc .cabsc { display: flex; justify-content: space-between; align-items: center; padding: 8px 13px; color: #fff;
             background: linear-gradient(90deg,#9a3f12,#c4561b); }
.sc .cabsc b { font-size: 10.5pt; } .sc .cabsc span { font-size: 7.6pt; }
.sc table { border: 0; border-radius: 0; margin: 0; }
.sc td.k { width: 26%; background: #fdf0e8 !important; font-weight: 700; color: #7a3410; font-size: 7.6pt; }
.hu { border: 1px solid #e4e7ec; border-left: 4px solid #6941c6; border-radius: 0 10px 10px 0; padding: 8px 12px; margin: 0 0 9px;
      break-inside: avoid; }
.hu .top { display: flex; justify-content: space-between; align-items: baseline; gap: 10px; }
.hu .top b { color: #53389e; font-size: 9.6pt; }
.hu .como { margin: 3px 0 4px; font-size: 8.8pt; }
.hu ul { margin: 0 0 3px; } .hu li { font-size: 8.1pt; }
.hu .traza { font-size: 7.6pt; color: #475467; }
.hu.of { border-left-color: #1f6b3a; } .hu.of .top b { color: #14532d; }
.toc { width: 100%; border: 0; font-size: 9.6pt; }
.toc td { border: 0; padding: 4.2px 4px; background: #fff !important; }
.toc td.n { width: 26px; font-weight: 800; color: #1f6b3a; }
.toc td.p { width: 30px; text-align: right; font-weight: 700; }
.toc td.t { border-bottom: 1px dotted #c7ccd4 !important; }
.ok-col { text-align: center; width: 30px; }
.peq { font-size: 7.8pt; color: #475467; }
.leyenda { display: flex; gap: 8px; flex-wrap: wrap; margin: 2px 0 9px; font-size: 7.8pt; align-items: center; }
"""

ICONOS = {
    "alerta": '<path d="M10.3 3.9 1.8 18a2 2 0 0 0 1.7 3h16.9a2 2 0 0 0 1.7-3L13.7 3.9a2 2 0 0 0-3.4 0z"/><path d="M12 9v4"/><path d="M12 17h.01"/>',
    "hoja": '<path d="M11 20A7 7 0 0 1 9.8 6.1C15.5 5 17 4.5 19 2c1 2 2 4.2 2 8 0 5.5-4.8 10-10 10Z"/><path d="M2 21c0-3 1.9-5.4 5.1-6"/>',
    "flujo": '<rect x="3" y="3" width="6" height="6" rx="1"/><rect x="15" y="15" width="6" height="6" rx="1"/><path d="M6 9v3a3 3 0 0 0 3 3h6"/>',
    "servidor": '<rect x="2" y="3" width="20" height="7" rx="2"/><rect x="2" y="14" width="20" height="7" rx="2"/><path d="M6 6.5h.01M6 17.5h.01"/>',
    "herramienta": '<path d="M14.7 6.3a4 4 0 0 0-5.4 5.4L3 18l3 3 6.3-6.3a4 4 0 0 0 5.4-5.4l-2.5 2.5-2.4-.6-.6-2.4z"/>',
    "usuarios": '<path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M22 21v-2a4 4 0 0 0-3-3.9M16 3.1a4 4 0 0 1 0 7.8"/>',
    "check": '<path d="M20 6 9 17l-5-5"/>',
    "lista": '<path d="M8 6h13M8 12h13M8 18h13M3 6h.01M3 12h.01M3 18h.01"/>',
    "capas": '<path d="m12 2 10 5-10 5L2 7z"/><path d="m2 17 10 5 10-5"/><path d="m2 12 10 5 10-5"/>',
    "cambio": '<path d="M17 3l4 4-4 4"/><path d="M3 7h18"/><path d="M7 21l-4-4 4-4"/><path d="M21 17H3"/>',
    "escudo": '<path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/>',
    "web": '<circle cx="12" cy="12" r="10"/><path d="M2 12h20M12 2a15 15 0 0 1 0 20M12 2a15 15 0 0 0 0 20"/>',
    "movil": '<rect x="6" y="2" width="12" height="20" rx="2"/><path d="M11 18h2"/>',
    "enlace": '<path d="M10 13a5 5 0 0 0 7.5.5l3-3a5 5 0 0 0-7-7l-1.7 1.7"/><path d="M14 11a5 5 0 0 0-7.5-.5l-3 3a5 5 0 0 0 7 7l1.7-1.7"/>',
    "libro": '<path d="M4 19.5A2.5 2.5 0 0 1 6.5 17H20V3H6.5A2.5 2.5 0 0 0 4 5.5z"/><path d="M4 19.5V21h16"/>',
    "indice": '<path d="M3 6h18M3 12h18M3 18h12"/>',
    "regla": '<path d="M9 11l3 3L22 4"/><path d="M21 12v7a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h11"/>',
}


def icono(nombre):
    return f'<svg viewBox="0 0 24 24" stroke-linecap="round" stroke-linejoin="round">{ICONOS[nombre]}</svg>'


def cabecera(num, chip, titulo, color, ico, pocas, sin_salto=False):
    f, o, t, b = COLORES[color]
    kicker = f"CAPÍTULO {num}" if num else "DOCUMENTACIÓN DEL SISTEMA Y GUÍA DE PRUEBAS"
    chip_html = f'<span class="chip">{E(chip)}</span>' if chip else ""
    pocas_html = ""
    if pocas:
        pocas_html = (f'<div class="pocas" style="border-color:{f};background:{t}"><div class="lbl" style="color:{f}">'
                      f'En pocas palabras</div><div class="txt">{pocas}</div></div>')
    clase = "capitulo sin-salto" if sin_salto else "capitulo"
    return (f'<section class="{clase}" data-cap="{num}" data-titulo="{E(titulo)}">'
            f'<div class="cab" style="background:linear-gradient(120deg,{o},{f})"><div class="kicker">{kicker}{chip_html}</div>'
            f'<h1>{icono(ico)}<span class="tit">{E(titulo)}</span></h1></div>{pocas_html}')


def h2(n, texto, color="verde"):
    f = COLORES[color][0]
    return f'<h2><span class="n" style="background:{f}">{n}</span>{texto}</h2>'


def tabla(cabeceras, filas, color="verde", anchos=None, clases=None):
    f = COLORES[color][0]
    cols = ""
    if anchos:
        cols = "<colgroup>" + "".join(f'<col style="width:{a}">' for a in anchos) + "</colgroup>"
    th = "".join(f"<th>{c}</th>" for c in cabeceras)
    cuerpo = []
    for fila in filas:
        tds = []
        for i, celda in enumerate(fila):
            cl = (clases or {}).get(i, "")
            estilo = f' style="color:{COLORES[color][1]}"' if cl == "cod" else ""
            tds.append(f'<td class="{cl}"{estilo}>{celda}</td>')
        cuerpo.append("<tr>" + "".join(tds) + "</tr>")
    return (f'<table>{cols}<thead><tr style="background:{f}">{th}</tr></thead><tbody>{"".join(cuerpo)}</tbody></table>')


def nota(tipo, titulo, texto):
    t = f'<span class="t">{titulo}</span>' if titulo else ""
    return f'<div class="nota {tipo}">{t}{texto}</div>'


def chip(texto, clase="c-ok"):
    return f'<span class="chip {clase}">{texto}</span>'


OK = chip("Cumple")


def sc(*codigos):
    return chip("Cumple · " + ", ".join(codigos), "c-sc")


def ac(*codigos):
    return chip("Cumple · aclarado en " + ", ".join(codigos), "c-ac")
