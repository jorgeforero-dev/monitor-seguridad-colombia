"""Pruebas unitarias y de integración del Observatorio de Seguridad Colombia."""

from __future__ import annotations

import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

# Las pruebas no deben salir a internet: se desactiva la verificación en línea por defecto.
os.environ["MONITOR_VERIFY_URLS"] = "0"
os.environ.pop("MONITOR_API_KEY", None)

import config  # noqa: E402
from app import crear_app
from monitor.database import init_db, listar_incidentes, obtener_historial_auditoria, registrar_o_cruzar_incidente
from monitor.geography import calcular_centros_poblados_cercanos, geocodificar_texto
from monitor.ingestor import extraer_articulo, parsear_feed_xml, parsear_listado_html, procesar_fuente_html
from monitor.jurisdiction import obtener_responsabilidad_territorial
from monitor.sources import validar_fuente
from monitor.verifier import filtrar_y_evaluar_fuentes, neutralizar_texto, normalizar_tipo_evento


class MonitorSeguridadTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.tmp_dir.name) / "test_monitor.db"
        init_db(self.db_path)

    def tearDown(self) -> None:
        self.tmp_dir.cleanup()

    def test_validacion_fuentes_estricta(self) -> None:
        ok_oficial = validar_fuente("https://www.mindefensa.gov.co/comunicados/123")
        self.assertTrue(ok_oficial["es_confiable"])
        self.assertEqual(ok_oficial["categoria"], "oficial")

        ok_prensa = validar_fuente("https://www.eltiempo.com/justicia/nota-1")
        self.assertTrue(ok_prensa["es_confiable"])
        self.assertEqual(ok_prensa["categoria"], "prensa_tradicional")

        bad_social = validar_fuente("https://x.com/anonimo/status/999")
        self.assertFalse(bad_social["es_confiable"])
        self.assertIn("excluida", str(bad_social["motivo_rechazo"]).lower())

        bad_desconocida = validar_fuente("https://rumores-noticias-hoy.biz/nota")
        self.assertFalse(bad_desconocida["es_confiable"])

    def test_neutralizacion_y_taxonomia(self) -> None:
        limpio = neutralizar_texto("Brutal y sanguinario ataque contra estación en Cauca")
        self.assertNotIn("brutal", limpio.lower())
        self.assertNotIn("sanguinario", limpio.lower())
        self.assertEqual(normalizar_tipo_evento("Ataque con dron explosivo en Argelia"), "Ataque con dron explosivo")
        self.assertEqual(normalizar_tipo_evento("Emboscada con explosivos en carretera"), "Emboscada")

    def test_regla_cruce_fuentes_y_cero_tolerancia(self) -> None:
        # 1. Rechazo de reporte con solo fuente social no confiable
        res_bad = registrar_o_cruzar_incidente(
            {
                "titulo": "Rumor en redes",
                "departamento": "Cauca",
                "municipio": "Corinto",
                "latitud": 3.1731,
                "longitud": -76.2625,
                "fecha_hora": "2026-12-15T07:00:00-05:00",
                "fuentes": [{"url": "https://t.me/canal_rumores/10"}],
            },
            db_path=self.db_path,
        )
        self.assertFalse(res_bad["aceptado"])
        self.assertEqual(res_bad["accion"], "rechazado")

        aud = obtener_historial_auditoria(db_path=self.db_path)
        self.assertGreaterEqual(len(aud["rechazos_recientes"]), 1)

        # 2. Dos enlaces del mismo dominio NO confirman (sigue sin_confirmar)
        eval_mismo_dom = filtrar_y_evaluar_fuentes(
            [
                {"url": "https://www.eltiempo.com/justicia/nota-uno-sobre-el-hecho-111"},
                {"url": "https://www.eltiempo.com/colombia/nota-dos-sobre-el-hecho-222"},
            ]
        )
        self.assertEqual(eval_mismo_dom["estado_verificacion"], "sin_confirmar")

        # 3. Una fuente confiable crea como sin_confirmar; segunda fuente independiente cruza y confirma
        res_1 = registrar_o_cruzar_incidente(
            {
                "titulo": "Hostigamiento en Corinto",
                "tipo_evento": "Hostigamiento",
                "departamento": "Cauca",
                "municipio": "Corinto",
                "latitud": 3.1731,
                "longitud": -76.2625,
                "fecha_hora": "2026-12-15T07:30:00-05:00",
                "fuentes": [{"url": "https://www.bluradio.com/nacion/hostigamiento-en-corinto-cauca-1234"}],
            },
            db_path=self.db_path,
        )
        self.assertTrue(res_1["aceptado"])
        self.assertEqual(res_1["estado_verificacion"], "sin_confirmar")

        res_2 = registrar_o_cruzar_incidente(
            {
                "titulo": "Policía reporta hostigamiento en Corinto",
                "tipo_evento": "Hostigamiento",
                "departamento": "Cauca",
                "municipio": "Corinto",
                "latitud": 3.1740,
                "longitud": -76.2630,
                "fecha_hora": "2026-12-15T09:00:00-05:00",
                "fuentes": [{"url": "https://www.policia.gov.co/noticia/comunicado-hostigamiento-corinto-2026"}],
            },
            db_path=self.db_path,
        )
        self.assertTrue(res_2["aceptado"])
        self.assertEqual(res_2["accion"], "cruzado_actualizado")
        self.assertEqual(res_2["estado_verificacion"], "confirmado")

        # 4. Municipios distintos cercanos (<25 km) no deben fusionarse erróneamente
        incidentes_cauca = listar_incidentes({"departamento": "Cauca"}, db_path=self.db_path)
        municipios_cauca = {i["municipio"] for i in incidentes_cauca}
        self.assertIn("Morales", municipios_cauca)
        self.assertIn("Cajibío", municipios_cauca)

    def test_geografia_y_responsabilidad_territorial(self) -> None:
        from monitor.geography import CENTROS_POBLADOS, DEPARTAMENTOS_COLOMBIA
        from monitor.jurisdiction import resumen_jurisdicciones_departamentos

        self.assertEqual(len(DEPARTAMENTOS_COLOMBIA), 33)
        self.assertGreaterEqual(len(CENTROS_POBLADOS), 1122)
        self.assertEqual(len(resumen_jurisdicciones_departamentos()), 33)

        centros = calcular_centros_poblados_cercanos(2.3458, -77.1850, limite=3)
        self.assertEqual(len(centros), 3)
        self.assertEqual(centros[0]["nombre"], "El Plateado")
        self.assertLess(centros[0]["distancia_km"], 0.5)

        geo = geocodificar_texto("Hostigamiento en Tibú, Norte de Santander")
        self.assertIsNotNone(geo)
        self.assertEqual(geo["municipio"], "Tibú")

        jur = obtener_responsabilidad_territorial("Valle del Cauca", "Jamundí", "Robles")
        self.assertIn("Tercera Brigada", jur["brigada_militar"])
        self.assertIn("Estación de Policía Jamundí", jur["estacion_policia"])
        self.assertTrue(jur["traslape_competencias"])
        self.assertEqual(jur["nivel_traslape"], "Alto")

    def test_parsear_rss_seguro(self) -> None:
        rss = """<?xml version="1.0" encoding="UTF-8"?>
        <rss version="2.0">
          <channel>
            <item>
              <title>Hostigamiento contra estación en Toribío, Cauca deja 2 policías heridos</title>
              <link>https://www.eltiempo.com/justicia/toribio-1</link>
              <description>Reporte preliminar en Toribío.</description>
              <pubDate>Mon, 14 Dec 2026 10:00:00 -0500</pubDate>
            </item>
            <item>
              <title>Partido de fútbol en Bogotá</title>
              <link>https://www.eltiempo.com/deportes/1</link>
              <description>Evento deportivo.</description>
            </item>
          </channel>
        </rss>"""
        eventos = parsear_feed_xml(rss, {"nombre": "El Tiempo", "dominio": "eltiempo.com", "url": "https://www.eltiempo.com/rss/justicia.xml"})
        self.assertEqual(len(eventos), 1)
        self.assertEqual(eventos[0]["municipio"], "Toribío")
        self.assertEqual(eventos[0]["victimas"]["fuerza_publica"]["heridos"], 2)

    def test_api_flask_endpoints(self) -> None:
        app = crear_app(db_path=self.db_path, iniciar_scheduler=False)
        client = app.test_client()

        resp_home = client.get("/")
        self.assertEqual(resp_home.status_code, 200)
        self.assertIn("Observatorio Geográfico", resp_home.get_data(as_text=True))

        resp_inc = client.get("/api/incidentes?departamento=Cauca")
        self.assertEqual(resp_inc.status_code, 200)
        data = resp_inc.get_json()
        self.assertGreaterEqual(len(data["incidentes"]), 3)
        self.assertGreaterEqual(len(data["puntos_calor"]), 3)

        # Sin MONITOR_API_KEY y desde un cliente no local, la escritura queda bloqueada
        first_id = data["incidentes"][0]["id"]
        resp_det = client.get(f"/api/incidentes/{first_id}")
        self.assertEqual(resp_det.status_code, 200)
        det = resp_det.get_json()
        self.assertIn("responsabilidad_territorial", det)
        self.assertIn("centros_poblados_cercanos", det)

        # Prueba de rechazo vía API (cliente local de pruebas = 127.0.0.1)
        resp_rej = client.post(
            "/api/incidentes/ingestar",
            data=json.dumps(
                {
                    "departamento": "Arauca",
                    "municipio": "Fortul",
                    "latitud": 6.7917,
                    "longitud": -71.7758,
                    "fuentes": [{"url": "https://twitter.com/rumor/1"}],
                }
            ),
            content_type="application/json",
        )
        self.assertEqual(resp_rej.status_code, 422)
        self.assertFalse(resp_rej.get_json()["aceptado"])

    # ---------- Pruebas de las correcciones de integridad ----------

    def test_portadas_no_confirman(self) -> None:
        ev = filtrar_y_evaluar_fuentes(
            [{"url": "https://www.eltiempo.com/justicia"}, {"url": "https://www.bluradio.com/nacion"}]
        )
        self.assertEqual(ev["estado_verificacion"], "sin_confirmar")
        self.assertIn("genéricas", ev["etiqueta_verificacion"])
        self.assertEqual(ev["total_fuentes_confiables"], 0)

        mixto = filtrar_y_evaluar_fuentes(
            [
                {"url": "https://www.eltiempo.com/justicia"},
                {"url": "https://www.bluradio.com/nacion/hostigamiento-en-corinto-1234"},
            ]
        )
        self.assertEqual(mixto["estado_verificacion"], "sin_confirmar")

    def test_misma_casa_editorial_no_confirma(self) -> None:
        # Caracol Radio y W Radio son del mismo grupo; Ejército y Policía, del sector defensa.
        ev1 = filtrar_y_evaluar_fuentes(
            [
                {"url": "https://www.caracol.com.co/radio/2026/12/15/nota-uno-sobre-hecho-1.html"},
                {"url": "https://www.wradio.com.co/2026/12/15/nota-dos-sobre-hecho-2/"},
            ]
        )
        self.assertEqual(ev1["estado_verificacion"], "sin_confirmar")
        ev2 = filtrar_y_evaluar_fuentes(
            [
                {"url": "https://www.ejercito.mil.co/comunicado-hecho-2026-1"},
                {"url": "https://www.policia.gov.co/noticia/comunicado-hecho-2026-2"},
            ]
        )
        self.assertEqual(ev2["estado_verificacion"], "sin_confirmar")
        ev3 = filtrar_y_evaluar_fuentes(
            [
                {"url": "https://www.ejercito.mil.co/comunicado-hecho-2026-1"},
                {"url": "https://www.eltiempo.com/justicia/nota-sobre-el-hecho-333"},
            ]
        )
        self.assertEqual(ev3["estado_verificacion"], "confirmado")

    def test_no_fusiona_hechos_distintos_en_mismo_municipio(self) -> None:
        base = {
            "departamento": "Cauca",
            "municipio": "Corinto",
            "latitud": 3.1731,
            "longitud": -76.2625,
            "fecha_hora": "2026-12-15T07:30:00-05:00",
        }
        a = registrar_o_cruzar_incidente(
            {**base, "titulo": "Hostigamiento en Corinto", "tipo_evento": "Hostigamiento",
             "fuentes": [{"url": "https://www.bluradio.com/nacion/hostigamiento-corinto-1234"}]},
            db_path=self.db_path,
        )
        b = registrar_o_cruzar_incidente(
            {**base, "titulo": "Ataque con dron en Corinto", "tipo_evento": "Ataque con dron explosivo",
             "fuentes": [{"url": "https://www.elespectador.com/judicial/dron-corinto-nota-5678"}]},
            db_path=self.db_path,
        )
        self.assertEqual(a["accion"], "creado")
        self.assertEqual(b["accion"], "creado")
        self.assertNotEqual(a["incidente_id"], b["incidente_id"])

    def test_palabras_clave_por_palabra_completa(self) -> None:
        rss = """<rss version="2.0"><channel><item>
          <title>Alcalde de Gaona inaugura parque en Tibú, Norte de Santander</title>
          <link>https://www.eltiempo.com/colombia/alcalde-inaugura-parque-tibu-123</link>
          <description>Obra comunitaria.</description></item></channel></rss>"""
        eventos = parsear_feed_xml(
            rss, {"nombre": "El Tiempo", "dominio": "eltiempo.com", "url": "https://www.eltiempo.com/rss/colombia.xml"}
        )
        self.assertEqual(eventos, [])

    def test_verificacion_en_linea(self) -> None:
        payload = {
            "titulo": "Hostigamiento en Corinto",
            "tipo_evento": "Hostigamiento",
            "departamento": "Cauca",
            "municipio": "Corinto",
            "latitud": 3.1731,
            "longitud": -76.2625,
            "origen_registro": "reporte_manual_verificado",
            "fuentes": [
                {"url": "https://www.eltiempo.com/justicia/falsa-nota-corinto-9999"},
                {"url": "https://www.semana.com/nacion/otra-falsa-nota-corinto-8888"},
            ],
        }
        with mock.patch.object(config, "VERIFICAR_URLS_EN_LINEA", True), mock.patch(
            "monitor.database.comprobar_url",
            return_value={"ok": False, "motivo": "El enlace respondió HTTP 404", "url_final": ""},
        ):
            res = registrar_o_cruzar_incidente(payload, db_path=self.db_path)
        self.assertFalse(res["aceptado"])
        self.assertEqual(len(res["fuentes_rechazadas"]), 2)

        with mock.patch.object(config, "VERIFICAR_URLS_EN_LINEA", True), mock.patch(
            "monitor.database.comprobar_url",
            return_value={"ok": True, "motivo": "", "url_final": "x"},
        ):
            res_ok = registrar_o_cruzar_incidente(payload, db_path=self.db_path)
        self.assertTrue(res_ok["aceptado"])
        self.assertEqual(res_ok["estado_verificacion"], "confirmado")

    def test_comprobar_url_valida_menciones_y_redirecciones(self) -> None:
        from monitor.online_check import comprobar_url

        class RespFalsa:
            def __init__(self, status, url, cuerpo):
                self.status_code, self.url, self.encoding = status, url, "utf-8"
                self._cuerpo = cuerpo
            def __enter__(self): return self
            def __exit__(self, *a): return False
            def iter_content(self, chunk_size): yield self._cuerpo

        with mock.patch("monitor.online_check.requests.get",
                        return_value=RespFalsa(200, "https://www.eltiempo.com/x-1-2", "Ataque en CORINTO, Cauca".encode())):
            self.assertTrue(comprobar_url("https://www.eltiempo.com/x-1-2", "Corinto")["ok"])
        with mock.patch("monitor.online_check.requests.get",
                        return_value=RespFalsa(200, "https://www.eltiempo.com/x-1-2", b"Partido de futbol")):
            self.assertFalse(comprobar_url("https://www.eltiempo.com/x-1-2", "Corinto")["ok"])
        with mock.patch("monitor.online_check.requests.get",
                        return_value=RespFalsa(200, "https://sitio-malicioso.biz/corinto", b"Corinto")):
            self.assertFalse(comprobar_url("https://www.eltiempo.com/x-1-2", "Corinto")["ok"])
        with mock.patch("monitor.online_check.requests.get",
                        return_value=RespFalsa(404, "https://www.eltiempo.com/x-1-2", b"")):
            self.assertFalse(comprobar_url("https://www.eltiempo.com/x-1-2", "Corinto")["ok"])

    def test_endpoints_de_escritura_protegidos(self) -> None:
        app = crear_app(db_path=self.db_path, iniciar_scheduler=False)
        cuerpo = json.dumps({
            "departamento": "Cauca", "municipio": "Corinto", "latitud": 3.17, "longitud": -76.26,
            "fuentes": [{"url": "https://www.eltiempo.com/justicia/nota-corinto-hecho-1"}],
        })
        # Cliente remoto sin API key configurada -> 403
        c = app.test_client()
        r = c.post("/api/incidentes/ingestar", data=cuerpo, content_type="application/json",
                   environ_overrides={"REMOTE_ADDR": "203.0.113.9"})
        self.assertEqual(r.status_code, 403)
        r = c.post("/api/actualizar", environ_overrides={"REMOTE_ADDR": "203.0.113.9"})
        self.assertEqual(r.status_code, 403)

        # Con API key: sin cabecera 401, con cabecera correcta se procesa
        with mock.patch.object(config, "API_KEY", "clave-secreta"):
            r = c.post("/api/incidentes/ingestar", data=cuerpo, content_type="application/json",
                       environ_overrides={"REMOTE_ADDR": "203.0.113.9"})
            self.assertEqual(r.status_code, 401)
            r = c.post("/api/incidentes/ingestar", data=cuerpo, content_type="application/json",
                       headers={"X-API-Key": "mala"}, environ_overrides={"REMOTE_ADDR": "203.0.113.9"})
            self.assertEqual(r.status_code, 401)
            r = c.post("/api/incidentes/ingestar", data=cuerpo, content_type="application/json",
                       headers={"X-API-Key": "clave-secreta"}, environ_overrides={"REMOTE_ADDR": "203.0.113.9"})
            self.assertEqual(r.status_code, 201)

        # Detrás de proxy (X-Forwarded-For) nunca se considera local
        r = c.post("/api/actualizar", headers={"X-Forwarded-For": "1.2.3.4"})
        self.assertEqual(r.status_code, 403)

    def test_validacion_de_entrada_y_limite_de_tasa(self) -> None:
        app = crear_app(db_path=self.db_path, iniciar_scheduler=False)
        c = app.test_client()
        base = {"departamento": "Cauca", "municipio": "Corinto", "latitud": 3.17, "longitud": -76.26,
                "fuentes": [{"url": "https://www.eltiempo.com/justicia/nota-corinto-hecho-1"}]}
        r = c.post("/api/incidentes/ingestar", json={**base, "latitud": "abc"})
        self.assertEqual(r.status_code, 400)
        r = c.post("/api/incidentes/ingestar", json={**base, "latitud": 50.0})
        self.assertEqual(r.status_code, 400)
        r = c.post("/api/incidentes/ingestar", json={**base, "fuentes": [{"url": "u"}] * 6})
        self.assertEqual(r.status_code, 400)
        r = c.post("/api/incidentes/ingestar", data="[1,2]", content_type="application/json")
        self.assertEqual(r.status_code, 400)

        with mock.patch.object(config, "WRITE_RATE_LIMIT_PER_MIN", 2):
            app2 = crear_app(db_path=self.db_path, iniciar_scheduler=False)
            c2 = app2.test_client()
            codigos = [c2.post("/api/incidentes/ingestar", json={**base, "latitud": "x"}).status_code for _ in range(3)]
        self.assertEqual(codigos, [400, 400, 429])

    def test_semillas_sin_enlace_directo_no_figuran_confirmadas(self) -> None:
        incidentes = listar_incidentes(db_path=self.db_path)
        for inc in incidentes:
            especificas = [f for f in inc["fuentes"] if f.get("enlace_especifico")]
            if inc["estado_verificacion"] == "confirmado":
                self.assertGreaterEqual(len(especificas), 2, inc["codigo_evento"])

    def test_codigo_evento_no_colisiona(self) -> None:
        base = {"departamento": "Cauca", "municipio": "Morales", "latitud": 2.75, "longitud": -76.63,
                "tipo_evento": "Emboscada", "fecha_hora": "2026-11-01T08:00:00-05:00",
                "codigo_evento": "COL-2026-001",
                "fuentes": [{"url": "https://www.bluradio.com/nacion/emboscada-en-morales-777"}]}
        res = registrar_o_cruzar_incidente(base, db_path=self.db_path)
        self.assertTrue(res["aceptado"])
        self.assertNotEqual(res.get("codigo_evento"), "COL-2026-001")


    # ---------- Lectura de listados HTML oficiales ----------

    FUENTE_EJERCITO = {
        "nombre": "Ejército Nacional - Sala de Prensa",
        "dominio": "ejercito.mil.co",
        "url": "https://www.ejercito.mil.co/sala-de-prensa",
        "tipo": "html",
    }
    LISTADO = """<html><body>
      <a href="/sala-de-prensa">Sala de prensa del Ejército Nacional</a>
      <a href="/noticias/hostigamiento-contra-tropas-en-tibu-norte-de-santander-4821">Hostigamiento contra tropas en Tibú, Norte de Santander</a>
      <a href="/noticias/hostigamiento-contra-tropas-en-tibu-norte-de-santander-4821">Hostigamiento contra tropas en Tibú, Norte de Santander</a>
      <a href="https://sitio-externo.com/noticia-falsa-sobre-ataque-en-tibu-123">Ataque en Tibú según sitio externo no autorizado</a>
      <a href="/noticias/ceremonia-de-ascenso-de-oficiales-9000">Ceremonia de ascenso de oficiales</a>
      <a href="/contacto">Contacto</a>
    </body></html>"""
    ARTICULO = """<html><head><title>Hostigamiento Tibú</title>
      <meta property="og:title" content="Hostigamiento contra tropas en Tibú, Norte de Santander">
      <meta property="og:description" content="Tropas del Ejército fueron hostigadas en zona rural de Tibú; 2 soldados heridos.">
      <meta property="article:published_time" content="%s"></head><body></body></html>"""

    def test_listado_html_solo_notas_concretas_del_dominio(self) -> None:
        notas = parsear_listado_html(self.LISTADO, self.FUENTE_EJERCITO)
        urls = [n["url"] for n in notas]
        self.assertIn("https://www.ejercito.mil.co/noticias/hostigamiento-contra-tropas-en-tibu-norte-de-santander-4821", urls)
        self.assertEqual(len([u for u in urls if "hostigamiento" in u]), 1)  # sin duplicados
        self.assertFalse(any("sitio-externo" in u for u in urls))
        self.assertFalse(any(u.endswith("/contacto") or u.endswith("/sala-de-prensa") for u in urls))

    def test_extraer_articulo_exige_fecha_real(self) -> None:
        con_fecha = extraer_articulo(self.ARTICULO % "2026-12-15T06:00:00-05:00")
        self.assertTrue(con_fecha["fecha_iso"].startswith("2026-12-15"))
        self.assertIn("Tibú", con_fecha["titulo"])
        sin_fecha = extraer_articulo(self.ARTICULO.replace('<meta property="article:published_time" content="%s">', ""))
        self.assertEqual(sin_fecha["fecha_iso"], "")

    def test_procesar_fuente_html_crea_eventos_una_sola_vez(self) -> None:
        from datetime import datetime, timezone
        hoy = datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")
        paginas = {
            "https://www.ejercito.mil.co/sala-de-prensa": self.LISTADO,
            "https://www.ejercito.mil.co/noticias/hostigamiento-contra-tropas-en-tibu-norte-de-santander-4821": self.ARTICULO % hoy,
            "https://www.ejercito.mil.co/noticias/ceremonia-de-ascenso-de-oficiales-9000": "<html><title>Ceremonia</title></html>",
        }
        with mock.patch("monitor.ingestor._descargar", side_effect=lambda u, h, **k: paginas[u]):
            ev1 = procesar_fuente_html(self.FUENTE_EJERCITO, {}, db_path=self.db_path)
            ev2 = procesar_fuente_html(self.FUENTE_EJERCITO, {}, db_path=self.db_path)
        self.assertEqual(len(ev1), 1)
        self.assertEqual(ev1[0]["municipio"], "Tibú")
        self.assertEqual(ev1[0]["victimas"]["fuerza_publica"]["heridos"], 2)
        self.assertEqual(ev2, [])  # las URLs ya procesadas no se vuelven a abrir

        res = registrar_o_cruzar_incidente(ev1[0], db_path=self.db_path)
        self.assertTrue(res["aceptado"])
        self.assertEqual(res["estado_verificacion"], "sin_confirmar")  # un comunicado oficial solo no confirma

    def test_nota_vieja_o_sin_fecha_no_se_registra(self) -> None:
        paginas = {
            "https://www.ejercito.mil.co/sala-de-prensa": self.LISTADO,
            "https://www.ejercito.mil.co/noticias/hostigamiento-contra-tropas-en-tibu-norte-de-santander-4821": self.ARTICULO % "2025-01-10T06:00:00-05:00",
            "https://www.ejercito.mil.co/noticias/ceremonia-de-ascenso-de-oficiales-9000": "<html></html>",
        }
        with mock.patch("monitor.ingestor._descargar", side_effect=lambda u, h, **k: paginas[u]):
            self.assertEqual(procesar_fuente_html(self.FUENTE_EJERCITO, {}, db_path=self.db_path), [])

    def test_fuentes_html_oficiales_en_lista_blanca(self) -> None:
        from monitor.sources import FUENTES_HTML_OFICIALES
        dominios = {f["dominio"] for f in FUENTES_HTML_OFICIALES}
        self.assertTrue({"ejercito.mil.co", "cgfm.mil.co", "fac.mil.co", "armada.mil.co", "policia.gov.co"} <= dominios)
        for f in FUENTES_HTML_OFICIALES:
            self.assertTrue(validar_fuente(f["url"])["es_confiable"], f["url"])


    def test_fuente_js_usa_navegador_y_falla_claro_sin_playwright(self) -> None:
        from datetime import datetime, timezone
        fuente = {"nombre": "Ministerio de Defensa - Portada", "dominio": "mindefensa.gov.co",
                  "url": "https://www.mindefensa.gov.co/", "tipo": "html", "render": "js"}
        hoy = datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")
        listado = '<a href="/noticias/hostigamiento-contra-policia-en-tibu-norte-de-santander-77">Hostigamiento contra policía en Tibú, Norte de Santander</a>'
        art = self.ARTICULO % hoy
        paginas = {"https://www.mindefensa.gov.co/": listado,
                   "https://www.mindefensa.gov.co/noticias/hostigamiento-contra-policia-en-tibu-norte-de-santander-77": art}
        with mock.patch("monitor.ingestor.descargar_renderizado", side_effect=lambda u, h: paginas[u]):
            ev = procesar_fuente_html(fuente, {}, db_path=self.db_path)
        self.assertEqual(len(ev), 1)

        from monitor import render_js
        with mock.patch.object(render_js, "disponible", return_value=False):
            with self.assertRaises(RuntimeError):
                render_js.descargar_renderizado("https://www.mindefensa.gov.co/", {})

    def test_reintento_con_navegador_si_el_listado_llega_vacio(self) -> None:
        from datetime import datetime, timezone
        hoy = datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")
        paginas_js = {
            "https://www.ejercito.mil.co/sala-de-prensa": self.LISTADO,
            "https://www.ejercito.mil.co/noticias/hostigamiento-contra-tropas-en-tibu-norte-de-santander-4821": self.ARTICULO % hoy,
            "https://www.ejercito.mil.co/noticias/ceremonia-de-ascenso-de-oficiales-9000": "<html></html>",
        }
        with mock.patch("monitor.ingestor._descargar", return_value="<html><body>vacío</body></html>"), \
             mock.patch("monitor.ingestor.render_js_disponible", return_value=True), \
             mock.patch("monitor.ingestor.descargar_renderizado", side_effect=lambda u, h: paginas_js[u]):
            ev = procesar_fuente_html(self.FUENTE_EJERCITO, {}, db_path=self.db_path)
        self.assertEqual(len(ev), 1)



