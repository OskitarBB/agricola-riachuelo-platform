# web/forms.py — Formularios de la web. Validan forma; las reglas de negocio están en los servicios.
import re

from django import forms
from django.conf import settings
from django.core.cache import cache

from campo.models import MarkerPosition
from cuentas.models import AccountStatus, Role, User
from notificaciones.models import NotificationRecipient
from revision.models import DECISIONS, ReviewStatus
from web import messages as M

DECISION_CHOICES = [(d.value, d.label) for d in DECISIONS]


def _lock_key(email):
    return f"web-login-fallos:{email.lower()}"


class LoginForm(forms.Form):
    email = forms.EmailField(label="Correo", widget=forms.EmailInput(attrs={
        "autocomplete": "username", "autofocus": True, "placeholder": "tu.correo@riachuelo.pe"}))
    password = forms.CharField(label="Contraseña", strip=False, widget=forms.PasswordInput(attrs={
        "autocomplete": "current-password", "placeholder": "••••••••"}))

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.user = None

    def clean(self):
        data = super().clean()
        email, password = data.get("email"), data.get("password")
        if not email or not password:
            return data
        key = _lock_key(email)
        fails = cache.get(key, 0)
        if fails >= settings.WEB["LOGIN_MAX_FAILED"]:
            raise forms.ValidationError(M.LOGIN_BLOQUEADO.format(minutos=settings.WEB["LOGIN_LOCKOUT_MINUTES"]))
        user = User.objects.filter(email__iexact=email).first()
        if user is None:
            User().set_password(password)  # mismo tiempo de respuesta exista o no la cuenta
            ok = False
        else:
            ok = user.check_password(password)
        if not ok:
            cache.set(key, fails + 1, settings.WEB["LOGIN_LOCKOUT_MINUTES"] * 60)
            raise forms.ValidationError(M.LOGIN_INVALIDO)
        cache.delete(key)
        # El estado solo se revela después de comprobar la contraseña (no permite averiguar qué correos existen).
        if user.status == AccountStatus.PENDIENTE_APROBACION:
            raise forms.ValidationError(M.CUENTA_PENDIENTE)
        if user.status == AccountStatus.RECHAZADO:
            raise forms.ValidationError(M.CUENTA_RECHAZADA)
        if user.status == AccountStatus.BLOQUEADO:
            raise forms.ValidationError(M.CUENTA_BLOQUEADA)
        if not user.can_use_web:
            raise forms.ValidationError(M.SIN_ACCESO_WEB)
        self.user = user
        return data


class DecisionForm(forms.Form):
    decision = forms.ChoiceField(choices=DECISION_CHOICES, widget=forms.RadioSelect)
    observation = forms.CharField(required=False, widget=forms.Textarea(attrs={
        "rows": 4, "placeholder": "Qué se observa en la evidencia (sin tratamientos ni dosis)…"}),
        max_length=settings.WEB["OBSERVATION_MAX_LENGTH"])
    confirmed_class = forms.ChoiceField(required=False, choices=[])
    rejected_detection_ids = forms.MultipleChoiceField(required=False, choices=[], widget=forms.CheckboxSelectMultiple)

    def __init__(self, *args, case=None, **kwargs):
        super().__init__(*args, **kwargs)
        task = case.ai_task if case else None
        classes = (task.model_config.classes if task else []) or []
        self.fields["confirmed_class"].choices = [("", "— Sin especificar —")] + [(c, c) for c in classes]
        dets = list(task.detections.all()) if task else []
        self.fields["rejected_detection_ids"].choices = [(str(d.id), f"Caja {i}") for i, d in enumerate(dets, 1)]


class CorrectionForm(DecisionForm):
    correction_reason = forms.CharField(widget=forms.Textarea(attrs={
        "rows": 2, "placeholder": "Por qué cambias la decisión…"}), max_length=1000)
    expected_review_id = forms.UUIDField(widget=forms.HiddenInput)


ROLES_WEB = [(r.value, r.label) for r in (Role.ESPECIALISTA_FITOSANITARIO, Role.SUPERVISOR, Role.ADMINISTRADOR)]


