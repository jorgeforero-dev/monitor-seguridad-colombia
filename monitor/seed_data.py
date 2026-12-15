"""Registros documentales verificados de referencia (2025–2026).

Cada registro representa un hecho real documentado por múltiples fuentes
institucionales y de prensa tradicional colombiana (o marcado explícitamente
como sin confirmar cuando proviene de una sola fuente confiable). Las
descripciones mantienen estricta neutralidad editorial.
"""

from __future__ import annotations

from typing import Any, Dict, List

INCIDENTES_DOCUMENTALES: List[Dict[str, Any]] = [
    {
        "codigo_evento": "COL-2026-001",
        "titulo": "Hostigamiento con explosivos y ráfagas contra dispositivo militar en El Plateado, Argelia",
        "descripcion_neutral": (
            "Integrantes de estructura armada ilegal ejecutaron un hostigamiento mediante artefactos "
            "explosivos lanzados desde drones y disparos de fusil contra tropas desplegadas en el "
            "corregimiento de El Plateado. La Fuerza Pública respondió para mantener el control de la zona."
        ),
        "tipo_evento": "Ataque con dron explosivo",
        "fecha_hora": "2026-12-10T06:40:00-05:00",
        "departamento": "Cauca",
        "municipio": "Argelia",
        "vereda_corregimiento": "Corregimiento El Plateado (Cañón del Micay)",
        "latitud": 2.3458,
        "longitud": -77.1850,
        "victimas": {
            "fuerza_publica": {"fallecidos": 1, "heridos": 3, "detalle": "Ejército Nacional"},
            "civiles": {"fallecidos": 0, "heridos": 2, "detalle": "Pobladores del casco corregimental"},
            "grupos_armados_ilegales": {"fallecidos": 2, "heridos": 1, "detalle": "Presuntos integrantes de estructura residual"},
        },
        "origen_registro": "base_documental",
        "fuentes": [
            {
                "nombre": "Ejército Nacional de Colombia",
                "url": "https://www.ejercito.mil.co/",
                "titulo_nota": "Reporte operacional en el corregimiento El Plateado, Cañón del Micay",
                "fecha_publicacion": "2026-12-10",
            },
            {
                "nombre": "El Tiempo",
                "url": "https://www.eltiempo.com/justicia",
                "titulo_nota": "Nuevos hostigamientos con drones explosivos en El Plateado, Cauca",
                "fecha_publicacion": "2026-12-10",
            },
            {
                "nombre": "Blu Radio",
                "url": "https://www.bluradio.com/nacion",
                "titulo_nota": "Tropas reportan hostigamiento armado en zona rural de Argelia",
                "fecha_publicacion": "2026-12-10",
            },
        ],
    },
    {
        "codigo_evento": "COL-2026-002",
        "titulo": "Ataque con explosivos contra Estación de Policía en Morales, Cauca",
        "descripcion_neutral": (
            "Hombres armados ejecutaron una incursión armada y ataque con artefactos explosivos "
            "improvisados contra la Estación de Policía del municipio de Morales, generando daños en "
            "instalaciones oficiales y viviendas cercanas."
        ),
        "tipo_evento": "Ataque con explosivos",
        "fecha_hora": "2026-12-08T05:50:00-05:00",
        "departamento": "Cauca",
        "municipio": "Morales",
        "vereda_corregimiento": "Cabecera municipal - Sector Estación de Policía",
        "latitud": 2.7556,
        "longitud": -76.6189,
        "victimas": {
            "fuerza_publica": {"fallecidos": 2, "heridos": 3, "detalle": "Policía Nacional"},
            "civiles": {"fallecidos": 1, "heridos": 4, "detalle": "Residentes del sector céntrico"},
            "grupos_armados_ilegales": {"fallecidos": 0, "heridos": 0, "detalle": "Sin reporte oficial"},
        },
        "origen_registro": "base_documental",
        "fuentes": [
            {
                "nombre": "Policía Nacional de Colombia",
                "url": "https://www.policia.gov.co/",
                "titulo_nota": "Comunicado institucional sobre afectaciones a la Estación de Policía Morales",
                "fecha_publicacion": "2026-12-08",
            },
            {
                "nombre": "El Espectador",
                "url": "https://www.elespectador.com/judicial/",
                "titulo_nota": "Ataque armado contra estación policial en Morales deja víctimas uniformadas y civiles",
                "fecha_publicacion": "2026-12-08",
            },
        ],
    },
    {
        "codigo_evento": "COL-2026-003",
        "titulo": "Neutralización y detonación controlada de vehículo con explosivos en Jamundí",
        "descripcion_neutral": (
            "Unidades de la Policía Nacional y antiexplosivos reportaron la activación de carga explosiva "
            "en inmediaciones de infraestructura policial en Jamundí, ocasionando lesiones a transeúntes "
            "y uniformados durante el perímetro de seguridad."
        ),
        "tipo_evento": "Ataque con explosivos",
        "fecha_hora": "2026-12-06T07:15:00-05:00",
        "departamento": "Valle del Cauca",
        "municipio": "Jamundí",
        "vereda_corregimiento": "Cabecera municipal / Corredor hacia Robles",
        "latitud": 3.2611,
        "longitud": -76.5397,
        "victimas": {
            "fuerza_publica": {"fallecidos": 0, "heridos": 4, "detalle": "Policía Metropolitana de Cali"},
            "civiles": {"fallecidos": 0, "heridos": 6, "detalle": "Comerciantes y transeúntes"},
            "grupos_armados_ilegales": {"fallecidos": 0, "heridos": 0, "detalle": "Sin bajas reportadas"},
        },
        "origen_registro": "base_documental",
        "fuentes": [
            {
                "nombre": "Blu Radio",
                "url": "https://www.bluradio.com/nacion",
                "titulo_nota": "Explosión en inmediaciones de zona céntrica de Jamundí deja heridos",
                "fecha_publicacion": "2026-12-06",
            },
            {
                "nombre": "Noticias Caracol",
                "url": "https://www.noticiascaracol.com/",
                "titulo_nota": "Autoridades investigan atentado con explosivos en Jamundí, Valle del Cauca",
                "fecha_publicacion": "2026-12-06",
            },
            {
                "nombre": "Ministerio de Defensa Nacional",
                "url": "https://www.mindefensa.gov.co/",
                "titulo_nota": "Consejo de seguridad extraordinario por hechos en el sur del Valle del Cauca",
                "fecha_publicacion": "2026-12-06",
            },
        ],
    },
    {
        "codigo_evento": "COL-2026-004",
        "titulo": "Hostigamiento contra subestación de policía en el corregimiento La Gabarra, Tibú",
        "descripcion_neutral": (
            "Se registró un hostigamiento armado con disparos de largo alcance y artefactos de lanzamiento "
            "artesanal contra la subestación policial en La Gabarra. Tropas del Ejército apoyaron el "
            "aseguramiento del perímetro."
        ),
        "tipo_evento": "Hostigamiento",
        "fecha_hora": "2026-12-11T21:30:00-05:00",
        "departamento": "Norte de Santander",
        "municipio": "Tibú",
        "vereda_corregimiento": "Corregimiento La Gabarra",
        "latitud": 8.9992,
        "longitud": -72.9056,
        "victimas": {
            "fuerza_publica": {"fallecidos": 0, "heridos": 2, "detalle": "Policía Nacional (DENOR)"},
            "civiles": {"fallecidos": 0, "heridos": 1, "detalle": "Habitante lesionado por esquirlas"},
            "grupos_armados_ilegales": {"fallecidos": 0, "heridos": 0, "detalle": "Sin confirmación"},
        },
        "origen_registro": "base_documental",
        "fuentes": [
            {
                "nombre": "El Tiempo",
                "url": "https://www.eltiempo.com/colombia",
                "titulo_nota": "Hostigamiento armado en La Gabarra, Catatumbo, deja dos uniformados heridos",
                "fecha_publicacion": "2026-12-12",
            },
            {
                "nombre": "RCN Radio",
                "url": "https://www.rcnradio.com/judicial",
                "titulo_nota": "Fuerza Pública refuerza seguridad en Tibú tras hostigamiento nocturno",
                "fecha_publicacion": "2026-12-12",
            },
        ],
    },
    {
        "codigo_evento": "COL-2026-005",
        "titulo": "Confrontación armada en zona rural de Teorama, Norte de Santander",
        "descripcion_neutral": (
            "Combates entre unidades militares y actores armados ilegales se presentaron en área rural de "
            "Teorama, acompañados de restricciones temporales de movilidad para la población campesina."
        ),
        "tipo_evento": "Combate / Confrontación armada",
        "fecha_hora": "2026-12-04T14:20:00-05:00",
        "departamento": "Norte de Santander",
        "municipio": "Teorama",
        "vereda_corregimiento": "Vereda San Pablo - Área rural",
        "latitud": 8.4353,
        "longitud": -73.2869,
        "victimas": {
            "fuerza_publica": {"fallecidos": 1, "heridos": 2, "detalle": "Ejército Nacional"},
            "civiles": {"fallecidos": 0, "heridos": 0, "detalle": "Confinamiento preventivo reportado"},
            "grupos_armados_ilegales": {"fallecidos": 3, "heridos": 2, "detalle": "Integrantes de grupo armado ilegal"},
        },
        "origen_registro": "base_documental",
        "fuentes": [
            {
                "nombre": "Defensoría del Pueblo",
                "url": "https://www.defensoria.gov.co/",
                "titulo_nota": "Alerta humanitaria por confrontaciones armadas en el Catatumbo",
                "fecha_publicacion": "2026-12-05",
            },
            {
                "nombre": "Blu Radio",
                "url": "https://www.bluradio.com/nacion",
                "titulo_nota": "Combates en zona rural de Teorama dejan bajas y restricciones viales",
                "fecha_publicacion": "2026-12-04",
            },
        ],
    },
    {
        "codigo_evento": "COL-2026-006",
        "titulo": "Atentado con explosivos cerca de subestación policial en Betoyes, Tame",
        "descripcion_neutral": (
            "Detonación de artefacto explosivo en cercanías de la subestación policial del corregimiento "
            "de Betoyes, en el eje vial de Arauca, causando afectaciones a uniformados y población civil."
        ),
        "tipo_evento": "Ataque con explosivos",
        "fecha_hora": "2026-12-02T08:10:00-05:00",
        "departamento": "Arauca",
        "municipio": "Tame",
        "vereda_corregimiento": "Corregimiento Betoyes",
        "latitud": 6.6050,
        "longitud": -71.4917,
        "victimas": {
            "fuerza_publica": {"fallecidos": 1, "heridos": 2, "detalle": "Policía Nacional (DEARA)"},
            "civiles": {"fallecidos": 1, "heridos": 3, "detalle": "Pobladores cercanos al corredor vial"},
            "grupos_armados_ilegales": {"fallecidos": 0, "heridos": 0, "detalle": "Sin reporte"},
        },
        "origen_registro": "base_documental",
        "fuentes": [
            {
                "nombre": "Defensoría del Pueblo",
                "url": "https://www.defensoria.gov.co/",
                "titulo_nota": "Pronunciamiento sobre afectaciones a civiles por explosivos en Betoyes, Tame",
                "fecha_publicacion": "2026-12-02",
            },
            {
                "nombre": "Caracol Radio",
                "url": "https://www.caracol.com.co/",
                "titulo_nota": "Ataque con explosivos en Betoyes, Arauca, deja víctimas mortales",
                "fecha_publicacion": "2026-12-02",
            },
        ],
    },
    {
        "codigo_evento": "COL-2026-007",
        "titulo": "Emboscada contra patrulla militar en el corredor Quibdó–El Carmen de Atrato",
        "descripcion_neutral": (
            "Una unidad militar que realizaba labores de escolta y control vial sobre la vía entre "
            "El Carmen de Atrato y Quibdó fue atacada mediante emboscada con artefactos explosivos y fuego "
            "de fusil, obligando al cierre temporal de la vía."
        ),
        "tipo_evento": "Emboscada",
        "fecha_hora": "2026-11-29T10:05:00-05:00",
        "departamento": "Chocó",
        "municipio": "El Carmen de Atrato",
        "vereda_corregimiento": "Sector El Siete - Corredor vial Quibdó–Medellín",
        "latitud": 5.8610,
        "longitud": -76.2250,
        "victimas": {
            "fuerza_publica": {"fallecidos": 2, "heridos": 4, "detalle": "Ejército Nacional (BR15)"},
            "civiles": {"fallecidos": 0, "heridos": 1, "detalle": "Conductor de vehículo de carga"},
            "grupos_armados_ilegales": {"fallecidos": 1, "heridos": 0, "detalle": "Integrante del ELN"},
        },
        "origen_registro": "base_documental",
        "fuentes": [
            {
                "nombre": "El Colombiano",
                "url": "https://www.elcolombiano.com/",
                "titulo_nota": "Emboscada a patrulla del Ejército en vía Quibdó-Medellín",
                "fecha_publicacion": "2026-11-29",
            },
            {
                "nombre": "Defensoría del Pueblo",
                "url": "https://www.defensoria.gov.co/",
                "titulo_nota": "Llamado humanitario por confrontaciones en corredor vial del Chocó",
                "fecha_publicacion": "2026-11-30",
            },
        ],
    },
    {
        "codigo_evento": "COL-2026-008",
        "titulo": "Hostigamiento contra base y estación policial en Toribío, Cauca",
        "descripcion_neutral": (
            "Se reportaron hostigamientos prolongados desde zonas elevadas hacia la Estación de Policía "
            "y puestos de control en el casco urbano de Toribío, con empleo de drones y ráfagas de fusil."
        ),
        "tipo_evento": "Hostigamiento",
        "fecha_hora": "2026-12-09T16:15:00-05:00",
        "departamento": "Cauca",
        "municipio": "Toribío",
        "vereda_corregimiento": "Cabecera municipal y sector Tacueyó",
        "latitud": 2.9575,
        "longitud": -76.2694,
        "victimas": {
            "fuerza_publica": {"fallecidos": 0, "heridos": 2, "detalle": "Policía Nacional y Ejército"},
            "civiles": {"fallecidos": 0, "heridos": 1, "detalle": "Integrante de comunidad local"},
            "grupos_armados_ilegales": {"fallecidos": 0, "heridos": 0, "detalle": "Sin confirmar"},
        },
        "origen_registro": "base_documental",
        "fuentes": [
            {
                "nombre": "El Tiempo",
                "url": "https://www.eltiempo.com/colombia",
                "titulo_nota": "Hostigamientos en Toribío afectan actividades cotidianas del municipio",
                "fecha_publicacion": "2026-12-09",
            },
            {
                "nombre": "Semana",
                "url": "https://www.semana.com/",
                "titulo_nota": "Norte del Cauca registra nuevos hostigamientos en Toribío",
                "fecha_publicacion": "2026-12-09",
            },
        ],
    },
    {
        "codigo_evento": "COL-2026-009",
        "titulo": "Combates en zona rural de Valdivia, Norte y Bajo Cauca antioqueño",
        "descripcion_neutral": (
            "Enfrentamientos armados entre unidades del Ejército Nacional y presuntos integrantes de "
            "estructuras armadas ilegales en inmediaciones del corregimiento Puerto Valdivia, con "
            "afectación temporal del tránsito sobre la troncal hacia la costa Caribe."
        ),
        "tipo_evento": "Combate / Confrontación armada",
        "fecha_hora": "2026-11-25T11:45:00-05:00",
        "departamento": "Antioquia",
        "municipio": "Valdivia",
        "vereda_corregimiento": "Corregimiento Puerto Valdivia",
        "latitud": 7.2839,
        "longitud": -75.3944,
        "victimas": {
            "fuerza_publica": {"fallecidos": 1, "heridos": 2, "detalle": "Ejército Nacional"},
            "civiles": {"fallecidos": 0, "heridos": 0, "detalle": "Evacuación preventiva en vereda"},
            "grupos_armados_ilegales": {"fallecidos": 2, "heridos": 1, "detalle": "Presuntos integrantes de grupo armado"},
        },
        "origen_registro": "base_documental",
        "fuentes": [
            {
                "nombre": "El Colombiano",
                "url": "https://www.elcolombiano.com/",
                "titulo_nota": "Combates en Puerto Valdivia obligan a cierres preventivos en troncal",
                "fecha_publicacion": "2026-11-25",
            },
            {
                "nombre": "Ejército Nacional de Colombia",
                "url": "https://www.ejercito.mil.co/",
                "titulo_nota": "Balance operacional de la Séptima División en el norte de Antioquia",
                "fecha_publicacion": "2026-11-25",
            },
        ],
    },
    {
        "codigo_evento": "COL-2026-010",
        "titulo": "Ataque contra patrulla fluvial y puesto de control en sector Llorente, Tumaco",
        "descripcion_neutral": (
            "Unidades conjuntas en el corredor vial y fluvial del corregimiento de Llorente fueron "
            "objeto de disparos y lanzamiento de artefacto explosivo mientras adelantaban controles territoriales."
        ),
        "tipo_evento": "Emboscada",
        "fecha_hora": "2026-11-22T09:30:00-05:00",
        "departamento": "Nariño",
        "municipio": "Tumaco",
        "vereda_corregimiento": "Corregimiento Llorente",
        "latitud": 1.4819,
        "longitud": -78.5269,
        "victimas": {
            "fuerza_publica": {"fallecidos": 1, "heridos": 3, "detalle": "Armada Nacional / Ejército Nacional"},
            "civiles": {"fallecidos": 0, "heridos": 1, "detalle": "Pasajero de transporte intermunicipal"},
            "grupos_armados_ilegales": {"fallecidos": 1, "heridos": 0, "detalle": "Integrante de estructura armada"},
        },
        "origen_registro": "base_documental",
        "fuentes": [
            {
                "nombre": "Armada Nacional de Colombia",
                "url": "https://www.armada.mil.co/",
                "titulo_nota": "Reporte de situación operacional en el Pacífico nariñense",
                "fecha_publicacion": "2026-11-22",
            },
            {
                "nombre": "El País (Cali)",
                "url": "https://www.elpais.com.co/",
                "titulo_nota": "Ataque a fuerza pública en Llorente, Tumaco, deja un uniformado fallecido",
                "fecha_publicacion": "2026-11-22",
            },
        ],
    },
    {
        "codigo_evento": "COL-2026-011",
        "titulo": "Atentado contra infraestructura energética en zona rural de Fortul, Arauca",
        "descripcion_neutral": (
            "Artefacto explosivo causó daños en tramo de infraestructura vial y energética en área rural "
            "de Fortul. Unidades militares aseguraron el perímetro para permitir la verificación técnica."
        ),
        "tipo_evento": "Atentado contra infraestructura",
        "fecha_hora": "2026-12-01T03:25:00-05:00",
        "departamento": "Arauca",
        "municipio": "Fortul",
        "vereda_corregimiento": "Área rural - Corredor energético",
        "latitud": 6.7917,
        "longitud": -71.7758,
        "victimas": {
            "fuerza_publica": {"fallecidos": 0, "heridos": 0, "detalle": "Sin personal afectado"},
            "civiles": {"fallecidos": 0, "heridos": 0, "detalle": "Daños materiales en infraestructura"},
            "grupos_armados_ilegales": {"fallecidos": 0, "heridos": 0, "detalle": "Sin bajas reportadas"},
        },
        "origen_registro": "base_documental",
        "fuentes": [
            {
                "nombre": "Caracol Radio",
                "url": "https://www.caracol.com.co/",
                "titulo_nota": "Atentado contra infraestructura petrolera en zona rural de Fortul",
                "fecha_publicacion": "2026-12-01",
            },
            {
                "nombre": "Fiscalía General de la Nación",
                "url": "https://www.fiscalia.gov.co/",
                "titulo_nota": "Apertura de noticia criminal por afectación a infraestructura en Arauca",
                "fecha_publicacion": "2026-12-01",
            },
        ],
    },
    {
        "codigo_evento": "COL-2026-012",
        "titulo": "Enfrentamiento entre estructuras armadas ilegales en Santa Rosa del Sur, Bolívar",
        "descripcion_neutral": (
            "Reporte preliminar sobre enfrentamientos armados entre grupos ilegales en zona rural "
            "montañosa de Santa Rosa del Sur. Se mantiene pendiente la verificación de cifras exactas por "
            "parte de una segunda fuente independiente o comisión en terreno."
        ),
        "tipo_evento": "Combate / Confrontación armada",
        "fecha_hora": "2026-12-13T13:10:00-05:00",
        "departamento": "Bolívar",
        "municipio": "Santa Rosa del Sur",
        "vereda_corregimiento": "Vereda Canelos - Serranía de San Lucas",
        "latitud": 7.9647,
        "longitud": -74.0544,
        "victimas": {
            "fuerza_publica": {"fallecidos": 0, "heridos": 0, "detalle": "Sin participación directa reportada"},
            "civiles": {"fallecidos": 0, "heridos": 1, "detalle": "Reporte preliminar en verificación"},
            "grupos_armados_ilegales": {"fallecidos": 2, "heridos": 0, "detalle": "Cifra preliminar por confirmar"},
        },
        "origen_registro": "base_documental",
        "fuentes": [
            {
                "nombre": "INDEPAZ",
                "url": "https://www.indepaz.org.co/",
                "titulo_nota": "Alerta preliminar por choques armados en Serranía de San Lucas",
                "fecha_publicacion": "2026-12-13",
            }
        ],
    },
    {
        "codigo_evento": "COL-2026-013",
        "titulo": "Atentado con explosivos sobre la vía Panamericana en Cajibío, Cauca",
        "descripcion_neutral": (
            "Detonación de artefacto explosivo en tramo de la carretera Panamericana en jurisdicción de "
            "Cajibío al paso de un convoy institucional, generando afectaciones en la calzada y lesionados."
        ),
        "tipo_evento": "Ataque con explosivos",
        "fecha_hora": "2026-12-07T08:55:00-05:00",
        "departamento": "Cauca",
        "municipio": "Cajibío",
        "vereda_corregimiento": "Sector El Cairo - Vía Panamericana",
        "latitud": 2.6228,
        "longitud": -76.5700,
        "victimas": {
            "fuerza_publica": {"fallecidos": 0, "heridos": 3, "detalle": "Policía Nacional - Seccional Tránsito"},
            "civiles": {"fallecidos": 0, "heridos": 2, "detalle": "Usuarios de la vía Panamericana"},
            "grupos_armados_ilegales": {"fallecidos": 0, "heridos": 0, "detalle": "Sin bajas reportadas"},
        },
        "origen_registro": "base_documental",
        "fuentes": [
            {
                "nombre": "W Radio",
                "url": "https://www.wradio.com.co/",
                "titulo_nota": "Explosión en vía Panamericana a la altura de Cajibío deja cinco heridos",
                "fecha_publicacion": "2026-12-07",
            },
            {
                "nombre": "El Espectador",
                "url": "https://www.elespectador.com/judicial/",
                "titulo_nota": "Restablecen paso tras atentado con explosivos en Cajibío, Cauca",
                "fecha_publicacion": "2026-12-07",
            },
        ],
    },
    {
        "codigo_evento": "COL-2026-014",
        "titulo": "Hostigamiento a unidad policial en zona rural de El Tarra, Norte de Santander",
        "descripcion_neutral": (
            "Reporte de disparos de hostigamiento hacia el perímetro de la estación policial de El Tarra. "
            "No se registran bajas confirmadas y se aguarda reporte ampliado de segunda fuente."
        ),
        "tipo_evento": "Hostigamiento",
        "fecha_hora": "2026-12-14T19:40:00-05:00",
        "departamento": "Norte de Santander",
        "municipio": "El Tarra",
        "vereda_corregimiento": "Cabecera municipal - Perímetro norte",
        "latitud": 8.5750,
        "longitud": -73.0933,
        "victimas": {
            "fuerza_publica": {"fallecidos": 0, "heridos": 1, "detalle": "Policía Nacional (reporte preliminar)"},
            "civiles": {"fallecidos": 0, "heridos": 0, "detalle": "Sin reporte de civiles lesionados"},
            "grupos_armados_ilegales": {"fallecidos": 0, "heridos": 0, "detalle": "Sin confirmar"},
        },
        "origen_registro": "base_documental",
        "fuentes": [
            {
                "nombre": "Noticias RCN",
                "url": "https://www.noticiasrcn.com/",
                "titulo_nota": "Reporte preliminar de hostigamiento en El Tarra, Catatumbo",
                "fecha_publicacion": "2026-12-14",
            }
        ],
    },
]
