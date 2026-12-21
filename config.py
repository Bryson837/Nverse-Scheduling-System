import os

basedir = os.path.abspath(os.path.dirname(__file__))

_DEFAULT_KEY = "dev-secret-key-change-in-production"


class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY", _DEFAULT_KEY)
    SQLALCHEMY_DATABASE_URI = os.environ.get(
        "SQLALCHEMY_DATABASE_URI",
        "sqlite:///" + os.path.join(basedir, "instance", "nverse.db"),
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # Warn loudly if running with the default key outside of local dev
    if SECRET_KEY == _DEFAULT_KEY and os.environ.get("FLASK_ENV") == "production":
        raise RuntimeError(
            "SECRET_KEY is not set. "
            "Copy .env.example to .env and set a real secret key before deploying."
        )