class RolesWebForm(forms.Form):
    """v1.6.1 (ADR-W-014): roles de una cuenta de la web. «Operador de campo» no se ofrece: las cuentas de la app
    nacen con ese rol (registro en la app o «Nueva cuenta» → «App móvil») y no se cambian aquí."""

    roles = forms.MultipleChoiceField(choices=ROLES_WEB, widget=forms.CheckboxSelectMultiple)


class NuevaCuentaForm(forms.Form):
    """v1.1 (ADR-W-005): alta de una cuenta por el administrador. Valida forma; las reglas (combinación de roles,
    correo único, contraseña temporal) están en cuentas.services.create_account."""

    WEB, APP = "WEB", "APP"
    TIPOS = [(WEB, "Plataforma web"), (APP, "App móvil")]
    ROLES_WEB = ROLES_WEB

    tipo = forms.ChoiceField(label="Tipo de cuenta", choices=TIPOS, initial=WEB, widget=forms.RadioSelect)
    full_name = forms.CharField(label="Nombre completo", max_length=150, widget=forms.TextInput(attrs={
        "autocomplete": "off", "placeholder": "Nombres y apellidos"}))
    email = forms.EmailField(label="Correo", max_length=254, widget=forms.EmailInput(attrs={
        "autocomplete": "off", "placeholder": "nombre@riachuelo.pe"}))
    phone = forms.CharField(label="Celular", max_length=20, required=False, widget=forms.TextInput(attrs={
        "inputmode": "tel", "placeholder": "987654321"}))
    employee_code = forms.CharField(label="Código de trabajador", max_length=30, required=False)
    roles = forms.MultipleChoiceField(label="Roles en la web", choices=ROLES_WEB, required=False,
                                      widget=forms.CheckboxSelectMultiple)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.label_suffix = ""

    def clean(self):
        data = super().clean()
        tipo, roles = data.get("tipo"), data.get("roles") or []
        if tipo == self.APP:
            if roles:  # los roles de la web no se combinan con el de operador (cuentas.services.validate_roles)
                self.add_error("roles", "Una cuenta de la app móvil no lleva roles de la web: desmárcalos o elige "
                                        "«Plataforma web».")
            data["roles"] = [Role.OPERADOR_CAMPO]
        elif tipo == self.WEB and not roles:
            self.add_error("roles", "Elige al menos un rol de la web.")
        return data

    def datos(self):
        d = self.cleaned_data
        return {"full_name": d["full_name"], "email": d["email"], "roles": d["roles"], "phone": d.get("phone", ""),
                "employee_code": d.get("employee_code", "")}


class EditarCuentaForm(forms.Form):
    """v1.3 (ADR-W-007): datos de ingreso y contacto que solo el administrador corrige (cuentas.update_account)."""

    full_name = forms.CharField(label="Nombre completo", max_length=150)
    email = forms.EmailField(label="Correo (usuario de ingreso)", max_length=254,
                             widget=forms.EmailInput(attrs={"autocomplete": "off"}))
    phone = forms.CharField(label="Celular", max_length=20, required=False,
                            widget=forms.TextInput(attrs={"inputmode": "tel"}))
    employee_code = forms.CharField(label="Código de trabajador", max_length=30, required=False)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.label_suffix = ""


class AsignarContrasenaForm(forms.Form):
    """v1.3 (ADR-W-007): el administrador escribe una contraseña para otra cuenta (cuentas.set_password_by_admin)."""

    password1 = forms.CharField(label="Nueva contraseña", strip=False,
                                widget=forms.PasswordInput(attrs={"autocomplete": "new-password"}))
    password2 = forms.CharField(label="Repite la contraseña", strip=False,
                                widget=forms.PasswordInput(attrs={"autocomplete": "new-password"}))
    must_change = forms.BooleanField(label="Pedir que la cambie al ingresar (recomendado)", required=False,
                                     initial=True)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.label_suffix = ""

    def clean(self):
        data = super().clean()
        if data.get("password1") and data.get("password1") != data.get("password2"):
            self.add_error("password2", "Las contraseñas no coinciden.")
        return data


