from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.utils import timezone
from django.core.exceptions import PermissionDenied
from .models import SolicitudCambio


def _es_gerente_o_admin(user):
    return user.is_superuser or user.groups.filter(name="Gerente").exists()


@login_required
def bandeja_solicitudes(request):
    """Bandeja del Gerente: ver solicitudes pendientes y aprobar/rechazar."""
    if not _es_gerente_o_admin(request.user):
        raise PermissionDenied("Solo el Gerente o Administrador puede ver las solicitudes.")

    pendientes = SolicitudCambio.objects.filter(estado="pendiente").select_related("solicitado_por")
    resueltas = SolicitudCambio.objects.exclude(estado="pendiente").select_related("solicitado_por", "aprobado_por")[:50]

    return render(request, "gerente/solicitudes.html", {
        "pendientes": pendientes,
        "resueltas": resueltas,
    })


@login_required
def aprobar_solicitud(request, solicitud_id):
    """Aprobar una solicitud (1 clic)."""
    if not _es_gerente_o_admin(request.user):
        raise PermissionDenied

    sol = get_object_or_404(SolicitudCambio, pk=solicitud_id, estado="pendiente")
    sol.estado = "aprobada"
    sol.aprobado_por = request.user
    sol.fecha_respuesta = timezone.now()
    sol.save()
    messages.success(request, f"Solicitud #{sol.id} aprobada. (La acción real se ejecuta en la Fase 3)")
    return redirect("bandeja_solicitudes")


@login_required
def rechazar_solicitud(request, solicitud_id):
    """Rechazar una solicitud (1 clic)."""
    if not _es_gerente_o_admin(request.user):
        raise PermissionDenied

    sol = get_object_or_404(SolicitudCambio, pk=solicitud_id, estado="pendiente")
    sol.estado = "rechazada"
    sol.aprobado_por = request.user
    sol.fecha_respuesta = timezone.now()
    sol.save()
    messages.info(request, f"Solicitud #{sol.id} rechazada.")
    return redirect("bandeja_solicitudes")