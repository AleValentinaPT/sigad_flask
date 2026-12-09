"""Portal del administrador / Dirección. Blueprint `admin`.

Acceso total: CRUD de usuarios, aulas, materias, asignaciones y horarios,
más reportes académicos. El dashboard con estadísticas está en common.dashboard.
"""
from datetime import date
import io
from flask import Blueprint, render_template, request, redirect, url_for, flash, Response
from flask_login import login_required, current_user
from sqlalchemy import func

from extensions import db
from models import (
    User, Aula, Materia, AulaMateria, Horario, EstudianteAula, Calificacion, Asistencia,
    NIVEL_KINDER, NIVEL_PRIMARIA, NIVEL_SECUNDARIA, NIVELES, NIVELES_LABEL, ROLES,
    GRADOS_KINDER, GRADOS_PRIMARIA, GRADOS_SECUNDARIA, PARALELOS,
)
from decorators import admin_required
from routes_common import DIAS, BLOQUES, horario_aula
from config import Config

bp = Blueprint("admin", __name__)
GESTION = Config.GESTION


def _grados(nivel):
    return {NIVEL_KINDER: GRADOS_KINDER, NIVEL_PRIMARIA: GRADOS_PRIMARIA,
            NIVEL_SECUNDARIA: GRADOS_SECUNDARIA}.get(nivel, [])


# ---------- Usuarios ----------
@bp.route("/usuarios")
@login_required
@admin_required
def usuarios():
    rows = User.query.order_by(User.role, User.nombres).all()
    return render_template("admin/usuarios.html", rows=rows)


@bp.route("/usuarios/nuevo", methods=["GET", "POST"])
@login_required
@admin_required
def usuario_nuevo():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        if User.query.filter_by(username=username).first():
            flash("Usuario ya existe.", "danger")
            return redirect(url_for("admin.usuario_nuevo"))
        u = User(username=username, role=request.form.get("role"),
                 nivel=request.form.get("nivel") or None,
                 nombres=request.form.get("nombres", "").strip(),
                 apellidos=request.form.get("apellidos", "").strip(),
                 ci=request.form.get("ci", "").strip() or None,
                 email=request.form.get("email", "").strip() or None,
                 telefono=request.form.get("telefono", "").strip() or None,
                 cargo=request.form.get("cargo", "").strip() or None)
        u.set_password(request.form.get("password") or "12345678")
        db.session.add(u)
        db.session.commit()
        flash("Usuario creado.", "success")
        return redirect(url_for("admin.usuarios"))
    return render_template("admin/usuario_form.html", u=None, roles=ROLES, niveles=NIVELES)


@bp.route("/usuarios/<int:uid>/editar", methods=["GET", "POST"])
@login_required
@admin_required
def usuario_editar(uid):
    u = User.query.get_or_404(uid)
    if request.method == "POST":
        u.username = request.form.get("username", "").strip()
        u.role = request.form.get("role")
        u.nivel = request.form.get("nivel") or None
        u.nombres = request.form.get("nombres", "").strip()
        u.apellidos = request.form.get("apellidos", "").strip()
        u.ci = request.form.get("ci", "").strip() or None
        u.email = request.form.get("email", "").strip() or None
        u.telefono = request.form.get("telefono", "").strip() or None
        u.cargo = request.form.get("cargo", "").strip() or None
        u.activo = bool(request.form.get("activo"))
        pw = request.form.get("password", "").strip()
        if pw:
            u.set_password(pw)
        db.session.commit()
        flash("Usuario actualizado.", "success")
        return redirect(url_for("admin.usuarios"))
    return render_template("admin/usuario_form.html", u=u, roles=ROLES, niveles=NIVELES)


@bp.route("/usuarios/<int:uid>/eliminar", methods=["POST"])
@login_required
@admin_required
def usuario_eliminar(uid):
    if uid == current_user.id:
        flash("No puede eliminarse a sí mismo.", "danger")
        return redirect(url_for("admin.usuarios"))
    u = User.query.get_or_404(uid)
    if u.role == "admin" and User.query.filter_by(role="admin").count() <= 1:
        flash("Debe existir al menos un administrador.", "danger")
        return redirect(url_for("admin.usuarios"))
    db.session.delete(u)
    db.session.commit()
    flash("Usuario eliminado.", "success")
    return redirect(url_for("admin.usuarios"))


# ---------- Aulas ----------
@bp.route("/aulas")
@login_required
@admin_required
def aulas():
    rows = Aula.query.order_by(Aula.nivel, Aula.grado, Aula.paralelo).all()
    return render_template("admin/aulas.html", rows=rows)


