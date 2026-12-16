from django.contrib import admin
from django.core.exceptions import ValidationError
from django import forms
from django.db import transaction
from django.contrib import messages
from django.urls import reverse
from django.utils.html import format_html
from django.utils.safestring import mark_safe
from django.utils import timezone
from django.contrib.auth.admin import UserAdmin
from django.contrib.auth.models import User
from hijack.contrib.admin import HijackUserAdminMixin
from django.http import HttpResponseRedirect
from decimal import Decimal

from .models import (
    Project, Block, Lot, Client, Seller, Sale, Payment,
    Promise, Commission, LegalFee, Installment, SolicitudCambio,
)


def _es_gerente_o_admin(user):
    """Solo Gerente o Administrador pueden borrar directamente."""
    return user.is_superuser or user.groups.filter(name="Gerente").exists()


# ─── ACCIONES DE ADMIN ────────────────────────────────────
@admin.action(description="Cancelar crédito (Pagar saldo total)")
def cancelar_credito_action(self, request, queryset):
    for sale in queryset:
        if sale.sale_type != Sale.SaleType.CREDIT:
            self.message_user(request, f"La venta {sale.pk} no es a crédito.", level=messages.WARNING)
            continue
        cuotas_pendientes = sale.installments.filter(
            status__in=[Installment.Status.PENDING, Installment.Status.PARTIAL, Installment.Status.OVERDUE]
        )
        if not cuotas_pendientes.exists():
            continue
        saldo_total = sum((c.remaining_amount for c in cuotas_pendientes), Decimal("0.00"))
        if saldo_total <= 0:
            continue
        with transaction.atomic():
            Payment.objects.create(
                sale=sale,
                amount=saldo_total,
                payment_date=timezone.localdate(),
                reference="Cancelación anticipada de crédito",
                notes="Pago total del saldo restante."
            )
            for cuota in cuotas_pendientes:
                cuota.status = Installment.Status.PAID
                cuota.save(update_fields=["status"])
        self.message_user(request, f"Crédito de la venta {sale.pk} cancelado. Pago de ${saldo_total}.", level=messages.SUCCESS)


@admin.action(description="Descargar PDF de Reserva / Promesa")
def descargar_pdf_reserva(self, request, queryset):
    if queryset.count() != 1:
        self.message_user(request, "Por favor, selecciona solo UNA venta para descargar el PDF.", level=messages.WARNING)
        return
    venta = queryset.first()
    return HttpResponseRedirect(f"/pdf/reserva/{venta.id}/")


@admin.action(description="📝 Solicitar eliminación (para Gerencia)")
def solicitar_eliminacion_action(self, request, queryset):
    if _es_gerente_o_admin(request.user):
        self.message_user(request, "Eres Gerente o Admin: puedes eliminar directamente.", level=messages.WARNING)
        return

    modelo = self.model._meta.model_name  # payment, sale, lot, client
    ids = ",".join(str(obj.pk) for obj in queryset)
    return HttpResponseRedirect(f"/gerente/solicitar-eliminacion/?modelo={modelo}&ids={ids}")


# ─── CONFIGURACIÓN DEL ADMIN ───────────────────────────────
admin.site.site_header = "INMOLAND Manager"
admin.site.site_title = "INMOLAND"
admin.site.index_title = "Administración de Compra-Venta Bienes INMOLAND"
admin.site.index_template = "admin/inmoland_index.html"


# ─── PROJECT ───────────────────────────────────────────────
@admin.register(Project)
class ProjectAdmin(admin.ModelAdmin):
    list_display = ("name", "location", "acquisition_cost", "development_costs")
    search_fields = ("name", "location")

    def has_delete_permission(self, request, obj=None):
        return _es_gerente_o_admin(request.user)


