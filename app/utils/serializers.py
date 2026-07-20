"""Helpers to serialize MongoDB documents into JSON-safe dicts."""
from datetime import datetime
from bson import ObjectId


def serialize_doc(doc: dict) -> dict:
    """Recursively convert a Mongo document into a JSON-serializable dict."""
    if doc is None:
        return None
    result = {}
    for key, value in doc.items():
        if key == "_id":
            result["id"] = str(value)
        elif isinstance(value, ObjectId):
            result[key] = str(value)
        elif isinstance(value, datetime):
            result[key] = value.isoformat() + "Z" if value.tzinfo is None else value.isoformat()
        elif isinstance(value, list):
            result[key] = [
                serialize_doc(v) if isinstance(v, dict)
                else (str(v) if isinstance(v, ObjectId) else v)
                for v in value
            ]
        elif isinstance(value, dict):
            result[key] = serialize_doc(value)
        else:
            result[key] = value
    return result


def serialize_list(docs) -> list:
    return [serialize_doc(doc) for doc in docs]


def to_object_id(id_str: str) -> ObjectId:
    from app.utils.exceptions import ValidationError
    try:
        return ObjectId(id_str)
    except Exception:
        raise ValidationError(f"Invalid ID format: {id_str}")
