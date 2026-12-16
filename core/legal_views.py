from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.core.exceptions import PermissionDenied
from django.db.models import Sum
from django.utils import timezone
from decimal import Decimal
from .models import Lot, LotFee, LegalFee, Project


def _es_gerente_o_admin(user):
    return user.is_superuser or user.groups.filter(name="Gerente").exists()


@login_required
def modulo_legal(request):
    if not _es_gerente_o_admin(request.user):
        raise PermissionDenied("Solo el Gerente puede ver el módulo legal.")

    proyecto_id = request.GET.get("proyecto", "").strip()
    estado = request.GET.get("estado", "").strip()
    busqueda = request.GET.get("q", "").strip()

    fees = LotFee.objects.select_related("lot", "lot__project", "legal_fee").all()

    if proyecto_id:
        fees = fees.filter(lot__project_id=proyecto_id)
    if estado == "cobrado":
        fees = fees.filter(cobrado=True)
    elif estado == "pendiente":
        fees = fees.filter(cobrado=False)
    if busqueda:
        fees = fees.filter(
            lot__number__icontains=busqueda
        ) | fees.filter(
            lot__project__name__icontains=busqueda
        ) | fees.filter(
            concepto__icontains=busqueda
        )

    fees = fees.order_by("lot__project__name", "lot__number", "concepto")

    total_cobrado = fees.filter(cobrado=True).aggregate(total=Sum("monto"))["total"] or Decimal("0.00")
    total_pendiente = fees.filter(cobrado=False).aggregate(total=Sum("monto"))["total"] or Decimal("0.00")

    pendientes_por_lote = {}
    for f in fees.filter(cobrado=False):
        key = f.lot_id
        if key not in pendientes_por_lote:
            pendientes_por_lote[key] = {"lot": f.lot, "conceptos": [], "total": Decimal("0.00")}
        pendientes_por_lote[key]["conceptos"].append(f)
        pendientes_por_lote[key]["total"] += f.monto

    proyectos = Project.objects.order_by("name")
    legal_fees = LegalFee.objects.filter(active=True).order_by("name")
    lotes_con_venta = Lot.objects.filter(sales__isnull=False).distinct().order_by("project__name", "number")

    contexto = {
        "fees": fees,
        "proyectos": proyectos,
        "legal_fees": legal_fees,
        "total_cobrado": total_cobrado,
        "total_pendiente": total_pendiente,
        "n_rubros": fees.count(),
        "n_pendientes": fees.filter(cobrado=False).count(),
        "pendientes_por_lote": list(pendientes_por_lote.values()),
        "proyecto_id": proyecto_id,
        "estado": estado,
        "busqueda": busqueda,
        "lotes_con_venta": lotes_con_venta,
    }
    return render(request, "gerente/legal.html", contexto)


@login_required
def marcar_cobrado(request, fee_id):
    if not _es_gerente_o_admin(request.user):
        raise PermissionDenied
    fee = get_object_or_404(LotFee, pk=fee_id)
    fee.cobrado = True
    fee.fecha_cobro = timezone.localdate()
    fee.save()
    messages.success(request, f"Rubro '{fee.concepto}' marcado como cobrado.")
    return redirect("modulo_legal")


@login_required
def desmarcar_cobrado(request, fee_id):
    if not _es_gerente_o_admin(request.user):
        raise PermissionDenied
    fee = get_object_or_404(LotFee, pk=fee_id)
    fee.cobrado = False
    fee.fecha_cobro = None
    fee.save()
    messages.info(request, f"Rubro '{fee.concepto}' marcado como pendiente.")
    return redirect("modulo_legal")


@login_required
def agregar_rubro(request, lot_id):
    if not _es_gerente_o_admin(request.user):
        raise PermissionDenied
    lot = get_object_or_404(Lot, pk=lot_id)

    if request.method == "POST":
        concepto = request.POST.get("concepto", "").strip()
        monto = request.POST.get("monto", "").strip()
        notas = request.POST.get("notas", "").strip()
        legal_fee_id = request.POST.get("legal_fee", "")

        if not concepto or not monto:
            messages.error(request, "Concepto y monto son obligatorios.")
        else:
            try:
                monto_dec = Decimal(monto.replace(",", ".")).quantize(Decimal("0.01"))
            except Exception:
                messages.error(request, "Monto inválido.")
                return redirect("agregar_rubro", lot_id=lot.id)

            fee = LotFee.objects.create(
                lot=lot,
                legal_fee_id=legal_fee_id or None,
                concepto=concepto,
                monto=monto_dec,
                notas=notas,
                creado_por=request.user,
            )
            messages.success(request, f"Rubro '{fee.concepto}' agregado a {lot}.")
            return redirect("modulo_legal")

    legal_fees = LegalFee.objects.filter(active=True).order_by("name")
    return render(request, "gerente/agregar_rubro.html", {"lot": lot, "legal_fees": legal_fees})


@login_required
def crear_rubro_legal(request):
    if not _es_gerente_o_admin(request.user):
        raise PermissionDenied

    if request.method == "POST":
        name = request.POST.get("name", "").strip()
        amount = request.POST.get("amount", "").strip()
        aplicar = request.POST.get("aplicar_a_todos") == "on"

        if not name or not amount:
            messages.error(request, "Nombre y monto son obligatorios.")
        else:
            try:
                amount_dec = Decimal(amount.replace(",", ".")).quantize(Decimal("0.01"))
            except Exception:
                messages.error(request, "Monto inválido.")
                return redirect("crear_rubro_legal")

            lf = LegalFee.objects.create(
                name=name,
                amount=amount_dec,
                aplicar_a_todos=aplicar,
                active=True,
            )
            if aplicar:
                creados = aplicar_rubro_a_todos(lf)
                messages.success(request, f"Rubro '{name}' creado y aplicado a {creados} terreno(s).")
            else:
                messages.success(request, f"Rubro '{name}' creado en el catálogo.")
            return redirect("modulo_legal")

    return render(request, "gerente/crear_rubro.html")


def aplicar_rubro_a_todos(legal_fee):
    lotes_vendidos = Lot.objects.filter(sales__isnull=False).distinct()
    creados = 0
    for lot in lotes_vendidos:
        if not LotFee.objects.filter(lot=lot, legal_fee=legal_fee).exists():
            LotFee.objects.create(
                lot=lot,
                legal_fee=legal_fee,
                concepto=legal_fee.name,
                monto=legal_fee.amount,
                cobrado=False,
            )
            creados += 1
    return creados


@login_required
def editar_monto_fee(request, fee_id):
    if not _es_gerente_o_admin(request.user):
        raise PermissionDenied

    fee = get_object_or_404(LotFee, pk=fee_id)

    if request.method == "POST":
        monto = request.POST.get("monto", "").strip()
        if not monto:
            messages.error(request, "El monto es obligatorio.")
        else:
            try:
                fee.monto = Decimal(monto.replace(",", ".")).quantize(Decimal("0.01"))
                fee.save()
                messages.success(request, f"Monto de '{fee.concepto}' actualizado a ${fee.monto}.")
                return redirect("modulo_legal")
            except Exception:
                messages.error(request, "Monto inválido.")

    return render(request, "gerente/editar_monto.html", {"fee": fee})
# Módulo legal: vistas para el abogado (Gerente)