"""Servidor web Flask y planificador periódico del Monitor de Seguridad en Colombia."""

from __future__ import annotations

import hmac
import threading
import time
from collections import defaultdict, deque
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, Optional

from functools import wraps

from flask import Flask, jsonify, render_template, request
from flask_cors import CORS

import config
from config import AUTO_UPDATE_INTERVAL_MINUTES, DATABASE_PATH, SERVER_HOST, SERVER_PORT
from monitor.database import (
    calcular_estadisticas,
    init_db,
    listar_incidentes,
    obtener_historial_auditoria,
    obtener_incidente,
    registrar_o_cruzar_incidente,
)
from monitor.geography import CENTROS_REFERENCIA_MAPA, DEPARTAMENTOS_COLOMBIA
from monitor.ingestor import ejecutar_ciclo_ingesta
from monitor.jurisdiction import ZONAS_JURISDICCION_MAPA, resumen_jurisdicciones_departamentos
from monitor.sources import listar_politica_fuentes
from monitor.verifier import CLASES_VICTIMAS_VALIDAS, TIPOS_EVENTO_VALIDOS


class PlanificadorActualizacion:
    """Ejecuta actualizaciones periódicas en segundo plano con intervalo configurable."""

    def __init__(self, intervalo_minutos: int, db_path: Optional[Path] = None) -> None:
        self.intervalo_minutos = max(5, int(intervalo_minutos))
        self.db_path = db_path
        self._lock = threading.Lock()
        self._stop_event = threading.Event()
        self._thread: Optional[threading.Thread] = None
        ahora = datetime.now(timezone.utc).astimezone()
        self.ultima_actualizacion: str = ahora.isoformat(timespec="seconds")
        self.proxima_actualizacion: str = (
            ahora + timedelta(minutes=self.intervalo_minutos)
        ).isoformat(timespec="seconds")
        self.ultimo_resultado: Dict[str, Any] = {
            "estado": "en_espera",
            "mensaje": "Base documental verificada cargada; en espera del próximo ciclo automático.",
        }
        self.en_ejecucion: bool = False

    def iniciar(self) -> None:
        if self._thread and self._thread.is_alive():
            return
        self._thread = threading.Thread(target=self._bucle, daemon=True, name="MonitorScheduler")
        self._thread.start()

    def detener(self) -> None:
        self._stop_event.set()

    def _bucle(self) -> None:
        while not self._stop_event.is_set():
            espera_seg = self.intervalo_minutos * 60
            if self._stop_event.wait(timeout=espera_seg):
                break
            self.ejecutar_ahora(modo="automatico_periodico")

    def ejecutar_ahora(self, modo: str = "manual") -> Dict[str, Any]:
        with self._lock:
            self.en_ejecucion = True
        try:
            resumen = ejecutar_ciclo_ingesta(db_path=self.db_path, modo=modo)
            ahora = datetime.now(timezone.utc).astimezone()
            with self._lock:
                self.ultima_actualizacion = ahora.isoformat(timespec="seconds")
                self.proxima_actualizacion = (
                    ahora + timedelta(minutes=self.intervalo_minutos)
                ).isoformat(timespec="seconds")
                self.ultimo_resultado = resumen
            return resumen
        finally:
            with self._lock:
                self.en_ejecucion = False

    def obtener_estado(self) -> Dict[str, Any]:
        with self._lock:
            return {
                "intervalo_minutos": self.intervalo_minutos,
                "ultima_actualizacion": self.ultima_actualizacion,
                "proxima_actualizacion": self.proxima_actualizacion,
                "en_ejecucion": self.en_ejecucion,
                "ultimo_resultado": self.ultimo_resultado,
            }


# Colombia continental e insular (caja de seguridad para coordenadas de entrada)
LAT_RANGO = (-4.5, 13.6)
LON_RANGO = (-82.0, -66.5)
MAX_FUENTES_POR_REPORTE = 5


