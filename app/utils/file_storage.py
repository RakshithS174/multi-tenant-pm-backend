"""Local filesystem storage helper for uploaded attachments.

Abstracted behind simple functions so the storage backend (local disk here,
S3/GCS in a real cloud deployment) can be swapped without touching services.
"""
import os
import uuid

from flask import current_app
from werkzeug.utils import secure_filename

from app.utils.exceptions import ValidationError


def allowed_file(filename: str) -> bool:
    if "." not in filename:
        return False
    ext = filename.rsplit(".", 1)[1].lower()
    return ext in current_app.config["ALLOWED_EXTENSIONS"]


def save_file(file_storage, organization_id: str) -> dict:
    """Persist an uploaded werkzeug FileStorage to disk under a per-org folder."""
    if file_storage is None or file_storage.filename == "":
        raise ValidationError("No file provided")

    if not allowed_file(file_storage.filename):
        raise ValidationError("File type not allowed")

    original_name = secure_filename(file_storage.filename)
    unique_name = f"{uuid.uuid4().hex}_{original_name}"

    org_folder = os.path.join(current_app.config["UPLOAD_FOLDER"], organization_id)
    os.makedirs(org_folder, exist_ok=True)

    full_path = os.path.join(org_folder, unique_name)
    file_storage.save(full_path)

    size_bytes = os.path.getsize(full_path)

    return {
        "original_name": original_name,
        "stored_name": unique_name,
        "path": full_path,
        "size_bytes": size_bytes,
        "content_type": file_storage.content_type,
    }


def delete_file(path: str) -> bool:
    try:
        if os.path.exists(path):
            os.remove(path)
            return True
    except OSError:
        pass
    return False
