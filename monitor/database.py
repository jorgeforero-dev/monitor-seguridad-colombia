"""Capa de persistencia SQLite, verificación de incidentes y consultas filtradas."""

from __future__ import annotations

import json
import sqlite3
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

import config
from config import DATABASE_PATH
from monitor.geography import calcular_centros_poblados_cercanos
from monitor.jurisdiction import obtener_responsabilidad_territorial
from monitor.online_check import comprobar_url
from monitor.sources import es_enlace_especifico
from monitor.seed_data import INCIDENTES_DOCUMENTALES
from monitor.verifier import (
    filtrar_y_evaluar_fuentes,
    neutralizar_texto,
    normalizar_tipo_evento,
    son_incidentes_equivalentes,
)

_DB_LOCK = threading.Lock()

# Orígenes cuyos enlaces provienen de la base documental o de un canal RSS oficial.
ORIGENES_CONFIABLES_SIN_COMPROBAR = {"base_documental", "ingesta_rss", "importado_historial"}


def _ahora_iso() -> str:
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")


def get_connection(db_path: Optional[Path] = None) -> sqlite3.Connection:
    ruta = Path(db_path or DATABASE_PATH)
    ruta.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(ruta), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def init_db(db_path: Optional[Path] = None) -> None:
    """Inicializa el esquema de base de datos y carga los registros base si está vacía."""
    with _DB_LOCK:
        conn = get_connection(db_path)
        try:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS incidentes (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    codigo_evento TEXT UNIQUE NOT NULL,
                    titulo TEXT NOT NULL,
                    descripcion_neutral TEXT NOT NULL,
                    tipo_evento TEXT NOT NULL,
                    fecha_hora TEXT NOT NULL,
                    departamento TEXT NOT NULL,
                    municipio TEXT NOT NULL,
                    vereda_corregimiento TEXT NOT NULL,
                    latitud REAL NOT NULL,
                    longitud REAL NOT NULL,
                    total_fallecidos INTEGER NOT NULL DEFAULT 0,
                    total_heridos INTEGER NOT NULL DEFAULT 0,
                    victimas_json TEXT NOT NULL,
                    centros_poblados_json TEXT NOT NULL,
                    jurisdiccion_json TEXT NOT NULL,
                    estado_verificacion TEXT NOT NULL,
                    etiqueta_verificacion TEXT NOT NULL,
                    fuentes_json TEXT NOT NULL,
                    origen_registro TEXT NOT NULL DEFAULT 'base_documental',
                    creado_en TEXT NOT NULL,
                    actualizado_en TEXT NOT NULL
                );

                CREATE INDEX IF NOT EXISTS idx_incidentes_depto ON incidentes(departamento);
                CREATE INDEX IF NOT EXISTS idx_incidentes_fecha ON incidentes(fecha_hora);
                CREATE INDEX IF NOT EXISTS idx_incidentes_estado ON incidentes(estado_verificacion);

                CREATE TABLE IF NOT EXISTS auditoria_ingesta (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    fecha_ejecucion TEXT NOT NULL,
                    modo TEXT NOT NULL,
                    fuentes_consultadas INTEGER NOT NULL DEFAULT 0,
                    eventos_nuevos INTEGER NOT NULL DEFAULT 0,
                    eventos_actualizados_cruce INTEGER NOT NULL DEFAULT 0,
                    reportes_rechazados INTEGER NOT NULL DEFAULT 0,
                    detalle_json TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS urls_procesadas (
                    url TEXT PRIMARY KEY,
                    fecha TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS rechazos_fuentes (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    fecha TEXT NOT NULL,
                    url TEXT NOT NULL,
                    dominio TEXT NOT NULL,
                    motivo TEXT NOT NULL,
                    titulo_descartado TEXT NOT NULL
                );
                """
            )
            conn.commit()
        finally:
            conn.close()

    seed_if_empty(db_path)


def url_procesada(url: str, db_path: Optional[Path] = None) -> bool:
    conn = get_connection(db_path)
    try:
        return conn.execute("SELECT 1 FROM urls_procesadas WHERE url = ?", (url,)).fetchone() is not None
    finally:
        conn.close()


def marcar_url_procesada(url: str, db_path: Optional[Path] = None) -> None:
    with _DB_LOCK:
        conn = get_connection(db_path)
        try:
            conn.execute(
                "INSERT OR IGNORE INTO urls_procesadas (url, fecha) VALUES (?, ?)", (url, _ahora_iso())
            )
            conn.commit()
        finally:
            conn.close()


def listar_urls_procesadas(limite: int = 5000, db_path: Optional[Path] = None) -> List[str]:
    conn = get_connection(db_path)
    try:
        rows = conn.execute(
            "SELECT url FROM urls_procesadas ORDER BY fecha DESC LIMIT ?", (limite,)
        ).fetchall()
    finally:
        conn.close()
    return [r["url"] for r in rows]


def _normalizar_victimas(victimas_raw: Dict[str, Any]) -> Dict[str, Any]:
    fp = victimas_raw.get("fuerza_publica") or {}
    civ = victimas_raw.get("civiles") or {}
    gao = victimas_raw.get("grupos_armados_ilegales") or {}

    norm = {
        "fuerza_publica": {
            "fallecidos": max(0, int(fp.get("fallecidos", 0))),
            "heridos": max(0, int(fp.get("heridos", 0))),
            "detalle": neutralizar_texto(str(fp.get("detalle") or "Fuerza Pública")),
        },
        "civiles": {
            "fallecidos": max(0, int(civ.get("fallecidos", 0))),
            "heridos": max(0, int(civ.get("heridos", 0))),
            "detalle": neutralizar_texto(str(civ.get("detalle") or "Población civil")),
        },
        "grupos_armados_ilegales": {
            "fallecidos": max(0, int(gao.get("fallecidos", 0))),
            "heridos": max(0, int(gao.get("heridos", 0))),
            "detalle": neutralizar_texto(str(gao.get("detalle") or "Integrantes de GAO")),
        },
    }
    total_fallecidos = sum(norm[k]["fallecidos"] for k in norm)
    total_heridos = sum(norm[k]["heridos"] for k in norm)
    return {
        "victimas": norm,
        "total_fallecidos": total_fallecidos,
        "total_heridos": total_heridos,
    }


def _row_a_dict(row: sqlite3.Row) -> Dict[str, Any]:
    d = dict(row)
    d["victimas"] = json.loads(d.pop("victimas_json"))
    d["centros_poblados_cercanos"] = json.loads(d.pop("centros_poblados_json"))
    d["responsabilidad_territorial"] = json.loads(d.pop("jurisdiccion_json"))
    d["fuentes"] = json.loads(d.pop("fuentes_json"))
    return d


def _registrar_rechazos(conn: sqlite3.Connection, rechazadas: List[Dict[str, Any]], titulo: str) -> None:
    ahora = _ahora_iso()
    for r in rechazadas:
        url = str(r.get("url") or "")
        dom = url.split("/")[2] if "://" in url and len(url.split("/")) > 2 else url
        conn.execute(
            """
            INSERT INTO rechazos_fuentes (fecha, url, dominio, motivo, titulo_descartado)
            VALUES (?, ?, ?, ?, ?)
            """,
            (ahora, url, dom, str(r.get("motivo") or "Fuente no autorizada"), titulo[:200]),
        )


def registrar_o_cruzar_incidente(
    datos: Dict[str, Any],
    db_path: Optional[Path] = None,
) -> Dict[str, Any]:
    """Valida fuentes, neutraliza lenguaje, calcula geografía/jurisdicción y guarda o cruza el evento."""
    titulo = neutralizar_texto(str(datos.get("titulo") or "Hecho de seguridad registrado"))
    descripcion = neutralizar_texto(str(datos.get("descripcion_neutral") or titulo))
    fuentes_entrada = list(datos.get("fuentes") or [])
    rechazadas_en_linea: List[Dict[str, Any]] = []

    # Verificación en línea (fuera del candado de BD): solo para reportes enviados por
    # API/formulario. La carga documental y la ingesta RSS traen sus propios enlaces.
    origen_previo = str(datos.get("origen_registro") or "")
    if config.VERIFICAR_URLS_EN_LINEA and origen_previo not in ORIGENES_CONFIABLES_SIN_COMPROBAR:
        fuentes_ok: List[Dict[str, Any]] = []
        for f in fuentes_entrada[:5]:
            url_f = str(f.get("url") or "")
            if es_enlace_especifico(url_f):
                chequeo = comprobar_url(url_f, str(datos.get("municipio") or ""))
                if not chequeo["ok"]:
                    rechazadas_en_linea.append(
                        {"url": url_f, "nombre": str(f.get("nombre") or ""), "motivo": chequeo["motivo"]}
                    )
                    continue
                f = {**f, "verificada_en_linea": True}
            fuentes_ok.append(f)
        fuentes_entrada = fuentes_ok

    evaluacion = filtrar_y_evaluar_fuentes(fuentes_entrada)
    evaluacion["fuentes_rechazadas"] = evaluacion["fuentes_rechazadas"] + rechazadas_en_linea

    with _DB_LOCK:
        conn = get_connection(db_path)
        try:
            if evaluacion["fuentes_rechazadas"]:
                _registrar_rechazos(conn, evaluacion["fuentes_rechazadas"], titulo)

            if evaluacion["estado_verificacion"] == "rechazado":
                conn.commit()
                return {
                    "aceptado": False,
                    "accion": "rechazado",
                    "motivo": "Cero tolerancia: ninguna fuente pertenece a la lista blanca verificada.",
                    "fuentes_rechazadas": evaluacion["fuentes_rechazadas"],
                }

            lat = float(datos["latitud"])
            lon = float(datos["longitud"])
            departamento = str(datos["departamento"]).strip()
            municipio = str(datos["municipio"]).strip()
            vereda = neutralizar_texto(str(datos.get("vereda_corregimiento") or "Área rural / urbana"))
            tipo_evento = normalizar_tipo_evento(str(datos.get("tipo_evento") or titulo))
            fecha_hora = str(datos.get("fecha_hora") or _ahora_iso())
            origen = str(datos.get("origen_registro") or "ingesta_rss")

            candidato = {
                "fecha_hora": fecha_hora,
                "departamento": departamento,
                "municipio": municipio,
                "latitud": lat,
                "longitud": lon,
                "tipo_evento": tipo_evento,
            }

            # Buscar incidente equivalente para verificación cruzada automática
            existentes = conn.execute("SELECT * FROM incidentes ORDER BY id DESC LIMIT 200").fetchall()
            for row in existentes:
                inc_ex = _row_a_dict(row)
                if son_incidentes_equivalentes(inc_ex, candidato):
                    fuentes_combinadas = inc_ex["fuentes"] + evaluacion["fuentes_aceptadas"]
                    re_eval = filtrar_y_evaluar_fuentes(fuentes_combinadas)
                    hubo_nuevas = (
                        len(re_eval["fuentes_aceptadas"]) > len(inc_ex["fuentes"])
                        or re_eval["estado_verificacion"] != inc_ex["estado_verificacion"]
                    )

                    if hubo_nuevas:
                        ahora = _ahora_iso()
                        conn.execute(
                            """
                            UPDATE incidentes
                            SET fuentes_json = ?,
                                estado_verificacion = ?,
                                etiqueta_verificacion = ?,
                                actualizado_en = ?
                            WHERE id = ?
                            """,
                            (
                                json.dumps(re_eval["fuentes_aceptadas"], ensure_ascii=False),
                                re_eval["estado_verificacion"],
                                re_eval["etiqueta_verificacion"],
                                ahora,
                                inc_ex["id"],
                            ),
                        )
                    conn.commit()
                    return {
                        "aceptado": True,
                        "accion": "cruzado_actualizado" if hubo_nuevas else "duplicado_omitido",
                        "incidente_id": inc_ex["id"],
                        "estado_verificacion": re_eval["estado_verificacion"],
                        "fuentes_rechazadas": evaluacion["fuentes_rechazadas"],
                    }

            # Nuevo incidente
            victimas_info = _normalizar_victimas(datos.get("victimas") or {})
            centros = calcular_centros_poblados_cercanos(lat, lon, limite=3)
            jurisdiccion = obtener_responsabilidad_territorial(departamento, municipio, vereda)
            ahora = _ahora_iso()

            codigo = str(datos.get("codigo_evento") or "").strip()
            if codigo and conn.execute(
                "SELECT 1 FROM incidentes WHERE codigo_evento = ?", (codigo,)
            ).fetchone():
                codigo = ""  # código ya usado por otro hecho: se genera uno nuevo
            if not codigo:
                count_row = conn.execute("SELECT COUNT(*) AS n FROM incidentes").fetchone()
                seq = int(count_row["n"]) + 1
                codigo = f"COL-{datetime.now().year}-{seq:04d}"
                while conn.execute(
                    "SELECT 1 FROM incidentes WHERE codigo_evento = ?", (codigo,)
                ).fetchone():
                    seq += 1
                    codigo = f"COL-{datetime.now().year}-{seq:04d}"

            cursor = conn.execute(
                """
                INSERT INTO incidentes (
                    codigo_evento, titulo, descripcion_neutral, tipo_evento, fecha_hora,
                    departamento, municipio, vereda_corregimiento, latitud, longitud,
                    total_fallecidos, total_heridos, victimas_json, centros_poblados_json,
                    jurisdiccion_json, estado_verificacion, etiqueta_verificacion,
                    fuentes_json, origen_registro, creado_en, actualizado_en
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    codigo,
                    titulo,
                    descripcion,
                    tipo_evento,
                    fecha_hora,
                    departamento,
                    municipio,
                    vereda,
                    lat,
                    lon,
                    victimas_info["total_fallecidos"],
                    victimas_info["total_heridos"],
                    json.dumps(victimas_info["victimas"], ensure_ascii=False),
                    json.dumps(centros, ensure_ascii=False),
                    json.dumps(jurisdiccion, ensure_ascii=False),
                    evaluacion["estado_verificacion"],
                    evaluacion["etiqueta_verificacion"],
                    json.dumps(evaluacion["fuentes_aceptadas"], ensure_ascii=False),
                    origen,
                    ahora,
                    ahora,
                ),
            )
            conn.commit()
            return {
                "aceptado": True,
                "accion": "creado",
                "incidente_id": cursor.lastrowid,
                "codigo_evento": codigo,
                "estado_verificacion": evaluacion["estado_verificacion"],
                "fuentes_rechazadas": evaluacion["fuentes_rechazadas"],
            }
        finally:
            conn.close()


def seed_if_empty(db_path: Optional[Path] = None) -> None:
    """Inserta los registros documentales iniciales si la tabla está vacía."""
    conn = get_connection(db_path)
    try:
        total = conn.execute("SELECT COUNT(*) AS n FROM incidentes").fetchone()["n"]
    finally:
        conn.close()

    if int(total) > 0:
        return

    for item in INCIDENTES_DOCUMENTALES:
        registrar_o_cruzar_incidente(item, db_path=db_path)

    registrar_auditoria(
        modo="inicializacion_documental",
        fuentes_consultadas=len(INCIDENTES_DOCUMENTALES),
        eventos_nuevos=len(INCIDENTES_DOCUMENTALES),
        eventos_actualizados_cruce=0,
        reportes_rechazados=0,
        detalle={"mensaje": "Carga inicial de registros documentados y verificados en lista blanca."},
        db_path=db_path,
    )


def registrar_auditoria(
    modo: str,
    fuentes_consultadas: int,
    eventos_nuevos: int,
    eventos_actualizados_cruce: int,
    reportes_rechazados: int,
    detalle: Dict[str, Any],
    db_path: Optional[Path] = None,
) -> None:
    with _DB_LOCK:
        conn = get_connection(db_path)
        try:
            conn.execute(
                """
                INSERT INTO auditoria_ingesta (
                    fecha_ejecucion, modo, fuentes_consultadas,
                    eventos_nuevos, eventos_actualizados_cruce,
                    reportes_rechazados, detalle_json
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    _ahora_iso(),
                    modo,
                    fuentes_consultadas,
                    eventos_nuevos,
                    eventos_actualizados_cruce,
                    reportes_rechazados,
                    json.dumps(detalle, ensure_ascii=False),
                ),
            )
            conn.commit()
        finally:
            conn.close()


def listar_incidentes(
    filtros: Optional[Dict[str, Any]] = None,
    db_path: Optional[Path] = None,
) -> List[Dict[str, Any]]:
    """Lista incidentes aplicando filtros geográficos, temporales, de víctimas y verificación."""
    f = filtros or {}
    clauses = ["1=1"]
    params: List[Any] = []

    if f.get("departamento") and f["departamento"] != "Todos":
        clauses.append("departamento = ?")
        params.append(f["departamento"])

    if f.get("tipo_evento") and f["tipo_evento"] != "Todos":
        clauses.append("tipo_evento = ?")
        params.append(f["tipo_evento"])

    if f.get("estado_verificacion") and f["estado_verificacion"] != "Todos":
        clauses.append("estado_verificacion = ?")
        params.append(f["estado_verificacion"])

    if f.get("fecha_desde"):
        clauses.append("substr(fecha_hora, 1, 10) >= ?")
        params.append(f["fecha_desde"])

    if f.get("fecha_hasta"):
        clauses.append("substr(fecha_hora, 1, 10) <= ?")
        params.append(f["fecha_hasta"])

    if f.get("q"):
        patron = f"%{str(f['q']).strip()}%"
        clauses.append(
            "(titulo LIKE ? OR municipio LIKE ? OR vereda_corregimiento LIKE ? "
            "OR departamento LIKE ? OR jurisdiccion_json LIKE ?)"
        )
        params.extend([patron, patron, patron, patron, patron])

    sql = f"SELECT * FROM incidentes WHERE {' AND '.join(clauses)} ORDER BY fecha_hora DESC"

    conn = get_connection(db_path)
    try:
        rows = conn.execute(sql, params).fetchall()
    finally:
        conn.close()

    resultados = [_row_a_dict(r) for r in rows]

    tipo_victima = f.get("tipo_victima")
    if tipo_victima and tipo_victima != "Todos":
        clave_map = {
            "Fuerza Pública": "fuerza_publica",
            "Civiles": "civiles",
            "Integrantes de GAO / Grupos Armados Ilegales": "grupos_armados_ilegales",
        }
        clave = clave_map.get(tipo_victima)
        if clave:
            resultados = [
                inc
                for inc in resultados
                if (inc["victimas"][clave]["fallecidos"] + inc["victimas"][clave]["heridos"]) > 0
            ]

    return resultados


def obtener_incidente(incidente_id: int, db_path: Optional[Path] = None) -> Optional[Dict[str, Any]]:
    conn = get_connection(db_path)
    try:
        row = conn.execute("SELECT * FROM incidentes WHERE id = ?", (incidente_id,)).fetchone()
    finally:
        conn.close()
    return _row_a_dict(row) if row else None


def calcular_estadisticas(incidentes: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Calcula indicadores agregados sobre el conjunto de incidentes filtrado."""
    total = len(incidentes)
    confirmados = sum(1 for i in incidentes if i["estado_verificacion"] == "confirmado")
    sin_confirmar = sum(1 for i in incidentes if i["estado_verificacion"] == "sin_confirmar")

    totales_victimas = {
        "fuerza_publica": {"fallecidos": 0, "heridos": 0},
        "civiles": {"fallecidos": 0, "heridos": 0},
        "grupos_armados_ilegales": {"fallecidos": 0, "heridos": 0},
    }
    por_depto: Dict[str, int] = {}
    por_tipo: Dict[str, int] = {}

    for inc in incidentes:
        depto = inc["departamento"]
        por_depto[depto] = por_depto.get(depto, 0) + 1
        tipo = inc["tipo_evento"]
        por_tipo[tipo] = por_tipo.get(tipo, 0) + 1

        for clave in totales_victimas:
            totales_victimas[clave]["fallecidos"] += inc["victimas"][clave]["fallecidos"]
            totales_victimas[clave]["heridos"] += inc["victimas"][clave]["heridos"]

    return {
        "total_incidentes": total,
        "confirmados": confirmados,
        "sin_confirmar": sin_confirmar,
        "total_fallecidos": sum(v["fallecidos"] for v in totales_victimas.values()),
        "total_heridos": sum(v["heridos"] for v in totales_victimas.values()),
        "desglose_victimas": totales_victimas,
        "por_departamento": sorted(por_depto.items(), key=lambda x: -x[1]),
        "por_tipo_evento": sorted(por_tipo.items(), key=lambda x: -x[1]),
    }


def obtener_historial_auditoria(limite: int = 10, db_path: Optional[Path] = None) -> Dict[str, Any]:
    conn = get_connection(db_path)
    try:
        aud = conn.execute(
            "SELECT * FROM auditoria_ingesta ORDER BY id DESC LIMIT ?", (limite,)
        ).fetchall()
        rec = conn.execute(
            "SELECT * FROM rechazos_fuentes ORDER BY id DESC LIMIT ?", (limite,)
        ).fetchall()
    finally:
        conn.close()

    auditoria = []
    for r in aud:
        item = dict(r)
        item["detalle"] = json.loads(item.pop("detalle_json"))
        auditoria.append(item)

    rechazos = [dict(r) for r in rec]
    return {"auditoria": auditoria, "rechazos_recientes": rechazos}
