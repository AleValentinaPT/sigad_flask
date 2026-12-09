"""Extensiones compartidas de Flask (db, login_manager).

Mantener las instancias aquí evita imports circulares entre app.py, models.py
y los módulos de rutas (Blueprints).
"""
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager

db = SQLAlchemy()
login_manager = LoginManager()
login_manager.login_view = "auth.login"
login_manager.login_message = "Inicie sesión para acceder a su portal."
login_manager.login_message_category = "warning"
