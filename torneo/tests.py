import datetime

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from cuentas.roles import obtener_grupo_organizadores

from .forms import DueloForm, PeleadorForm
from .models import Duelo, Peleador, Resultado

Usuario = get_user_model()


def crear_peleador(alias, **extra):
    datos = dict(nombre=alias, alias=alias, universo="Tierra", raza="Humano", edad=30,
                 categoria="media", experiencia="avanzado")
    datos.update(extra)
    return Peleador.objects.create(**datos)


def manana():
    return timezone.localdate() + datetime.timedelta(days=1)


class BaseTest(TestCase):
    def setUp(self):
        self.goku = crear_peleador("Goku")
        self.vegeta = crear_peleador("Vegeta")
        self.piccolo = crear_peleador("Piccolo")
        self.duelo = Duelo.objects.create(
            peleador_1=self.goku, peleador_2=self.vegeta, fecha=manana(),
            hora=datetime.time(10, 0), arena="Arena 1", ronda="cuartos",
        )
        self.org = Usuario.objects.create_user("org@t.com", "Org", "ClaveSegura#1")
        self.org.groups.add(obtener_grupo_organizadores())
        self.lector = Usuario.objects.create_user("lector@t.com", "Lector", "ClaveSegura#1")


class ModeloTests(BaseTest):
    def test_ganador_debe_ser_uno_de_los_contendientes(self):
        r = Resultado(duelo=self.duelo, ganador=self.piccolo, tipo_victoria="nocaut", duracion_minutos=10)
        with self.assertRaises(ValidationError) as ctx:
            r.full_clean()
        self.assertIn("ganador", ctx.exception.message_dict)

    def test_no_hay_resultado_en_duelo_cancelado(self):
        self.duelo.estado = Duelo.Estado.CANCELADO
        self.duelo.save()
        r = Resultado(duelo=self.duelo, ganador=self.goku, tipo_victoria="nocaut", duracion_minutos=10)
        with self.assertRaises(ValidationError):
            r.full_clean()

    def test_guardar_resultado_finaliza_duelo_y_borrarlo_lo_reprograma(self):
        r = Resultado.objects.create(duelo=self.duelo, ganador=self.goku, tipo_victoria="nocaut", duracion_minutos=12)
        self.duelo.refresh_from_db()
        self.assertEqual(self.duelo.estado, Duelo.Estado.FINALIZADO)
        self.assertEqual(r.perdedor, self.vegeta)
        r.delete()
        self.duelo.refresh_from_db()
        self.assertEqual(self.duelo.estado, Duelo.Estado.PROGRAMADO)

    def test_un_duelo_solo_tiene_un_resultado(self):
        Resultado.objects.create(duelo=self.duelo, ganador=self.goku, tipo_victoria="nocaut", duracion_minutos=12)
        r2 = Resultado(duelo=self.duelo, ganador=self.vegeta, tipo_victoria="nocaut", duracion_minutos=5)
        with self.assertRaises(ValidationError):
            r2.full_clean()

    def test_alias_unico_sin_distinguir_mayusculas(self):
        p = Peleador(nombre="Otro", alias="GOKU", universo="x", raza="x", edad=5,
                     categoria="baja", experiencia="principiante")
        with self.assertRaises(ValidationError):
            p.validate_constraints()


class FormularioTests(BaseTest):
    def datos_duelo(self, **extra):
        d = dict(peleador_1=self.goku.pk, peleador_2=self.piccolo.pk, fecha=manana(),
                 hora="12:00", arena="Arena 2", ronda="semifinal", estado="programado")
        d.update(extra)
        return d

    def test_duelo_valido(self):
        self.assertTrue(DueloForm(self.datos_duelo(hora="15:00", peleador_1=self.piccolo.pk,
                                                   peleador_2=self.vegeta.pk)).is_valid())

    def test_mismo_peleador_en_ambos_lados(self):
        f = DueloForm(self.datos_duelo(peleador_2=self.goku.pk))
        self.assertFalse(f.is_valid())
        self.assertIn("peleador_2", f.errors)

    def test_fecha_pasada_no_permitida(self):
        ayer = timezone.localdate() - datetime.timedelta(days=1)
        f = DueloForm(self.datos_duelo(fecha=ayer))
        self.assertFalse(f.is_valid())
        self.assertIn("fecha", f.errors)

    def test_choque_de_horario(self):
        # Goku ya pelea mañana a las 10:00
        f = DueloForm(self.datos_duelo(hora="10:00"))
        self.assertFalse(f.is_valid())
        self.assertTrue(f.non_field_errors())

    def test_peleador_inactivo_no_se_puede_elegir(self):
        self.piccolo.estado = "inactivo"
        self.piccolo.save()
        self.assertFalse(DueloForm(self.datos_duelo()).is_valid())

    def test_no_se_puede_elegir_finalizado_a_mano(self):
        f = DueloForm(self.datos_duelo(estado="finalizado"))
        self.assertFalse(f.is_valid())
        self.assertIn("estado", f.errors)

    def test_alias_repetido_error_en_el_campo(self):
        f = PeleadorForm(dict(nombre="Otro Goku", alias="goku", universo="U", raza="R", edad=20,
                              categoria="baja", experiencia="maestro", estado="activo"))
        self.assertFalse(f.is_valid())
        self.assertIn("alias", f.errors)

    def test_peleador_edad_fuera_de_rango(self):
        f = PeleadorForm(dict(nombre="X Y", alias="Equis", universo="U", raza="R", edad=0,
                              categoria="baja", experiencia="maestro", estado="activo"))
        self.assertFalse(f.is_valid())
        self.assertIn("edad", f.errors)


