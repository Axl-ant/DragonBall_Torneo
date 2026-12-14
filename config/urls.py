"""Rutas principales: cada aplicación define sus propias rutas y aquí se «montan»."""
from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("cuentas/", include("cuentas.urls")),
    path("", include("torneo.urls")),
]