class GeocodificacionYFechasTests(unittest.TestCase):
    def test_gana_el_lugar_del_titular_y_no_colombia(self):
        from monitor.geography import geocodificar_texto
        g = geocodificar_texto("Atentado en Inzá, Cauca, y escalada terrorista en Colombia")
        self.assertEqual(g["municipio"], "Inza")

    def test_fecha_iso_y_rfc822(self):
        from monitor.ingestor import _parsear_fecha_rss
        self.assertTrue(_parsear_fecha_rss("2026-12-14T08:30:00Z").startswith("2026-12-14"))
        self.assertTrue(_parsear_fecha_rss("Mon, 14 Dec 2026 08:30:00 +0000").startswith("2026-12-14"))


class GoogleNoticiasTests(unittest.TestCase):
    RSS = """<?xml version="1.0"?><rss version="2.0"><channel>
<item><title>Atentado en Inzá, Cauca, deja heridos - El Colombiano</title>
<link>https://news.google.com/rss/articles/CBMiXXX?oc=5</link>
<pubDate>Tue, 15 Dec 2026 14:24:48 GMT</pubDate>
<source url="https://www.elcolombiano.com">El Colombiano</source></item>
<item><title>Receta de buñuelos para diciembre - Blog Cocina</title>
<link>https://news.google.com/rss/articles/CBMiYYY?oc=5</link>
<pubDate>Tue, 15 Dec 2026 14:00:00 GMT</pubDate>
<source url="https://blogcocina.example">Blog Cocina</source></item>
</channel></rss>"""

    def _correr(self, resolver):
        import tempfile
        from pathlib import Path
        from unittest import mock
        from monitor import ingestor, google_news
        class R:
            text = self.RSS
            def raise_for_status(self): pass
        with tempfile.TemporaryDirectory() as d:
            db = Path(d) / "t.db"
            from monitor.database import init_db
            init_db(db)
            with mock.patch.object(ingestor.requests, "get", return_value=R()), \
                 mock.patch.object(google_news, "disponible", return_value=True), \
                 mock.patch.object(google_news, "resolver_enlace", side_effect=resolver):
                return ingestor.procesar_google_news("atentado Cauca", {}, db_path=db)

    def test_enlace_resuelto_es_especifico(self):
        ev = self._correr(lambda u: "https://www.elcolombiano.com/colombia/atentado-en-inza-cauca-deja-heridos-AB123")
        self.assertEqual(len(ev), 1)
        self.assertEqual(ev[0]["municipio"], "Inza")
        self.assertIn("atentado-en-inza", ev[0]["fuentes"][0]["url"])

    def test_sin_resolver_queda_con_enlace_generico(self):
        from monitor.sources import es_enlace_especifico
        ev = self._correr(lambda u: None)
        self.assertEqual(len(ev), 1)
        self.assertFalse(es_enlace_especifico(ev[0]["fuentes"][0]["url"]))

    def test_medio_fuera_de_lista_blanca_se_descarta(self):
        ev = self._correr(lambda u: None)
        self.assertTrue(all("blogcocina" not in e["fuentes"][0]["url"] for e in ev))

    def test_limpiar_titulo(self):
        from monitor.google_news import limpiar_titulo
        self.assertEqual(limpiar_titulo("Atentado en Inzá - El Colombiano - El Colombiano", "El Colombiano"), "Atentado en Inzá")


