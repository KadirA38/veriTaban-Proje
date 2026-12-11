"""Arayüz: yönetici sayfaları."""

from flask import Blueprint, render_template


pages_admin_bp = Blueprint("pages_admin", __name__)


@pages_admin_bp.get("/yonetim")
def manage_page():
    """Oda tipi, oda, sezon fiyatı, ek hizmet ve personel yönetimi (?kaynak=)."""
    return render_template("admin/manage.html")


@pages_admin_bp.get("/yonetim/raporlar")
def reports_page():
    """Aylık doluluk ve gelir raporu, yıllık grafikler ve işlem geçmişi."""
    return render_template("admin/reports.html")
