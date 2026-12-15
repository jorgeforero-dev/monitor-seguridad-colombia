"""Catálogo geográfico completo de Colombia (32 departamentos, Bogotá D.C. y 1.122 municipios)."""

from __future__ import annotations

import json
import math
import re
import unicodedata
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from monitor.verifier import distancia_haversine_km

_DATA_DIR = Path(__file__).resolve().parent.parent / "static" / "data"
_MUNICIPIOS_FILE = _DATA_DIR / "municipios_colombia.json"

# Corregimientos y centros poblados estratégicos verificados dentro de su municipio DANE
CORREGIMIENTOS_CLAVE: List[Dict[str, Any]] = [
    {"nombre": "El Plateado", "municipio": "Argelia", "departamento": "Cauca", "lat": 2.3458, "lon": -77.1850, "tipo": "Corregimiento"},
    {"nombre": "Tacueyó", "municipio": "Toribío", "departamento": "Cauca", "lat": 2.9056, "lon": -76.3008, "tipo": "Corregimiento"},
    {"nombre": "Robles", "municipio": "Jamundí", "departamento": "Valle del Cauca", "lat": 3.1517, "lon": -76.5928, "tipo": "Corregimiento"},
    {"nombre": "Potrerito", "municipio": "Jamundí", "departamento": "Valle del Cauca", "lat": 3.2375, "lon": -76.5881, "tipo": "Corregimiento"},
    {"nombre": "La Gabarra", "municipio": "Tibú", "departamento": "Norte de Santander", "lat": 8.9992, "lon": -72.9056, "tipo": "Corregimiento"},
    {"nombre": "Betoyes", "municipio": "Tame", "departamento": "Arauca", "lat": 6.6050, "lon": -71.4917, "tipo": "Corregimiento"},
    {"nombre": "Puerto Valdivia", "municipio": "Valdivia", "departamento": "Antioquia", "lat": 7.2839, "lon": -75.3944, "tipo": "Corregimiento"},
    {"nombre": "Llorente", "municipio": "Tumaco", "departamento": "Nariño", "lat": 1.4819, "lon": -78.5269, "tipo": "Corregimiento"},
]


def _cargar_centros_poblados() -> List[Dict[str, Any]]:
    registros: List[Dict[str, Any]] = []
    if _MUNICIPIOS_FILE.exists():
        with _MUNICIPIOS_FILE.open("r", encoding="utf-8") as f:
            registros.extend(json.load(f))
    registros.extend(CORREGIMIENTOS_CLAVE)
    return registros


CENTROS_POBLADOS: List[Dict[str, Any]] = _cargar_centros_poblados()
DEPARTAMENTOS_COLOMBIA: List[str] = sorted({c["departamento"] for c in CENTROS_POBLADOS})

# Subconjunto de referencia para capa visual rápida (capitales + corregimientos clave)
CENTROS_REFERENCIA_MAPA: List[Dict[str, Any]] = [
    c for c in CENTROS_POBLADOS if c.get("tipo") in ("Capital departamental", "Corregimiento")
]


def _quitar_tildes(texto: str) -> str:
    return "".join(
        ch for ch in unicodedata.normalize("NFD", texto.lower()) if unicodedata.category(ch) != "Mn"
    )


