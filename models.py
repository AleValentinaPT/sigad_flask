"""Modelos de la base de datos relacional (Flask-SQLAlchemy).

Esquema normalizado que implementa la matriz de roles y permisos del documento
de arquitectura: usuarios con rol (admin / secretaria / docente / estudiante),
niveles (kínder / primaria / secundaria), aulas, materias, asignaciones
docente↔aula↔materia, horarios, calificaciones, asistencia, tareas y entregas,
kárdex de conducta, avisos/calendario, postulaciones de admisión y menú semanal.

Las relaciones usan `back_populates` (bidireccionales explícitas) para evitar
choques de nombres entre backrefs y relaciones declaradas.
"""
from datetime import datetime
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash

from extensions import db

# Roles del sistema (matriz de permisos del documento de arquitectura)
ROL_ADMIN = "admin"            # Dirección — supervisión integral, acceso total
ROL_SECRETARIA = "secretaria"  # Plantel administrativo
ROL_DOCENTE = "docente"        # Gestión académica de sus materias/paralelos
ROL_ESTUDIANTE = "estudiante"  # Subdividido por nivel (kinder/primaria/secundaria)
ROLES = [ROL_ADMIN, ROL_SECRETARIA, ROL_DOCENTE, ROL_ESTUDIANTE]

NIVEL_KINDER = "kinder"
NIVEL_PRIMARIA = "primaria"
NIVEL_SECUNDARIA = "secundaria"
NIVELES = [NIVEL_KINDER, NIVEL_PRIMARIA, NIVEL_SECUNDARIA]
NIVELES_LABEL = {
    NIVEL_KINDER: "Kindergarten (K0–K2)",
    NIVEL_PRIMARIA: "Primaria (P1–P6)",
    NIVEL_SECUNDARIA: "Secundaria (S1–S6)",
}

GRADOS_KINDER = ["K0", "K1", "K2"]
GRADOS_PRIMARIA = ["P1", "P2", "P3", "P4", "P5", "P6"]   # 1ro a 6to de primaria
GRADOS_SECUNDARIA = ["S1", "S2", "S3", "S4", "S5", "S6"]  # 1ro a 6to de secundaria
PARALELOS = ["A", "B", "C"]


class User(db.Model, UserMixin):
    __tablename__ = "users"
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(64), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(256), nullable=False)
    role = db.Column(db.String(16), nullable=False)
    nivel = db.Column(db.String(12))  # sólo estudiantes: kinder/primaria/secundaria
    nombres = db.Column(db.String(120), nullable=False)
    apellidos = db.Column(db.String(120), nullable=False)
    ci = db.Column(db.String(20))
    email = db.Column(db.String(120))
    telefono = db.Column(db.String(30))
    cargo = db.Column(db.String(80))  # autoridades/dirección (sitio público)
    activo = db.Column(db.Boolean, default=True)
    fecha_registro = db.Column(db.DateTime, default=datetime.utcnow)

    matriculas = db.relationship("EstudianteAula", back_populates="estudiante",
                                 cascade="all, delete-orphan")
    asignaciones = db.relationship("AulaMateria", back_populates="docente",
                                   foreign_keys="AulaMateria.docente_id",
                                   cascade="all, delete-orphan")
    calificaciones = db.relationship("Calificacion", back_populates="estudiante",
                                     foreign_keys="Calificacion.estudiante_id",
                                     cascade="all, delete-orphan")
    asistencias = db.relationship("Asistencia", back_populates="estudiante",
                                  foreign_keys="Asistencia.estudiante_id",
                                  cascade="all, delete-orphan")
    kardex_como_estudiante = db.relationship("Kardez", back_populates="estudiante",
                                             foreign_keys="Kardez.estudiante_id",
                                             cascade="all, delete-orphan")
    kardex_como_docente = db.relationship("Kardez", back_populates="docente",
                                          foreign_keys="Kardez.docente_id")
    avisos_publicados = db.relationship("Aviso", back_populates="publicador",
                                        foreign_keys="Aviso.publicador_id")
    eventos_publicados = db.relationship("EventoCalendario", back_populates="publicador",
                                         foreign_keys="EventoCalendario.publicador_id")

    def set_password(self, pw):
        self.password_hash = generate_password_hash(pw)

    def check_password(self, pw):
        return check_password_hash(self.password_hash, pw)

    @property
    def nombre_completo(self):
        return f"{self.nombres} {self.apellidos}"

    @property
    def iniciales(self):
        return (self.nombres[:1] + self.apellidos[:1]).upper()

    @property
    def nivel_label(self):
        return NIVELES_LABEL.get(self.nivel, "")

    def __repr__(self):
        return f"<User {self.username} ({self.role})>"


