"""Portal del plantel administrativo (Secretaría). Blueprint `secretaria`.

Permisos (matriz del documento):
- Avisos/calendario: publicación con visibilidad institucional general.
- Kárdex global: consulta de todos los cursos (prohibido editar/eliminar).
- Gestión de estudiantes: alta manual e importación masiva desde Excel.
- Admisiones: admitir o rechazar postulantes.
- Menú semanal del comedor.
"""
import io
from datetime import date, datetime
from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from flask_login import login_required, current_user
from openpyxl import load_workbook
from werkzeug.utils import secure_filename

from extensions import db
from models import (
    Aviso, EventoCalendario, Kardez, User, EstudianteAula, Aula, Postulacion,
    MenuSemanal, NIVEL_KINDER, NIVEL_PRIMARIA, NIVEL_SECUNDARIA, NIVELES, NIVELES_LABEL,
    GRADOS_KINDER, GRADOS_PRIMARIA, GRADOS_SECUNDARIA, PARALELOS,
)
from decorators import secretaria_o_admin
from config import Config

bp = Blueprint("secretaria", __name__)
GESTION = Config.GESTION


# ---------- Avisos ----------
@bp.route("/avisos")
@login_required
@secretaria_o_admin
def avisos():
    items = Aviso.query.order_by(Aviso.fecha.desc()).all()
    return render_template("secretaria/avisos.html", avisos=items)


@bp.route("/avisos/nuevo", methods=["GET", "POST"])
@login_required
@secretaria_o_admin
def aviso_nuevo():
    if request.method == "POST":
        a = Aviso(titulo=request.form.get("titulo", "").strip(),
                  contenido=request.form.get("contenido", "").strip(),
                  nivel_destino=request.form.get("nivel_destino") or None,
                  publicador_id=current_user.id,
                  publicado=bool(request.form.get("publicado")))
        db.session.add(a)
        db.session.commit()
        flash("Aviso publicado.", "success")
        return redirect(url_for("secretaria.avisos"))
    return render_template("secretaria/aviso_form.html", aviso=None, niveles=NIVELES)


@bp.route("/avisos/<int:aid>/eliminar", methods=["POST"])
@login_required
@secretaria_o_admin
def aviso_eliminar(aid):
    a = Aviso.query.get_or_404(aid)
    db.session.delete(a)
    db.session.commit()
    flash("Aviso eliminado.", "success")
    return redirect(url_for("secretaria.avisos"))


# ---------- Eventos / Calendario ----------
@bp.route("/eventos")
@login_required
@secretaria_o_admin
def eventos():
    items = EventoCalendario.query.order_by(EventoCalendario.fecha).all()
    aulas = Aula.query.order_by(Aula.nivel, Aula.grado).all()
    return render_template("secretaria/eventos.html", eventos=items, aulas=aulas)


@bp.route("/eventos/nuevo", methods=["POST"])
@login_required
@secretaria_o_admin
def evento_nuevo():
    e = EventoCalendario(titulo=request.form.get("titulo", "").strip(),
                         descripcion=request.form.get("descripcion", "").strip(),
                         fecha=date.fromisoformat(request.form.get("fecha")),
                         tipo=request.form.get("tipo", "evento"),
                         aula_id=request.form.get("aula_id") or None,
                         publicador_id=current_user.id)
    db.session.add(e)
    db.session.commit()
    flash("Evento agregado al calendario.", "success")
    return redirect(url_for("secretaria.eventos"))


@bp.route("/eventos/<int:eid>/eliminar", methods=["POST"])
@login_required
@secretaria_o_admin
def evento_eliminar(eid):
    e = EventoCalendario.query.get_or_404(eid)
    db.session.delete(e)
    db.session.commit()
    flash("Evento eliminado.", "success")
    return redirect(url_for("secretaria.eventos"))


