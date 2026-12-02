"""Repositorio físico de originales, transcodificados y miniaturas."""

# ============================================================================
# BLOQUE: Utilidades para rutas confiables.
# Función: impedir saltos de directorio cuando se resuelvan rutas de SQLite.
# ============================================================================
import os
import shutil
import tempfile
import uuid
from pathlib import Path
from typing import BinaryIO
from hildagram.config import MEDIA_DIR, TRASH_DIR, prepare_directories


def safe_media_path(relative_path: str) -> Path:
    if not relative_path or Path(relative_path).is_absolute():
        raise ValueError("Ruta multimedia inválida.")
    base = MEDIA_DIR.resolve()
    target = (base / relative_path).resolve()
    if not target.is_relative_to(base) or target == base:
        raise ValueError("Ruta multimedia fuera del repositorio.")
    return target


# ============================================================================
# BLOQUE: Recepción en archivo temporal.
# Función: escribir por partes para evitar copias gigantes en memoria y usar
# nombres aleatorios, ignorando rutas potencialmente peligrosas del navegador.
# ============================================================================
def spool_upload(uploaded: BinaryIO, suffix: str) -> Path:
    prepare_directories()
    fd, name = tempfile.mkstemp(prefix="hd_input_", suffix=suffix, dir=MEDIA_DIR)
    try:
        with os.fdopen(fd, "wb") as output:
            uploaded.seek(0)
            shutil.copyfileobj(uploaded, output, length=1024 * 1024)
    except Exception:
        Path(name).unlink(missing_ok=True)
        raise
    return Path(name)


# ============================================================================
# BLOQUE: Eliminación reversible de archivos.
# Función: mover original y miniatura a papelera temporal ANTES de borrar la
# fila SQL. Permite revertir los archivos si falla la transacción SQL.
# ============================================================================
def move_pair_to_trash(file_relative: str, thumb_relative: str) -> list[tuple[Path, Path]]:
    prepare_directories()
    moved = []
    try:
        for relative in (file_relative, thumb_relative):
            source = safe_media_path(relative)
            if not source.exists():
                continue
            destination = TRASH_DIR / f"{uuid.uuid4().hex}__{source.parent.name}__{source.name}"
            os.replace(source, destination)
            moved.append((source, destination))
        return moved
    except Exception:
        restore_from_trash(moved)
        raise


def restore_from_trash(moved: list[tuple[Path, Path]]) -> None:
    for original, trashed in reversed(moved):
        if trashed.exists():
            original.parent.mkdir(parents=True, exist_ok=True)
            os.replace(trashed, original)


def purge_trash(moved: list[tuple[Path, Path]]) -> None:
    for _, trashed in moved:
        trashed.unlink(missing_ok=True)


# ============================================================================
# BLOQUE: Reconciliación de papelera.
# Función: limpiar restos después de una caída posterior al borrado SQL.
# Al reiniciar no se reintroducen archivos ya eliminados de la base de datos.
# ============================================================================
def cleanup_stale_trash(post_exists) -> None:
    """Restaura si la ficha SQL persiste, o purga si ya se eliminó.

    post_exists: callback que recibe un UUID y devuelve True cuando sigue
    en la base de datos. Evita que una caída deje publicaciones sin archivos.
    """
    prepare_directories()
    for candidate in TRASH_DIR.iterdir():
        if not candidate.is_file():
            continue
        parts = candidate.name.split("__", 2)
        if len(parts) != 3 or parts[1] not in {"photos", "videos", "thumbnails"}:
            continue  # Nunca borrar archivos desconocidos.
        _, folder, filename = parts
        media_id = Path(filename).stem
        if post_exists(media_id):
            original = safe_media_path(f"{folder}/{filename}")
            if not original.exists():
                os.replace(candidate, original)
            else:
                candidate.unlink(missing_ok=True)
        else:
            candidate.unlink(missing_ok=True)
