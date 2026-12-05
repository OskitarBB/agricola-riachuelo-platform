# entregable_a_md.py — Versión Markdown (pública, sin contraseñas ni enlace de Expo) del ENTREGABLE INTEGRADOR.
#   uso: python entregable_a_md.py <salida.md>
import sys

import datos_entregable as D


def limpio(t):
    t = str(t).replace(D.CLAVE, "[omitido]").replace(D.APK_URL, "[enlace de Expo omitido]")
    return t.replace("|", "\\|").replace("\n", " ")


def tabla(cab, filas):
    out = ["| " + " | ".join(cab) + " |", "|" + "|".join("---" for _ in cab) + "|"]
    out += ["| " + " | ".join(limpio(c) for c in f) + " |" for f in filas]
    return "\n".join(out)


aprob = sum(1 for c in D.CASOS if c[6] == D.A)
pend = [c[0] for c in D.CASOS if c[6] != D.A]
web = sum(1 for c in D.CASOS if c[0].startswith("CP-W"))
app = sum(1 for c in D.CASOS if c[0].startswith("CP-A"))
partes = [
    "# Entregable integrador · casos de prueba y requerimientos (auditoría entre grupos)",
    "",
    f"Versión Markdown del archivo Excel `ENTREGABLE_INTEGRADOR_SIMDPCVAR.xlsx` (formato del curso: hojas «Hoja2» y "
    f"«Hoja3», más «LEEME» y «Trazabilidad»). Verificación interna del equipo: **{D.FECHA}**. Sistema evaluado: web "
    "**v1.6.2** (GitHub `630e4c5`), app **0.6.1**, modelo IA **2026.10-v2**. Este repositorio es público: las "
    "contraseñas de las cuentas de prueba y el enlace de Expo se reemplazaron por `[omitido]` (están en el Excel y en "
    "los manuales PDF que se entregan al grupo auditor).",
    "",
    f"**Resumen:** {len(D.CASOS)} casos ({web} de la web, {app} de la app, 1 del prototipo físico, 1 del desempeño de la IA "
    f"y 1 de integración); {aprob} aprobados por el equipo y {len(pend)} pendientes ({', '.join(pend)}). Las columnas "
    "«Verificación del auditor» y «Observación / recomendación del auditor» y el bloque «RECOMENDACIONES» de Hoja3 "
    "quedan en blanco para el grupo auditor.",
    "",
    "Acceso: web <https://monitoreo.agricolariachuelo.org/ingresar/?next=/> con `testeador@gmail.com` / `[omitido]` "
    "(Administrador + Especialista fitosanitario + Supervisor); app con `testeador2@gmail.com` / `[omitido]` (Operador "
    "de campo). Detalle del entregable y de los cambios: [`../00-contexto/10-entregable-de-auditoria-y-manuales-v1-6-2.md`]"
    "(../00-contexto/10-entregable-de-auditoria-y-manuales-v1-6-2.md).",
    "",
    "## Hoja2 · Casos de prueba",
    "",
    tabla(["ID", "Módulo", "Escenario", "Entrada", "Esperado", "Obtenido", "Estado", "Trazabilidad", "Evidencia"], D.CASOS),
    "",
    "## Hoja3 · Requerimientos funcionales",
    "",
    tabla(["Código", "Requerimiento (Tabla 27)", "Estado"], D.RF),
    "",
    "## Hoja3 · Requerimientos no funcionales",
    "",
    tabla(["Código", "Requerimiento (Tabla 28)", "Estado"], D.RNF),
    "",
    "## Hoja3 · Historias de usuario",
    "",
    tabla(["Código", "Historia", "Estado"], D.HU),
    "",
    "## Hoja3 · Reglas de negocio",
    "",
    tabla(["Código", "Regla (Tabla 29)", "¿Cumple?", "Cómo se cumple", "Casos de prueba"], D.RN),
    "",
    "## Hoja3 · Control de cambios",
    "",
    tabla(["N.º", "Qué se cambió", "Afecta", "Por qué", "¿Aceptado?", "Aceptado por / fecha"], D.SC),
    "",
    "## Trazabilidad",
    "",
    tabla(["Código", "Cómo lo cumple hoy", "Dónde verlo", "Casos de prueba", "SC", "Estado"], D.TRAZA),
    "",
]
open(sys.argv[1], "w", encoding="utf-8").write("\n".join(partes))
print("ok", len(D.CASOS))
