# armar_entregable.py — Llena el formato ENTREGABLE INTEGRADOR del curso (Hoja2: casos de prueba; Hoja3: RF, RNF, HU,
# reglas, control de cambios y recomendaciones) y agrega «LEEME» (acceso y leyenda) y «Trazabilidad».
#   uso: python entregable_integrador.py <plantilla.xlsx> <salida.xlsx>
import math
import sys

import openpyxl
from openpyxl.formatting.rule import CellIsRule, FormulaRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation

import datos_entregable as D

ENTRADA, SALIDA = sys.argv[1], sys.argv[2]
FUENTE = "Aptos Narrow"  # la fuente de la plantilla del curso
FINO = Side(style="thin", color="000000")
BORDE = Border(left=FINO, right=FINO, top=FINO, bottom=FINO)
F_NORMAL = Font(name=FUENTE, size=11)
F_NEGRITA = Font(name=FUENTE, size=11, bold=True)
F_TITULO = Font(name=FUENTE, size=14, bold=True, color="14532D")
F_SUB = Font(name=FUENTE, size=11, bold=True, color="14532D")
F_GRIS = Font(name=FUENTE, size=10, italic=True, color="667085")
F_ENLACE = Font(name=FUENTE, size=11, color="0563C1", underline="single")
CENTRO = Alignment(horizontal="center", vertical="center", wrap_text=True)
ARRIBA = Alignment(horizontal="left", vertical="top", wrap_text=True)
ARRIBA_C = Alignment(horizontal="center", vertical="top", wrap_text=True)
CABECERA = PatternFill("solid", fgColor="E2EFDA")  # tinte verde suave para encabezados
PARA_AUDITOR = PatternFill("solid", fgColor="FFF2CC")  # amarillo: celdas que llena el grupo auditor
VERDE_OK = PatternFill("solid", fgColor="C6EFCE")
AMBAR = PatternFill("solid", fgColor="FFEB9C")
ROJO = PatternFill("solid", fgColor="FFC7CE")


def celda(ws, ref, valor, font=F_NORMAL, align=ARRIBA, borde=True, fill=None):
    c = ws[ref]
    c.value = valor
    c.font = font
    c.alignment = align
    if borde:
        c.border = BORDE
    if fill:
        c.fill = fill
    return c


def _lineas(texto, cap):
    """Simula el ajuste de línea de Excel: palabra por palabra; una palabra más larga que la línea se parte."""
    total = 0
    for parrafo in str(texto).split("\n"):
        n, actual = 1, 0
        for palabra in parrafo.split(" "):
            largo = len(palabra)
            if largo > cap:
                if actual:
                    n += 1
                n += math.ceil(largo / cap) - 1
                actual = largo % cap
                continue
            if actual and actual + 1 + largo > cap:
                n += 1
                actual = largo
            else:
                actual += (1 if actual else 0) + largo
        total += n
    return total


def alto_fila(textos_y_anchos, minimo=15.0, por_linea=15.0):
    """Alto estimado de una fila con texto envuelto (Excel no ajusta solo las filas escritas por openpyxl)."""
    lineas = 1
    for texto, ancho in textos_y_anchos:
        if not texto:
            continue
        cap = max(int(ancho * 1.05), 6)  # caracteres por línea en Aptos Narrow 11 (estimación prudente)
        lineas = max(lineas, _lineas(texto, cap))
    return max(minimo, lineas * por_linea + 4)


def limpiar(ws):
    for rango in list(ws.merged_cells.ranges):
        ws.unmerge_cells(str(rango))
    for fila in ws.iter_rows(min_row=1, max_row=max(ws.max_row, 60), max_col=max(ws.max_column, 12)):
        for c in fila:
            c.value = None
            c.border = Border()
            c.fill = PatternFill()
            c.font = F_NORMAL
            c.alignment = Alignment()


