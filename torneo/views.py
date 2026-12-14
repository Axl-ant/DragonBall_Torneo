"""
Vistas del torneo (basadas en clases).

Seguridad:
  * Consultar (listas y detalles) es público.
  * Crear, editar y eliminar exigen estar autenticado Y tener el permiso de Django
    correspondiente (PermissionRequiredMixin): anónimo -> redirige al login;
    autenticado sin permiso -> error 403.
"""
from django.contrib import messages
from django.contrib.auth.mixins import PermissionRequiredMixin
from django.contrib.messages.views import SuccessMessageMixin
from django.db.models import Count, Q
from django.db.models.deletion import ProtectedError
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse, reverse_lazy
from django.utils import timezone
from django.views import View
from django.views.generic import (
    CreateView, DeleteView, DetailView, ListView, TemplateView, UpdateView,
)

from .forms import DueloForm, PeleadorForm, ResultadoForm
from .models import Duelo, Peleador, Resultado


# ---------------------------------------------------------------- Inicio
class InicioView(TemplateView):
    template_name = "torneo/inicio.html"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        duelos = Duelo.objects.select_related("peleador_1", "peleador_2")
        ctx["proximos"] = duelos.filter(
            estado__in=[Duelo.Estado.PROGRAMADO, Duelo.Estado.EN_CURSO]
        )[:5]
        ctx["ultimos_resultados"] = Resultado.objects.select_related(
            "duelo__peleador_1", "duelo__peleador_2", "ganador"
        )[:5]
        ctx["total_peleadores"] = Peleador.objects.filter(estado=Peleador.Estado.ACTIVO).count()
        ctx["total_programados"] = duelos.filter(estado=Duelo.Estado.PROGRAMADO).count()
        ctx["total_finalizados"] = duelos.filter(estado=Duelo.Estado.FINALIZADO).count()
        ctx["ranking"] = (
            Peleador.objects.annotate(n=Count("victorias")).filter(n__gt=0).order_by("-n", "nombre")[:5]
        )
        return ctx


# ------------------------------------------------------------- Peleadores
class PeleadorListView(ListView):
    model = Peleador
    template_name = "torneo/peleador_list.html"
    context_object_name = "peleadores"
    paginate_by = 10

    def get_queryset(self):
        qs = super().get_queryset()
        q = self.request.GET.get("q", "").strip()
        estado = self.request.GET.get("estado", "")
        categoria = self.request.GET.get("categoria", "")
        if q:
            qs = qs.filter(
                Q(nombre__icontains=q) | Q(alias__icontains=q) | Q(raza__icontains=q) | Q(universo__icontains=q)
            )
        if estado in Peleador.Estado.values:
            qs = qs.filter(estado=estado)
        if categoria in Peleador.Categoria.values:
            qs = qs.filter(categoria=categoria)
        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["q"] = self.request.GET.get("q", "")
        ctx["estado_sel"] = self.request.GET.get("estado", "")
        ctx["categoria_sel"] = self.request.GET.get("categoria", "")
        ctx["estados"] = Peleador.Estado.choices
        ctx["categorias"] = Peleador.Categoria.choices
        params = self.request.GET.copy()
        params.pop("page", None)
        ctx["querystring"] = params.urlencode()
        return ctx


class PeleadorDetailView(DetailView):
    model = Peleador
    template_name = "torneo/peleador_detail.html"
    context_object_name = "peleador"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        p = self.object
        ctx["duelos"] = p.duelos().select_related("peleador_1", "peleador_2")
        ctx["victorias"] = p.victorias.count()
        ctx["combates"] = p.duelos().filter(estado=Duelo.Estado.FINALIZADO).count()
        return ctx


class PeleadorCrearView(PermissionRequiredMixin, SuccessMessageMixin, CreateView):
    model = Peleador
    form_class = PeleadorForm
    template_name = "torneo/peleador_form.html"
    permission_required = "torneo.add_peleador"
    success_message = "El peleador «%(alias)s» fue registrado correctamente."


class PeleadorEditarView(PermissionRequiredMixin, SuccessMessageMixin, UpdateView):
    model = Peleador
    form_class = PeleadorForm
    template_name = "torneo/peleador_form.html"
    permission_required = "torneo.change_peleador"
    success_message = "Los datos de «%(alias)s» se actualizaron."