class RecipientForm(forms.ModelForm):
    opt_in = forms.BooleanField(required=False, label="Aceptó recibir avisos por Telegram")

    class Meta:
        model = NotificationRecipient
        fields = ["full_name", "telegram_chat_id", "phone_e164", "role_label", "user", "lots", "active"]
        widgets = {"lots": forms.CheckboxSelectMultiple,
                   "telegram_chat_id": forms.TextInput(attrs={"placeholder": "123456789", "inputmode": "numeric"}),
                   "phone_e164": forms.TextInput(attrs={"placeholder": "+51987654321", "inputmode": "tel"})}


    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["user"].queryset = User.objects.filter(
            status=AccountStatus.ACTIVO,
            user_roles__role__in=[Role.SUPERVISOR, Role.ADMINISTRADOR, Role.ESPECIALISTA_FITOSANITARIO]).distinct()
        self.fields["user"].required = False
        self.fields["user"].empty_label = "— Sin cuenta de la web —"
        self.fields["role_label"].choices = [("", "Elige la función")] + list(NotificationRecipient.RoleLabel.choices)
        self.label_suffix = ""
        if self.instance.pk:
            self.fields["opt_in"].initial = self.instance.opt_in_at is not None
        # v1.6: textos de ayuda junto a cada campo (pasos completos en la tarjeta de la derecha).
        self.fields["telegram_chat_id"].help_text = ("Número del chat, no el celular. Pulsa «Buscar chats» y luego "
                                                     "«Usar este chat». Los grupos empiezan con «-».")
        self.fields["opt_in"].help_text = "Sin esta marca no se le envía nada."
        self.fields["active"].help_text = "Desmárcalo para dejar de enviarle avisos sin borrar sus datos."

    def clean_telegram_chat_id(self):
        valor = re.sub(r"\s+", "", self.cleaned_data.get("telegram_chat_id") or "")
        if valor.startswith("+"):
            raise forms.ValidationError("Eso parece un número de celular. El chat de Telegram es otro número: pulsa "
                                        "«Buscar chats» para obtenerlo.")
        if valor.startswith("@") or (valor and not valor.lstrip("-").isdigit()):
            raise forms.ValidationError("Es un número (por ejemplo 123456789, o -100… para un grupo), no un nombre "
                                        "de usuario. Pulsa «Buscar chats».")
        if valor and not 5 <= len(valor.lstrip("-")) <= 20:
            raise forms.ValidationError("El número del chat es demasiado corto o largo. Cópialo desde «Buscar chats».")
        return valor


