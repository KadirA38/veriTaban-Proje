"""Uygulama fabrikası.

Katmanlar:
    controllers  -> HTTP isteğini okur, doğrular, servis çağırır, JSON döner
    services     -> iş kuralları ve transaction sınırı (commit/rollback)
    repositories -> veritabanı erişimi (ORM sorguları, stored procedure ve view çağrıları)
    entities     -> tabloların ORM karşılıkları
"""

from flask import Flask

from config import Config
from app.extensions import db, jwt, mail


def create_app(test_config=None):
    app = Flask(__name__)
    app.config.from_object(Config)
    if test_config:
        app.config.update(test_config)

    if not app.config.get("SQLALCHEMY_DATABASE_URI"):
        raise RuntimeError(
            "Set DATABASE_URL or DB_USER, DB_PASSWORD, DB_HOST, and DB_NAME in .env."
        )
    if not app.config.get("SECRET_KEY"):
        raise RuntimeError("Set SECRET_KEY in .env before starting the application.")
    if not app.config.get("JWT_SECRET_KEY"):
        app.config["JWT_SECRET_KEY"] = app.config["SECRET_KEY"]

    db.init_app(app)
    jwt.init_app(app)
    mail.init_app(app)

    # Entity sınıflarının SQLAlchemy'ye kaydolması için içe aktarılır.
    from app import entities  # noqa: F401

    from app.utils.errors import register_error_handlers

    register_error_handlers(app)

    from app.utils.security import register_jwt_handlers

    register_jwt_handlers(jwt)

    from app.controllers import register_blueprints

    register_blueprints(app)

    return app
