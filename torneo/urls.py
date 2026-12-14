from django.urls import path

from . import views

app_name = "torneo"

urlpatterns = [
    path("", views.InicioView.as_view(), name="inicio"),
    # Peleadores
    path("peleadores/", views.PeleadorListView.as_view(), name="peleador_lista"),
    path("peleadores/nuevo/", views.PeleadorCrearView.as_view(), name="peleador_crear"),
    path("peleadores/<int:pk>/", views.PeleadorDetailView.as_view(), name="peleador_detalle"),
    path("peleadores/<int:pk>/editar/", views.PeleadorEditarView.as_view(), name="peleador_editar"),
    path("peleadores/<int:pk>/eliminar/", views.PeleadorEliminarView.as_view(), name="peleador_eliminar"),
    path("peleadores/<int:pk>/estado/", views.PeleadorCambiarEstadoView.as_view(), name="peleador_estado"),
    # Duelos
    path("duelos/", views.DueloListView.as_view(), name="duelo_lista"),
    path("duelos/nuevo/", views.DueloCrearView.as_view(), name="duelo_crear"),
    path("duelos/<int:pk>/", views.DueloDetailView.as_view(), name="duelo_detalle"),
    path("duelos/<int:pk>/editar/", views.DueloEditarView.as_view(), name="duelo_editar"),
    path("duelos/<int:pk>/eliminar/", views.DueloEliminarView.as_view(), name="duelo_eliminar"),
    # Resultados
    path("resultados/", views.ResultadoListView.as_view(), name="resultado_lista"),
    path("duelos/<int:duelo_pk>/resultado/nuevo/", views.ResultadoCrearView.as_view(), name="resultado_crear"),
    path("resultados/<int:pk>/editar/", views.ResultadoEditarView.as_view(), name="resultado_editar"),
    path("resultados/<int:pk>/eliminar/", views.ResultadoEliminarView.as_view(), name="resultado_eliminar"),
]
