"""Registro estricto de fuentes confiables y políticas de exclusión.

Solo se admiten fuentes oficiales del Estado colombiano, organismos
internacionales o de derechos humanos reconocidos y medios tradicionales
colombianos de alta trayectoria editorial. Se excluyen redes sociales,
cuentas anónimas, rumores y portales sensacionalistas.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional
from urllib.parse import urlparse


@dataclass(frozen=True)
class FuenteConfiable:
    dominio: str
    nombre: str
    categoria: str  # "oficial" | "ddhh_internacional" | "prensa_tradicional"
    prioridad: int  # 1 = máxima (Oficial), 2 = DD.HH./Internacional, 3 = Prensa Tradicional
    etiqueta_categoria: str


# Catálogo estricto de dominios autorizados
FUENTES_AUTORIZADAS: Dict[str, FuenteConfiable] = {
    # --- Nivel 1: Comunicados Oficiales ---
    "mindefensa.gov.co": FuenteConfiable(
        dominio="mindefensa.gov.co",
        nombre="Ministerio de Defensa Nacional",
        categoria="oficial",
        prioridad=1,
        etiqueta_categoria="Comunicado Oficial",
    ),
    "policia.gov.co": FuenteConfiable(
        dominio="policia.gov.co",
        nombre="Policía Nacional de Colombia",
        categoria="oficial",
        prioridad=1,
        etiqueta_categoria="Comunicado Oficial",
    ),
    "ejercito.mil.co": FuenteConfiable(
        dominio="ejercito.mil.co",
        nombre="Ejército Nacional de Colombia",
        categoria="oficial",
        prioridad=1,
        etiqueta_categoria="Comunicado Oficial",
    ),
    "armada.mil.co": FuenteConfiable(
        dominio="armada.mil.co",
        nombre="Armada Nacional de Colombia",
        categoria="oficial",
        prioridad=1,
        etiqueta_categoria="Comunicado Oficial",
    ),
    "fac.mil.co": FuenteConfiable(
        dominio="fac.mil.co",
        nombre="Fuerza Aeroespacial Colombiana",
        categoria="oficial",
        prioridad=1,
        etiqueta_categoria="Comunicado Oficial",
    ),
    "cgfm.mil.co": FuenteConfiable(
        dominio="cgfm.mil.co",
        nombre="Comando General de las Fuerzas Militares",
        categoria="oficial",
        prioridad=1,
        etiqueta_categoria="Comunicado Oficial",
    ),
    "fiscalia.gov.co": FuenteConfiable(
        dominio="fiscalia.gov.co",
        nombre="Fiscalía General de la Nación",
        categoria="oficial",
        prioridad=1,
        etiqueta_categoria="Comunicado Oficial",
    ),
    # --- Nivel 2: Organismos Internacionales y Derechos Humanos ---
    "defensoria.gov.co": FuenteConfiable(
        dominio="defensoria.gov.co",
        nombre="Defensoría del Pueblo",
        categoria="ddhh_internacional",
        prioridad=2,
        etiqueta_categoria="Organismo de DD. HH.",
    ),
    "hchr.org.co": FuenteConfiable(
        dominio="hchr.org.co",
        nombre="ONU Derechos Humanos Colombia",
        categoria="ddhh_internacional",
        prioridad=2,
        etiqueta_categoria="Organismo Internacional",
    ),
    "ohchr.org": FuenteConfiable(
        dominio="ohchr.org",
        nombre="ACNUDH / ONU Derechos Humanos",
        categoria="ddhh_internacional",
        prioridad=2,
        etiqueta_categoria="Organismo Internacional",
    ),
    "hrw.org": FuenteConfiable(
        dominio="hrw.org",
        nombre="Human Rights Watch",
        categoria="ddhh_internacional",
        prioridad=2,
        etiqueta_categoria="Organismo de DD. HH.",
    ),
    "icrc.org": FuenteConfiable(
        dominio="icrc.org",
        nombre="Comité Internacional de la Cruz Roja (CICR)",
        categoria="ddhh_internacional",
        prioridad=2,
        etiqueta_categoria="Organismo Internacional",
    ),
    "indepaz.org.co": FuenteConfiable(
        dominio="indepaz.org.co",
        nombre="INDEPAZ",
        categoria="ddhh_internacional",
        prioridad=2,
        etiqueta_categoria="Observatorio de DD. HH.",
    ),
    "unocha.org": FuenteConfiable(
        dominio="unocha.org",
        nombre="OCHA Naciones Unidas",
        categoria="ddhh_internacional",
        prioridad=2,
        etiqueta_categoria="Organismo Internacional",
    ),
    "reliefweb.int": FuenteConfiable(
        dominio="reliefweb.int",
        nombre="ReliefWeb (OCHA)",
        categoria="ddhh_internacional",
        prioridad=2,
        etiqueta_categoria="Organismo Internacional",
    ),
    # --- Nivel 3: Medios Tradicionales de Alta Credibilidad ---
    "eltiempo.com": FuenteConfiable(
        dominio="eltiempo.com",
        nombre="El Tiempo",
        categoria="prensa_tradicional",
        prioridad=3,
        etiqueta_categoria="Prensa Tradicional",
    ),
    "elespectador.com": FuenteConfiable(
        dominio="elespectador.com",
        nombre="El Espectador",
        categoria="prensa_tradicional",
        prioridad=3,
        etiqueta_categoria="Prensa Tradicional",
    ),
    "semana.com": FuenteConfiable(
        dominio="semana.com",
        nombre="Semana",
        categoria="prensa_tradicional",
        prioridad=3,
        etiqueta_categoria="Prensa Tradicional",
    ),
    "bluradio.com": FuenteConfiable(
        dominio="bluradio.com",
        nombre="Blu Radio",
        categoria="prensa_tradicional",
        prioridad=3,
        etiqueta_categoria="Prensa Tradicional",
    ),
    "caracol.com.co": FuenteConfiable(
        dominio="caracol.com.co",
        nombre="Caracol Radio",
        categoria="prensa_tradicional",
        prioridad=3,
        etiqueta_categoria="Prensa Tradicional",
    ),
    "noticiascaracol.com": FuenteConfiable(
        dominio="noticiascaracol.com",
        nombre="Noticias Caracol",
        categoria="prensa_tradicional",
        prioridad=3,
        etiqueta_categoria="Prensa Tradicional",
    ),
    "rcnradio.com": FuenteConfiable(
        dominio="rcnradio.com",
        nombre="RCN Radio",
        categoria="prensa_tradicional",
        prioridad=3,
        etiqueta_categoria="Prensa Tradicional",
    ),
    "noticiasrcn.com": FuenteConfiable(
        dominio="noticiasrcn.com",
        nombre="Noticias RCN",
        categoria="prensa_tradicional",
        prioridad=3,
        etiqueta_categoria="Prensa Tradicional",
    ),
    "wradio.com.co": FuenteConfiable(
        dominio="wradio.com.co",
        nombre="W Radio",
        categoria="prensa_tradicional",
        prioridad=3,
        etiqueta_categoria="Prensa Tradicional",
    ),
    "lasillavacia.com": FuenteConfiable(
        dominio="lasillavacia.com",
        nombre="La Silla Vacía",
        categoria="prensa_tradicional",
        prioridad=3,
        etiqueta_categoria="Prensa Tradicional",
    ),
    "elcolombiano.com": FuenteConfiable(
        dominio="elcolombiano.com",
        nombre="El Colombiano",
        categoria="prensa_tradicional",
        prioridad=3,
        etiqueta_categoria="Prensa Tradicional",
    ),
    "elpais.com.co": FuenteConfiable(
        dominio="elpais.com.co",
        nombre="El País (Cali)",
        categoria="prensa_tradicional",
        prioridad=3,
        etiqueta_categoria="Prensa Tradicional",
    ),
    "efe.com": FuenteConfiable(
        dominio="efe.com",
        nombre="Agencia EFE",
        categoria="prensa_tradicional",
        prioridad=3,
        etiqueta_categoria="Prensa Internacional",
    ),
    "bbc.com": FuenteConfiable(
        dominio="bbc.com",
        nombre="BBC Mundo",
        categoria="prensa_tradicional",
        prioridad=3,
        etiqueta_categoria="Prensa Internacional",
    ),
    "cnn.com": FuenteConfiable(
        dominio="cnn.com",
        nombre="CNN en Español",
        categoria="prensa_tradicional",
        prioridad=3,
        etiqueta_categoria="Prensa Internacional",
    ),
    "france24.com": FuenteConfiable(
        dominio="france24.com",
        nombre="France 24",
        categoria="prensa_tradicional",
        prioridad=3,
        etiqueta_categoria="Prensa Internacional",
    ),
    "dw.com": FuenteConfiable(
        dominio="dw.com",
        nombre="DW Español",
        categoria="prensa_tradicional",
        prioridad=3,
        etiqueta_categoria="Prensa Internacional",
    ),
    "reuters.com": FuenteConfiable(
        dominio="reuters.com",
        nombre="Reuters",
        categoria="prensa_tradicional",
        prioridad=3,
        etiqueta_categoria="Prensa Internacional",
    ),
    "apnews.com": FuenteConfiable(
        dominio="apnews.com",
        nombre="Associated Press",
        categoria="prensa_tradicional",
        prioridad=3,
        etiqueta_categoria="Prensa Internacional",
    ),
}

# Dominios bloqueados explícitamente (redes sociales, mensajería anónima, blogs no verificados)
DOMINIOS_BLOQUEADOS = {
    "x.com": "Red social sin verificación editorial",
    "twitter.com": "Red social sin verificación editorial",
    "tiktok.com": "Red social sin verificación editorial",
    "facebook.com": "Red social sin verificación editorial",
    "fb.com": "Red social sin verificación editorial",
    "instagram.com": "Red social sin verificación editorial",
    "t.me": "Canal de mensajería no verificable",
    "telegram.me": "Canal de mensajería no verificable",
    "whatsapp.com": "Mensajería privada no verificable",
    "reddit.com": "Foro anónimo sin verificación",
    "blogspot.com": "Blog personal no verificado",
    "wordpress.com": "Blog no verificado",
    "threads.net": "Red social sin verificación editorial",
    "youtube.com": "Plataforma de video no admitida como fuente primaria sin respaldo oficial",
    "youtu.be": "Plataforma de video no admitida como fuente primaria sin respaldo oficial",
}

# Canales RSS/Atom públicos de fuentes incluidas en la lista blanca
FEEDS_CONFIABLES: List[Dict[str, str]] = [
    {
        "nombre": "El Tiempo - Justicia y Nación",
        "dominio": "eltiempo.com",
        "url": "https://www.eltiempo.com/rss/justicia.xml",
    },
    {
        "nombre": "El Tiempo - Colombia",
        "dominio": "eltiempo.com",
        "url": "https://www.eltiempo.com/rss/colombia.xml",
    },
    {
        "nombre": "El Espectador - Judicial",
        "dominio": "elespectador.com",
        "url": "https://www.elespectador.com/arc/outboundfeeds/rss/category/judicial/",
    },
    {
        "nombre": "El Espectador - Colombia",
        "dominio": "elespectador.com",
        "url": "https://www.elespectador.com/arc/outboundfeeds/rss/category/colombia/",
    },
    {
        "nombre": "Blu Radio - Nación",
        "dominio": "bluradio.com",
        "url": "https://www.bluradio.com/nacion.rss",
    },
    {
        "nombre": "RCN Radio - Judicial",
        "dominio": "rcnradio.com",
        "url": "https://www.rcnradio.com/rss/judicial",
    },
    {
        "nombre": "El Colombiano - Colombia",
        "dominio": "elcolombiano.com",
        "url": "https://www.elcolombiano.com/rss/colombia.xml",
    },
]


# Casas editoriales / instituciones que NO cuentan como fuentes independientes entre sí.
# Dos enlaces del mismo grupo equivalen a una sola confirmación.
GRUPOS_EDITORIALES: Dict[str, str] = {
    "mindefensa.gov.co": "sector_defensa",
    "policia.gov.co": "sector_defensa",
    "ejercito.mil.co": "sector_defensa",
    "armada.mil.co": "sector_defensa",
    "fac.mil.co": "sector_defensa",
    "cgfm.mil.co": "sector_defensa",
    "hchr.org.co": "onu_ddhh",
    "ohchr.org": "onu_ddhh",
    "unocha.org": "onu_ocha",
    "reliefweb.int": "onu_ocha",
    "caracol.com.co": "prisa_radio",
    "wradio.com.co": "prisa_radio",
    "noticiascaracol.com": "grupo_valorem",
    "bluradio.com": "grupo_valorem",
    "elespectador.com": "grupo_valorem",
    "rcnradio.com": "grupo_rcn",
    "noticiasrcn.com": "grupo_rcn",
    "eltiempo.com": "casa_editorial_el_tiempo",
    "semana.com": "grupo_semana",
    # Agencias y medios internacionales: se agrupan porque suelen republicar despachos
    # de agencia (EFE, AFP, Reuters, AP). Cuentan como UNA sola confirmación entre sí.
    "efe.com": "prensa_internacional",
    "cnn.com": "prensa_internacional",
    "france24.com": "prensa_internacional",
    "dw.com": "prensa_internacional",
    "reuters.com": "prensa_internacional",
    "apnews.com": "prensa_internacional",
    "bbc.com": "bbc",
}

# Búsquedas de Google Noticias (RSS). Cada una trae las últimas 24 h de varios medios.
GOOGLE_NEWS_CONSULTAS: List[str] = [
    "atentado Colombia",
    "ataque explosivo Colombia Fuerza Pública",
    "ataque con dron Colombia",
    "hostigamiento estación de policía",
    "emboscada soldados Colombia",
    "combates Ejército disidencias",
    "atentado Cauca",
    "ataque Catatumbo Norte de Santander",
    "ataque Antioquia Ejército",
    "ataque Arauca ELN",
    "atentado Valle del Cauca Jamundí",
    "ataque Nariño Putumayo Caquetá Guaviare",
]

_EXTENSIONES_ARTICULO = (".html", ".htm", ".aspx", ".php", ".shtml")


def es_enlace_especifico(url: str) -> bool:
    """Indica si la URL apunta a una nota concreta y no a una portada o sección.

    Solo los enlaces específicos cuentan para confirmar un evento: una portada
    (p. ej. https://www.eltiempo.com/justicia) no prueba que el hecho se reportó.
    """
    texto = (url or "").strip()
    if not texto:
        return False
    if "://" not in texto:
        texto = f"https://{texto}"
    ruta = urlparse(texto).path.strip("/")
    if not ruta:
        return False
    ultimo = ruta.split("/")[-1].lower()
    if ultimo.endswith(_EXTENSIONES_ARTICULO):
        return True
    if any(ch.isdigit() for ch in ultimo):
        return True
    return ultimo.count("-") >= 2


def grupo_de(dominio: str) -> str:
    return GRUPOS_EDITORIALES.get(dominio, dominio)


# Las Fuerzas Militares y la Policía no publican RSS: se leen sus secciones de noticias/comunicados (HTML).
# Las que llevan render "js" cargan con JavaScript. Las URLs de listado deben revisarse si el sitio cambia.
FUENTES_HTML_OFICIALES: List[Dict[str, str]] = [
    {"nombre": "Ejército Nacional - Sala de Prensa", "dominio": "ejercito.mil.co",
     "url": "https://www.ejercito.mil.co/sala-de-prensa", "tipo": "html"},
    {"nombre": "Ejército Nacional - Noticias regionales", "dominio": "ejercito.mil.co",
     "url": "https://www.ejercito.mil.co/noticias", "tipo": "html"},
    {"nombre": "Comando General de las Fuerzas Militares - Noticias", "dominio": "cgfm.mil.co",
     "url": "https://www.cgfm.mil.co/es/noticias", "tipo": "html"},
    {"nombre": "Fuerza Aeroespacial - Noticias", "dominio": "fac.mil.co",
     "url": "https://www.fac.mil.co/es/noticias", "tipo": "html"},
    {"nombre": "Fuerza Aeroespacial - Comunicados", "dominio": "fac.mil.co",
     "url": "https://www.fac.mil.co/es/comunicados", "tipo": "html"},
    {"nombre": "Armada Nacional - Portada", "dominio": "armada.mil.co",
     "url": "https://www.armada.mil.co/", "tipo": "html"},
    {"nombre": "Policía Nacional - Noticias", "dominio": "policia.gov.co",
     "url": "https://www.policia.gov.co/noticias", "tipo": "html"},
    # Su sitio se construye con JavaScript: se lee con navegador sin interfaz (Playwright).
    {"nombre": "Ministerio de Defensa - Portada", "dominio": "mindefensa.gov.co",
     "url": "https://www.mindefensa.gov.co/", "tipo": "html", "render": "js"},
]


def extraer_dominio(url: str) -> str:
    """Extrae el dominio normalizado (sin www.) de una URL o cadena de dominio."""
    texto = (url or "").strip().lower()
    if not texto:
        return ""
    if "://" not in texto:
        texto = f"https://{texto}"
    parsed = urlparse(texto)
    host = parsed.netloc.split(":")[0].strip().lower()
    if host.startswith("www."):
        host = host[4:]
    return host


def buscar_fuente_en_catalogo(dominio: str) -> Optional[FuenteConfiable]:
    """Busca coincidencia exacta o por subdominio dentro de FUENTES_AUTORIZADAS."""
    if not dominio:
        return None
    if dominio in FUENTES_AUTORIZADAS:
        return FUENTES_AUTORIZADAS[dominio]
    for dom_base, fuente in FUENTES_AUTORIZADAS.items():
        if dominio.endswith(f".{dom_base}"):
            return fuente
    return None


def buscar_bloqueo(dominio: str) -> Optional[str]:
    """Verifica si el dominio pertenece a la lista de exclusión explícita."""
    if not dominio:
        return "URL o dominio vacío"
    for dom_bloqueado, motivo in DOMINIOS_BLOQUEADOS.items():
        if dominio == dom_bloqueado or dominio.endswith(f".{dom_bloqueado}"):
            return motivo
    return None


def validar_fuente(url: str, nombre_declarado: str = "") -> Dict[str, object]:
    """Valida estrictamente si una fuente cumple la política de confiabilidad.

    Retorna un diccionario con `es_confiable`, metadatos de prioridad o `motivo_rechazo`.
    """
    dominio = extraer_dominio(url)
    motivo_bloqueo = buscar_bloqueo(dominio)
    if motivo_bloqueo:
        return {
            "es_confiable": False,
            "dominio": dominio,
            "nombre_declarado": nombre_declarado,
            "motivo_rechazo": f"Fuente excluida ({motivo_bloqueo})",
        }

    fuente = buscar_fuente_en_catalogo(dominio)
    if fuente is None:
        return {
            "es_confiable": False,
            "dominio": dominio,
            "nombre_declarado": nombre_declarado,
            "motivo_rechazo": "Dominio no incluido en la lista blanca de fuentes verificadas",
        }

    return {
        "es_confiable": True,
        "dominio": fuente.dominio,
        "nombre_canonico": fuente.nombre,
        "categoria": fuente.categoria,
        "etiqueta_categoria": fuente.etiqueta_categoria,
        "prioridad": fuente.prioridad,
        "grupo": grupo_de(fuente.dominio),
        "enlace_especifico": es_enlace_especifico(url),
        "motivo_rechazo": "",
    }


def listar_politica_fuentes() -> Dict[str, object]:
    """Devuelve la lista completa de fuentes permitidas y dominios bloqueados."""
    por_categoria: Dict[str, List[Dict[str, object]]] = {
        "oficial": [],
        "ddhh_internacional": [],
        "prensa_tradicional": [],
    }
    for fuente in sorted(FUENTES_AUTORIZADAS.values(), key=lambda f: (f.prioridad, f.nombre)):
        por_categoria[fuente.categoria].append(
            {
                "nombre": fuente.nombre,
                "dominio": fuente.dominio,
                "etiqueta": fuente.etiqueta_categoria,
                "prioridad": fuente.prioridad,
            }
        )
    return {
        "fuentes_autorizadas": por_categoria,
        "dominios_excluidos": [
            {"dominio": dom, "motivo": mot}
            for dom, mot in sorted(DOMINIOS_BLOQUEADOS.items())
        ],
        "regla_cruce": "Se requieren al menos 2 fuentes independientes (casas editoriales o instituciones distintas) de la lista blanca, con enlace directo a la nota, para marcar un evento como 'Confirmado'. Portadas o secciones no cuentan como confirmación. Eventos con 1 sola fuente se marcan como 'Sin confirmar'.",
    }