class PermisosTests(BaseTest):
    def test_consulta_publica(self):
        for nombre in ("inicio", "peleador_lista", "duelo_lista", "resultado_lista"):
            self.assertEqual(self.client.get(reverse(f"torneo:{nombre}")).status_code, 200, nombre)
        self.assertEqual(self.client.get(self.goku.get_absolute_url()).status_code, 200)
        self.assertEqual(self.client.get(self.duelo.get_absolute_url()).status_code, 200)

    def test_anonimo_es_redirigido_al_login(self):
        urls = [
            reverse("torneo:peleador_crear"), reverse("torneo:duelo_crear"),
            reverse("torneo:peleador_editar", args=[self.goku.pk]),
            reverse("torneo:peleador_eliminar", args=[self.goku.pk]),
            reverse("torneo:resultado_crear", args=[self.duelo.pk]),
        ]
        for url in urls:
            r = self.client.get(url)
            self.assertEqual(r.status_code, 302, url)
            self.assertIn(reverse("cuentas:login"), r["Location"])
        r = self.client.post(reverse("torneo:peleador_estado", args=[self.goku.pk]))
        self.assertEqual(r.status_code, 302)

    def test_usuario_sin_permiso_recibe_403(self):
        self.client.force_login(self.lector)
        self.assertEqual(self.client.get(reverse("torneo:peleador_crear")).status_code, 403)
        self.assertEqual(self.client.post(reverse("torneo:peleador_eliminar", args=[self.goku.pk])).status_code, 403)
        self.assertTrue(Peleador.objects.filter(pk=self.goku.pk).exists())

    def test_botones_de_admin_solo_para_autorizados(self):
        self.assertNotContains(self.client.get(reverse("torneo:peleador_lista")), "Nuevo peleador")
        self.client.force_login(self.org)
        self.assertContains(self.client.get(reverse("torneo:peleador_lista")), "Nuevo peleador")


class CrudPeleadorTests(BaseTest):
    def setUp(self):
        super().setUp()
        self.client.force_login(self.org)

    def test_crear_editar_y_eliminar(self):
        r = self.client.post(reverse("torneo:peleador_crear"), dict(
            nombre="Krilin", alias="Monje", universo="Tierra", raza="Humano", edad=42,
            categoria="media", experiencia="avanzado", estado="activo"), follow=True)
        self.assertContains(r, "fue registrado correctamente")
        k = Peleador.objects.get(alias="Monje")
        r = self.client.post(reverse("torneo:peleador_editar", args=[k.pk]), dict(
            nombre="Krilin", alias="Monje", universo="Tierra", raza="Humano", edad=43,
            categoria="media", experiencia="avanzado", estado="activo"), follow=True)
        self.assertContains(r, "se actualizaron")
        k.refresh_from_db()
        self.assertEqual(k.edad, 43)
        r = self.client.post(reverse("torneo:peleador_eliminar", args=[k.pk]), follow=True)
        self.assertContains(r, "fue eliminado")
        self.assertFalse(Peleador.objects.filter(pk=k.pk).exists())

    def test_no_se_elimina_peleador_con_duelos(self):
        r = self.client.post(reverse("torneo:peleador_eliminar", args=[self.goku.pk]), follow=True)
        self.assertContains(r, "No se puede eliminar")
        self.assertTrue(Peleador.objects.filter(pk=self.goku.pk).exists())

    def test_baja_bloqueada_con_duelos_pendientes_y_permitida_sin_ellos(self):
        r = self.client.post(reverse("torneo:peleador_estado", args=[self.goku.pk]), follow=True)
        self.assertContains(r, "tiene duelos programados")
        self.goku.refresh_from_db()
        self.assertTrue(self.goku.activo)
        self.client.post(reverse("torneo:peleador_estado", args=[self.piccolo.pk]))
        self.piccolo.refresh_from_db()
        self.assertFalse(self.piccolo.activo)
        self.client.post(reverse("torneo:peleador_estado", args=[self.piccolo.pk]))
        self.piccolo.refresh_from_db()
        self.assertTrue(self.piccolo.activo)

    def test_busqueda_y_filtros(self):
        r = self.client.get(reverse("torneo:peleador_lista"), {"q": "vegeta"})
        self.assertContains(r, "Vegeta")
        self.assertNotContains(r, "Piccolo")


