"""Motor de verificación cruzada, neutralidad editorial y deduplicación."""

from __future__ import annotations

import math
import re
from datetime import datetime
from typing import Any, Dict, Iterable, List, Optional, Tuple

from config import CROSS_CHECK_MAX_DISTANCE_KM, CROSS_CHECK_WINDOW_HOURS
from monitor.sources import validar_fuente

TIPOS_EVENTO_VALIDOS = (
    "Ataque con explosivos",
    "Emboscada",
    "Hostigamiento",
    "Combate / Confrontación armada",
    "Incursión armada",
    "Atentado contra infraestructura",
    "Ataque con dron explosivo",
)

CLASES_VICTIMAS_VALIDAS = (
    "Fuerza Pública",
    "Civiles",
    "Integrantes de GAO / Grupos Armados Ilegales",
)

# Adjetivos o expresiones sensacionalistas que se eliminan o sustituyen por lenguaje neutral
ADJETIVOS_SENSACIONALISTAS = [
    (re.compile(r"\b(brutal|salvaje|sanguinario|sanguinaria|atroz|horrendo|horrenda|terrorífico|terrorífica|macabro|macabra|despiadado|despiadada|infernal|cobarde)\b", re.IGNORECASE), ""),
    (re.compile(r"\b(baño de sangre|lluvia de balas|infierno)\b", re.IGNORECASE), "confrontación armada"),
    (re.compile(r"\b(masacre sangrienta)\b", re.IGNORECASE), "homicidio múltiple"),
    (re.compile(r"\s{2,}"), " "),
]


def neutralizar_texto(texto: str) -> str:
    """Depura adjetivos sensacionalistas y mantiene un tono fáctico y neutral."""
    resultado = (texto or "").strip()
    for patron, reemplazo in ADJETIVOS_SENSACIONALISTAS:
        resultado = patron.sub(reemplazo, resultado)
    resultado = re.sub(r"\s+([,.;:])", r"\1", resultado)
    return re.sub(r"\s{2,}", " ", resultado).strip()


def normalizar_tipo_evento(texto: str) -> str:
    """Clasifica un texto o etiqueta en la taxonomía estándar de eventos."""
    t = (texto or "").strip().lower()
    if t in {v.lower() for v in TIPOS_EVENTO_VALIDOS}:
        for v in TIPOS_EVENTO_VALIDOS:
            if v.lower() == t:
                return v
    if re.search(r"\bdron(?:es)?\b", t) and re.search(r"ataque|explosiv|atentado|cargad|hostig|bomba|derrib", t):
        return "Ataque con dron explosivo"
    if "emboscad" in t:
        return "Emboscada"
    if "hostigam" in t or "ráfaga" in t or "rafaga" in t:
        return "Hostigamiento"
    if "explosiv" in t or "carro bomba" in t or "moto bomba" in t or "cilindro" in t or "tatuco" in t or "granada" in t or "atentado" in t or re.search(r"\bminas?\s+(antipersonal|terrestre|quiebrapatas)|campo minado", t):
        if "infraestructura" in t or "oleoducto" in t or "puente" in t or "torre" in t:
            return "Atentado contra infraestructura"
        return "Ataque con explosivos"
    if "incurs" in t or "toma" in t:
        return "Incursión armada"
    if "combate" in t or "enfrentam" in t or "confront" in t or "operación" in t or "operacion" in t:
        return "Combate / Confrontación armada"
    return "Hostigamiento"


