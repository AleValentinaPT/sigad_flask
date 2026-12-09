"""Configuración de la aplicación Flask."""
import os


def _normalize_db_url(url: str) -> str:
    if url.startswith("postgres://"):
        return url.replace("postgres://", "postgresql+psycopg://", 1)
    if url.startswith("postgresql://") and "+psycopg" not in url and "+psycopg2" not in url:
        return url.replace("postgresql://", "postgresql+psycopg://", 1)
    return url


class Config:
    BASE_DIR = os.path.abspath(os.path.dirname(__file__))

    _raw_db_url = os.environ.get("DATABASE_URL")
    SQLALCHEMY_DATABASE_URI = (
        _normalize_db_url(_raw_db_url)
        if _raw_db_url
        else "sqlite:///" + os.path.join(BASE_DIR, "instance", "sigad.db")
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SECRET_KEY = os.environ.get("SECRET_KEY", "sigad-mariscal-braun-clave-dev-2026")

    GESTION = 2026

    UPLOAD_FOLDER = os.path.join(BASE_DIR, "instance", "uploads")
    MAX_CONTENT_LENGTH = 8 * 1024 * 1024  # 8 MB máximo por archivo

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