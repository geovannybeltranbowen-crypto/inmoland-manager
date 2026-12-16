from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.contrib.auth.models import User
from django.db.models import Count, Q
from django.utils import timezone
from datetime import datetime, timedelta
from auditlog.models import LogEntry


def _es_gerente_o_admin(user):
    return user.is_superuser or user.groups.filter(name="Gerente").exists()


@login_required
def auditoria(request):
    """
    Panel de auditoría: solo Gerente y Administrador.
    Muestra resumen por usuario + tabla detallada con filtros.
    """
    if not _es_gerente_o_admin(request.user):
        raise PermissionDenied("No tienes permiso para ver la auditoría.")

    # ─── Filtros ───────────────────────────────────────────
    filtro_usuario = request.GET.get("usuario", "").strip()
    filtro_accion = request.GET.get("accion", "").strip()
    filtro_modelo = request.GET.get("modelo", "").strip()
    filtro_desde = request.GET.get("desde", "").strip()
    filtro_hasta = request.GET.get("hasta", "").strip()

    logs = LogEntry.objects.select_related("actor", "content_type").order_by("-timestamp")

    if filtro_usuario:
        logs = logs.filter(actor__username__icontains=filtro_usuario)
    if filtro_accion:
        logs = logs.filter(action=int(filtro_accion))
    if filtro_modelo:
        logs = logs.filter(content_type__model=filtro_modelo.lower())
    if filtro_desde:
        try:
            d = datetime.strptime(filtro_desde, "%Y-%m-%d").date()
            logs = logs.filter(timestamp__date__gte=d)
        except ValueError:
            pass
    if filtro_hasta:
        try:
            h = datetime.strptime(filtro_hasta, "%Y-%m-%d").date()
            logs = logs.filter(timestamp__date__lte=h)
        except ValueError:
            pass

    # ─── Resumen por usuario ───────────────────────────────
    resumen_usuarios = (
        logs.values("actor__username", "actor__first_name", "actor__last_name")
        .annotate(
            total=Count("id"),
            creaciones=Count("id", filter=Q(action=0)),
            modificaciones=Count("id", filter=Q(action=1)),
            eliminaciones=Count("id", filter=Q(action=2)),
        )
        .order_by("-total")
    )

    # ─── Datos para los filtros ────────────────────────────
    usuarios = User.objects.filter(
        id__in=LogEntry.objects.values_list("actor_id", flat=True).distinct()
    ).order_by("username")

    # Modelos disponibles en el log
    modelos = (
        LogEntry.objects.values_list("content_type__model", flat=True)
        .distinct()
        .order_by("content_type__model")
    )

    # ─── Totales para tarjetas ─────────────────────────────
    total_logs = logs.count()
    total_creaciones = logs.filter(action=0).count()
    total_modificaciones = logs.filter(action=1).count()
    total_eliminaciones = logs.filter(action=2).count()
    usuarios_activos = logs.values("actor").distinct().count()

    # ─── Tabla detallada (limitada a 500) ──────────────────
    logs_tabla = logs[:500]

    contexto = {
        "logs": logs_tabla,
        "resumen_usuarios": resumen_usuarios,
        "usuarios": usuarios,
        "modelos": modelos,
        "filtro_usuario": filtro_usuario,
        "filtro_accion": filtro_accion,
        "filtro_modelo": filtro_modelo,
        "filtro_desde": filtro_desde,
        "filtro_hasta": filtro_hasta,
        "total_logs": total_logs,
        "total_creaciones": total_creaciones,
        "total_modificaciones": total_modificaciones,
        "total_eliminaciones": total_eliminaciones,
        "usuarios_activos": usuarios_activos,
    }
    return render(request, "core/auditoria.html", contexto)