class CrudDueloYResultadoTests(BaseTest):
    def setUp(self):
        super().setUp()
        self.client.force_login(self.org)

    def test_programar_duelo(self):
        r = self.client.post(reverse("torneo:duelo_crear"), dict(
            peleador_1=self.piccolo.pk, peleador_2=self.vegeta.pk, fecha=manana(), hora="15:00",
            arena="Arena 3", ronda="final", estado="programado"), follow=True)
        self.assertContains(r, "fue programado correctamente")

    def test_registrar_resultado_ok(self):
        url = reverse("torneo:resultado_crear", args=[self.duelo.pk])
        self.assertEqual(self.client.get(url).status_code, 200)
        r = self.client.post(url, dict(ganador=self.goku.pk, tipo_victoria="nocaut",
                                       duracion_minutos=25, observaciones="Gran pelea"), follow=True)
        self.assertContains(r, "Resultado registrado")
        self.duelo.refresh_from_db()
        self.assertEqual(self.duelo.estado, "finalizado")
        self.assertEqual(self.duelo.resultado.ganador, self.goku)

    def test_resultado_con_ganador_ajeno_es_rechazado(self):
        r = self.client.post(reverse("torneo:resultado_crear", args=[self.duelo.pk]),
                             dict(ganador=self.piccolo.pk, tipo_victoria="nocaut", duracion_minutos=25))
        self.assertEqual(r.status_code, 200)  # vuelve a mostrar el formulario con error
        self.assertFalse(Resultado.objects.exists())

    def test_resultado_en_duelo_cancelado_es_rechazado(self):
        self.duelo.estado = "cancelado"
        self.duelo.save()
        url = reverse("torneo:resultado_crear", args=[self.duelo.pk])
        self.assertRedirects(self.client.get(url), self.duelo.get_absolute_url())
        self.client.post(url, dict(ganador=self.goku.pk, tipo_victoria="nocaut", duracion_minutos=25))
        self.assertFalse(Resultado.objects.exists())

    def test_duracion_invalida(self):
        r = self.client.post(reverse("torneo:resultado_crear", args=[self.duelo.pk]),
                             dict(ganador=self.goku.pk, tipo_victoria="nocaut", duracion_minutos=0))
        self.assertFalse(Resultado.objects.exists())
        self.assertEqual(r.status_code, 200)

    def test_segundo_resultado_redirige_a_edicion(self):
        Resultado.objects.create(duelo=self.duelo, ganador=self.goku, tipo_victoria="nocaut", duracion_minutos=5)
        r = self.client.get(reverse("torneo:resultado_crear", args=[self.duelo.pk]), follow=True)
        self.assertContains(r, "ya tiene resultado")

    def test_editar_y_eliminar_resultado(self):
        res = Resultado.objects.create(duelo=self.duelo, ganador=self.goku, tipo_victoria="nocaut", duracion_minutos=5)
        r = self.client.post(reverse("torneo:resultado_editar", args=[res.pk]),
                             dict(ganador=self.vegeta.pk, tipo_victoria="decision", duracion_minutos=30), follow=True)
        self.assertContains(r, "se actualizó")
        res.refresh_from_db()
        self.assertEqual(res.ganador, self.vegeta)
        self.client.post(reverse("torneo:resultado_eliminar", args=[res.pk]))
        self.duelo.refresh_from_db()
        self.assertEqual(self.duelo.estado, "programado")

    def test_no_cancelar_duelo_con_resultado(self):
        Resultado.objects.create(duelo=self.duelo, ganador=self.goku, tipo_victoria="nocaut", duracion_minutos=5)
        self.duelo.refresh_from_db()
        r = self.client.post(reverse("torneo:duelo_editar", args=[self.duelo.pk]), dict(
            peleador_1=self.goku.pk, peleador_2=self.vegeta.pk, fecha=self.duelo.fecha, hora="10:00",
            arena="Arena 1", ronda="cuartos", estado="cancelado"))
        self.assertEqual(r.status_code, 200)
        self.duelo.refresh_from_db()
        self.assertEqual(self.duelo.estado, "finalizado")
