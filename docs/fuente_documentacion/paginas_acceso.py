# paginas_acceso.py — HTML de las páginas nuevas de los manuales (acceso para evaluadores, descarga de la app)
# y de los recuadros que se estampan en páginas existentes. Usa los estilos de la documentación del sistema.
import io

import qrcode
import qrcode.image.svg

from base import CSS as CSS_DOC, E, cabecera, h2, nota, tabla

WEB_LOGIN = "https://monitoreo.agricolariachuelo.org/ingresar/?next=/"
WEB_HOST = "monitoreo.agricolariachuelo.org"
APK_URL = "https://expo.dev/accounts/oscar2020/projects/riachuelo-mobile/builds/032aaabd-c58b-4219-ac1d-cf7e5b7eb308"
APK_CORTO = "expo.dev/accounts/oscar2020/projects/riachuelo-mobile/builds/032aaabd-…"
WEB_USER, APP_USER, CLAVE = "testeador@gmail.com", "testeador2@gmail.com", "Tester12345"

ANCHO_PT, ALTO_PT = 594.96, 841.92  # tamaño exacto de las páginas de los manuales

CSS_EXTRA = r"""
@page { size: 594.96pt 841.92pt; margin: 36pt 41.5pt 40pt 41.5pt; }
a { color: inherit; text-decoration: none; }
.acceso { display: grid; grid-template-columns: 1fr 1fr; gap: 12px; margin: 0 0 4px; }
.acc { border: 1.5px solid #1f6b3a; border-radius: 12px; overflow: hidden; break-inside: avoid; }
.acc .cab-c { background: linear-gradient(90deg,#14532d,#1f6b3a); color: #fff; padding: 6px 11px; display: flex;
              justify-content: space-between; align-items: center; }
.acc .cab-c b { font-size: 9.6pt; } .acc .cab-c span { font-size: 7pt; opacity: .92; }
.acc .cuerpo { padding: 8px 11px 9px; background: #f6fbf7; display: grid; grid-template-columns: 84px 1fr; gap: 10px; }
.acc .qr { width: 84px; height: 84px; background: #fff; border: 1px solid #cfe3d5; border-radius: 8px; padding: 4px; }
.acc .qr svg { width: 100%; height: 100%; display: block; }
.acc .qrpie { font-size: 6.4pt; color: #475467; text-align: center; margin-top: 3px; }
.acc .fila { display: grid; grid-template-columns: 58px 1fr; align-items: center; gap: 6px; margin: 0 0 4px; }
.acc .k { font-size: 6.6pt; font-weight: 800; text-transform: uppercase; letter-spacing: .06em; color: #14532d; }
.acc .v { font-family: 'DejaVu Sans Mono', monospace; font-size: 8.6pt; font-weight: 700; color: #101828; background: #fff;
          border: 1px dashed #93c5a2; border-radius: 6px; padding: 2px 7px; white-space: nowrap; overflow: hidden; }
.acc .v.url { font-size: 6.4pt; font-weight: 700; color: #1849a9; text-decoration: underline; white-space: normal;
              word-break: break-all; line-height: 1.3; }
.acc .roles { font-size: 7.3pt; margin-top: 4px; color: #344054; }
.acc.app { border-color: #1d5fd1; } .acc.app .cab-c { background: linear-gradient(90deg,#1849a9,#1d5fd1); }
.acc.app .cuerpo { background: #f3f7fe; } .acc.app .k { color: #1849a9; } .acc.app .v { border-color: #9dbcf2; }
.acc.app .qr { border-color: #bcd2f7; }
.chipr { display: inline-block; font-size: 6.6pt; font-weight: 700; padding: 1px 7px; border-radius: 999px; border: 1px solid #d0d5dd;
         background: #fff; color: #344054; margin: 1px 2px 1px 0; white-space: nowrap; }
.pasos.compacto > li { margin-bottom: 4px; font-size: 8.5pt; }
.pasos.azul > li::before { background: #1d5fd1; }
.pasos.azul > li b.t { color: #1849a9; }
table { font-size: 7.7pt; margin-bottom: 8px; } td { padding: 4.2px 7px; } th { padding: 5px 7px; }
.nota { margin: 6px 0 8px; padding-top: 7px; padding-bottom: 7px; font-size: 8.3pt; }
h2 { margin: 11px 0 6px; font-size: 11.2pt; }
.pocas { margin-bottom: 11px; } .pocas .txt { font-size: 9.6pt; }
.dos { gap: 12px; }
.mini { font-size: 7.4pt; color: #475467; }
.enlace { color: #1849a9; text-decoration: underline; word-break: break-all; }
.estampa { width: 100%; display: flow-root; }
.acc .url-fila { display: grid; grid-template-columns: 44px 1fr; gap: 6px; align-items: start; padding: 5px 11px 7px;
                 border-top: 1px dashed #cfe3d5; background: #fff; }
.acc.app .url-fila { border-top-color: #bcd2f7; }
.acc .url { font-family: 'DejaVu Sans Mono', monospace; font-size: 6.5pt; color: #1849a9; text-decoration: underline;
            word-break: break-all; line-height: 1.35; }
.acc .cuerpo { grid-template-columns: 74px 1fr; padding: 7px 11px 6px; }
.acc .qr { width: 74px; height: 74px; }
.acc .fila { grid-template-columns: 62px 1fr; }
"""


