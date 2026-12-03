from flask import Flask

from app.config import CONFIG_MAP
from app.extensions import db, migrate
from app.inventory import inventory_bp
from app.health import health_bp
from app.auth import auth_bp

def create_app(config_name="development"):
    app = Flask(__name__)

    if config_name not in CONFIG_MAP:
        raise ValueError(f"Unknown configuration: {config_name}")

    config_class = CONFIG_MAP[config_name]

    app.config.from_object(config_class)
    app.config["ENV_NAME"] = config_name

    config_class.init_app(app)

    db.init_app(app)

    from app import models

    migrate.init_app(app, db)

    app.register_blueprint(inventory_bp)
    app.register_blueprint(health_bp)
    app.register_blueprint(auth_bp)

    return app
