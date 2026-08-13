import os
import uuid
from pathlib import Path

from fastapi import HTTPException, UploadFile

UPLOAD_ROOT = Path(os.getenv("UPLOAD_DIR", "media"))
PROFILE_PIC_DIR = UPLOAD_ROOT / "profile_pics"

ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".gif"}
MAX_FILE_SIZE = 5 * 1024 * 1024  # 5 MB


# ── Helpers ────────────────────────────────────────────────

def ensure_upload_dirs() -> Path:
    PROFILE_PIC_DIR.mkdir(parents=True, exist_ok=True)
    return UPLOAD_ROOT


def _validate_image(file: UploadFile) -> None:
    ext = Path(file.filename or "").suffix.lower()

    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail="Only jpg, jpeg, png, webp, gif images are allowed"
        )

    file.file.seek(0, os.SEEK_END)
    size = file.file.tell()
    file.file.seek(0)

    if size > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=400,
            detail="Image must be smaller than 5 MB"
        )


def save_profile_pic(file: UploadFile) -> str:
    """Saves the uploaded image and returns its relative URL.

    The stored URL is relative (e.g. /media/profile_pics/<id>.jpg)
    so that the frontend prepends its own base URL.
    """
    ensure_upload_dirs()

    _validate_image(file)

    ext = Path(file.filename or "").suffix.lower()
    filename = f"{uuid.uuid4().hex}{ext}"
    destination = PROFILE_PIC_DIR / filename

    with destination.open("wb") as f:
        while chunk := file.file.read(1024 * 1024):
            f.write(chunk)

    return f"/media/profile_pics/{filename}"


def delete_profile_pic(url: str | None) -> None:
    """Removes the stored image file from disk if it exists."""
    if not url or not url.startswith(f"/media/profile_pics/"):
        return

    filename = Path(url).name
    file_path = PROFILE_PIC_DIR / filename

    if file_path.exists():
        file_path.unlink()