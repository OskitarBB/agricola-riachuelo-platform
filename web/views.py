# web/views.py — Vistas de la web. Cada vista: decorador @web_view (permiso) → formulario → servicio → plantilla.
import csv
from urllib.parse import urlencode

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import login, logout, update_session_auth_hash
from django.contrib.auth.forms import PasswordChangeForm
from django.core.cache import cache
from django.core.exceptions import ValidationError
from django.core.paginator import Paginator
from django.db.models import Count, Q
from django.http import Http404, HttpResponse, JsonResponse, StreamingHttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.gzip import gzip_page
from django.views.decorators.http import require_GET, require_http_methods, require_POST, require_safe

from auditoria import services as audit
from auditoria.models import AuditEvent
from campo import services as catalogo
from campo.models import FieldLot, FieldRow, FieldSegment, Marker
from cuentas import services as cuentas
from cuentas.models import AccountStatus, Device, PasswordResetRequest, Role, User
from evidencias.media import signed_image_url
from evidencias import papelera
from evidencias.models import Capture
from ia import services as ia
from ia.models import AiStatus, AiTask, ModelConfig
from monitoreo.models import MonitoringSession
from notificaciones.models import Notification, NotificationRecipient
from revision import services as revision
from revision.models import CON_AVISO, DECIDIBLES, Case, ReviewStatus
from web import messages as M
from web import auditoria_textos, ayudas, queries
from web.forms import (ROLES_WEB, AsignarContrasenaForm, CorrectionForm, DecisionForm, DividirForm, EditarCuentaForm,
                       FiltroCasosForm, FiltroDescartadasForm, HileraForm, HilerasForm, LoginForm, LoteForm,
                       MarcadorForm, NuevaCuentaForm, RecipientForm, RolesWebForm, SegmentoForm)
from web.permissions import can, web_view


# ------------------------------------------------------------------ cuenta
@require_http_methods(["GET", "POST"])
def ingresar(request):
    if request.user.is_authenticated and request.user.can_use_web:
        return redirect("web:dashboard")
    form = LoginForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        login(request, form.user, backend="django.contrib.auth.backends.ModelBackend")
        request.session["mostrar_splash"] = True  # v1.0+: pantalla de carga en la primera página
        audit.record("user", form.user.pk, "INGRESO_WEB", form.user)
        nxt = request.POST.get("next") or request.GET.get("next")
        if form.user.must_change_password:
            return redirect("web:cambiar_contrasena")
        if nxt and url_has_allowed_host_and_scheme(nxt, allowed_hosts={request.get_host()},
                                                   require_https=request.is_secure()):
            return redirect(nxt)
        return redirect("web:dashboard")
    return render(request, "web/login.html", {"form": form, "next": request.GET.get("next", "")})


@require_POST
def salir(request):
    logout(request)
    return redirect("web:login")


