"""Arayüz: resepsiyonun konaklama hesabı, oda durumu ve yeni rezervasyon sayfaları."""

from flask import Blueprint, render_template


pages_reception_tools_bp = Blueprint("pages_reception_tools", __name__)


@pages_reception_tools_bp.get("/resepsiyon/konaklama/<int:stay_id>")
def stay_page(stay_id):
    """Konaklama hesabı: ek hizmetler, ödemeler ve check-out."""
    return render_template("reception/stay.html", stay_id=stay_id)


@pages_reception_tools_bp.get("/resepsiyon/odalar")
def rooms_page():
    """Anahtar panosu (oda durumları) ve bekleyen temizlikler."""
    return render_template("reception/rooms.html")


@pages_reception_tools_bp.get("/resepsiyon/rezervasyon")
def new_reservation_page():
    """Misafir adına rezervasyon (telefonla veya resepsiyonda gelen talepler)."""
    return render_template("reception/new_reservation.html")
