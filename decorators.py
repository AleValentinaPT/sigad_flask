"""Decoradores de control de acceso — implementan la matriz de permisos.

Jerarquía de roles:
  admin       → acceso total (Dirección)
  secretaria  → avisos, kárdex global (lectura), estudiantes, admisiones, menú
  docente     → gestión académica solo de sus materias/paralelos + kárdex (escritura)
  estudiante  → subportales por nivel (kinder/primaria/secundaria)
"""
from functools import wraps
from flask import abort, flash, redirect, url_for
from flask_login import current_user

from models import (
    ROL_ADMIN, ROL_SECRETARIA, ROL_DOCENTE, ROL_ESTUDIANTE,
    NIVEL_KINDER, NIVEL_PRIMARIA, NIVEL_SECUNDARIA,
)


def role_required(*roles):
    """Permite el acceso solo a los roles indicados."""
    def deco(f):
        @wraps(f)
        def wrapper(*a, **kw):
            if not current_user.is_authenticated:
                return redirect(url_for("auth.login"))
            if current_user.role not in roles:
                abort(403)
            return f(*a, **kw)
        return wrapper
    return deco


def nivel_estudiante_required(*niveles):
    """Restringe a estudiantes de ciertos niveles (subportales kínder/primaria/secundaria)."""
    def deco(f):
        @wraps(f)
        def wrapper(*a, **kw):
            if not current_user.is_authenticated:
                return redirect(url_for("auth.login"))
            if current_user.role != ROL_ESTUDIANTE:
                abort(403)
            if current_user.nivel not in niveles:
                abort(403)
            return f(*a, **kw)
        return wrapper
    return deco


def admin_required(f):
    return role_required(ROL_ADMIN)(f)


def secretaria_o_admin(f):
    return role_required(ROL_ADMIN, ROL_SECRETARIA)(f)


def docente_o_admin(f):
    return role_required(ROL_ADMIN, ROL_DOCENTE)(f)


def estudiante_required(f):
    return role_required(ROL_ESTUDIANTE)(f)


def puede_subir_tareas():
    """Estudiantes de primaria y secundaria pueden subir entregas (kínder no)."""
    return (current_user.is_authenticated
            and current_user.role == ROL_ESTUDIANTE
            and current_user.nivel in (NIVEL_PRIMARIA, NIVEL_SECUNDARIA))
