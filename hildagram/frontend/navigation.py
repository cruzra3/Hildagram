"""Navegación estilo Instagram para escritorio y teléfonos."""

# ============================================================================
# BLOQUE: Utilidades de presentación y definición única de rutas.
# Función: compartir los enlaces entre computadora y celular.
# ============================================================================
from html import escape
import streamlit as st

NAV_ITEMS = (
    ("inicio", "Inicio", "home"),
    ("explorar", "Explorar", "compass"),
    ("buscar", "Buscar", "search"),
    ("subir", "Subir", "plus-square"),
)

# ============================================================================
# BLOQUE: Íconos vectoriales independientes de bibliotecas externas.
# Función: mantener el estilo negro de Instagram, accesible y nítido en móvil.
# ============================================================================
ICON_PATHS = {
    "home": '<path d="m3 10 9-7 9 7v10a1 1 0 0 1-1 1h-5v-7H9v7H4a1 1 0 0 1-1-1z"/>',
    "compass": '<circle cx="12" cy="12" r="9"/><path d="m16 8-3 6-5 2 3-6z"/>',
    "search": '<circle cx="10.8" cy="10.8" r="7.4"/><path d="m16.5 16.5 5 5"/>',
    "plus-square": '<rect x="3" y="3" width="18" height="18" rx="5"/><path d="M12 7v10M7 12h10"/>',
}


def icon_svg(name: str) -> str:
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" width="25" height="25" '
        'viewBox="0 0 24 24" fill="none" stroke="currentColor" '
        'stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" '
        'aria-hidden="true">' + ICON_PATHS[name] + '</svg>'
    )


# ============================================================================
# BLOQUE: Barras desktop y mobile.
# Función: crear enlaces internos con resaltado de ruta activa, sin necesidad
# de un componente JS de terceros o dependencias de navegación adicionales.
# ============================================================================
def render_navigation(active_page: str) -> None:
    desktop_links = []
    mobile_links = []
    for key, label, symbol in NAV_ITEMS:
        active_class = " is-active" if key == active_page else ""
        link = f'?page={key}'
        desktop_links.append(
            f'<a class="hd-nav-item{active_class}" href="{link}" '
            f'aria-label="{escape(label)}">{icon_svg(symbol)}'
            f'<span class="hd-nav-label">{escape(label)}</span></a>'
        )
        mobile_links.append(
            f'<a class="hd-mobile-item{active_class}" href="{link}" '
            f'aria-label="{escape(label)}">{icon_svg(symbol)}'
            f'<span>{escape(label)}</span></a>'
        )
    html = f"""
    <aside class="hd-sidebar" aria-label="Navegación principal">
       <a class="hd-logo" href="?page=inicio">
         <span class="hd-logo-mark">✦</span><span class="hd-logo-word">Hildagram</span>
       </a>
       <nav class="hd-desktop-links">{''.join(desktop_links)}</nav>
       <div class="hd-side-foot"><span class="hd-status-dot"></span> Mi galería, a mi manera</div>
    </aside>
    <div class="hd-mobile-top"><a href="?page=inicio"><span class="hd-logo-mark">✦</span>
        <span class="hd-logo-word">Hildagram</span></a><span class="hd-mobile-tag">Galería</span></div>
    <nav class="hd-mobile-bottom" aria-label="Navegación móvil">{''.join(mobile_links)}</nav>
    """
    st.markdown(html, unsafe_allow_html=True)
