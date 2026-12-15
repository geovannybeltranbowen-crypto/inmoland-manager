from django.contrib.auth.models import Group, Permission
from django.contrib.contenttypes.models import ContentType


def crear_grupos():
    """
    Crea los 5 grupos con sus permisos.
    Ejecutar UNA vez:  python manage.py shell
    Luego:             from core.roles import crear_grupos; crear_grupos()
    """

    # ─── 1. ADMINISTRADOR DE AGENCIA ────────────────────────
    grupo_agencia, _ = Group.objects.get_or_create(name="Administrador de Agencia")

    # Modelos que puede ver/crear/editar
    modelos_agencia = [
        "project", "lot", "client", "sale", "payment",
        "installment", "commission", "promise", "legalfee",
        "block", "projectplan", "lotgeometry",
    ]
    for modelo in modelos_agencia:
        try:
            ct = ContentType.objects.get(app_label="core", model=modelo)
            for accion in ["add", "change", "view"]:
                try:
                    perm = Permission.objects.get(content_type=ct, codename=f"{accion}_{modelo}")
                    grupo_agencia.permissions.add(perm)
                except Permission.DoesNotExist:
                    pass
        except ContentType.DoesNotExist:
            print(f"⚠️ Modelo core.{modelo} no existe, se salta")

    # ─── 2. GERENTE ─────────────────────────────────────────
    grupo_gerente, _ = Group.objects.get_or_create(name="Gerente")
    # Hereda TODOS los permisos de Administrador de Agencia
    grupo_gerente.permissions.set(grupo_agencia.permissions.all())

    # Permisos de usuarios (crear, ver, cambiar)
    ct_user = ContentType.objects.get(app_label="auth", model="user")
    for accion in ["add", "change", "view"]:
        try:
            perm = Permission.objects.get(content_type=ct_user, codename=f"{accion}_user")
            grupo_gerente.permissions.add(perm)
        except Permission.DoesNotExist:
            pass

    # Permisos de borrar pagos, lotes, ventas, clientes (modificaciones graves)
    for modelo in ["payment", "lot", "sale", "client", "installment"]:
        try:
            ct = ContentType.objects.get(app_label="core", model=modelo)
            for accion in ["delete"]:
                try:
                    perm = Permission.objects.get(content_type=ct, codename=f"{accion}_{modelo}")
                    grupo_gerente.permissions.add(perm)
                except Permission.DoesNotExist:
                    pass
        except ContentType.DoesNotExist:
            pass

    # ─── 3. VENDEDOR ────────────────────────────────────────
    grupo_vendedor, _ = Group.objects.get_or_create(name="Vendedor")
    # Permisos básicos: ver lotes, crear reservas/ventas, ver clientes
    modelos_vendedor = {
        "lot": ["view"],
        "client": ["view", "add"],
        "sale": ["view", "add", "change"],
        "commission": ["view"],
    }
    for modelo, acciones in modelos_vendedor.items():
        try:
            ct = ContentType.objects.get(app_label="core", model=modelo)
            for accion in acciones:
                try:
                    perm = Permission.objects.get(content_type=ct, codename=f"{accion}_{modelo}")
                    grupo_vendedor.permissions.add(perm)
                except Permission.DoesNotExist:
                    pass
        except ContentType.DoesNotExist:
            pass

    # ─── 4. COBRANZA ────────────────────────────────────────
    grupo_cobranza, _ = Group.objects.get_or_create(name="Cobranza")
    modelos_cobranza = {
        "installment": ["view", "change"],
        "payment": ["view", "add", "change"],
        "sale": ["view"],
    }
    for modelo, acciones in modelos_cobranza.items():
        try:
            ct = ContentType.objects.get(app_label="core", model=modelo)
            for accion in acciones:
                try:
                    perm = Permission.objects.get(content_type=ct, codename=f"{accion}_{modelo}")
                    grupo_cobranza.permissions.add(perm)
                except Permission.DoesNotExist:
                    pass
        except ContentType.DoesNotExist:
            pass

    print("✅ Grupos creados/actualizados: Administrador de Agencia, Gerente, Vendedor, Cobranza")
    print("   (El Administrador es superusuario, no necesita grupo)")