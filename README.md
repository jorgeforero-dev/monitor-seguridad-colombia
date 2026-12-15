# Observatorio Geográfico de Seguridad Territorial — Colombia

Mapa interactivo de eventos violentos en Colombia que **cruza los hechos que reporta la prensa con datos abiertos oficiales** (cultivos de coca, incautaciones de cocaína, terrorismo y bajas de la Fuerza Pública), con verificación entre fuentes y las 1.122 municipalidades DANE.

**Ver en vivo:** https://jorgeforero-dev.github.io/monitor-seguridad-colombia/ (se actualiza cada 2 horas; funciona en celular).

<p align="center">
  <img src="assets/captura-escritorio.jpg" alt="Vista de escritorio: eventos sobre la capa de coca e incautaciones" width="92%"><br>
  <sub>Eventos de prensa (puntos) sobre cultivos de coca por municipio (verde) e incautaciones de cocaína (círculos punteados).</sub>
</p>

<table>
  <tr>
    <td width="52%"><img src="assets/captura-detalle-evento.jpg" alt="Ficha de un evento con su estado de verificación"><br><sub>Ficha de un evento, con su estado de verificación y las fuentes.</sub></td>
    <td width="48%" align="center"><img src="assets/captura-celular.jpg" alt="Vista en celular" width="250"><br><sub>Diseñado para usarse sobre todo en el celular.</sub></td>
  </tr>
</table>

## Qué muestra

| Capa | Qué es | Fuente | Se actualiza |
|---|---|---|---|
| **Eventos** | Ataques, atentados, hostigamientos, combates, etc., ubicados por municipio, con estado *Confirmado* / *Sin confirmar* | Prensa (lista blanca de medios), comunicados oficiales y titulares de Google Noticias | cada 2 h |
| **Cultivos de coca** | Hectáreas por municipio (mapa de colores) | MinJusticia / UNODC-SIMCI, datos.gov.co | cuando se publica el censo anual |
| **Incautaciones de cocaína** | Kilos incautados por municipio, y totales en el exterior o aguas internacionales | Ministerio de Defensa, datos.gov.co | mensual |
| **Terrorismo y bajas de la Fuerza Pública** | Casos oficiales y asesinados/heridos en servicio, últimos 12 meses | Ministerio de Defensa, datos.gov.co | mensual |

Las capas oficiales se descargan solas en cada ejecución de la Action (`scripts/actualizar_capas.py`). Si la descarga falla, se conserva la versión anterior.

## Qué NO es (léase antes de citar)

- **No es una base completa de la violencia.** Los eventos salen de lo que publica la prensa, que cubre más unas regiones que otras. El dato oficial de terrorismo promedia más de cien casos al mes; el mapa recoge una fracción.
- **No atribuye responsables.** Los titulares casi nunca dicen qué grupo actuó; el mapa no lo infiere.
- **Los cruces son descriptivos, no causales.** Que los ataques coincidan con zonas de coca no prueba que se deban al narcotráfico.
- **Un decomiso muestra dónde se interceptó la droga**, no dónde se produjo ni qué ruta siguió.
- **Los datos oficiales tienen rezago** de semanas y se corrigen después; cite siempre la fecha de consulta.
- **No es tiempo real** y no reemplaza a las autoridades. No lo use para decisiones operativas ni de seguridad personal.

## Datos y atribución

