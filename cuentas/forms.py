from django import forms
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm

from .models import Usuario


class RegistroForm(UserCreationForm):
    """Registro con nombre, correo y contraseña (se escribe dos veces)."""

    class Meta:
        model = Usuario
        fields = ("nombre", "email")
        labels = {"nombre": "Nombre", "email": "Correo electrónico"}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["nombre"].widget.attrs.update(
            {"autofocus": True, "autocomplete": "name", "minlength": 2, "placeholder": "Tu nombre"}
        )
        self.fields["email"].widget.attrs.update(
            {"autocomplete": "email", "placeholder": "correo@ejemplo.com"}
        )
        self.fields["password1"].label = "Contraseña"
        self.fields["password2"].label = "Confirmar contraseña"
        self.fields["password1"].widget.attrs.update({"minlength": 8})
        self.fields["password2"].widget.attrs.update({"minlength": 8})

    def clean_nombre(self):
        nombre = self.cleaned_data["nombre"].strip()
        if len(nombre) < 2:
            raise forms.ValidationError("El nombre debe tener al menos 2 caracteres.")
        return nombre

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        if Usuario.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("Ya existe una cuenta con este correo electrónico.")
        return email


class LoginForm(AuthenticationForm):
    """Inicio de sesión con correo electrónico y contraseña."""

    username = forms.EmailField(
        label="Correo electrónico",
        widget=forms.EmailInput(attrs={"autofocus": True, "autocomplete": "email"}),
    )
    password = forms.CharField(
        label="Contraseña",
        strip=False,
        widget=forms.PasswordInput(attrs={"autocomplete": "current-password"}),
    )
    error_messages = {
        "invalid_login": "Correo o contraseña incorrectos. Revisa tus datos e inténtalo de nuevo.",
        "inactive": "Esta cuenta está desactivada.",
    }