@bp.route("/aulas/nuevo", methods=["GET", "POST"])
@login_required
@admin_required
def aula_nuevo():
    if request.method == "POST":
        nivel = request.form.get("nivel")
        grado = request.form.get("grado")
        paralelo = request.form.get("paralelo")
        cap = int(request.form.get("capacidad", 28))
        nombre = f"{grado} {dict(kinder='Kínder',primaria='Primaria',secundaria='Secundaria')[nivel]} {paralelo}"
        a = Aula(nombre=nombre, nivel=nivel, grado=grado, paralelo=paralelo, capacidad=cap)
        db.session.add(a)
        db.session.commit()
        flash("Aula creada.", "success")
        return redirect(url_for("admin.aulas"))
    return render_template("admin/aula_form.html", a=None, niveles=NIVELES, grados_map={
        NIVEL_KINDER: GRADOS_KINDER, NIVEL_PRIMARIA: GRADOS_PRIMARIA,
        NIVEL_SECUNDARIA: GRADOS_SECUNDARIA}, paralelos=PARALELOS)


@bp.route("/aulas/<int:aid>/eliminar", methods=["POST"])
@login_required
@admin_required
def aula_eliminar(aid):
    a = Aula.query.get_or_404(aid)
    db.session.delete(a)
    db.session.commit()
    flash("Aula eliminada.", "success")
    return redirect(url_for("admin.aulas"))


# ---------- Materias ----------
@bp.route("/materias")
@login_required
@admin_required
def materias():
    rows = Materia.query.order_by(Materia.area, Materia.nombre).all()
    return render_template("admin/materias.html", rows=rows)


@bp.route("/materias/nuevo", methods=["GET", "POST"])
@login_required
@admin_required
def materia_nuevo():
    if request.method == "POST":
        m = Materia(codigo=request.form.get("codigo", "").strip(),
                    nombre=request.form.get("nombre", "").strip(),
                    area=request.form.get("area", "Otros"),
                    nivel=request.form.get("nivel") or None)
        db.session.add(m)
        db.session.commit()
        flash("Materia creada.", "success")
        return redirect(url_for("admin.materias"))
    return render_template("admin/materia_form.html", m=None, niveles=NIVELES)


@bp.route("/materias/<int:mid>/eliminar", methods=["POST"])
@login_required
@admin_required
def materia_eliminar(mid):
    m = Materia.query.get_or_404(mid)
    db.session.delete(m)
    db.session.commit()
    flash("Materia eliminada.", "success")
    return redirect(url_for("admin.materias"))


# ---------- Asignaciones ----------
@bp.route("/asignaciones")
@login_required
@admin_required
def asignaciones():
    rows = (db.session.query(AulaMateria, Aula, Materia, User)
            .join(Aula, Aula.id == AulaMateria.aula_id)
            .join(Materia, Materia.id == AulaMateria.materia_id)
            .join(User, User.id == AulaMateria.docente_id)
            .order_by(Aula.nombre, Materia.nombre).all())
    return render_template("admin/asignaciones.html", rows=rows)


@bp.route("/asignaciones/nuevo", methods=["GET", "POST"])
@login_required
@admin_required
def asignacion_nuevo():
    if request.method == "POST":
        am = AulaMateria(aula_id=int(request.form.get("aula_id")),
                         materia_id=int(request.form.get("materia_id")),
                         docente_id=int(request.form.get("docente_id")))
        db.session.add(am)
        db.session.commit()
        flash("Asignación creada.", "success")
        return redirect(url_for("admin.asignaciones"))
    return render_template("admin/asignacion_form.html",
                           aulas=Aula.query.order_by(Aula.nombre).all(),
                           materias=Materia.query.order_by(Materia.nombre).all(),
                           docentes=User.query.filter_by(role="docente").order_by(User.nombres).all())


@bp.route("/asignaciones/<int:amid>/eliminar", methods=["POST"])
@login_required
@admin_required
def asignacion_eliminar(amid):
    am = AulaMateria.query.get_or_404(amid)
    db.session.delete(am)
    db.session.commit()
    flash("Asignación eliminada.", "success")
    return redirect(url_for("admin.asignaciones"))


# ---------- Horarios ----------
@bp.route("/horarios")
@login_required
@admin_required
def horarios():
    aulas = Aula.query.order_by(Aula.nivel, Aula.grado, Aula.paralelo).all()
    aid = request.args.get("aula", type=int) or (aulas[0].id if aulas else None)
    aula = db.session.get(Aula, aid) if aid else None
    grid = horario_aula(aula.id) if aula else {}
    # materias disponibles para el aula
    ams = AulaMateria.query.filter_by(aula_id=aula.id).all() if aula else []
    return render_template("admin/horarios.html", aulas=aulas, aula=aula, grid=grid,
                           dias=DIAS[:5], bloques=BLOQUES, ams=ams)


