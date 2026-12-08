"""v1.6 (ADR-W-013): ayuda de cada página, manuales en PDF, destinatarios guiados, auditoría con contexto y cabeceras
de seguridad."""
import tempfile
from pathlib import Path
from unittest import mock

from django.core.cache import cache
from django.test import Client, TestCase, override_settings
from django.urls import reverse

from auditoria import services as audit
from auditoria.models import AuditEvent
from notificaciones.telegram import TelegramError, explicar_error
from web import ayudas, messages as M
from web.tests import factories as F
from web.tests.test_views import login

ENVIADOS = []


class BotFalso:
    """Cliente de Telegram de prueba: no sale a internet."""

    def __init__(self, *a, **k):
        pass

    def get_me(self):
        return {"username": "riachuelo_prueba_bot"}

    def get_updates(self):
        return [{"message": {"chat": {"id": 555, "type": "private", "first_name": "Ana", "last_name": "Ríos"}}},
                {"message": {"chat": {"id": -1009, "type": "supergroup", "title": "Alertas"}}},
                {"message": {"chat": {"id": 555, "type": "private", "first_name": "Ana", "last_name": "Ríos"}}}]

    def send(self, m):
        ENVIADOS.append(m)
        return "1"


class BotQueFalla(BotFalso):
    def get_updates(self):
        raise TelegramError("HTTP 401: Unauthorized", retryable=False)

    def send(self, m):
        raise TelegramError("HTTP 400: Bad Request: chat not found", retryable=False)


class AyudaYManuales(TestCase):
    def setUp(self):
        cache.clear()
        self.w = F.world()

    def test_todos_los_roles_de_la_web_ven_la_ayuda(self):
        for u in (self.w.admin, self.w.esp, self.w.sup):
            r = login(Client(), u).get(reverse("web:ayuda"))
            self.assertContains(r, "Manual de usuario · Plataforma web")
            self.assertContains(r, "Guías rápidas de cada pantalla")

    def test_sin_sesion_no_hay_manuales(self):
        r = Client().get(reverse("web:ayuda_pdf", args=["manual-web"]))
        self.assertEqual(r.status_code, 302)
        self.assertIn(reverse("web:login"), r["Location"])

    def test_pdf_se_sirve_solo_si_existe_y_es_conocido(self):
        c = login(Client(), self.w.sup)
        with tempfile.TemporaryDirectory() as d:
            with mock.patch("web.views._carpeta_manuales", return_value=Path(d)):
                self.assertEqual(c.get(reverse("web:ayuda_pdf", args=["manual-web"])).status_code, 404)
                (Path(d) / "Manual_de_usuario_Plataforma_Web.pdf").write_bytes(b"%PDF-1.7 prueba")
                r = c.get(reverse("web:ayuda_pdf", args=["manual-web"]))
                self.assertEqual(r.status_code, 200)
                self.assertEqual(r["Content-Type"], "application/pdf")
                self.assertEqual(b"".join(r.streaming_content), b"%PDF-1.7 prueba")
                self.assertEqual(c.get(reverse("web:ayuda_pdf", args=["otro"])).status_code, 404)

    def test_cada_pagina_muestra_su_ayuda(self):
        r = login(Client(), self.w.esp).get(reverse("web:bandeja"))
        self.assertContains(r, "Cómo se usa esta página")
        self.assertContains(r, ayudas.AYUDAS["bandeja"]["pasos"][0])

    def test_destinatarios_y_auditoria_traen_la_ayuda_dentro_de_la_pagina(self):
        c = login(Client(), self.w.admin)
        for nombre in ("web:destinatarios", "web:auditoria"):
            self.assertNotContains(c.get(reverse(nombre)), "Cómo se usa esta página")

    def test_sin_enlace_a_la_gestion_tecnica(self):
        self.w.admin.is_superuser = True
        self.w.admin.save()
        c = login(Client(), self.w.admin)
        for nombre in ("web:dashboard", "web:ia"):
            r = c.get(reverse(nombre))
            self.assertNotContains(r, "/gestion/")
            self.assertNotContains(r, "Django Admin")


