"""Flask-Limiter initialization backed by Redis."""
from app.extensions import limiter


def init_rate_limiter(app):
    """Bind the shared Limiter instance to the app, using Redis storage."""
    storage_uri = app.config.get("RATELIMIT_STORAGE_URI") or (
        f"redis://:{app.config['REDIS_PASSWORD']}@{app.config['REDIS_HOST']}:{app.config['REDIS_PORT']}/{app.config['REDIS_DB']}"
        if app.config.get("REDIS_PASSWORD")
        else f"redis://{app.config['REDIS_HOST']}:{app.config['REDIS_PORT']}/{app.config['REDIS_DB']}"
    )
    app.config["RATELIMIT_STORAGE_URI"] = storage_uri
    app.config["RATELIMIT_DEFAULT"] = app.config.get("RATE_LIMIT_DEFAULT", "200 per hour")
    limiter.init_app(app)
    return limiter