@require_http_methods(["GET", "POST"])
def cambiar_contrasena(request):
    if not request.user.is_authenticated:
        return redirect("web:login")
    form = PasswordChangeForm(request.user, request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        user.must_change_password = False
        user.save(update_fields=["must_change_password"])
        update_session_auth_hash(request, user)
        audit.record("user", user.pk, "CONTRASENA_CAMBIADA_WEB", user)
        messages.success(request, M.CONTRASENA_CAMBIADA)
        return redirect("web:dashboard")
    if request.user.must_change_password:
        messages.warning(request, M.CONTRASENA_OBLIGATORIA)
    return render(request, "web/cambiar_contrasena.html", {"form": form})


@require_safe  # GET y HEAD (curl -I, monitores y vistas previas de enlaces usan HEAD)
def soporte(request):
    """v1.6.3 (ADR-W-015): enlace público y estable /soporte/ → portal de soporte (SOPORTE_URL).
    La app móvil (0.6.2) abre esta ruta en vez de la URL de Jira, para que cambiar de portal no exija otro APK.
    El destino sale de la configuración del servidor (nunca de la petición): no es una redirección abierta."""
    if not settings.SOPORTE_URL:
        raise Http404
    return redirect(settings.SOPORTE_URL)


# ------------------------------------------------------------------ panel
@web_view("dashboard.ver")
def dashboard(request):
    desde, hasta = queries.default_range(30)
    f = FiltroCasosForm(request.GET or None, initial={"desde": desde, "hasta": hasta})
    if f.is_valid():
        desde = f.cleaned_data.get("desde") or desde
        hasta = f.cleaned_data.get("hasta") or hasta
    k = cache.get_or_set(f"panel:{desde}:{hasta}", lambda: queries.dashboard(desde, hasta),
                         settings.WEB["DASHBOARD_CACHE_SECONDS"])  # KPIs con hasta 60 s de antigüedad
    eventos = queries.actividad(can(request.user, "usuarios.gestionar"), limite=8)
    return render(request, "web/dashboard.html", {
        "k": k, "filtro": f, "eventos": eventos, "desde_iso": desde.isoformat(), "hasta_iso": hasta.isoformat(),
        "sin_modelo": not ModelConfig.objects.filter(active=True).exists(), "aviso_sin_modelo": M.SIN_MODELO_IA})


@web_view("dashboard.ver")
@require_GET
def actividad(request):
    """v1.0+: sondeo de actividad (patrón P-2: el fragmento se reemplaza a sí mismo con el último id visto)."""
    try:  # sin «desde» (primer sondeo de la página) solo se marca el punto de partida
        desde = int(request.GET["desde"]) if "desde" in request.GET else None
    except ValueError:
        desde = None
    puede_cuentas = can(request.user, "usuarios.gestionar")
    ultimo = AuditEvent.objects.order_by("-pk").values_list("pk", flat=True).first() or 0
    eventos = []
    if desde is not None:
        eventos = [e for e in queries.actividad(puede_cuentas, limite=10) if e["id"] > desde]
        eventos.reverse()
    desde = desde or 0
    pendientes = Case.objects.filter(status__in=DECIDIBLES, capture__trashed_at__isnull=True).count()
    return render(request, "web/partials/actividad_poll.html",
                  {"eventos": eventos, "ultimo": max(ultimo, desde), "pendientes": pendientes})


# ------------------------------------------------------------------ bandeja y casos
@web_view("bandeja.ver")
def bandeja(request):
    data = request.GET.copy()
    if "estado" not in data:
        data["estado"] = FiltroCasosForm.POR_REVISAR  # por defecto: lo que falta revisar (v1.3: + confirmados por IA)
    f = FiltroCasosForm(data)
    filtros = f.cleaned_data if f.is_valid() else {"estado": FiltroCasosForm.POR_REVISAR}
    if filtros.get("estado") == FiltroCasosForm.DESCARTADAS_IA:  # v1.3.2: las descartadas no son casos
        params = {k: v for k, v in request.GET.items() if k in ("lote", "desde", "hasta") and v}
        url = reverse("web:descartadas_ia") + (f"?{urlencode(params)}" if params else "")
        return _go(request, url)
    page = Paginator(queries.bandeja(filtros), settings.WEB["BANDEJA_PAGE_SIZE"]).get_page(request.GET.get("pagina"))
    for case in page.object_list:
        case.thumb_url = signed_image_url(case.capture, "miniatura")
    ctx = {"page": page, "filtro": f, "lotes": FieldLot.objects.filter(active=True),
           "aviso_ia": M.IA_AVISO, "ayuda": M.BANDEJA_AYUDA}
    template = "web/partials/bandeja_tabla.html" if request.htmx else "web/bandeja.html"
    return render(request, template, ctx)


@web_view("bandeja.ver")
def descartadas_ia(request):
    """v1.3.2: fotos descartadas por la IA (indicio débil o sin indicios), sin caso. Desde aquí el especialista abre la
    foto y, si ve una plaga que la IA no marcó, la rescata con «Abrir caso para revisión»."""
    f = FiltroDescartadasForm(request.GET or None)
    filtros = f.cleaned_data if f.is_valid() else {}
    page = Paginator(queries.descartadas_ia(filtros), settings.WEB["BANDEJA_PAGE_SIZE"]).get_page(
        request.GET.get("pagina"))
    for t in page.object_list:
        t.thumb_url = signed_image_url(t.capture, "miniatura")
    return render(request, "web/descartadas_ia.html", {
        "page": page, "filtro": f, "lotes": FieldLot.objects.filter(active=True), "ayuda": M.DESCARTADAS_AYUDA})


@web_view("bandeja.ver")
@require_GET
def descartadas_resumen(request):
    """v1.3.2: franja «Descartadas por la IA» de la bandeja. Se carga aparte con HTMX (la bandeja sigue en 6 consultas)
    y respeta los filtros de lote y fechas de la bandeja."""
    params = {k: v for k, v in request.GET.items() if k in ("lote", "desde", "hasta") and v}
    f = FiltroDescartadasForm(params)  # solo lote y fechas: el estado y el orden de la bandeja no aplican aquí
    qs = queries.descartadas_ia(f.cleaned_data if f.is_valid() else {})
    total = qs.count()
    ultimas = list(qs[:8]) if total else []
    for t in ultimas:
        t.thumb_url = signed_image_url(t.capture, "miniatura")
    return render(request, "web/partials/descartadas_resumen.html", {
        "total": total, "ultimas": ultimas, "params": urlencode(params)})


def _case_context(request, case_id, form=None, correction_form=None):
    case, detections, reviews, notifications, sibling = queries.case_detail(case_id)
    current = next((r for r in reviews if r.is_current), None)
    width = (case.ai_task.image_width if case.ai_task_id and case.ai_task.image_width else case.capture.width)
    height = (case.ai_task.image_height if case.ai_task_id and case.ai_task.image_height else case.capture.height)
    return {
        "case": case, "detections": detections, "reviews": reviews, "current": current,
        "notifications": notifications, "sibling": sibling,
        "img_revision": signed_image_url(case.capture, "revision"),
        "img_original": signed_image_url(case.capture, "original"),
        "sibling_thumb": signed_image_url(sibling, "miniatura") if sibling else None,
        "vb_w": width, "vb_h": height, "label_size": max(12, round(max(width, height) / 45)),
        "form": form or DecisionForm(case=case),
        "correction_form": correction_form or CorrectionForm(case=case, initial={
            "expected_review_id": current.pk if current else None,
            "decision": current.decision if current else None,
            "observation": current.observation if current else "",
            "confirmed_class": current.confirmed_class if current else ""}),
        "aviso_ia": M.IA_AVISO,
        "por_decidir": case.status in DECIDIBLES,  # v1.3: «Confirmado por IA» también se decide
    }


def _ver_papelera(request, capture):
    """v1.5: una foto en la papelera solo la ve el administrador (para restaurarla); para los demás no existe."""
    if capture.trashed_at is not None and not can(request.user, "papelera.gestionar"):
        raise Http404


@web_view("caso.ver")
def caso(request, pk):
    c = get_object_or_404(Case.objects.select_related("capture"), pk=pk)
    _ver_papelera(request, c.capture)
    ctx = _case_context(request, pk)
    ctx["papelera_vence"] = papelera.vence(c.capture) if c.capture.trashed_at else None
    return render(request, "web/caso.html", ctx)


@web_view("caso.decidir")
@require_POST
def caso_decidir(request, pk):
    case = get_object_or_404(Case.objects.select_related("ai_task__model_config"), pk=pk)
    form = DecisionForm(request.POST, case=case)
    status = 200
    if form.is_valid():
        d = form.cleaned_data
        try:
            review = revision.decide_case(case.pk, request.user, d["decision"], d["observation"],
                                          d["confirmed_class"], d["rejected_detection_ids"])
        except revision.CaseAlreadyDecided as exc:
            c = exc.case
            messages.warning(request, M.CASO_YA_DECIDIDO.format(
                quien=c.decided_by.full_name, cuando=timezone.localtime(c.decided_at).strftime("%d/%m/%Y %H:%M")))
            status = 409
        except ValidationError as exc:
            _merge_errors(form, exc)
            status = 422
        else:
            messages.success(request, M.CASO_DECIDIDO.format(decision=review.get_decision_display()))
            n = review.notifications.count()
            if review.decision in CON_AVISO and n:
                messages.info(request, M.AVISO_ENCOLADO.format(n=n))
            elif review.decision in CON_AVISO and not review.case.notifications.exists():
                messages.info(request, M.AVISO_SIN_DESTINATARIOS)
            if request.POST.get("siguiente"):
                nxt = queries.next_pending_case_id(case)
                if nxt:
                    return _go(request, reverse("web:caso", args=[nxt]))
                return _go(request, reverse("web:bandeja"))
            return _go(request, reverse("web:caso", args=[case.pk]))
    else:
        status = 422
    ctx = _case_context(request, case.pk, form=form if status == 422 else None)
    template = "web/partials/panel_decision.html" if request.htmx else "web/caso.html"
    return render(request, template, ctx, status=status)


@web_view("caso.corregir")
@require_POST
def caso_corregir(request, pk):
    case = get_object_or_404(Case.objects.select_related("ai_task__model_config"), pk=pk)
    form = CorrectionForm(request.POST, case=case)
    status = 422
    if form.is_valid():
        d = form.cleaned_data
        try:
            revision.correct_decision(case.pk, request.user, d["decision"], d["observation"], d["correction_reason"],
                                      d["expected_review_id"], d["confirmed_class"], d["rejected_detection_ids"])
        except revision.StaleReview:
            messages.warning(request, M.DECISION_CAMBIO)
            status = 409
        except ValidationError as exc:
            _merge_errors(form, exc)
        else:
            messages.success(request, M.CASO_CORREGIDO)
            return _go(request, reverse("web:caso", args=[case.pk]))
    ctx = _case_context(request, case.pk, correction_form=form if status == 422 else None)
    template = "web/partials/panel_decision.html" if request.htmx else "web/caso.html"
    return render(request, template, ctx, status=status)


def _merge_errors(form, exc):
    if hasattr(exc, "error_dict"):
        for field, errs in exc.error_dict.items():
            form.add_error(field if field in form.fields else None, errs)
    else:
        form.add_error(None, exc.messages)


def _go(request, url):
    from django_htmx.http import HttpResponseClientRedirect

    return HttpResponseClientRedirect(url) if request.htmx else redirect(url)


@web_view("caso.ver")
def captura(request, pk):
    capture = get_object_or_404(Capture.objects.select_related(
        "sequence", "monitoring_pass__lot", "monitoring_pass__row", "quality", "device", "camera_user", "trashed_by"),
        pk=pk)
    _ver_papelera(request, capture)
    tasks = list(capture.ai_tasks.select_related("model_config").prefetch_related("detections"))
    for t in tasks:  # v1.3.2: por qué la descartó la IA (confianza máxima frente al umbral de revisión)
        t.conf_max = max((d.confidence for d in t.detections.all()), default=None)
    case = Case.objects.filter(capture=capture).first() or revision.sequence_case(capture.sequence_id)
    return render(request, "web/captura.html", {
        "capture": capture, "tasks": tasks, "case": case,
        "img_revision": signed_image_url(capture, "revision"),
        "papelera_vence": papelera.vence(capture) if capture.trashed_at else None,
        "puede_abrir": can(request.user, "caso.abrir_manual") and case is None and capture.trashed_at is None
        and any(t.status in (AiStatus.SIN_INDICIOS_IA, AiStatus.DESCARTADO_POR_IA, AiStatus.ERROR_DE_ANALISIS)
                for t in tasks)})


@web_view("caso.abrir_manual")
@require_POST
def captura_abrir_caso(request, pk):
    try:
        case, created = revision.open_manual_case(pk, request.user)
    except ValidationError as exc:
        messages.error(request, " ".join(exc.messages))
        return redirect("web:captura", pk=pk)
    if created:
        messages.success(request, M.CASO_MANUAL_ABIERTO)
    return redirect("web:caso", pk=case.pk)


# ------------------------------------------------------------------ mapa y plano
@web_view("mapa.ver")
def mapa(request):
    desde, _ = queries.default_range(30)  # por defecto, últimos 30 días: el GeoJSON completo pesa (RNF-W01)
    filtro = FiltroCasosForm(request.GET or None, initial={"desde": desde})
    return render(request, "web/mapa.html", {"filtro": filtro, "lotes": FieldLot.objects.filter(active=True),
                                             "puede_editar": can(request.user, "catalogos.gestionar")})


@web_view("mapa.ver")
@require_GET
@gzip_page
def mapa_capas(request):
    """v1.3 (ADR-W-007): contornos de lotes, hileras y puntos con nombre para el mapa satelital."""
    return JsonResponse(queries.map_layers())


def _json_body(request):
    import json

    try:
        data = json.loads(request.body or b"{}")
    except ValueError:
        return None
    return data if isinstance(data, dict) else None


@web_view("catalogos.gestionar")
@require_POST
def mapa_editar(request):
    """v1.3 (ADR-W-007): ediciones del mapa satelital (administrador y supervisor). Cuerpo JSON con «accion»:
    contorno (lote + geometry o null), hilera (hilera + inicio/fin [lat, lon]), punto_crear, punto_editar,
    punto_eliminar. Responde las capas actualizadas o los errores (422). CSRF por cabecera X-CSRFToken."""
    d = _json_body(request)
    if d is None:
        return JsonResponse({"ok": False, "error": "Cuerpo JSON inválido."}, status=400)
    accion = d.get("accion")
    try:
        if accion == "contorno":
            catalogo.fijar_contorno_lote(request.user, str(d.get("lote", "")), d.get("geometry"))
            texto = "Contorno del lote guardado." if d.get("geometry") else "Contorno del lote borrado."
        elif accion == "hilera":
            catalogo.fijar_extremos_hilera(request.user, str(d.get("hilera", "")), d.get("inicio"), d.get("fin"))
            texto = "Inicio y fin de la hilera guardados."
        elif accion == "punto_crear":
            catalogo.crear_punto(request.user, d.get("name", ""), d.get("kind", ""), d.get("lat"), d.get("lon"),
                                 d.get("description", ""))
            texto = "Punto agregado."
        elif accion == "punto_editar":
            catalogo.editar_punto(request.user, int(d.get("id") or 0), d.get("name", ""), d.get("kind", ""),
                                  d.get("lat"), d.get("lon"), d.get("description", ""))
            texto = "Punto guardado."
        elif accion == "punto_eliminar":
            catalogo.eliminar_punto(request.user, int(d.get("id") or 0))
            texto = "Punto eliminado."
        else:
            return JsonResponse({"ok": False, "error": "Acción desconocida."}, status=400)
    except ValidationError as exc:
        return JsonResponse({"ok": False, "error": " ".join(exc.messages)}, status=422)
    except (TypeError, ValueError):
        return JsonResponse({"ok": False, "error": "Datos inválidos."}, status=422)
    return JsonResponse({"ok": True, "texto": texto, "capas": queries.map_layers()})


@web_view("mapa.ver")
@require_GET
@gzip_page  # JSON sin secretos: comprimirlo no expone tokens (a diferencia de páginas con CSRF)
def mapa_datos(request):
    f = FiltroCasosForm(request.GET)
    return JsonResponse(queries.map_geojson(f.cleaned_data if f.is_valid() else {}))


@web_view("mapa.ver")
def plano(request):
    lotes = FieldLot.objects.filter(active=True)
    lot = get_object_or_404(FieldLot, pk=request.GET.get("lote")) if request.GET.get("lote") else lotes.first()
    f = FiltroCasosForm(request.GET or None)
    data = queries.plano(lot, f.cleaned_data if f.is_valid() else {}) if lot else None
    return render(request, "web/plano.html", {"p": data, "lotes": lotes, "filtro": f})


# ------------------------------------------------------------------ sesiones
@web_view("sesiones.ver")
def sesiones(request):
    qs = (MonitoringSession.objects.select_related("operator", "controller_device")
          .annotate(n_pasadas=Count("passes", distinct=True),
                    n_capturas=Count("captures", filter=Q(captures__trashed_at__isnull=True), distinct=True))
          .order_by("-started_at"))
    page = Paginator(qs, 25).get_page(request.GET.get("pagina"))
    return render(request, "web/sesiones.html", {"page": page})


@web_view("sesiones.ver")
def sesion(request, pk):
    s = get_object_or_404(MonitoringSession.objects.select_related("operator", "controller_device"), pk=pk)
    passes = s.passes.select_related("lot", "row").order_by("started_at")
    visibles = s.captures.filter(trashed_at__isnull=True)  # v1.5: sin las fotos de la papelera
    captures = (visibles.select_related("monitoring_pass__row", "quality").order_by("captured_at")
                .annotate(n_cases=Count("case")))
    quality = dict(visibles.values_list("quality_status").annotate(n=Count("pk")))
    captures = list(captures[:500])
    for c in captures:  # v1.0+: galería de miniaturas (URLs firmadas al renderizar, W-10)
        c.thumb_url = signed_image_url(c, "miniatura")
    return render(request, "web/sesion.html", {
        "s": s, "passes": passes, "cameras": s.cameras.select_related("user", "device"), "incidents": s.incidents.all(),
        "captures": captures, "quality": quality, "total_fotos": sum(quality.values()),
        "en_papelera": s.captures.filter(trashed_at__isnull=False).count() if can(request.user, "papelera.gestionar")
        else 0})


# ------------------------------------------------------------------ reportes
@web_view("reportes.exportar")
def reportes(request):
    return render(request, "web/reportes.html", {"filtro": FiltroCasosForm(request.GET or None),
                                                 "lotes": FieldLot.objects.filter(active=True)})


class _Echo:
    def write(self, value):
        return value


def _csv_safe(value):
    """Evita inyección de fórmulas al abrir el CSV en Excel (celdas que empiezan con = + - @)."""
    text = "" if value is None else str(value)
    return "'" + text if text[:1] in ("=", "+", "-", "@", "\t", "\r") else text


@web_view("reportes.exportar")
@require_GET
def exportar_casos(request):
    f = FiltroCasosForm(request.GET)
    qs = queries.filter_cases(queries.bandeja({}), f.cleaned_data if f.is_valid() else {})
    qs = qs.select_related("ai_task").order_by("captured_at")[: settings.WEB["EXPORT_MAX_ROWS"]]
    header = ["caso", "estado", "origen", "lote", "hilera", "lateral", "segmento", "marcador", "lat", "lon",
              "fuente_ubicacion", "capturada", "abierto", "decidido", "decidido_por", "cajas", "confianza_max",
              "modelo", "estado_aviso", "captura"]

    def rows():
        yield header
        for c in qs:
            yield [c.pk, c.status, c.origin, c.lot.code, c.row.number, c.lateral_code,
                   c.segment.code if c.segment_id else "", c.marker.code if c.marker_id else "", c.lat, c.lon,
                   c.location_source, timezone.localtime(c.captured_at).isoformat(),
                   timezone.localtime(c.opened_at).isoformat(),
                   timezone.localtime(c.decided_at).isoformat() if c.decided_at else "",
                   c.decided_by.full_name if c.decided_by_id else "", c.detections_count,
                   f"{c.max_confidence:.3f}" if c.max_confidence is not None else "",
                   c.ai_task.model_version if c.ai_task_id else "", c.notification_status, c.capture_id]

    writer = csv.writer(_Echo())

    def stream():
        yield "﻿"  # BOM: Excel abre el archivo como UTF-8 (tildes y ñ)
        for row in rows():
            yield writer.writerow([_csv_safe(v) for v in row])

    response = StreamingHttpResponse(stream(), content_type="text/csv; charset=utf-8")
    name = f"casos_{timezone.localdate():%Y%m%d}.csv"
    response["Content-Disposition"] = f'attachment; filename="{name}"'
    audit.record("export", name, "EXPORTACION_CASOS", request.user, None, dict(request.GET.items()))
    return response


# ------------------------------------------------------------------ notificaciones
@web_view("notificaciones.ver")
def notificaciones(request):
    qs = Notification.objects.select_related("case__lot", "case__row").order_by("-created_at")
    estado = request.GET.get("estado")
    if estado:
        qs = qs.filter(status=estado)
    return render(request, "web/notificaciones.html", {"page": Paginator(qs, 50).get_page(request.GET.get("pagina")),
                                                       "estado": estado})


@web_view("destinatarios.gestionar")
@require_http_methods(["GET", "POST"])
def destinatarios(request, pk=None):
    instance = get_object_or_404(NotificationRecipient, pk=pk) if pk else None
    form = RecipientForm(request.POST or None, instance=instance)
    if request.method == "POST" and form.is_valid():
        before = None if instance is None else {"active": instance.active, "phone": instance.phone_e164,
                                                 "telegram": instance.telegram_chat_id}
        r = form.save(commit=False)
        if form.cleaned_data["opt_in"] and r.opt_in_at is None:
            r.opt_in_at = timezone.now()
        if not form.cleaned_data["opt_in"]:
            r.opt_in_at = None
        r.save()
        form.save_m2m()
        audit.record("notification_recipient", r.pk, "DESTINATARIO_GUARDADO", request.user, before,
                     {"active": r.active, "phone": r.phone_e164, "telegram": r.telegram_chat_id,
                      "optIn": r.opt_in_at is not None})
        messages.success(request, M.DESTINATARIO_GUARDADO)
        # v1.6: avisar en el momento si con lo guardado la persona igual no recibirá nada.
        if not r.active:
            messages.warning(request, M.DESTINATARIO_INACTIVO.format(nombre=r.full_name))
        elif r.opt_in_at is None:
            messages.warning(request, M.DESTINATARIO_SIN_CONSENTIMIENTO.format(nombre=r.full_name))
        return redirect("web:destinatarios")
    lista = list(NotificationRecipient.objects.prefetch_related("lots").select_related("user"))
    listos = sum(1 for r in lista if r.active and r.opt_in_at and r.telegram_chat_id)
    try:
        from notificaciones.telegram import usuario_del_bot

        bot = usuario_del_bot()
    except Exception:  # noqa: BLE001 — sin bot o sin red la página igual funciona; el enlace no se muestra
        bot = ""
    return render(request, "web/destinatarios.html", {
        "form": form, "lista": lista, "editando": instance, "listos": listos, "bot": bot,
        "bot_url": f"https://t.me/{bot}" if bot else "",
        "pasos": ayudas.AYUDAS["destinatarios"], "simulado": not settings.TELEGRAM_BOT_TOKEN})


@web_view("destinatarios.gestionar")
@require_GET
def destinatario_chats(request):
    """v1.6 (ADR-W-013): chats que escribieron al bot en las últimas 24 h, para no tener que entrar al servidor."""
    from notificaciones.telegram import TelegramError, chats_recientes, explicar_error

    error, chats = "", []
    try:
        chats = chats_recientes()
    except TelegramError as exc:
        error = explicar_error(exc)
    registrados = dict(NotificationRecipient.objects.values_list("telegram_chat_id", "full_name"))
    for c in chats:
        c["registrado"] = registrados.get(c["id"], "")
    return render(request, "web/partials/telegram_chats.html", {"chats": chats, "error": error,
                                                                 "simulado": not settings.TELEGRAM_BOT_TOKEN})


@web_view("destinatarios.gestionar")
@require_POST
def destinatario_prueba(request, pk):
    """v1.6 (ADR-W-013): mensaje de prueba a un destinatario, para confirmar el chat sin esperar un caso."""
    from notificaciones.telegram import Mensaje, TelegramError, explicar_error, get_client

    r = get_object_or_404(NotificationRecipient, pk=pk)
    if not r.telegram_chat_id:
        messages.error(request, M.DESTINATARIO_SIN_CHAT.format(nombre=r.full_name))
        return redirect("web:destinatarios")
    texto = ("✅ <b>Prueba de la plataforma Riachuelo</b>\nEste chat recibirá los avisos de casos confirmados por la IA "
             "o por el especialista.")
    link = settings.PUBLIC_BASE_URL.rstrip("/")
    botones = [("Abrir la plataforma", link)] if link.startswith("https://") else []
    try:
        get_client().send(Mensaje(chat_id=r.telegram_chat_id, texto=texto, botones=botones))
    except TelegramError as exc:
        audit.record("notification_recipient", r.pk, "DESTINATARIO_PRUEBA", request.user, None,
                     {"ok": False, "error": str(exc)[:200]})
        messages.error(request, M.DESTINATARIO_PRUEBA_ERROR.format(nombre=r.full_name, motivo=explicar_error(exc)))
        return redirect("web:destinatarios")
    audit.record("notification_recipient", r.pk, "DESTINATARIO_PRUEBA", request.user, None, {"ok": True})
    simulado = not settings.TELEGRAM_BOT_TOKEN
    messages.success(request, (M.DESTINATARIO_PRUEBA_SIMULADA if simulado else M.DESTINATARIO_PRUEBA_OK)
                     .format(nombre=r.full_name))
    return redirect("web:destinatarios")


# ------------------------------------------------------------------ administración
def _contexto_usuarios(form_nueva=None):
    pendientes = User.objects.filter(status=AccountStatus.PENDIENTE_APROBACION).order_by("created_at")
    todos = User.objects.prefetch_related("user_roles").order_by("full_name")
    solicitudes = PasswordResetRequest.objects.filter(status=PasswordResetRequest.Status.PENDIENTE)
    return {"pendientes": pendientes, "todos": todos, "solicitudes": solicitudes, "roles_choices": ROLES_WEB, "form_nueva": form_nueva or NuevaCuentaForm()}


@web_view("usuarios.gestionar")
def usuarios(request):
    return render(request, "web/usuarios.html", _contexto_usuarios())


@web_view("usuarios.gestionar")
@require_POST
def usuario_nuevo(request):
    """v1.1 (ADR-W-005): «Nueva cuenta». Con errores vuelve a la misma página con el formulario y sus mensajes."""
    form = NuevaCuentaForm(request.POST)
    if form.is_valid():
        try:
            nuevo, clave = cuentas.create_account(request.user, **form.datos())
        except ValidationError as exc:
            form.add_error(None, exc)  # errores por campo (correo repetido, roles…) del servicio
        else:
            donde = M.CUENTA_CREADA_APP if nuevo.roles == {Role.OPERADOR_CAMPO} else M.CUENTA_CREADA_WEB.format(
                url=request.build_absolute_uri(reverse("web:login")))
            messages.warning(request, M.CUENTA_CREADA.format(nombre=nuevo.full_name, correo=nuevo.email, clave=clave,
                                                             donde=donde), extra_tags="persistente")
            return redirect("web:usuarios")
    return render(request, "web/usuarios.html", _contexto_usuarios(form))


@web_view("usuarios.gestionar")
def usuario_editar(request, pk):
    """v1.3 (ADR-W-007): solo el ADMINISTRADOR corrige nombre, correo (usuario de ingreso), celular y código, y puede
    asignar una contraseña concreta. Dos formularios en la misma página, distinguidos por el botón enviado."""
    cuenta = get_object_or_404(User.objects.prefetch_related("user_roles"), pk=pk)
    datos = EditarCuentaForm(initial={"full_name": cuenta.full_name, "email": cuenta.email, "phone": cuenta.phone,
                                      "employee_code": cuenta.employee_code})
    clave = AsignarContrasenaForm()
    if request.method == "POST":
        if "guardar_datos" in request.POST:
            datos = EditarCuentaForm(request.POST)
            if datos.is_valid():
                try:
                    cuenta, cambio = cuentas.update_account(pk, request.user, **datos.cleaned_data)
                except ValidationError as exc:
                    datos.add_error(None, exc)
                else:
                    messages.success(request, M.CUENTA_EDITADA.format(nombre=cuenta.full_name) if cambio
                                     else M.CUENTA_SIN_CAMBIOS)
                    return redirect("web:usuario_editar", pk=pk)
        elif "asignar_clave" in request.POST:
            clave = AsignarContrasenaForm(request.POST)
            if clave.is_valid():
                try:
                    cuentas.set_password_by_admin(pk, request.user, clave.cleaned_data["password1"],
                                                  clave.cleaned_data["must_change"])
                except ValidationError as exc:
                    for msg in exc.messages:
                        clave.add_error("password1", msg)
                else:
                    extra = "; al ingresar deberá cambiarla" if clave.cleaned_data["must_change"] else ""
                    messages.success(request, M.CONTRASENA_ASIGNADA.format(nombre=cuenta.full_name, extra=extra))
                    return redirect("web:usuario_editar", pk=pk)
        else:
            return HttpResponse(status=400)
    return render(request, "web/usuario_editar.html", {"cuenta": cuenta, "datos": datos, "clave": clave,
                                                         "es_yo": cuenta.pk == request.user.pk})


@web_view("usuarios.gestionar")
@require_POST
def usuario_accion(request, pk, accion):
    try:
        if accion == "aprobar":
            # v1.6.1 (ADR-W-014): las solicitudes llegan desde la app; se aprueban como «Operador de campo» sin elegir
            # rol (los roles de la web son para cuentas creadas con «Nueva cuenta»). Lo enviado en «roles» se ignora.
            cuentas.approve_user(pk, request.user, [Role.OPERADOR_CAMPO])
            messages.success(request, M.CUENTA_APROBADA_APP)
        elif accion == "roles":
            cuenta = get_object_or_404(User, pk=pk)
            if Role.OPERADOR_CAMPO in cuenta.roles:
                raise ValidationError(M.ROLES_CUENTA_APP)
            if Role.OPERADOR_CAMPO in request.POST.getlist("roles"):
                raise ValidationError(M.ROLES_SOLO_WEB)
            form = RolesWebForm(request.POST)
            if not form.is_valid():
                raise ValidationError("Elige al menos un rol de la web.")
            cuentas.set_roles(pk, request.user, form.cleaned_data["roles"])
            messages.success(request, M.CUENTA_ACTUALIZADA)
        elif accion in ("rechazar", "bloquear", "desbloquear"):
            nuevo = {"rechazar": AccountStatus.RECHAZADO, "bloquear": AccountStatus.BLOQUEADO,
                     "desbloquear": AccountStatus.ACTIVO}[accion]
            cuentas.change_status(pk, request.user, nuevo)
            messages.success(request, M.CUENTA_ACTUALIZADA)
        elif accion == "contrasena-temporal":
            user = get_object_or_404(User, pk=pk)
            clave = cuentas.set_temporary_password(pk, request.user)
            messages.warning(request, M.CONTRASENA_TEMPORAL.format(nombre=user.full_name, clave=clave),
                             extra_tags="persistente")
        else:
            return HttpResponse(status=404)
    except ValidationError as exc:
        messages.error(request, " ".join(exc.messages))
    return redirect("web:usuarios")


# ------------------------------------------------------------------ v1.2 (ADR-W-006): catálogos del fundo
def _aplicar(form, fn):
    """Valida el formulario y llama al servicio. Los errores del servicio vuelven al formulario (por campo si se
    puede). Devuelve el resultado del servicio, o None si hubo errores."""
    if not form.is_valid():
        return None
    try:
        resultado = fn(form.cleaned_data)
    except ValidationError as exc:
        if hasattr(exc, "error_dict") and set(exc.error_dict) <= set(form.fields):
            form.add_error(None, exc)
        else:
            for mensaje in exc.messages:
                form.add_error(None, mensaje)
        return None
    return True if resultado is None else resultado


def _error_de(exc):
    return " ".join(exc.messages)


def _aviso_sesiones(request, n):
    if n:
        messages.warning(request, M.CATALOGO_SESION_EN_CURSO.format(n=n))


def _volver(request, nombre, pk=None):
    url = reverse(nombre, args=[pk] if pk else [])
    if request.GET.get("inactivos") == "1" or request.POST.get("inactivos") == "1":
        url += "?inactivos=1"
    return redirect(url)


@web_view("catalogos.gestionar")
@require_http_methods(["GET", "POST"])
def catalogos(request):
    inactivos = request.GET.get("inactivos") == "1"
    form = LoteForm(request.POST or None)
    if request.method == "POST":
        lot = _aplicar(form, lambda d: catalogo.crear_lote(request.user, d["code"], d["name"]))
        if lot:
            messages.success(request, M.CATALOGO_LOTE_CREADO.format(lote=lot.code))
            return redirect("web:catalogo_lote", lot.pk)
    return render(request, "web/catalogos.html", {"lotes": queries.catalogo_lotes(inactivos), "form": form,
                                                  "inactivos": inactivos,
                                                  "segmentos_por_hilera": catalogo.segmentos_por_hilera()})


@web_view("catalogos.gestionar")
@require_http_methods(["GET", "POST"])
def catalogo_lote(request, pk):
    lot = get_object_or_404(FieldLot, pk=pk)
    inactivos = request.GET.get("inactivos") == "1"
    ultima = lot.rows.order_by("-number").first()
    f_lote = LoteForm(initial={"code": lot.code, "name": lot.name})
    f_hileras = HilerasForm(initial={"desde": (ultima.number + 1) if ultima else 1,
                                     "plantas": ultima.plant_count if ultima else None,
                                     "largo_m": ultima.length_m if ultima else None, "division": "estandar"})
    if request.method == "POST":
        accion = request.POST.get("accion")
        if accion == "editar":
            f_lote = LoteForm(request.POST)
            if _aplicar(f_lote, lambda d: catalogo.editar_lote(request.user, lot.pk, d["code"], d["name"])):
                messages.success(request, M.CATALOGO_GUARDADO)
                return _volver(request, "web:catalogo_lote", lot.pk)
        elif accion == "hileras":
            f_hileras = HilerasForm(request.POST)
            res = _aplicar(f_hileras, lambda d: catalogo.crear_hileras(
                request.user, lot.pk, d["desde"], d["hasta"], d["plantas"], largo_m=d["largo_m"],
                division=d["division"]))
            if res:
                creadas, saltadas = res
                messages.success(request, M.CATALOGO_HILERAS_CREADAS.format(n=len(creadas)))
                if saltadas:
                    messages.info(request, M.CATALOGO_HILERAS_SALTADAS.format(
                        numeros=", ".join(str(x) for x in saltadas)))
                return _volver(request, "web:catalogo_lote", lot.pk)
        elif accion == "completar":
            n = catalogo.completar_hileras_sin_segmento(request.user, lot.pk)
            messages.success(request, M.CATALOGO_COMPLETADAS.format(n=n))
            return _volver(request, "web:catalogo_lote", lot.pk)
        elif accion == "estandarizar":  # v1.4 (ADR-W-010)
            try:
                cambiadas = catalogo.estandarizar_lote(request.user, lot.pk)
                messages.success(request, M.CATALOGO_ESTANDARIZADAS.format(
                    n=len(cambiadas), segmentos=catalogo.segmentos_por_hilera()))
                if cambiadas:
                    _aviso_sesiones(request, catalogo.sesiones_en_curso(
                        FieldRow.objects.filter(lot=lot, number__in=cambiadas)))
            except ValidationError as exc:
                messages.error(request, _error_de(exc))
            return _volver(request, "web:catalogo_lote", lot.pk)
        elif accion in ("desactivar", "reactivar"):
            tipo, obj_id = request.POST.get("tipo"), request.POST.get("id", "")
            valido = (tipo == "lote" and obj_id == lot.pk) or (
                tipo == "hilera" and FieldRow.objects.filter(pk=obj_id, lot=lot).exists())
            if not valido:
                return HttpResponse(status=404)
            try:
                if accion == "desactivar":
                    _aviso_sesiones(request, catalogo.desactivar(request.user, tipo, obj_id))
                    messages.success(request, M.CATALOGO_DESACTIVADO)
                else:
                    catalogo.reactivar(request.user, tipo, obj_id)
                    messages.success(request, M.CATALOGO_REACTIVADO)
            except ValidationError as exc:
                messages.error(request, _error_de(exc))
            return _volver(request, "web:catalogo_lote", lot.pk)
        else:
            return HttpResponse(status=404)
        lot.refresh_from_db()
    return render(request, "web/catalogo_lote.html", {"lot": lot, "inactivos": inactivos, "f_lote": f_lote,
                                                      "f_hileras": f_hileras, **queries.catalogo_lote(lot, inactivos),
                                                      "distancia_plantas": settings.DISTANCIA_ENTRE_PLANTAS_M})


@web_view("catalogos.gestionar")
@require_http_methods(["GET", "POST"])
def catalogo_hilera(request, pk):
    row = get_object_or_404(FieldRow.objects.select_related("lot"), pk=pk)
    datos = queries.catalogo_hilera(row)
    f_hilera = HileraForm(initial={"plant_count": row.plant_count, "length_m": row.length_m})
    f_segmento = SegmentoForm(initial={"start_plant": 1, "end_plant": row.plant_count})
    f_dividir = DividirForm(initial={"modo": DividirForm.PARTES, "con_marcadores": True,
                                     "valor": min(catalogo.segmentos_por_hilera(), row.plant_count)})
    f_marcador = MarcadorForm(segmentos=datos["activos"], initial={"position": "INTERMEDIO"})
    if request.method == "POST":
        accion, obj_id = request.POST.get("accion"), request.POST.get("id", "")
        hecho = None
        if accion == "editar":
            f_hilera = HileraForm(request.POST)
            hecho = _aplicar(f_hilera, lambda d: catalogo.editar_hilera(request.user, row.pk, d["plant_count"],
                                                                        d["length_m"]))
        elif accion == "segmento_nuevo":
            f_segmento = SegmentoForm(request.POST)
            hecho = _aplicar(f_segmento, lambda d: catalogo.crear_segmento(
                request.user, row.pk, d["code"], d["start_plant"], d["end_plant"], d["is_pilot"]))
        elif accion == "dividir":
            f_dividir = DividirForm(request.POST)
            hecho = _aplicar(f_dividir, lambda d: catalogo.dividir_hilera(
                request.user, row.pk, partes=d["valor"] if d["modo"] == DividirForm.PARTES else None,
                cada=d["valor"] if d["modo"] == DividirForm.CADA else None, con_marcadores=d["con_marcadores"]))
            if hecho:
                _aviso_sesiones(request, catalogo.sesiones_en_curso(FieldRow.objects.filter(pk=row.pk)))
        elif accion == "marcador_nuevo":
            f_marcador = MarcadorForm(request.POST, segmentos=datos["activos"])
            hecho = _aplicar(f_marcador, lambda d: catalogo.crear_marcador(
                request.user, row.pk, d["code"], d["position"], d["segment"] or None, d["description"],
                d["lat"], d["lon"]))
        elif accion in ("segmento_editar", "marcador_editar"):
            # Formularios en línea de cada fila: los errores se muestran como mensaje y se vuelve a la página.
            if accion == "segmento_editar":
                form = SegmentoForm(request.POST)
                obj_ok = FieldSegment.objects.filter(pk=obj_id, row=row).exists()
                fn = (lambda d: catalogo.editar_segmento(request.user, obj_id, d["code"], d["start_plant"],
                                                         d["end_plant"], d["is_pilot"]))
            else:
                form = MarcadorForm(request.POST, segmentos=datos["activos"])
                obj_ok = Marker.objects.filter(pk=obj_id, row=row).exists()
                fn = (lambda d: catalogo.editar_marcador(request.user, obj_id, d["code"], d["position"],
                                                         d["segment"] or None, d["description"], d["lat"], d["lon"]))
            if not obj_ok:
                return HttpResponse(status=404)
            if _aplicar(form, fn):
                messages.success(request, M.CATALOGO_GUARDADO)
            else:
                messages.error(request, M.CATALOGO_NO_GUARDADO.format(
                    errores=" ".join(e for errs in form.errors.values() for e in errs)))
            return redirect(reverse("web:catalogo_hilera", args=[row.pk]) + f"#{obj_id}")
        elif accion in ("desactivar", "reactivar"):
            tipo = request.POST.get("tipo")
            pertenece = {"hilera": lambda: obj_id == row.pk,
                         "segmento": lambda: FieldSegment.objects.filter(pk=obj_id, row=row).exists(),
                         "marcador": lambda: Marker.objects.filter(pk=obj_id, row=row).exists()}
            if tipo not in pertenece or not pertenece[tipo]():
                return HttpResponse(status=404)
            try:
                if accion == "desactivar":
                    _aviso_sesiones(request, catalogo.desactivar(request.user, tipo, obj_id))
                    messages.success(request, M.CATALOGO_DESACTIVADO)
                else:
                    catalogo.reactivar(request.user, tipo, obj_id)
                    messages.success(request, M.CATALOGO_REACTIVADO)
            except ValidationError as exc:
                messages.error(request, _error_de(exc))
            return redirect("web:catalogo_hilera", row.pk)
        else:
            return HttpResponse(status=404)
        if hecho:
            messages.success(request, M.CATALOGO_GUARDADO)
            return redirect("web:catalogo_hilera", row.pk)
        row.refresh_from_db()
    return render(request, "web/catalogo_hilera.html", {
        "row": row, "lot": row.lot, "f_hilera": f_hilera, "f_segmento": f_segmento, "f_dividir": f_dividir,
        "f_marcador": f_marcador, "posiciones": MarcadorForm.base_fields["position"].choices, **datos})


@web_view("dispositivos.gestionar")
def dispositivos(request):
    lista = Device.objects.select_related("user", "revoked_by").order_by("-last_seen_at")
    return render(request, "web/dispositivos.html", {"lista": lista})


@web_view("dispositivos.gestionar")
@require_POST
def dispositivo_revocar(request, pk):
    cuentas.revoke_device(pk, request.user)
    messages.success(request, M.CELULAR_REVOCADO)
    return redirect("web:dispositivos")


@web_view("ia.ver")
def ia_estado(request):
    conteo = dict(AiTask.objects.values_list("status").annotate(n=Count("pk")))
    errores = (AiTask.objects.filter(status=AiStatus.ERROR_DE_ANALISIS).select_related("capture", "model_config")
               .order_by("-finished_at")[:100])
    return render(request, "web/ia.html", {"conteo": conteo, "errores": errores,
                                           "modelo": ModelConfig.objects.filter(active=True).first(),
                                           "estados": AiStatus.choices, "total": sum(conteo.values())})


@web_view("ia.reencolar")
@require_POST
def ia_reencolar(request, pk):
    try:
        ia.requeue_failed(pk, request.user)
        messages.success(request, M.TAREA_REENCOLADA)
    except ia.InvalidTaskState as exc:
        messages.error(request, str(exc))
    return redirect("web:ia")


@web_view("auditoria.ver")
def auditoria(request):
    qs = AuditEvent.objects.select_related("user")
    q = request.GET.get("q", "").strip()
    cat = request.GET.get("cat", "")
    if cat in auditoria_textos.CATEGORIAS:  # v1.6: filtro por tipo de evento
        qs = qs.filter(action__in=auditoria_textos.acciones_de(cat))
    else:
        cat = ""
    if q:
        qs = qs.filter(Q(entity_id__icontains=q) | Q(action__icontains=q) | Q(trace_id=q))  # v1.6.3 (C-05): código de soporte
    return render(request, "web/auditoria.html", {"page": Paginator(qs, 50).get_page(request.GET.get("pagina")),
                                                  "q": q, "cat": cat, "categorias": auditoria_textos.CATEGORIAS})


# ------------------------------------------------------------------ v1.6 (ADR-W-013): ayuda y manuales
MANUALES = {
    "manual-web": ("Manual_de_usuario_Plataforma_Web.pdf", "Manual de usuario · Plataforma web",
                   "Cada pantalla de la web paso a paso, por rol, con capturas y qué hacer si algo falla."),
    "manual-app": ("Manual_de_usuario_App_Movil.pdf", "Manual de usuario · App móvil",
                   "La jornada en el campo con los tres celulares: preparar, vincular, capturar y sincronizar."),
    "documentacion": ("Documentacion_del_sistema_y_guia_de_pruebas.pdf", "Documentación del sistema y guía de pruebas",
                      "Qué hace el sistema, sus partes y cómo verificar cada requerimiento paso a paso."),
}


def _carpeta_manuales():
    return settings.BASE_DIR / "web" / "manuales"


@web_view("ayuda.ver")
def ayuda(request):
    manuales = []
    for slug, (archivo, titulo, texto) in MANUALES.items():
        ruta = _carpeta_manuales() / archivo
        manuales.append({"slug": slug, "titulo": titulo, "texto": texto, "existe": ruta.exists(),
                         "kb": ruta.stat().st_size // 1024 if ruta.exists() else 0})
    guias = [dict(clave=k, **v) for k, v in ayudas.AYUDAS.items()]
    return render(request, "web/ayuda.html", {"manuales": manuales, "guias": guias})


@web_view("ayuda.ver")
@require_GET
def ayuda_pdf(request, manual):
    from django.http import FileResponse

    if manual not in MANUALES:
        raise Http404
    archivo = MANUALES[manual][0]
    ruta = _carpeta_manuales() / archivo
    if not ruta.exists():
        raise Http404
    return FileResponse(ruta.open("rb"), content_type="application/pdf", filename=archivo, as_attachment=False)


# ------------------------------------------------------------------ v1.3.1 (ADR-W-008): limpieza de fotos
@web_view("limpieza.ejecutar")
def sesion_eliminar(request, pk):
    from evidencias import limpieza

    s = get_object_or_404(MonitoringSession.objects.select_related("operator"), pk=pk)
    error = ""
    if request.method == "POST":
        try:
            r = limpieza.eliminar_sesion(s.pk, request.user, request.POST.get("confirmacion"))
        except limpieza.LimpiezaInvalida as exc:
            error = str(exc)
        else:
            messages.success(request, M.LIMPIEZA_SESION_OK.format(**r))
            pendientes = limpieza.pendientes_en_nube()
            if pendientes:
                messages.warning(request, M.LIMPIEZA_NUBE_PENDIENTE.format(n=pendientes))
            return redirect("web:sesiones")
    return render(request, "web/sesion_eliminar.html", {"s": s, "r": limpieza.resumen_sesion(s), "error": error,
                                                         "palabra": limpieza.CONFIRMAR})


@web_view("limpieza.ejecutar")
def limpieza_fotos(request):
    from evidencias import limpieza
    from evidencias.models import DeletedCapture

    try:
        dias = max(1, min(int(request.POST.get("dias") or request.GET.get("dias") or 30), 3650))
    except ValueError:
        dias = 30
    error = ""
    if request.method == "POST":
        try:
            n = limpieza.eliminar_descartadas(dias, request.user, request.POST.get("confirmacion"))
        except limpieza.LimpiezaInvalida as exc:
            error = str(exc)
        else:
            messages.success(request, M.LIMPIEZA_DESCARTADAS_OK.format(n=n) if n else M.LIMPIEZA_NADA)
            pendientes = limpieza.pendientes_en_nube()
            if pendientes:
                messages.warning(request, M.LIMPIEZA_NUBE_PENDIENTE.format(n=pendientes))
            return redirect(f"{reverse('web:limpieza')}?dias={dias}")
    return render(request, "web/limpieza.html", {
        "dias": dias, "candidatas": limpieza.descartadas_qs(dias).count(), "error": error,
        "palabra": limpieza.CONFIRMAR, "pendientes_nube": limpieza.pendientes_en_nube(),
        "total_borradas": DeletedCapture.objects.count(),
        "ultimas": DeletedCapture.objects.select_related("deleted_by").order_by("-deleted_at")[:10]})


# ------------------------------------------------------------------ v1.5 (ADR-W-012): papelera de fotos
def _destino_seguro(request, por_defecto):
    url = request.POST.get("volver") or ""
    return url if url_has_allowed_host_and_scheme(url, {request.get_host()}, request.is_secure()) else por_defecto


@web_view("papelera.gestionar")
@require_POST
def captura_papelera(request, pk):
    try:
        capture, caso = papelera.enviar(pk, request.user, request.POST.get("motivo", ""))
    except Capture.DoesNotExist:
        raise Http404 from None
    except papelera.PapeleraInvalida as exc:
        messages.warning(request, str(exc))
        return redirect("web:papelera")
    messages.success(request, (M.FOTO_A_PAPELERA_CON_CASO if caso else M.FOTO_A_PAPELERA).format(
        dias=settings.PAPELERA_DIAS))
    return redirect(_destino_seguro(request, reverse("web:sesion", args=[capture.session_id])))


@web_view("papelera.gestionar")
def papelera_ver(request):
    qs = (papelera.en_papelera().select_related("monitoring_pass__lot", "monitoring_pass__row", "trashed_by")
          .annotate(n_cases=Count("case")).order_by("-trashed_at"))
    page = Paginator(qs, 48).get_page(request.GET.get("pagina"))
    for c in page.object_list:
        c.thumb_url = signed_image_url(c, "miniatura")
        c.vence = papelera.vence(c)
    from evidencias.limpieza import CONFIRMAR

    return render(request, "web/papelera.html", {"page": page, "dias": settings.PAPELERA_DIAS, "palabra": CONFIRMAR,
                                                 "error": request.GET.get("error", "")})


@web_view("papelera.gestionar")
@require_POST
def papelera_restaurar(request, pk):
    try:
        capture = papelera.restaurar(pk, request.user)
    except Capture.DoesNotExist:
        raise Http404 from None
    except papelera.PapeleraInvalida as exc:
        messages.warning(request, str(exc))
        return redirect("web:papelera")
    messages.success(request, M.FOTO_RESTAURADA)
    return redirect(_destino_seguro(request, reverse("web:captura", args=[capture.pk])))


@web_view("papelera.gestionar")
@require_POST
def papelera_eliminar(request, pk):
    n = papelera.eliminar([pk], request.user)
    messages.success(request, M.FOTO_ELIMINADA if n else M.LIMPIEZA_NADA)
    return redirect("web:papelera")


@web_view("papelera.gestionar")
@require_POST
def papelera_vaciar(request):
    try:
        n = papelera.vaciar(request.user, request.POST.get("confirmacion"))
    except papelera.PapeleraInvalida as exc:
        return redirect(f"{reverse('web:papelera')}?{urlencode({'error': str(exc)})}")
    messages.success(request, M.PAPELERA_VACIADA.format(n=n) if n else M.LIMPIEZA_NADA)
    return redirect("web:papelera")
