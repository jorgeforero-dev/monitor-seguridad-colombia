"""Ciclo completo para GitHub Actions: carga el historial, consulta los RSS y exporta docs/.

1. Crea la base (registros documentales) y reimporta los eventos ingestados antes
   (data/incidentes_ingestados.json), porque el disco de Actions es efímero.
2. Ejecuta la ingesta RSS desde la lista blanca.
3. Guarda los eventos de origen RSS/manual en data/incidentes_ingestados.json.
4. Regenera docs/ (sitio estático para GitHub Pages).
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
for ruta in (ROOT, ROOT / "scripts"):
    if str(ruta) not in sys.path:
        sys.path.insert(0, str(ruta))

from actualizar_capas import actualizar_todo as actualizar_capas  # noqa: E402
from export_static import exportar_docs  # noqa: E402
from monitor.database import (  # noqa: E402
    init_db,
    listar_incidentes,
    listar_urls_procesadas,
    marcar_url_procesada,
    registrar_o_cruzar_incidente,
)
from monitor.geography import geocodificar_texto  # noqa: E402
from monitor.ingestor import ejecutar_ciclo_ingesta, es_nota_de_ataque  # noqa: E402
from monitor.verifier import normalizar_tipo_evento  # noqa: E402

ARCHIVO_HISTORIAL = ROOT / "data" / "incidentes_ingestados.json"
ARCHIVO_URLS = ROOT / "data" / "urls_procesadas.json"
LIMITE_HISTORIAL = 2000


def reimportar_historial() -> int:
    if not ARCHIVO_HISTORIAL.exists():
        return 0
    previos = json.loads(ARCHIVO_HISTORIAL.read_text(encoding="utf-8"))
    importados = 0
    for inc in previos:
        # Depuración con las reglas actuales: se descartan notas que no son ataques
        # (operativos, campañas) y se reclasifica el tipo de evento.
        if not es_nota_de_ataque(inc.get("titulo", ""), inc.get("descripcion_neutral", "")):
            continue
        inc = {**inc, "tipo_evento": normalizar_tipo_evento(f"{inc.get('titulo', '')}. {inc.get('descripcion_neutral', '')}")}
        if inc.get("municipio") == "Colombia":
            # Error antiguo: "Colombia" (Huila) se tomaba como lugar del hecho. Se vuelve a ubicar
            # con el titular; si no nombra un lugar concreto, el evento se descarta.
            geo = geocodificar_texto(inc.get("titulo", "")) or geocodificar_texto(
                f"{inc.get('titulo', '')}. {inc.get('descripcion_neutral', '')}"
            )
            if not geo:
                continue
            inc = {**inc, **geo}
        res = registrar_o_cruzar_incidente({**inc, "origen_registro": "importado_historial"})
        importados += 1 if res.get("aceptado") else 0
    return importados


def guardar_historial() -> int:
    propios = [i for i in listar_incidentes() if i.get("origen_registro") != "base_documental"]
    propios.sort(key=lambda i: i["fecha_hora"], reverse=True)
    propios = propios[:LIMITE_HISTORIAL]
    campos = (
        "codigo_evento", "titulo", "descripcion_neutral", "tipo_evento", "fecha_hora",
        "departamento", "municipio", "vereda_corregimiento", "latitud", "longitud",
        "victimas", "fuentes",
    )
    salida = [{c: i[c] for c in campos} for i in propios]
    ARCHIVO_HISTORIAL.parent.mkdir(parents=True, exist_ok=True)
    ARCHIVO_HISTORIAL.write_text(
        json.dumps(salida, ensure_ascii=False, indent=1) + "\n", encoding="utf-8"
    )
    return len(salida)


def reimportar_urls() -> int:
    if not ARCHIVO_URLS.exists():
        return 0
    urls = json.loads(ARCHIVO_URLS.read_text(encoding="utf-8"))
    for u in urls:
        marcar_url_procesada(u)
    return len(urls)


def guardar_urls() -> int:
    urls = listar_urls_procesadas(limite=5000)
    ARCHIVO_URLS.write_text(json.dumps(urls, ensure_ascii=False, indent=0) + "\n", encoding="utf-8")
    return len(urls)


def main() -> None:
    init_db()
    print(f"URLs ya procesadas: {reimportar_urls()}")
    print(f"Historial reimportado: {reimportar_historial()} eventos")
    resumen = ejecutar_ciclo_ingesta(modo="github_actions")
    print("Ingesta:", json.dumps(resumen, ensure_ascii=False))
    print(f"Historial guardado: {guardar_historial()} eventos; URLs guardadas: {guardar_urls()}")
    actualizar_capas()  # coca e incautaciones desde datos.gov.co (si falla, se conserva lo anterior)
    exportar_docs()


if __name__ == "__main__":
    main()
