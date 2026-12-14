from django.conf import settings
from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.views import LoginView, LogoutView
from django.shortcuts import redirect
from django.urls import reverse_lazy
from django.views.generic import CreateView

from .forms import LoginForm, RegistroForm
from .roles import obtener_grupo_organizadores


class RegistroView(CreateView):
    form_class = RegistroForm
    template_name = "cuentas/registro.html"
    success_url = reverse_lazy("torneo:inicio")

    def dispatch(self, request, *args, **kwargs):
        if request.user.is_authenticated:
            return redirect("torneo:inicio")
        return super().dispatch(request, *args, **kwargs)

    def form_valid(self, form):
        usuario = form.save()
        if settings.REGISTRO_ASIGNA_ORGANIZADOR:
            usuario.groups.add(obtener_grupo_organizadores())
        login(self.request, usuario, backend="django.contrib.auth.backends.ModelBackend")
        messages.success(self.request, f"¡Bienvenido, {usuario.get_short_name()}! Tu cuenta fue creada.")
        return redirect(self.success_url)


class IniciarSesionView(LoginView):
    form_class = LoginForm
    template_name = "cuentas/login.html"
    redirect_authenticated_user = True

    def form_valid(self, form):
        messages.success(self.request, f"Sesión iniciada. ¡Hola, {form.get_user().get_short_name()}!")
        return super().form_valid(form)


class CerrarSesionView(LogoutView):
    """Cierra la sesión. Django exige POST para cerrar sesión (evita ataques CSRF)."""

    def post(self, request, *args, **kwargs):
        messages.info(request, "Cerraste sesión correctamente.")
        return super().post(request, *args, **kwargs)
