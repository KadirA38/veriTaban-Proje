from collections import defaultdict
from datetime import timedelta

from app.repositories.room_repository import RoomRepository, SeasonalPriceRepository


class RoomService:
    def __init__(self, room_repository=None):
        self.rooms = room_repository or RoomRepository()
        self.seasonal_prices = SeasonalPriceRepository()

    def find_available_rooms(
        self, check_in_date, check_out_date, room_type_id=None, guest_count=None
    ):
        """Boş odalar (sp_find_available_rooms) ve her biri için konaklama tutarı.

        guest_count verilirse kapasitesi yetmeyen odalar listeden çıkarılır.

        Tutar yalnızca bilgi amaçlıdır: her gece kendi sezon fiyatıyla toplanır.
        Faturadaki kesin tutarı check-out sırasında sp_calculate_stay_total hesaplar.
        """
        rooms = self.rooms.find_available(check_in_date, check_out_date, room_type_id)
        if guest_count is not None:
            rooms = [room for room in rooms if int(room["capacity"]) >= guest_count]
        nights = (check_out_date - check_in_date).days
        quotes = self.price_quotes(check_in_date, check_out_date)
        return [
            {
                **room,
                "nights": nights,
                "total_price": quotes.get(int(room["room_type_id"])),
            }
            for room in rooms
        ]

    def price_quotes(self, check_in_date, check_out_date):
        """{oda_tipi_id: toplam_tutar}. Fiyatı eksik gecesi olan tip listeye girmez."""
        nights = (check_out_date - check_in_date).days
        totals = defaultdict(float)
        priced_nights = defaultdict(int)
        prices = self.seasonal_prices.overlapping(check_in_date, check_out_date)
        for offset in range(nights):
            night = check_in_date + timedelta(days=offset)
            for price in prices:
                if price.valid_from <= night < price.valid_to:
                    totals[price.room_type_id] += float(price.nightly_rate)
                    priced_nights[price.room_type_id] += 1
        return {
            room_type_id: round(total, 2)
            for room_type_id, total in totals.items()
            if priced_nights[room_type_id] == nights
        }

    def is_room_available(self, room_id, check_in_date, check_out_date):
        available_rooms = self.rooms.find_available(check_in_date, check_out_date)
        return any(int(room["room_id"]) == room_id for room in available_rooms)
