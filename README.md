# 🐉 Torneo de Artes Marciales · Dragon Ball (Django)

Aplicación web para gestionar un torneo inspirado en Dragon Ball: registro e inicio de sesión de
usuarios, CRUD de peleadores, consulta de duelos y registro/consulta de resultados.

**Tecnologías:** Python 3.10+ · Django (desarrollado y probado con 6.1; `requirements.txt` admite 5.2 o superior) · SQLite (base relacional) · HTML + CSS + un poco de JavaScript.

---

## 1. Requisitos

- Python 3.10 o superior (`python --version`; Django 6 requiere Python 3.12+, Django 5.2 funciona con 3.10+)
- `pip` (viene con Python)
- Git (opcional)

No necesitas instalar ninguna base de datos: usa SQLite, que ya viene con Python.

## 2. Instalación paso a paso

```bash
# 1) Entra a la carpeta del proyecto
cd dragonball_torneo

# 2) Crea y activa un entorno virtual
python -m venv venv
source venv/bin/activate          # Linux / macOS
venv\Scripts\activate             # Windows (CMD o PowerShell)

# 3) Instala las dependencias
pip install -r requirements.txt

# 4) Crea las tablas de la base de datos
python manage.py migrate

# 5) (Opcional) Carga datos de demostración
python manage.py cargar_datos

# 6) Inicia el servidor
python manage.py runserver
```

Abre **http://127.0.0.1:8000/** en el navegador.

### Usuarios de demostración (los crea `cargar_datos`)

| Correo | Contraseña | Rol |
|---|---|---|
| `admin@torneo.com` | `KameHouse2026!` | Superusuario (también entra a `/admin/`) |
| `organizador@torneo.com` | `KameHouse2026!` | Organizador (puede crear, editar y eliminar) |

> ⚠️ Son solo para pruebas locales. Cámbialas o elimínalas si publicas el proyecto.

También puedes crear tu propio superusuario con `python manage.py createsuperuser`
(te pedirá correo, nombre y contraseña).

## 3. Cómo usar la aplicación

1. **Registrarse:** `/cuentas/registro/` (nombre, correo y contraseña). Al registrarte entras directo y
   recibes el rol *Organizadores*.
2. **Iniciar / cerrar sesión:** `/cuentas/login/` y el botón «Cerrar sesión» de la barra superior.
3. **Peleadores** (`/peleadores/`): listado con búsqueda y filtros, detalle, crear, editar, dar de baja /
   reactivar y eliminar.
4. **Duelos** (`/duelos/`): pestañas *Próximos / Concluidos / Cancelados / Todos*, detalle, programar,
   editar y eliminar.
5. **Resultados** (`/resultados/`): se registran desde el detalle de un duelo con el botón
   «Registrar resultado»; se pueden editar y eliminar.

Cualquier visitante puede **consultar**; solo los usuarios con permisos pueden **modificar**.

## 4. Reglas de negocio implementadas

- El ganador de un resultado debe ser **uno de los dos peleadores del duelo**.
- **No se registran resultados** en duelos cancelados ni un segundo resultado en el mismo duelo.
- Un peleador **no puede pelear contra sí mismo** ni tener dos duelos a la misma fecha y hora.
- Solo se pueden elegir peleadores **activos** al programar un duelo.
- Un duelo programado no puede quedar en el pasado.
- Al guardar un resultado el duelo pasa a **finalizado**; al eliminarlo vuelve a **programado**.
- No se puede **eliminar** a un peleador con duelos (se protege el historial): se le **da de baja**.
- No se puede dar de baja a un peleador con duelos programados o en curso.
- Alias único (sin distinguir mayúsculas), edad entre 1 y 10000, duración entre 1 y 600 minutos.

## 5. Ejecutar las pruebas automáticas

```bash
python manage.py test
```

Ejecuta 34 pruebas (autenticación, permisos, validaciones y CRUD).

## 6. Estructura del proyecto

```
dragonball_torneo/
├── manage.py                  # comandos de Django
├── requirements.txt
├── config/                    # configuración global
│   ├── settings.py            #   ajustes (BD, apps, idioma, seguridad)
│   └── urls.py                #   rutas principales
├── cuentas/                   # APP 1: usuarios
│   ├── models.py              #   Usuario (login con correo)
│   ├── forms.py  views.py  urls.py  roles.py  admin.py  tests.py
├── torneo/                    # APP 2: lógica del torneo
│   ├── models.py              #   Peleador, Duelo, Resultado
│   ├── forms.py               #   formularios + validaciones
│   ├── views.py  urls.py  admin.py  tests.py
│   └── management/commands/cargar_datos.py
├── templates/                 # plantillas HTML (base.html + una por pantalla)
├── static/css/style.css       # estilos
├── static/js/app.js           # validaciones del lado del cliente
└── docs/                      # diagrama ER y capturas de pantalla
```

## 7. Configuración opcional

| Variable de entorno | Para qué sirve | Por defecto |
|---|---|---|
| `DJANGO_SECRET_KEY` | Clave secreta (¡cámbiala en producción!) | clave de desarrollo |
| `DJANGO_DEBUG` | `1` modo desarrollo, `0` producción | `1` |
| `DJANGO_ALLOWED_HOSTS` | Dominios permitidos, separados por coma | `localhost,127.0.0.1` |
| `REGISTRO_ASIGNA_ORGANIZADOR` | `1` cada registro recibe rol de organizador; `0` el rol se asigna a mano desde `/admin/` | `1` |

### Usar PostgreSQL o MySQL en lugar de SQLite

1. Instala el conector (`pip install psycopg[binary]` o `pip install mysqlclient`).
2. En `config/settings.py` cambia `DATABASES`, por ejemplo para PostgreSQL:

```python
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": "torneo", "USER": "postgres", "PASSWORD": "tu_clave",
        "HOST": "localhost", "PORT": "5432",
    }
}
```
3. Ejecuta de nuevo `python manage.py migrate`.

## 8. Problemas frecuentes

- **`No module named django`** → activa el entorno virtual y ejecuta `pip install -r requirements.txt`.
- **`no such table`** → falta `python manage.py migrate`.
- **El puerto 8000 está ocupado** → `python manage.py runserver 8080`.
- **Olvidé la contraseña del admin** → `python manage.py changepassword correo@ejemplo.com`.
