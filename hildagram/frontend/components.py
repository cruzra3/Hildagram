"""Componentes reutilizables de la interfaz social de Hildagram."""

# ============================================================================
# BLOQUE: Dependencias visuales y servicios permitidos de lectura.
# Función: presentar publicaciones sin mezclar HTML con acceso directo a SQL.
# ============================================================================
from datetime import datetime
from html import escape
import streamlit as st
from hildagram.data import database as db
from hildagram.backend.service import publish_comment
from hildagram.media.storage import safe_media_path


# ============================================================================
# BLOQUE: Formateo seguro de texto y fechas.
# Función: evitar HTML inyectado por los títulos, descripciones o visitantes.
# ============================================================================
def safe_text(value: str) -> str:
    return escape(value).replace("\n", "<br>")


def display_date(value: str) -> str:
    try:
        return datetime.strptime(value, "%Y-%m-%d").strftime("%d/%m/%Y")
    except ValueError:
        return escape(value)


# ============================================================================
# BLOQUE: Título del contenido y marca visual del autor.
# Función: recrear la jerarquía de avatar, cuenta, título y fecha de Instagram.
# ============================================================================
def post_heading(post: db.Post) -> None:
    badge = "VIDEO" if post.media_type == "video" else "FOTO"
    st.markdown(
        f'<div class="hd-post-header">'
        f'<span class="hd-avatar hd-avatar-small">H</span>'
        f'<div class="hd-post-identity"><strong>hildagram</strong>'
        f'<span class="hd-post-date">{display_date(post.upload_date)}</span></div>'
        f'<span class="hd-post-kind">{badge}</span></div>',
        unsafe_allow_html=True,
    )


# ============================================================================
# BLOQUE: Renderizador de contenido multimedia.
# Función: mostrar fotos completas y reproducir MP4 H.264 mediante controles
# nativos del navegador; ambas opciones se adaptan al ancho de la pantalla.
# ============================================================================
def post_media(post: db.Post) -> None:
    source = safe_media_path(post.file_path)
    if not source.is_file():
        st.warning("El archivo de esta publicación no está disponible en el repositorio.")
        return
    if post.media_type == "video":
        st.video(str(source), format="video/mp4")
    else:
        st.image(str(source), width="stretch")


# ============================================================================
# BLOQUE: Detalle de la publicación.
# Función: presentar exclusivamente título, descripción y fecha como datos
# públicos del video o fotografía (sin botones de Me gusta ni Guardar).
# ============================================================================
def post_metadata(post: db.Post) -> None:
    st.markdown(
        f'<div class="hd-post-details"><div class="hd-post-title">{safe_text(post.title)}</div>'
        f'<div class="hd-post-desc">{safe_text(post.description)}</div>'
        f'<div class="hd-post-uploaded">Publicado el {display_date(post.upload_date)}</div></div>',
        unsafe_allow_html=True,
    )


# ============================================================================
# BLOQUE: Comentarios consultables y envío interactivo.
# Función: permitir conversaciones por publicación sin cuentas, likes,
# seguimiento ni mensajes privados. El servidor valida todo texto recibido.
# ============================================================================
def comments_section(post: db.Post) -> None:
    comments = db.list_comments(post.id)
    with st.expander(f"💬 Comentarios ({len(comments)})", expanded=False):
        for comment in comments:
            st.markdown(
                f'<div class="hd-comment"><b>{safe_text(comment.author)}</b> '
                f'{safe_text(comment.body)}</div>',
                unsafe_allow_html=True,
            )
        with st.form(f"comment_form_{post.id}", clear_on_submit=True):
            author = st.text_input("Tu nombre", max_chars=40, key=f"author_{post.id}")
            body = st.text_area("Escribe un comentario", max_chars=500,
                                key=f"body_{post.id}", height=75)
            submitted = st.form_submit_button("Publicar comentario")
            if submitted:
                try:
                    publish_comment(post.id, author, body)
                    st.rerun()
                except ValueError as exc:
                    st.error(str(exc))


# ============================================================================
# BLOQUE: Tarjeta de feed.
# Función: mantener cada publicación en una sección visualmente separada.
# ============================================================================
def feed_card(post: db.Post, show_comments: bool = True) -> None:
    with st.container(key=f"hd_feed_card_{post.id}"):
        post_heading(post)
        post_media(post)
        post_metadata(post)
        if show_comments:
            comments_section(post)
        st.markdown('<div class="hd-post-divider"></div>', unsafe_allow_html=True)


# ============================================================================
# BLOQUE: Estado vacío con orientación.
# Función: mostrar una pantalla útil sin incluir publicaciones inventadas.
# ============================================================================
def empty_state(is_search: bool = False) -> None:
    if is_search:
        heading = "No encontramos publicaciones"
        detail = "Prueba con otro término o cambia el filtro de formato."
        glyph = "⌕"
    else:
        heading = "Tu historia comienza aquí"
        detail = "Tus fotos y videos aparecerán en esta galería cuando se publiquen desde una computadora."
        glyph = "✧"
    st.markdown(
        f'<div class="hd-empty"><span class="hd-empty-symbol">{glyph}</span>'
        f'<h3>{heading}</h3><p>{detail}</p></div>',
        unsafe_allow_html=True,
    )
