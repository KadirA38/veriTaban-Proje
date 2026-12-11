"""E-posta bildirimleri.

Rezervasyon onaylanınca misafire e-posta gönderilir. E-posta sunucusu
ayarlanmamışsa (MAIL_SERVER boş) e-posta gönderilmez, içeriği uygulama loguna
yazılır. Gönderim hatası rezervasyon işlemini asla bozmaz: onay zaten veritabanına
yazılmıştır, sonuç yalnızca bildirim durumu olarak döner.
"""

from flask import current_app, has_request_context, render_template, request
from flask_mail import Message

from app.extensions import mail
from app.services.room_service import RoomService


class NotificationService:
    def reservation_confirmed(self, reservation):
        guest = reservation.guest
        room = reservation.room
        context = {
            "guest_name": f"{guest.first_name} {guest.last_name}",
            "reservation_id": reservation.reservation_id,
            "room_number": room.room_number,
            "room_type": room.room_type.type_name,
            "check_in_date": reservation.check_in_date.strftime("%d.%m.%Y"),
            "check_out_date": reservation.check_out_date.strftime("%d.%m.%Y"),
            "nights": (reservation.check_out_date - reservation.check_in_date).days,
            "guest_count": reservation.guest_count,
            "special_requests": reservation.special_requests,
            "estimated_total": self._estimated_total(reservation),
            "reservations_url": self._reservations_url(),
        }
        subject = f"Rezervasyonunuz onaylandı (no {reservation.reservation_id}) | Kıyı Otel"
        text_body = render_template("email/reservation_confirmed.txt", **context)
        html_body = render_template("email/reservation_confirmed.html", **context)
        return self._send(guest.email, subject, text_body, html_body)

    # --- Yardımcılar -------------------------------------------------------------

    def _send(self, recipient, subject, text_body, html_body):
        logger = current_app.logger
        if not current_app.config.get("MAIL_SERVER"):
            logger.warning(
                "E-posta ayarı yok (MAIL_SERVER); e-posta gönderilmedi, içerik:\n"
                "Kime: %s\nKonu: %s\n\n%s",
                recipient,
                subject,
                text_body,
            )
            return {"sent": False, "mode": "log", "to": recipient}

        try:
            mail.send(
                Message(
                    subject=subject,
                    recipients=[recipient],
                    body=text_body,
                    html=html_body,
                )
            )
        except Exception:  # SMTP/ağ hataları onayı geri almamalı
            logger.exception("Rezervasyon onay e-postası gönderilemedi: %s", recipient)
            return {"sent": False, "mode": "error", "to": recipient}

        logger.info("Rezervasyon onay e-postası gönderildi: %s", recipient)
        return {"sent": True, "mode": "smtp", "to": recipient}

    @staticmethod
    def _estimated_total(reservation):
        quotes = RoomService().price_quotes(
            reservation.check_in_date, reservation.check_out_date
        )
        total = quotes.get(reservation.room.room_type_id)
        if total is None:
            return None
        return f"{total:,.2f} TL".replace(",", "X").replace(".", ",").replace("X", ".")

    @staticmethod
    def _reservations_url():
        if has_request_context():
            return f"{request.host_url}rezervasyonlarim"
        return None
