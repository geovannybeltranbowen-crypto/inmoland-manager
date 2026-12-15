from django.core.exceptions import PermissionDenied


def es_gerente_o_admin(user):
    """True si es superusuario o pertenece al grupo Gerente."""
    return user.is_superuser or user.groups.filter(name="Gerente").exists()


def es_admin_agencia(user):
    """True si pertenece al grupo Administrador de Agencia."""
    return user.groups.filter(name="Administrador de Agencia").exists()


def puede_borrar_directo(user):
    """Solo Gerente y Admin pueden borrar directamente."""
    return es_gerente_o_admin(user)