import uuid
from pathlib import Path

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from sqlalchemy.orm import Session

from app.auth import get_current_user
from app.config import get_settings
from app.database import get_db
from app.models import UploadedFile, User
from app.schemas import FileOut


router = APIRouter(prefix="/api/files", tags=["files"])

ALLOWED_MIME_TYPES = {"image/png", "image/jpeg", "image/jpg", "image/webp"}
MAX_SIZE_BYTES = 10 * 1024 * 1024


@router.post("/upload", response_model=FileOut)
async def upload_file(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> FileOut:
    if file.content_type not in ALLOWED_MIME_TYPES:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Unsupported image type")

    content = await file.read()
    if len(content) > MAX_SIZE_BYTES:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Image is too large")

    settings = get_settings()
    user_dir = settings.upload_path / str(current_user.id)
    user_dir.mkdir(parents=True, exist_ok=True)
    suffix = Path(file.filename or "upload.png").suffix or ".png"
    file_id = uuid.uuid4()
    storage_path = user_dir / f"{file_id}{suffix}"
    storage_path.write_bytes(content)

    public_url = f"/uploads/{current_user.id}/{storage_path.name}"
    row = UploadedFile(
        id=file_id,
        user_id=current_user.id,
        original_name=file.filename or storage_path.name,
        storage_path=str(storage_path),
        public_url=public_url,
        mime_type=file.content_type or "application/octet-stream",
        size_bytes=len(content),
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return FileOut(
        id=row.id,
        url=row.public_url,
        original_name=row.original_name,
        mime_type=row.mime_type,
        size_bytes=row.size_bytes,
    )
