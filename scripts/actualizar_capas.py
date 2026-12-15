"""Actualiza las capas de datos abiertos (coca e incautaciones) desde datos.gov.co.

- Coca por municipio: MinJusticia / UNODC-SIMCI (conjunto acs4-3wgp). Cambia una vez al año.
- Incautaciones de cocaína: MinDefensa (conjunto 26zg-9p9r). Se actualiza cada mes.

Si la descarga falla o los datos no pasan la validación, se conserva el archivo anterior:
la página nunca se queda sin capa por un fallo de red.
"""

from __future__ import annotations

import json
import re
from datetime import date, timedelta
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent.parent
DATOS = ROOT / "static" / "data"
BASE = "https://www.datos.gov.co/resource"
COCA_ID = "acs4-3wgp"
INCAUT_ID = "26zg-9p9r"
TERROR_ID = "yi5j-5fe9"
FP_ID = "8rpn-wpty"
TIMEOUT = 60


def _get(recurso: str, params: dict) -> list[dict]:
    r = requests.get(f"{BASE}/{recurso}.json", params=params, timeout=TIMEOUT,
                     headers={"User-Agent": "observatorio-seguridad-colombia/1.0"})
    r.raise_for_status()
    return r.json()


def procesar_coca(filas: list[dict]) -> dict:
    """Convierte las filas de SIMCI en {cod_dane: [ha_año-4, ha_año-2, ha_último]}."""
    anios = sorted({int(k[1:]) for f in filas for k in f if re.fullmatch(r"_\d{4}", k)})
    con_dato = [a for a in anios if any(float(f.get(f"_{a}") or 0) > 0 for f in filas)]
    if not con_dato:
        raise ValueError("sin columnas de año con datos")
    ultimo = con_dato[-1]
    ref = [ultimo - 4, ultimo - 2, ultimo]
    mpios = {}
    for f in filas:
        vals = [round(float(f.get(f"_{a}") or 0)) for a in ref]
        if vals[2] > 0 and f.get("codmpio"):
            mpios[str(f["codmpio"]).zfill(5)] = vals
    return {
        "fuente": "MinJusticia / UNODC-SIMCI, datos.gov.co conjunto acs4-3wgp (Detección de cultivos de coca, ha a 31-dic)",
        "anios": ref,
        "mpios": mpios,
    }


def procesar_incautaciones(por_mpio: list[dict], ultima_fecha: str) -> dict:
    """Agrega kg por municipio DANE; lo demás (países, aguas internacionales) va a 'exterior'."""
    desde = date(int(ultima_fecha[:4]) - 1, 1, 1).isoformat()
    mpios, ext = {}, {}
    total_col = total_ext = 0
    for f in por_mpio:
        kg = float(f.get("kg") or 0)
        cod = str(f.get("cod_muni") or "")
        if len(cod) <= 5 and cod != "1111":
            total_col += kg
            if round(kg) >= 3:
                mpios[cod.zfill(5)] = round(kg)
        else:
            total_ext += kg
            nombre = f.get("municipio") or cod
            ext[nombre] = ext.get(nombre, 0) + kg
    exterior = sorted(([n, round(v)] for n, v in ext.items()), key=lambda x: -x[1])[:30]
    return {
        "fuente": "MinDefensa, datos.gov.co conjunto 26zg-9p9r (Incautaciones de cocaína, kg)",
        "periodo": f"{desde} a {ultima_fecha[:10]}",
        "total_colombia_kg": round(total_col),
        "total_exterior_kg": round(total_ext),
        "mpios": mpios,
        "exterior": exterior,
    }


def ventana_12_meses(ultima_fecha: str) -> tuple[str, str]:
    """Últimos 12 meses completos que terminan en el último dato (p. ej. 2025-11-01 a 2026-10-31)."""
    fin = date.fromisoformat(ultima_fecha[:10])
    sig = (fin.replace(day=1) + timedelta(days=32)).replace(day=1)
    return sig.replace(year=sig.year - 1).isoformat(), fin.isoformat()


