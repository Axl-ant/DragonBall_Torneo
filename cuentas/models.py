"""Modelo de usuario propio: se inicia sesión con el correo electrónico."""
from django.contrib.auth.base_user import AbstractBaseUser, BaseUserManager
from django.contrib.auth.models import PermissionsMixin
from django.db import models
from django.utils import timezone


class UsuarioManager(BaseUserManager):
    use_in_migrations = True

    def get_by_natural_key(self, email):
        # Login sin distinguir mayúsculas/minúsculas en el correo.
        return self.get(email__iexact=email)

    def _crear(self, email, nombre, password, **extra):
        if not email:
            raise ValueError("El correo electrónico es obligatorio.")
        usuario = self.model(email=self.normalize_email(email).lower(), nombre=nombre, **extra)
        usuario.set_password(password)  # la contraseña se guarda con hash, nunca en texto plano
        usuario.save(using=self._db)
        return usuario

    def create_user(self, email, nombre, password=None, **extra):
        extra.setdefault("is_staff", False)
        extra.setdefault("is_superuser", False)
        return self._crear(email, nombre, password, **extra)

    def create_superuser(self, email, nombre, password=None, **extra):
        extra.setdefault("is_staff", True)
        extra.setdefault("is_superuser", True)
        return self._crear(email, nombre, password, **extra)


class Usuario(AbstractBaseUser, PermissionsMixin):
    """Persona que administra el sistema (distinta de un Peleador)."""

    nombre = models.CharField("nombre", max_length=100)
    email = models.EmailField("correo electrónico", unique=True)
    is_active = models.BooleanField("activo", default=True)
    is_staff = models.BooleanField("acceso al panel /admin", default=False)
    date_joined = models.DateTimeField("fecha de registro", default=timezone.now)

    objects = UsuarioManager()

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["nombre"]

    class Meta:
        verbose_name = "usuario"
        verbose_name_plural = "usuarios"

    def __str__(self):
        return f"{self.nombre} <{self.email}>"

    def get_full_name(self):
        return self.nombre

    def get_short_name(self):
        return self.nombre.split(" ")[0]
