"""Reusable decorators: JWT auth, RBAC, schema validation, response caching."""
import json
from functools import wraps

from flask import request, g, jsonify
from marshmallow import ValidationError as MarshmallowValidationError

from app.utils.security import decode_token
from app.utils.exceptions import UnauthorizedError, ForbiddenError, ValidationError
from app.extensions import get_redis


def token_required(f):
    """Require a valid JWT access token; populate flask.g with the identity."""

    @wraps(f)
    def decorated(*args, **kwargs):
        auth_header = request.headers.get("Authorization", "")
        if not auth_header.startswith("Bearer "):
            raise UnauthorizedError("Missing or malformed Authorization header")
        token = auth_header.split(" ", 1)[1].strip()
        payload = decode_token(token)
        if payload.get("type") != "access":
            raise UnauthorizedError("Invalid token type; access token required")

        # Reject tokens that were blacklisted on logout.
        redis_client = get_redis()
        if redis_client.get(f"blacklist:{payload.get('jti')}"):
            raise UnauthorizedError("Token has been revoked")

        g.user_id = payload["sub"]
        g.organization_id = payload["organization_id"]
        g.role = payload["role"]
        g.jti = payload.get("jti")
        return f(*args, **kwargs)

    return decorated


def role_required(*allowed_roles):
    """Restrict an endpoint to the given set of roles."""

    def decorator(f):
        @wraps(f)
        def decorated(*args, **kwargs):
            if getattr(g, "role", None) not in allowed_roles:
                raise ForbiddenError(
                    f"Role '{getattr(g, 'role', None)}' is not permitted to access this resource"
                )
            return f(*args, **kwargs)

        return decorated

    return decorator


def validate_schema(schema_cls):
    """Validate request.json against a marshmallow schema and inject it."""

    def decorator(f):
        @wraps(f)
        def decorated(*args, **kwargs):
            json_data = request.get_json(silent=True) or {}
            schema = schema_cls()
            try:
                validated = schema.load(json_data)
            except MarshmallowValidationError as err:
                raise ValidationError("Validation failed", errors=err.messages)
            kwargs["validated_data"] = validated
            return f(*args, **kwargs)

        return decorated

    return decorator


def cache_response(ttl_seconds=60, key_prefix="cache"):
    """Cache a JSON-serializable view's response in Redis for ttl_seconds."""

    def decorator(f):
        @wraps(f)
        def decorated(*args, **kwargs):
            redis_client = get_redis()
            org_id = getattr(g, "organization_id", "anon")
            cache_key = f"{key_prefix}:{org_id}:{request.full_path}"
            cached = redis_client.get(cache_key)
            if cached:
                return jsonify(json.loads(cached)), 200
            result = f(*args, **kwargs)
            try:
                body, status_code = result
                if status_code == 200:
                    redis_client.setex(cache_key, ttl_seconds, json.dumps(body.get_json()))
            except Exception:
                pass
            return result

        return decorated

    return decorator
