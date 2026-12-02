"""Capa de datos: esquema SQLite, consultas y transacciones."""

# ============================================================================
# BLOQUE: Dependencias de almacenamiento relacional.
# Función: utilizar tipos de datos claros y habilitar integridad referencial.
# ============================================================================
import sqlite3
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Iterator
from hildagram.config import DATABASE_PATH, prepare_directories

# ============================================================================
# BLOQUE: Entidades de dominio.
# Función: encapsular una publicación y los comentarios de forma tipada.
# Los campos técnicos de ubicación NO aparecen como metadatos en la interfaz.
# ============================================================================
@dataclass(frozen=True)
class Post:
    id: str
    media_type: str
    title: str
    description: str
    upload_date: str
    file_path: str
    thumbnail_path: str
    created_at: str


@dataclass(frozen=True)
class Comment:
    id: int
    media_id: str
    author: str
    body: str
    created_at: str


# ============================================================================
# BLOQUE: Conexión SQLite independiente por operación.
# Función: admitir sesiones simultáneas de Streamlit y activar claves foráneas.
# Los cambios se confirman al salir; en caso de error se revierten.
# ============================================================================
@contextmanager
def db_connection() -> Iterator[sqlite3.Connection]:
    connection = sqlite3.connect(DATABASE_PATH, timeout=30)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    connection.execute("PRAGMA busy_timeout = 30000")
    try:
        yield connection
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


# ============================================================================
# BLOQUE: Creación y migración inicial de tablas.
# Función: asegurar publicaciones, comentarios, índices y búsquedas rápidas.
# ============================================================================
def initialize_database() -> None:
    prepare_directories()
    with db_connection() as connection:
        connection.execute("PRAGMA journal_mode=WAL")
        connection.executescript("""
            CREATE TABLE IF NOT EXISTS posts (
                id TEXT PRIMARY KEY,
                media_type TEXT NOT NULL CHECK(media_type IN ('photo','video')),
                title TEXT NOT NULL,
                description TEXT NOT NULL DEFAULT '',
                upload_date TEXT NOT NULL,
                file_path TEXT NOT NULL UNIQUE,
                thumbnail_path TEXT NOT NULL UNIQUE,
                created_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS comments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                media_id TEXT NOT NULL REFERENCES posts(id) ON DELETE CASCADE,
                author TEXT NOT NULL,
                body TEXT NOT NULL,
                created_at TEXT NOT NULL
            );
            CREATE INDEX IF NOT EXISTS posts_by_date
                ON posts(upload_date DESC, created_at DESC);
            CREATE INDEX IF NOT EXISTS comments_by_media
                ON comments(media_id, created_at);
        """)


# ============================================================================
# BLOQUE: Lectura y recuento de publicaciones.
# Función: alimentar el inicio, el explorador y el buscador con paginación.
# Se usan parámetros SQL en lugar de concatenar entradas del visitante.
# ============================================================================
def list_posts(query: str = "", media_type: str = "all", limit: int = 6, offset: int = 0) -> list[Post]:
    where = []
    params: list[object] = []
    if media_type in ("photo", "video"):
        where.append("media_type = ?")
        params.append(media_type)
    if query.strip():
        where.append("(title LIKE ? ESCAPE '\\' OR description LIKE ? ESCAPE '\\')")
        escaped = query.strip().replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
        params.extend([f"%{escaped}%", f"%{escaped}%"])
    where_sql = " WHERE " + " AND ".join(where) if where else ""
    with db_connection() as connection:
        rows = connection.execute(
            "SELECT * FROM posts" + where_sql +
            " ORDER BY upload_date DESC, created_at DESC LIMIT ? OFFSET ?",
            [*params, max(1, min(limit, 10000)), max(0, offset)],
        ).fetchall()
    return [Post(**dict(row)) for row in rows]


def count_posts(query: str = "", media_type: str = "all") -> int:
    # Reutilizar la búsqueda es correcto para un catálogo local de tamaño medio.
    # El límite se amplía con una consulta COUNT dedicada cuando crece el archivo.
    conditions = []
    params: list[str] = []
    if media_type in ("photo", "video"):
        conditions.append("media_type = ?")
        params.append(media_type)
    if query.strip():
        conditions.append("(title LIKE ? ESCAPE '\\' OR description LIKE ? ESCAPE '\\')")
        escaped = query.strip().replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
        params.extend([f"%{escaped}%", f"%{escaped}%"])
    sql = "SELECT COUNT(*) FROM posts" + (" WHERE " + " AND ".join(conditions) if conditions else "")
    with db_connection() as connection:
        return int(connection.execute(sql, params).fetchone()[0])


# ============================================================================
# BLOQUE: Operaciones CRUD de la publicación.
# Función: crear, leer, modificar únicamente metadatos y eliminar registros.
# ============================================================================
def insert_post(post: Post) -> None:
    with db_connection() as connection:
        connection.execute(
            "INSERT INTO posts VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (post.id, post.media_type, post.title, post.description, post.upload_date,
             post.file_path, post.thumbnail_path, post.created_at),
        )


def get_post(post_id: str) -> Post | None:
    with db_connection() as connection:
        row = connection.execute("SELECT * FROM posts WHERE id = ?", (post_id,)).fetchone()
    return Post(**dict(row)) if row else None


def update_post(post_id: str, title: str, description: str, upload_date: str) -> bool:
    with db_connection() as connection:
        cursor = connection.execute(
            "UPDATE posts SET title = ?, description = ?, upload_date = ? WHERE id = ?",
            (title, description, upload_date, post_id),
        )
        return cursor.rowcount > 0


def delete_post_record(post_id: str) -> bool:
    with db_connection() as connection:
        cursor = connection.execute("DELETE FROM posts WHERE id = ?", (post_id,))
        return cursor.rowcount > 0


# ============================================================================
# BLOQUE: Comentarios interactivos.
# Función: mostrar conversaciones del feed y registrar comentarios de visita.
# Los comentarios se eliminan automáticamente si se borra la publicación.
# ============================================================================
def list_comments(post_id: str) -> list[Comment]:
    with db_connection() as connection:
        rows = connection.execute(
            "SELECT * FROM comments WHERE media_id = ? ORDER BY id ASC LIMIT 100",
            (post_id,),
        ).fetchall()
    return [Comment(**dict(row)) for row in rows]


def add_comment(post_id: str, author: str, body: str) -> None:
    with db_connection() as connection:
        connection.execute(
            "INSERT INTO comments(media_id,author,body,created_at) VALUES (?,?,?,?)",
            (post_id, author, body, datetime.now(timezone.utc).isoformat(timespec="seconds")),
        )


def delete_comment(comment_id: int) -> None:
    with db_connection() as connection:
        connection.execute("DELETE FROM comments WHERE id = ?", (comment_id,))
