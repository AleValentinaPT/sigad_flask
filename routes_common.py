"""Rutas comunes a todos los roles autenticados. Blueprint `common`.

- /dashboard : panel de inicio según el rol del usuario
- /horario   : horario semanal (del aula del estudiante / del docente / selector para admin)
- /calendario: calendario escolar (solo lectura para estudiantes; publican secretaría/admin)
"""
from datetime import date
from flask import Blueprint, render_template, request, redirect, url_for, flash, abort, current_app
from flask_login import login_required, current_user
from sqlalchemy import func

from extensions import db
from models import (
    Aula, AulaMateria, Horario, EstudianteAula, EventoCalendario, Aviso,
    Calificacion, Asistencia, Kardez, Tarea, EntregaTarea, User, Materia, Postulacion,
    NIVEL_KINDER, NIVEL_PRIMARIA, NIVEL_SECUNDARIA,
)
from config import Config

bp = Blueprint("common", __name__)

DIAS = ["Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado"]
BLOQUES = [["07:30", "08:15"], ["08:15", "09:00"], ["09:15", "10:00"],
           ["10:00", "10:45"], ["11:00", "11:45"], ["11:45", "12:30"],
           ["14:00", "14:45"], ["14:45", "15:30"]]
GESTION = Config.GESTION


# ---------- helpers compartidos ----------
def aula_de_estudiante(estudiante_id, gestion=GESTION):
    ea = EstudianteAula.query.filter_by(estudiante_id=estudiante_id, gestion=gestion).first()
    return ea.aula if ea else None


def am_de_estudiante(estudiante_id, gestion=GESTION):
    aula = aula_de_estudiante(estudiante_id, gestion)
    if not aula:
        return [], None
    ams = AulaMateria.query.filter_by(aula_id=aula.id).all()
    return ams, aula


def am_de_docente(docente_id):
    return AulaMateria.query.filter_by(docente_id=docente_id).all()


def horario_aula(aula_id):
    """Devuelve dict {(dia, hora_inicio): (materia, docente, hora_fin)} para un aula."""
    rows = (db.session.query(Horario, AulaMateria, Materia, User)
            .join(AulaMateria, AulaMateria.id == Horario.aula_materia_id)
            .join(Materia, Materia.id == AulaMateria.materia_id)
            .join(User, User.id == AulaMateria.docente_id)
            .filter(AulaMateria.aula_id == aula_id)
            .order_by(Horario.hora_inicio).all())
    m = {}
    for h, am, mat, doc in rows:
        m[(h.dia, h.hora_inicio)] = (mat.nombre, f"{doc.nombres} {doc.apellidos}", h.hora_fin)
    return m


def horario_docente(docente_id):
    rows = (db.session.query(Horario, AulaMateria, Materia, Aula)
            .join(AulaMateria, AulaMateria.id == Horario.aula_materia_id)
            .join(Materia, Materia.id == AulaMateria.materia_id)
            .join(Aula, Aula.id == AulaMateria.aula_id)
            .filter(AulaMateria.docente_id == docente_id)
            .order_by(Horario.hora_inicio).all())
    m = {}
    for h, am, mat, aula in rows:
        m[(h.dia, h.hora_inicio)] = (mat.nombre, aula.nombre, h.hora_fin)
    return m


# ---------- dashboard ----------
@bp.route("/dashboard")
@login_required
def dashboard():
    rol = current_user.role
    if rol == "admin":
        return render_dashboard_admin()
    if rol == "secretaria":
        return render_dashboard_secretaria()
    if rol == "docente":
        return render_dashboard_docente()
    return render_dashboard_estudiante()


def render_dashboard_admin():
    stats = {
        "estudiantes": User.query.filter_by(role="estudiante").count(),
        "docentes": User.query.filter_by(role="docente").count(),
        "aulas": Aula.query.count(),
        "materias": Materia.query.count(),
        "asignaciones": AulaMateria.query.count(),
        "calificaciones": Calificacion.query.count(),
        "asistencia": Asistencia.query.count(),
        "postulaciones": Postulacion.query.filter_by(estado="pendiente").count(),
    }
    # promedio general
    prom = db.session.query(func.avg(Calificacion.nota)).scalar() or 0
    stats["promedio"] = round(prom)
    presentes = Asistencia.query.filter_by(estado="presente").count()
    tot = Asistencia.query.count()
    stats["asistencia_rate"] = round(presentes / tot * 100) if tot else 0
    # por nivel
    por_nivel = []
    for n, lbl in [(NIVEL_KINDER, "Kínder"), (NIVEL_PRIMARIA, "Primaria"), (NIVEL_SECUNDARIA, "Secundaria")]:
        c = (db.session.query(func.count(User.id))
             .join(EstudianteAula, EstudianteAula.estudiante_id == User.id)
             .join(Aula, Aula.id == EstudianteAula.aula_id)
             .filter(User.role == "estudiante", EstudianteAula.gestion == GESTION, Aula.nivel == n).scalar()) or 0
        por_nivel.append((lbl, c))
    return render_template("admin/dashboard.html", stats=stats, por_nivel=por_nivel)


