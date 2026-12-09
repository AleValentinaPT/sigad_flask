"""Portal del docente. Blueprint `docente`.

Permisos (matriz del documento): control total sobre notas, asistencias, tareas
y kárdex ÚNICAMENTE de las materias y paralelos (aulas) que tiene asignados.
"""
from datetime import date, datetime
from flask import Blueprint, render_template, request, redirect, url_for, flash, abort
from flask_login import login_required, current_user
from sqlalchemy import func

from extensions import db
from models import (
    AulaMateria, EstudianteAula, Calificacion, Asistencia, Tarea, EntregaTarea,
    Kardez, User, NIVEL_PRIMARIA, NIVEL_SECUNDARIA,
)
from decorators import docente_o_admin
from routes_common import am_de_docente
from config import Config

bp = Blueprint("docente", __name__)
GESTION = Config.GESTION


def _get_am(am_id):
    """Devuelve la asignación sólo si pertenece al docente actual (o es admin)."""
    am = AulaMateria.query.get_or_404(am_id)
    if current_user.role == "docente" and am.docente_id != current_user.id:
        abort(403)
    return am


def _estudiantes_del_aula(am):
    return (User.query.join(EstudianteAula, EstudianteAula.estudiante_id == User.id)
            .filter(EstudianteAula.aula_id == am.aula_id, EstudianteAula.gestion == GESTION)
            .order_by(User.apellidos).all())


@bp.route("/materias")
@login_required
@docente_o_admin
def materias():
    ams = am_de_docente(current_user.id) if current_user.role == "docente" else AulaMateria.query.all()
    data = []
    for am in ams:
        n = EstudianteAula.query.filter_by(aula_id=am.aula_id, gestion=GESTION).count()
        data.append({"am": am, "estudiantes": n})
    return render_template("docente/materias.html", data=data)


# ---------- Calificaciones ----------
@bp.route("/notas/<int:am_id>", methods=["GET", "POST"])
@login_required
@docente_o_admin
def notas(am_id):
    am = _get_am(am_id)
    if request.method == "POST":
        trim = int(request.form.get("trimestre", 1))
        guardados = 0
        for est in _estudiantes_del_aula(am):
            raw = request.form.get(f"nota_{est.id}", "").strip()
            obs = request.form.get(f"obs_{est.id}", "").strip()
            if raw == "":
                Calificacion.query.filter_by(estudiante_id=est.id, aula_materia_id=am.id,
                                              trimestre=trim).delete()
                continue
            try:
                nota = max(0, min(100, float(raw.replace(",", "."))))
            except ValueError:
                continue
            c = Calificacion.query.filter_by(estudiante_id=est.id, aula_materia_id=am.id,
                                              trimestre=trim).first()
            if c is None:
                c = Calificacion(estudiante_id=est.id, aula_materia_id=am.id, trimestre=trim)
            c.nota = nota
            c.observacion = obs
            db.session.add(c)
            guardados += 1
        db.session.commit()
        flash(f"Calificaciones guardadas ({guardados}). Promedio recalculado.", "success")
        return redirect(url_for("docente.notas", am_id=am.id))
    trim = int(request.args.get("trim", 1))
    estudiantes = _estudiantes_del_aula(am)
    return render_template("docente/notas.html", am=am, estudiantes=estudiantes, trim=trim)


# ---------- Asistencia ----------
@bp.route("/asistencia/<int:am_id>", methods=["GET", "POST"])
@login_required
@docente_o_admin
def asistencia(am_id):
    am = _get_am(am_id)
    if request.method == "POST":
        fecha = request.form.get("fecha")
        if not fecha:
            flash("Indique una fecha.", "danger")
            return redirect(url_for("docente.asistencia", am_id=am.id))
        f = date.fromisoformat(fecha)
        Asistencia.query.filter_by(aula_materia_id=am.id, fecha=f).delete()
        for est in _estudiantes_del_aula(am):
            estado = request.form.get(f"est_{est.id}", "presente")
            db.session.add(Asistencia(estudiante_id=est.id, aula_materia_id=am.id,
                                      fecha=f, estado=estado))
        db.session.commit()
        flash("Asistencia registrada.", "success")
        return redirect(url_for("docente.asistencia", am_id=am.id))
    fecha_str = request.args.get("fecha", date.today().isoformat())
    f = date.fromisoformat(fecha_str)
    estudiantes = _estudiantes_del_aula(am)
    estados = {a.estudiante_id: a.estado for a in
               Asistencia.query.filter_by(aula_materia_id=am.id, fecha=f).all()}
    return render_template("docente/asistencia.html", am=am, estudiantes=estudiantes,
                           fecha=fecha_str, estados=estados, opts=Asistencia.ESTADOS)