class LimitadorTasa:
    """Límite simple en memoria por IP y minuto para endpoints de escritura."""

    def __init__(self) -> None:
        self._eventos: Dict[str, deque] = defaultdict(deque)
        self._lock = threading.Lock()

    def permitir(self, clave: str, maximo: int) -> bool:
        ahora = time.monotonic()
        with self._lock:
            cola = self._eventos[clave]
            while cola and ahora - cola[0] > 60:
                cola.popleft()
            if len(cola) >= maximo:
                return False
            cola.append(ahora)
            return True


def _es_peticion_local() -> bool:
    # Detrás de un proxy (Render, nginx) llega X-Forwarded-For: no se considera local.
    if request.headers.get("X-Forwarded-For"):
        return False
    return request.remote_addr in ("127.0.0.1", "::1")


def requiere_escritura(limitador: LimitadorTasa):
    """Protege endpoints POST: clave de API (si está configurada) o solo acceso local."""

    def decorador(vista):
        @wraps(vista)
        def envoltura(*args, **kwargs):
            if config.API_KEY:
                enviada = request.headers.get("X-API-Key", "")
                if not hmac.compare_digest(enviada.encode(), config.API_KEY.encode()):
                    return jsonify({"error": "Clave de API ausente o inválida"}), 401
            elif not _es_peticion_local():
                return (
                    jsonify({"error": "Escritura deshabilitada: el servidor no tiene MONITOR_API_KEY configurada"}),
                    403,
                )
            if not limitador.permitir(request.remote_addr or "?", config.WRITE_RATE_LIMIT_PER_MIN):
                return jsonify({"error": "Demasiadas solicitudes; intente en un minuto"}), 429
            return vista(*args, **kwargs)

        return envoltura

    return decorador


def _validar_payload_incidente(payload: Dict[str, Any]) -> Optional[str]:
    """Devuelve un mensaje de error si el reporte es inválido; None si es válido."""
    requeridos = ("departamento", "municipio", "latitud", "longitud", "fuentes")
    faltantes = [c for c in requeridos if c not in payload or payload[c] in (None, "")]
    if faltantes:
        return f"Campos obligatorios faltantes: {', '.join(faltantes)}"
    try:
        lat = float(payload["latitud"])
        lon = float(payload["longitud"])
    except (TypeError, ValueError):
        return "Latitud y longitud deben ser números"
    if not (LAT_RANGO[0] <= lat <= LAT_RANGO[1] and LON_RANGO[0] <= lon <= LON_RANGO[1]):
        return "Coordenadas fuera del territorio colombiano"
    fuentes = payload["fuentes"]
    if not isinstance(fuentes, list) or not all(isinstance(f, dict) for f in fuentes):
        return "El campo 'fuentes' debe ser una lista de objetos con 'url'"
    if len(fuentes) > MAX_FUENTES_POR_REPORTE:
        return f"Máximo {MAX_FUENTES_POR_REPORTE} fuentes por reporte"
    for campo in ("departamento", "municipio", "titulo", "descripcion_neutral", "vereda_corregimiento"):
        valor = payload.get(campo)
        if valor is not None and (not isinstance(valor, str) or len(valor) > 600):
            return f"Campo '{campo}' inválido o demasiado largo"
    return None


