"""
Modelos del torneo: Peleador, Duelo y Resultado.

Relaciones:
  Peleador 1 ──< Duelo (como peleador_1)      un peleador puede estar en muchos duelos
  Peleador 1 ──< Duelo (como peleador_2)
  Duelo    1 ──  Resultado (uno a uno)         un duelo tiene como máximo un resultado
  Peleador 1 ──< Resultado (como ganador)
El usuario que administra (app «cuentas») NO es un Peleador: son entidades distintas.
"""
import datetime

from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models, transaction
from django.db.models.functions import Lower
from django.urls import reverse
from django.utils import timezone


class Peleador(models.Model):
    class Categoria(models.TextChoices):
        BAJA = "baja", "Clase baja"
        MEDIA = "media", "Clase media"
        ALTA = "alta", "Clase alta"
        ELITE = "elite", "Clase élite"

    class Experiencia(models.TextChoices):
        PRINCIPIANTE = "principiante", "Principiante"
        INTERMEDIO = "intermedio", "Intermedio"
        AVANZADO = "avanzado", "Avanzado"
        MAESTRO = "maestro", "Maestro"

    class Estado(models.TextChoices):
        ACTIVO = "activo", "Activo"
        INACTIVO = "inactivo", "Inactivo"

    nombre = models.CharField("nombre", max_length=100)
    alias = models.CharField("alias o nombre de combate", max_length=100)
    universo = models.CharField("universo o planeta de procedencia", max_length=100)
    raza = models.CharField("raza o especie", max_length=60)
    edad = models.PositiveIntegerField(
        "edad", validators=[MinValueValidator(1), MaxValueValidator(10000)]
    )
    categoria = models.CharField("categoría de combate", max_length=10, choices=Categoria.choices)
    experiencia = models.CharField("nivel de experiencia", max_length=15, choices=Experiencia.choices)
    estado = models.CharField(
        "estado de participación", max_length=10, choices=Estado.choices, default=Estado.ACTIVO
    )
    creado_en = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["nombre"]
        verbose_name = "peleador"
        verbose_name_plural = "peleadores"
        constraints = [
            # Dos peleadores no pueden tener el mismo alias (sin distinguir mayúsculas).
            models.UniqueConstraint(
                Lower("alias"), name="alias_unico_ci",
                violation_error_message="Ya existe un peleador con ese alias.",
            ),
        ]

    def __str__(self):
        return f"{self.nombre} («{self.alias}»)"

    def get_absolute_url(self):
        return reverse("torneo:peleador_detalle", args=[self.pk])

    @property
    def activo(self):
        return self.estado == self.Estado.ACTIVO

    def duelos(self):
        """Todos los duelos donde participa (como peleador 1 o 2)."""
        return Duelo.objects.filter(models.Q(peleador_1=self) | models.Q(peleador_2=self))

    def duelos_pendientes(self):
        return self.duelos().filter(estado__in=[Duelo.Estado.PROGRAMADO, Duelo.Estado.EN_CURSO])


