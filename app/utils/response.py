"""Consistent API response envelope helpers."""
from flask import jsonify


def success_response(message="Success", data=None, status_code=200, meta=None):
    """Build a consistent success JSON response."""
    body = {
        "success": True,
        "message": message,
        "data": data if data is not None else {},
    }
    if meta is not None:
        body["meta"] = meta
    return jsonify(body), status_code


def error_response(message="Something went wrong", status_code=400, errors=None):
    """Build a consistent error JSON response."""
    body = {
        "success": False,
        "message": message,
        "data": {},
    }
    if errors is not None:
        body["errors"] = errors
    return jsonify(body), status_code