def crear_app(
    db_path: Optional[Path] = None,
    iniciar_scheduler: bool = True,
) -> Flask:
    ruta_db = Path(db_path or DATABASE_PATH)
    init_db(ruta_db)

    app = Flask(__name__, template_folder="templates", static_folder="static")
    app.config["MAX_CONTENT_LENGTH"] = config.MAX_REQUEST_BYTES
    # Lectura pública (GET) desde cualquier origen; la escritura no admite CORS cruzado.
    CORS(app, resources={r"/api/*": {"origins": "*", "methods": ["GET", "OPTIONS"]}})
    limitador = LimitadorTasa()
    escritura = requiere_escritura(limitador)

    planificador = PlanificadorActualizacion(AUTO_UPDATE_INTERVAL_MINUTES, db_path=ruta_db)
    if iniciar_scheduler:
        planificador.iniciar()
    app.config["PLANIFICADOR"] = planificador
    app.config["DB_PATH"] = ruta_db

    @app.route("/")
    def index() -> str:
        return render_template("index.html")

    @app.route("/api/incidentes", methods=["GET"])
    def api_listar_incidentes():
        filtros = {
            "departamento": request.args.get("departamento", "Todos"),
            "tipo_evento": request.args.get("tipo_evento", "Todos"),
            "tipo_victima": request.args.get("tipo_victima", "Todos"),
            "estado_verificacion": request.args.get("estado_verificacion", "Todos"),
            "fecha_desde": request.args.get("fecha_desde", ""),
            "fecha_hasta": request.args.get("fecha_hasta", ""),
            "q": request.args.get("q", ""),
        }
        incidentes = listar_incidentes(filtros, db_path=ruta_db)
        estadisticas = calcular_estadisticas(incidentes)

        # Puntos ponderados para el mapa de calor [lat, lon, intensidad]
        puntos_calor = []
        for inc in incidentes:
            severidad = 0.45 + (inc["total_fallecidos"] * 0.25) + (inc["total_heridos"] * 0.12)
            intensidad = min(1.0, round(severidad, 2))
            puntos_calor.append([inc["latitud"], inc["longitud"], intensidad])

        return jsonify(
            {
                "incidentes": incidentes,
                "puntos_calor": puntos_calor,
                "estadisticas": estadisticas,
                "estado_actualizacion": planificador.obtener_estado(),
            }
        )

    @app.route("/api/incidentes/<int:incidente_id>", methods=["GET"])
    def api_detalle_incidente(incidente_id: int):
        inc = obtener_incidente(incidente_id, db_path=ruta_db)
        if not inc:
            return jsonify({"error": "Incidente no encontrado"}), 404
        return jsonify(inc)

    @app.route("/api/incidentes/ingestar", methods=["POST"])
    @escritura
    def api_ingestar_incidente():
        payload = request.get_json(silent=True)
        if not isinstance(payload, dict):
            return jsonify({"aceptado": False, "error": "Se esperaba un objeto JSON"}), 400
        error = _validar_payload_incidente(payload)
        if error:
            return jsonify({"aceptado": False, "error": error}), 400

        resultado = registrar_o_cruzar_incidente(payload, db_path=ruta_db)
        status_code = 201 if resultado.get("aceptado") else 422
        return jsonify(resultado), status_code

    @app.route("/api/actualizar", methods=["POST"])
    @escritura
    def api_actualizar_ahora():
        resumen = planificador.ejecutar_ahora(modo="manual_usuario")
        return jsonify({"ok": True, "resumen": resumen, "estado": planificador.obtener_estado()})

    @app.route("/api/estado", methods=["GET"])
    def api_estado():
        auditoria = obtener_historial_auditoria(limite=12, db_path=ruta_db)
        return jsonify(
            {
                "estado_actualizacion": planificador.obtener_estado(),
                "auditoria": auditoria["auditoria"],
                "rechazos_recientes": auditoria["rechazos_recientes"],
            }
        )

    @app.route("/api/politica-fuentes", methods=["GET"])
    def api_politica_fuentes():
        return jsonify(listar_politica_fuentes())

    @app.route("/api/jurisdicciones", methods=["GET"])
    def api_jurisdicciones():
        return jsonify(
            {
                "zonas": ZONAS_JURISDICCION_MAPA,
                "por_departamento": resumen_jurisdicciones_departamentos(),
            }
        )

    @app.route("/api/catalogos", methods=["GET"])
    def api_catalogos():
        return jsonify(
            {
                "departamentos": DEPARTAMENTOS_COLOMBIA,
                "tipos_evento": list(TIPOS_EVENTO_VALIDOS),
                "clases_victimas": list(CLASES_VICTIMAS_VALIDAS),
                "centros_poblados": CENTROS_REFERENCIA_MAPA,
            }
        )

    return app


if __name__ == "__main__":
    from waitress import serve

    aplicacion = crear_app(iniciar_scheduler=True)
    print(
        f"Monitor de Seguridad Colombia activo en http://{SERVER_HOST}:{SERVER_PORT} "
        f"(actualización periódica cada {AUTO_UPDATE_INTERVAL_MINUTES} min)"
    )
    serve(aplicacion, host=SERVER_HOST, port=SERVER_PORT, threads=6)
