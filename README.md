# SIGAD — Sistema de Gestión Académica (Flask)

Aplicación web de gestión académica escolar del **Colegio Alemán «Mariscal Braun»**
(Deutsche Schule La Paz), implementada con **Flask** siguiendo la arquitectura y la
matriz de roles y permisos del documento *«Arquitectura Web y Permisos — Unidad
Educativa»*.

## Stack tecnológico

| Capa | Tecnología |
|---|---|
| Framework web | **Flask 3.1** (Blueprints, fábrica `create_app`) |
| Base de datos relacional | **SQLite** vía **Flask-SQLAlchemy** (ORM, esquema normalizado con claves foráneas y restricciones) |
| Autenticación / sesión | **Flask-Login** (cookies firmadas, `@login_required`) |
| Contraseñas | **Werkzeug** (`generate_password_hash` / `check_password_hash`) |
| Plantillas | **Jinja2** + **Bootstrap 5** + Bootstrap Icons |
| Estadísticas | **Chart.js** |
| Importación masiva | **openpyxl** (.xlsx) + CSV |

## Estructura del proyecto

```
sigad_flask/
├── app.py                  # Fábrica de la app: registra blueprints, user_loader, errores, crea tablas + seed
├── config.py               # Configuración (BD, SECRET_KEY, datos institucionales)
├── extensions.py           # Instancias db + login_manager (evita imports circulares)
├── models.py               # Modelos SQLAlchemy (esquema relacional completo)
├── decorators.py           # Matriz de permisos: role_required / nivel_estudiante_required / *_required
├── seed.py                 # Semilla de datos (todos los roles + demo)
├── routes_public.py        # Sitio público (inicio, nosotros, niveles, admisiones, servicios, contacto)
├── routes_auth.py          # Login / logout
├── routes_common.py        # Dashboard por rol, horario, calendario
├── routes_estudiante.py    # Portal estudiante (materias+tareas, kárdex, almuerzo)
├── routes_docente.py       # Portal docente (notas, asistencia, tareas, kárdex)
├── routes_secretaria.py    # Portal secretaría (avisos, kárdex global, estudiantes, admisiones, menú)
├── routes_admin.py         # Portal admin (usuarios, aulas, materias, asignaciones, horarios, reportes)
├── requirements.txt
├── ejemplo_importacion_estudiantes.csv
├── static/css/style.css
└── templates/
    ├── base.html           # Layout público (navbar + footer)
    ├── portal_base.html    # Layout de portales (sidebar + topbar por rol)
    ├── macros.html         # Macros reutilizables (escudo, KPI, badges, notas)
    ├── public/  auth/  common/  estudiante/  docente/  secretaria/  admin/  errors/
```

## Instalación y ejecución

```bash
cd sigad_flask
pip install -r requirements.txt
python app.py
```

La app se sirve en **http://127.0.0.1:5050**. En el primer arranque crea automáticamente
la base de datos (`instance/sigad.db`) y siembra los datos de demostración.

## Cuentas de demostración

| Rol | Usuario | Contraseña |
|---|---|---|
| Administrador (Dirección) | `admin` | `admin123` |
| Secretaría | `secre1` | `secre123` |
| Secretaría | `secre2` | `secre123` |
| Docente | `cmamani` | `docente123` |
| Estudiante Primaria | `mflores` | `estu123` |
| Estudiante Secundaria | `lquenta` | `estu123` |
| Estudiante Kínder | `akinder` | `estu123` |

## Matriz de roles y permisos (del documento de arquitectura)

### Sitio público (sin login)
Nosotros (misión/visión, dirección, historia, himno) · Niveles (Kindergarten K0–K2,
Primaria P1–P6, Secundaria S1–S6) · Admisiones (proceso de 6 pasos + formulario de
postulación) · Servicios (transporte, comedor con menú, espacios, pago de pensiones) ·
Contacto.

### Portal Estudiante (subdividido por nivel)
- **Horario**: visualización (todos los niveles).
- **Calendario**: solo lectura (avisos y eventos del aula y globales).
- **Materias (Aula Virtual)**: primaria y secundaria pueden **subir entregas** de tareas;
  kínder solo lectura.
- **Kárdex**: solo lectura de sus propias anotaciones de conducta.
- **Almuerzo**: vista **semanal** para kínder; mensual para primaria/secundaria.

### Portal Docente
- **Materias y paralelos**: listado de sus asignaciones.
- **Gestión académica**: calificaciones por trimestre (con promedio automático),
  asistencia diaria, asignación y calificación de tareas.
- **Kárdex**: **escritura** de anotaciones de conducta sobre los estudiantes de sus
  materias/paralelos.
- Control total **únicamente** sobre notas, asistencias, tareas y kárdex de sus materias
  y paralelos asignados (validado por `_get_am`).

### Plantel Administrativo — Secretaría (2 cuentas)
- **Avisos y calendario**: publicación con visibilidad institucional general.
- **Kárdex global**: consulta de **todos** los cursos (solo lectura, sin editar/eliminar).
- **Gestión de estudiantes**: alta manual e **importación masiva desde Excel/CSV**.
- **Admisiones**: revisión de postulaciones web y decisión (admitir/rechazar).
- **Menú semanal** del comedor.

### Administrador / Dirección (1 cuenta)
- **Supervisión integral**: acceso total (lectura, edición y administración) sobre todos
  los módulos: usuarios, aulas, materias, asignaciones, horarios, reportes con
  exportación CSV, además del panel de estadísticas con gráficos.

## Modelo de datos relacional (tablas)

`users` · `aulas` · `materias` · `aula_materia` · `horarios` · `estudiantes_aula` ·
`calificaciones` · `asistencia` · `tareas` · `entregas_tarea` · `kardex` · `avisos` ·
`eventos_calendario` · `postulaciones` · `menu_semanal`

Relaciones bidireccionales con `back_populates`; borrado en cascada (`cascade="all,
delete-orphan"`) para mantener la integridad referencial.

## Verificación realizada

- Importación del módulo y creación de la BD: OK.
- Sembrado: 49 usuarios (1 admin + 2 secretaría + 6 docentes + 40 estudiantes),
  30 aulas, 16 materias, 50 asignaciones, 180 horarios, 1500 calificaciones, 4000
  registros de asistencia, kárdex, tareas, postulaciones y menú.
- Test de rutas (62 endpoints): todas las rutas propias de cada rol devuelven 200.
- **Matriz de permisos**: el acceso cruzado entre roles devuelve 403
  (estudiante/docente/secretaría no pueden entrar a portales ajenos).
- Sin sesión, las rutas privadas redirigen (302) al login.
- Operaciones POST verificadas: guardado de calificaciones, publicación de avisos y
  envío de postulaciones.
- Responsivo (Bootstrap 5) con sidebar colapsable en móvil.

## Notas

- Es una aplicación de demostración académica. Para producción use un servidor WSGI
  (gunicorn/uwsgi), HTTPS, un `SECRET_KEY` seguro y una base de datos más robusta
  (PostgreSQL/MySQL) cambiando `SQLALCHEMY_DATABASE_URI`.
- Las entregas de tareas se guardan en `instance/uploads/`.