- Coca: MinJusticia / UNODC-SIMCI, conjunto *Detección de Cultivos de Coca (hectáreas)* (`acs4-3wgp`).
- Incautaciones: Ministerio de Defensa Nacional, *Incautaciones de cocaína* (`26zg-9p9r`).
- Terrorismo y Fuerza Pública: Ministerio de Defensa Nacional, *Terrorismo* (`yi5j-5fe9`) y *Afectación de miembros de la Fuerza Pública* (`8rpn-wpty`).
- Todos en [datos.gov.co](https://www.datos.gov.co/). Algunos conjuntos se publican bajo CC BY-SA 4.0: si reutiliza estos datos, cite la fuente original y revise la licencia de cada conjunto.
- Noticias: solo se guardan el titular, el medio, la fecha y el **enlace a la nota original**; el contenido pertenece a cada medio.
- Mapa base: © OpenStreetMap / Carto / Esri / OpenTopoMap. Leaflet (BSD-2) se incluye en `static/vendor/`.

No hay datos personales, claves ni información reservada en este repositorio: todo proviene de fuentes públicas.

## Cómo se verifica un evento

| Estado | Condición |
|---|---|
| **Confirmado** | ≥ 2 fuentes independientes de la lista blanca, cada una con **enlace directo a la nota** |
| **Sin confirmar** | 1 sola fuente, o solo enlaces a portadas/secciones (no prueban nada) |
| **Rechazado** | Ninguna fuente de la lista blanca |

- **Independencia:** se cuenta una vez por casa editorial o institución (p. ej. Ejército y Policía = sector defensa; Caracol Radio y W Radio = un grupo; Blu Radio, Noticias Caracol y El Espectador = otro). El mapeo está en `GRUPOS_EDITORIALES` (`monitor/sources.py`) y es aproximado: ajústelo si cambia la propiedad de los medios.
- **Verificación en línea:** los reportes enviados por API o formulario se comprueban abriendo cada enlace: debe responder, seguir en la lista blanca tras redirecciones y **mencionar el municipio**. Se desactiva con `MONITOR_VERIFY_URLS=0` (pruebas).
- **Fusión de eventos:** dos reportes son el mismo hecho solo si coinciden tipo de evento, municipio/cercanía (≤ 25 km) y ventana de 24 h.
- **Fuentes que se leen:** 7 feeds RSS de prensa y, como las Fuerzas Militares y la Policía no publican RSS, sus secciones de noticias/comunicados en HTML (Ejército, CGFM, FAC, Armada, Policía). De cada listado se abren solo las notas nuevas (≤ 25 por ciclo) con fecha de publicación verificable y de los últimos 7 días. Mindefensa y cualquier listado que llegue vacío se leen con un navegador sin interfaz (Playwright); es opcional en local (`pip install -r requirements-js.txt && playwright install chromium`) y la Action lo instala sola. Un hecho que solo viene de un comunicado oficial queda *Sin confirmar* hasta que otra casa editorial distinta lo publique.
- **Frecuencia:** cada 120 minutos (variable `MONITOR_UPDATE_INTERVAL_MINUTES`; en Pages, la Action corre cada 2 h). No es tiempo real.
- **Registros documentales iniciales (`monitor/seed_data.py`):** hoy citan portadas de medios, no notas concretas, por lo que aparecen como *Sin confirmar*. Para que pasen a *Confirmado* hay que reemplazar cada `url` por el enlace directo a la nota.

## Ejecución local

```bash
pip install -r requirements.txt
python app.py
```

Abra `http://127.0.0.1:5050`. En local, los botones de escritura (actualizar fuentes, reportar hecho) funcionan sin clave porque solo se aceptan desde `127.0.0.1`.

## Seguridad de la API

- `GET /api/*`: público.
- `POST /api/incidentes/ingestar` y `POST /api/actualizar`: requieren cabecera `X-API-Key` igual a la variable `MONITOR_API_KEY`. Si no está definida, solo se aceptan desde la propia máquina. Límite de `MONITOR_WRITE_RATE_LIMIT` peticiones por minuto por IP (10 por defecto), cuerpo máximo de 64 KB y coordenadas validadas dentro de Colombia.

## Publicación en GitHub Pages (recomendado, gratis)

1. Suba el repositorio a GitHub (público para Pages gratuito).
2. **Settings → Pages → Build and deployment → Source: GitHub Actions**.
3. La Action `.github/workflows/actualizar-y-publicar.yml` corre cada 2 horas y en cada push a `main`: ejecuta las pruebas, consulta los RSS de la lista blanca, guarda los eventos nuevos en `data/incidentes_ingestados.json` (así no se pierden) y publica el sitio estático. También puede lanzarla a mano desde la pestaña **Actions**.

La carpeta `docs/` ya no se versiona: se genera en cada ejecución (`python scripts/export_static.py`).

## Despliegue con servidor (opcional)

`render.yaml` / `Procfile` despliegan la API Flask con actualización periódica. Limitaciones del plan gratuito de Render: el servicio duerme por inactividad y su disco es efímero (la base SQLite se reinicia en cada despliegue). Para uso continuo, prefiera Pages + Action.

## Pruebas

```bash
python -m unittest discover -s tests -v
```

## Licencia

MIT (ver `LICENSE`). Los datos provienen de fuentes de terceros citadas en cada registro.