def ajustar_impresion(ws, orientacion):
    ws.page_setup.orientation = orientacion
    ws.page_setup.paperSize = ws.PAPERSIZE_A4
    ws.sheet_properties.pageSetUpPr.fitToPage = True
    ws.page_setup.fitToWidth = 1
    ws.page_setup.fitToHeight = 0
    ws.print_options.horizontalCentered = True
    ws.page_margins.left = ws.page_margins.right = 0.4


# ===================================================================== Hoja2 · casos de prueba
def hoja2(wb):
    ws = wb["Hoja2"]
    limpiar(ws)
    cab = ["ID", "MODULO", "ESCENARIO", "ENTRADA", "ESPERADO", "OBTENIDO", "ESTADO",
           "TRAZABILIDAD (RF · RNF · RN · HU · SC)", "EVIDENCIA DE LA VERIFICACIÓN DEL EQUIPO",
           "VERIFICACIÓN DEL AUDITOR", "OBSERVACIÓN / RECOMENDACIÓN DEL AUDITOR"]
    anchos = [9, 17, 26, 42, 46, 34, 11, 20, 46, 15, 34]
    for i, (t, w) in enumerate(zip(cab, anchos), start=1):
        col = get_column_letter(i)
        ws.column_dimensions[col].width = w
        celda(ws, f"{col}1", t, F_NEGRITA, CENTRO, fill=PARA_AUDITOR if i >= 10 else CABECERA)
    ws.row_dimensions[1].height = 33
    for r, caso in enumerate(D.CASOS, start=2):
        for i, valor in enumerate(caso, start=1):
            col = get_column_letter(i)
            al = ARRIBA_C if i in (1, 7) else ARRIBA
            celda(ws, f"{col}{r}", valor, F_NEGRITA if i == 1 else F_NORMAL, al)
        for col in ("J", "K"):
            celda(ws, f"{col}{r}", None, fill=PARA_AUDITOR)
        ws.row_dimensions[r].height = alto_fila(list(zip(caso, anchos)))
    ultima = len(D.CASOS) + 1
    ws.freeze_panes = "C2"
    ws.auto_filter.ref = f"A1:K{ultima}"
    dv_estado = DataValidation(type="list", formula1='"Aprobado,Pendiente,Fallido"', allow_blank=True)
    dv_aud = DataValidation(type="list", formula1='"Cumple,No cumple,Cumple con observaciones,No verificado"',
                            allow_blank=True)
    ws.add_data_validation(dv_estado)
    ws.add_data_validation(dv_aud)
    dv_estado.add(f"G2:G{ultima}")
    dv_aud.add(f"J2:J{ultima}")
    for rango in (f"G2:G{ultima}", f"J2:J{ultima}"):
        ws.conditional_formatting.add(rango, FormulaRule(formula=[f'LEFT({rango[0]}2,7)="Aprobad"'], fill=VERDE_OK))
        ws.conditional_formatting.add(rango, CellIsRule(operator="equal", formula=['"Cumple"'], fill=VERDE_OK))
        ws.conditional_formatting.add(rango, CellIsRule(operator="equal", formula=['"Pendiente"'], fill=AMBAR))
        ws.conditional_formatting.add(rango, CellIsRule(operator="equal", formula=['"Cumple con observaciones"'], fill=AMBAR))
        ws.conditional_formatting.add(rango, CellIsRule(operator="equal", formula=['"Fallido"'], fill=ROJO))
        ws.conditional_formatting.add(rango, CellIsRule(operator="equal", formula=['"No cumple"'], fill=ROJO))
    ws.print_title_rows = "1:1"
    ws.page_setup.orientation = "landscape"
    ws.page_setup.fitToWidth = 1
    ws.page_setup.fitToHeight = 0
    ws.sheet_properties.pageSetUpPr.fitToPage = True
    return ultima


