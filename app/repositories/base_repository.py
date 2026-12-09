from sqlalchemy import select, text

from app.extensions import db


class BaseRepository:
    """Ortak CRUD işlemleri. Commit yapmaz; transaction sınırı servis katmanındadır."""

    model = None

    @property
    def session(self):
        return db.session

    def get(self, entity_id):
        return self.session.get(self.model, entity_id)

    def list(self, order_by=None, **filters):
        statement = select(self.model).filter_by(**filters)
        if order_by is not None:
            statement = statement.order_by(order_by)
        return self.session.scalars(statement).all()

    def find_one(self, **filters):
        return self.session.scalars(
            select(self.model).filter_by(**filters).limit(1)
        ).first()

    def add(self, entity):
        self.session.add(entity)
        self.session.flush()
        return entity

    def delete(self, entity):
        self.session.delete(entity)
        self.session.flush()

    # --- Stored procedure / view yardımcıları ---------------------------------

    def call_procedure(self, name, params):
        """Sonuç kümesi döndüren bir prosedürü çağırır, satırları sözlük listesi verir."""
        placeholders = ", ".join(f":{key}" for key in params)
        result = self.session.execute(text(f"CALL {name}({placeholders})"), params)
        try:
            return [dict(row) for row in result.mappings().all()]
        finally:
            result.close()

    def query_view(self, view_name, where=None, params=None, order_by=None):
        sql = f"SELECT * FROM {view_name}"
        if where:
            sql += f" WHERE {where}"
        if order_by:
            sql += f" ORDER BY {order_by}"
        result = self.session.execute(text(sql), params or {})
        return [dict(row) for row in result.mappings().all()]