@override_settings(TELEGRAM_CLIENT="web.tests.test_ayuda.BotFalso", TELEGRAM_BOT_TOKEN="x")
class DestinatariosGuiados(TestCase):
    def setUp(self):
        cache.clear()
        ENVIADOS.clear()
        self.w = F.world()
        self.c = login(Client(), self.w.admin)

    def test_buscar_chats_lista_personas_y_grupos_sin_repetir(self):
        F.recipient("Ana", telegram_chat_id="555")
        r = self.c.get(reverse("web:destinatario_chats"), HTTP_HX_REQUEST="true")
        self.assertContains(r, "data-usar-chat=", count=2)
        self.assertContains(r, "Ana Ríos")
        self.assertContains(r, "Grupo")
        self.assertContains(r, "ya registrado como Ana")

    @override_settings(TELEGRAM_CLIENT="web.tests.test_ayuda.BotQueFalla")
    def test_buscar_chats_explica_el_error(self):
        r = self.c.get(reverse("web:destinatario_chats"), HTTP_HX_REQUEST="true")
        self.assertContains(r, "El bot no está configurado en el servidor")

    def test_buscar_chats_es_solo_del_administrador(self):
        r = login(Client(), self.w.esp).get(reverse("web:destinatario_chats"))
        self.assertEqual(r.status_code, 403)

    def test_enviar_prueba(self):
        d = F.recipient("Jefe", telegram_chat_id="777")
        r = self.c.post(reverse("web:destinatario_prueba", args=[d.pk]), follow=True)
        self.assertContains(r, "Mensaje de prueba enviado a Jefe")
        self.assertEqual(ENVIADOS[0].chat_id, "777")
        self.assertTrue(AuditEvent.objects.filter(action="DESTINATARIO_PRUEBA", entity_id=str(d.pk)).exists())

    @override_settings(TELEGRAM_CLIENT="web.tests.test_ayuda.BotQueFalla")
    def test_prueba_fallida_dice_que_hacer(self):
        d = F.recipient("Jefe", telegram_chat_id="777")
        r = self.c.post(reverse("web:destinatario_prueba", args=[d.pk]), follow=True)
        self.assertContains(r, "Telegram no encuentra ese chat")

    def test_prueba_sin_chat(self):
        d = F.recipient("Sin chat", telegram_chat_id="")
        r = self.c.post(reverse("web:destinatario_prueba", args=[d.pk]), follow=True)
        self.assertContains(r, "Falta el chat de Telegram de Sin chat")
        self.assertEqual(ENVIADOS, [])

    def test_celular_en_el_campo_del_chat(self):
        r = self.c.post(reverse("web:destinatarios"), {"full_name": "X", "telegram_chat_id": "+51987654321",
                                                       "role_label": "OTRO", "active": "on", "opt_in": "on"})
        self.assertContains(r, "Eso parece un número de celular")
        self.assertContains(r, "Revisa los campos marcados en rojo")

    def test_guardar_sin_consentimiento_avisa(self):
        r = self.c.post(reverse("web:destinatarios"), {"full_name": "Luis", "telegram_chat_id": "123456",
                                                       "role_label": "OTRO", "active": "on"}, follow=True)
        self.assertContains(r, M.DESTINATARIO_SIN_CONSENTIMIENTO.format(nombre="Luis"))

    def test_aviso_si_nadie_recibira(self):
        r = self.c.get(reverse("web:destinatarios"))
        self.assertContains(r, "Nadie recibirá avisos todavía")
        F.recipient("Listo", telegram_chat_id="999")
        self.assertNotContains(self.c.get(reverse("web:destinatarios")), "Nadie recibirá avisos todavía")

    def test_enlace_al_bot(self):
        self.assertContains(self.c.get(reverse("web:destinatarios")), "@riachuelo_prueba_bot")


