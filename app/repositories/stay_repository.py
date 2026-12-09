from sqlalchemy import select

from app.entities import Payment, Stay, StayService
from app.repositories.base_repository import BaseRepository


class StayRepository(BaseRepository):
    model = Stay

    def find_by_reservation(self, reservation_id):
        return self.find_one(reservation_id=reservation_id)

    def calculate_total(self, stay_id):
        """sp_calculate_stay_total: her gecenin sezon fiyatı + ek hizmetler."""
        return self.call_procedure_with_output(
            "sp_calculate_stay_total", {"stay_id": stay_id}
        )

    def check_out(self, reservation_id, payment_method):
        """sp_check_out: konaklamayı kapatma, ödeme kaydı ve rezervasyonu tamamlama
        işlemlerini veritabanında TEK TRANSACTION içinde yapar. Herhangi bir adım
        hata verirse prosedür ROLLBACK yapar ve hata uygulamaya iletilir."""
        return self.call_procedure_with_output(
            "sp_check_out",
            {"reservation_id": reservation_id, "payment_method": payment_method},
        )


class StayServiceRepository(BaseRepository):
    model = StayService


class PaymentRepository(BaseRepository):
    model = Payment

    def latest_for_stay(self, stay_id):
        return self.session.scalars(
            select(Payment)
            .where(Payment.stay_id == stay_id)
            .order_by(Payment.payment_id.desc())
            .limit(1)
        ).first()
