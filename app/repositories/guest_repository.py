from sqlalchemy import or_, select

from app.entities import Guest
from app.repositories.base_repository import BaseRepository


class GuestRepository(BaseRepository):
    model = Guest

    def find_by_email(self, email):
        return self.find_one(email=email)

    def search(self, term=None, limit=50):
        """Ad, soyad, e-posta veya kimlik numarasında arama (resepsiyon için)."""
        statement = select(Guest)
        if term:
            pattern = f"%{term}%"
            statement = statement.where(
                or_(
                    Guest.first_name.ilike(pattern),
                    Guest.last_name.ilike(pattern),
                    Guest.email.ilike(pattern),
                    Guest.identity_number.ilike(pattern),
                )
            )
        statement = statement.order_by(Guest.last_name, Guest.first_name).limit(limit)
        return self.session.scalars(statement).all()