def rumbo_cardinal(lat1: float, lon1: float, lat2: float, lon2: float) -> str:
    """Calcula el rumbo cardinal desde (lat1, lon1) hacia (lat2, lon2)."""
    dlat = lat2 - lat1
    dlon = lon2 - lon1
    angulo = (math.degrees(math.atan2(dlon, dlat)) + 360) % 360
    sectores = ["N", "NE", "E", "SE", "S", "SO", "O", "NO"]
    indice = int((angulo + 22.5) // 45) % 8
    return sectores[indice]


def calcular_centros_poblados_cercanos(
    lat: float,
    lon: float,
    limite: int = 3,
) -> List[Dict[str, Any]]:
    """Calcula los centros poblados más cercanos entre los 1.122 municipios y corregimientos."""
    distancias: List[Tuple[float, Dict[str, Any]]] = []
    for cp in CENTROS_POBLADOS:
        dist = distancia_haversine_km(lat, lon, float(cp["lat"]), float(cp["lon"]))
        distancias.append((dist, cp))

    distancias.sort(key=lambda item: item[0])
    resultado: List[Dict[str, Any]] = []
    for dist, cp in distancias[:limite]:
        rumbo = rumbo_cardinal(lat, lon, float(cp["lat"]), float(cp["lon"]))
        resultado.append(
            {
                "nombre": cp["nombre"],
                "municipio": cp["municipio"],
                "departamento": cp["departamento"],
                "tipo": cp["tipo"],
                "distancia_km": round(dist, 2),
                "rumbo": rumbo,
            }
        )
    return resultado


# Nombres de municipio que coinciden con palabras comunes en las noticias:
# solo se aceptan si el texto menciona también su departamento.
_NOMBRES_AMBIGUOS = {"colombia", "valle", "bolivar", "union", "palmas", "cruces", "concordia"}


def geocodificar_texto(texto: str) -> Optional[Dict[str, Any]]:
    """Identifica el municipio o corregimiento colombiano mencionado en un texto.

    Gana el lugar que aparece primero en el texto (los titulares nombran primero el
    sitio del hecho); los corregimientos tienen prioridad sobre los municipios.
    """
    norm = _quitar_tildes(texto or "")
    if not norm:
        return None

    prioridad = {"Corregimiento": 0, "Cabecera municipal": 1, "Capital departamental": 2}
    candidatos = []
    for cp in CENTROS_POBLADOS:
        nombre_norm = _quitar_tildes(cp["nombre"].split("(")[0].strip())
        if len(nombre_norm) < 4:
            continue
        m = re.search(rf"\b{re.escape(nombre_norm)}\b", norm)
        if not m:
            continue
        depto_norm = _quitar_tildes(cp["departamento"])
        if nombre_norm in _NOMBRES_AMBIGUOS and depto_norm not in norm:
            continue
        # prioridad: tipo, luego posición en el texto, luego nombre más largo
        candidatos.append((prioridad.get(cp["tipo"], 1), m.start(), -len(nombre_norm), cp))

    if not candidatos:
        return None
    candidatos.sort(key=lambda c: c[:3])
    cp = candidatos[0][3]
    nombre_norm = _quitar_tildes(cp["nombre"])
    # Municipios homónimos (ej. Argelia en Cauca vs Antioquia/Valle): usar el departamento del texto.
    mismos = [c for c in CENTROS_POBLADOS if _quitar_tildes(c["nombre"]) == nombre_norm]
    elegido = cp
    if len(mismos) > 1:
        elegido = next((c for c in mismos if _quitar_tildes(c["departamento"]) in norm), cp)

    return {
        "departamento": elegido["departamento"],
        "municipio": elegido["municipio"],
        "vereda_corregimiento": elegido["nombre"] if elegido["tipo"] == "Corregimiento" else "Área urbana / rural cercana",
        "latitud": float(elegido["lat"]),
        "longitud": float(elegido["lon"]),
    }

    # Priorizar corregimientos y municipios no capitales sobre capitales departamentales
    prioridad = {"Corregimiento": 0, "Cabecera municipal": 1, "Capital departamental": 2}
    ordenados = sorted(
        CENTROS_POBLADOS,
        key=lambda c: (prioridad.get(c["tipo"], 1), -len(c["nombre"])),
    )

    for cp in ordenados:
        nombre_norm = _quitar_tildes(cp["nombre"].split("(")[0].strip())
        if len(nombre_norm) < 4:
            continue
        if re.search(rf"\b{re.escape(nombre_norm)}\b", norm):
            # Si hay municipios homónimos (ej. Argelia en Cauca vs Antioquia/Valle),
            # comprobar si el texto menciona el departamento.
            depto_norm = _quitar_tildes(cp["departamento"])
            mismos = [c for c in ordenados if _quitar_tildes(c["nombre"]) == nombre_norm]
            if len(mismos) > 1:
                match_depto = next(
                    (c for c in mismos if _quitar_tildes(c["departamento"]) in norm),
                    None,
                )
                elegido = match_depto or cp
            else:
                elegido = cp

            return {
                "departamento": elegido["departamento"],
                "municipio": elegido["municipio"],
                "vereda_corregimiento": elegido["nombre"] if elegido["tipo"] == "Corregimiento" else "Área urbana / rural cercana",
                "latitud": float(elegido["lat"]),
                "longitud": float(elegido["lon"]),
            }
    return None