# ---------- Kárdex global (solo lectura) ----------
@bp.route("/kardex")
@login_required
@secretaria_o_admin
def kardex_global():
    q = Kardez.query
    nivel = request.args.get("nivel")
    aula_id = request.args.get("aula", type=int)
    if aula_id:
        q = (q.join(User, User.id == Kardez.estudiante_id)
             .join(EstudianteAula, EstudianteAula.estudiante_id == User.id)
             .filter(EstudianteAula.aula_id == aula_id, EstudianteAula.gestion == GESTION))
    elif nivel:
        q = (q.join(User, User.id == Kardez.estudiante_id)
             .join(EstudianteAula, EstudianteAula.estudiante_id == User.id)
             .join(Aula, Aula.id == EstudianteAula.aula_id)
             .filter(Aula.nivel == nivel, EstudianteAula.gestion == GESTION))
    regs = q.order_by(Kardez.fecha.desc()).all()
    aulas = Aula.query.order_by(Aula.nivel, Aula.grado, Aula.paralelo).all()
    return render_template("secretaria/kardex_global.html", regs=regs, aulas=aulas,
                           nivel_sel=nivel, aula_sel=aula_id, niveles=NIVELES)


# ---------- Gestión de estudiantes (manual + Excel) ----------
@bp.route("/estudiantes")
@login_required
@secretaria_o_admin
def estudiantes():
    nivel = request.args.get("nivel")
    q = User.query.filter_by(role="estudiante")
    if nivel:
        q = (q.join(EstudianteAula, EstudianteAula.estudiante_id == User.id)
             .join(Aula, Aula.id == EstudianteAula.aula_id)
             .filter(Aula.nivel == nivel, EstudianteAula.gestion == GESTION))
    rows = q.order_by(User.apellidos).all()
    aulas = Aula.query.order_by(Aula.nivel, Aula.grado, Aula.paralelo).all()
    return render_template("secretaria/estudiantes.html", rows=rows, aulas=aulas,
                           nivel_sel=nivel, niveles=NIVELES, niveles_label=NIVELES_LABEL)


@bp.route("/estudiantes/nuevo", methods=["GET", "POST"])
@login_required
@secretaria_o_admin
def estudiante_nuevo():
    aulas = Aula.query.order_by(Aula.nivel, Aula.grado, Aula.paralelo).all()
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        if User.query.filter_by(username=username).first():
            flash("Ese nombre de usuario ya existe.", "danger")
            return redirect(url_for("secretaria.estudiante_nuevo"))
        nivel = request.form.get("nivel")
        u = User(username=username, role="estudiante", nivel=nivel,
                 nombres=request.form.get("nombres", "").strip(),
                 apellidos=request.form.get("apellidos", "").strip(),
                 ci=request.form.get("ci", "").strip() or None,
                 email=request.form.get("email", "").strip() or None,
                 telefono=request.form.get("telefono", "").strip() or None)
        u.set_password(request.form.get("password", "estu123"))
        db.session.add(u)
        db.session.flush()
        aula_id = int(request.form.get("aula_id"))
        db.session.add(EstudianteAula(estudiante_id=u.id, aula_id=aula_id, gestion=GESTION))
        db.session.commit()
        flash(f"Estudiante {u.nombre_completo} registrado y matriculado.", "success")
        return redirect(url_for("secretaria.estudiantes"))
    return render_template("secretaria/estudiante_form.html", aulas=aulas, est=None)