# ─── LOT ───────────────────────────────────────────────────
@admin.register(Lot)
class LotAdmin(admin.ModelAdmin):
    list_display = ("number", "block", "area_m2", "sale_price", "estado_coloreado", "project")
    list_filter = ("project", "status", "block")
    search_fields = ("number", "block", "project__name")
    list_display_links = ("number",)
    actions = [solicitar_eliminacion_action]

    def has_delete_permission(self, request, obj=None):
        return _es_gerente_o_admin(request.user)

    @admin.display(description="Estado", ordering="status")
    def estado_coloreado(self, obj):
        colores = {
            'available': '#16a34a', 'reserved': '#2563eb', 'promise': '#d97706',
            'deed': '#7c3aed', 'cash': '#dc2626', 'credit': '#b91c1c',
        }
        color = colores.get(obj.status, '#000000')
        return format_html('<span style="color: {}; font-weight: bold;">{}</span>', color, obj.get_status_display())


# ─── CLIENT ────────────────────────────────────────────────
@admin.register(Client)
class ClientAdmin(admin.ModelAdmin):
    list_display = ("first_name", "last_name", "identification", "phone", "email")
    search_fields = ("first_name", "last_name", "identification", "phone", "email")
    ordering = ("last_name", "first_name")
    actions = [solicitar_eliminacion_action]

    def has_delete_permission(self, request, obj=None):
        return _es_gerente_o_admin(request.user)


# ─── SELLER ────────────────────────────────────────────────
@admin.register(Seller)
class SellerAdmin(admin.ModelAdmin):
    list_display = ("name", "fixed_commission", "is_sales_manager", "active")
    list_filter = ("is_sales_manager", "active")
    search_fields = ("name",)


# ─── INLINES ───────────────────────────────────────────────
class PaymentInline(admin.TabularInline):
    model = Payment
    extra = 0


class InstallmentInline(admin.TabularInline):
    model = Installment
    extra = 0
    can_delete = False
    fields = ("number", "due_date", "principal_amount", "interest_amount", "amount", "status")
    readonly_fields = fields
    show_change_link = True


# ─── FORMULARIO DE SALE ────────────────────────────────────
class SaleAdminForm(forms.ModelForm):
    project = forms.ModelChoiceField(
        queryset=Project.objects.all(),
        label="Proyecto",
        required=True,
        empty_label="Seleccione un proyecto",
    )

    class Meta:
        model = Sale
        fields = (
            "project", "lot", "client", "seller", "sale_type", "etapa",
            "sale_date", "final_price", "initial_payment", "credit_months",
            "interest_type", "monthly_interest_rate", "notes",
        )

    class Media:
        js = ("core/js/venta_proyecto.js",)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance.pk and self.instance.lot_id:
            self.fields['project'].initial = self.instance.lot.project_id
            self.fields['lot'].initial = self.instance.lot_id
            self.fields['project'].disabled = True
            self.fields['lot'].disabled = True
        else:
            project_id = self.data.get("project") if self.is_bound else self.initial.get("project")
            lotes = Lot.objects.none()
            if project_id:
                lotes = Lot.objects.filter(project_id=project_id, status=Lot.Status.AVAILABLE)
            self.fields["lot"].queryset = lotes.order_by("number")

    def clean_lot(self):
        lot = self.cleaned_data.get("lot")
        project = self.cleaned_data.get("project")
        if not lot:
            return lot
        if project and lot.project_id != project.id:
            raise ValidationError("El lote seleccionado no pertenece al proyecto elegido.")
        es_lote_actual = self.instance.pk and lot.pk == self.instance.lot_id
        if not es_lote_actual:
            if lot.status != Lot.Status.AVAILABLE:
                raise ValidationError("Este terreno ya no está disponible para la venta.")
            if Sale.objects.filter(lot_id=lot.pk).exists():
                raise ValidationError("Este terreno ya tiene una venta registrada.")
        return lot

    def clean(self):
        cleaned_data = super().clean()
        sale_type = cleaned_data.get("sale_type")
        final_price = cleaned_data.get("final_price")
        initial_payment = cleaned_data.get("initial_payment")
        credit_months = cleaned_data.get("credit_months")
        if sale_type == Sale.SaleType.CREDIT:
            if final_price is not None and initial_payment is not None and initial_payment > final_price:
                self.add_error("initial_payment", "El abono inicial no puede superar el precio de venta.")
            if credit_months is not None and credit_months < 1:
                self.add_error("credit_months", "El plazo debe ser de al menos un mes.")
        return cleaned_data


