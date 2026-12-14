from django.test import TestCase
from django.urls import reverse

from .models import Usuario


class AutenticacionTests(TestCase):
    def test_registro_crea_usuario_y_abre_sesion(self):
        r = self.client.post(reverse("cuentas:registro"), {
            "nombre": "Bulma", "email": "Bulma@Capsule.com",
            "password1": "CapsuleCorp#2026", "password2": "CapsuleCorp#2026",
        })
        self.assertRedirects(r, reverse("torneo:inicio"))
        u = Usuario.objects.get(email="bulma@capsule.com")  # correo guardado en minúsculas
        self.assertTrue(u.check_password("CapsuleCorp#2026"))
        self.assertNotEqual(u.password, "CapsuleCorp#2026")  # se guarda con hash
        self.assertEqual(int(self.client.session["_auth_user_id"]), u.pk)
        self.assertTrue(u.has_perm("torneo.add_peleador"))  # recibió el rol Organizadores

    def test_registro_rechaza_correo_repetido_y_contrasenas_distintas(self):
        Usuario.objects.create_user("a@a.com", "A", "ClaveSegura#1")
        r = self.client.post(reverse("cuentas:registro"), {
            "nombre": "Otro", "email": "A@A.com", "password1": "ClaveSegura#1", "password2": "ClaveSegura#1",
        })
        self.assertContains(r, "Ya existe una cuenta con este correo")
        r = self.client.post(reverse("cuentas:registro"), {
            "nombre": "Otro", "email": "b@b.com", "password1": "ClaveSegura#1", "password2": "Distinta#1",
        })
        self.assertEqual(Usuario.objects.filter(email="b@b.com").count(), 0)
        self.assertEqual(r.status_code, 200)

    def test_registro_rechaza_contrasena_debil(self):
        r = self.client.post(reverse("cuentas:registro"), {
            "nombre": "Otro", "email": "c@c.com", "password1": "12345678", "password2": "12345678",
        })
        self.assertEqual(Usuario.objects.filter(email="c@c.com").count(), 0)
        self.assertEqual(r.status_code, 200)

    def test_login_con_correo_y_logout_por_post(self):
        Usuario.objects.create_user("g@g.com", "Goku", "ClaveSegura#1")
        r = self.client.post(reverse("cuentas:login"), {"username": "G@G.com", "password": "ClaveSegura#1"})
        self.assertRedirects(r, reverse("torneo:inicio"))
        self.assertIn("_auth_user_id", self.client.session)
        # GET no cierra sesión; POST sí.
        self.assertEqual(self.client.get(reverse("cuentas:logout")).status_code, 405)
        self.client.post(reverse("cuentas:logout"))
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_login_incorrecto_muestra_error(self):
        Usuario.objects.create_user("g@g.com", "Goku", "ClaveSegura#1")
        r = self.client.post(reverse("cuentas:login"), {"username": "g@g.com", "password": "mala"})
        self.assertContains(r, "Correo o contraseña incorrectos")
