"""Pruebas de la capa de datos y del repositorio multimedia de Hildagram."""

# ============================================================================
# BLOQUE: Preparación de un repositorio aislado para pruebas.
# Función: verificar CRUD sin modificar la galería real del usuario.
# ============================================================================
from datetime import date
from io import BytesIO
from pathlib import Path
import subprocess

import pytest
from PIL import Image
import imageio_ffmpeg
from streamlit.testing.v1 import AppTest

from hildagram.backend import service
from hildagram.config import MAX_PHOTO_MIB
from hildagram.data import database as db
from hildagram.media import storage


class FakeUpload(BytesIO):
    # BLOQUE: Archivo de prueba compatible con UploadedFile de Streamlit.
    def __init__(self, name: str, content: bytes):
        super().__init__(content)
        self.name = name
        self.size = len(content)


@pytest.fixture
def isolated_repo(tmp_path, monkeypatch):
    # BLOQUE: Redirección de SQL, originales, miniaturas y papelera.
    media = tmp_path / "media"
    photos, videos, thumbs, trash = (media / "photos", media / "videos", media / "thumbnails", media / ".trash")
    for folder in (photos, videos, thumbs, trash):
        folder.mkdir(parents=True)
    monkeypatch.setattr(db, "DATABASE_PATH", tmp_path / "test.db")
    monkeypatch.setattr(service, "MEDIA_DIR", media)
    monkeypatch.setattr(service, "PHOTO_DIR", photos)
    monkeypatch.setattr(service, "VIDEO_DIR", videos)
    monkeypatch.setattr(service, "THUMB_DIR", thumbs)
    monkeypatch.setattr(storage, "MEDIA_DIR", media)
    monkeypatch.setattr(storage, "TRASH_DIR", trash)
    db.initialize_database()
    return media


# ============================================================================
# BLOQUE: Prueba integral de fotografía.
# Función: comprobar miniatura WebP, inserción, edición, búsqueda, comentarios
# y eliminación tanto de SQL como del almacenamiento físico.
# ============================================================================
def test_photo_crud_and_search(isolated_repo):
    output = BytesIO()
    Image.new("RGB", (900, 650), (215, 52, 115)).save(output, "JPEG")
    post = service.create_post(FakeUpload("photo.jpg", output.getvalue()), "Primer momento", "Mi foto favorita", date(2026, 11, 6))
    assert db.get_post(post.id) == post
    assert (isolated_repo / post.file_path).exists()
    assert (isolated_repo / post.thumbnail_path).exists()
    with Image.open(isolated_repo / post.thumbnail_path) as image:
        assert image.size == (480, 480)
    assert db.count_posts(query="moment") == 1
    assert db.count_posts(query="primer_esto") == 0
    service.publish_comment(post.id, "Visita", "¡Qué bonito!")
    assert len(db.list_comments(post.id)) == 1
    assert service.edit_post(post.id, "Actualizado", "Texto nuevo", date(2026, 11, 5))
    assert db.get_post(post.id).title == "Actualizado"
    assert service.remove_post(post.id)
    assert db.get_post(post.id) is None
    assert db.list_comments(post.id) == []
    assert not (isolated_repo / post.file_path).exists()
    assert not (isolated_repo / post.thumbnail_path).exists()


# ============================================================================
# BLOQUE: Prueba integral de video.
# Función: crear un MP4 breve, verificar transcodificación H.264, miniatura,
# registro de metadatos y eliminación de ambos archivos.
# ============================================================================
def test_video_conversion_and_cleanup(isolated_repo, tmp_path):
    movie = tmp_path / "tiny.mp4"
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    subprocess.run([
        ffmpeg, "-nostdin", "-hide_banner", "-loglevel", "error", "-y",
        "-f", "lavfi", "-i", "testsrc2=size=128x128:rate=12",
        "-t", "2.0", "-c:v", "mpeg4", str(movie),
    ], check=True, capture_output=True, timeout=45)
    post = service.create_post(FakeUpload("video.mp4", movie.read_bytes()), "Celebración", "Video de prueba", "2026-11-06")
    assert post.media_type == "video"
    assert post.file_path.endswith(".mp4")
    assert (isolated_repo / post.file_path).stat().st_size > 0
    assert (isolated_repo / post.thumbnail_path).stat().st_size > 0
    assert service.remove_post(post.id)
    assert list((isolated_repo / "videos").iterdir()) == []
    assert list((isolated_repo / "thumbnails").iterdir()) == []