class ExplicarErrores(TestCase):
    def test_mensajes(self):
        casos = {"HTTP 400: Bad Request: chat not found": "no encuentra ese chat",
                 "HTTP 403: Forbidden: bot was blocked by the user": "bloqueó el bot",
                 "HTTP 403: Forbidden: bot was kicked from the supergroup chat": "no está en ese grupo",
                 "Falta TELEGRAM_BOT_TOKEN": "no está configurado",
                 "Red: timeout": "No hubo respuesta"}
        for error, texto in casos.items():
            self.assertIn(texto, explicar_error(TelegramError(error)))


class AuditoriaConContexto(TestCase):
    def setUp(self):
        cache.clear()
        self.w = F.world()
        self.c = login(Client(), self.w.admin)
        audit.record("user", self.w.sup.pk, "ROLES_CAMBIADOS", self.w.admin, {"roles": []}, {"roles": ["SUPERVISOR"]})
        audit.record("case", "abc", "CASO_DECIDIDO", self.w.esp, None, {"status": "DESCARTADO"})

    def test_explica_para_que_sirve_y_cada_accion(self):
        r = self.c.get(reverse("web:auditoria"))
        self.assertContains(r, "¿Para qué sirve?")
        self.assertContains(r, "El especialista decidió un caso.")
        self.assertContains(r, "Se cambiaron los roles de una cuenta.")

    def test_filtro_por_categoria(self):
        r = self.c.get(reverse("web:auditoria") + "?cat=casos")
        self.assertContains(r, "CASO_DECIDIDO")
        self.assertNotContains(r, "<span class=\"chip\">ROLES_CAMBIADOS</span>", html=False)

    def test_categoria_desconocida_muestra_todo(self):
        r = self.c.get(reverse("web:auditoria") + "?cat=nada")
        self.assertContains(r, "ROLES_CAMBIADOS")


class CabecerasDeSeguridad(TestCase):
    def test_csp_y_permisos(self):
        r = Client().get(reverse("web:login"))
        csp = r["Content-Security-Policy"]
        self.assertIn("script-src 'self'", csp)
        self.assertNotIn("unsafe-eval", csp)
        self.assertIn("frame-ancestors 'none'", csp)
        self.assertIn("camera=()", r["Permissions-Policy"])

    def test_cookie_csrf_no_legible_desde_javascript(self):
        r = Client().get(reverse("web:login"))
        self.assertTrue(r.cookies["csrftoken"]["httponly"])

    def test_htmx_sin_eval(self):
        c = login(Client(), F.user("s@x.pe", "SUPERVISOR"))
        self.assertContains(c.get(reverse("web:dashboard")), '"allowEval":false')


class ReportarUnProblema(TestCase):
    """v1.6.2: enlace al portal de soporte de Jira (14.7.10) en la Ayuda y en el pie de página."""

    URL = "https://soporte.ejemplo/portal/1"

    def setUp(self):
        cache.clear()
        self.w = F.world()

    @override_settings(SOPORTE_URL=URL)
    def test_ayuda_y_pie_enlazan_al_portal(self):
        r = login(Client(), self.w.esp).get(reverse("web:ayuda"))
        self.assertContains(r, "¿Algo no funciona?")
        self.assertContains(r, f'href="{self.URL}" target="_blank" rel="noopener"', count=2)
        r = login(Client(), self.w.sup).get(reverse("web:bandeja"))
        self.assertContains(r, "Reportar un problema")

    @override_settings(SOPORTE_URL="")
    def test_sin_url_no_hay_enlace(self):
        r = login(Client(), self.w.admin).get(reverse("web:ayuda"))
        self.assertNotContains(r, "Reportar un problema")
        self.assertNotContains(r, "¿Algo no funciona?")


