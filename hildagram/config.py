"""Configuración central de Hildagram. Cada responsabilidad está documentada por bloques."""

# ============================================================================
# BLOQUE: Importaciones y rutas invariables.
# Función: localizar el proyecto sin depender del directorio desde el que se
# ejecuta Streamlit y declarar las carpetas que utilizarán los demás módulos.
# ============================================================================
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_ROOT / "data"
MEDIA_DIR = PROJECT_ROOT / "media"
PHOTO_DIR = MEDIA_DIR / "photos"
VIDEO_DIR = MEDIA_DIR / "videos"
THUMB_DIR = MEDIA_DIR / "thumbnails"
TRASH_DIR = MEDIA_DIR / ".trash"
DATABASE_PATH = DATA_DIR / "hildagram.db"
ASSETS_DIR = PROJECT_ROOT / "assets"

# ============================================================================
# BLOQUE: Límites y formatos publicados.
# Función: evitar archivos inesperados o excesivos y determinar qué formato
# acepta el reproductor. El servidor Streamlit también aplica su propio tope.
# ============================================================================
ALLOWED_IMAGES = {".jpg", ".jpeg", ".png", ".webp"}
ALLOWED_VIDEOS = {".mp4", ".mov", ".m4v", ".webm"}
MAX_PHOTO_MIB = 20
MAX_FILE_BYTES = 512 * 1024 * 1024  # 512 MiB por publicación.
MAX_DESCRIPTION = 2000
MAX_TITLE = 140
PAGE_SIZE = 6

# ============================================================================
# BLOQUE: Inicialización de directorios.
# Función: preparar un repositorio persistente local en el primer arranque.
# ============================================================================
def prepare_directories() -> None:
    for folder in (DATA_DIR, PHOTO_DIR, VIDEO_DIR, THUMB_DIR, TRASH_DIR):
        folder.mkdir(parents=True, exist_ok=True)
