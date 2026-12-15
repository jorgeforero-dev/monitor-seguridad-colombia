"""Ingestor periódico de canales RSS/Atom de fuentes colombianas autorizadas."""

from __future__ import annotations

import html
import re
from html.parser import HTMLParser
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path
from typing import Any, Dict, List, Optional
from urllib.parse import urljoin

import defusedxml.ElementTree as ET
import requests

from config import HTTP_TIMEOUT_SECONDS, MAX_ANTIGUEDAD_DIAS_HTML, MAX_ARTICULOS_POR_LISTADO
from monitor.database import (
    marcar_url_procesada,
    registrar_auditoria,
    registrar_o_cruzar_incidente,
    url_procesada,
)
from monitor.geography import geocodificar_texto
from monitor.render_js import descargar_renderizado, disponible as render_js_disponible
from monitor import google_news
from monitor.sources import (
    FEEDS_CONFIABLES,
    FUENTES_HTML_OFICIALES,
    GOOGLE_NEWS_CONSULTAS,
    es_enlace_especifico,
    validar_fuente,
)
from monitor.verifier import neutralizar_texto, normalizar_tipo_evento

# Solo cuentan las ACCIONES violentas. Nombrar a un actor (Ejército, ELN, disidencias...) no
# basta: así se evitan notas de gestión, campañas u operativos que no son ataques.
PALABRAS_CLAVE_CONFLICTO = (
    "ataque",
    "ataques",
    "atentado",
    "atentados",
    "explosivo",
    "explosivos",
    "explosión",
    "carro bomba",
    "moto bomba",
    "cilindros bomba",
    "emboscada",
    "hostigamiento",
    "hostigamientos",
    "combate",
    "combates",
    "enfrentamiento",
    "enfrentamientos",
    "confrontación",
    "incursión",
    "ataque con dron",
    "ataque con drones",
    "dron explosivo",
    "drones explosivos",
    "dron cargado",
    "drones cargados",
    "asalto a la estación",
    "toma guerrillera",
)

# Verbos de gestión o prevención: si aparecen sin una acción fuerte, la nota no es un ataque.
_RE_CONTEXTO_NO_ATAQUE = re.compile(
    r"\b(?:neutraliz\w*|desactiv\w*|previen\w*|prevenir|invita\w*|sensibiliz\w*|campañ\w*|"
    r"capacitaci\w*|ceremonia|condecor\w*|inaugur\w*|fortalece\w*|incaut\w*)\b",
    re.IGNORECASE,
)
_RE_ACCION_FUERTE = re.compile(
    r"\b(?:ataque|ataques|atentado|atentados|emboscada|hostigamiento|hostigamientos|combates?|enfrentamientos?)\b",
    re.IGNORECASE,
)

# Coincidencia por palabra completa: evita falsos positivos como "gao" en "Gaona".
_RE_CLAVES_CONFLICTO = re.compile(
    r"\b(?:" + "|".join(re.escape(p) for p in PALABRAS_CLAVE_CONFLICTO) + r")\b",
    re.IGNORECASE,
)


def es_nota_de_ataque(titulo: str, resumen: str = "") -> bool:
    """True si el texto describe una acción violenta (y no un operativo, campaña o gestión)."""
    if not _RE_CLAVES_CONFLICTO.search(f"{titulo}. {resumen}"):
        return False
    if _RE_CONTEXTO_NO_ATAQUE.search(titulo) and not _RE_ACCION_FUERTE.search(titulo):
        return False
    return True


def _limpiar_html(texto: str) -> str:
    sin_tags = re.sub(r"<[^>]+>", " ", texto or "")
    return re.sub(r"\s{2,}", " ", html.unescape(sin_tags)).strip()


def _parsear_fecha_rss(fecha_raw: str) -> str:
    ahora = datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")
    if not fecha_raw:
        return ahora
    fecha_raw = fecha_raw.strip()
    try:
        dt = parsedate_to_datetime(fecha_raw)
    except Exception:
        try:
            dt = datetime.fromisoformat(fecha_raw.replace("Z", "+00:00"))
        except Exception:
            return ahora
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone().isoformat(timespec="seconds")