class Aula(db.Model):
    __tablename__ = "aulas"
    id = db.Column(db.Integer, primary_key=True)
    nombre = db.Column(db.String(60), nullable=False)
    nivel = db.Column(db.String(12), nullable=False)
    grado = db.Column(db.String(8), nullable=False)
    paralelo = db.Column(db.String(2), nullable=False)
    capacidad = db.Column(db.Integer, default=28)

    matriculas = db.relationship("EstudianteAula", back_populates="aula",
                                 cascade="all, delete-orphan")
    asignaciones = db.relationship("AulaMateria", back_populates="aula",
                                   cascade="all, delete-orphan")
    eventos = db.relationship("EventoCalendario", back_populates="aula",
                              foreign_keys="EventoCalendario.aula_id")

    @property
    def matricula_count(self):
        return len([m for m in self.matriculas if m.gestion == 2026])


class Materia(db.Model):
    __tablename__ = "materias"
    id = db.Column(db.Integer, primary_key=True)
    codigo = db.Column(db.String(8), unique=True, nullable=False)
    nombre = db.Column(db.String(80), nullable=False)
    area = db.Column(db.String(30), nullable=False, default="Otros")
    nivel = db.Column(db.String(12))  # null = aplica a todos los niveles

    asignaciones = db.relationship("AulaMateria", back_populates="materia",
                                   cascade="all, delete-orphan")


class AulaMateria(db.Model):
    """Asignación: un docente dicta una materia en un aula (paralelo)."""
    __tablename__ = "aula_materia"
    id = db.Column(db.Integer, primary_key=True)
    aula_id = db.Column(db.Integer, db.ForeignKey("aulas.id"), nullable=False)
    materia_id = db.Column(db.Integer, db.ForeignKey("materias.id"), nullable=False)
    docente_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)

    aula = db.relationship("Aula", back_populates="asignaciones")
    materia = db.relationship("Materia", back_populates="asignaciones")
    docente = db.relationship("User", back_populates="asignaciones", foreign_keys=[docente_id])
    horarios = db.relationship("Horario", back_populates="aula_materia", cascade="all, delete-orphan")
    calificaciones = db.relationship("Calificacion", back_populates="aula_materia", cascade="all, delete-orphan")
    asistencias = db.relationship("Asistencia", back_populates="aula_materia", cascade="all, delete-orphan")
    tareas = db.relationship("Tarea", back_populates="aula_materia", cascade="all, delete-orphan")
    kardex = db.relationship("Kardez", back_populates="aula_materia", cascade="all, delete-orphan")


class Horario(db.Model):
    __tablename__ = "horarios"
    id = db.Column(db.Integer, primary_key=True)
    aula_materia_id = db.Column(db.Integer, db.ForeignKey("aula_materia.id"), nullable=False)
    dia = db.Column(db.String(12), nullable=False)
    hora_inicio = db.Column(db.String(5), nullable=False)
    hora_fin = db.Column(db.String(5), nullable=False)

    aula_materia = db.relationship("AulaMateria", back_populates="horarios")


class EstudianteAula(db.Model):
    """Matrícula de un estudiante en un aula para una gestión."""
    __tablename__ = "estudiantes_aula"
    estudiante_id = db.Column(db.Integer, db.ForeignKey("users.id"), primary_key=True)
    aula_id = db.Column(db.Integer, db.ForeignKey("aulas.id"), primary_key=True)
    gestion = db.Column(db.Integer, primary_key=True, default=2026)

    estudiante = db.relationship("User", back_populates="matriculas")
    aula = db.relationship("Aula", back_populates="matriculas")


class Calificacion(db.Model):
    __tablename__ = "calificaciones"
    id = db.Column(db.Integer, primary_key=True)
    estudiante_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    aula_materia_id = db.Column(db.Integer, db.ForeignKey("aula_materia.id"), nullable=False)
    trimestre = db.Column(db.Integer, nullable=False)  # 1, 2, 3
    nota = db.Column(db.Float, nullable=False)
    observacion = db.Column(db.String(200))
    fecha = db.Column(db.DateTime, default=datetime.utcnow)

    estudiante = db.relationship("User", back_populates="calificaciones", foreign_keys=[estudiante_id])
    aula_materia = db.relationship("AulaMateria", back_populates="calificaciones")


class Asistencia(db.Model):
    __tablename__ = "asistencia"
    id = db.Column(db.Integer, primary_key=True)
    estudiante_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    aula_materia_id = db.Column(db.Integer, db.ForeignKey("aula_materia.id"), nullable=False)
    fecha = db.Column(db.Date, nullable=False)
    estado = db.Column(db.String(12), nullable=False)  # presente/ausente/tardanza/justificado
    observacion = db.Column(db.String(200))

    estudiante = db.relationship("User", back_populates="asistencias", foreign_keys=[estudiante_id])
    aula_materia = db.relationship("AulaMateria", back_populates="asistencias")

    ESTADOS = ["presente", "ausente", "tardanza", "justificado"]