def distancia_haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Calcula la distancia geodésica en kilómetros entre dos coordenadas WGS84."""
    radio_tierra = 6371.0
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    a = (
        math.sin(dphi / 2) ** 2
        + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2) ** 2
    )
    return 2 * radio_tierra * math.atan2(math.sqrt(a), math.sqrt(1 - a))


def filtrar_y_evaluar_fuentes(fuentes: Iterable[Dict[str, Any]]) -> Dict[str, Any]:
    """Filtra fuentes contra la lista blanca y evalúa el nivel de confirmación cruzada.

    Reglas:
    - Cero tolerancia con fuentes no verificadas: toda fuente fuera de la lista blanca es rechazada.
    - ≥ 2 fuentes independientes confiables => estado 'confirmado'.
    - 1 fuente confiable => estado 'sin_confirmar' (etiquetado explícitamente).
    - 0 fuentes confiables => estado 'rechazado'.
    """
    por_grupo: Dict[str, Dict[str, Any]] = {}
    rechazadas: List[Dict[str, Any]] = []

    for f in fuentes:
        url = str(f.get("url") or f.get("dominio") or "").strip()
        nombre_dec = str(f.get("nombre") or "").strip()
        eval_f = validar_fuente(url, nombre_dec)
        if not eval_f["es_confiable"]:
            rechazadas.append(
                {
                    "url": url,
                    "nombre": nombre_dec,
                    "motivo": eval_f["motivo_rechazo"],
                }
            )
            continue

        dominio = str(eval_f["dominio"])
        grupo = str(eval_f["grupo"])
        entrada = {
            "nombre": eval_f["nombre_canonico"],
            "dominio": dominio,
            "grupo": grupo,
            "categoria": eval_f["categoria"],
            "etiqueta_categoria": eval_f["etiqueta_categoria"],
            "prioridad": eval_f["prioridad"],
            "url": url,
            "enlace_especifico": bool(eval_f["enlace_especifico"]),
            "verificada_en_linea": bool(f.get("verificada_en_linea", False)),
            "titulo_nota": neutralizar_texto(str(f.get("titulo_nota") or "")),
            "fecha_publicacion": str(f.get("fecha_publicacion") or ""),
        }
        # Una casa editorial o institución cuenta una sola vez; se prefiere el enlace específico.
        previa = por_grupo.get(grupo)
        if previa is None or (entrada["enlace_especifico"] and not previa["enlace_especifico"]):
            por_grupo[grupo] = entrada

    aceptadas = sorted(por_grupo.values(), key=lambda x: (int(x["prioridad"]), str(x["nombre"])))
    especificas = sum(1 for a in aceptadas if a["enlace_especifico"])
    genericas = len(aceptadas) - especificas
    total_unicas = especificas

    if especificas >= 2:
        estado = "confirmado"
        etiqueta = f"Confirmado ({especificas} fuentes verificadas)"
    elif especificas == 1:
        estado = "sin_confirmar"
        etiqueta = "Sin confirmar (1 sola fuente confiable)"
    elif genericas >= 1:
        estado = "sin_confirmar"
        etiqueta = "Sin confirmar (solo referencias genéricas; falta enlace directo a la nota)"
    else:
        estado = "rechazado"
        etiqueta = "Rechazado (sin fuentes confiables)"

    return {
        "estado_verificacion": estado,
        "etiqueta_verificacion": etiqueta,
        "total_fuentes_confiables": total_unicas,
        "fuentes_aceptadas": aceptadas,
        "fuentes_rechazadas": rechazadas,
    }


def _parsear_fecha(fecha_str: str) -> Optional[datetime]:
    if not fecha_str:
        return None
    limpia = fecha_str.replace("Z", "+00:00")
    try:
        return datetime.fromisoformat(limpia).replace(tzinfo=None)
    except ValueError:
        for fmt in ("%Y-%m-%d %H:%M", "%Y-%m-%d", "%Y-%m-%dT%H:%M:%S"):
            try:
                return datetime.strptime(fecha_str[:19], fmt)
            except ValueError:
                continue
    return None


def son_incidentes_equivalentes(inc_a: Dict[str, Any], inc_b: Dict[str, Any]) -> bool:
    """Determina si dos reportes corresponden al mismo hecho para cruce de fuentes."""
    fa = _parsear_fecha(str(inc_a.get("fecha_hora", "")))
    fb = _parsear_fecha(str(inc_b.get("fecha_hora", "")))
    if fa and fb:
        diff_horas = abs((fa - fb).total_seconds()) / 3600.0
        if diff_horas > CROSS_CHECK_WINDOW_HOURS:
            return False

    muni_a = str(inc_a.get("municipio", "")).strip().lower()
    muni_b = str(inc_b.get("municipio", "")).strip().lower()
    depto_a = str(inc_a.get("departamento", "")).strip().lower()
    depto_b = str(inc_b.get("departamento", "")).strip().lower()

    mismo_municipio = bool(muni_a and muni_b and muni_a == muni_b and depto_a == depto_b)
    municipios_distintos = bool(muni_a and muni_b and (muni_a != muni_b or depto_a != depto_b))

    if municipios_distintos:
        return False

    lat_a, lon_a = inc_a.get("latitud"), inc_a.get("longitud")
    lat_b, lon_b = inc_b.get("latitud"), inc_b.get("longitud")
    hay_coordenadas = None not in (lat_a, lon_a, lat_b, lon_b)
    cerca_geo = False
    if hay_coordenadas:
        dist = distancia_haversine_km(float(lat_a), float(lon_a), float(lat_b), float(lon_b))
        cerca_geo = dist <= CROSS_CHECK_MAX_DISTANCE_KM
        # Mismo municipio pero muy lejos entre sí: son hechos distintos.
        if mismo_municipio and not cerca_geo:
            return False

    if not (mismo_municipio or cerca_geo):
        return False

    # El tipo de evento debe coincidir siempre: dos hechos de naturaleza distinta
    # en la misma zona y ventana no se fusionan.
    tipo_a = normalizar_tipo_evento(str(inc_a.get("tipo_evento", "")))
    tipo_b = normalizar_tipo_evento(str(inc_b.get("tipo_evento", "")))
    return tipo_a == tipo_b