# ---------- Tareas ----------
@bp.route("/tareas")
@login_required
@docente_o_admin
def tareas():
    ams = am_de_docente(current_user.id) if current_user.role == "docente" else AulaMateria.query.all()
    am_ids = [a.id for a in ams]
    tareas = Tarea.query.filter(Tarea.aula_materia_id.in_(am_ids)).order_by(Tarea.fecha_entrega.desc()).all() if am_ids else []
    return render_template("docente/tareas.html", tareas=tareas)


@bp.route("/tareas/nueva", methods=["GET", "POST"])
@login_required
@docente_o_admin
def tarea_nueva():
    ams = am_de_docente(current_user.id) if current_user.role == "docente" else AulaMateria.query.all()
    if request.method == "POST":
        am_id = int(request.form.get("aula_materia_id"))
        am = _get_am(am_id)
        t = Tarea(aula_materia_id=am.id,
                  titulo=request.form.get("titulo", "").strip(),
                  descripcion=request.form.get("descripcion", "").strip(),
                  fecha_asignada=date.today(),
                  fecha_entrega=date.fromisoformat(request.form.get("fecha_entrega")))
        db.session.add(t)
        db.session.commit()
        flash("Tarea asignada al aula.", "success")
        return redirect(url_for("docente.tareas"))
    return render_template("docente/tarea_form.html", ams=ams, tarea=None)


@bp.route("/tareas/<int:tarea_id>")
@login_required
@docente_o_admin
def tarea_detalle(tarea_id):
    t = Tarea.query.get_or_404(tarea_id)
    _get_am(t.aula_materia_id)
    entregas = EntregaTarea.query.filter_by(tarea_id=tarea_id).all()
    return render_template("docente/tarea_detalle.html", tarea=t, entregas=entregas)


@bp.route("/tareas/<int:tarea_id>/calificar/<int:entrega_id>", methods=["POST"])
@login_required
@docente_o_admin
def tarea_calificar(tarea_id, entrega_id):
    e = EntregaTarea.query.get_or_404(entrega_id)
    _get_am(e.tarea.aula_materia_id)
    raw = request.form.get("calificacion", "").strip()
    if raw:
        e.calificacion = max(0, min(100, float(raw.replace(",", "."))))
    else:
        e.calificacion = None
    db.session.commit()
    flash("Calificación de entrega actualizada.", "success")
    return redirect(url_for("docente.tarea_detalle", tarea_id=tarea_id))


@bp.route("/tareas/<int:tarea_id>/eliminar", methods=["POST"])
@login_required
@docente_o_admin
def tarea_eliminar(tarea_id):
    t = Tarea.query.get_or_404(tarea_id)
    _get_am(t.aula_materia_id)
    db.session.delete(t)
    db.session.commit()
    flash("Tarea eliminada.", "success")
    return redirect(url_for("docente.tareas"))


# ---------- Kárdex (escritura sobre sus estudiantes) ----------
@bp.route("/kardex")
@login_required
@docente_o_admin
def kardex():
    ams = am_de_docente(current_user.id) if current_user.role == "docente" else AulaMateria.query.all()
    am_ids = [a.id for a in ams]
    aula_ids = list({a.aula_id for a in ams})
    regs = (Kardez.query.filter(Kardez.aula_materia_id.in_(am_ids)).order_by(Kardez.fecha.desc()).all()
            if am_ids else [])
    return render_template("docente/kardex.html", regs=regs, aula_ids=aula_ids, ams=ams)


@bp.route("/kardex/nueva", methods=["GET", "POST"])
@login_required
@docente_o_admin
def kardex_nueva():
    ams = am_de_docente(current_user.id) if current_user.role == "docente" else AulaMateria.query.all()
    if request.method == "POST":
        am_id = int(request.form.get("aula_materia_id"))
        am = _get_am(am_id)
        est_id = int(request.form.get("estudiante_id"))
        # validar estudiante del aula
        ea = EstudianteAula.query.filter_by(estudiante_id=est_id, aula_id=am.aula_id, gestion=GESTION).first()
        if not ea:
            flash("El estudiante no pertenece a esa aula.", "danger")
            return redirect(url_for("docente.kardex_nueva"))
        k = Kardez(estudiante_id=est_id, docente_id=am.docente_id, aula_materia_id=am.id,
                   tipo=request.form.get("tipo", "positivo"),
                   observacion=request.form.get("observacion", "").strip())
        db.session.add(k)
        db.session.commit()
        flash("Anotación de kárdex registrada.", "success")
        return redirect(url_for("docente.kardex"))
    return render_template("docente/kardex_form.html", ams=ams, kardex=None)


@bp.route("/kardex/estudiantes/<int:am_id>")
@login_required
@docente_o_admin
def kardex_estudiantes(am_id):
    am = _get_am(am_id)
    ests = _estudiantes_del_aula(am)
    from flask import jsonify
    return jsonify([{"id": e.id, "nombre": e.nombre_completo} for e in ests])
