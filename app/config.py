import os

from dotenv import load_dotenv


class BaseConfig:
    DEBUG = False
    TESTING = False
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    DATABASE_FALLBACK = None
    JWT_EXPIRATION_MINUTES = 60

    @classmethod
    def init_app(cls, app):
        load_dotenv()

        app.config["JWT_SECRET"] = os.getenv("JWT_SECRET")
        app.config["DATABASE_URL"] = os.getenv("DATABASE_URL")

        database_url = (
            app.config["DATABASE_URL"] or cls.DATABASE_FALLBACK
        )

        if not database_url:
            raise RuntimeError("DATABASE_URL is required")

        app.config["SQLALCHEMY_DATABASE_URI"] = database_url


class DevelopmentConfig(BaseConfig):
    DEBUG = True
    DATABASE_FALLBACK = "sqlite:///dev.db"


class TestingConfig(BaseConfig):
    TESTING = True


class ProductionConfig(BaseConfig):
    pass


CONFIG_MAP = {
    "development": DevelopmentConfig,
    "testing": TestingConfig,
    "production": ProductionConfig,
}
