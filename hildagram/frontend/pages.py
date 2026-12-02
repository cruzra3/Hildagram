"""Páginas de lectura y publicación de Hildagram."""

# ============================================================================
# BLOQUE: Importaciones diferenciadas por capa.
# Función: separar la presentación de las operaciones de negocio y de SQLite.
# ============================================================================
from datetime import date
from html import escape
import streamlit as st
from hildagram.config import MAX_PHOTO_MIB, PAGE_SIZE
from hildagram.data import database as db
from hildagram.backend.device import is_mobile
from hildagram.backend.service import create_post
from hildagram.media.storage import safe_media_path
from hildagram.frontend.components import (
    feed_card, empty_state, display_date, safe_text,
)


# ============================================================================
# BLOQUE: Cabeceras de sección y filtros de formato.
# Función: reutilizar el mismo estilo editorial y el filtrado foto/video.
# ============================================================================
def page_title(title: str, subtitle: str = "") -> None:
    st.markdown(
        f'<div class="hd-page-heading"><h1>{escape(title)}</h1>'
        f'<p>{escape(subtitle)}</p></div>', unsafe_allow_html=True,
    )


def media_selector(key: str) -> str:
    choice = st.segmented_control(
        "Formato", ["Todo", "Fotos", "Videos"],
        default="Todo", key=key, label_visibility="collapsed",
    )
    return {"Todo": "all", "Fotos": "photo", "Videos": "video"}.get(choice, "all")


# ============================================================================
# BLOQUE: Perfil y panel informativo derecho.
# Función: ocupar la zona de sugerencias de la captura con datos REALES de
# Hildagram, sin fingir cuentas, seguidores ni suscripciones inexistentes.
# ============================================================================
def render_right_rail() -> None:
    with st.container(key="hd_right_rail"):
        photo_count = db.count_posts(media_type="photo")
        video_count = db.count_posts(media_type="video")
        st.markdown(
            '<div class="hd-rail-owner"><span class="hd-avatar hd-rail-avatar">H</span>'
            '<div><strong>hildagram</strong><small>Tu espacio para compartir</small></div></div>'
            '<div class="hd-rail-subhead">En esta galería</div>', unsafe_allow_html=True,
        )
        for icon, label, count in (("▣", "Fotos publicadas", photo_count),
                                   ("▷", "Videos publicados", video_count)):
            st.markdown(
                f'<div class="hd-rail-stat"><span>{icon}</span><div>{label}</div>'
                f'<strong>{count}</strong></div>', unsafe_allow_html=True,
            )
        st.markdown(
            '<div class="hd-rail-note">Una galería '
            'disponible para explorar desde cualquier dispositivo.</div>'
            '<div class="hd-rail-footer">HILDAGRAM · Hecho con Streamlit</div>',
            unsafe_allow_html=True,
        )


# ============================================================================
# BLOQUE: Inicio estilo feed de Instagram.
# Función: mostrar publicaciones cronológicas, con burbujas de categoría,
# contenido original, metadatos, comentarios y paginación incremental.
# ============================================================================
def _render_home_feed() -> None:
    # BLOQUE: Burbujas de filtrado reales y paginación del feed.
    # Cada burbuja enlaza a un formato; no existe seguimiento de cuentas.
    selected_type = st.query_params.get("tipo", "all")
    if selected_type not in ("all", "photo", "video"):
        selected_type = "all"
    bubbles = (("all", "✦", "Todo"), ("photo", "▧", "Fotos"), ("video", "▶", "Videos"))
    links = "".join(
        f'<a class="hd-story{" is-active" if key == selected_type else ""}" '
        f'href="?page=inicio&tipo={key}">'
        f'<span class="hd-story-ring"><span>{symbol}</span></span>{label}</a>'
        for key, symbol, label in bubbles
    )
    st.markdown(f'<div class="hd-stories">{links}</div>', unsafe_allow_html=True)
    page_title("Publicaciones", "Momentos que vale la pena compartir.")
    if st.session_state.get("hd_feed_previous_type") != selected_type:
        st.session_state["hd_feed_limit"] = PAGE_SIZE
        st.session_state["hd_feed_previous_type"] = selected_type
    limit = st.session_state.get("hd_feed_limit", PAGE_SIZE)
    posts = db.list_posts(media_type=selected_type, limit=limit)
    if not posts:
        empty_state()
    for post in posts:
        feed_card(post)
    if len(posts) < db.count_posts(media_type=selected_type):
        if st.button("Ver más publicaciones", key="hd_more_feed", use_container_width=True):
            st.session_state["hd_feed_limit"] = limit + PAGE_SIZE
            st.rerun()


def show_home() -> None:
    # BLOQUE: Maquetación diferenciada para celular y computadora.
    # En celulares se evita que la columna derecha estreche el reproductor.
    if is_mobile():
        _render_home_feed()
    else:
        main, rail = st.columns([2.15, 0.95], gap="large")
        with main:
            _render_home_feed()
        with rail:
            render_right_rail()