@bp.route("/horarios/nuevo", methods=["POST"])
@login_required
@admin_required
def horario_nuevo():
    am_id = int(request.form.get("aula_materia_id"))
    dia = request.form.get("dia")
    hi = request.form.get("hora_inicio")
    hf = request.form.get("hora_fin")
    am = AulaMateria.query.get_or_404(am_id)
    choque = (Horario.query.join(AulaMateria)
              .filter(AulaMateria.aula_id == am.aula_id, Horario.dia == dia, Horario.hora_inicio == hi).first())
    if choque:
        flash("Ya existe una clase en ese día y horario para esta aula.", "danger")
        return redirect(url_for("admin.horarios", aula=am.aula_id))
    db.session.add(Horario(aula_materia_id=am_id, dia=dia, hora_inicio=hi, hora_fin=hf))
    db.session.commit()
    flash("Clase asignada al horario.", "success")
    return redirect(url_for("admin.horarios", aula=am.aula_id))


@bp.route("/horarios/<int:hid>/eliminar", methods=["POST"])
@login_required
@admin_required
def horario_eliminar(hid):
    h = Horario.query.get_or_404(hid)
    aid = h.aula_materia.aula_id
    db.session.delete(h)
    db.session.commit()
    flash("Clase eliminada del horario.", "success")
    return redirect(url_for("admin.horarios", aula=aid))


# ---------- Reportes ----------
@bp.route("/reportes")
@login_required
@admin_required
def reportes():
    top = (db.session.query(User, func.avg(Calificacion.nota), func.count(Calificacion.id))
           .join(Calificacion, Calificacion.estudiante_id == User.id)
           .filter(User.role == "estudiante")
           .group_by(User.id).order_by(func.avg(Calificacion.nota).desc()).limit(10).all())
    por_mat = (db.session.query(Materia, func.avg(Calificacion.nota), func.count(Calificacion.id))
               .join(AulaMateria, AulaMateria.materia_id == Materia.id)
               .join(Calificacion, Calificacion.aula_materia_id == AulaMateria.id)
               .group_by(Materia.id).order_by(func.avg(Calificacion.nota).desc()).all())
    return render_template("admin/reportes.html", top=top, por_mat=por_mat)


@bp.route("/reportes/csv/<kind>")
@login_required
@admin_required
def reporte_csv(kind):
    import csv as _csv
    out = io.StringIO()
    w = _csv.writer(out)
    if kind == "top":
        w.writerow(["Estudiante", "Aula", "Promedio", "Notas"])
        rows = (db.session.query(User, Aula, func.avg(Calificacion.nota), func.count(Calificacion.id))
                .join(Calificacion, Calificacion.estudiante_id == User.id)
                .join(AulaMateria, AulaMateria.id == Calificacion.aula_materia_id)
                .join(Aula, Aula.id == AulaMateria.aula_id)
                .filter(User.role == "estudiante")
                .group_by(User.id).order_by(func.avg(Calificacion.nota).desc()).limit(50).all())
        for u, a, p, n in rows:
            w.writerow([u.nombre_completo, a.nombre, round(p or 0), n])
    elif kind == "mat":
        w.writerow(["Materia", "Promedio", "Notas"])
        for m, p, n in (db.session.query(Materia, func.avg(Calificacion.nota), func.count(Calificacion.id))
                        .join(AulaMateria, AulaMateria.materia_id == Materia.id)
                        .join(Calificacion, Calificacion.aula_materia_id == AulaMateria.id)
                        .group_by(Materia.id).order_by(func.avg(Calificacion.nota).desc()).all()):
            w.writerow([m.nombre, round(p or 0), n])
    else:
        w.writerow(["Aula", "Presentes", "Tardanzas", "Ausentes", "Total"])
        rows = (db.session.query(Aula,
                func.sum(db.case((Asistencia.estado == "presente", 1), else_=0)),
                func.sum(db.case((Asistencia.estado == "tardanza", 1), else_=0)),
                func.sum(db.case((Asistencia.estado == "ausente", 1), else_=0)),
                func.count(Asistencia.id))
                .join(AulaMateria, AulaMateria.aula_id == Aula.id)
                .join(Asistencia, Asistencia.aula_materia_id == AulaMateria.id)
                .group_by(Aula.id).order_by(Aula.nombre).all())
        for a, p, t, au, tot in rows:
            w.writerow([a.nombre, p or 0, t or 0, au or 0, tot or 0])
    return Response(out.getvalue(), mimetype="text/csv",
                    headers={"Content-Disposition": f"attachment; filename=reporte_{kind}.csv"})