# ===================================================================== Hoja3 · requerimientos, reglas y cambios
def hoja3(wb):
    ws = wb["Hoja3"]
    limpiar(ws)
    anchos = {"A": 10, "B": 52, "C": 24, "D": 30, "E": 46, "F": 26, "G": 10, "H": 62, "I": 22}
    for col, w in anchos.items():
        ws.column_dimensions[col].width = w

    # --- bloques superiores (mismo orden que la plantilla: RF | RNF | HU)
    bloques = [("A", "C", "REQUERIMIENTOS FUNCIONALES", "Requerimiento (Tabla 27 del informe)", D.RF),
               ("D", "F", "REQUERIMIENTOS NO FUNCIONALES", "Requerimiento (Tabla 28 del informe)", D.RNF),
               ("G", "I", "HISTORIAS DE USUARIOS", "Historia de usuario (Anexo 52 y complementarias)", D.HU)]
    filas_bloque = max(len(b[4]) for b in bloques)
    for c0, c2, titulo, sub, datos in bloques:
        c1 = chr(ord(c0) + 1)
        ws.merge_cells(f"{c0}1:{c2}1")
        celda(ws, f"{c0}1", titulo, F_NEGRITA, CENTRO, fill=CABECERA)
        for c in (c1, c2):
            ws[f"{c}1"].border = BORDE
        celda(ws, f"{c0}2", "Código", F_NEGRITA, CENTRO, fill=CABECERA)
        celda(ws, f"{c1}2", sub, F_NEGRITA, CENTRO, fill=CABECERA)
        celda(ws, f"{c2}2", "Estado (¿culminado?)", F_NEGRITA, CENTRO, fill=CABECERA)
        for k in range(filas_bloque):
            r = 3 + k
            if k >= len(datos):
                continue
            cod, txt, est = datos[k]
            celda(ws, f"{c0}{r}", cod, F_NEGRITA, ARRIBA_C)
            celda(ws, f"{c1}{r}", txt)
            celda(ws, f"{c2}{r}", est, align=ARRIBA_C)
    for k in range(filas_bloque):
        r = 3 + k
        textos = []
        for c0, c2, _, _, datos in bloques:
            if k < len(datos):
                textos += [(datos[k][1], anchos[chr(ord(c0) + 1)]), (datos[k][2], anchos[c2])]
        ws.row_dimensions[r].height = alto_fila(textos)
    ws.row_dimensions[1].height = 20
    ws.row_dimensions[2].height = 31
    fin_bloque = 2 + filas_bloque

    # --- reglas de negocio
    r0 = fin_bloque + 2
    ws.merge_cells(f"A{r0}:E{r0}")
    celda(ws, f"A{r0}", "REGLAS DE NEGOCIO", F_NEGRITA, CENTRO, fill=CABECERA)
    for c in "BCDE":
        ws[f"{c}{r0}"].border = BORDE
    for c, t in zip("ABCDE", ["Código", "Regla (Tabla 29 del informe)", "¿Cumple o no cumple?",
                             "Casos de prueba que lo verifican", "Cómo se cumple en el sistema"]):
        celda(ws, f"{c}{r0 + 1}", t, F_NEGRITA, CENTRO, fill=CABECERA)
    ws.row_dimensions[r0 + 1].height = 31
    for k, (cod, regla, cumple, como, casos) in enumerate(D.RN):
        r = r0 + 2 + k
        celda(ws, f"A{r}", cod, F_NEGRITA, ARRIBA_C)
        celda(ws, f"B{r}", regla)
        celda(ws, f"C{r}", cumple, align=ARRIBA_C)
        celda(ws, f"D{r}", casos)
        celda(ws, f"E{r}", como)
        ws.row_dimensions[r].height = alto_fila([(regla, 52), (como, 46), (casos, 30)])
    fin_rn = r0 + 1 + len(D.RN)

    # --- control de cambios y recomendaciones
    r1 = fin_rn + 2
    ws.merge_cells(f"A{r1}:F{r1}")
    celda(ws, f"A{r1}", "CONTROL DE CAMBIOS", F_NEGRITA, CENTRO, fill=CABECERA)
    for c in "BCDEF":
        ws[f"{c}{r1}"].border = BORDE
    ws.merge_cells(f"H{r1}:I{r1}")
    celda(ws, f"H{r1}", "RECOMENDACIONES:", F_NEGRITA, Alignment(horizontal="left", vertical="center"), fill=PARA_AUDITOR)
    ws[f"I{r1}"].border = BORDE
    for c, t in zip("ABCDEF", ["N.º", "Qué se cambió", "Requerimiento afectado", "Por qué",
                              "¿Aceptado o no aceptado?", "Aceptado por / fecha"]):
        celda(ws, f"{c}{r1 + 1}", t, F_NEGRITA, CENTRO, fill=CABECERA)
    celda(ws, f"H{r1 + 1}", "Recomendación del grupo auditor", F_NEGRITA, CENTRO, fill=PARA_AUDITOR)
    celda(ws, f"I{r1 + 1}", "Requisito o caso relacionado", F_NEGRITA, CENTRO, fill=PARA_AUDITOR)
    ws.row_dimensions[r1 + 1].height = 31
    for k, fila in enumerate(D.SC):
        r = r1 + 2 + k
        for c, v in zip("ABCDEF", fila):
            celda(ws, f"{c}{r}", v, F_NEGRITA if c == "A" else F_NORMAL, ARRIBA_C if c in "AE" else ARRIBA)
        celda(ws, f"H{r}", None, fill=PARA_AUDITOR)
        celda(ws, f"I{r}", None, fill=PARA_AUDITOR)
        ws.row_dimensions[r].height = alto_fila([(fila[1], 52), (fila[2], 24), (fila[3], 30), (fila[4], 46), (fila[5], 26)])
    fin_sc = r1 + 1 + len(D.SC)
    for r in range(fin_sc + 1, fin_sc + 7):  # más filas para recomendaciones
        celda(ws, f"H{r}", None, fill=PARA_AUDITOR)
        celda(ws, f"I{r}", None, fill=PARA_AUDITOR)
        ws.row_dimensions[r].height = 30
    celda(ws, f"A{fin_sc + 2}", "Estado de las solicitudes según el Anexo 42 (AP-46) al 27/11/2026: SC-01 aprobada; SC-02 a SC-09 "
          "registradas el 14/11/2026 y pendientes de revisión del Comité de Control de Cambios. Si el comité ya las "
          "aprobó, actualiza las columnas E y F.", F_GRIS, ARRIBA, borde=False)
    ws.merge_cells(f"A{fin_sc + 2}:F{fin_sc + 3}")
    ws.row_dimensions[fin_sc + 2].height = 18
    ws.freeze_panes = "A3"
    dv = DataValidation(type="list", formula1='"Cumple,No cumple,Cumple (con SC-03),Cumple (aclarado en SC-05)"',
                        allow_blank=True)
    ws.add_data_validation(dv)
    dv.add(f"C{r0 + 2}:C{fin_rn}")
    ws.conditional_formatting.add(f"C{r0 + 2}:C{fin_rn}", FormulaRule(formula=[f'LEFT(C{r0 + 2},6)="Cumple"'], fill=VERDE_OK))
    ws.conditional_formatting.add(f"C3:C{fin_bloque}", FormulaRule(formula=['LEFT(C3,9)="Culminado"'], fill=VERDE_OK))
    ws.conditional_formatting.add(f"F3:F{fin_bloque}", FormulaRule(formula=['LEFT(F3,9)="Culminado"'], fill=VERDE_OK))
    ws.conditional_formatting.add(f"I3:I{fin_bloque}", FormulaRule(formula=['LEFT(I3,9)="Culminado"'], fill=VERDE_OK))
    ws.conditional_formatting.add(f"E{r1 + 2}:E{fin_sc}", FormulaRule(formula=[f'LEFT(E{r1 + 2},8)="Aceptado"'], fill=VERDE_OK))
    ws.conditional_formatting.add(f"E{r1 + 2}:E{fin_sc}", FormulaRule(formula=[f'LEFT(E{r1 + 2},9)="Pendiente"'], fill=AMBAR))
    ws.page_setup.orientation = "landscape"
    ws.sheet_properties.pageSetUpPr.fitToPage = True
    ws.page_setup.fitToWidth = 1
    ws.page_setup.fitToHeight = 0
    return {"rf": (3, 2 + len(D.RF)), "rnf": (3, 2 + len(D.RNF)), "hu": (3, 2 + len(D.HU)), "rn": (r0 + 2, fin_rn),
            "sc": (r1 + 2, fin_sc)}