# ─── SALE ──────────────────────────────────────────────────
@admin.register(Sale)
class SaleAdmin(admin.ModelAdmin):
    form = SaleAdminForm

    fields = (
        "project", "lot", "client", "seller", "sale_type", "etapa",
        "sale_date", "first_due_date", "initial_irregular_payments",
        "final_price", "initial_payment", "credit_months", "interest_type",
        "monthly_interest_rate", "final_beneficiary_name", "final_beneficiary_id", "notes",
    )

    def get_fields(self, request, obj=None):
        fields = list(super().get_fields(request, obj))
        if obj and obj.etapa == Sale.Etapa.RESERVA:
            campos_ocultos = ["credit_months", "interest_type", "monthly_interest_rate"]
            fields = [f for f in fields if f not in campos_ocultos]
        return fields

    list_display = (
        "lot", "client", "seller", "sale_type", "sale_date", "final_price",
        "discount_amount", "ver_pdf", "ver_minuta",
    )
    list_filter = ("lot__project", "lot__status")
    search_fields = (
        "lot__number", "lot__block", "lot__project__name",
        "client__first_name", "client__last_name", "seller__name",
    )
    actions = ["generate_installments_action", cancelar_credito_action, "descargar_pdf_reserva", solicitar_eliminacion_action]
    inlines = [PaymentInline, InstallmentInline]
    readonly_fields = ("discount_amount",)

    class Media:
        css = {'all': ('admin_css/responsive.css',)}
        js = ('admin_css/scroll_tabla.js',)

    def has_delete_permission(self, request, obj=None):
        return _es_gerente_o_admin(request.user)

    @admin.display(description="PDF Reserva")
    def ver_pdf(self, obj):
        return format_html(
            '<a class="button" style="background:#2157a5; color:white; padding:4px 8px; border-radius:4px; text-decoration:none;" href="/pdf/reserva/{}/" target="_blank">📄 Ver</a>',
            obj.id
        )

    @admin.display(description="Minuta")
    def ver_minuta(self, obj):
        return format_html(
            '<a class="button" style="background:#a32929; color:white; padding:6px 12px; border-radius:5px; text-decoration:none; font-weight:bold;" href="/pdf/minuta/{}/" target="_blank">📄 Minuta</a>',
            obj.id
        )

    @admin.action(description="Generar calendario de cuotas (Limpiando anteriores)")
    def generate_installments_action(self, request, queryset):
        created = 0
        errors = []
        for sale in queryset:
            try:
                sale.installments.all().delete()
                created += sale.generate_installments()
            except ValidationError as exc:
                errors.append(f"Venta {sale.pk}: {exc}")
            except Exception as exc:
                errors.append(f"Venta {sale.pk}: Error inesperado - {exc}")
        if created:
            self.message_user(request, f"Se generaron {created} cuotas correctamente.", level=messages.SUCCESS)
        for error in errors:
            self.message_user(request, error, level=messages.ERROR)

    def save_model(self, request, obj, form, change):
        with transaction.atomic():
            lot = Lot.objects.get(pk=obj.lot_id)
            if not change:
                if lot.status != Lot.Status.AVAILABLE:
                    raise ValidationError("El terreno ya no está disponible.")
                if Sale.objects.filter(lot_id=lot.pk).exists():
                    raise ValidationError("Este terreno ya tiene una venta registrada.")
            super().save_model(request, obj, form, change)
            if obj.etapa == Sale.Etapa.RESERVA:
                lot.status = Lot.Status.RESERVED
            elif obj.etapa == Sale.Etapa.PROMESA:
                lot.status = Lot.Status.PROMISE
            elif obj.sale_type == Sale.SaleType.CASH:
                lot.status = Lot.Status.CASH
            elif obj.sale_type == Sale.SaleType.CREDIT:
                lot.status = Lot.Status.CREDIT
            lot.save(update_fields=["status"])

    def change_view(self, request, object_id, form_url='', extra_context=None):
        extra_context = extra_context or {}
        extra_context['pdf_reserva_url'] = f"/pdf/reserva/{object_id}/"
        return super().change_view(request, object_id, form_url, extra_context)

    def response_change(self, request, obj):
        if "_descargar_pdf" in request.POST:
            return HttpResponseRedirect(f"/pdf/reserva/{obj.id}/")
        return super().response_change(request, obj)

    def delete_model(self, request, obj):
        lote = obj.lot
        lote.status = Lot.Status.AVAILABLE
        lote.save(update_fields=["status"])
        super().delete_model(request, obj)

    def delete_queryset(self, request, queryset):
        for obj in queryset:
            lote = obj.lot
            lote.status = Lot.Status.AVAILABLE
            lote.save(update_fields=["status"])
        super().delete_queryset(request, queryset)


