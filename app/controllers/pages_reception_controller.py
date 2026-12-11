"""Arayüz: resepsiyonun günlük ekranı."""

from flask import Blueprint, render_template


pages_reception_bp = Blueprint("pages_reception", __name__)


@pages_reception_bp.get("/resepsiyon")
def today_page():
    """Bugünün girişleri ve çıkışları, onay bekleyenler ve otelde kalanlar."""
    return render_template("reception/today.html")