class PeleadorEliminarView(PermissionRequiredMixin, DeleteView):
    model = Peleador
    template_name = "torneo/confirmar_eliminar.html"
    permission_required = "torneo.delete_peleador"
    success_url = reverse_lazy("torneo:peleador_lista")

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["titulo"] = "Eliminar peleador"
        ctx["cancelar_url"] = self.object.get_absolute_url()
        ctx["aviso"] = (
            "Se borrarán sus datos de forma permanente. Si ya participó en duelos no podrá "
            "eliminarse: en ese caso usa «Dar de baja»."
        )
        return ctx

    def form_valid(self, form):
        peleador = self.object
        try:
            respuesta = super().form_valid(form)
        except ProtectedError:
            messages.error(
                self.request,
                f"No se puede eliminar a «{peleador.alias}» porque participa en duelos o resultados. "
                "Puedes darlo de baja para que ya no aparezca como activo.",
            )
            return redirect(peleador.get_absolute_url())
        messages.success(self.request, f"El peleador «{peleador.alias}» fue eliminado.")
        return respuesta


class PeleadorCambiarEstadoView(PermissionRequiredMixin, View):
    """Dar de baja (inactivo) o reactivar. Solo acepta POST."""

    permission_required = "torneo.change_peleador"
    http_method_names = ["post"]

    def post(self, request, pk):
        peleador = get_object_or_404(Peleador, pk=pk)
        if peleador.activo:
            if peleador.duelos_pendientes().exists():
                messages.error(
                    request,
                    f"«{peleador.alias}» tiene duelos programados o en curso. "
                    "Cancélalos o reasígnalos antes de darlo de baja.",
                )
            else:
                peleador.estado = Peleador.Estado.INACTIVO
                peleador.save(update_fields=["estado"])
                messages.success(request, f"«{peleador.alias}» fue dado de baja.")
        else:
            peleador.estado = Peleador.Estado.ACTIVO
            peleador.save(update_fields=["estado"])
            messages.success(request, f"«{peleador.alias}» fue reactivado.")
        return redirect(peleador.get_absolute_url())


# ------------------------------------------------------------------ Duelos
class DueloListView(ListView):
    model = Duelo
    template_name = "torneo/duelo_list.html"
    context_object_name = "duelos"
    paginate_by = 10

    FILTROS = {
        "proximos": ("Próximos", [Duelo.Estado.PROGRAMADO, Duelo.Estado.EN_CURSO]),
        "finalizados": ("Concluidos", [Duelo.Estado.FINALIZADO]),
        "cancelados": ("Cancelados", [Duelo.Estado.CANCELADO]),
        "todos": ("Todos", None),
    }

    def get_vista(self):
        vista = self.request.GET.get("vista", "todos")
        return vista if vista in self.FILTROS else "todos"

    def get_queryset(self):
        qs = Duelo.objects.select_related("peleador_1", "peleador_2", "resultado__ganador")
        estados = self.FILTROS[self.get_vista()][1]
        if estados:
            qs = qs.filter(estado__in=estados)
        if self.get_vista() == "finalizados":
            qs = qs.order_by("-fecha", "-hora")
        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["vista"] = self.get_vista()
        ctx["filtros"] = [(k, v[0]) for k, v in self.FILTROS.items()]
        return ctx


class DueloDetailView(DetailView):
    model = Duelo
    template_name = "torneo/duelo_detail.html"
    context_object_name = "duelo"

    def get_queryset(self):
        return Duelo.objects.select_related("peleador_1", "peleador_2", "resultado__ganador")


class DueloCrearView(PermissionRequiredMixin, SuccessMessageMixin, CreateView):
    model = Duelo
    form_class = DueloForm
    template_name = "torneo/duelo_form.html"
    permission_required = "torneo.add_duelo"
    success_message = "El duelo fue programado correctamente."


class DueloEditarView(PermissionRequiredMixin, SuccessMessageMixin, UpdateView):
    model = Duelo
    form_class = DueloForm
    template_name = "torneo/duelo_form.html"
    permission_required = "torneo.change_duelo"
    success_message = "El duelo se actualizó correctamente."


