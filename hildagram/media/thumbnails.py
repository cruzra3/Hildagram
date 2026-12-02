"""Transformación de fotos, videos y generación de miniaturas."""

# ============================================================================
# BLOQUE: Librerías de imágenes y FFmpeg.
# Función: soportar formatos heterogéneos y producir reproductores compatibles.
# FFmpeg se distribuye dentro de la dependencia imageio-ffmpeg.
# ============================================================================
import logging
import subprocess
from pathlib import Path
from PIL import Image, ImageOps, UnidentifiedImageError
import imageio_ffmpeg

LOGGER = logging.getLogger(__name__)
Image.MAX_IMAGE_PIXELS = 50_000_000


# ============================================================================
# BLOQUE: Miniatura automática de fotografía.
# Función: corregir orientación EXIF, recortar cuadrado y guardar WebP liviano.
# ============================================================================
def make_photo_thumbnail(
    source: Path, destination: Path, *, formats: tuple[str, ...] | None = None,
) -> None:
    try:
        with Image.open(source, formats=formats) as opened:
            opened.verify()
        with Image.open(source, formats=formats) as opened:
            oriented = ImageOps.exif_transpose(opened)
            rgb = oriented.convert("RGB")
            thumbnail = ImageOps.fit(rgb, (480, 480), method=Image.Resampling.LANCZOS)
            thumbnail.save(destination, "WEBP", quality=85, method=5)
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError) as exc:
        raise ValueError("La imagen no es válida o supera el límite de píxeles.") from exc


# ============================================================================
# BLOQUE: Transcodificación para teléfonos y computadoras.
# Función: convertir videos aceptados a MP4 H.264/AAC con faststart; limitar
# resolución y garantizar dimensiones pares, recomendadas para H.264.
# ============================================================================
def transcode_video(source: Path, destination: Path) -> None:
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    scale_filter = (
        "scale=1080:1920:force_original_aspect_ratio=decrease,"
        "scale=trunc(iw/2)*2:trunc(ih/2)*2"
    )
    command = [
        ffmpeg, "-nostdin", "-hide_banner", "-loglevel", "error", "-y",
        "-i", str(source), "-map", "0:v:0", "-map", "0:a:0?",
        "-vf", scale_filter, "-c:v", "libx264", "-preset", "veryfast",
        "-crf", "24", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "128k",
        "-movflags", "+faststart", str(destination),
    ]
    try:
        subprocess.run(command, check=True, capture_output=True, timeout=900)
    except (subprocess.CalledProcessError, subprocess.TimeoutExpired, OSError) as exc:
        LOGGER.exception("No se pudo transcodificar: %s", source.name)
        raise ValueError("No se pudo procesar este video. Verifica el formato y que no esté dañado.") from exc


# ============================================================================
# BLOQUE: Miniatura automática de video.
# Función: extraer fotograma con FFmpeg y producir WebP cuadrado. Si el video
# dura menos de un segundo, intentar nuevamente desde el primer fotograma.
# ============================================================================
def make_video_thumbnail(source: Path, destination: Path) -> None:
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    snapshot = destination.with_suffix(".snapshot.jpg")
    try:
        for second in (1, 0):
            command = [
                ffmpeg, "-nostdin", "-hide_banner", "-loglevel", "error", "-y",
                "-ss", str(second), "-i", str(source), "-frames:v", "1",
                str(snapshot),
            ]
            try:
                subprocess.run(command, check=True, capture_output=True, timeout=60)
            except (subprocess.CalledProcessError, subprocess.TimeoutExpired, OSError):
                pass
            if snapshot.is_file() and snapshot.stat().st_size > 0:
                make_photo_thumbnail(snapshot, destination)
                return
        raise ValueError("No se pudo obtener una miniatura del video.")
    finally:
        snapshot.unlink(missing_ok=True)