class EnlaceSoporte(TestCase):
    """v1.6.3 (ADR-W-015): /soporte/ es público y redirige al portal configurado; lo usa la app móvil 0.6.2."""

    URL = "https://soporte.ejemplo/portal/1"

    @override_settings(SOPORTE_URL=URL)
    def test_redirige_al_portal_sin_iniciar_sesion(self):
        r = Client().get(reverse("web:soporte"))
        self.assertEqual(r.status_code, 302)
        self.assertEqual(r["Location"], self.URL)

    @override_settings(SOPORTE_URL=URL)
    def test_ignora_parametros_de_la_peticion(self):
        r = Client().get(reverse("web:soporte") + "?next=https://malo.example.com/")
        self.assertEqual(r["Location"], self.URL)

    @override_settings(SOPORTE_URL="")
    def test_sin_portal_configurado_responde_404(self):
        self.assertEqual(Client().get(reverse("web:soporte")).status_code, 404)

    @override_settings(SOPORTE_URL=URL)
    def test_solo_get_y_head(self):
        self.assertEqual(Client().post(reverse("web:soporte")).status_code, 405)
        r = Client().head(reverse("web:soporte"))
        self.assertEqual(r.status_code, 302)
        self.assertEqual(r["Location"], self.URL)

    def test_ingreso_ya_no_menciona_la_mochila(self):
        r = Client().get(reverse("web:login"))
        self.assertNotContains(r, "mochila")
        self.assertContains(r, "soporte de captura")

class CodigoDeSoporte(TestCase):
    """v1.6.3 (C-01, C-02, C-05, C-06): el «Código de soporte» (traceId) se ve en los errores y se busca en Auditoría."""

    def setUp(self):
        cache.clear()
        self.w = F.world()

    @override_settings(SOPORTE_URL="https://soporte.ejemplo/portal/1")
    def test_500_muestra_el_codigo_y_el_enlace(self):
        from django.test import RequestFactory
        from web import errors
        req = RequestFactory().get("/cualquier-cosa/")
        req.trace_id = "abc123def4567890"
        r = errors.server_error(req)
        self.assertEqual(r.status_code, 500)
        html = r.content.decode()
        self.assertIn("Código de soporte: <strong>abc123def4567890</strong>", html)
        self.assertIn('href="https://soporte.ejemplo/portal/1"', html)

    def test_500_sin_codigo_no_muestra_la_linea(self):
        from django.test import RequestFactory
        from web import errors
        r = errors.server_error(RequestFactory().get("/"))
        self.assertEqual(r.status_code, 500)
        self.assertNotIn("Código de soporte", r.content.decode())

    def test_404_y_403_muestran_el_codigo(self):
        r = Client().get("/no-existe-esta-pagina/", HTTP_X_TRACE_ID="traza404prueba")
        self.assertEqual(r.status_code, 404)
        self.assertContains(r, "traza404prueba", status_code=404)
        r = login(Client(), self.w.esp).get(reverse("web:auditoria"), HTTP_X_TRACE_ID="traza403prueba")
        self.assertContains(r, "traza403prueba", status_code=403)

    def test_auditoria_busca_por_codigo_de_soporte(self):
        audit.record("case", "caso-con-codigo", "CASO_DECIDIDO", self.w.esp, None, {"status": "DESCARTADO"},
                     trace_id="codigobuscado01")
        audit.record("case", "caso-sin-codigo", "CASO_DECIDIDO", self.w.esp, None, {"status": "DESCARTADO"},
                     trace_id="otrocodigo00000")
        r = login(Client(), self.w.admin).get(reverse("web:auditoria"), {"q": "codigobuscado01"})
        self.assertContains(r, "caso-con-codi")
        self.assertNotContains(r, "caso-sin-codi")

    @override_settings(LOG_REQUESTS=True)
    def test_salud_correcta_no_llena_el_registro(self):
        with self.assertNoLogs("riachuelo.http", "INFO"):
            self.assertEqual(Client().get("/api/v1/health").status_code, 200)
