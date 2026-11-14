# web/middleware.py
from django.utils.cache import add_never_cache_headers, patch_vary_headers


class NoStoreForAuthenticatedMiddleware:
    """Las páginas con datos de casos y URLs firmadas no se guardan en cachés ni en el historial del navegador."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        if getattr(request, "user", None) is not None and request.user.is_authenticated:
            if not response.has_header("X-Foto-Demo"):  # fotos del Cloudinary simulado (solo dev): caché privada
                add_never_cache_headers(response)
            patch_vary_headers(response, ("HX-Request",))  # la misma URL devuelve página completa o fragmento
        return response


class CabecerasSeguridadMiddleware:
    """v1.6 (ADR-W-013): Content-Security-Policy y Permissions-Policy en todas las respuestas de Django.

    La web no tiene JavaScript en línea (W-17) ni CDN (W-01), así que los scripts solo pueden venir del mismo
    dominio. Los estilos en línea (atributos style) siguen permitidos. Las imágenes externas son las fotos firmadas de
    Cloudinary y las teselas del mapa. Los valores están en config/settings.py (CSP y PERMISSIONS_POLICY).
    """

    def __init__(self, get_response):
        from django.conf import settings

        self.get_response = get_response
        self.csp = settings.CONTENT_SECURITY_POLICY
        self.permisos = settings.PERMISSIONS_POLICY

    def __call__(self, request):
        response = self.get_response(request)
        if self.csp and not response.has_header("Content-Security-Policy"):
            response["Content-Security-Policy"] = self.csp
        if self.permisos and not response.has_header("Permissions-Policy"):
            response["Permissions-Policy"] = self.permisos
        return response