def _extraer_victimas_conservador(texto: str) -> Dict[str, Any]:
    """Extrae menciones explícitas y conservadoras de víctimas sin inventar cifras."""
    t = texto.lower()
    fallecidos_fp = 0
    heridos_fp = 0
    fallecidos_civ = 0
    heridos_civ = 0

    m_muertos_fp = re.search(r"(\d+)\s+(?:soldados?|polic[ií]as?|uniformados?|infantes?)\s+(?:muertos?|fallecidos?|asesinados?)", t)
    if m_muertos_fp:
        fallecidos_fp = int(m_muertos_fp.group(1))

    m_heridos_fp = re.search(r"(\d+)\s+(?:soldados?|polic[ií]as?|uniformados?|infantes?)\s+(?:heridos?|lesionados?)", t)
    if m_heridos_fp:
        heridos_fp = int(m_heridos_fp.group(1))

    m_muertos_civ = re.search(r"(\d+)\s+(?:civiles?|personas?|habitantes?)\s+(?:muertos?|fallecidos?|asesinados?)", t)
    if m_muertos_civ:
        fallecidos_civ = int(m_muertos_civ.group(1))

    m_heridos_civ = re.search(r"(\d+)\s+(?:civiles?|personas?|habitantes?)\s+(?:heridos?|lesionados?)", t)
    if m_heridos_civ:
        heridos_civ = int(m_heridos_civ.group(1))

    return {
        "fuerza_publica": {"fallecidos": fallecidos_fp, "heridos": heridos_fp, "detalle": "Por confirmar detalle institucional"},
        "civiles": {"fallecidos": fallecidos_civ, "heridos": heridos_civ, "detalle": "Por confirmar"},
        "grupos_armados_ilegales": {"fallecidos": 0, "heridos": 0, "detalle": "Por confirmar"},
    }


def _evento_desde_texto(
    titulo: str, resumen: str, link: str, pub_iso: str, fuente_feed: Dict[str, str]
) -> Optional[Dict[str, Any]]:
    """Convierte una nota (RSS o HTML) en un reporte de evento si es violenta, de fuente confiable y geolocalizable."""
    texto_completo = f"{titulo}. {resumen}"
    if not es_nota_de_ataque(titulo, resumen):
        return None

    # Verificación estricta de fuente contra lista blanca
    url_fuente = link or f"https://{fuente_feed['dominio']}/"
    eval_f = validar_fuente(url_fuente, fuente_feed["nombre"])
    if not eval_f["es_confiable"]:
        return None

    # El titular nombra primero el lugar del hecho: se prueba antes que el resumen.
    geo = geocodificar_texto(titulo) or geocodificar_texto(texto_completo)
    if not geo:
        return None

    return {
        "titulo": neutralizar_texto(titulo),
        "descripcion_neutral": neutralizar_texto(resumen or titulo),
        "tipo_evento": normalizar_tipo_evento(texto_completo),
        "fecha_hora": pub_iso,
        "departamento": geo["departamento"],
        "municipio": geo["municipio"],
        "vereda_corregimiento": geo["vereda_corregimiento"],
        "latitud": geo["latitud"],
        "longitud": geo["longitud"],
        "victimas": _extraer_victimas_conservador(texto_completo),
        "origen_registro": "ingesta_rss",
        "fuentes": [
            {
                "nombre": eval_f["nombre_canonico"],
                "url": url_fuente,
                "titulo_nota": neutralizar_texto(titulo),
                "fecha_publicacion": pub_iso[:10],
            }
        ],
    }


# ---------- Lectura de listados HTML (Fuerzas Militares y Policía) ----------

