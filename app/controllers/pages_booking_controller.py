"""Arayüz: ana sayfa (boş oda arama ve rezervasyon)."""

from flask import Blueprint, render_template


pages_booking_bp = Blueprint("pages_booking", __name__)


@pages_booking_bp.get("/")
def search_page():
    """Herkese açık arama. Rezervasyon için misafir girişi gerekir."""
    return render_template("booking/search.html")
