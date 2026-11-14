# web/auditoria_textos.py — Qué significa cada evento de la auditoría (v1.6, ADR-W-013). Solo textos para la pantalla
# Auditoría: el código de la acción se guarda tal cual en audit_events y aquí se explica en lenguaje sencillo.

CATEGORIAS = {
    "ingresos": "Ingresos",
    "cuentas": "Cuentas y celulares",
    "casos": "Casos y decisiones",
    "fotos": "Fotos, papelera y limpieza",
    "campo": "Sesiones del campo",
    "catalogos": "Catálogos y mapa",
    "avisos": "Avisos",
    "ia": "IA",
}

# código → (categoría, explicación)
ACCIONES = {
    "INGRESO_WEB": ("ingresos", "Alguien inició sesión en la web."),
    "INGRESO_APP": ("ingresos", "Alguien inició sesión en la app móvil."),
    "CUENTA_REGISTRADA": ("cuentas", "Una persona pidió una cuenta desde la app (queda pendiente)."),
    "CUENTA_CREADA": ("cuentas", "El administrador creó una cuenta."),
    "CUENTA_APROBADA": ("cuentas", "El administrador aprobó una solicitud de cuenta."),
    "CUENTA_ESTADO": ("cuentas", "Una cuenta fue rechazada, bloqueada o desbloqueada."),
    "CUENTA_EDITADA": ("cuentas", "Se cambiaron los datos de una cuenta."),
    "ROLES_CAMBIADOS": ("cuentas", "Se cambiaron los roles de una cuenta."),
    "CONTRASENA_TEMPORAL": ("cuentas", "El administrador generó una contraseña temporal."),
    "CONTRASENA_ASIGNADA": ("cuentas", "El administrador asignó una contraseña."),
    "CONTRASENA_CAMBIADA_WEB": ("cuentas", "La persona cambió su contraseña en la web."),
    "CONTRASENA_CAMBIADA_APP": ("cuentas", "La persona cambió su contraseña en la app."),
    "CELULAR_REVOCADO": ("cuentas", "Un celular fue revocado: ya no puede sincronizar."),
    "CASO_ABIERTO": ("casos", "Se abrió un caso (por la IA o a mano por el especialista)."),
    "CASO_DECIDIDO": ("casos", "El especialista decidió un caso."),
    "CASO_CORREGIDO": ("casos", "El especialista corrigió una decisión (con motivo)."),
    "CASO_CONFIRMADO_POR_IA": ("casos", "La IA confirmó un caso sola por su alta confianza."),
    "CASO_DESCARTADO_POR_IA": ("casos", "La IA descartó la foto: no abrió caso."),
    "CASO_DEVUELTO_A_REVISION": ("casos", "Un caso volvió a «Pendiente de revisión» al aplicar reglas nuevas."),
    "CASO_NUEVO_ANALISIS": ("casos", "Un caso se actualizó con un análisis nuevo de la IA."),
    "CASO_UNIDO_AL_LUGAR": ("casos", "Dos casos del mismo lugar se unieron en uno."),
    "CASO_RESPALDADO_OTRA_CAMARA": ("casos", "La otra cámara del mismo lugar respaldó el caso."),
    "CASO_FOTO_PRINCIPAL_OTRA_CAMARA": ("casos", "La foto de la otra cámara pasó a ser la principal del caso."),
    "ANALISIS_POSTERIOR_A_DECISION": ("casos", "Llegó un análisis después de la decisión; la decisión no cambió."),
    "EXPORTACION_CASOS": ("casos", "Alguien descargó el CSV de casos."),
    "CAPTURA_CONFIRMADA": ("fotos", "Llegó una foto desde la app y quedó guardada."),
    "FOTO_A_PAPELERA": ("fotos", "El administrador mandó una foto a la papelera."),
    "FOTO_RESTAURADA": ("fotos", "Una foto salió de la papelera."),
    "FOTOS_PAPELERA_ELIMINADAS": ("fotos", "Se borraron para siempre fotos de la papelera."),
    "PAPELERA_VACIADA": ("fotos", "El administrador vació la papelera."),
    "PAPELERA_VENCIDAS_ELIMINADAS": ("fotos", "El sistema borró fotos con más de 30 días en la papelera."),
    "FOTOS_DESCARTADAS_ELIMINADAS": ("fotos", "La limpieza borró fotos sin indicios o descartadas."),
    "SESION_ELIMINADA": ("fotos", "El administrador borró una sesión completa."),
    "SESION_RECIBIDA": ("campo", "Llegó una sesión de monitoreo desde el controlador."),
    "SESION_CERRADA": ("campo", "Una sesión de monitoreo quedó cerrada y sincronizada."),
    "PASADA_RECIBIDA": ("campo", "Llegó una pasada (un lado de una hilera)."),
    "CATALOGO_CREADO": ("catalogos", "Se creó un lote, hilera, segmento o marcador."),
    "CATALOGO_EDITADO": ("catalogos", "Se editó un elemento del catálogo."),
    "CATALOGO_DESACTIVADO": ("catalogos", "Se desactivó un elemento del catálogo (no se borra)."),
    "CATALOGO_REACTIVADO": ("catalogos", "Se reactivó un elemento del catálogo."),
    "CATALOGO_LOTE_HILERAS": ("catalogos", "Se agregaron hileras en bloque a un lote."),
    "CATALOGO_LOTE_SEGMENTOS": ("catalogos", "Se aplicaron los segmentos estándar a un lote."),
    "LOTE_CONTORNO": ("catalogos", "Se dibujó o cambió el contorno de un lote en el mapa."),
    "MARCADOR_UBICADO": ("catalogos", "Se ubicó un marcador (inicio o fin de hilera) en el mapa."),
    "PUNTO_CREADO": ("catalogos", "Se creó un punto del fundo en el mapa."),
    "PUNTO_EDITADO": ("catalogos", "Se editó un punto del fundo."),
    "PUNTO_ELIMINADO": ("catalogos", "Se eliminó un punto del fundo."),
    "DESTINATARIO_GUARDADO": ("avisos", "Se creó o cambió un destinatario de avisos."),
    "DESTINATARIO_PRUEBA": ("avisos", "Se envió un mensaje de prueba de Telegram a un destinatario."),
    "AVISO_SIN_DESTINATARIOS": ("avisos", "Se confirmó un caso pero el lote no tiene destinatarios activos."),
    "TAREA_IA_REENCOLADA": ("ia", "El administrador volvió a poner un análisis en la cola."),
    "MODELO_UMBRALES": ("ia", "Cambiaron las reglas con las que la IA decide."),
}

ENTIDADES = {
    "user": "Cuenta", "device": "Celular", "case": "Caso", "capture": "Foto", "session": "Sesión", "pass": "Pasada",
    "field_lot": "Lote", "field_row": "Hilera", "field_segment": "Segmento", "marker": "Marcador",
    "point": "Punto del mapa", "notification_recipient": "Destinatario", "ai_task": "Análisis de IA",
    "model_config": "Modelo de IA", "export": "Exportación",
}


def explicar(accion):
    return ACCIONES.get(accion, ("", ""))[1]


def acciones_de(categoria):
    return [a for a, (c, _) in ACCIONES.items() if c == categoria]
