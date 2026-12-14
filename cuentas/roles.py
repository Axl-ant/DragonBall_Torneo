"""Roles del sistema basados en grupos y permisos de Django."""
from django.contrib.auth.models import Group, Permission

NOMBRE_GRUPO_ORGANIZADORES = "Organizadores"


def obtener_grupo_organizadores():
    """Devuelve el grupo «Organizadores» (lo crea si no existe) con todos los
    permisos de la app ``torneo`` (añadir, cambiar, eliminar y ver)."""
    grupo, _ = Group.objects.get_or_create(name=NOMBRE_GRUPO_ORGANIZADORES)
    permisos = Permission.objects.filter(content_type__app_label="torneo")
    grupo.permissions.set(permisos)
    return grupo