def procesar_oficial(terror: list[dict], fuerza_publica: list[dict], desde: str, hasta: str) -> dict:
    """Une terrorismo y afectación a la Fuerza Pública: {cod: [casos, asesinados, heridos]}."""
    mpios: dict[str, list[int]] = {}
    for f in terror:
        cod = str(f.get("cod_muni") or "")
        if 0 < len(cod) <= 5:
            mpios.setdefault(cod.zfill(5), [0, 0, 0])[0] += round(float(f.get("c") or 0))
    for f in fuerza_publica:
        cod = str(f.get("cod_muni") or "")
        if not 0 < len(cod) <= 5:
            continue
        fila = mpios.setdefault(cod.zfill(5), [0, 0, 0])
        n = round(float(f.get("c") or 0))
        if f.get("accion") == "ASESINADO":
            fila[1] += n
        elif f.get("accion") == "HERIDO":
            fila[2] += n
    return {
        "fuente": "MinDefensa, datos.gov.co: TERRORISMO (yi5j-5fe9) y AFECTACIÓN DE MIEMBROS DE LA FUERZA PÚBLICA (8rpn-wpty)",
        "periodo": f"{desde} a {hasta}",
        "total_terrorismo": sum(v[0] for v in mpios.values()),
        "total_asesinados": sum(v[1] for v in mpios.values()),
        "total_heridos": sum(v[2] for v in mpios.values()),
        "mpios": mpios,
    }


def _guardar(nombre: str, datos: dict) -> None:
    destino = DATOS / nombre
    tmp = destino.with_suffix(".tmp")
    tmp.write_text(json.dumps(datos, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    tmp.replace(destino)


def actualizar_coca() -> bool:
    datos = procesar_coca(_get(COCA_ID, {"$limit": 5000}))
    if len(datos["mpios"]) < 100:
        raise ValueError(f"solo {len(datos['mpios'])} municipios con coca: se descarta por sospechoso")
    _guardar("coca_municipal.json", datos)
    print(f"Coca: {len(datos['mpios'])} municipios, año {datos['anios'][-1]}")
    return True


def actualizar_incautaciones() -> bool:
    maximo = _get(INCAUT_ID, {"$select": "max(fecha_hecho) as f"})[0]["f"]
    desde = date(int(maximo[:4]) - 1, 1, 1).isoformat()
    filas = _get(INCAUT_ID, {
        "$select": "cod_muni,municipio,sum(cantidad) as kg",
        "$where": f"fecha_hecho>='{desde}T00:00:00'",
        "$group": "cod_muni,municipio",
        "$limit": 5000,
    })
    datos = procesar_incautaciones(filas, maximo)
    if len(datos["mpios"]) < 100 or datos["total_colombia_kg"] <= 0:
        raise ValueError("datos de incautaciones incompletos: se descartan")
    _guardar("incautaciones.json", datos)
    print(f"Incautaciones: {len(datos['mpios'])} municipios, {datos['periodo']}")
    return True


def actualizar_oficial() -> bool:
    maximo = _get(TERROR_ID, {"$select": "max(fecha_hecho) as f"})[0]["f"]
    desde, hasta = ventana_12_meses(maximo)
    donde = f"fecha_hecho>='{desde}T00:00:00' AND fecha_hecho<='{hasta}T23:59:59'"
    terror = _get(TERROR_ID, {"$select": "cod_muni,sum(cantidad) as c", "$where": donde,
                              "$group": "cod_muni", "$limit": 5000})
    fp = _get(FP_ID, {"$select": "cod_muni,accion,sum(cantidad) as c", "$where": donde,
                      "$group": "cod_muni,accion", "$limit": 5000})
    datos = procesar_oficial(terror, fp, desde, hasta)
    if len(datos["mpios"]) < 50 or datos["total_terrorismo"] <= 0:
        raise ValueError("datos oficiales incompletos: se descartan")
    _guardar("oficial_fp.json", datos)
    print(f"Oficial: {datos['total_terrorismo']} casos de terrorismo, {datos['total_asesinados']} asesinados y "
          f"{datos['total_heridos']} heridos de la Fuerza Pública, {datos['periodo']}")
    return True


def actualizar_todo() -> None:
    for nombre, fn in (("coca", actualizar_coca), ("incautaciones", actualizar_incautaciones),
                       ("terrorismo y Fuerza Pública", actualizar_oficial)):
        try:
            fn()
        except Exception as exc:  # noqa: BLE001 - nunca romper la publicación por esto
            print(f"AVISO: no se pudo actualizar {nombre} ({exc}); se conserva la versión anterior.")


if __name__ == "__main__":
    actualizar_todo()
