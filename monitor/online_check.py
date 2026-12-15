"""Comprobación en línea de enlaces de fuentes enviados por API o formulario.

Un dominio en lista blanca no basta: el enlace debe existir, seguir en la lista
blanca tras las redirecciones y mencionar el municipio del hecho.
"""

from __future__ import annotations

import re
import unicodedata
from typing import Any, Dict

import requests

from config import HTTP_TIMEOUT_SECONDS
from monitor.sources import validar_fuente

_MAX_BYTES = 400_000
_HEADERS = {"User-Agent": "MonitorSeguridadColombia/1.0 (+verificacion-fuentes; es-CO)"}


def _norm(texto: str) -> str:
    sin = "".join(
        ch for ch in unicodedata.normalize("NFD", (texto or "").lower())
        if unicodedata.category(ch) != "Mn"
    )
    return re.sub(r"\s+", " ", sin)


def comprobar_url(url: str, municipio: str = "") -> Dict[str, Any]:
    """Devuelve {'ok': bool, 'motivo': str, 'url_final': str}."""
    try:
        with requests.get(
            url, headers=_HEADERS, timeout=HTTP_TIMEOUT_SECONDS, stream=True, allow_redirects=True
        ) as resp:
            if resp.status_code >= 400:
                return {"ok": False, "motivo": f"El enlace respondió HTTP {resp.status_code}", "url_final": url}
            url_final = resp.url
            if not validar_fuente(url_final)["es_confiable"]:
                return {"ok": False, "motivo": "El enlace redirige fuera de la lista blanca", "url_final": url_final}
            contenido = b""
            for chunk in resp.iter_content(chunk_size=16384):
                contenido += chunk
                if len(contenido) >= _MAX_BYTES:
                    break
            texto = _norm(contenido.decode(resp.encoding or "utf-8", errors="ignore"))
    except requests.RequestException as exc:
        return {"ok": False, "motivo": f"No se pudo abrir el enlace ({type(exc).__name__})", "url_final": url}

    muni = _norm(municipio)
    if muni and muni not in texto:
        return {"ok": False, "motivo": f"La nota no menciona el municipio '{municipio}'", "url_final": url_final}
    return {"ok": True, "motivo": "", "url_final": url_final}
