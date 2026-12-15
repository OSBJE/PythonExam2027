from flask import Flask, current_app

from API.container import ServiceContainer

""" her fortæller vi falsk at vores endpoint skal kommunikere med vores Logic lag,
eller mere præcis vores services som ligger i logic laget"""
"""Container refere bare til groupering af klasser i vores program, se container.py"""
def services() -> ServiceContainer:
    return current_app.extensions["services"]

"""Her fortæller vi flask frameworket hvad for nogle endpoints we har """
""" Uden registering her vil Flask ikke kunne kalde endpoints."""
def register_blueprints(app: Flask) -> None:
    from API.routes.auth_routes import bp as auth_bp
    from API.routes.jump_routes import bp as jump_bp
    from API.routes.meta_routes import bp as meta_bp
    from API.routes.user_routes import bp as user_bp
    from API.routes.weather_routes import bp as weather_bp


    # Det er vigtigt at forstå at et blueprint, er hvordan vi registere forskellige klasser
    # i vores application som endpoints i Flask framework
    for blueprint in (meta_bp, auth_bp, user_bp, jump_bp, weather_bp):
        app.register_blueprint(blueprint)
