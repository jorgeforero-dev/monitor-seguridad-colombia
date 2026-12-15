"""Configuración central del Sistema de Monitoreo de Seguridad en Colombia."""

import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
DATA_DIR.mkdir(parents=True, exist_ok=True)

DATABASE_PATH = Path(
    os.environ.get("MONITOR_DB_PATH", str(DATA_DIR / "monitor_colombia.db"))
)

# Intervalo de actualización periódica automática en minutos (por defecto: cada 2 horas)
AUTO_UPDATE_INTERVAL_MINUTES = int(
    os.environ.get("MONITOR_UPDATE_INTERVAL_MINUTES", "120")
)

# Máximo de notas que se abren por listado HTML y por ciclo (cuida a los sitios oficiales)
MAX_ARTICULOS_POR_LISTADO = int(os.environ.get("MONITOR_MAX_ARTICULOS", "25"))
# Antigüedad máxima (días) de una nota leída desde un listado HTML
MAX_ANTIGUEDAD_DIAS_HTML = int(os.environ.get("MONITOR_MAX_ANTIGUEDAD_DIAS", "7"))

# Tiempo de espera para peticiones HTTP a fuentes oficiales y medios (segundos)
HTTP_TIMEOUT_SECONDS = int(os.environ.get("MONITOR_HTTP_TIMEOUT", "12"))

# Ventana temporal (horas) para considerar que dos reportes describen el mismo hecho
CROSS_CHECK_WINDOW_HOURS = 24

# Distancia máxima (km) para asociar reportes distintos al mismo evento
CROSS_CHECK_MAX_DISTANCE_KM = 25.0

# Verificación en línea: abrir cada enlace de una fuente enviada por API/formulario y
# comprobar que existe, que sigue en la lista blanca tras redirecciones y que menciona
# el municipio del hecho. Se desactiva con MONITOR_VERIFY_URLS=0 (pruebas / Actions).
VERIFICAR_URLS_EN_LINEA = os.environ.get("MONITOR_VERIFY_URLS", "1") not in ("0", "false", "False", "")

# Seguridad de endpoints de escritura (POST). Si MONITOR_API_KEY no está definida,
# solo se aceptan peticiones desde la propia máquina (127.0.0.1 / ::1).
API_KEY = os.environ.get("MONITOR_API_KEY", "")
WRITE_RATE_LIMIT_PER_MIN = int(os.environ.get("MONITOR_WRITE_RATE_LIMIT", "10"))
MAX_REQUEST_BYTES = int(os.environ.get("MONITOR_MAX_REQUEST_BYTES", "65536"))

# Puerto del servidor local
SERVER_HOST = os.environ.get("MONITOR_HOST", "127.0.0.1")
SERVER_PORT = int(os.environ.get("MONITOR_PORT", "5050"))