# ============================================================================
# BLOQUE: Explorador visual de miniaturas.
# Función: cuadrícula de miniaturas creadas automáticamente con enlaces al
# reproductor/visor de cada publicación, sin colección de "Mis videos".
# ============================================================================
def show_explore(search: str = "", is_search: bool = False) -> None:
    if is_search:
        page_title("Buscar", "Encuentra fotos y videos por título o descripción.")
        search = st.text_input("Buscar publicaciones", value=search,
                               placeholder="¿Qué quieres encontrar?", key="hd_search_term")
    else:
        page_title("Explorar", "Descubre tu galería en un solo lugar.")
    selected_type = media_selector("search_type" if is_search else "explore_type")
    # BLOQUE: Paginación de 24 miniaturas; evita truncar bibliotecas grandes.
    page_key = "hd_search_page" if is_search else "hd_explore_page"
    criteria_key = page_key + "_criteria"
    criteria = (search, selected_type)
    if st.session_state.get(criteria_key) != criteria:
        st.session_state[page_key] = 0
        st.session_state[criteria_key] = criteria
    page = st.session_state.get(page_key, 0)
    total = db.count_posts(query=search, media_type=selected_type)
    posts = db.list_posts(query=search, media_type=selected_type, limit=24, offset=page * 24)
    if not posts:
        empty_state(is_search=True)
        return
    st.caption(f"{total} publicaciones encontradas · Página {page + 1}")
    columns = st.columns(3, gap="small")
    for index, post in enumerate(posts):
        with columns[index % 3]:
            with st.container(key=f"hd_grid_card_{post.id}"):
                thumbnail = safe_media_path(post.thumbnail_path)
                if thumbnail.is_file():
                    st.image(str(thumbnail), width="stretch")
                else:
                    st.markdown("Vista previa no disponible")
                typemark = "▶ Video" if post.media_type == "video" else "▧ Foto"
                st.markdown(
                    f'<div class="hd-grid-meta"><span>{typemark}</span>'
                    f'<strong>{safe_text(post.title)}</strong>'
                    f'<small>{display_date(post.upload_date)}</small></div>',
                    unsafe_allow_html=True,
                )
                if st.button("Abrir", key=f"hd_open_{post.id}", use_container_width=True):
                    st.query_params["page"] = "publicacion"
                    st.query_params["post"] = post.id
                    st.rerun()
    # BLOQUE: Controles táctiles de página anterior y siguiente.
    previous, following = st.columns(2)
    with previous:
        if st.button("← Anterior", key=f"hd_prev_{page_key}", disabled=page == 0, use_container_width=True):
            st.session_state[page_key] = page - 1
            st.rerun()
    with following:
        if st.button("Siguiente →", key=f"hd_next_{page_key}", disabled=(page + 1) * 24 >= total, use_container_width=True):
            st.session_state[page_key] = page + 1
            st.rerun()


# ============================================================================
# BLOQUE: Visualización individual y enlace permanente.
# Función: mostrar un contenido seleccionado de la cuadrícula con posibilidad
# de compartir su URL y regresar fácilmente al explorador.
# ============================================================================
def show_detail() -> None:
    post = db.get_post(st.query_params.get("post", ""))
    if not post:
        st.error("Esta publicación no existe o fue eliminada.")
        st.markdown('[Volver al inicio](?page=inicio)')
        return
    if st.button("← Volver a explorar", key="hd_back_explore"):
        st.query_params["page"] = "explorar"
        st.query_params.pop("post", None)
        st.rerun()
    with st.container(key="hd_detail_view"):
        feed_card(post)
    st.caption("Puedes compartir la dirección de esta página con otras personas.")


# ============================================================================
# BLOQUE: Subida pública de fotografías.
# ============================================================================
def show_upload() -> None:
    page_title("Nueva publicación", "Comparte una foto en la galería.")
    st.caption(f"Formatos: JPG, PNG y WebP. Hasta {MAX_PHOTO_MIB} MiB por foto.")
    with st.form("hd_upload_form", clear_on_submit=True):
        uploaded = st.file_uploader("Selecciona una foto", type=["jpg", "jpeg", "png", "webp"], accept_multiple_files=False)
        title = st.text_input("Título *", max_chars=140)
        description = st.text_area("Descripción", max_chars=2000, height=120)
        upload_date = st.date_input("Fecha de publicación", value=date.today())
        submitted = st.form_submit_button("Publicar", type="primary", use_container_width=True)
    if submitted:
        if uploaded is None:
            st.error("Selecciona primero una foto.")
            return
        with st.spinner("Procesando el contenido y creando su miniatura..."):
            try:
                created = create_post(uploaded, title, description, upload_date, photo_only=True)
            except (ValueError, OSError) as exc:
                st.error(str(exc))
                return
        st.success("Publicación creada y almacenada correctamente.")
        st.markdown(f'[Ver la publicación](?page=publicacion&post={created.id})')
