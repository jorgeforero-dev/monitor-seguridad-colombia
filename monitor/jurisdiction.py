"""Motor de atribución de responsabilidad territorial (Militar, Policial y Traslape).

Identifica la jurisdicción del Ejército Nacional (División, Brigada, Batallón),
Armada Nacional (cuando aplica en zonas fluviales o costeras), Policía Nacional
(Departamento/Metropolitana, Distrito, Estación/Subestación) y analiza posibles
traslapes de competencias institucionales.
"""

from __future__ import annotations

from typing import Any, Dict, List

# Mapeo de jurisdicción por departamento y subregiones/municipios clave
JURISDICCION_POR_DEPARTAMENTO: Dict[str, Dict[str, Any]] = {
    "Cauca": {
        "division": "Tercera División del Ejército Nacional (Sede: Popayán)",
        "brigada_defecto": "Vigésima Novena Brigada (BR29)",
        "batallon_defecto": "Batallón de Infantería N.º 7 José Hilario López",
        "fuerza_naval": "Fuerza Naval del Pacífico (en municipios costeros: Guapi, Timbiquí, López de Micay)",
        "policia_depto": "Departamento de Policía Cauca (DECAU)",
        "subregiones": {
            "Argelia": {
                "brigada": "Comando Específico del Cauca (CECAU) / Vigésima Novena Brigada (BR29)",
                "batallon": "Batallón de Despliegue Rápido N.º 11 / Batallón de Infantería N.º 56",
                "distrito": "Distrito de Policía El Bordo",
                "estacion": "Estación de Policía Argelia / Subestación El Plateado",
                "traslape": (
                    True,
                    "Alto",
                    ["Ejército Nacional (CECAU / BR29)", "Policía Nacional (DECAU)", "Fuerza Aeroespacial Colombiana"],
                    "Coincidencia operacional en el Cañón del Micay entre operaciones militares de control territorial del CECAU y funciones de seguridad urbana/orden público en cabeceras y corregimientos de la Policía Nacional.",
                ),
            },
            "Toribío": {
                "brigada": "Vigésima Novena Brigada (BR29) / Comando Específico del Cauca",
                "batallon": "Batallón de Alta Montaña N.º 8 José María Vezga / Batallón de Infantería N.º 8 Batalla de Pichincha (apoyo Norte del Cauca)",
                "distrito": "Distrito de Policía Santander de Quilichao",
                "estacion": "Estación de Policía Toribío / Subestación Tacueyó",
                "traslape": (
                    True,
                    "Alto",
                    ["Ejército Nacional (BR29)", "Policía Nacional (DECAU)", "Guardia Indígena (Jurisdicción Especial Indígena)"],
                    "Concurrencia entre la protección de estación policial en casco urbano (DECAU), despliegue rural militar (BR29) y competencias de control territorial propio de resguardos indígenas.",
                ),
            },
            "Corinto": {
                "brigada": "Vigésima Novena Brigada (BR29) / Fuerza de Despliegue Rápido N.º 4",
                "batallon": "Batallón de Operaciones Terrestres N.º 13",
                "distrito": "Distrito de Policía Santander de Quilichao",
                "estacion": "Estación de Policía Corinto",
                "traslape": (
                    True,
                    "Moderado",
                    ["Ejército Nacional (BR29)", "Policía Nacional (DECAU)"],
                    "Traslape en zona periurbana del norte del Cauca entre patrullajes policiales urbanos y operaciones rurales militares.",
                ),
            },
            "Miranda": {
                "brigada": "Vigésima Novena Brigada (BR29) / Tercera Brigada (límite Valle-Cauca)",
                "batallon": "Batallón de Alta Montaña N.º 8",
                "distrito": "Distrito de Policía Santander de Quilichao",
                "estacion": "Estación de Policía Miranda",
                "traslape": (
                    True,
                    "Alto",
                    ["Ejército Nacional (BR29 y BR3)", "Policía Nacional (DECAU y DEVAL)"],
                    "Posible traslape interdepartamental en la frontera Cauca–Valle del Cauca entre jurisdicciones de la BR29/DECAU y la BR3/DEVAL.",
                ),
            },
            "Morales": {
                "brigada": "Vigésima Novena Brigada (BR29)",
                "batallon": "Batallón de Infantería N.º 7 José Hilario López",
                "distrito": "Distrito de Policía Piendamó",
                "estacion": "Estación de Policía Morales",
                "traslape": (
                    True,
                    "Moderado",
                    ["Ejército Nacional (BR29)", "Policía Nacional (DECAU)"],
                    "Coordinación requerida entre reacción policial urbana en la estación municipal y cerco/control militar en corredores rurales hacia Suárez.",
                ),
            },
            "Suárez": {
                "brigada": "Vigésima Novena Brigada (BR29)",
                "batallon": "Batallón de Infantería N.º 7 / Batallón de Operaciones Terrestres",
                "distrito": "Distrito de Policía Santander de Quilichao",
                "estacion": "Estación de Policía Suárez",
                "traslape": (
                    True,
                    "Moderado",
                    ["Ejército Nacional (BR29)", "Policía Nacional (DECAU)"],
                    "Competencia concurrente sobre corredores viales estratégicos y protección de infraestructura hidroeléctrica (La Salvajina).",
                ),
            },
            "Guapi": {
                "brigada": "Vigésima Novena Brigada (BR29) / Brigada de Infantería de Marina N.º 4",
                "batallon": "Batallón Fluvial de Infantería de Marina N.º 42 / Batallón de Infantería N.º 56",
                "distrito": "Distrito Especial de Policía Costa Pacífica",
                "estacion": "Estación de Policía Guapi",
                "traslape": (
                    True,
                    "Alto",
                    ["Armada Nacional (BIM4)", "Ejército Nacional (BR29)", "Policía Nacional (DECAU)"],
                    "Traslape operacional fluvial-terrestre entre Infantería de Marina en esteros/ríos, Ejército en área rural y Policía en cabecera municipal.",
                ),
            },
        },
    },
    "Valle del Cauca": {
        "division": "Tercera División del Ejército Nacional",
        "brigada_defecto": "Tercera Brigada (BR3 - Sede: Cali)",
        "batallon_defecto": "Batallón de Infantería N.º 8 Batalla de Pichincha / Batallón de Alta Montaña N.º 3",
        "fuerza_naval": "Fuerza Naval del Pacífico (en Buenaventura y litoral)",
        "policia_depto": "Departamento de Policía Valle (DEVAL) / Policía Metropolitana de Cali (MECAL)",
        "subregiones": {
            "Jamundí": {
                "brigada": "Tercera Brigada (BR3)",
                "batallon": "Batallón de Infantería N.º 8 Batalla de Pichincha / Batallón de Alta Montaña N.º 3 Rodrigo Lloreda Caicedo",
                "distrito": "Distrito de Policía Jamundí (jurisdicción MECAL)",
                "estacion": "Estación de Policía Jamundí / Subestación Robles / Subestación Potrerito",
                "traslape": (
                    True,
                    "Alto",
                    ["Ejército Nacional (BR3)", "Policía Metropolitana de Cali (MECAL)", "DECAU (límite norte del Cauca)"],
                    "Traslape crítico entre área metropolitana policial (MECAL), unidad táctica militar en zona alta/rural (BR3) y corredores provenientes del norte del Cauca (BR29/DECAU).",
                ),
            },
            "Buenaventura": {
                "brigada": "Segunda Brigada de Infantería de Marina (Armada Nacional) / Tercera Brigada (BR3)",
                "batallon": "Batallón Fluvial de Infantería de Marina N.º 24 / Batallón de Alta Montaña N.º 3",
                "distrito": "Distrito Especial de Policía Buenaventura",
                "estacion": "Estación de Policía Buenaventura",
                "traslape": (
                    True,
                    "Alto",
                    ["Armada Nacional (Fuerza Naval del Pacífico / BIM2)", "Ejército Nacional (BR3)", "Policía Nacional (DEVAL)"],
                    "Concurrencia permanente en el distrito portuario y cuencas rurales/marítimas entre Infantería de Marina, Ejército (vía al mar) y Policía Nacional.",
                ),
            },
        },
    },
    "Norte de Santander": {
        "division": "Segunda División del Ejército Nacional (Sede: Bucaramanga)",
        "brigada_defecto": "Trigésima Brigada (BR30 - Sede: Cúcuta) / Fuerza de Tarea Vulcano",
        "batallon_defecto": "Batallón de Infantería Liviana N.º 15 General Francisco de Paula Santander",
        "fuerza_naval": "No aplica (región andina / fronteriza terrestre)",
        "policia_depto": "Departamento de Policía Norte de Santander (DENOR) / Metropolitana de Cúcuta (MECUC)",
        "subregiones": {
            "Tibú": {
                "brigada": "Fuerza de Tarea Vulcano / Trigésima Brigada (BR30)",
                "batallon": "Batallón de Operaciones Terrestres N.º 11 / Batallón Especial Energético y Vial N.º 6",
                "distrito": "Distrito de Policía Tibú",
                "estacion": "Estación de Policía Tibú / Subestación La Gabarra",
                "traslape": (
                    True,
                    "Alto",
                    ["Ejército Nacional (Fuerza de Tarea Vulcano y BR30)", "Policía Nacional (DENOR)", "Fuerza Aeroespacial"],
                    "Operación conjunta en el Catatumbo entre la Fuerza de Tarea Vulcano, unidades orgánicas de la BR30 y guarniciones policiales aisladas en corregimientos.",
                ),
            },
            "Teorama": {
                "brigada": "Fuerza de Tarea Vulcano / Trigésima Brigada (BR30)",
                "batallon": "Batallón de Operaciones Terrestres N.º 9 / Batallón de Infantería N.º 15 Santander",
                "distrito": "Distrito de Policía Ocaña",
                "estacion": "Estación de Policía Teorama / Subestación San Pablo",
                "traslape": (
                    True,
                    "Moderado",
                    ["Ejército Nacional (Fuerza de Tarea Vulcano)", "Policía Nacional (DENOR)"],
                    "Coordinación estrecha requerida para defensa de estaciones de policía rurales y control de corredores hacia el Catatumbo.",
                ),
            },
            "El Tarra": {
                "brigada": "Fuerza de Tarea Vulcano / Trigésima Brigada (BR30)",
                "batallon": "Batallón de Operaciones Terrestres N.º 8",
                "distrito": "Distrito de Policía Tibú",
                "estacion": "Estación de Policía El Tarra",
                "traslape": (
                    True,
                    "Alto",
                    ["Ejército Nacional (Fuerza de Tarea Vulcano)", "Policía Nacional (DENOR)"],
                    "Superposición funcional en casco urbano y periferia inmediata por proximidad de bases militares y estación policial.",
                ),
            },
            "Cúcuta": {
                "brigada": "Trigésima Brigada (BR30)",
                "batallon": "Grupo de Caballería Mecanizado N.º 5 General Hermógenes Maza",
                "distrito": "Policía Metropolitana de Cúcuta (MECUC)",
                "estacion": "Estación de Policía Cúcuta Centro / Subestaciones rurales (Banco de Arena, Buena Esperanza)",
                "traslape": (
                    True,
                    "Moderado",
                    ["Policía Metropolitana de Cúcuta (MECUC)", "Ejército Nacional (BR30)"],
                    "En zona rural fronteriza de Cúcuta convergen patrullajes metropolitanos de policía y control militar fronterizo.",
                ),
            },
        },
    },
    "Arauca": {
        "division": "Octava División del Ejército Nacional (Sede: Yopal)",
        "brigada_defecto": "Décima Octava Brigada (BR18 - Sede: Arauca) / Fuerza de Tarea Quirón",
        "batallon_defecto": "Batallón de Infantería N.º 21 Pantano de Vargas / Batallón Especial Energético y Vial N.º 1",
        "fuerza_naval": "Fuerza Naval del Oriente (control fluvial en río Arauca y Meta)",
        "policia_depto": "Departamento de Policía Arauca (DEARA)",
        "subregiones": {
            "Tame": {
                "brigada": "Décima Octava Brigada (BR18) / Fuerza de Tarea Quirón",
                "batallon": "Batallón de Ingenieros N.º 18 General Rafael Navas Pardo / Batallón de Operaciones Terrestres N.º 29",
                "distrito": "Distrito de Policía Tame",
                "estacion": "Estación de Policía Tame / Subestación Betoyes / Subestación Puerto Jordán",
                "traslape": (
                    True,
                    "Alto",
                    ["Ejército Nacional (BR18 y FT Quirón)", "Policía Nacional (DEARA)"],
                    "Alta concurrencia sobre el eje vial Ruta de los Libertadores y protección de centros poblados rurales (Betoyes, Puerto Jordán).",
                ),
            },
            "Fortul": {
                "brigada": "Décima Octava Brigada (BR18) / Fuerza de Tarea Quirón",
                "batallon": "Batallón Especial Energético y Vial N.º 1 / Batallón de Infantería N.º 45",
                "distrito": "Distrito de Policía Saravena",
                "estacion": "Estación de Policía Fortul",
                "traslape": (
                    True,
                    "Moderado",
                    ["Ejército Nacional (BR18 / FT Quirón)", "Policía Nacional (DEARA)"],
                    "Competencia compartida en la protección del oleoducto Caño Limón-Coveñas y la seguridad del casco urbano.",
                ),
            },
            "Saravena": {
                "brigada": "Décima Octava Brigada (BR18) / Fuerza de Tarea Quirón",
                "batallon": "Grupo de Caballería Mecanizado N.º 18 General Gabriel Revéiz Pizarro",
                "distrito": "Distrito de Policía Saravena",
                "estacion": "Estación de Policía Saravena",
                "traslape": (
                    True,
                    "Moderado",
                    ["Ejército Nacional (BR18)", "Policía Nacional (DEARA)"],
                    "Concurrencia urbano-rural en zonas de frontera y corredores energéticos.",
                ),
            },
        },
    },
    "Chocó": {
        "division": "Séptima División del Ejército Nacional (Sede: Medellín)",
        "brigada_defecto": "Décima Quinta Brigada (BR15 - Sede: Istmina) / Fuerza de Tarea Conjunta Titán",
        "batallon_defecto": "Batallón de Infantería de Selva N.º 12 Alfonso Manosalva Flórez",
        "fuerza_naval": "Fuerza Naval del Pacífico / Brigada de Infantería de Marina N.º 2 (eje fluvial San Juan y Atrato)",
        "policia_depto": "Departamento de Policía Chocó (DECHO)",
        "subregiones": {
            "El Carmen de Atrato": {
                "brigada": "Décima Quinta Brigada (BR15) / Fuerza de Tarea Conjunta Titán",
                "batallon": "Batallón de Infantería N.º 12 / Batallón de Alta Montaña (corredor Quibdó–Medellín)",
                "distrito": "Distrito de Policía Quibdó",
                "estacion": "Estación de Policía El Carmen de Atrato",
                "traslape": (
                    True,
                    "Alto",
                    ["Ejército Nacional (BR15 / Séptima División)", "Cuarta Brigada (límite Antioquia)", "Policía Nacional (DECHO)"],
                    "Traslape interdepartamental en el corredor vial Quibdó–Medellín entre unidades de Chocó (BR15/DECHO) y Antioquia (BR4/DEANT).",
                ),
            },
            "Istmina": {
                "brigada": "Décima Quinta Brigada (BR15) / Fuerza de Tarea Conjunta Titán",
                "batallon": "Batallón de Operaciones Terrestres N.º 25 / Batallón Fluvial de Infantería de Marina N.º 22",
                "distrito": "Distrito de Policía Istmina",
                "estacion": "Estación de Policía Istmina",
                "traslape": (
                    True,
                    "Alto",
                    ["Ejército Nacional (BR15)", "Armada Nacional (Infantería de Marina)", "Policía Nacional (DECHO)"],
                    "Convergencia fluvial y terrestre en el San Juan entre Infantería de Marina, Ejército y Policía Nacional.",
                ),
            },
        },
    },
    "Antioquia": {
        "division": "Séptima División del Ejército Nacional (Sede: Medellín)",
        "brigada_defecto": "Cuarta Brigada (BR4) / Décima Primera Brigada (BR11 - Bajo Cauca) / Décima Séptima Brigada (BR17 - Urabá)",
        "batallon_defecto": "Batallón de Infantería N.º 10 Atanasio Girardot / Batallón de Infantería Aerotransportado N.º 31 Rifles",
        "fuerza_naval": "Fuerza Naval del Caribe (Golfo de Urabá / Atrato bajo)",
        "policia_depto": "Departamento de Policía Antioquia (DEANT) / Policía Urabá (DEURA)",
        "subregiones": {
            "Valdivia": {
                "brigada": "Décima Primera Brigada (BR11) / Cuarta Brigada (BR4)",
                "batallon": "Batallón de Infantería Aerotransportado N.º 31 Rifles",
                "distrito": "Distrito de Policía Yarumal",
                "estacion": "Estación de Policía Valdivia / Subestación Puerto Valdivia",
                "traslape": (
                    True,
                    "Alto",
                    ["Ejército Nacional (BR11 y BR4)", "Policía Nacional (DEANT)"],
                    "Zona de transición jurisdiccional entre la Cuarta Brigada (Norte antioqueño) y la Décima Primera Brigada (Bajo Cauca) sobre la troncal a la Costa.",
                ),
            },
            "Tarazá": {
                "brigada": "Décima Primera Brigada (BR11)",
                "batallon": "Batallón de Operaciones Terrestres N.º 23 / Batallón Rifles",
                "distrito": "Distrito de Policía Caucasia",
                "estacion": "Estación de Policía Tarazá",
                "traslape": (
                    True,
                    "Moderado",
                    ["Ejército Nacional (BR11)", "Policía Nacional (DEANT)"],
                    "Coordinación en el Bajo Cauca entre operaciones militares rurales y control vial/urbano policial.",
                ),
            },
            "Segovia": {
                "brigada": "Décima Cuarta Brigada (BR14 - Sede: Puerto Berrío)",
                "batallon": "Batallón Especial Energético y Vial N.º 8 / Batallón de Infantería N.º 42 Bomboná",
                "distrito": "Distrito de Policía Segovia",
                "estacion": "Estación de Policía Segovia",
                "traslape": (
                    True,
                    "Moderado",
                    ["Ejército Nacional (BR14)", "Policía Nacional (DEANT)"],
                    "Concurrencia en el Nordeste antioqueño por presencia de minería ilegal y límites operacionales con el Sur de Bolívar.",
                ),
            },
        },
    },
    "Bolívar": {
        "division": "Primera División del Ejército Nacional / Segunda División (Sur de Bolívar)",
        "brigada_defecto": "Décima Novena Brigada / Fuerza de Tarea Conjunta Marte",
        "batallon_defecto": "Batallón de Selva N.º 48 Prócer Manuel Rodríguez Torices",
        "fuerza_naval": "Fuerza Naval del Caribe (río Magdalena)",
        "policia_depto": "Departamento de Policía Bolívar (DEBOL) / Departamento de Policía Magdalena Medio (DEMAM)",
        "subregiones": {
            "Santa Rosa del Sur": {
                "brigada": "Fuerza de Tarea Conjunta Marte / Décima Novena Brigada",
                "batallon": "Batallón de Selva N.º 48 / Batallón de Operaciones Terrestres N.º 12",
                "distrito": "Distrito de Policía Simití",
                "estacion": "Estación de Policía Santa Rosa del Sur",
                "traslape": (
                    True,
                    "Alto",
                    ["Ejército Nacional (FTC Marte - Primera/Segunda División)", "Policía Nacional (DEMAM / DEBOL)"],
                    "Traslape institucional relevante en el Sur de Bolívar: jurisdicción policial dividida históricamente entre DEBOL y DEMAM, junto con operaciones militares de la FTC Marte.",
                ),
            },
        },
    },
    "Nariño": {
        "division": "Tercera División del Ejército Nacional",
        "brigada_defecto": "Vigésima Tercera Brigada (BR23 - Sede: Pasto) / Fuerza de Tarea Conjunta Hércules",
        "batallon_defecto": "Batallón de Infantería N.º 9 Batalla de Boyacá / Batallón de Selva N.º 53",
        "fuerza_naval": "Fuerza Naval del Pacífico / Brigada de Infantería de Marina N.º 4 (Sede: Tumaco)",
        "policia_depto": "Departamento de Policía Nariño (DENAR)",
        "subregiones": {
            "Tumaco": {
                "brigada": "Fuerza de Tarea Conjunta Hércules / Brigada de Infantería de Marina N.º 4",
                "batallon": "Batallón Fluvial de Infantería de Marina N.º 40 / Batallón de Selva N.º 53",
                "distrito": "Distrito Especial de Policía Tumaco",
                "estacion": "Estación de Policía Tumaco / Subestación Llorente",
                "traslape": (
                    True,
                    "Alto",
                    ["Armada Nacional (BIM4)", "Ejército Nacional (FTC Hércules)", "Policía Nacional (DENAR)"],
                    "Operación conjunta permanente en el Pacífico nariñense donde confluyen Infantería de Marina (zona costera/fluvial), Ejército (corredores terrestres como Llorente) y Policía.",
                ),
            },
            "Policarpa": {
                "brigada": "Vigésima Tercera Brigada (BR23)",
                "batallon": "Batallón de Infantería N.º 9 Batalla de Boyacá",
                "distrito": "Distrito de Policía El Tambo (Nariño)",
                "estacion": "Estación de Policía Policarpa",
                "traslape": (
                    True,
                    "Moderado",
                    ["Ejército Nacional (BR23)", "Policía Nacional (DENAR)"],
                    "Control territorial en la cordillera occidental nariñense con límites operacionales cercanos al Patía (Cauca).",
                ),
            },
        },
    },
    "Putumayo": {
        "division": "Sexta División del Ejército Nacional (Sede: Florencia)",
        "brigada_defecto": "Vigésima Séptima Brigada de Selva (BR27 - Sede: Mocoa)",
        "batallon_defecto": "Batallón de Infantería de Selva N.º 49 / Batallón Especial Energético y Vial N.º 9",
        "fuerza_naval": "Fuerza Naval del Sur (Brigada de Infantería de Marina N.º 3 - Puerto Leguízamo)",
        "policia_depto": "Departamento de Policía Putumayo (DEPUT)",
        "subregiones": {},
    },
    "Caquetá": {
        "division": "Sexta División del Ejército Nacional (Sede: Florencia)",
        "brigada_defecto": "Décima Segunda Brigada (BR12 - Sede: Florencia)",
        "batallon_defecto": "Batallón de Infantería N.º 34 Juanambú / Batallón de Infantería N.º 36 Cazadores",
        "fuerza_naval": "Fuerza Naval del Sur (eje fluvial río Caquetá)",
        "policia_depto": "Departamento de Policía Caquetá (DECAQ)",
        "subregiones": {},
    },
    "Meta": {
        "division": "Cuarta División del Ejército Nacional (Sede: Villavicencio)",
        "brigada_defecto": "Séptima Brigada (BR7 - Sede: Villavicencio) / Fuerza de Tarea Conjunta Omega",
        "batallon_defecto": "Batallón de Infantería N.º 21 Batalla Pantano de Vargas",
        "fuerza_naval": "No aplica (salvo apoyo fluvial menor)",
        "policia_depto": "Departamento de Policía Meta (DEMET) / Metropolitana de Villavicencio (MEVIL)",
        "subregiones": {},
    },
    "Guaviare": {
        "division": "Cuarta División del Ejército Nacional",
        "brigada_defecto": "Vigésima Segunda Brigada de Selva (BR22 - Sede: San José del Guaviare) / FTC Omega",
        "batallon_defecto": "Batallón de Infantería de Selva N.º 19 General José Joaquín París",
        "fuerza_naval": "Brigada de Infantería de Marina N.º 3 (eje fluvial río Guaviare)",
        "policia_depto": "Departamento de Policía Guaviare (DEGUV)",
        "subregiones": {},
    },
    "Amazonas": {
        "division": "Sexta División del Ejército Nacional",
        "brigada_defecto": "Vigésima Sexta Brigada de Selva (BR26 - Sede: Leticia)",
        "batallon_defecto": "Batallón de Infantería de Selva N.º 50 General Luis Acevedo Torres",
        "fuerza_naval": "Fuerza Naval de la Amazonía / Guardacostas del Amazonas",
        "policia_depto": "Departamento de Policía Amazonas (DEAMA)",
        "subregiones": {},
    },
    "Atlántico": {
        "division": "Primera División del Ejército Nacional (Sede: Santa Marta)",
        "brigada_defecto": "Segunda Brigada (BR2 - Sede: Barranquilla)",
        "batallon_defecto": "Batallón de Infantería Mecanizado N.º 4 General Antonio Nariño / Batallón de Policía Militar N.º 2",
        "fuerza_naval": "Fuerza Naval del Caribe (Base Naval ARC Bolívar / Estación Guardacostas Barranquilla)",
        "policia_depto": "Policía Metropolitana de Barranquilla (MEBAR) / Departamento de Policía Atlántico (DEATA)",
        "subregiones": {},
    },
    "Bogotá D.C.": {
        "division": "Quinta División del Ejército Nacional (Sede: Bogotá D.C.)",
        "brigada_defecto": "Décima Tercera Brigada (BR13 - Sede: Bogotá D.C.)",
        "batallon_defecto": "Batallón de Infantería N.º 38 Miguel Antonio Caro / Batallones de Policía Militar N.º 13 y N.º 15",
        "fuerza_naval": "No aplica",
        "policia_depto": "Policía Metropolitana de Bogotá (MEBOG)",
        "subregiones": {},
    },
    "Boyacá": {
        "division": "Primera / Segunda / Quinta División (según subregión; sede principal Quinta División)",
        "brigada_defecto": "Primera Brigada (BR1 - Sede: Tunja)",
        "batallon_defecto": "Batallón de Infantería N.º 1 General Simón Bolívar / Grupo de Caballería Mecanizado N.º 1 Silva Plazas",
        "fuerza_naval": "No aplica",
        "policia_depto": "Departamento de Policía Boyacá (DEBOY) / Metropolitana de Tunja (METUN)",
        "subregiones": {},
    },
    "Caldas": {
        "division": "Quinta División del Ejército Nacional",
        "brigada_defecto": "Octava Brigada (BR8 - Eje Cafetero)",
        "batallon_defecto": "Batallón de Infantería N.º 22 Batalla de Ayacucho (Manizales)",
        "fuerza_naval": "No aplica",
        "policia_depto": "Departamento de Policía Caldas (DECAL) / Metropolitana de Manizales (MEMAZ)",
        "subregiones": {},
    },
    "Casanare": {
        "division": "Octava División del Ejército Nacional (Sede: Yopal)",
        "brigada_defecto": "Décima Sexta Brigada (BR16 - Sede: Yopal)",
        "batallon_defecto": "Batallón de Infantería N.º 44 Ramón Nonato Pérez / Grupo de Caballería Montado N.º 16 Guías de Casanare",
        "fuerza_naval": "Fuerza Naval del Oriente (apoyo en río Meta)",
        "policia_depto": "Departamento de Policía Casanare (DECAS)",
        "subregiones": {},
    },
    "Cesar": {
        "division": "Primera División del Ejército Nacional",
        "brigada_defecto": "Décima Brigada (BR10 - Sede: Valledupar)",
        "batallon_defecto": "Batallón de Artillería N.º 2 La Popa / Batallón de Infantería N.º 14 Capitán Antonio Ricaurte (Aguachica - Quinta Brigada)",
        "fuerza_naval": "No aplica",
        "policia_depto": "Departamento de Policía Cesar (DECES) / Metropolitana de Valledupar (MEVAL)",
        "subregiones": {},
    },
    "Córdoba": {
        "division": "Séptima División del Ejército Nacional",
        "brigada_defecto": "Décima Primera Brigada (BR11 - Sede: Montería)",
        "batallon_defecto": "Batallón de Infantería N.º 33 Batalla de Junín",
        "fuerza_naval": "Brigada de Infantería de Marina N.º 1 (litoral Caribe / San Antero - Coveñas)",
        "policia_depto": "Departamento de Policía Córdoba (DECOR) / Metropolitana de Montería (MEMOT)",
        "subregiones": {},
    },
    "Cundinamarca": {
        "division": "Quinta División del Ejército Nacional",
        "brigada_defecto": "Décima Tercera Brigada (BR13)",
        "batallon_defecto": "Batallón de Infantería N.º 39 Sumapaz / Batallón de Alta Montaña N.º 1",
        "fuerza_naval": "No aplica",
        "policia_depto": "Departamento de Policía Cundinamarca (DECUN) / Policía Sabana",
        "subregiones": {},
    },
    "Guainía": {
        "division": "Octava División del Ejército Nacional",
        "brigada_defecto": "Vigésima Octava Brigada de Selva (BR28 - Sede: Puerto Carreño / cobertura Orinoquía)",
        "batallon_defecto": "Batallón de Infantería de Selva N.º 45 Próspero Pinzón (Inírida)",
        "fuerza_naval": "Fuerza Naval del Oriente (ríos Inírida, Guaviare y Orinoco)",
        "policia_depto": "Departamento de Policía Guainía (DEGUA)",
        "subregiones": {},
    },
    "Huila": {
        "division": "Quinta División del Ejército Nacional",
        "brigada_defecto": "Novena Brigada (BR9 - Sede: Neiva)",
        "batallon_defecto": "Batallón de Infantería N.º 26 Cacique Pigoanza / Batallón de Alta Montaña N.º 9",
        "fuerza_naval": "No aplica",
        "policia_depto": "Departamento de Policía Huila (DEHUI) / Metropolitana de Neiva (MENEV)",
        "subregiones": {},
    },
    "La Guajira": {
        "division": "Primera División del Ejército Nacional",
        "brigada_defecto": "Décima Brigada (BR10) / Fuerza de Tarea de Armas Combinadas N.º 1 (Buenavista)",
        "batallon_defecto": "Batallón de Infantería Mecanizado N.º 6 Cartagena (Riohacha)",
        "fuerza_naval": "Fuerza Naval del Caribe (Estación Guardacostas)",
        "policia_depto": "Departamento de Policía Guajira (DEGUAJ)",
        "subregiones": {},
    },
    "Magdalena": {
        "division": "Primera División del Ejército Nacional (Sede: Santa Marta)",
        "brigada_defecto": "Segunda Brigada (BR2)",
        "batallon_defecto": "Batallón de Infantería Mecanizado N.º 5 José María Córdova (Santa Marta) / Batallón de Alta Montaña N.º 6",
        "fuerza_naval": "Fuerza Naval del Caribe",
        "policia_depto": "Departamento de Policía Magdalena (DEMAG) / Metropolitana de Santa Marta (MESAN)",
        "subregiones": {},
    },
    "Quindío": {
        "division": "Quinta División del Ejército Nacional",
        "brigada_defecto": "Octava Brigada (BR8 - Sede: Armenia)",
        "batallon_defecto": "Batallón de Alta Montaña N.º 5 General Urbano Castellanos / Batallón de Ingenieros N.º 8",
        "fuerza_naval": "No aplica",
        "policia_depto": "Departamento de Policía Quindío (DEQUI)",
        "subregiones": {},
    },
    "Risaralda": {
        "division": "Quinta División del Ejército Nacional",
        "brigada_defecto": "Octava Brigada (BR8)",
        "batallon_defecto": "Batallón de Artillería N.º 8 Batalla de San Mateo (Pereira)",
        "fuerza_naval": "No aplica",
        "policia_depto": "Departamento de Policía Risaralda (DERIS) / Metropolitana de Pereira (MEPER)",
        "subregiones": {},
    },
    "San Andrés y Providencia": {
        "division": "Comando Específico de San Andrés y Providencia (CESYP - Armada Nacional)",
        "brigada_defecto": "Fuerza Naval del Caribe / Infantería de Marina",
        "batallon_defecto": "Batallón de Policía Naval Militar N.º 11",
        "fuerza_naval": "Comando Específico de San Andrés y Providencia (Armada Nacional)",
        "policia_depto": "Departamento de Policía San Andrés, Providencia y Santa Catalina (DESAP)",
        "subregiones": {},
    },
    "Santander": {
        "division": "Segunda División del Ejército Nacional (Sede: Bucaramanga)",
        "brigada_defecto": "Quinta Brigada (BR5 - Sede: Bucaramanga)",
        "batallon_defecto": "Batallón de Infantería N.º 14 Ricaurte / Batallón de Artillería Antiaérea N.º 2 Nueva Granada (Barrancabermeja)",
        "fuerza_naval": "Fuerza Naval del Caribe (eje fluvial río Magdalena - Barrancabermeja)",
        "policia_depto": "Departamento de Policía Santander (DESAN) / Metropolitana de Bucaramanga (MEBUC) / Magdalena Medio (DEMAM)",
        "subregiones": {},
    },
    "Sucre": {
        "division": "Primera División del Ejército Nacional / Armada Nacional (Montes de María)",
        "brigada_defecto": "Primera Brigada de Infantería de Marina (BIM1 - Sede: Corozal)",
        "batallon_defecto": "Batallón de Infantería de Marina N.º 14 / Batallón de Infantería de Marina N.º 13",
        "fuerza_naval": "Fuerza Naval del Caribe (Brigada de Infantería de Marina N.º 1)",
        "policia_depto": "Departamento de Policía Sucre (DESUC)",
        "subregiones": {},
    },
    "Tolima": {
        "division": "Quinta División del Ejército Nacional",
        "brigada_defecto": "Sexta Brigada (BR6 - Sede: Ibagué)",
        "batallon_defecto": "Batallón de Infantería N.º 18 Coronel Jaime Rooke / Batallón de Operaciones Terrestres N.º 18 (Sur del Tolima)",
        "fuerza_naval": "No aplica",
        "policia_depto": "Departamento de Policía Tolima (DETOL) / Metropolitana de Ibagué (METIB)",
        "subregiones": {},
    },
    "Vaupés": {
        "division": "Cuarta División del Ejército Nacional",
        "brigada_defecto": "Trigésima Primera Brigada de Selva (BR31 - Sede: Mitú)",
        "batallon_defecto": "Batallón de Infantería de Selva N.º 30 / Batallón de Selva N.º 52",
        "fuerza_naval": "Apoyo fluvial en cuenca del río Vaupés",
        "policia_depto": "Departamento de Policía Vaupés (DEVAU)",
        "subregiones": {},
    },
    "Vichada": {
        "division": "Octava División del Ejército Nacional",
        "brigada_defecto": "Vigésima Octava Brigada de Selva (BR28 - Sede: Puerto Carreño)",
        "batallon_defecto": "Batallón de Infantería de Selva N.º 43 Efraín Rojas Acevedo",
        "fuerza_naval": "Fuerza Naval del Oriente (ríos Orinoco, Meta y Vichada)",
        "policia_depto": "Departamento de Policía Vichada (DEVIC)",
        "subregiones": {},
    },
}

