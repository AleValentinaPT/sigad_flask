"""Portal del estudiante. Blueprint `estudiante`.

Permisos (matriz del documento):
- Horario: visualización (en common).
- Calendario: solo lectura (en common).
- Materias (Aula Virtual): primaria y secundaria pueden subir entregas; kínder solo lectura.
- Kárdex: solo lectura de sus propias anotaciones.
- Almuerzo: vista semanal para kínder; mensual para primaria/secundaria.
"""
import os
from werkzeug.utils import secure_filename
from flask import Blueprint, render_template, request, redirect, url_for, flash, abort, current_app
from flask_login import login_required, current_user

from extensions import db
from models import (
    AulaMateria, EstudianteAula, Calificacion, Tarea, EntregaTarea, Kardez,
    MenuSemanal, NIVEL_KINDER, NIVEL_PRIMARIA, NIVEL_SECUNDARIA,
)
from decorators import estudiante_required, nivel_estudiante_required, puede_subir_tareas
from routes_common import am_de_estudiante
from config import Config

bp = Blueprint("estudiante", __name__)
GESTION = Config.GESTION


@bp.route("/mis-materias")
@login_required
@estudiante_required
def materias():
    ams, aula = am_de_estudiante(current_user.id)
    # notas por materia y trimestre
    tabla = []
    for am in ams:
        notas = {c.trimestre: c for c in
                 Calificacion.query.filter_by(estudiante_id=current_user.id, aula_materia_id=am.id).all()}
        vals = [notas[t].nota for t in (1, 2, 3) if t in notas]
        prom = round(sum(vals) / len(vals)) if vals else None
        tabla.append({"am": am, "notas": notas, "prom": prom})
    return render_template("estudiante/materias.html", aula=aula, tabla=tabla,
                           puede_subir=puede_subir_tareas())


@bp.route("/tarea/<int:tarea_id>/entregar", methods=["GET", "POST"])
@login_required
@estudiante_required
def entregar_tarea(tarea_id):
    if not puede_subir_tareas():
        abort(403)
    tarea = Tarea.query.get_or_404(tarea_id)
    # validar que la tarea pertenezca a una materia del estudiante
    am = AulaMateria.query.get(tarea.aula_materia_id)
    ea = EstudianteAula.query.filter_by(estudiante_id=current_user.id, aula_id=am.aula_id, gestion=GESTION).first()
    if not ea:
        abort(403)
    entrega = EntregaTarea.query.filter_by(tarea_id=tarea_id, estudiante_id=current_user.id).first()
    if request.method == "POST":
        comentario = request.form.get("comentario", "").strip()
        archivo = request.files.get("archivo")
        filename = None
        if archivo and archivo.filename:
            fname = secure_filename(archivo.filename)
            upload_dir = current_app.config["UPLOAD_FOLDER"]
            os.makedirs(upload_dir, exist_ok=True)
            filename = f"t{tarea_id}_u{current_user.id}_{fname}"
            archivo.save(os.path.join(upload_dir, filename))
        if entrega is None:
            entrega = EntregaTarea(tarea_id=tarea_id, estudiante_id=current_user.id)
        entrega.comentario = comentario
        if filename:
            entrega.archivo = filename
        db.session.add(entrega)
        db.session.commit()
        flash("Entrega registrada correctamente.", "success")
        return redirect(url_for("estudiante.materias"))
    return render_template("estudiante/entregar.html", tarea=tarea, entrega=entrega, am=am)


@bp.route("/mi-kardex")
@login_required
@estudiante_required
def kardex():
    regs = Kardez.query.filter_by(estudiante_id=current_user.id).order_by(Kardez.fecha.desc()).all()
    pos = sum(1 for r in regs if r.tipo == "positivo")
    neg = sum(1 for r in regs if r.tipo == "negativo")
    return render_template("estudiante/kardex.html", regs=regs, pos=pos, neg=neg)


@bp.route("/almuerzo")
@login_required
@estudiante_required
def almuerzo():
    from datetime import date, timedelta
    hoy = date.today()
    lunes = hoy - timedelta(days=hoy.weekday())
    if current_user.nivel == NIVEL_KINDER:
        # Kínder: vista semanal exclusiva
        menu = MenuSemanal.query.filter(MenuSemanal.fecha >= lunes,
                                        MenuSemanal.fecha <= lunes + timedelta(days=4)) \
            .order_by(MenuSemanal.fecha).all()
        return render_template("estudiante/almuerzo.html", menu=menu, semanal=True, lunes=lunes)
    # Primaria/secundaria: vista mensual
    fin_mes = date(hoy.year, hoy.month, 28) + timedelta(days=4)
    fin_mes = fin_mes.replace(day=min(fin_mes.day, 28))
    from calendar import monthrange
    fin_mes = date(hoy.year, hoy.month, monthrange(hoy.year, hoy.month)[1])
    menu = MenuSemanal.query.filter(MenuSemanal.fecha >= date(hoy.year, hoy.month, 1),
                                    MenuSemanal.fecha <= fin_mes).order_by(MenuSemanal.fecha).all()
    return render_template("estudiante/almuerzo.html", menu=menu, semanal=False, lunes=lunes)
