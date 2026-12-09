from sqlalchemy import text

from app.extensions import db


class SystemRepository:
    def ping(self):
        db.session.execute(text("SELECT 1"))
