"""Fábrica de la aplicación Flask — SIGAD (Colegio Alemán "Mariscal Braun").

Arquitectura:
  - Capa de datos:        models.py (SQLAlchemy ORM, SQLite relacional)
  - Lógica/acceso:        decorators.py (matriz de permisos por rol/nivel)
  - Presentación:         templates/ (Jinja2 + Bootstrap 5)
  - Rutas por portal:     routes_public / routes_auth / routes_common /
                          routes_estudiante / routes_docente /
                          routes_secretaria / routes_admin (Blueprints)
"""
import os
from flask import Flask, render_template, redirect, url_for, flash, current_app
from flask_login import current_user

from extensions import db, login_manager
from config import Config


def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)

    # carpetas necesarias
    os.makedirs(os.path.join(app.config["BASE_DIR"], "instance"), exist_ok=True)
    os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)

    # inicializar extensiones
    db.init_app(app)
    login_manager.init_app(app)

    # user loader (Flask-Login)
    from models import User
    @login_manager.user_loader
    def load_user(uid):
        return db.session.get(User, int(uid))

    # registrar blueprints
    from routes_public import bp as public_bp
    from routes_auth import bp as auth_bp
    from routes_common import bp as common_bp
    from routes_estudiante import bp as est_bp
    from routes_docente import bp as doc_bp
    from routes_secretaria import bp as sec_bp
    from routes_admin import bp as admin_bp

    app.register_blueprint(public_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(common_bp)
    app.register_blueprint(est_bp, url_prefix="/estudiante")
    app.register_blueprint(doc_bp, url_prefix="/docente")
    app.register_blueprint(sec_bp, url_prefix="/secretaria")
    app.register_blueprint(admin_bp, url_prefix="/admin")

    # contexto global para plantillas
    @app.context_processor
    def inject_globals():
        return {
            "inst": current_app.config["INSTITUCION"],
            "gestion": current_app.config["GESTION"],
            "current_user": current_user,
        }

    # crear tablas y sembrar en arranque
    with app.app_context():
        db.create_all()
        from seed import seed
        seed()
        db.session.commit()

    # manejadores de error
    @app.errorhandler(403)
    def forbidden(e):
        return render_template("errors/403.html"), 403

    @app.errorhandler(404)
    def not_found(e):
        return render_template("errors/404.html"), 404

    @app.errorhandler(500)
    def server_error(e):
        return render_template("errors/500.html"), 500

    return app


app = create_app()


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5050, debug=True)
