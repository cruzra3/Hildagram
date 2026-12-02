"""Lógica de negocio: validación, alta, modificación y borrado de contenido."""

# ============================================================================
# BLOQUE: Dependencias de la aplicación.
# Función: coordinar almacenamiento SQL y archivos físicos, sin depender de UI.
# ============================================================================
import logging
import os
import threading
import uuid
from datetime import date, datetime, timezone
from pathlib import Path
from hildagram.config import (
    ALLOWED_IMAGES, ALLOWED_VIDEOS, MAX_DESCRIPTION, MAX_FILE_BYTES, MAX_PHOTO_MIB, MAX_TITLE,
    MEDIA_DIR, PHOTO_DIR, VIDEO_DIR, THUMB_DIR,
)
from hildagram.data import database as db
from hildagram.media.storage import (
    safe_media_path, spool_upload, move_pair_to_trash, restore_from_trash, purge_trash,
)
from hildagram.media.thumbnails import make_photo_thumbnail, make_video_thumbnail, transcode_video

LOGGER = logging.getLogger(__name__)
DELETE_LOCK = threading.RLock()  # Sincroniza borrados en sesiones del mismo servidor.


# ============================================================================
# BLOQUE: Validación de los metadatos publicados.
# Función: garantizar título no vacío, texto acotado y fecha ISO válida.
# ============================================================================
def validate_metadata(title: str, description: str, upload_date: date | str) -> tuple[str, str, str]:
    title = title.strip()
    description = description.strip()
    if not title or len(title) > MAX_TITLE:
        raise ValueError(f"El título debe tener entre 1 y {MAX_TITLE} caracteres.")
    if len(description) > MAX_DESCRIPTION:
        raise ValueError(f"La descripción no puede exceder {MAX_DESCRIPTION} caracteres.")
    try:
        parsed_date = date.fromisoformat(str(upload_date))
    except ValueError as exc:
        raise ValueError("La fecha de publicación es inválida.") from exc
    return title, description, parsed_date.isoformat()


# ============================================================================
# BLOQUE: Validación de archivos entrantes.
# Función: clasificar según extensión, controlar tamaño y verificar que haya
# contenido. Los bytes reales también se inspeccionan al crear el recurso.
# ============================================================================
def identify_media(filename: str, file_size: int) -> tuple[str, str]:
    extension = Path(filename).suffix.lower()
    if not 0 < file_size <= MAX_FILE_BYTES:
        raise ValueError("Archivo vacío o superior al límite de 512 MiB.")
    if extension in ALLOWED_IMAGES:
        return "photo", extension
    if extension in ALLOWED_VIDEOS:
        return "video", extension
    raise ValueError("Formato no permitido. Fotos: JPG, PNG, WebP. Videos: MP4, MOV, M4V, WebM.")


# ============================================================================
# BLOQUE: Publicación atómica a nivel de aplicación.
# Función: generar nombre UUID, guardar original o MP4 y miniatura, insertar
# la ficha SQLite y retirar cualquier archivo generado si una fase falla.
# ============================================================================
def create_post(
    uploaded, title: str, description: str, upload_date: date | str, *, photo_only: bool = False,
) -> db.Post:
    title, description, upload_date = validate_metadata(title, description, upload_date)
    if photo_only:
        if Path(uploaded.name).suffix.lower() not in ALLOWED_IMAGES:
            raise ValueError("Selecciona una foto en formato JPG, PNG o WebP.")
        if not 0 < uploaded.size <= MAX_PHOTO_MIB * 1024 * 1024:
            raise ValueError(f"La foto está vacía o supera el límite de {MAX_PHOTO_MIB} MiB.")
    media_type, extension = identify_media(uploaded.name, uploaded.size)
    media_id = uuid.uuid4().hex
    final_media = (PHOTO_DIR / f"{media_id}{extension}") if media_type == "photo" else (VIDEO_DIR / f"{media_id}.mp4")
    thumbnail = THUMB_DIR / f"{media_id}.webp"
    temporary = None
    try:
        temporary = spool_upload(uploaded, extension)
        if media_type == "photo":
            expected_format = {".jpg": "JPEG", ".jpeg": "JPEG", ".png": "PNG", ".webp": "WEBP"}
            formats = (expected_format[extension],) if photo_only else None
            make_photo_thumbnail(temporary, thumbnail, formats=formats)
            os.replace(temporary, final_media)
        else:
            transcode_video(temporary, final_media)
            make_video_thumbnail(final_media, thumbnail)
        post = db.Post(
            id=media_id, media_type=media_type, title=title,
            description=description, upload_date=upload_date,
            file_path=final_media.relative_to(MEDIA_DIR).as_posix(),
            thumbnail_path=thumbnail.relative_to(MEDIA_DIR).as_posix(),
            created_at=datetime.now(timezone.utc).isoformat(timespec="seconds"),
        )
        db.insert_post(post)
        return post
    except Exception:
        final_media.unlink(missing_ok=True)
        thumbnail.unlink(missing_ok=True)
        raise
    finally:
        if temporary:
            temporary.unlink(missing_ok=True)


# ============================================================================
# BLOQUE: Mantenimiento de título, descripción y fecha.
# Función: actualizar exclusivamente los tres campos visibles de la ficha.
# ============================================================================
def edit_post(post_id: str, title: str, description: str, upload_date: date | str) -> bool:
    title, description, upload_date = validate_metadata(title, description, upload_date)
    return db.update_post(post_id, title, description, upload_date)


# ============================================================================
# BLOQUE: Borrado coordinado y reversible.
# Función: sacar ambos archivos del repositorio, borrar el registro SQLite y
# completar la eliminación física. Si SQL falla, restaurar los archivos.
# Si el borrado final falla, la papelera se depurará en un mantenimiento futuro.
# ============================================================================
def remove_post(post_id: str) -> bool:
    with DELETE_LOCK:
        # BLOQUE: Exclusión mutua y borrado en dos fases.
        # Otra sesión no puede borrar la misma publicación simultáneamente.
        post = db.get_post(post_id)
        if post is None:
            return False
        moved = move_pair_to_trash(post.file_path, post.thumbnail_path)
        try:
            deleted = db.delete_post_record(post_id)
        except Exception:
            restore_from_trash(moved)
            raise
        if not deleted:
            restore_from_trash(moved)
            return False
        try:
            purge_trash(moved)
        except OSError:
            LOGGER.warning("Pendiente de limpiar archivos en la papelera: %s", post_id)
        return True


# ============================================================================
# BLOQUE: Servicio de comentarios.
# Función: publicar comentarios breves con identidad de pantalla elegida por
# el visitante, sin implementar suscripciones ni cuentas sociales.
# ============================================================================
def publish_comment(post_id: str, author: str, body: str) -> None:
    author, body = author.strip(), body.strip()
    if not 1 <= len(author) <= 40:
        raise ValueError("El nombre debe tener entre 1 y 40 caracteres.")
    if not 1 <= len(body) <= 500:
        raise ValueError("El comentario debe tener entre 1 y 500 caracteres.")
    if db.get_post(post_id) is None:
        raise ValueError("La publicación ya no existe.")
    db.add_comment(post_id, author, body)
