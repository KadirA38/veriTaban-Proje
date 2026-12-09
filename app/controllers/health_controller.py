from flask import Blueprint, current_app
from sqlalchemy.exc import SQLAlchemyError

from app.repositories.system_repository import SystemRepository


health_bp = Blueprint("health", __name__, url_prefix="/api")


@health_bp.get("/health")
def health_check():
    try:
        SystemRepository().ping()
    except SQLAlchemyError:
        current_app.logger.exception("Database health check failed.")
        return {"status": "unavailable", "database": "unreachable"}, 503
    return {"status": "ok", "database": "connected"}, 200