# ===================================================================== Trazabilidad
def trazabilidad(wb):
    ws = wb.create_sheet("Trazabilidad")
    cab = ["Código", "Cómo lo cumple el sistema hoy", "Dónde verlo", "Casos de prueba (Hoja2)", "Solicitud de cambio", "Estado"]
    anchos = [9, 62, 30, 34, 16, 20]
    celda(ws, "A1", "MATRIZ DE TRAZABILIDAD · requerimiento → cómo se cumple → casos de prueba → solicitud de cambio",
          F_SUB, Alignment(vertical="center"), borde=False)
    ws.merge_cells("A1:F1")
    ws.row_dimensions[1].height = 22
    for i, (t, w) in enumerate(zip(cab, anchos), start=1):
        col = get_column_letter(i)
        ws.column_dimensions[col].width = w
        celda(ws, f"{col}2", t, F_NEGRITA, CENTRO, fill=CABECERA)
    ws.row_dimensions[2].height = 30
    for r, fila in enumerate(D.TRAZA, start=3):
        for i, v in enumerate(fila, start=1):
            celda(ws, f"{get_column_letter(i)}{r}", v, F_NEGRITA if i == 1 else F_NORMAL, ARRIBA_C if i in (1, 5, 6) else ARRIBA)
        ws.row_dimensions[r].height = alto_fila(list(zip(fila, anchos)))
    ws.freeze_panes = "B3"
    ajustar_impresion(ws, "landscape")
    return ws


