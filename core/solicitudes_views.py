from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.utils import timezone
from django.core.exceptions import PermissionDenied
from django.http import HttpResponseRedirect
from .models import SolicitudCambio, Payment, Sale, Lot, Client
from .permisos import es_gerente_o_admin


@login_required
def bandeja_solicitudes(request):
    """Bandeja del Gerente: ver solicitudes pendientes y aprobar/rechazar."""
    if not es_gerente_o_admin(request.user):
        raise PermissionDenied("Solo el Gerente o Administrador puede ver las solicitudes.")

    pendientes = SolicitudCambio.objects.filter(estado="pendiente").select_related("solicitado_por")
    resueltas = SolicitudCambio.objects.exclude(estado="pendiente").select_related("solicitado_por", "aprobado_por")[:50]

    return render(request, "gerente/solicitudes.html", {
        "pendientes": pendientes,
        "resueltas": resueltas,
    })


@login_required
def aprobar_solicitud(request, solicitud_id):
    """Aprobar una solicitud y EJECUTAR la acción real."""
    if not es_gerente_o_admin(request.user):
        raise PermissionDenied

    sol = get_object_or_404(SolicitudCambio, pk=solicitud_id, estado="pendiente")

    try:
        if sol.accion == "delete":
            modelo = sol.modelo.lower()
            if modelo == "payment":
                Payment.objects.filter(pk=sol.objeto_id).delete()
            elif modelo == "sale":
                sale = Sale.objects.filter(pk=sol.objeto_id).first()
                if sale:
                    sale.delete()
            elif modelo == "lot":
                Lot.objects.filter(pk=sol.objeto_id).delete()
            elif modelo == "client":
                Client.objects.filter(pk=sol.objeto_id).delete()
        elif sol.accion == "modify":
            pass  # pendiente de implementar
    except Exception as e:
        messages.error(request, f"Error al ejecutar la acción: {e}")
        return redirect("bandeja_solicitudes")

    sol.estado = "aprobada"
    sol.aprobado_por = request.user
    sol.fecha_respuesta = timezone.now()
    sol.save()
    messages.success(request, f"Solicitud #{sol.id} aprobada y acción ejecutada.")
    return redirect("bandeja_solicitudes")


@login_required
def rechazar_solicitud(request, solicitud_id):
    """Rechazar una solicitud (1 clic)."""
    if not es_gerente_o_admin(request.user):
        raise PermissionDenied

    sol = get_object_or_404(SolicitudCambio, pk=solicitud_id, estado="pendiente")
    sol.estado = "rechazada"
    sol.aprobado_por = request.user
    sol.fecha_respuesta = timezone.now()
    sol.save()
    messages.info(request, f"Solicitud #{sol.id} rechazada.")
    return redirect("bandeja_solicitudes")


@login_required
def solicitar_eliminacion(request):
    """Formulario para que Admin de Agencia explique el motivo."""
    modelo = request.GET.get("modelo", "").strip()
    ids = request.GET.get("ids", "").strip()

    if not modelo or not ids:
        messages.error(request, "Faltan datos.")
        return redirect("admin:index")

    if request.method == "POST":
        motivo = request.POST.get("motivo", "").strip()
        if not motivo:
            messages.error(request, "Debes escribir un motivo.")
        else:
            for obj_id in ids.split(","):
                SolicitudCambio.objects.create(
                    modelo=modelo.capitalize(),
                    objeto_id=int(obj_id),
                    accion="delete",
                    motivo=motivo,
                    solicitado_por=request.user,
                    estado="pendiente",
                )
            messages.success(request, "Solicitud enviada a Gerencia.")
            return redirect("admin:index")

    return render(request, "gerente/solicitar_eliminacion.html", {
        "modelo": modelo,
        "ids": ids,
    })

@login_required
def mis_solicitudes(request):
    """Página para que cualquier usuario vea SUS propias solicitudes."""
    solicitudes = SolicitudCambio.objects.filter(
        solicitado_por=request.user
    ).order_by("-fecha_solicitud")

    return render(request, "gerente/mis_solicitudes.html", {
        "solicitudes": solicitudes,
    })