# Puntos representativos de brigadas/divisiones para la capa de jurisdicción en el mapa
ZONAS_JURISDICCION_MAPA: List[Dict[str, Any]] = [
    {
        "unidad": "Tercera División - BR29 / CECAU",
        "departamento": "Cauca",
        "lat": 2.48,
        "lon": -76.75,
        "radio_m": 65000,
        "policia": "DECAU",
        "detalle": "Cubre centro, norte y cañón del Micay (Cauca). Alta concurrencia militar-policial.",
    },
    {
        "unidad": "Tercera División - BR3",
        "departamento": "Valle del Cauca",
        "lat": 3.45,
        "lon": -76.55,
        "radio_m": 55000,
        "policia": "DEVAL / MECAL",
        "detalle": "Jurisdicción Valle del Cauca y sur del área metropolitana de Cali (Jamundí).",
    },
    {
        "unidad": "Segunda División - BR30 / FT Vulcano",
        "departamento": "Norte de Santander",
        "lat": 8.45,
        "lon": -73.02,
        "radio_m": 60000,
        "policia": "DENOR / MECUC",
        "detalle": "Subregión del Catatumbo y área metropolitana de Cúcuta.",
    },
    {
        "unidad": "Octava División - BR18 / FT Quirón",
        "departamento": "Arauca",
        "lat": 6.76,
        "lon": -71.45,
        "radio_m": 65000,
        "policia": "DEARA",
        "detalle": "Departamento de Arauca y protección de infraestructura energética/fronteriza.",
    },
    {
        "unidad": "Séptima División - BR15 / FTC Titán",
        "departamento": "Chocó",
        "lat": 5.45,
        "lon": -76.68,
        "radio_m": 70000,
        "policia": "DECHO",
        "detalle": "Eje fluvial Atrato–San Juan y corredor Quibdó–Carmen de Atrato.",
    },
    {
        "unidad": "Séptima División - BR11 / BR14",
        "departamento": "Antioquia",
        "lat": 7.38,
        "lon": -75.18,
        "radio_m": 68000,
        "policia": "DEANT",
        "detalle": "Bajo Cauca, Norte y Nordeste antioqueño; transición con FTC Marte en Sur de Bolívar.",
    },
    {
        "unidad": "Tercera División - BR23 / FTC Hércules",
        "departamento": "Nariño",
        "lat": 1.62,
        "lon": -78.15,
        "radio_m": 62000,
        "policia": "DENAR",
        "detalle": "Pacífico nariñense y cordillera occidental; concurrencia con Armada Nacional (BIM4).",
    },
    {
        "unidad": "Cuarta División - BR22 / BR7 / FTC Omega",
        "departamento": "Guaviare",
        "lat": 2.45,
        "lon": -73.15,
        "radio_m": 75000,
        "policia": "DEGUV / DEMET",
        "detalle": "Sur del Meta y Guaviare en zonas selváticas y ejes fluviales.",
    },
]


