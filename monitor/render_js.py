"""Descarga de páginas que cargan su contenido con JavaScript (navegador sin interfaz).

Es opcional: requiere `pip install -r requirements-js.txt` y `playwright install chromium`.
Sin Playwright, las fuentes marcadas con render "js" se reportan como error de conexión
y el resto del sistema sigue funcionando.
"""

from __future__ import annotations

from typing import Dict

from config import HTTP_TIMEOUT_SECONDS
from monitor.sources import validar_fuente


def disponible() -> bool:
    try:
        import playwright.sync_api  # noqa: F401
    except ImportError:
        return False
    return True


def descargar_renderizado(url: str, headers: Dict[str, str]) -> str:
    """Abre la URL en Chromium, espera a que termine de cargar y devuelve el HTML resultante."""
    if not disponible():
        raise RuntimeError("La fuente requiere JavaScript y Playwright no está instalado")
    from playwright.sync_api import sync_playwright

    with sync_playwright() as p:
        navegador = p.chromium.launch()
        try:
            pagina = navegador.new_page(user_agent=headers.get("User-Agent"))
            pagina.goto(url, wait_until="networkidle", timeout=HTTP_TIMEOUT_SECONDS * 3000)
            if not validar_fuente(pagina.url)["es_confiable"]:
                raise ValueError("Redirección fuera de la lista blanca")
            return pagina.content()
        finally:
            navegador.close()
