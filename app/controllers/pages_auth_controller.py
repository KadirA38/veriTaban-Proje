"""Arayüz: giriş ve kayıt sayfaları.

Sayfalar yalnızca HTML iskeletini döner; veriler sayfadaki JavaScript ile
/api uç noktalarından alınır.
"""

from flask import Blueprint, render_template


pages_auth_bp = Blueprint("pages_auth", __name__)


@pages_auth_bp.get("/giris")
def login_page():
    return render_template("auth/login.html")


@pages_auth_bp.get("/kayit")
def register_page():
    return render_template("auth/register.html")