def qr_svg(texto):
    img = qrcode.make(texto, image_factory=qrcode.image.svg.SvgPathImage, border=1,
                      error_correction=qrcode.constants.ERROR_CORRECT_M)
    buf = io.BytesIO()
    img.save(buf)
    svg = buf.getvalue().decode()
    return svg[svg.index("<svg"):]


def doc_html(cuerpo, pagina_estampa=False):
    css = CSS_DOC + CSS_EXTRA
    if pagina_estampa:
        css += "@page { margin: 0; } body { background: transparent; }"
    return f'<!doctype html><html lang="es"><head><meta charset="utf-8"><style>{css}</style></head><body>{cuerpo}</body></html>'


def _tarjeta(clase, titulo, subtitulo, url, url_txt, pie_qr, usuario, roles_html):
    return f"""<div class="acc{clase}"><div class="cab-c"><b>{titulo}</b><span>{subtitulo}</span></div>
<div class="cuerpo"><div><div class="qr">{qr_svg(url)}</div><div class="qrpie">{pie_qr}</div></div>
<div><div class="fila"><span class="k">Usuario</span><span class="v">{usuario}</span></div>
<div class="fila"><span class="k">Contraseña</span><span class="v">{CLAVE}</span></div>
<div class="roles">{roles_html}</div></div></div>
<div class="url-fila"><span class="k">Enlace</span><a class="url" href="{url}">{url_txt}</a></div></div>"""


def tarjeta_web(qr=True):
    return _tarjeta("", "Plataforma web", "3 roles de la web activos", WEB_LOGIN, WEB_LOGIN, "Abre el ingreso",
                    WEB_USER, '<span class="chipr">Administrador</span><span class="chipr">Especialista fitosanitario</span>'
                              '<span class="chipr">Supervisor</span>')


def tarjeta_app(qr=True):
    return _tarjeta(" app", "App móvil · Android (APK)", "Riachuelo Monitoreo 0.6.1", APK_URL, APK_URL,
                    "Descarga el APK", APP_USER, '<span class="chipr">Operador de campo</span> controlador, cámaras, '
                                                 'sincronizar y «Ubicar plaga»')


EFECTOS = [
    ("<b>Confirmar un caso</b>", "Envía avisos reales por Telegram a los destinatarios del lote.",
     "Confirma solo lo que sea plaga. Para probar Telegram usa «Enviar prueba» en Destinatarios."),
    ("<b>Borrar para siempre</b>", "La foto se pierde en el servidor, la nube y los celulares.",
     "Usa «Eliminar esta foto» y luego «Restaurar» desde la Papelera."),
    ("<b>Limpieza de fotos</b>", "Borra fotos en bloque y no se deshace.", "Solo pulsa «Calcular»."),
    ("<b>Eliminar sesión</b>", "Borra una salida al campo completa.", "No la ejecutes sobre sesiones reales."),
    ("<b>Revocar un celular</b>", "Ese celular deja de sincronizar; no se deshace.", "No revoques celulares en uso."),
    ("<b>Catálogos</b>", "La app ubica las fotos con ellos.", "Crea un lote «QA» y desactívalo al terminar."),
]