# ─── FILTROS DE INSTALLMENT ────────────────────────────────
class InstallmentClientFilter(admin.SimpleListFilter):
    title = "Por cliente"
    parameter_name = "cliente"
    def lookups(self, request, model_admin):
        clientes = Client.objects.filter(sales__installments__isnull=False).distinct().order_by("last_name", "first_name")
        return [(str(c.pk), str(c)) for c in clientes]
    def queryset(self, request, queryset):
        if self.value():
            return queryset.filter(sale__client_id=self.value())
        return queryset


class InstallmentLotFilter(admin.SimpleListFilter):
    title = "Por lote"
    parameter_name = "lote"
    def lookups(self, request, model_admin):
        lotes = Lot.objects.filter(sales__installments__isnull=False).distinct().order_by("project__name", "number")
        return [(str(l.pk), str(l)) for l in lotes]
    def queryset(self, request, queryset):
        if self.value():
            return queryset.filter(sale__lot_id=self.value())
        return queryset


class SoloLotesConCuotasFilter(admin.SimpleListFilter):
    title = "Lotes con cuotas programadas"
    parameter_name = "con_cuotas"
    def lookups(self, request, model_admin):
        return (("si", "Solo lotes con cuotas generadas"),)
    def queryset(self, request, queryset):
        if self.value() == "si":
            return queryset.filter(sale__lot__in=queryset.values('sale__lot'))
        return queryset


# ─── INSTALLMENT ───────────────────────────────────────────
@admin.register(Installment)
class InstallmentAdmin(admin.ModelAdmin):
    list_display = (
        "get_lote_corto", "get_client", "number", "due_date",
        "principal_amount", "interest_amount", "amount", "status", "registrar_pago_link",
    )
    list_filter = (
        InstallmentClientFilter, InstallmentLotFilter,
        "status", "due_date", SoloLotesConCuotasFilter,
    )
    search_fields = (
        "sale__lot__number", "sale__lot__block",
        "sale__client__first_name", "sale__client__last_name", "sale__client__identification",
    )

    @admin.display(description="Lote", ordering="sale__lot__number")
    def get_lote_corto(self, obj):
        return obj.sale.lot.number

    @admin.display(description="Cliente", ordering="sale__client__last_name")
    def get_client(self, obj):
        return obj.sale.client

    @admin.display(description="Pago")
    def registrar_pago_link(self, obj):
        if obj.status == Installment.Status.PAID:
            return mark_safe('<span style="color:#1f6b3a;font-weight:600;">✓ Pagada</span>')
        url = reverse("registrar_pago_cuota", args=[obj.pk])
        return format_html(
            '<a class="button" style="background:#2157a5;color:#fff;padding:4px 10px;border-radius:6px;text-decoration:none;font-size:12px;" href="{}">💵 Pagar</a>',
            url,
        )

    def changelist_view(self, request, extra_context=None):
        extra_context = extra_context or {}
        extra_context['custom_css'] = mark_safe('''
            <style>
                th.column-number, td.field-number,
                th.column-get_lote_corto, td.field-get_lote_corto {
                    width: 60px !important; max-width: 60px !important; min-width: 60px !important;
                    text-align: center !important; padding: 5px 2px !important;
                }
                th.column-registrar_pago_link, td.field-registrar_pago_link {
                    width: 100px !important; min-width: 100px !important;
                    text-align: center !important; position: sticky; right: 0;
                    background-color: #1a1a1a; z-index: 10; border-left: 1px solid #444;
                }
                td.field-registrar_pago_link .button {
                    display: block; padding: 6px !important; font-size: 12px !important;
                    white-space: nowrap; margin: 0 auto;
                }
                .change-list .results { overflow-x: auto !important; }
                td.field-get_client { max-width: 150px; white-space: normal !important; word-wrap: break-word; }
            </style>
        ''')
        return super().changelist_view(request, extra_context)


