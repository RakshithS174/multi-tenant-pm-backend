"""Shared extension singletons: MongoDB client, Redis client, rate limiter."""
from pymongo import MongoClient
from redis import Redis
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address

mongo_client = None
db = None
redis_client = None

limiter = Limiter(key_func=get_remote_address)


def init_mongo(app):
    """Initialize the global MongoDB client and database handle."""
    global mongo_client, db
    mongo_client = MongoClient(app.config["MONGO_URI"])
    db = mongo_client[app.config["MONGO_DB_NAME"]]
    return db


def init_redis(app):
    """Initialize the global Redis client."""
    global redis_client
    redis_client = Redis(
        host=app.config["REDIS_HOST"],
        port=app.config["REDIS_PORT"],
        db=app.config["REDIS_DB"],
        password=app.config["REDIS_PASSWORD"],
        decode_responses=True,
    )
    return redis_client


def get_db():
    """Return the active MongoDB database handle."""
    if db is None:
        raise RuntimeError("MongoDB has not been initialized. Call init_mongo first.")
    return db


def get_redis():
    """Return the active Redis client."""
    if redis_client is None:
        raise RuntimeError("Redis has not been initialized. Call init_redis first.")
    return redis_client
