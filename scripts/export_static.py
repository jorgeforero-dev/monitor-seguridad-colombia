"""Exporta una versión estática en docs/ compatible con GitHub Pages."""

from __future__ import annotations

import json
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from monitor.database import init_db, listar_incidentes, obtener_historial_auditoria
from monitor.geography import CENTROS_REFERENCIA_MAPA, DEPARTAMENTOS_COLOMBIA
from monitor.jurisdiction import ZONAS_JURISDICCION_MAPA, resumen_jurisdicciones_departamentos
from monitor.sources import listar_politica_fuentes
from monitor.verifier import CLASES_VICTIMAS_VALIDAS, TIPOS_EVENTO_VALIDOS


def exportar_docs() -> None:
    docs_dir = ROOT / "docs"
    if docs_dir.exists():
        shutil.rmtree(docs_dir)
    docs_dir.mkdir(parents=True, exist_ok=True)

    # Copiar HTML principal y recursos estáticos
    shutil.copy2(ROOT / "templates" / "index.html", docs_dir / "index.html")
    shutil.copytree(ROOT / "static", docs_dir / "static")

    # Exportar bundle JSON con base verificada
    init_db()
    incidentes = listar_incidentes()
    auditoria = obtener_historial_auditoria(limite=12)

    bundle = {
        "generado_en": datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds"),
        "incidentes": incidentes,
        "catalogos": {
            "departamentos": DEPARTAMENTOS_COLOMBIA,
            "tipos_evento": list(TIPOS_EVENTO_VALIDOS),
            "clases_victimas": list(CLASES_VICTIMAS_VALIDAS),
            "centros_poblados": CENTROS_REFERENCIA_MAPA,
        },
        "jurisdicciones": {
            "zonas": ZONAS_JURISDICCION_MAPA,
            "por_departamento": resumen_jurisdicciones_departamentos(),
        },
        "politica_fuentes": listar_politica_fuentes(),
        "estado": auditoria,
    }

    data_out = docs_dir / "data"
    data_out.mkdir(parents=True, exist_ok=True)
    with (data_out / "static_bundle.json").open("w", encoding="utf-8") as f:
        json.dump(bundle, f, ensure_ascii=False, separators=(",", ":"))

    print(f"Exportación GitHub Pages completada en {docs_dir} ({len(incidentes)} incidentes).")


if __name__ == "__main__":
    exportar_docs()