class FiltroDeAtaquesTests(unittest.TestCase):
    def test_no_es_ataque(self):
        from monitor.ingestor import es_nota_de_ataque
        self.assertFalse(es_nota_de_ataque("Ejército Nacional invita a denunciar hechos sospechosos para prevenir actos terroristas"))
        self.assertFalse(es_nota_de_ataque("Autoridades intervienen 14 unidades de producción minera ilegales | Ejército Nacional"))
        self.assertFalse(es_nota_de_ataque("Ejército neutraliza dispositivo explosivo y previene afectación"))

    def test_si_es_ataque(self):
        from monitor.ingestor import es_nota_de_ataque
        self.assertTrue(es_nota_de_ataque("Atentado en Inzá, Cauca, deja más de 40 heridos"))
        self.assertTrue(es_nota_de_ataque("Ataque con dron deja dos soldados heridos en Argelia"))

    def test_mineria_no_es_mina_antipersonal(self):
        from monitor.verifier import normalizar_tipo_evento
        self.assertNotEqual(normalizar_tipo_evento("producción minera ilegal intervenida"), "Ataque con explosivos")

if __name__ == "__main__":
    unittest.main()


class CapasDatosAbiertosTests(unittest.TestCase):
    def test_procesar_coca_detecta_ultimo_anio(self):
        from scripts.actualizar_capas import procesar_coca
        filas = [
            {"codmpio": "52835", "_2020": "8832.9", "_2022": "20719.9", "_2024": "31300.4", "_2025": "0"},
            {"codmpio": "5001", "_2020": "0", "_2022": "0", "_2024": "0"},
        ]
        r = procesar_coca(filas)
        self.assertEqual(r["anios"], [2020, 2022, 2024])
        self.assertEqual(r["mpios"], {"52835": [8833, 20720, 31300]})

    def test_procesar_incautaciones_separa_exterior(self):
        from scripts.actualizar_capas import procesar_incautaciones
        filas = [
            {"cod_muni": "52835", "municipio": "TUMACO", "kg": "61280.4"},
            {"cod_muni": "05001", "municipio": "MEDELLIN", "kg": "1.2"},
            {"cod_muni": "2180101", "municipio": "ECUADOR", "kg": "197500"},
            {"cod_muni": "1111", "municipio": "AGUAS INTERNACIONALES", "kg": "63621"},
        ]
        r = procesar_incautaciones(filas, "2026-10-31T00:00:00.000")
        self.assertEqual(r["periodo"], "2025-01-01 a 2026-10-31")
        self.assertEqual(r["mpios"], {"52835": 61280})
        self.assertEqual(r["total_exterior_kg"], 261121)
        self.assertEqual(r["exterior"][0], ["ECUADOR", 197500])


