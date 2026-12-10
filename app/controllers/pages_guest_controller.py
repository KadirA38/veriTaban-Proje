"""Arayüz: misafir sayfaları."""

from flask import Blueprint, render_template


pages_guest_bp = Blueprint("pages_guest", __name__)


@pages_guest_bp.get("/rezervasyonlarim")
def my_reservations_page():
    """Yaklaşan rezervasyonlar, geçmiş konaklamalar ve iptal edilenler."""
    return render_template("guest/reservations.html")