class _ExtractorHtml(HTMLParser):
    """Recoge enlaces con su texto y metadatos de una página."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.enlaces: List[Dict[str, str]] = []
        self.meta: Dict[str, str] = {}
        self.fechas_time: List[str] = []
        self.titulo_tag = ""
        self.parrafos: List[str] = []
        self._href: Optional[str] = None
        self._buf: List[str] = []
        self._en_title = False
        self._en_p = False
        self._p_buf: List[str] = []
        self._ignorar = 0

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag in ("script", "style", "noscript"):
            self._ignorar += 1
        elif tag == "a" and a.get("href"):
            self._href, self._buf = a["href"], []
        elif tag == "meta":
            clave = (a.get("property") or a.get("name") or "").lower()
            if clave and a.get("content"):
                self.meta[clave] = a["content"]
        elif tag == "time" and a.get("datetime"):
            self.fechas_time.append(a["datetime"])
        elif tag == "title":
            self._en_title = True
        elif tag == "p":
            self._en_p, self._p_buf = True, []

    def handle_endtag(self, tag):
        if tag in ("script", "style", "noscript"):
            self._ignorar = max(0, self._ignorar - 1)
        elif tag == "a" and self._href is not None:
            texto = re.sub(r"\s+", " ", "".join(self._buf)).strip()
            self.enlaces.append({"href": self._href, "texto": texto})
            self._href = None
        elif tag == "title":
            self._en_title = False
        elif tag == "p" and self._en_p:
            self._en_p = False
            texto = re.sub(r"\s+", " ", "".join(self._p_buf)).strip()
            if len(texto) >= 40:
                self.parrafos.append(texto)

    def handle_data(self, data):
        if self._ignorar:
            return
        if self._href is not None:
            self._buf.append(data)
        if self._en_title:
            self.titulo_tag += data
        if self._en_p:
            self._p_buf.append(data)


def _analizar_html(texto_html: str) -> _ExtractorHtml:
    ex = _ExtractorHtml()
    ex.feed(texto_html or "")
    return ex


def parsear_listado_html(
    texto_html: str, fuente: Dict[str, str], max_enlaces: Optional[int] = None
) -> List[Dict[str, str]]:
    """Extrae enlaces a notas concretas (no portadas ni secciones) del mismo dominio autorizado."""
    maximo = max_enlaces or MAX_ARTICULOS_POR_LISTADO
    ex = _analizar_html(texto_html)
    vistos = set()
    notas: List[Dict[str, str]] = []
    for enlace in ex.enlaces:
        url = urljoin(fuente["url"], enlace["href"]).split("#")[0]
        if url in vistos or url.rstrip("/") == fuente["url"].rstrip("/"):
            continue
        if len(enlace["texto"]) < 20 or not es_enlace_especifico(url):
            continue
        eval_f = validar_fuente(url, fuente["nombre"])
        if not eval_f["es_confiable"] or eval_f["dominio"] != fuente["dominio"]:
            continue
        vistos.add(url)
        notas.append({"titulo": enlace["texto"], "url": url})
        if len(notas) >= maximo:
            break
    return notas


def _fecha_iso_valida(crudo: str) -> Optional[str]:
    crudo = (crudo or "").strip()
    if not crudo:
        return None
    try:
        dt = datetime.fromisoformat(crudo.replace("Z", "+00:00"))
    except ValueError:
        try:
            dt = parsedate_to_datetime(crudo)
        except (TypeError, ValueError):
            return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone(timedelta(hours=-5)))  # hora de Colombia
    return dt.astimezone().isoformat(timespec="seconds")


def extraer_articulo(texto_html: str) -> Dict[str, str]:
    """Obtiene título, resumen y fecha de publicación de una nota HTML (sin inventar la fecha)."""
    ex = _analizar_html(texto_html)
    titulo = _limpiar_html(ex.meta.get("og:title") or ex.titulo_tag)
    resumen = _limpiar_html(
        ex.meta.get("og:description") or ex.meta.get("description") or " ".join(ex.parrafos[:3])
    )
    fecha = None
    for candidato in (
        [ex.meta.get("article:published_time", ""), ex.meta.get("date", ""), ex.meta.get("datepublished", "")]
        + ex.fechas_time
    ):
        fecha = _fecha_iso_valida(candidato)
        if fecha:
            break
    if not fecha:
        m = re.search(r'"datePublished"\s*:\s*"([^"]+)"', texto_html or "")
        fecha = _fecha_iso_valida(m.group(1)) if m else None
    return {"titulo": titulo, "resumen": resumen[:1500], "fecha_iso": fecha or ""}


def _descargar(url: str, headers: Dict[str, str], max_bytes: int = 600_000) -> str:
    with requests.get(url, headers=headers, timeout=HTTP_TIMEOUT_SECONDS, stream=True) as resp:
        resp.raise_for_status()
        # Si redirige fuera de la lista blanca, se descarta
        if not validar_fuente(resp.url)["es_confiable"]:
            raise ValueError("Redirección fuera de la lista blanca")
        contenido = b""
        for chunk in resp.iter_content(chunk_size=16384):
            contenido += chunk
            if len(contenido) >= max_bytes:
                break
        return contenido.decode(resp.encoding or "utf-8", errors="ignore")


def procesar_fuente_html(
    fuente: Dict[str, str], headers: Dict[str, str], db_path: Optional[Path] = None
) -> List[Dict[str, Any]]:
    """Lee un listado oficial, abre las notas nuevas y devuelve los eventos geolocalizables."""
    usar_js = fuente.get("render") == "js"
    descargar = descargar_renderizado if usar_js else _descargar
    notas = parsear_listado_html(descargar(fuente["url"], headers), fuente)
    if not notas and not usar_js and render_js_disponible():
        # Listado vacío: probablemente se arma con JavaScript; se reintenta con navegador.
        usar_js, descargar = True, descargar_renderizado
        notas = parsear_listado_html(descargar(fuente["url"], headers), fuente)
    limite_antiguedad = datetime.now(timezone.utc).astimezone() - timedelta(days=MAX_ANTIGUEDAD_DIAS_HTML)
    eventos: List[Dict[str, Any]] = []
    for nota in notas:
        if url_procesada(nota["url"], db_path=db_path):
            continue
        try:
            art = extraer_articulo(descargar(nota["url"], headers))
        except Exception:
            continue  # no se marca como procesada: se reintenta en el próximo ciclo
        marcar_url_procesada(nota["url"], db_path=db_path)
        if not art["fecha_iso"]:
            continue  # sin fecha de publicación verificable no se registra el hecho
        if datetime.fromisoformat(art["fecha_iso"]) < limite_antiguedad:
            continue
        ev = _evento_desde_texto(art["titulo"] or nota["titulo"], art["resumen"], nota["url"], art["fecha_iso"], fuente)
        if ev:
            eventos.append(ev)
    return eventos


def parsear_feed_xml(contenido_xml: str, fuente_feed: Dict[str, str]) -> List[Dict[str, Any]]:
    """Analiza un RSS/Atom XML de forma segura y filtra hechos violentos geolocalizables."""
    eventos: List[Dict[str, Any]] = []
    root = ET.fromstring(contenido_xml)

    items = root.findall(".//item")
    es_atom = False
    if not items:
        items = root.findall(".//{http://www.w3.org/2005/Atom}entry")
        es_atom = True

    for item in items:
        if es_atom:
            titulo = _limpiar_html(item.findtext("{http://www.w3.org/2005/Atom}title") or "")
            link_el = item.find("{http://www.w3.org/2005/Atom}link")
            link = (link_el.attrib.get("href", "") if link_el is not None else "").strip()
            resumen = _limpiar_html(item.findtext("{http://www.w3.org/2005/Atom}summary") or "")
            pub = (
                item.findtext("{http://www.w3.org/2005/Atom}published")
                or item.findtext("{http://www.w3.org/2005/Atom}updated")
                or ""
            )
        else:
            titulo = _limpiar_html(item.findtext("title") or "")
            link = (item.findtext("link") or "").strip()
            resumen = _limpiar_html(item.findtext("description") or "")
            pub = (
                item.findtext("pubDate")
                or item.findtext("{http://purl.org/dc/elements/1.1/}date")
                or item.findtext("{http://www.w3.org/2005/Atom}published")
                or item.findtext("{http://www.w3.org/2005/Atom}updated")
                or ""
            )

        evento = _evento_desde_texto(titulo, resumen, link, _parsear_fecha_rss(pub), fuente_feed)
        if evento:
            eventos.append(evento)
    return eventos


MAX_DECODIFICACIONES_POR_CICLO = 40


def procesar_google_news(
    consulta: str,
    headers: Dict[str, str],
    db_path: Optional[Path] = None,
    presupuesto: Optional[List[int]] = None,
) -> List[Dict[str, Any]]:
    """Lee una búsqueda de Google Noticias y devuelve eventos geolocalizables.

    Solo se resuelve el enlace real de las notas que ya parecen un evento válido
    (palabra clave + lugar + medio de la lista blanca). Si el enlace no se puede
    resolver, el evento queda con el medio pero sin enlace directo: "sin confirmar".
    """
    resp = requests.get(google_news.url_consulta(consulta), headers=headers, timeout=HTTP_TIMEOUT_SECONDS)
    resp.raise_for_status()
    root = ET.fromstring(resp.text)
    if presupuesto is None:
        presupuesto = [MAX_DECODIFICACIONES_POR_CICLO]
    eventos: List[Dict[str, Any]] = []
    for it in google_news.leer_items(root):
        if not it["enlace_google"] or not it["dominio"] or url_procesada(it["enlace_google"], db_path=db_path):
            continue
        fuente = {"nombre": it["medio"] or it["dominio"], "dominio": it["dominio"]}
        pub = _parsear_fecha_rss(it["fecha"])
        previo = _evento_desde_texto(it["titulo"], "", "", pub, fuente)  # enlace genérico (portada)
        if previo is None:
            marcar_url_procesada(it["enlace_google"], db_path=db_path)
            continue
        evento = previo
        if presupuesto[0] > 0 and google_news.disponible():
            presupuesto[0] -= 1
            real = google_news.resolver_enlace(it["enlace_google"])
            if real and google_news.dominio_de(real).endswith(it["dominio"]):
                evento = _evento_desde_texto(it["titulo"], "", real, pub, fuente) or previo
        marcar_url_procesada(it["enlace_google"], db_path=db_path)
        eventos.append(evento)
    return eventos


def ejecutar_ciclo_ingesta(
    db_path: Optional[Path] = None,
    modo: str = "automatico_rss",
) -> Dict[str, Any]:
    """Consulta los feeds RSS confiables, valida fuentes y realiza verificación cruzada."""
    headers = {
        "User-Agent": "MonitorSeguridadColombia/1.0 (+Observatorio-Verificado; es-CO)"
    }
    feeds_ok = 0
    feeds_error: List[Dict[str, str]] = []
    nuevos = 0
    cruzados = 0
    rechazados = 0

    consultas_gn = [
        {"nombre": f"Google Noticias: {q}", "tipo": "gnews", "consulta": q} for q in GOOGLE_NEWS_CONSULTAS
    ]
    todas_las_fuentes = list(FEEDS_CONFIABLES) + list(FUENTES_HTML_OFICIALES) + consultas_gn
    presupuesto_gn = [MAX_DECODIFICACIONES_POR_CICLO]
    for feed in todas_las_fuentes:
        try:
            if feed.get("tipo") == "html":
                candidatos = procesar_fuente_html(feed, headers, db_path=db_path)
            elif feed.get("tipo") == "gnews":
                candidatos = procesar_google_news(feed["consulta"], headers, db_path=db_path, presupuesto=presupuesto_gn)
            else:
                resp = requests.get(feed["url"], headers=headers, timeout=HTTP_TIMEOUT_SECONDS)
                resp.raise_for_status()
                candidatos = parsear_feed_xml(resp.text, feed)
            feeds_ok += 1
            for cand in candidatos:
                res = registrar_o_cruzar_incidente(cand, db_path=db_path)
                if not res["aceptado"]:
                    rechazados += 1
                elif res["accion"] == "creado":
                    nuevos += 1
                elif res["accion"] == "cruzado_actualizado":
                    cruzados += 1
                rechazados += len(res.get("fuentes_rechazadas") or [])
        except Exception as exc:
            feeds_error.append({"fuente": feed["nombre"], "error": str(exc)[:140]})

    resumen = {
        "feeds_totales": len(todas_las_fuentes),
        "feeds_conectados": feeds_ok,
        "feeds_sin_conexion": len(feeds_error),
        "errores_conexion": feeds_error,
        "eventos_nuevos": nuevos,
        "eventos_actualizados_cruce": cruzados,
        "reportes_rechazados": rechazados,
    }
    registrar_auditoria(
        modo=modo,
        fuentes_consultadas=len(todas_las_fuentes),
        eventos_nuevos=nuevos,
        eventos_actualizados_cruce=cruzados,
        reportes_rechazados=rechazados,
        detalle=resumen,
        db_path=db_path,
    )
    return resumen
