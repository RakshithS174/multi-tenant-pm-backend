"""Shared pytest fixtures: a fully isolated Flask app using mongomock + fakeredis."""
import pytest
import mongomock
import fakeredis

from app import create_app
from app.config import TestConfig
import app.extensions as extensions


@pytest.fixture()
def app():
    # Patch Mongo/Redis initializers before creating the app so mocks are used.
    real_init_mongo = extensions.init_mongo
    real_init_redis = extensions.init_redis

    def fake_init_mongo(flask_app_instance):
        client = mongomock.MongoClient()
        extensions.mongo_client = client
        extensions.db = client[flask_app_instance.config["MONGO_DB_NAME"]]
        return extensions.db

    def fake_init_redis(flask_app_instance):
        extensions.redis_client = fakeredis.FakeStrictRedis(decode_responses=True)
        return extensions.redis_client

    extensions.init_mongo = fake_init_mongo
    extensions.init_redis = fake_init_redis

    from app import __init__ as app_module
    app_module.init_mongo = fake_init_mongo
    app_module.init_redis = fake_init_redis

    flask_app = create_app(TestConfig)
    flask_app.config.update({"TESTING": True})

    yield flask_app

    extensions.init_mongo = real_init_mongo
    extensions.init_redis = real_init_redis


@pytest.fixture()
def client(app):
    return app.test_client()


@pytest.fixture()
def registered_org(client):
    """Register an organization and return its tokens/user/org payload."""
    payload = {
        "organization_name": "Acme Corp",
        "organization_slug": "acme",
        "admin_name": "Alice Admin",
        "admin_email": "alice@acme.com",
        "admin_password": "SuperSecret123",
    }
    resp = client.post("/api/v1/auth/register-organization", json=payload)
    return resp.get_json()["data"]


@pytest.fixture()
def auth_headers(registered_org):
    token = registered_org["access_token"]
    return {"Authorization": f"Bearer {token}"}
