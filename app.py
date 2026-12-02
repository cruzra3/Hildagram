"""Punto de entrada de Hildagram (Python + Streamlit)."""

# ============================================================================
# BLOQUE: Inicialización de entorno y dependencias.
# Función: configurar Streamlit, preparar SQLite y leer estilos locales.
# ============================================================================
import streamlit as st
from hildagram.config import ASSETS_DIR, prepare_directories
from hildagram.data.database import initialize_database, get_post
from hildagram.media.storage import cleanup_stale_trash
from hildagram.frontend.navigation import render_navigation
from hildagram.frontend.pages import (
    show_home, show_explore, show_detail, show_upload,
)

st.set_page_config(
    page_title="Hildagram · Comparte tus momentos",
    page_icon="📸", layout="wide", initial_sidebar_state="collapsed",
)
# BLOQUE: Preparación única por proceso de la base de datos y recuperación.
# Función: no restaurar archivos de una eliminación que aún está en curso.
@st.cache_resource
def initialize_repository_once() -> bool:
    prepare_directories()
    initialize_database()
    cleanup_stale_trash(lambda post_id: get_post(post_id) is not None)
    return True

initialize_repository_once()

# ============================================================================
# BLOQUE: Carga independiente de CSS y JavaScript.
# Función: dar apariencia Instagram sin incluir lógica de base de datos en el
# frontend. El JavaScript identifica pantallas que usan el diseño móvil.
# ============================================================================
styles = (ASSETS_DIR / "styles.css").read_text(encoding="utf-8")
st.markdown(f"<style>{styles}</style>", unsafe_allow_html=True)
script = (ASSETS_DIR / "device.js").read_text(encoding="utf-8")
st.html(f"<script>{script}</script>", unsafe_allow_javascript=True)

# ============================================================================
# BLOQUE: Enrutamiento de páginas y navegación única.
# Función: ofrecer las mismas páginas en computadora y celular.
# ============================================================================
requested_page = st.query_params.get("page", "inicio")
if requested_page not in {"inicio", "explorar", "buscar", "subir", "publicacion"}:
    requested_page = "inicio"
render_navigation(requested_page)

# ============================================================================
# BLOQUE: Despacho explícito de las pantallas.
# Función: mostrar la pantalla solicitada.
# ============================================================================
if requested_page == "inicio":
    show_home()
elif requested_page == "explorar":
    show_explore()
elif requested_page == "buscar":
    show_explore(is_search=True)
elif requested_page == "publicacion":
    show_detail()
elif requested_page == "subir":
    show_upload()