def render_dashboard_secretaria():
    from models import Postulacion
    pend = Postulacion.query.filter_by(estado="pendiente").count()
    avisos = Aviso.query.count()
    estudiantes = User.query.filter_by(role="estudiante").count()
    kardex = Kardez.query.count()
    return render_template("secretaria/dashboard.html", pend=pend, avisos=avisos,
                           estudiantes=estudiantes, kardex=kardex)


def render_dashboard_docente():
    ams = am_de_docente(current_user.id)
    aulas_ids = sorted({am.aula_id for am in ams})
    est_ids = set()
    for am in ams:
        for ea in EstudianteAula.query.filter_by(aula_id=am.aula_id, gestion=GESTION).all():
            est_ids.add(ea.estudiante_id)
    notas = Calificacion.query.filter(Calificacion.aula_materia_id.in_([a.id for a in ams])).count() if ams else 0
    prom = db.session.query(func.avg(Calificacion.nota)).filter(
        Calificacion.aula_materia_id.in_([a.id for a in ams])).scalar() if ams else 0
    hoy = DIAS[date.today().weekday()] if date.today().weekday() < 6 else None
    clases_hoy = 0
    if ams:
        clases_hoy = (db.session.query(func.count(Horario.id))
                      .join(AulaMateria).filter(Horario.dia == hoy,
                                                AulaMateria.id.in_([a.id for a in ams])).scalar()) if hoy else 0
    return render_template("docente/dashboard.html", ams=ams, aulas=len(aulas_ids),
                           estudiantes=len(est_ids), notas=notas, promedio=round(prom or 0),
                           clases_hoy=clases_hoy, hoy=hoy)


def render_dashboard_estudiante():
    ams, aula = am_de_estudiante(current_user.id)
    prom = db.session.query(func.avg(Calificacion.nota)).filter(
        Calificacion.estudiante_id == current_user.id).scalar() or 0
    asist_tot = Asistencia.query.filter_by(estudiante_id=current_user.id).count()
    asist_pres = Asistencia.query.filter_by(estudiante_id=current_user.id, estado="presente").count()
    rate = round(asist_pres / asist_tot * 100) if asist_tot else 0
    kardex = Kardez.query.filter_by(estudiante_id=current_user.id).count()
    tareas_pend = (db.session.query(func.count(Tarea.id))
                   .join(EntregaTarea, (EntregaTarea.tarea_id == Tarea.id) & (EntregaTarea.estudiante_id == current_user.id), isouter=True)
                   .filter(Tarea.aula_materia_id.in_([a.id for a in ams]),
                           EntregaTarea.id.is_(None)).scalar()) if ams else 0
    return render_template("estudiante/dashboard.html", aula=aula, materias=len(ams),
                           promedio=round(prom), rate=rate, kardex=kardex,
                           tareas_pend=tareas_pend, nivel=current_user.nivel)


# ---------- horario ----------
@bp.route("/horario")
@login_required
def horario():
    rol = current_user.role
    aulas = Aula.query.order_by(Aula.nivel, Aula.grado, Aula.paralelo).all()
    if rol == "estudiante":
        aula = aula_de_estudiante(current_user.id)
        if not aula:
            return render_template("common/horario.html", grid=None, dias=DIAS[:5],
                                   bloques=BLOQUES, aula=None, selector=False, aulas=[])
        return render_template("common/horario.html", grid=horario_aula(aula.id),
                               dias=DIAS[:5], bloques=BLOQUES, aula=aula, selector=False, aulas=[])
    if rol == "docente":
        return render_template("common/horario.html", grid=horario_docente(current_user.id),
                               dias=DIAS[:5], bloques=BLOQUES, aula=None, selector=False, aulas=[],
                               docente=True)
    # admin / secretaria: selector de aula
    aid = request.args.get("aula", type=int)
    aula = db.session.get(Aula, aid) if aid else (aulas[0] if aulas else None)
    grid = horario_aula(aula.id) if aula else None
    return render_template("common/horario.html", grid=grid, dias=DIAS[:5], bloques=BLOQUES,
                           aula=aula, selector=True, aulas=aulas)


# ---------- calendario ----------
@bp.route("/calendario")
@login_required
def calendario():
    eventos = []
    base = EventoCalendario.query
    if current_user.role == "estudiante":
        aula = aula_de_estudiante(current_user.id)
        q = base.filter((EventoCalendario.aula_id == aula.id) | (EventoCalendario.aula_id.is_(None))) if aula else base.filter(EventoCalendario.aula_id.is_(None))
    else:
        q = base
    eventos = q.order_by(EventoCalendario.fecha).all()
    avisos = Aviso.query.filter_by(publicado=True).order_by(Aviso.fecha.desc()).all()
    return render_template("common/calendario.html", eventos=eventos, avisos=avisos)