def pagina_web():
    cab = cabecera(None, "evaluadores y auditores", "Acceso para evaluadores", "verde", "enlace",
                   "Lo necesario para probar el <b>sistema real</b>: ingreso a la web, cuenta de prueba con los tres roles, "
                   "<b>descarga de la app móvil</b> (Android) y qué acciones tienen efectos reales.", sin_salto=True)
    cab = cab.replace("DOCUMENTACIÓN DEL SISTEMA Y GUÍA DE PRUEBAS", "ANTES DE EMPEZAR")
    cuerpo = (cab + h2(1, "Enlaces y cuentas de prueba") + f'<div class="acceso">{tarjeta_web()}{tarjeta_app()}</div>'
              + '<p class="mini">En el PDF los enlaces se abren con un clic; usuario y contraseña son texto que se puede copiar.</p>'
              + h2(2, "Instalar la app en un celular Android")
              + '<div class="dos"><ol class="pasos compacto">'
                '<li><b class="t">Abre el enlace de descarga en el celular</b>O escanea el QR de la tarjeta azul con la cámara.</li>'
                '<li><b class="t">Pulsa «Install» y descarga el APK</b>Es el archivo de instalación de Android (no está en Play Store).</li>'
                '<li><b class="t">Ábrelo y permite la instalación</b>Si Android lo pide, activa «Instalar apps desconocidas» para el '
                'navegador; si sale un aviso de Play Protect, toca «Instalar de todas formas».</li></ol>'
                '<ol class="pasos compacto" start="4" style="counter-reset:p 3">'
                '<li><b class="t">Ingresa con internet la primera vez</b>Abre «Riachuelo Monitoreo» y entra con la cuenta de la app. '
                'Luego puedes entrar sin internet hasta 7 días.</li>'
                '<li><b class="t">Misma versión en los tres celulares</b>Revísalo en Ajustes → App (0.6.1). La app solo está '
                'validada en Android.</li></ol></div>'
              + h2(3, "Acciones con efectos reales")
              + tabla(["Acción", "Qué pasa", "Cómo probarla sin riesgo"], EFECTOS, anchos=["21%", "37%", "42%"])
              + '<div class="dos">'
              + nota("aviso", "Cuentas compartidas", "No cambies su contraseña ni las bloquees: las usan todos los evaluadores. "
                     "Para probar un rol suelto, el bloqueo por intentos o la contraseña temporal, crea una cuenta nueva en "
                     "«Usuarios → Nueva cuenta» (capítulo 13).")
              + nota("info", "Cómo reportar un hallazgo", "Anota el ID del caso de prueba, la fecha y la hora, la cuenta usada, "
                     "los pasos, lo esperado y lo obtenido, y una captura con la dirección (URL). Toda acción queda en "
                     "<b>Auditoría</b> con usuario y hora.")
              + '</div>')
    return doc_html(cuerpo)


def pagina_app():
    cab = cabecera(None, "evaluadores", "Descargar la app y cuentas de prueba", "azul", "movil",
                   "La app se descarga desde el <b>enlace oficial de compilación</b> (archivo APK para Android). Abre el enlace "
                   "en el celular o escanea su QR, instálala y entra con la cuenta de prueba. Para la jornada completa se "
                   "necesitan <b>tres celulares Android</b> con la misma versión y una red Wi-Fi local.", sin_salto=True)
    cab = cab.replace("DOCUMENTACIÓN DEL SISTEMA Y GUÍA DE PRUEBAS", "ANTES DE EMPEZAR")
    filas = [
        ("<b>1 celular</b>", "Ingreso con y sin internet · «Crear cuenta» y «¿Olvidaste tu contraseña?» · elegir la función · "
         "Controlador → Catálogos → Actualizar · Cámara → «Modo prueba» (calidad y tiempo de evaluación de cada foto) · «Ubicar plaga» · Ajustes."),
        ("<b>2 celulares</b>", "Lo anterior y la vinculación por QR de una cámara: la app no deja continuar sin las dos cámaras "
         "conectadas (exige los tres equipos)."),
        ("<b>3 celulares + Wi-Fi local</b>", "La jornada completa: vincular, prueba corta, pasadas lateral A y B, capturar, "
         "repetir la foto, cambiar marcador, cerrar la sesión y sincronizar. Luego la sesión y sus fotos aparecen en la web."),
    ]
    cuerpo = (cab + h2(1, "Enlace de descarga y cuentas", "azul")
              + f'<div class="acceso">{tarjeta_app()}{tarjeta_web()}</div>'
              + '<p class="mini">En el PDF, las direcciones son enlaces: haz clic o mantén pulsado para abrirlas. Usuario y '
                'contraseña son texto: selecciónalos para copiarlos.</p>'
              + h2(2, "Instalar paso a paso", "azul")
              + '<div class="dos"><ol class="pasos compacto azul">'
                '<li><b class="t">Abre el enlace en el celular</b>O escanea el QR azul. Se abre la página de Expo con el '
                'botón «Install».</li>'
                '<li><b class="t">Descarga el APK</b>Pulsa «Install». El navegador descarga el archivo de instalación.</li>'
                '<li><b class="t">Instálalo</b>Abre el archivo. Si Android lo pide, permite «Instalar apps desconocidas» para '
                'el navegador; si aparece Play Protect, toca «Instalar de todas formas».</li></ol>'
                '<ol class="pasos compacto azul" start="4" style="counter-reset:p 3">'
                '<li><b class="t">Ingresa con internet</b>Abre «Riachuelo Monitoreo», escribe la cuenta de prueba y pulsa '
                '«Ingresar» (capítulo 3).</li>'
                '<li><b class="t">Elige la función</b>Controlador, Cámara 1 o Cámara 2 (capítulo 4).</li>'
                '<li><b class="t">Repite en los otros celulares</b>Los tres con la versión 0.6.1 (Ajustes → App).</li></ol></div>'
              + h2(3, "Qué puedes probar según los celulares que tengas", "azul")
              + tabla(["Equipos", "Qué se puede comprobar"], filas, color="azul", anchos=["22%", "78%"])
              + '<div class="dos">'
              + nota("info", "Si el enlace no abre", "Pide el enlace actualizado al responsable técnico. El APK también se puede "
                     "copiar de un celular que ya lo tenga. La app solo está validada en Android.")
              + nota("aviso", "Cuentas compartidas", "No cambies la contraseña. Una cuenta pedida con «Crear cuenta» queda "
                     "pendiente hasta que el administrador la apruebe en la web y entra como operador de campo.")
              + '</div>')
    return doc_html(cuerpo)