@bp.route("/estudiantes/importar", methods=["GET", "POST"])
@login_required
@secretaria_o_admin
def estudiante_importar():
    if request.method == "POST":
        f = request.files.get("archivo")
        aula_id = int(request.form.get("aula_id"))
        if not f or not f.filename:
            flash("Seleccione un archivo .xlsx o .csv", "danger")
            return redirect(url_for("secretaria.estudiante_importar"))
        filename = secure_filename(f.filename)
        creados, omitidos = 0, 0
        try:
            if filename.lower().endswith(".xlsx"):
                wb = load_workbook(filename=f, read_only=True)
                ws = wb.active
                filas = list(ws.iter_rows(values_only=True))
            else:
                # CSV: decodificar y parsear
                content = f.read().decode("utf-8-sig")
                import csv as _csv
                filas = list(_csv.reader(io.StringIO(content)))
            header = [str(c).strip().lower() if c else "" for c in filas[0]] if filas else []
            for row in filas[1:]:
                if not row or not any(row):
                    continue
                rec = {header[i]: str(row[i]).strip() for i in range(len(row)) if i < len(header)}
                nombres = rec.get("nombres") or rec.get("nombre") or ""
                apellidos = rec.get("apellidos") or rec.get("apellido") or ""
                username = rec.get("username") or rec.get("usuario") or ""
                if not nombres or not apellidos or not username:
                    omitidos += 1
                    continue
                if User.query.filter_by(username=username).first():
                    omitidos += 1
                    continue
                u = User(username=username, role="estudiante", nivel=db.session.get(Aula, aula_id).nivel,
                         nombres=nombres, apellidos=apellidos,
                         ci=rec.get("ci") or None, email=rec.get("email") or None,
                         telefono=rec.get("telefono") or None)
                u.set_password(rec.get("password") or "estu123")
                db.session.add(u)
                db.session.flush()
                db.session.add(EstudianteAula(estudiante_id=u.id, aula_id=aula_id, gestion=GESTION))
                creados += 1
            db.session.commit()
            flash(f"Importación: {creados} estudiantes creados, {omitidos} omitidos.", "success")
        except Exception as e:
            db.session.rollback()
            flash(f"Error al importar: {e}", "danger")
        return redirect(url_for("secretaria.estudiantes"))
    aulas = Aula.query.order_by(Aula.nivel, Aula.grado, Aula.paralelo).all()
    return render_template("secretaria/estudiante_importar.html", aulas=aulas)


@bp.route("/estudiantes/matricular", methods=["POST"])
@login_required
@secretaria_o_admin
def estudiante_matricular():
    est_id = int(request.form.get("estudiante_id"))
    aula_id = int(request.form.get("aula_id"))
    EstudianteAula.query.filter_by(estudiante_id=est_id, gestion=GESTION).delete()
    db.session.add(EstudianteAula(estudiante_id=est_id, aula_id=aula_id, gestion=GESTION))
    db.session.commit()
    flash("Estudiante matriculado/reasignado.", "success")
    return redirect(url_for("secretaria.estudiantes"))


# ---------- Admisiones ----------
@bp.route("/admisiones")
@login_required
@secretaria_o_admin
def admisiones():
    estado = request.args.get("estado", "pendiente")
    q = Postulacion.query
    if estado != "todos":
        q = q.filter_by(estado=estado)
    posts = q.order_by(Postulacion.fecha.desc()).all()
    return render_template("secretaria/admisiones.html", posts=posts, estado_sel=estado)


@bp.route("/admisiones/<int:pid>/decidir", methods=["POST"])
@login_required
@secretaria_o_admin
def admisiones_decidir(pid):
    p = Postulacion.query.get_or_404(pid)
    nuevo = request.form.get("estado")
    if nuevo in Postulacion.ESTADOS:
        p.estado = nuevo
        db.session.commit()
        flash(f"Postulación de {p.estudiante}: {nuevo}.", "success")
    return redirect(url_for("secretaria.admisiones", estado="todos"))


# ---------- Menú semanal ----------
@bp.route("/menu")
@login_required
@secretaria_o_admin
def menu():
    items = MenuSemanal.query.order_by(MenuSemanal.fecha).all()
    return render_template("secretaria/menu.html", menu=items)


@bp.route("/menu/nuevo", methods=["POST"])
@login_required
@secretaria_o_admin
def menu_nuevo():
    m = MenuSemanal(dia=request.form.get("dia"),
                    fecha=date.fromisoformat(request.form.get("fecha")),
                    plato=request.form.get("plato", "").strip(),
                    tipo=request.form.get("tipo", "almuerzo"))
    db.session.add(m)
    db.session.commit()
    flash("Plato agregado al menú.", "success")
    return redirect(url_for("secretaria.menu"))


@bp.route("/menu/<int:mid>/eliminar", methods=["POST"])
@login_required
@secretaria_o_admin
def menu_eliminar(mid):
    m = MenuSemanal.query.get_or_404(mid)
    db.session.delete(m)
    db.session.commit()
    flash("Plato eliminado.", "success")
    return redirect(url_for("secretaria.menu"))