# ===================================================================== LEEME
def leeme(wb, ultima, filas3):
    ws = wb.create_sheet("LEEME", 0)
    ws.column_dimensions["A"].width = 30
    ws.column_dimensions["B"].width = 70
    ws.column_dimensions["C"].width = 16
    ws.column_dimensions["D"].width = 40
    r = 1
    celda(ws, "A1", "ENTREGABLE INTEGRADOR · SIMDPCVAR", F_TITULO, Alignment(vertical="center"), borde=False)
    ws.merge_cells("A1:D1")
    ws.row_dimensions[1].height = 24
    celda(ws, "A2", "Sistema inteligente para el monitoreo y detección de plagas en cultivos de vid · Agrícola Riachuelo S.A.C. · "
          "Curso Integrador II · Equipo: Oscar Antonio Gutiérrez Rojas (PM), Grace Lucia Peña Reyes, Oscar Manuel Guerrero "
          "Figari y María Fernanda Zuñiga Matos.", F_NORMAL, ARRIBA, borde=False)
    ws.merge_cells("A2:D2")
    ws.row_dimensions[2].height = 32

    def seccion(fila, titulo):
        celda(ws, f"A{fila}", titulo, F_SUB, Alignment(vertical="center"), borde=False)
        ws.merge_cells(f"A{fila}:D{fila}")
        ws.row_dimensions[fila].height = 20

    def par(fila, k, v, enlace=None, alto=None):
        celda(ws, f"A{fila}", k, F_NEGRITA)
        c = celda(ws, f"B{fila}", v, F_ENLACE if enlace else F_NORMAL)
        if enlace:
            c.hyperlink = enlace
        ws.merge_cells(f"B{fila}:D{fila}")
        for col in "CD":
            ws[f"{col}{fila}"].border = BORDE
        ws.row_dimensions[fila].height = alto or alto_fila([(v, 120)])

    r = 4
    seccion(r, "1. Versión evaluada y acceso")
    filas = [
        ("Verificación del equipo", f"{D.FECHA} (pruebas automáticas, revisión de código y comprobaciones en vivo)", None),
        ("Versión del sistema", "Plataforma web v1.6.2 (GitHub 630e4c5) · App móvil 0.6.1 (Android, versionCode 13) · Modelo IA 2026.10-v2", None),
        ("Plataforma web (ingreso)", D.WEB_LOGIN, D.WEB_LOGIN),
        ("Cuenta web de prueba", f"{D.WEB_USER} / {D.CLAVE} — roles Administrador, Especialista fitosanitario y Supervisor a la vez", None),
        ("App móvil (descargar APK)", D.APK_URL, D.APK_URL),
        ("Cuenta app de prueba", f"{D.APP_USER} / {D.CLAVE} — rol Operador de campo", None),
        ("Manuales", "Manual de usuario de la plataforma web (44 págs.) y de la app móvil (36 págs.), con enlaces y cuentas de "
                     "prueba en la página 3. También en la web: «Ayuda y manuales».", None),
        ("Reglas de las cuentas", "Son compartidas: no cambies su contraseña ni las bloquees. Para probar un rol suelto, el bloqueo "
                                  "o la contraseña temporal crea una cuenta propia (CP-W23).", None),
    ]
    for k, v, e in filas:
        r += 1
        par(r, k, v, e)

    r += 2
    seccion(r, "2. Cómo usar este archivo")
    filas = [
        ("Hoja2 · Casos de prueba", "Formato del curso (columnas A a G): ID, módulo, escenario, entrada, resultado ESPERADO (cómo debe "
         "funcionar), OBTENIDO y ESTADO de la verificación interna del equipo. H: requisito que prueba. I: cómo lo verificó el "
         "equipo. J y K (amarillo): las llena el grupo auditor."),
        ("Hoja3 · Requerimientos", "RF, RNF e historias con su estado (¿culminado?), reglas de negocio con «¿Cumple o no cumple?», "
         "control de cambios (solicitudes SC-01 a SC-09) y, en amarillo, el espacio de RECOMENDACIONES del grupo auditor."),
        ("Trazabilidad", "Cada RF y RNF con cómo se cumple hoy, dónde verlo, sus casos de prueba y la solicitud de cambio que lo afecta."),
        ("ESTADO (columna G)", "Aprobado: el equipo obtuvo el resultado esperado · Pendiente: falta ejecutar o medir · Fallido: no se "
         "obtuvo lo esperado."),
        ("VERIFICACIÓN DEL AUDITOR (J)", "Elegir de la lista: Cumple · No cumple · Cumple con observaciones · No verificado. En K anotar "
         "fecha, cuenta usada, lo obtenido y la evidencia (captura y URL)."),
        ("Pruebas automáticas", "Ejecutadas el 27/11/2026 sobre el código: web 309 pruebas (304 correctas y 5 que solo corren sobre "
         "PostgreSQL/Supabase) y app 164 pruebas correctas (18 grupos)."),
    ]
    for k, v in filas:
        r += 1
        par(r, k, v)

    r += 2
    seccion(r, "3. Acciones con efectos reales (el sistema es el piloto real)")
    for k, v in [("Confirmar un caso", "Envía avisos reales por Telegram. Confirma solo lo que sea plaga; para probar usa «Enviar prueba»."),
                 ("Borrar para siempre / Limpieza", "No se deshacen. Usa «Eliminar esta foto» y «Restaurar»; en Limpieza solo «Calcular»."),
                 ("Eliminar sesión / Revocar celular", "No los ejecutes sobre sesiones o celulares reales."),
                 ("Catálogos", "Crea un lote «QA» para probar y desactívalo al terminar.")]:
        r += 1
        par(r, k, v)

    r += 2
    seccion(r, "4. Resumen (se calcula solo)")
    celda(ws, f"A{r + 1}", "Indicador", F_NEGRITA, CENTRO, fill=CABECERA)
    celda(ws, f"B{r + 1}", "Detalle", F_NEGRITA, CENTRO, fill=CABECERA)
    celda(ws, f"C{r + 1}", "Valor", F_NEGRITA, CENTRO, fill=CABECERA)
    rng = f"Hoja2!$A$2:$A${ultima}"
    est = f"Hoja2!$G$2:$G${ultima}"
    aud = f"Hoja2!$J$2:$J${ultima}"
    rf0, rf1 = filas3["rf"]
    rn0, rn1 = filas3["rn"]
    sc0, sc1 = filas3["sc"]
    resumen = [
        ("Casos de prueba", "Total en Hoja2", f"=COUNTA({rng})"),
        ("  · Plataforma web", "ID que empieza con CP-W", f'=COUNTIF({rng},"CP-W*")'),
        ("  · App móvil", "ID que empieza con CP-A", f'=COUNTIF({rng},"CP-A*")'),
        ("  · Prototipo físico", "ID que empieza con CP-H", f'=COUNTIF({rng},"CP-H*")'),
        ("  · Desempeño de la IA", "ID que empieza con CP-IA", f'=COUNTIF({rng},"CP-IA*")'),
        ("  · Integración", "ID que empieza con CP-I0", f'=COUNTIF({rng},"CP-I0*")'),
        ("Aprobados por el equipo", "ESTADO = Aprobado", f'=COUNTIF({est},"Aprobado")'),
        ("Pendientes", "ESTADO = Pendiente", f'=COUNTIF({est},"Pendiente")'),
        ("Avance del equipo", "Aprobados / total", f"=IFERROR(C{r + 8}/C{r + 2},0)"),
        ("RF culminados", "Hoja3, columna C", f'=COUNTIF(Hoja3!$C${rf0}:$C${rf1},"Culminado*")'),
        ("Reglas de negocio que cumplen", "Hoja3, «¿Cumple o no cumple?»", f'=COUNTIF(Hoja3!$C${rn0}:$C${rn1},"Cumple*")'),
        ("Solicitudes de cambio aceptadas", "Hoja3, control de cambios", f'=COUNTIF(Hoja3!$E${sc0}:$E${sc1},"Aceptado*")'),
        ("Auditor · Cumple", "Columna J = Cumple", f'=COUNTIF({aud},"Cumple")'),
        ("Auditor · Cumple con observaciones", "Columna J", f'=COUNTIF({aud},"Cumple con observaciones")'),
        ("Auditor · No cumple", "Columna J", f'=COUNTIF({aud},"No cumple")'),
        ("Auditor · sin verificar aún", "Casos sin valor en J", f"=C{r + 2}-COUNTA({aud})"),
    ]
    for k, (a, b, f) in enumerate(resumen):
        fila = r + 2 + k
        celda(ws, f"A{fila}", a, F_NEGRITA if not a.startswith("  ") else F_NORMAL)
        celda(ws, f"B{fila}", b)
        c = celda(ws, f"C{fila}", f, align=Alignment(horizontal="center", vertical="top"))
        c.number_format = "0%" if a == "Avance del equipo" else "0"
        ws.row_dimensions[fila].height = 16
    r = r + 2 + len(resumen) + 1
    celda(ws, f"A{r}", "Fuentes: Documentación del sistema y guía de pruebas v1.6.1, Anexos 37, 42 y 52 del informe, código de la web "
          "v1.6.2 y de la app 0.6.1, y verificaciones del 27/11/2026.", F_GRIS, ARRIBA, borde=False)
    ws.merge_cells(f"A{r}:D{r}")
    ws.row_dimensions[r].height = 30
    ws.sheet_view.showGridLines = False
    ajustar_impresion(ws, "portrait")
    return ws


if __name__ == "__main__":
    wb = openpyxl.load_workbook(ENTRADA)
    ultima = hoja2(wb)
    filas3 = hoja3(wb)
    trazabilidad(wb)
    leeme(wb, ultima, filas3)
    wb.active = 0
    for ws in wb.worksheets:
        ws.sheet_view.tabSelected = ws.title == "LEEME"
    wb.properties.title = "ENTREGABLE INTEGRADOR · SIMDPCVAR"
    wb.properties.creator = "Equipo SIMDPCVAR"
    wb.save(SALIDA)
    print("ok", SALIDA, "casos:", ultima - 1, filas3)
