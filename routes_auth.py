"""Rutas de autenticación: login/logout. Blueprint `auth`."""
from flask import Blueprint, render_template, request, redirect, url_for, flash, current_app
from flask_login import login_user, logout_user, current_user

from extensions import db
from models import User

bp = Blueprint("auth", __name__)


@bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("common.dashboard"))
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        user = User.query.filter_by(username=username).first()
        if user is None or not user.check_password(password):
            flash("Usuario o contraseña incorrectos.", "danger")
            return render_template("auth/login.html", username=username)
        if not user.activo:
            flash("Su cuenta está desactivada. Contacte a administración.", "warning")
            return render_template("auth/login.html", username=username)
        login_user(user, remember=bool(request.form.get("remember")))
        flash(f"Bienvenido/a, {user.nombres}.", "success")
        return redirect(url_for("common.dashboard"))
    return render_template("auth/login.html", username="")


@bp.route("/logout")
def logout():
    logout_user()
    flash("Sesión cerrada correctamente.", "info")
    return redirect(url_for("public.inicio"))