# ============================================================================
# BLOQUE: Validaciones de rutas, formatos y metadatos.
# ============================================================================
def test_security_and_validation():
    with pytest.raises(ValueError):
        storage.safe_media_path("../../otra_carpeta/archivo.jpg")
    with pytest.raises(ValueError):
        service.identify_media("archivo.exe", 500)
    with pytest.raises(ValueError):
        service.validate_metadata("", "Descripción", "2026-11-06")


@pytest.mark.parametrize("mobile", [False, True])
def test_visitor_can_publish_photo(isolated_repo, mobile):
    app = AppTest.from_file(str(Path(__file__).resolve().parents[1] / "app.py"))
    app.query_params["page"] = "subir"
    if mobile:
        app.query_params["_hd_mobile"] = "1"
    app.run()
    assert not app.exception
    navigation = next(element.value for element in app.markdown if '<nav class="hd-mobile-bottom"' in element.value)
    assert '<a class="hd-mobile-item is-active" href="?page=subir"' in navigation
    assert "?page=administrar" not in navigation

    output = BytesIO()
    Image.new("RGB", (32, 32), "blue").save(output, "PNG")
    app.file_uploader[0].upload("visita.png", output.getvalue(), "image/png")
    app.text_input[0].set_value("Foto de visita")
    app.button[0].click().run()
    assert not app.exception
    assert app.success
    assert db.count_posts(query="Foto de visita") == 1

    for page in ("inicio", "explorar", "administrar"):
        app.query_params["page"] = page
        app.run()
        assert not app.exception
        assert any("Foto de visita" in element.value for element in app.markdown)
        assert not app.file_uploader


def test_public_upload_rejects_invalid_files(isolated_repo):
    oversized = FakeUpload("grande.png", b"")
    oversized.size = MAX_PHOTO_MIB * 1024 * 1024 + 1
    unsupported = FakeUpload("video.mp4", b"video")
    disguised = BytesIO()
    Image.new("RGB", (32, 32), "blue").save(disguised, "GIF")
    invalid = FakeUpload("imagen.png", disguised.getvalue())
    for uploaded, error in ((oversized, "20 MiB"), (unsupported, "formato"), (invalid, "no es válida")):
        with pytest.raises(ValueError, match=error):
            service.create_post(uploaded, "Visita", "", date.today(), photo_only=True)
    assert db.count_posts() == 0
    assert not list((isolated_repo / "photos").iterdir())
    assert not list((isolated_repo / "thumbnails").iterdir())


# ============================================================================
# BLOQUE: Recuperación de borrados interrumpidos.
# Función: restaurar una publicación que sigue en SQLite y purgar la papelera
# cuando el registro se borró antes de una interrupción del proceso.
# ============================================================================
def test_interrupted_delete_recovers_correctly(isolated_repo):
    data = BytesIO()
    Image.new("RGB", (128, 128), (70, 100, 190)).save(data, "PNG")
    post = service.create_post(FakeUpload("recuerdo.png", data.getvalue()), "Recuerdo", "", "2026-11-06")
    moved = storage.move_pair_to_trash(post.file_path, post.thumbnail_path)
    assert not (isolated_repo / post.file_path).exists()
    storage.cleanup_stale_trash(lambda media_id: db.get_post(media_id) is not None)
    assert (isolated_repo / post.file_path).exists()
    assert (isolated_repo / post.thumbnail_path).exists()
    assert list((isolated_repo / ".trash").iterdir()) == []
    moved = storage.move_pair_to_trash(post.file_path, post.thumbnail_path)
    db.delete_post_record(post.id)
    storage.cleanup_stale_trash(lambda media_id: db.get_post(media_id) is not None)
    assert list((isolated_repo / ".trash").iterdir()) == []
    assert not (isolated_repo / post.file_path).exists()