class Duelo(models.Model):
    class Ronda(models.TextChoices):
        ELIMINATORIA = "eliminatoria", "Eliminatoria"
        OCTAVOS = "octavos", "Octavos de final"
        CUARTOS = "cuartos", "Cuartos de final"
        SEMIFINAL = "semifinal", "Semifinal"
        FINAL = "final", "Final"

    class Estado(models.TextChoices):
        PROGRAMADO = "programado", "Programado"
        EN_CURSO = "en_curso", "En curso"
        FINALIZADO = "finalizado", "Finalizado"
        CANCELADO = "cancelado", "Cancelado"

    # PROTECT: no se puede borrar un peleador que tiene duelos (se conserva el historial).
    peleador_1 = models.ForeignKey(
        Peleador, on_delete=models.PROTECT, related_name="duelos_como_peleador_1",
        verbose_name="peleador 1",
    )
    peleador_2 = models.ForeignKey(
        Peleador, on_delete=models.PROTECT, related_name="duelos_como_peleador_2",
        verbose_name="peleador 2",
    )
    fecha = models.DateField("fecha del combate")
    hora = models.TimeField("hora del combate")
    arena = models.CharField("lugar o arena", max_length=100)
    ronda = models.CharField("ronda del torneo", max_length=15, choices=Ronda.choices)
    estado = models.CharField(
        "estado del duelo", max_length=12, choices=Estado.choices, default=Estado.PROGRAMADO
    )
    creado_en = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["fecha", "hora"]
        verbose_name = "duelo"
        verbose_name_plural = "duelos"
        constraints = [
            models.CheckConstraint(
                condition=~models.Q(peleador_1=models.F("peleador_2")),
                name="duelo_peleadores_distintos",
                violation_error_message="Un peleador no puede pelear contra sí mismo.",
            ),
        ]

    def __str__(self):
        return f"{self.peleador_1.alias} vs {self.peleador_2.alias} ({self.get_ronda_display()})"

    def get_absolute_url(self):
        return reverse("torneo:duelo_detalle", args=[self.pk])

    def clean(self):
        if self.peleador_1_id and self.peleador_1_id == self.peleador_2_id:
            raise ValidationError({"peleador_2": "Un peleador no puede pelear contra sí mismo."})

    @property
    def fecha_hora(self):
        return timezone.make_aware(datetime.datetime.combine(self.fecha, self.hora))

    @property
    def es_proximo(self):
        """Programado y aún no ha llegado su fecha/hora."""
        return self.estado == self.Estado.PROGRAMADO and self.fecha_hora >= timezone.now()

    @property
    def esta_concluido(self):
        return self.estado == self.Estado.FINALIZADO

    @property
    def participantes_ids(self):
        return (self.peleador_1_id, self.peleador_2_id)

    @property
    def tiene_resultado(self):
        return hasattr(self, "resultado")


class Resultado(models.Model):
    class TipoVictoria(models.TextChoices):
        RENDICION = "rendicion", "Rendición"
        NOCAUT = "nocaut", "Nocaut"
        DECISION = "decision", "Decisión del juez"

    duelo = models.OneToOneField(
        Duelo, on_delete=models.CASCADE, related_name="resultado", verbose_name="duelo"
    )
    ganador = models.ForeignKey(
        Peleador, on_delete=models.PROTECT, related_name="victorias", verbose_name="peleador ganador"
    )
    tipo_victoria = models.CharField("tipo de victoria", max_length=10, choices=TipoVictoria.choices)
    duracion_minutos = models.PositiveSmallIntegerField(
        "duración (minutos)", validators=[MinValueValidator(1), MaxValueValidator(600)]
    )
    observaciones = models.TextField("observaciones", blank=True, max_length=1000)
    registrado_en = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-duelo__fecha", "-duelo__hora"]
        verbose_name = "resultado"
        verbose_name_plural = "resultados"

    def __str__(self):
        return f"Resultado de {self.duelo}: gana {self.ganador.alias}"

    def get_absolute_url(self):
        return reverse("torneo:duelo_detalle", args=[self.duelo_id])

    @property
    def perdedor(self):
        d = self.duelo
        return d.peleador_2 if self.ganador_id == d.peleador_1_id else d.peleador_1

    def clean(self):
        """Reglas de negocio que dependen de varios campos."""
        if not self.duelo_id:
            return
        if self.duelo.estado == Duelo.Estado.CANCELADO:
            raise ValidationError("No se puede registrar un resultado para un duelo cancelado.")
        if self.ganador_id and self.ganador_id not in self.duelo.participantes_ids:
            raise ValidationError(
                {"ganador": "El ganador debe ser uno de los dos peleadores de este duelo."}
            )

    def save(self, *args, **kwargs):
        # Registrar un resultado cierra el duelo: lo dejamos «finalizado» en la misma transacción.
        with transaction.atomic():
            super().save(*args, **kwargs)
            if self.duelo.estado != Duelo.Estado.FINALIZADO:
                self.duelo.estado = Duelo.Estado.FINALIZADO
                self.duelo.save(update_fields=["estado"])

    def delete(self, *args, **kwargs):
        # Si se elimina el resultado, el duelo vuelve a estar programado.
        with transaction.atomic():
            duelo = self.duelo
            resultado = super().delete(*args, **kwargs)
            duelo.estado = Duelo.Estado.PROGRAMADO
            duelo.save(update_fields=["estado"])
        return resultado
