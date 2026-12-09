"""Sitio web público institucional. Blueprint `public`.

Implementa la arquitectura de navegación pública del documento:
1.1 Nosotros · 1.2 Niveles Educativos · 1.3 Admisiones · 1.4 Servicios/Contacto.
"""
from flask import Blueprint, render_template, request, redirect, url_for, flash, current_app

from extensions import db
from models import (
    Aula, User, Postulacion, Aviso, NIVEL_KINDER, NIVEL_PRIMARIA, NIVEL_SECUNDARIA,
    NIVELES, NIVELES_LABEL, GRADOS_KINDER, GRADOS_PRIMARIA, GRADOS_SECUNDARIA,
)

bp = Blueprint("public", __name__)


@bp.route("/")
def inicio():
    avisos = Aviso.query.filter_by(publicado=True).order_by(Aviso.fecha.desc()).limit(3).all()
    total_est = User.query.filter_by(role="estudiante").count()
    total_doc = User.query.filter_by(role="docente").count()
    total_aulas = Aula.query.count()
    inst = current_app.config["INSTITUCION"]
    return render_template("public/inicio.html", avisos=avisos,
                           total_est=total_est, total_doc=total_doc,
                           total_aulas=total_aulas, inst=inst)


@bp.route("/nosotros")
def nosotros():
    inst = current_app.config["INSTITUCION"]
    autoridades = User.query.filter(User.cargo.isnot(None)).order_by(User.role).all()
    return render_template("public/nosotros.html", inst=inst, autoridades=autoridades)


@bp.route("/niveles")
@bp.route("/niveles/<nivel>")
def niveles(nivel=None):
    inst = current_app.config["INSTITUCION"]
    if nivel not in NIVELES:
        nivel = None
    info = {
        NIVEL_KINDER: dict(titulo="Kindergarten", grados=GRADOS_KINDER,
                           descripcion="Nivel inicial (K0–K2) con metodología de inmersión, "
                                       "acompañamiento afectivo y desarrollo de la autonomía."),
        NIVEL_PRIMARIA: dict(titulo="Primaria", grados=GRADOS_PRIMARIA,
                             descripcion="Primaria de 1ro a 6to (P1–P6) con inmersión lingüística, "
                                         "lectoescritura trilingüe y vida escolar complementaria."),
        NIVEL_SECUNDARIA: dict(titulo="Secundaria", grados=GRADOS_SECUNDARIA,
                               descripcion="Secundaria de 1ro a 6to (S1–S6): grados intermedios (S1–S3) "
                                           "y superiores (S4–S6) hacia el Bachillerato y el Abitur alemán."),
    }
    return render_template("public/niveles.html", inst=inst, nivel=nivel,
                           niveles=NIVELES, niveles_label=NIVELES_LABEL, info=info)


@bp.route("/admisiones", methods=["GET", "POST"])
def admisiones():
    inst = current_app.config["INSTITUCION"]
    if request.method == "POST":
        p = Postulacion(
            apoderado=request.form.get("apoderado", "").strip(),
            estudiante=request.form.get("estudiante", "").strip(),
            nivel_solicitado=request.form.get("nivel_solicitado", ""),
            grado_solicitado=request.form.get("grado_solicitado", ""),
            email=request.form.get("email", "").strip(),
            telefono=request.form.get("telefono", "").strip(),
            mensaje=request.form.get("mensaje", "").strip(),
            estado="pendiente",
        )
        if not p.apoderado or not p.estudiante or not p.email or not p.nivel_solicitado:
            flash("Complete los campos obligatorios (apoderado, estudiante, email y nivel).", "danger")
            return render_template("public/admisiones.html", inst=inst, enviado=False,
                                   grados_por_nivel=_grados_por_nivel())
        db.session.add(p)
        db.session.commit()
        flash("Su postulación fue registrada. Secretaría se comunicará con usted.", "success")
        return render_template("public/admisiones.html", inst=inst, enviado=True,
                               grados_por_nivel=_grados_por_nivel())
    return render_template("public/admisiones.html", inst=inst, enviado=False,
                           grados_por_nivel=_grados_por_nivel())


def _grados_por_nivel():
    return {
        NIVEL_KINDER: GRADOS_KINDER,
        NIVEL_PRIMARIA: GRADOS_PRIMARIA,
        NIVEL_SECUNDARIA: GRADOS_SECUNDARIA,
    }


@bp.route("/servicios")
def servicios():
    inst = current_app.config["INSTITUCION"]
    from models import MenuSemanal
    from datetime import date, timedelta
    hoy = date.today()
    lunes = hoy - timedelta(days=hoy.weekday())
    menu = MenuSemanal.query.filter(MenuSemanal.fecha >= lunes).order_by(MenuSemanal.fecha).all()
    return render_template("public/servicios.html", inst=inst, menu=menu)


@bp.route("/contacto")
def contacto():
    inst = current_app.config["INSTITUCION"]
    return render_template("public/contacto.html", inst=inst)
