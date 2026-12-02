"""Detección de dispositivos para adaptar el diseño."""

# ============================================================================
# BLOQUE: Detección del tipo de visitante.
# Función: identificar agentes móviles frecuentes desde el servidor. Un
# marcador adicional es asignado por JavaScript para iPadOS y pantallas
# pequeñas para adaptar la distribución del feed.
# ============================================================================
import re
import streamlit as st

MOBILE_PATTERN = re.compile(
    r"android|iphone|ipad|ipod|mobile|windows phone|blackberry|opera mini|"
    r"webos|silk|kindle|tablet",
    re.IGNORECASE,
)


def is_mobile() -> bool:
    user_agent = str(st.context.headers.get("user-agent", ""))
    js_marker = st.query_params.get("_hd_mobile") == "1"
    return bool(MOBILE_PATTERN.search(user_agent)) or js_marker
