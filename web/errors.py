# web/errors.py — 403 legible (también para HTMX: el fragmento muestra el motivo en lugar de romper la pantalla).
import logging

from django.conf import settings
from django.http import HttpResponseServerError
from django.shortcuts import render
from django.template import loader

log = logging.getLogger("riachuelo.http")


def forbidden(request, exception=None):
    template = "web/partials/error.html" if getattr(request, "htmx", False) else "web/403.html"
    return render(request, template, {"mensaje": "No tienes permiso para esta acción."}, status=403)


def server_error(request):
    """v1.6.3 (C-01): 500 con el «Código de soporte» (traceId) para que el usuario lo copie al portal.
    Se renderiza SIN procesadores de contexto (la base puede estar caída) y nunca debe lanzar otra excepción."""
    trace_id = str(getattr(request, "trace_id", "") or "")[:40]
    try:
        html = loader.get_template("500.html").render({"trace_id": trace_id, "soporte_url": settings.SOPORTE_URL})
    except Exception:  # noqa: BLE001 — último recurso: texto plano
        log.exception("No se pudo mostrar la página 500")
        html = f"Error del servidor. Código de soporte: {trace_id}" if trace_id else "Error del servidor."
    return HttpResponseServerError(html)