class DueloEliminarView(PermissionRequiredMixin, DeleteView):
    model = Duelo
    template_name = "torneo/confirmar_eliminar.html"
    permission_required = "torneo.delete_duelo"
    success_url = reverse_lazy("torneo:duelo_lista")

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["titulo"] = "Eliminar duelo"
        ctx["cancelar_url"] = self.object.get_absolute_url()
        ctx["aviso"] = "Si el duelo tiene un resultado registrado, también se eliminará."
        return ctx

    def form_valid(self, form):
        respuesta = super().form_valid(form)
        messages.success(self.request, "El duelo fue eliminado.")
        return respuesta


# -------------------------------------------------------------- Resultados
class ResultadoListView(ListView):
    model = Resultado
    template_name = "torneo/resultado_list.html"
    context_object_name = "resultados"
    paginate_by = 10

    def get_queryset(self):
        return Resultado.objects.select_related("duelo__peleador_1", "duelo__peleador_2", "ganador")

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["ranking"] = (
            Peleador.objects.annotate(n=Count("victorias")).filter(n__gt=0).order_by("-n", "nombre")
        )
        return ctx


class ResultadoCrearView(PermissionRequiredMixin, CreateView):
    model = Resultado
    form_class = ResultadoForm
    template_name = "torneo/resultado_form.html"
    permission_required = "torneo.add_resultado"

    def setup(self, request, *args, **kwargs):
        super().setup(request, *args, **kwargs)
        self.duelo = get_object_or_404(
            Duelo.objects.select_related("peleador_1", "peleador_2"), pk=kwargs["duelo_pk"]
        )

    def _bloqueo(self):
        """Devuelve una redirección si el duelo no admite resultado, o None."""
        if self.duelo.estado == Duelo.Estado.CANCELADO:
            messages.error(self.request, "No se puede registrar un resultado para un duelo cancelado.")
            return redirect(self.duelo)
        if Resultado.objects.filter(duelo=self.duelo).exists():
            messages.warning(self.request, "Este duelo ya tiene resultado. Puedes editarlo.")
            return redirect(self.duelo)
        return None

    def get(self, request, *args, **kwargs):
        return self._bloqueo() or super().get(request, *args, **kwargs)

    def post(self, request, *args, **kwargs):
        return self._bloqueo() or super().post(request, *args, **kwargs)

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs["instance"] = Resultado(duelo=self.duelo)
        return kwargs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["duelo"] = self.duelo
        ctx["editando"] = False
        return ctx

    def form_valid(self, form):
        respuesta = super().form_valid(form)
        messages.success(
            self.request,
            f"Resultado registrado: ganó «{self.object.ganador.alias}». El duelo quedó finalizado.",
        )
        return respuesta

    def get_success_url(self):
        return self.duelo.get_absolute_url()


class ResultadoEditarView(PermissionRequiredMixin, UpdateView):
    model = Resultado
    form_class = ResultadoForm
    template_name = "torneo/resultado_form.html"
    permission_required = "torneo.change_resultado"

    def get_queryset(self):
        return Resultado.objects.select_related("duelo__peleador_1", "duelo__peleador_2")

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["duelo"] = self.object.duelo
        ctx["editando"] = True
        return ctx

    def form_valid(self, form):
        respuesta = super().form_valid(form)
        messages.success(self.request, "El resultado se actualizó correctamente.")
        return respuesta


class ResultadoEliminarView(PermissionRequiredMixin, DeleteView):
    model = Resultado
    template_name = "torneo/confirmar_eliminar.html"
    permission_required = "torneo.delete_resultado"

    def get_success_url(self):
        return reverse("torneo:duelo_detalle", args=[self.object.duelo_id])

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["titulo"] = "Eliminar resultado"
        ctx["cancelar_url"] = self.object.duelo.get_absolute_url()
        ctx["aviso"] = "El duelo volverá a quedar «programado»."
        return ctx

    def form_valid(self, form):
        respuesta = super().form_valid(form)
        messages.success(self.request, "El resultado fue eliminado y el duelo volvió a «programado».")
        return respuesta
