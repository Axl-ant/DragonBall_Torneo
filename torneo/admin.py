from django.contrib import admin

from .models import Duelo, Peleador, Resultado


@admin.register(Peleador)
class PeleadorAdmin(admin.ModelAdmin):
    list_display = ("nombre", "alias", "raza", "categoria", "experiencia", "estado")
    list_filter = ("estado", "categoria", "experiencia")
    search_fields = ("nombre", "alias", "raza", "universo")


@admin.register(Duelo)
class DueloAdmin(admin.ModelAdmin):
    list_display = ("__str__", "fecha", "hora", "arena", "estado")
    list_filter = ("estado", "ronda")


@admin.register(Resultado)
class ResultadoAdmin(admin.ModelAdmin):
    list_display = ("duelo", "ganador", "tipo_victoria", "duracion_minutos")
