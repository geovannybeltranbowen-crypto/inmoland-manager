from .models import SolicitudCambio


def solicitudes_pendientes(request):
    if request.user.is_authenticated and (
        request.user.is_superuser or request.user.groups.filter(name="Gerente").exists()
    ):
        count = SolicitudCambio.objects.filter(estado="pendiente").count()
        return {"solicitudes_pendientes_count": count}
    return {"solicitudes_pendientes_count": 0}