# ---------------------------------------------------------------- recuadros para estampar en páginas existentes
def estampa(html, ancho_pt):
    return doc_html(f'<div class="estampa" style="width:{ancho_pt}pt">{html}</div>', pagina_estampa=True)


def nota_observacion():
    return estampa(nota("info", "La observación es obligatoria en dos decisiones",
                        "Para guardar <b>Confirmado por especialista</b> o <b>Evidencia insuficiente</b> la web exige "
                        "escribir la observación (hasta 2000 caracteres); en <b>Posible plaga</b> y <b>Descartado</b> es "
                        "opcional. Sin observación, la web marca el campo y no guarda."), 248)


def recuadro_ayuda_web():
    html = (h2(2, "Descargar la app móvil y reportar un problema")
            + f'<div class="acceso">{tarjeta_app()}'
            + '<div>' + nota("info", "Reportar un problema",
                             "En <b>Ayuda y manuales</b> y en el pie de cada página está el botón <b>«Reportar un problema»</b> "
                             "(web v1.6.2): abre el portal de soporte. Para una falla elige «INC - Reportar un incidente del "
                             "sistema»; para cuentas, celulares, catálogos o capacitación, la solicitud SOL que corresponda. "
                             "Atención: lunes a sábado de 06:00 a 14:00 (hora de Lima).")
            + nota("aviso", "Manuales protegidos", "Los PDF de Ayuda solo se abren con la sesión iniciada: un enlace copiado "
                   "pide ingresar primero.") + '</div></div>')
    return estampa(html, 511)


def filas_problemas_web():
    filas = [
        ("<b>No puedo instalar la app</b>", "Android bloquea apps de fuera de Play Store",
         "Abre el enlace de la página 3 en el celular; permite «Instalar apps desconocidas»."),
        ("<b>El PDF de un manual pide ingresar</b>", "Los manuales están protegidos", "Inicia sesión y vuelve a abrirlo desde Ayuda."),
        ("<b>El problema sigue</b>", "Falla del sistema o del servidor",
         "Anota hora, página y pasos; usa «Reportar un problema» (Ayuda y pie de página) o avisa al administrador."),
    ]
    t = tabla(["Síntoma", "Causa probable", "Qué hacer"], filas, color="rojo", anchos=["25.8%", "33.9%", "40.3%"])
    return estampa(t.replace("<table>", '<table style="font-size:8.6pt">', 1), 511)


def nota_instalar_app_p6():
    return estampa('<div style="font-size:10.8pt;line-height:1.46;color:#18231d">La app se instala con un archivo APK para '
                   'Android: descárgalo del enlace de la página 3 o pídelo al responsable técnico. Después inicias sesión con '
                   'tu correo y contraseña. Los tres celulares deben tener la misma versión.</div>', 384)


def paso1_app_p6():
    return estampa('<div style="font-size:9.49pt;line-height:1.5;color:#3f4f45">Descárgalo (enlace en la pág. 3), ábrelo y '
                   'permite «instalar apps desconocidas».</div>', 212)