class Tarea(db.Model):
    """Tarea asignada por el docente a un aula_materia."""
    __tablename__ = "tareas"
    id = db.Column(db.Integer, primary_key=True)
    aula_materia_id = db.Column(db.Integer, db.ForeignKey("aula_materia.id"), nullable=False)
    titulo = db.Column(db.String(120), nullable=False)
    descripcion = db.Column(db.Text)
    fecha_asignacion = db.Column(db.Date, default=datetime.utcnow)
    fecha_entrega = db.Column(db.Date, nullable=False)

    aula_materia = db.relationship("AulaMateria", back_populates="tareas")
    entregas = db.relationship("EntregaTarea", back_populates="tarea", cascade="all, delete-orphan")


class EntregaTarea(db.Model):
    """Entrega de un estudiante a una tarea (Aula Virtual)."""
    __tablename__ = "entregas_tarea"
    id = db.Column(db.Integer, primary_key=True)
    tarea_id = db.Column(db.Integer, db.ForeignKey("tareas.id"), nullable=False)
    estudiante_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    archivo = db.Column(db.String(255))
    comentario = db.Column(db.Text)
    fecha_entrega = db.Column(db.DateTime, default=datetime.utcnow)
    calificacion = db.Column(db.Float)

    tarea = db.relationship("Tarea", back_populates="entregas")
    estudiante = db.relationship("User", foreign_keys=[estudiante_id])
    __table_args__ = (db.UniqueConstraint("tarea_id", "estudiante_id", name="uq_entrega_tarea_est"),)


class Kardez(db.Model):
    """Registro de conducta/anotaciones (kárdex).

    - Estudiante: solo lectura de sus propias anotaciones.
    - Docente: escritura sobre los estudiantes de sus materias/paralelos.
    - Secretaría: lectura global de todos los cursos.
    """
    __tablename__ = "kardex"
    id = db.Column(db.Integer, primary_key=True)
    estudiante_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    docente_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    aula_materia_id = db.Column(db.Integer, db.ForeignKey("aula_materia.id"))
    tipo = db.Column(db.String(10), nullable=False)  # positivo / negativo
    observacion = db.Column(db.String(300), nullable=False)
    fecha = db.Column(db.DateTime, default=datetime.utcnow)

    estudiante = db.relationship("User", back_populates="kardex_como_estudiante", foreign_keys=[estudiante_id])
    docente = db.relationship("User", back_populates="kardex_como_docente", foreign_keys=[docente_id])
    aula_materia = db.relationship("AulaMateria", back_populates="kardex")


class Aviso(db.Model):
    """Aviso/comunicado institucional publicado por secretaría."""
    __tablename__ = "avisos"
    id = db.Column(db.Integer, primary_key=True)
    titulo = db.Column(db.String(150), nullable=False)
    contenido = db.Column(db.Text, nullable=False)
    nivel_destino = db.Column(db.String(12))
    publicador_id = db.Column(db.Integer, db.ForeignKey("users.id"))
    fecha = db.Column(db.DateTime, default=datetime.utcnow)
    publicado = db.Column(db.Boolean, default=True)

    publicador = db.relationship("User", back_populates="avisos_publicados", foreign_keys=[publicador_id])


class EventoCalendario(db.Model):
    """Evento del calendario escolar (examen, comunicado, actividad)."""
    __tablename__ = "eventos_calendario"
    id = db.Column(db.Integer, primary_key=True)
    titulo = db.Column(db.String(150), nullable=False)
    descripcion = db.Column(db.Text)
    fecha = db.Column(db.Date, nullable=False)
    tipo = db.Column(db.String(15), nullable=False)  # examen/comunicado/evento
    aula_id = db.Column(db.Integer, db.ForeignKey("aulas.id"))
    publicador_id = db.Column(db.Integer, db.ForeignKey("users.id"))

    aula = db.relationship("Aula", back_populates="eventos", foreign_keys=[aula_id])
    publicador = db.relationship("User", back_populates="eventos_publicados", foreign_keys=[publicador_id])

    TIPOS = ["examen", "comunicado", "evento"]


class Postulacion(db.Model):
    """Solicitud de admisión enviada desde la web pública."""
    __tablename__ = "postulaciones"
    id = db.Column(db.Integer, primary_key=True)
    apoderado = db.Column(db.String(120), nullable=False)
    estudiante = db.Column(db.String(120), nullable=False)
    nivel_solicitado = db.Column(db.String(12), nullable=False)
    grado_solicitado = db.Column(db.String(8), nullable=False)
    email = db.Column(db.String(120), nullable=False)
    telefono = db.Column(db.String(30))
    mensaje = db.Column(db.Text)
    estado = db.Column(db.String(12), default="pendiente")
    fecha = db.Column(db.DateTime, default=datetime.utcnow)

    ESTADOS = ["pendiente", "admitido", "rechazado"]


class MenuSemanal(db.Model):
    """Menú del comedor: almuerzo semanal (kínder) y mensual (otros)."""
    __tablename__ = "menu_semanal"
    id = db.Column(db.Integer, primary_key=True)
    dia = db.Column(db.String(12), nullable=False)
    fecha = db.Column(db.Date, nullable=False)
    plato = db.Column(db.String(120), nullable=False)
    tipo = db.Column(db.String(15), default="almuerzo")
