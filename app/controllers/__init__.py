"""Controller katmanı: HTTP uç noktaları (Flask blueprint'leri)."""


def register_blueprints(app):
    from app.controllers.auth_controller import auth_bp
    from app.controllers.health_controller import health_bp
    from app.controllers.reservation_controller import reservation_bp
    from app.controllers.room_controller import room_bp

    for blueprint in (health_bp, auth_bp, room_bp, reservation_bp):
        app.register_blueprint(blueprint)
