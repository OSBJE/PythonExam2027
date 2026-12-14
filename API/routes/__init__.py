from flask import Flask, current_app

from API.container import ServiceContainer


def services() -> ServiceContainer:
    return current_app.extensions["services"]


def register_blueprints(app: Flask) -> None:
    from API.routes.auth_routes import bp as auth_bp
    from API.routes.jump_routes import bp as jump_bp
    from API.routes.meta_routes import bp as meta_bp
    from API.routes.user_routes import bp as user_bp
    from API.routes.weather_routes import bp as weather_bp

    for blueprint in (meta_bp, auth_bp, user_bp, jump_bp, weather_bp):
        app.register_blueprint(blueprint)
