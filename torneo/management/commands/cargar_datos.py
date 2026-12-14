"""Carga datos de demostración: peleadores, duelos, resultados y un usuario organizador.

Uso:  python manage.py cargar_datos
Es idempotente: si ya existen los datos, no los duplica.
"""
import datetime

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.utils import timezone

from cuentas.roles import obtener_grupo_organizadores
from torneo.models import Duelo, Peleador, Resultado

PELEADORES = [
    # nombre, alias, universo, raza, edad, categoría, experiencia, estado
    ("Son Goku", "Kakarotto", "Universo 7 · Planeta Vegeta", "Saiyajin", 41, "elite", "maestro", "activo"),
    ("Vegeta IV", "Príncipe Saiyajin", "Universo 7 · Planeta Vegeta", "Saiyajin", 44, "elite", "maestro", "activo"),
    ("Piccolo", "El Namekiano", "Universo 7 · Planeta Namek", "Namekiano", 48, "alta", "maestro", "activo"),
    ("Son Gohan", "Gran Saiyaman", "Universo 7 · Tierra", "Mestizo (Saiyajin/Humano)", 27, "alta", "avanzado", "activo"),
    ("Krilin", "El Monje Calvo", "Universo 7 · Tierra", "Humano", 42, "media", "avanzado", "activo"),
    ("Trunks", "Espadachín del Futuro", "Universo 7 · Tierra (línea futura)", "Mestizo (Saiyajin/Humano)", 24, "alta", "intermedio", "activo"),
    ("Yamcha", "Lobo del Desierto", "Universo 7 · Tierra", "Humano", 44, "media", "avanzado", "activo"),
    ("Ten Shin Han", "Maestro de las Tres Miradas", "Universo 7 · Tierra", "Humano (tres ojos)", 43, "alta", "maestro", "activo"),
    ("Freezer", "Emperador del Mal", "Universo 7 · Planeta Freezer 79", "Raza de Freezer", 60, "elite", "maestro", "inactivo"),
]


class Command(BaseCommand):
    help = "Carga datos de demostración del torneo."

    def handle(self, *args, **opciones):
        Usuario = get_user_model()
        grupo = obtener_grupo_organizadores()
        if not Usuario.objects.filter(email="admin@torneo.com").exists():
            admin = Usuario.objects.create_superuser("admin@torneo.com", "Administrador", "KameHouse2026!")
            self.stdout.write("Usuario creado: admin@torneo.com / KameHouse2026! (superusuario)")
        if not Usuario.objects.filter(email="organizador@torneo.com").exists():
            org = Usuario.objects.create_user("organizador@torneo.com", "Maestro Roshi", "KameHouse2026!")
            org.groups.add(grupo)
            self.stdout.write("Usuario creado: organizador@torneo.com / KameHouse2026! (rol Organizadores)")

        p = {}
        for nombre, alias, universo, raza, edad, cat, exp, estado in PELEADORES:
            obj, _ = Peleador.objects.get_or_create(
                alias=alias,
                defaults=dict(nombre=nombre, universo=universo, raza=raza, edad=edad,
                              categoria=cat, experiencia=exp, estado=estado),
            )
            p[nombre] = obj

        if Duelo.objects.exists():
            self.stdout.write(self.style.WARNING("Ya hay duelos: no se vuelven a crear."))
            return

        hoy = timezone.localdate()
        d = lambda dias: hoy + datetime.timedelta(days=dias)
        h = datetime.time

        # Cuartos de final ya disputados (con resultado)
        jugados = [
            ("Son Goku", "Vegeta IV", -9, h(16, 0), "Arena del Cielo", "Son Goku", "nocaut", 45, "Combate parejo; Goku remató con un Kamehameha."),
            ("Son Gohan", "Krilin", -9, h(18, 0), "Arena del Cielo", "Son Gohan", "decision", 20, ""),
            ("Piccolo", "Trunks", -8, h(16, 0), "Arena del Cielo", "Piccolo", "rendicion", 32, "Trunks se rindió tras ser acorralado."),
            ("Yamcha", "Ten Shin Han", -8, h(18, 0), "Arena del Cielo", "Ten Shin Han", "nocaut", 18, "Ten Shin Han ganó con la Técnica de las Cuatro Brujas."),
        ]
        for a, b, dias, hora, arena, gana, tipo, minutos, obs in jugados:
            duelo = Duelo.objects.create(
                peleador_1=p[a], peleador_2=p[b], fecha=d(dias), hora=hora,
                arena=arena, ronda=Duelo.Ronda.CUARTOS, estado=Duelo.Estado.PROGRAMADO,
            )
            Resultado.objects.create(
                duelo=duelo, ganador=p[gana], tipo_victoria=tipo,
                duracion_minutos=minutos, observaciones=obs,
            )

        # Duelo cancelado
        Duelo.objects.create(
            peleador_1=p["Vegeta IV"], peleador_2=p["Freezer"], fecha=d(-7), hora=h(12, 0),
            arena="Arena Namek", ronda=Duelo.Ronda.ELIMINATORIA, estado=Duelo.Estado.CANCELADO,
        )
        # Duelo en curso (hoy) y próximos
        Duelo.objects.create(
            peleador_1=p["Krilin"], peleador_2=p["Trunks"], fecha=hoy, hora=h(0, 1),
            arena="Arena Principal", ronda=Duelo.Ronda.ELIMINATORIA, estado=Duelo.Estado.EN_CURSO,
        )
        Duelo.objects.create(
            peleador_1=p["Son Goku"], peleador_2=p["Son Gohan"], fecha=d(3), hora=h(17, 0),
            arena="Arena del Cielo", ronda=Duelo.Ronda.SEMIFINAL,
        )
        Duelo.objects.create(
            peleador_1=p["Piccolo"], peleador_2=p["Ten Shin Han"], fecha=d(3), hora=h(19, 0),
            arena="Arena del Cielo", ronda=Duelo.Ronda.SEMIFINAL,
        )
        self.stdout.write(self.style.SUCCESS("Datos de demostración cargados."))
