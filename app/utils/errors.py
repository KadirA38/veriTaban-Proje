from flask import current_app
from sqlalchemy.exc import DBAPIError, IntegrityError
from werkzeug.exceptions import HTTPException

from app.extensions import db


# MySQL hata kodları
MYSQL_SIGNAL = 1644          # SIGNAL SQLSTATE '45000' (tetikleyici / prosedür iş kuralı)
MYSQL_DUPLICATE_KEY = 1062
MYSQL_ROW_IS_REFERENCED = 1451
MYSQL_NO_REFERENCED_ROW = 1452
MYSQL_CHECK_VIOLATION = 3819


class ApiError(Exception):
    """Servis katmanının fırlattığı, HTTP yanıtına dönüşen hata."""

    def __init__(self, message, status_code=400):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


class NotFoundError(ApiError):
    def __init__(self, message="Resource not found."):
        super().__init__(message, 404)


class ConflictError(ApiError):
    def __init__(self, message):
        super().__init__(message, 409)


def _mysql_error(error):
    """DBAPI hatasından (kod, mesaj) çıkarır; MySQL dışı sürücülerde kod None olur."""
    args = getattr(error.orig, "args", ())
    if len(args) >= 2 and isinstance(args[0], int):
        return args[0], str(args[1])
    return None, str(error.orig)


def register_error_handlers(app):
    @app.errorhandler(ApiError)
    def handle_api_error(error):
        db.session.rollback()
        return {"error": error.message}, error.status_code

    @app.errorhandler(DBAPIError)
    def handle_database_error(error):
        db.session.rollback()
        code, message = _mysql_error(error)

        # Veritabanı seviyesindeki iş kuralları (çakışan rezervasyon, geçersiz
        # durum geçişi, eksik sezon fiyatı...) SIGNAL ile gelir; mesaj aynen iletilir.
        if code == MYSQL_SIGNAL:
            return {"error": message}, 409
        if code == MYSQL_DUPLICATE_KEY or (
            code is None and isinstance(error, IntegrityError) and "UNIQUE" in message
        ):
            return {"error": "A record with the same unique value already exists."}, 409
        if code == MYSQL_ROW_IS_REFERENCED:
            return {"error": "The record is in use by other records and cannot be deleted."}, 409
        if code == MYSQL_NO_REFERENCED_ROW:
            return {"error": "A referenced record does not exist."}, 400
        if code == MYSQL_CHECK_VIOLATION:
            return {"error": "A value violates a database check constraint."}, 400

        current_app.logger.exception("Unhandled database error.")
        return {"error": "The database could not complete the request."}, 503

    @app.errorhandler(HTTPException)
    def handle_http_error(error):
        return {"error": error.description}, error.code