class FiltroCasosForm(forms.Form):
    POR_REVISAR = "POR_REVISAR"  # v1.3: pendientes + confirmados por IA (los que el especialista aún decide)
    DESCARTADAS_IA = "DESCARTADAS_IA"  # v1.3.2: no es un estado de caso; lleva a la lista de fotos descartadas
    ESTADOS = ([("", "Todos"), (POR_REVISAR, "Por revisar (pendientes y confirmados por IA)")] + list(ReviewStatus.choices)
               + [(DESCARTADAS_IA, "Descartadas por la IA (fotos sin caso)")])
    ORDEN = [("antiguos", "Más antiguos primero"), ("recientes", "Más recientes primero"),
             ("confianza", "Mayor confianza de la IA")]
    estado = forms.ChoiceField(required=False, choices=ESTADOS)
    lote = forms.CharField(required=False)
    origen = forms.ChoiceField(required=False, choices=[("", "Todos"), ("IA", "IA"), ("MANUAL", "Manual")])
    desde = forms.DateField(required=False, widget=forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"))
    hasta = forms.DateField(required=False, widget=forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"))
    orden = forms.ChoiceField(required=False, choices=ORDEN)


class FiltroDescartadasForm(forms.Form):
    """v1.3.2: filtros de la página «Descartadas por la IA» (fotos sin caso)."""
    TIPOS = [("", "Todas las descartadas"),
             ("DESCARTADO_POR_IA", "Indicio débil (bajo el umbral de revisión o una sola caja)"),
             ("SIN_INDICIOS_IA", "Sin indicios (la IA no marcó nada)")]
    ORDEN = [("recientes", "Más recientes primero"), ("confianza", "Mayor confianza de la IA")]
    tipo = forms.ChoiceField(required=False, choices=TIPOS)
    lote = forms.CharField(required=False)
    desde = forms.DateField(required=False, widget=forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"))
    hasta = forms.DateField(required=False, widget=forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"))
    orden = forms.ChoiceField(required=False, choices=ORDEN)


# ------------------------------------------------------------------ v1.2 (ADR-W-006): catálogos del fundo
# Validan forma; las reglas (rangos, solapes, códigos únicos, IDs) están en campo/services.py.
class _Catalogo(forms.Form):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.label_suffix = ""


def _entero(label, minimo=1, **kw):
    return forms.IntegerField(label=label, min_value=minimo, widget=forms.NumberInput(attrs={"inputmode": "numeric"}),
                              **kw)


class LoteForm(_Catalogo):
    code = forms.CharField(label="Código", max_length=20, widget=forms.TextInput(attrs={"placeholder": "SWG 4"}))
    name = forms.CharField(label="Nombre", max_length=80, widget=forms.TextInput(attrs={"placeholder": "Lote 4 (Norte)"}))


class HilerasForm(_Catalogo):
    """v1.4 (ADR-W-010): largo en metros (opcional; si faltan las plantas se calculan con él) y cómo nacen los
    segmentos: el reparto estándar (cantidad fija por hilera) es la opción por defecto."""
    desde = _entero("Desde la hilera")
    hasta = _entero("Hasta la hilera")
    plantas = _entero("Plantas por hilera", required=False)
    largo_m = _entero("Largo aproximado (m)", required=False)
    division = forms.ChoiceField(label="Segmentos", initial="estandar", widget=forms.RadioSelect, required=False, choices=[
        ("estandar", "Reparto estándar: la cantidad fija de segmentos iguales, con marcadores"),
        ("completa", "Un solo segmento de hilera completa (inicio y fin)"),
        ("ninguna", "Sin segmentos (los creo después)")])

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        from campo.services import segmentos_por_hilera

        n = segmentos_por_hilera()
        self.fields["division"].choices = [
            ("estandar", f"Reparto estándar: {n} segmentos iguales, con un marcador al inicio de cada uno"),
            *self.fields["division"].choices[1:]]

    def clean(self):
        datos = super().clean()
        if not datos.get("division"):  # sin elección: el estándar (o «completa» si llega el formulario anterior a v1.4)
            datos["division"] = "completa" if self.data.get("segmento_completo") else "estandar"
        if not datos.get("plantas") and not datos.get("largo_m"):
            self.add_error("plantas", "Escribe las plantas por hilera o el largo en metros.")
        return datos


class HileraForm(_Catalogo):
    plant_count = _entero("Plantas de la hilera")
    length_m = _entero("Largo aproximado (m)", required=False)


class SegmentoForm(_Catalogo):
    code = forms.CharField(label="Código", max_length=40, widget=forms.TextInput(attrs={"placeholder": "H05 S1"}))
    start_plant = _entero("Planta inicial")
    end_plant = _entero("Planta final")
    is_pilot = forms.BooleanField(label="Segmento del piloto", required=False)


class DividirForm(_Catalogo):
    PARTES, CADA = "partes", "cada"
    modo = forms.ChoiceField(label="Cómo dividir", initial=PARTES, widget=forms.RadioSelect,
                             choices=[(PARTES, "En partes iguales"), (CADA, "Cada cierto número de plantas")])
    valor = _entero("Cantidad")
    con_marcadores = forms.BooleanField(label="Crear un marcador al inicio de cada segmento y uno al final de la hilera",
                                        required=False, initial=True)


class MarcadorForm(_Catalogo):
    code = forms.CharField(label="Código", max_length=40, widget=forms.TextInput(attrs={"placeholder": "M1"}))
    position = forms.ChoiceField(label="Posición", choices=MarkerPosition.choices)
    segment = forms.ChoiceField(label="Segmento", required=False)
    description = forms.CharField(label="Descripción", max_length=200, required=False,
                                  widget=forms.TextInput(attrs={"placeholder": "Poste con cinta roja"}))
    lat = forms.FloatField(label="Latitud", required=False, widget=forms.NumberInput(attrs={
        "step": "any", "inputmode": "decimal", "placeholder": "-14.0600"}))
    lon = forms.FloatField(label="Longitud", required=False, widget=forms.NumberInput(attrs={
        "step": "any", "inputmode": "decimal", "placeholder": "-75.7300"}))

    def __init__(self, *args, segmentos=(), **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["segment"].choices = [("", "— Sin segmento —")] + [
            (s.pk, f"{s.code} (plantas {s.start_plant}–{s.end_plant})") for s in segmentos]