# ─── PAYMENT ───────────────────────────────────────────────
@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = ("sale", "payment_date", "amount", "reference", "ver_recibo")
    list_filter = ("payment_date", "sale__lot__project")
    search_fields = ("sale__lot__number", "reference", "sale__client__first_name", "sale__client__last_name")
    fields = ("sale", "installment", "payment_date", "amount", "reference", "receipt_image", "notes")
    actions = [solicitar_eliminacion_action]

    def has_delete_permission(self, request, obj=None):
        return _es_gerente_o_admin(request.user)

    def get_readonly_fields(self, request, obj=None):
        return []

    @admin.display(description="Recibo")
    def ver_recibo(self, obj):
        return format_html(
            '<a class="button" style="background:#16a34a; color:white; padding:6px 12px; border-radius:5px; text-decoration:none; font-weight:bold;" href="/pdf/recibo/{}/" target="_blank">🧾 Recibo</a>',
            obj.id
        )


# ─── PROMISE ───────────────────────────────────────────────
@admin.register(Promise)
class PromiseAdmin(admin.ModelAdmin):
    list_display = ("sale", "signed_date", "notary", "legal_fee")
    list_filter = ("signed_date",)


# ─── COMMISSION ────────────────────────────────────────────
@admin.register(Commission)
class CommissionAdmin(admin.ModelAdmin):
    list_display = ("seller", "sale", "amount", "status", "paid_date")
    list_filter = ("status", "paid_date", "seller")
    search_fields = ("seller__name", "sale__lot__number")
    readonly_fields = ("seller", "sale", "amount")


# ─── LEGAL FEE ─────────────────────────────────────────────

@admin.register(LegalFee)
class LegalFeeAdmin(admin.ModelAdmin):
    list_display = ("name", "amount", "active", "aplicar_a_todos")
    list_filter = ("active", "aplicar_a_todos")
    search_fields = ("name",)


# ─── SOLICITUD CAMBIO ──────────────────────────────────────
@admin.register(SolicitudCambio)
class SolicitudCambioAdmin(admin.ModelAdmin):
    list_display = ("modelo", "objeto_id", "accion", "estado", "solicitado_por", "fecha_solicitud", "aprobado_por")
    list_filter = ("estado", "accion", "modelo")
    search_fields = ("modelo", "motivo", "solicitado_por__username")
    readonly_fields = ("solicitado_por", "fecha_solicitud", "fecha_respuesta", "aprobado_por")

    def save_model(self, request, obj, form, change):
        if not change:
            obj.solicitado_por = request.user
        super().save_model(request, obj, form, change)


# ─── USER ADMIN CON HIJACK ─────────────────────────────────
try:
    admin.site.unregister(User)
except admin.sites.NotRegistered:
    pass

@admin.register(User)
class CustomUserAdmin(HijackUserAdminMixin, UserAdmin):
    pass

from .models import LotFee

@admin.register(LotFee)
class LotFeeAdmin(admin.ModelAdmin):
    list_display = ("lot", "concepto", "monto", "cobrado", "fecha_cobro", "creado_por")
    list_filter = ("cobrado", "lot__project", "legal_fee")
    search_fields = ("concepto", "lot__number", "lot__project__name")
    readonly_fields = ("creado_por", "creado_en")

    def save_model(self, request, obj, form, change):
        if not change and not obj.creado_por:
            obj.creado_por = request.user
        super().save_model(request, obj, form, change)