def obtener_responsabilidad_territorial(
    departamento: str,
    municipio: str,
    vereda_corregimiento: str = "",
) -> Dict[str, Any]:
    """Determina la jurisdicción militar, policial y el posible traslape de competencias."""
    depto_cfg = JURISDICCION_POR_DEPARTAMENTO.get(departamento)

    if not depto_cfg:
        return {
            "division_militar": "Comando General de las Fuerzas Militares (jurisdicción regional asignada)",
            "brigada_militar": f"Brigada Territorial con cobertura en {departamento}",
            "batallon_militar": f"Batallón de Infantería / Operaciones Terrestres de área ({municipio})",
            "fuerza_naval": "No aplica / apoyo fluvial según cuenca",
            "comando_policia": f"Departamento de Policía {departamento}",
            "distrito_policia": f"Distrito de Policía jurisdiccional de {municipio}",
            "estacion_policia": f"Estación de Policía {municipio}",
            "traslape_competencias": True,
            "nivel_traslape": "Moderado",
            "instituciones_concurrentes": ["Ejército Nacional", "Policía Nacional"],
            "analisis_traslape": (
                "Concurrencia ordinaria entre Policía Nacional (seguridad urbana y cabecera municipal) "
                "y Ejército Nacional (control territorial en zona rural)."
            ),
        }

    sub = depto_cfg.get("subregiones", {}).get(municipio)
    if sub:
        hay_traslape, nivel, instituciones, descripcion = sub["traslape"]
        estacion = sub["estacion"]
        if vereda_corregimiento and vereda_corregimiento not in estacion and "Rural" not in vereda_corregimiento:
            estacion = f"{estacion} (cobertura sobre {vereda_corregimiento})"
        return {
            "division_militar": depto_cfg["division"],
            "brigada_militar": sub["brigada"],
            "batallon_militar": sub["batallon"],
            "fuerza_naval": depto_cfg["fuerza_naval"],
            "comando_policia": depto_cfg["policia_depto"],
            "distrito_policia": sub["distrito"],
            "estacion_policia": estacion,
            "traslape_competencias": hay_traslape,
            "nivel_traslape": nivel,
            "instituciones_concurrentes": instituciones,
            "analisis_traslape": descripcion,
        }

    return {
        "division_militar": depto_cfg["division"],
        "brigada_militar": depto_cfg["brigada_defecto"],
        "batallon_militar": depto_cfg["batallon_defecto"],
        "fuerza_naval": depto_cfg["fuerza_naval"],
        "comando_policia": depto_cfg["policia_depto"],
        "distrito_policia": f"Distrito de Policía jurisdiccional de {municipio}",
        "estacion_policia": f"Estación de Policía {municipio}",
        "traslape_competencias": True,
        "nivel_traslape": "Moderado",
        "instituciones_concurrentes": ["Ejército Nacional", "Policía Nacional"],
        "analisis_traslape": (
            f"Concurrencia funcional en {municipio} ({departamento}) entre la unidad táctica del Ejército "
            f"({depto_cfg['brigada_defecto']}) en áreas rurales y la Estación de Policía ({depto_cfg['policia_depto']}) "
            "en cabecera urbana y corregimientos."
        ),
    }


def resumen_jurisdicciones_departamentos() -> Dict[str, Dict[str, str]]:
    """Retorna la jurisdicción militar y policial resumida para los 32 departamentos y Bogotá D.C."""
    return {
        depto: {
            "division": cfg["division"],
            "brigada": cfg["brigada_defecto"],
            "batallon": cfg["batallon_defecto"],
            "fuerza_naval": cfg["fuerza_naval"],
            "policia": cfg["policia_depto"],
        }
        for depto, cfg in JURISDICCION_POR_DEPARTAMENTO.items()
    }