class CapaOficialTests(unittest.TestCase):
    def test_ventana_12_meses(self):
        from scripts.actualizar_capas import ventana_12_meses
        self.assertEqual(ventana_12_meses("2026-10-31T00:00:00.000"), ("2025-11-01", "2026-10-31"))
        self.assertEqual(ventana_12_meses("2026-12-15T00:00:00.000"), ("2026-01-01", "2026-12-15"))

    def test_procesar_oficial_une_terrorismo_y_fuerza_publica(self):
        from scripts.actualizar_capas import procesar_oficial
        terror = [{"cod_muni": "54810", "c": "67"}, {"cod_muni": "19001", "c": "32"}]
        fp = [
            {"cod_muni": "54810", "accion": "ASESINADO", "c": "4"},
            {"cod_muni": "54810", "accion": "HERIDO", "c": "22"},
            {"cod_muni": "27660", "accion": "HERIDO", "c": "36"},
        ]
        r = procesar_oficial(terror, fp, "2025-11-01", "2026-10-31")
        self.assertEqual(r["mpios"]["54810"], [67, 4, 22])
        self.assertEqual(r["mpios"]["27660"], [0, 0, 36])
        self.assertEqual((r["total_terrorismo"], r["total_asesinados"], r["total_heridos"]), (99, 4, 58))
