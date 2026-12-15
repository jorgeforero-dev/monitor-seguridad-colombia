"""Descubrimiento de notas con Google Noticias (RSS por búsqueda).

Google Noticias entrega titular, medio y fecha, pero el enlace es una redirección
de Google. Este módulo intenta resolverlo a la URL real de la nota. Si no lo logra,
el evento entra con el medio (dominio de la lista blanca) pero SIN enlace directo,
de modo que queda "sin confirmar" y nunca cuenta como verificación cruzada.
"""

from __future__ import annotations

import re
from typing import Dict, List, Optional
from urllib.parse import quote, urlparse

try:  # dependencia opcional (requiere Python >= 3.11)
    from googlenewsdecoder import gnewsdecoder
except Exception:  # pragma: no cover - depende del entorno
    gnewsdecoder = None

URL_BASE = "https://news.google.com/rss/search?q={q}&hl=es-419&gl=CO&ceid=CO:es-419"


def url_consulta(consulta: str, ventana: str = "1d") -> str:
    return URL_BASE.format(q=quote(f"{consulta} when:{ventana}"))


def disponible() -> bool:
    return gnewsdecoder is not None


def dominio_de(url: str) -> str:
    host = (urlparse(url or "").hostname or "").lower()
    return host[4:] if host.startswith("www.") else host


def limpiar_titulo(titulo: str, medio: str) -> str:
    """Quita el sufijo ' - Medio' (o ' | Medio - Medio') que Google agrega al titular."""
    t = (titulo or "").strip()
    if medio:
        t = re.sub(rf"(\s[-|]\s{re.escape(medio)})+\s*$", "", t)
    return t.strip()


def resolver_enlace(url_google: str, timeout: float = 10.0) -> Optional[str]:
    """Devuelve la URL real de la nota o None si no se puede resolver."""
    if gnewsdecoder is None:
        return None
    try:
        res = gnewsdecoder(url_google, interval=1, timeout=timeout)
    except Exception:
        return None
    if isinstance(res, dict) and res.get("success") and res.get("decoded_url"):
        return str(res["decoded_url"])
    return None


def leer_items(root, ns_atom: str = "") -> List[Dict[str, str]]:
    """Extrae items de un RSS de Google Noticias ya parseado."""
    items = []
    for item in root.findall(".//item"):
        src = item.find("source")
        medio = (src.text or "").strip() if src is not None else ""
        dominio = dominio_de(src.attrib.get("url", "")) if src is not None else ""
        items.append(
            {
                "titulo": limpiar_titulo(item.findtext("title") or "", medio),
                "enlace_google": (item.findtext("link") or "").strip(),
                "fecha": item.findtext("pubDate") or "",
                "medio": medio,
                "dominio": dominio,
            }
        )
    return items
