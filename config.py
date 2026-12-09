"""Configuración de la aplicación Flask."""
import os


class Config:
    # Carpeta base del proyecto (donde está app.py)
    BASE_DIR = os.path.abspath(os.path.dirname(__file__))

    # Base de datos relacional SQLite (se crea en instance/)
    SQLALCHEMY_DATABASE_URI = os.environ.get(
        "DATABASE_URL",
        "sqlite:///" + os.path.join(BASE_DIR, "instance", "sigad.db"),
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SECRET_KEY = os.environ.get("SECRET_KEY", "sigad-mariscal-braun-clave-dev-2026")

    # Año/gestión escolar activa
    GESTION = 2026

    # Carpeta donde se guardan las entregas de tareas subidas por los estudiantes
    UPLOAD_FOLDER = os.path.join(BASE_DIR, "instance", "uploads")
    MAX_CONTENT_LENGTH = 8 * 1024 * 1024  # 8 MB máximo por archivo

    # Datos institucionales (Colegio Alemán "Mariscal Braun")
    INSTITUCION = {
        "nombre": "Colegio Alemán «Mariscal Braun»",
        "nombre_corto": "Mariscal Braun",
        "aleman": "Deutsche Schule La Paz",
        "fundacion": "10 de mayo de 1923",
        "direccion": "Av. Alexander #100, Achumani, La Paz – Bolivia",
        "telefonos": "(+591-2) 2710812 / 777 433 99",
        "email": "info@ds-lapaz.edu.bo",
        "web": "www.ds-lapaz.edu.bo",
    }
