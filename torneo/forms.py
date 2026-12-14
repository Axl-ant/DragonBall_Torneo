"""
Formularios con validación en dos capas:
  * Cliente (navegador): atributos HTML5 (required, min, max, type=date/time...) y static/js/app.js.
  * Servidor (Django): ``clean_<campo>`` y ``clean()``; es la validación que de verdad cuenta,
    porque la del navegador puede saltarse.
"""
import datetime

from django import forms
from django.db.models import Q
from django.utils import timezone

from .models import Duelo, Peleador, Resultado


class PeleadorForm(forms.ModelForm):
    class Meta:
        model = Peleador
        fields = [
            "nombre", "alias", "universo", "raza", "edad",
            "categoria", "experiencia", "estado",
        ]
        widgets = {
            "edad": forms.NumberInput(attrs={"min": 1, "max": 10000}),
            "nombre": forms.TextInput(attrs={"minlength": 2, "autofocus": True}),
            "alias": forms.TextInput(attrs={"minlength": 2}),
        }

    def clean_nombre(self):
        nombre = self.cleaned_data["nombre"].strip()
        if len(nombre) < 2:
            raise forms.ValidationError("El nombre debe tener al menos 2 caracteres.")
        return nombre

    def clean_alias(self):
        alias = self.cleaned_data["alias"].strip()
        if len(alias) < 2:
            raise forms.ValidationError("El alias debe tener al menos 2 caracteres.")
        repetido = Peleador.objects.filter(alias__iexact=alias).exclude(pk=self.instance.pk)
        if repetido.exists():
            raise forms.ValidationError("Ya existe un peleador con ese alias.")
        return alias

    def clean(self):
        datos = super().clean()
        # No se puede dejar inactivo a quien aún tiene duelos pendientes.
        if (
            self.instance.pk
            and datos.get("estado") == Peleador.Estado.INACTIVO
            and self.instance.duelos_pendientes().exists()
        ):
            self.add_error(
                "estado",
                "Este peleador tiene duelos programados o en curso. "
                "Cancélalos o reasígnalos antes de darlo de baja.",
            )
        return datos


class DueloForm(forms.ModelForm):
    class Meta:
        model = Duelo
        fields = ["peleador_1", "peleador_2", "fecha", "hora", "arena", "ronda", "estado"]
        widgets = {
            "fecha": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
            "hora": forms.TimeInput(attrs={"type": "time"}, format="%H:%M"),
            "arena": forms.TextInput(attrs={"minlength": 3}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Solo se pueden elegir peleadores activos (más los que ya estaban en este duelo al editar).
        actuales = []
        if self.instance.pk:
            actuales = [self.instance.peleador_1_id, self.instance.peleador_2_id]
        disponibles = Peleador.objects.filter(
            Q(estado=Peleador.Estado.ACTIVO) | Q(pk__in=actuales)
        )
        self.fields["peleador_1"].queryset = disponibles
        self.fields["peleador_2"].queryset = disponibles

    def clean_arena(self):
        arena = self.cleaned_data["arena"].strip()
        if len(arena) < 3:
            raise forms.ValidationError("Indica el nombre de la arena (mínimo 3 caracteres).")
        return arena

    def clean(self):
        datos = super().clean()
        p1, p2 = datos.get("peleador_1"), datos.get("peleador_2")
        fecha, hora, estado = datos.get("fecha"), datos.get("hora"), datos.get("estado")

        if p1 and p2 and p1 == p2:
            self.add_error("peleador_2", "Un peleador no puede pelear contra sí mismo.")

        # Un duelo programado nuevo (o con fecha cambiada) no puede quedar en el pasado.
        if fecha and hora and estado == Duelo.Estado.PROGRAMADO:
            cambio = not self.instance.pk or {"fecha", "hora", "estado"} & set(self.changed_data)
            if cambio:
                momento = timezone.make_aware(datetime.datetime.combine(fecha, hora))
                if momento < timezone.now():
                    self.add_error("fecha", "La fecha y hora de un duelo programado no pueden estar en el pasado.")

        # Un peleador no puede estar en dos duelos a la misma fecha y hora.
        if p1 and p2 and p1 != p2 and fecha and hora and estado != Duelo.Estado.CANCELADO:
            choques = (
                Duelo.objects.filter(fecha=fecha, hora=hora)
                .exclude(estado=Duelo.Estado.CANCELADO)
                .filter(
                    Q(peleador_1__in=[p1, p2]) | Q(peleador_2__in=[p1, p2])
                )
                .exclude(pk=self.instance.pk)
            )
            if choques.exists():
                self.add_error(
                    None,
                    "Alguno de los peleadores ya tiene otro duelo a esa misma fecha y hora.",
                )

        # Coherencia entre el estado y el resultado registrado.
        if estado and self.instance.pk:
            tiene = Resultado.objects.filter(duelo=self.instance).exists()
            if tiene and estado != Duelo.Estado.FINALIZADO:
                self.add_error(
                    "estado",
                    "Este duelo ya tiene un resultado registrado: elimina el resultado "
                    "antes de cambiar el estado.",
                )
            if tiene and p1 and p2:
                ganador_id = self.instance.resultado.ganador_id
                if ganador_id not in (p1.pk, p2.pk):
                    self.add_error(
                        None,
                        "No puedes cambiar los peleadores: el ganador registrado ya no participaría.",
                    )
        if estado == Duelo.Estado.FINALIZADO and not (
            self.instance.pk and Resultado.objects.filter(duelo=self.instance).exists()
        ):
            self.add_error(
                "estado",
                "Un duelo pasa a «finalizado» al registrar su resultado, no se puede elegir a mano.",
            )
        return datos


class ResultadoForm(forms.ModelForm):
    """El duelo no se elige en el formulario: viene de la URL (ver ResultadoCrearView)."""

    class Meta:
        model = Resultado
        fields = ["ganador", "tipo_victoria", "duracion_minutos", "observaciones"]
        widgets = {
            "duracion_minutos": forms.NumberInput(attrs={"min": 1, "max": 600}),
            "observaciones": forms.Textarea(attrs={"rows": 4, "maxlength": 1000}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        duelo = self.instance.duelo
        # Solo aparecen los dos contendientes como posibles ganadores.
        self.fields["ganador"].queryset = Peleador.objects.filter(
            pk__in=[duelo.peleador_1_id, duelo.peleador_2_id]
        )
        self.fields["ganador"].empty_label = "— Elige al ganador —"
