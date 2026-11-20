# web/ayudas.py — Ayuda corta de cada pantalla (v1.6, ADR-W-013): pasos exactos y qué hacer si algo falla.
# Es la única fuente de estos textos: los muestra la cabecera de cada página («Cómo se usa esta página»), la página
# /ayuda/ y los manuales en PDF los repiten. Si cambias una pantalla, cambia aquí sus pasos.

AYUDAS = {
    "dashboard": {
        "titulo": "Panel del fundo",
        "pasos": [
            "Elige el periodo en «Desde» y «Hasta» y pulsa «Aplicar».",
            "Cada tarjeta es un indicador del periodo; tócala para ver la lista filtrada.",
            "«Ver casos pendientes» abre la bandeja con lo que falta revisar.",
        ],
        "si_falla": [
            "Los números se recalculan como máximo cada 60 segundos.",
            "¿Todo en cero? Amplía el periodo: solo cuentan las fotos de esas fechas.",
        ],
    },
    "bandeja": {
        "titulo": "Bandeja de casos",
        "pasos": [
            "Por defecto ves los casos «Por revisar», los más antiguos primero.",
            "Filtra por estado, lote, origen o fechas: la lista cambia sola.",
            "Abre un caso con un clic en su fila.",
            "La pestaña «Descartadas por la IA» muestra las fotos que la IA dejó sin caso.",
        ],
        "si_falla": [
            "¿No aparece un caso? Pulsa «Limpiar» para quitar los filtros.",
            "La lista se actualiza sola cada 15 segundos; no hace falta recargar.",
        ],
    },
    "descartadas_ia": {
        "titulo": "Descartadas por la IA",
        "pasos": [
            "Son fotos que la IA analizó y no le parecieron plaga: no tienen caso ni aviso.",
            "Revísalas de vez en cuando con «Ver foto».",
            "Si ves una plaga, el especialista abre la foto y la manda a revisión con un caso manual.",
        ],
        "si_falla": ["Una foto rescatada sale de esta lista y aparece en la bandeja."],
    },
    "caso": {
        "titulo": "Revisar un caso",
        "pasos": [
            "Mira la foto: acerca con + / − o la rueda del ratón, y usa «Cajas» para ver lo que marcó la IA.",
            "«Original» carga la foto en resolución completa.",
            "Revisa la ubicación (lote, hilera, lado, segmento) y la foto de la otra cámara del mismo lugar.",
            "El especialista elige la decisión, escribe una observación y pulsa «Guardar decisión».",
            "Para cambiar una decisión: «Corregir la decisión», con el motivo (queda en el historial).",
        ],
        "si_falla": [
            "¿No ves los botones de decisión? Solo el rol Especialista fitosanitario decide.",
            "«Este caso ya fue decidido»: otra persona decidió antes; se muestra la decisión vigente.",
            "Solo «Confirmado» genera avisos por Telegram.",
        ],
    },
    "captura": {
        "titulo": "Foto",
        "pasos": [
            "Muestra la foto, su calidad, su ubicación y el análisis de la IA.",
            "Si la IA no abrió caso y ves una plaga, el especialista puede abrir un caso manual desde aquí.",
            "El administrador puede quitarla: va a la papelera, donde se puede restaurar durante 30 días.",
        ],
        "si_falla": ["Una foto en la papelera no se analiza ni se puede decidir hasta restaurarla."],
    },
    "mapa": {
        "titulo": "Mapa del fundo",
        "pasos": [
            "Cada punto es un caso; su color indica el estado de revisión.",
            "Filtra por estado, lote y fechas; toca un punto para abrir el caso.",
            "«Medir» y «Distancia entre lotes» calculan distancias sobre el mapa.",
            "Administrador y supervisor pueden dibujar contornos de lote, inicio y fin de hileras y puntos del fundo.",
        ],
        "si_falla": [
            "Si no carga la imagen satelital, revisa tu conexión: los datos se muestran igual.",
            "Un borde punteado indica ubicación aproximada (por marcador, sin GPS).",
        ],
    },
    "plano": {
        "titulo": "Plano de hileras",
        "pasos": [
            "Elige el lote y pulsa «Aplicar».",
            "Cada barra es una hilera; su largo es proporcional a sus plantas.",
            "Los recuadros marcan los segmentos con casos; toca uno para ver los casos de ese lote en la bandeja.",
        ],
        "si_falla": ["«n / m hileras cubiertas» cuenta solo las hileras recorridas por los dos lados (A y B)."],
    },
    "sesiones": {
        "titulo": "Sesiones de monitoreo",
        "pasos": [
            "Cada fila es una salida al campo que el controlador ya sincronizó.",
            "Ábrela para ver el operador, la duración, las cámaras, las pasadas, las incidencias y las fotos.",
        ],
        "si_falla": ["¿Falta una sesión? Todavía no se sincronizó desde el celular controlador."],
    },
    "sesion": {
        "titulo": "Detalle de una sesión",
        "pasos": [
            "Arriba: operador, duración, versión de la app y calidad de las fotos.",
            "Abajo: cámaras vinculadas, pasadas (lado y estado), incidencias y galería de fotos.",
            "El administrador puede «Eliminar sesión»: borra para siempre y pide escribir ELIMINAR.",
        ],
        "si_falla": ["Para quitar solo algunas fotos usa la papelera desde cada foto: se puede deshacer."],
    },
    "reportes": {
        "titulo": "Reportes",
        "pasos": [
            "Elige lote, estado y fechas.",
            "«Descargar CSV» baja los casos y decisiones; ábrelo en Excel.",
            "Para un informe en PDF: abre el Panel o un caso y usa Imprimir → Guardar como PDF del navegador.",
        ],
        "si_falla": ["Cada exportación queda registrada en la auditoría."],
    },
    "notificaciones": {
        "titulo": "Avisos por Telegram",
        "pasos": [
            "Cada fila es un envío a un destinatario: caso, destinatario, estado, intentos y error.",
            "Se crean solos al confirmar un caso; el sistema los envía y reintenta si Telegram falla.",
            "Filtra por estado para ver solo los errores.",
        ],
        "si_falla": [
            "«chat not found»: el número de chat está mal o la persona no pulsó «Iniciar» en el bot.",
            "«bot was blocked» o «kicked»: la persona bloqueó el bot o lo sacaron del grupo.",
            "Corrige en Destinatarios y usa «Enviar prueba» antes de esperar el próximo caso.",
        ],
    },
    "ia": {
        "titulo": "Estado de la IA",
        "pasos": [
            "Arriba: el modelo activo y sus parámetros.",
            "Tarjetas: cuántas fotos hay en cada estado del análisis.",
            "Errores de análisis: el administrador pulsa «Reencolar» para volver a intentarlo.",
        ],
        "si_falla": [
            "«Sin modelo activo»: lo configura el responsable técnico; las fotos esperan en la cola.",
            "La IA sugiere indicios, nunca diagnostica: la decisión es del especialista.",
        ],
    },
    "usuarios": {
        "titulo": "Usuarios",
        "pasos": [
            "«Solicitudes pendientes» (llegan desde la app): pulsa «Aprobar» —la cuenta queda como «Operador de campo»— o «Rechazar».",
            "«Nueva cuenta»: nombre, correo, tipo y roles → «Crear cuenta y generar contraseña temporal».",
            "La contraseña temporal se muestra una sola vez: anótala y entrégala en persona.",
            "En «Todas las cuentas»: «Roles» (solo cuentas de la web), «Contraseña temporal», «Bloquear» o «Desbloquear».",
        ],
        "si_falla": [
            "«El correo ya está registrado»: busca a la persona en «Todas las cuentas».",
            "No puede entrar a la web: revisa que la cuenta esté Activa y tenga un rol de la web.",
            "Una persona puede tener varios roles (por ejemplo Administrador y Especialista).",
        ],
    },
    "dispositivos": {
        "titulo": "Celulares",
        "pasos": [
            "Cada celular aparece solo cuando alguien inicia sesión en la app con internet.",
            "«Revocar» bloquea ese celular: ya no podrá sincronizar ni iniciar sesión.",
        ],
        "si_falla": ["Revocar no se puede deshacer en esta versión: úsalo si el celular se perdió o lo robaron."],
    },
    "destinatarios": {
        "titulo": "Destinatarios de avisos",
        "pasos": [
            "La persona abre el bot en Telegram (enlace de esta página) y pulsa «Iniciar». "
            "Para un grupo: agrega el bot al grupo y escribe un mensaje.",
            "Pulsa «Buscar chats»: elige a la persona o al grupo y pulsa «Usar este chat».",
            "Completa nombre, función y lotes (vacío = todos), marca «Aceptó recibir avisos» y «Activo», y guarda.",
            "Pulsa «Enviar prueba» en su fila: debe llegarle un mensaje.",
        ],
        "si_falla": [
            "El chat no es el número de celular: es el número que muestra «Buscar chats».",
            "Un grupo es un destinatario aparte; su número empieza con «-».",
            "Telegram guarda los mensajes al bot solo 24 horas: si no aparece, que escriba de nuevo.",
        ],
    },
    "catalogos": {
        "titulo": "Catálogos del fundo",
        "pasos": [
            "«Nuevo lote»: código y nombre → «Crear lote».",
            "Abre el lote y usa «Agregar hileras» (desde–hasta y largo o plantas): se crean los segmentos y marcadores.",
            "«Desactivar» oculta un lote, hilera o segmento sin borrarlo; «Reactivar» lo devuelve.",
            "Los celulares reciben los cambios en la app con Catálogos → Actualizar.",
        ],
        "si_falla": [
            "Una hilera marcada «fuera del estándar» se corrige con «Aplicar 10 segmentos» en su lote.",
            "Nada se borra: la historia de las fotos sigue apuntando a sus catálogos.",
        ],
    },
    "papelera": {
        "titulo": "Papelera de fotos",
        "pasos": [
            "Aquí llegan las fotos que el administrador quitó desde la foto, el caso, la sesión o la bandeja.",
            "«Restaurar» la devuelve con su caso e historial.",
            "«Borrar para siempre» elimina una; «Vaciar la papelera» pide escribir ELIMINAR.",
        ],
        "si_falla": ["Si nadie hace nada, cada foto se borra sola a los 30 días."],
    },
    "limpieza": {
        "titulo": "Limpieza de fotos",
        "pasos": [
            "Elige la antigüedad y pulsa «Calcular» para ver cuántas fotos se borrarían.",
            "Solo cuenta fotos «Sin indicios» o «Descartado por la IA»; nunca una foto con caso.",
            "Escribe ELIMINAR y confirma.",
        ],
        "si_falla": [
            "No se puede deshacer. Para quitar una foto suelta usa la papelera.",
            "Las fotos sirven para entrenar la IA: limpia solo si hace falta espacio.",
        ],
    },
    "auditoria": {
        "titulo": "Auditoría",
        "pasos": [
            "Elige una categoría o busca por acción o por ID.",
            "Cada fila dice quién hizo qué, cuándo, sobre qué registro y qué cambió.",
            "«Sistema» significa una acción automática (análisis de la IA, avisos, papelera vencida).",
        ],
        "si_falla": ["Nadie puede editar ni borrar estos registros, tampoco el administrador."],
    },
    "cambiar_contrasena": {
        "titulo": "Cambiar contraseña",
        "pasos": [
            "Escribe la contraseña actual (o la temporal que te dio el administrador).",
            "Escribe la nueva dos veces: 8 o más caracteres, con letras y números.",
        ],
        "si_falla": ["¿Olvidaste la actual? Pide al administrador una contraseña temporal."],
    },
}

# Página (nombre de la ruta) → ayuda que muestra la cabecera.
POR_PAGINA = {
    "dashboard": "dashboard", "bandeja": "bandeja", "descartadas_ia": "descartadas_ia", "caso": "caso",
    "captura": "captura", "mapa": "mapa", "plano": "plano", "sesiones": "sesiones", "sesion": "sesion",
    "reportes": "reportes", "notificaciones": "notificaciones", "ia": "ia", "usuarios": "usuarios",
    "usuario_editar": "usuarios", "dispositivos": "dispositivos", "catalogos": "catalogos",
    "catalogo_lote": "catalogos", "catalogo_hilera": "catalogos", "papelera": "papelera", "limpieza": "limpieza",
    "sesion_eliminar": "limpieza", "cambiar_contrasena": "cambiar_contrasena",
    # Destinatarios y Auditoría muestran sus pasos dentro de la página (tarjeta propia), no en la cabecera.
}


def para_pagina(nombre_ruta):
    clave = POR_PAGINA.get(nombre_ruta or "")
    return AYUDAS.get(clave) if clave else None
