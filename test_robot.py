"""Pruebas del ROBOT de datos (build_listings.py) — los errores que encontró la auditoría del 2026-11-11.
No toca internet: propiedades de ejemplo armadas a mano con la misma forma que manda RE/MAX.

Uso: python test_robot.py
"""
from __future__ import annotations

import sys

import build_listings as R


def item(**kw):
    base = {"slug": "x", "type": {"value": "casa"}, "operation": {"value": "sale"}, "price": 150000,
            "currency": {"value": "USD"}, "bedrooms": 3, "bathrooms": 2, "geoLabel": "Pocitos, Montevideo, Montevideo",
            "photos": [], "associate": {}, "listingStatus": {"value": "active"}, "title": "Casa linda", "entrepreneurship": False}
    base.update(kw)
    return base


def ficha(**kw):
    base = {"dimensionCovered": 100, "dimensionTotalBuilt": 120, "dimensionLand": 300, "dimensionSemicovered": 0,
            "dimensionUncovered": 0, "parkingSpaces": 0, "toilets": 0, "description": "", "displayAddress": "Lecocq 1500",
            "location": {"coordinates": [-56.15, -34.91]}, "conditions": []}
    base.update(kw)
    return base


# ---------------- 1 y 2: rescate de las que vienen sin zona ----------------
ZONAS = [item(slug="a", geoLabel="Santa Ana, Colonia, Colonia"), item(slug="b", geoLabel="Maroñas, Montevideo, Montevideo"),
         item(slug="c", geoLabel="Flor de Maroñas, Montevideo, Montevideo"), item(slug="d", geoLabel="Canelones, Canelones, Canelones"),
         item(slug="e", geoLabel="Montes, Canelones, Canelones"), item(slug="f", geoLabel="Villa Serrana, Lavalleja, Lavalleja")]
COORDS = {"a": (-34.4, -57.9), "b": (-34.85, -56.15), "c": (-34.845, -56.14), "d": (-34.52, -56.28), "e": (-34.5, -55.56),
          "f": (-34.32, -54.98)}


def coords_de(prop):
    return COORDS.get(prop.get("slug"))


def rescatar(sin_zona, fichas):
    listado = ZONAS + sin_zona
    return R.rescatar_sin_zona(listado, list(ZONAS), lambda slug: fichas.get(slug), coords_de)


def caso_rescata_propiedades_de_todo_el_pais():
    nuevas = [item(slug="col", geoLabel="", title="Casa 2 dormitorios en Santa Ana"),
              item(slug="lav", geoLabel="", title="Campo en Villa Serrana vertientes")]
    fichas = {"col": {"location": {"coordinates": [-57.89, -34.41]}}, "lav": {"location": {"coordinates": [-54.99, -34.33]}}}
    res = {it["slug"]: it["geoLabel"] for it in rescatar(nuevas, fichas)}
    assert "col" in res and R._depto(res["col"]) == "Colonia" and R._barrio(res["col"]) == "Santa Ana", f"Colonia: {res}"
    assert "lav" in res and R._depto(res["lav"]) == "Lavalleja", f"Lavalleja: {res}"


def caso_no_rescata_lo_que_cae_fuera_de_uruguay():
    nuevas = [item(slug="mar", geoLabel="", title="Casa en Neptunia")]
    res = rescatar(nuevas, {"mar": {"location": {"coordinates": [-52.4, -41.7]}}})
    assert not any(it["slug"] == "mar" for it in res), "coordenadas en el mar: no se rescata"


def caso_elige_el_barrio_mas_largo_y_no_un_departamento():
    nuevas = [item(slug="fm", geoLabel="", title="Venta casa 3 dormitorios garage en Flor de Maroñas"),
              item(slug="mo", geoLabel="", title="Casa en venta 3 dormitorios en Montes Canelones")]
    fichas = {"fm": {"location": {"coordinates": [-56.14, -34.846]}}, "mo": {"location": {"coordinates": [-55.56, -34.5]}}}
    res = {it["slug"]: it["geoLabel"] for it in rescatar(nuevas, fichas)}
    assert R._barrio(res["fm"]) == "Flor de Maroñas", f"Flor de Maroñas, no Maroñas: {res['fm']}"
    assert R._barrio(res["mo"]) == "Montes", f"Montes, no Canelones (que es el departamento): {res['mo']}"


def caso_usa_la_lista_de_barrios_de_la_app():
    """Si ninguna propiedad de hoy está cargada como 'Flor de Maroñas', igual se reconoce: el robot conoce la lista
    de barrios de la app (barrios.js)."""
    zonas = [z for z in ZONAS if z["slug"] != "c"]          # sin ninguna "Flor de Maroñas" en los datos
    nueva = [item(slug="fm", geoLabel="", title="Venta casa 3 dormitorios en Flor de Maroñas")]
    res = R.rescatar_sin_zona(zonas + nueva, list(zonas), lambda s: {"location": {"coordinates": [-56.14, -34.846]}}, coords_de,
                              R.barrios_conocidos())
    assert res and R._sin_acentos(R._barrio(res[0]["geoLabel"])) == "flor de maronas", f"Flor de Maroñas: {res and res[0]['geoLabel']}"
    assert R._depto(res[0]["geoLabel"]) == "Montevideo"
    bc = R.barrios_conocidos()
    assert bc.get("flor de maronas", (None, None))[1] == "Montevideo" and bc.get("solymar", (None, None))[1] == "Canelones", "barrio → departamento"


# ---------------- 3: emprendimientos ----------------
EMP = {"title": "The Corner", "description": "Edificio con cocheras disponibles para comprar", "displayAddress": "Ruta 10 (20000), Zona La Barra, Maldonado, Uruguay",
       "location": {"type": "Point", "coordinates": [-54.86, -34.91]}, "minBedrooms": 1, "maxBedrooms": 2, "minBathrooms": 1, "maxBathrooms": 2,
       "minToiletrooms": 0, "maxToiletrooms": 1, "minPrice": 259740.0, "maxPrice": 632700.0, "minCurrency": {"value": "USD"},
       "maxCurrency": {"value": "USD"}, "minParkingSpaces": 0, "maxParkingSpaces": 1, "minDimensionCovered": 60.0, "maxDimensionCovered": 108.0,
       "minDimensionSemicovered": 10.0, "maxDimensionSemicovered": 20.0, "minDimensionUncovered": 0, "maxDimensionUncovered": 0}


def caso_emprendimiento_usa_su_propia_ficha():
    assert R.url_ficha(item(slug="the-corner", entrepreneurship=True)).endswith("/entrepreneurships/findBySlug/the-corner")
    assert R.url_ficha(item(slug="casa-x")).endswith("/listings/findBySlug/casa-x")


def caso_emprendimiento_guarda_rangos():
    it = item(slug="the-corner", entrepreneurship=True, type={"value": "departamento_estandar"}, price=0, bedrooms=0, bathrooms=0)
    f = R._fila(it, EMP, 41.25)
    assert (f["dorm"], f["dorm_max"]) == (1, 2), f"dormitorios 1 a 2: {f['dorm']}, {f.get('dorm_max')}"
    assert (f["banos"], f["banos_max"]) == (1, 3), f"baños 1 a 3 (con toilette): {f['banos']}, {f.get('banos_max')}"
    assert (f["precio_usd"], f["precio_max_usd"]) == (259740, 632700), f"precio desde/hasta: {f['precio_usd']}, {f.get('precio_max_usd')}"
    assert f["direccion"].startswith("Ruta 10"), f"dirección: {f['direccion']}"
    assert f["cochera"] is True, "alguna unidad tiene cochera"
    assert f["estado"] == "a_estrenar" and f["detalle_ok"] is True
    assert f["m2_homog"] and f["m2_homog_max"] and f["m2_homog"] < f["m2_homog_max"], f"m² desde/hasta: {f['m2_homog']}, {f.get('m2_homog_max')}"


def caso_propiedad_comun_sin_rangos():
    f = R._fila(item(), ficha(), 41.25)
    assert f.get("dorm_max") is None and f.get("precio_max_usd") is None and f.get("banos_max") is None


# ---------------- 4: período de los temporarios ----------------
def caso_temporario_guarda_el_periodo():
    f = R._fila(item(operation={"value": "temporal"}), ficha(billingFrequency={"id": 6, "value": "fortnightly"}), 41.25)
    assert f["periodo"] == "fortnightly", f"período: {f.get('periodo')}"
    f2 = R._fila(item(operation={"value": "rent"}), ficha(billingFrequency=None), 41.25)
    assert f2["periodo"] is None


# ---------------- 5: hectáreas ----------------
def caso_hectareas_no_se_aplican_a_apartamentos():
    f = R._fila(item(type={"value": "departamento_penthouse"}, title="Penthouse en Veramansa, 15 hectáreas de parque"),
                ficha(dimensionLand=0, description="Complejo de 15 hectáreas"), 41.25)
    assert f["m2_padron"] == 0, f"un apto no se queda con las hectáreas del complejo: {f['m2_padron']}"


def caso_campo_grande_real_se_respeta():
    f = R._fila(item(type={"value": "campo"}, title="Campo en venta 948 hectáreas"), ficha(dimensionLand=9486470), 41.25)
    assert f["m2_padron"] == 9486470, f"el dato de RE/MAX (948,6 ha) es real: {f['m2_padron']}"
    g = R._fila(item(type={"value": "chacra"}, title="Chacra de 3 hectáreas"), ficha(dimensionLand=300000000), 41.25)
    assert g["m2_padron"] == 30000, f"dato inflado (3 ha → 300.000.000): se usa el texto: {g['m2_padron']}"


# ---------------- 6: cochera por texto ----------------
# Juan 2026-12-11: "fijate todas las combinaciones tanto para positivo como para negativo" (cochera, garaje,
# lugar para guardar el auto). Así escriben los agentes en las descripciones.
COCHERA_NO = [
    # negación ANTES
    "No tiene cochera.", "NO TIENE COCHERA", "no tiene garaje", "No tiene garage", "No cuenta con cochera",
    "No cuentan con garaje", "No posee cochera", "No incluye cochera", "No hay cochera", "No dispone de garaje",
    "Carece de cochera", "No ofrece cochera", "Sin garaje", "SIN COCHERA", "sin garage", "Sin cocheras",
    "No tiene lugar de cochera", "No tiene lugar para el auto", "No tiene espacio para guardar el auto",
    "No cuenta con estacionamiento", "Sin estacionamiento", "No tiene parking", "No se incluye cochera",
    "no tiene patio ni cochera", "Sin patio ni garaje", "No tiene ascensor ni cochera",
    "El edificio no tiene cocheras", "La unidad no posee cochera propia", "No tiene una cochera",
    # negación DESPUÉS
    "Cochera: No", "Cochera: no tiene", "Garaje: no", "Cocheras: 0", "Cochera: ninguna", "Cochera - no",
    "Cochera no incluida", "Garaje no incluido en el precio", "Cochera no tiene", "Cochera: NO posee",
    # menciones que no son de la propiedad
    "A metros del parking del shopping", "Fácil estacionamiento en la zona", "Estacionamiento para visitas",
    "Zona de estacionamiento tarifado", "Box de ducha y mampara", "Apto en edificio con portería",
    "Lugar para estacionar en la calle sin problema",
    # REALES (muestra de 150 fichas, 2026-12-11): cocheras que se venden APARTE
    "Cocheras disponibles desde U$S 22.000, garaje cerrado U$S 31.000, doble garaje U$S 47.000.",
    "con 19 garajes opcionales en planta baja y subsuelo. Opción de compra de garaje.",
    "ascensor en cada torre, cocheras, piscina, parrillero. Cocheras U$S 3.000.-",
    "- Garaje y bicicletero\n- Cocheras disponibles desde USD 29.000", "Opción garajes ( USD 19000 + 3% Ocupación)",
    "Venta Monoambiente con garaje en Cordón. Posibilidad de cochera desde usd 20.000",
    "Además, el edificio contará con servicio de valet parking", "puede también utilizarse como futuro parking.",
    "captar flujo vehicular y peatonal constante.", "Hoy funciona como cochera y lavadero de autos.",
    "Garaje individual: USD 25.000\nGaraje doble: USD 40.000", "Cocheras U$S 6.000.- cada una",
    "Garajes simples desde USD 19.405", "Cochera premium opcional. Enviame un mensaje",
    "COCHERAS:\n\nUS$ 18.000", "Precio de cocheras:\nSimples: U$S 24.000", "Consultar por garage.",
    "solárium; bike garaje; calefacción", "(se adiciona 50% de bonificación compras con garaje)", "espacio para guardar bicicletas (2 por unidad), cocheras disponibles.",
]
COCHERA_SI = [
    "Cochera para 2 autos", "Con cochera", "Tiene cochera", "Cuenta con garaje", "Garage techado",
    "cochera cubierta", "Cochera no techada", "Cocherita para un auto", "Incluye garaje", "Gge. para 1 auto",
    "Lugar para el auto", "Espacio para guardar el auto", "Lugar para 2 autos", "espacio para dos vehículos",
    "Estacionamiento propio", "Con estacionamiento", "Estacionamiento privado para 1 auto",
    "Parking propio", "Cuenta con lugar de estacionamiento", "Cochera en subsuelo",
    "Gastos comunes $ 4.000. Tiene cochera.", "No tiene gastos comunes. Cochera para 1 auto.",
    "Sin gastos comunes, con cochera", "Sin humedades. Garaje para dos autos",
    # REALES (muestra de 150 fichas, 2026-12-11)
    "Tiene entrada independiente, estacionamiento abierto para un vehículo, posee cerramiento",
    "Además, cuenta con entrada para varios autos.", "ENTRADA PARA VARIOS AUTOS.",
    "dispone de estacionamiento fuera del predio, con portón eléctrico",
    "También tiene un sector para estacionamientos de autos techado.",
    "capacidad para 8 personas y garage techado.", "2 garajes", "la propiedad cuenta con cochera individual",
    "área de parrillero con pérgola y garage con baño completo",
    "Garaje para 2 autos\nPrecio: USD 150.000", "Casa con cochera, ideal familia, USD 210.000",
    "terreno de 400m2, entrada para vehículo.", "Entrada para coches, y espacio amplio",
    "dispone de estacionamiento para varios vehículos", "parque con piscina (opcional) y lugar para guardar 2 autos.",
]


def caso_cochera_por_texto_sin_falsos_positivos():
    no = ["Posibilidad de alquilar cochera en el edificio", "Cocheras disponibles desde USD 25.000",
          "Hoy funciona como cochera", "Sin cochera", "Cochera opcional", "Se vende cochera aparte",
          # Juan 2026-12-11 (Pocitos, 26 de Marzo): "No tiene cochera." la marcaba CON cochera
          "Gastos comunes $ 4.000\nNo tiene cochera.", "No cuenta con garaje", "No posee cochera", "No hay garage",
          "El edificio no tiene cocheras"]
    si = ["Garaje para 2 autos", "Casa con cochera techada", "Apartamento con garage", "Incluye cochera"]
    no += COCHERA_NO
    si += COCHERA_SI
    malos = [("debería ser NO", t) for t in no if R._dice_cochera(t) is not False]
    malos += [("debería ser SÍ", t) for t in si if R._dice_cochera(t) is not True]
    assert not malos, "cochera mal leída:\n" + "\n".join(f"  {q}: {t!r}" for q, t in malos)
    assert R._fila(item(), ficha(parkingSpaces=1, description="Posibilidad de alquilar cochera"), 41.25)["cochera"] is True, "RE/MAX dice 1 lugar: manda"


# Juan 2026-12-11: "lo relevante es si en las características pusieron cochera o no". Si la descripción dice
# otra cosa, NO se cambia el dato: se guarda la frase (cochera_duda) y la app la muestra con "⚠ Cochera dudosa".
ENTRADA_VEH_SI = ["Tiene entrada vehicular, áreas verdes", "con entrada vehicular al patio", "entrada para vehículo",
                  "acceso vehicular al interior del padrón", "acceso vehicular para camioneta doble altura",
                  "local dep. c/oficina ingreso vehículo", "con acceso para vehículos", "Entrada de vehículos por el fondo",
                  "portón vehicular", "Entrada vehícular", "ENTRADA VEHICULAR"]
ENTRADA_VEH_NO = ["fácil acceso vehicular y excelente potencial", "con accesos peatonales y vehiculares controlados",
                  "captar flujo vehicular y peatonal", "tránsito peatonal y vehicular", "Acceso vehicular controlado 24 hs"]


def caso_entrada_vehicular_es_duda():
    malos = [t for t in ENTRADA_VEH_SI if R.cochera_en_texto(t)[0] != "si"]
    malos += [t for t in ENTRADA_VEH_NO if R.cochera_en_texto(t)[0] is not None]
    assert not malos, f"entrada vehicular mal leída: {malos}"


def caso_manda_caracteristicas_y_la_descripcion_queda_como_duda():
    f = R._fila(item(), ficha(parkingSpaces=0, description="Gastos comunes $ 4.000\nNo tiene cochera."), 41.25)
    assert f["cochera"] is False and not f.get("cochera_duda"), f"coinciden (0 y 'no tiene'): sin duda: {f.get('cochera_duda')}"
    f = R._fila(item(), ficha(parkingSpaces=0, description="Casa linda. Lugar para 2 autos con portón."), 41.25)
    assert f["cochera"] is False, "características dice 0: manda"
    assert "Lugar para 2 autos" in (f.get("cochera_duda") or ""), f"queda la frase para mostrar: {f.get('cochera_duda')}"
    f = R._fila(item(), ficha(parkingSpaces=1, description="Muy luminoso. No tiene cochera. Gastos bajos."), 41.25)
    assert f["cochera"] is True and "No tiene cochera" in (f.get("cochera_duda") or ""), f"al revés también: {f}"
    f = R._fila(item(), ficha(parkingSpaces=1, description="Garaje para 2 autos"), 41.25)
    assert f["cochera"] is True and not f.get("cochera_duda"), "coinciden: sin duda"
    f = R._fila(item(), ficha(parkingSpaces=0, description="Tiene entrada vehicular y fondo."), 41.25)
    assert f["cochera"] is False and "entrada vehicular" in (f.get("cochera_duda") or "").lower()
    assert "cochera_duda" in R.CAMPOS_FICHA, "la duda viaja con la ficha (cuando hoy no se pidió, sale de ayer)"


# ---------------- 8: datos absurdos → "falta dato" ----------------
def caso_datos_absurdos_quedan_como_falta_dato():
    mono = R._fila(item(type={"value": "departamento_monoambiente"}), ficha(dimensionCovered=32780, dimensionTotalBuilt=42990), 41.25)
    assert mono["m2_homog"] is None and mono["m2_total"] is None, f"monoambiente de 32.780 m²: dato roto → vacío ({mono['m2_homog']}, {mono['m2_total']})"
    barato = R._fila(item(price=146.9), ficha(), 41.25)
    assert barato["precio_usd"] is None, "venta a USD 146,9: dato roto → sin precio"
    alq = R._fila(item(operation={"value": "rent"}, price=3), ficha(), 41.25)
    assert alq["precio_usd"] is None, "alquiler de USD 3: dato roto"
    cero = R._fila(item(price=0), ficha(), 41.25)
    assert cero["precio"] is None and cero["precio_usd"] is None, "precio 0 (Consultar) = sin precio"
    mar = R._fila(item(), ficha(location={"coordinates": [-52.4, -41.7]}), 41.25)
    assert mar["lat"] is None and mar["lng"] is None, "coordenadas en el mar: sin ubicación"
    casa0 = R._fila(item(), ficha(dimensionCovered=0, dimensionTotalBuilt=0, dimensionLand=0), 41.25)
    assert casa0["m2_homog"] is None, "casa con todo en 0: falta el dato (no son 0 m²)"
    terr = R._fila(item(type={"value": "terrenos_y_lotes"}), ficha(dimensionCovered=0, dimensionTotalBuilt=0, dimensionLand=500), 41.25)
    assert terr["m2_homog"] == 0, "un terreno sí tiene 0 m² construidos"
    normal = R._fila(item(), ficha(), 41.25)
    assert normal["m2_homog"] and normal["precio_usd"] == 150000 and normal["lat"] is not None, "lo normal no se toca"


# ---------------- m² reales (Juan 2026-11-11: los filtros usan metros REALES, no homogeneizados) ----------------
def caso_guarda_los_m2_construidos_reales():
    pde = R._fila(item(), ficha(dimensionCovered=204, dimensionTotalBuilt=204, dimensionLand=1657, dimensionUncovered=0), 41.25)
    assert pde["m2_cub"] == 204, f"casa de Punta del Este: 204 m² construidos reales: {pde.get('m2_cub')}"
    lag = R._fila(item(), ficha(dimensionCovered=97, dimensionSemicovered=14, dimensionTotalBuilt=111, dimensionLand=388), 41.25)
    assert lag["m2_cub"] == 111, f"Lagomar: 97 cubiertos + 14 semicubiertos = 111: {lag.get('m2_cub')}"
    apto = R._fila(item(type={"value": "departamento_estandar"}), ficha(dimensionCovered=62, dimensionSemicovered=4.8, dimensionTotalBuilt=66.8, dimensionLand=0), 41.25)
    assert apto["m2_cub"] == 66.8, f"apto: 62 + 4,8 = 66,8: {apto.get('m2_cub')}"
    vacia = R._fila(item(), ficha(dimensionCovered=0, dimensionSemicovered=0, dimensionTotalBuilt=0, dimensionLand=0), 41.25)
    assert vacia["m2_cub"] is None, "casa sin m²: falta el dato"
    it = item(slug="the-corner", entrepreneurship=True, type={"value": "departamento_estandar"}, price=0, bedrooms=0, bathrooms=0)
    emp = R._fila(it, EMP, 41.25)
    assert (emp["m2_cub"], emp["m2_cub_max"]) == (70, 128), f"emprendimiento: 60+10 a 108+20: {emp.get('m2_cub')}, {emp.get('m2_cub_max')}"


def caso_padron_de_complejo_es_dato_dudoso():
    """Pando: 'alquiler 1 dormitorio en complejo cerrado', 53 m² construidos y 812 de terreno (el del complejo entero)."""
    f = R._fila(item(title="Alquiler 1 dormitorio en complejo cerrado en Pando"),
                ficha(dimensionCovered=53, dimensionLand=812, description="Casa en complejo cerrado"), 41.25)
    assert not f["m2_padron"], f"el terreno es del complejo, no de la unidad → falta el dato: {f['m2_padron']}"
    casa = R._fila(item(title="Casa con gran jardín"), ficha(dimensionCovered=204, dimensionLand=1657), 41.25)
    assert casa["m2_padron"] == 1657, "una casa común con terreno grande se respeta"
    bp = R._fila(item(title="Casa en barrio privado San Rafael"), ficha(dimensionCovered=132, dimensionLand=930), 41.25)
    assert bp["m2_padron"] == 930, "barrio privado: el lote es de la casa"


# ---------------- gastos comunes absurdos → vacíos (Juan 2026-11-11) ----------------
def caso_gastos_absurdos_quedan_vacios():
    def g(op, precio, gastos, moneda):
        f = R._fila(item(operation={"value": op}, price=precio, type={"value": "departamento_estandar"}),
                    ficha(expensesPrice=gastos, expensesCurrency={"value": moneda}), 40.0)
        return f["gastos_usd"]
    assert g("sale", 60000, 4000, "USD") is None, "USD 4.000 por mes en un apto de USD 60.000: absurdo"
    assert g("rent", 1200, 5000, "USD") is None, "gastos de USD 5.000 en un alquiler de USD 1.200: absurdo"
    assert g("sale", 150000, 1, "UYU") is None, "1 peso de gastos: es relleno"
    assert g("sale", 150000, 250, "UYU") is None, "250 pesos: relleno"
    assert g("sale", 1290000, 55000, "UYU") == 1375, "torre de lujo (USD 1,29 millones) con $ 55.000: real"
    assert g("sale", 150000, 6000, "UYU") == 150, "lo normal no se toca"
    assert g("rent", 800, 9000, "UYU") == 225, "alquiler normal no se toca"
    f = R._fila(item(price=60000, type={"value": "departamento_estandar"}), ficha(expensesPrice=4000, expensesCurrency={"value": "USD"}), 40.0)
    assert f["gastos"] is None and f["gastos_moneda"] == "", "sin rastros del dato roto"


# ---------------- historial de reservadas / en negociación / cerradas (Juan 2026-11-11) ----------------
def fila_h(slug, est, precio=150000):
    return {"slug": slug, "estado_pub": est, "operacion": "sale", "tipo": "casa", "barrio": "Pocitos", "depto": "Montevideo",
            "precio": precio, "moneda": "USD", "precio_usd": precio, "m2_homog": 100, "m2_cub": 90, "dorm": 3, "banos": 2,
            "cochera": True, "estado": "usada", "direccion": "Lecocq 1500", "foto": "x.jpg", "agente": "Ana"}


def caso_historial_guarda_las_reservadas():
    h = R.actualizar_historial({}, [fila_h("a", "reserved"), fila_h("b", "negotiation"), fila_h("c", "active")], "2026-11-11")
    assert set(h) == {"a", "b"}, f"se guardan las reservadas y en negociación (no las disponibles): {set(h)}"
    assert h["a"]["desde"] == "2026-11-11" and h["a"]["precio_usd"] == 150000 and h["a"]["m2_homog"] == 100
    assert "foto" not in h["a"] and "agente" not in h["a"], "solo lo necesario para comparar (archivo liviano)"
    for k in ("m2_padron", "m2_total", "gastos_usd", "lat", "lng", "periodo", "renta", "multiunidad"):
        assert k in h["a"], f"dato útil para analizar precios guardado: {k}"
    assert h["a"]["precio_al_reservar"] == 150000
    h = R.actualizar_historial(h, [fila_h("a", "reserved", 145000), fila_h("b", "negotiation")], "2026-11-20")
    assert h["a"]["desde"] == "2026-11-11" and h["a"]["visto"] == "2026-11-20" and h["a"]["precio_usd"] == 145000, "se actualiza, conserva desde cuándo"
    assert h["a"]["precio_al_reservar"] == 150000, "queda el precio con el que se reservó (bajó 5.000 en la negociación)"


def caso_historial_reserva_caida_se_borra():
    h = R.actualizar_historial({}, [fila_h("a", "reserved")], "2026-11-11")
    h = R.actualizar_historial(h, [fila_h("a", "active")], "2026-11-12")
    assert "a" not in h, "volvió a estar disponible: la reserva se cayó, ese precio no se concretó"


def caso_historial_marca_cerrada_si_deja_de_publicarse():
    h = R.actualizar_historial({}, [fila_h("a", "reserved"), fila_h("b", "negotiation")], "2026-11-11")
    h = R.actualizar_historial(h, [fila_h("b", "negotiation")], "2026-12-01")
    assert h["a"]["cerrada"] == "2026-12-01", "desapareció estando reservada → cerrada (venta/alquiler concretado)"
    h = R.actualizar_historial(h, [fila_h("b", "negotiation")], "2026-12-05")
    assert h["a"]["cerrada"] == "2026-12-01", "la fecha de cierre no se pisa"
    assert "cerrada" not in h["b"]


def caso_historial_descarta_lo_muy_viejo():
    h = {"viejo": dict(R._para_historial(fila_h("viejo", "reserved")), desde="2022-01-01", visto="2022-02-01", cerrada="2022-02-02")}
    h = R.actualizar_historial(h, [], "2026-11-11")
    assert "viejo" not in h, "más de 3 años: ya no sirve de referencia"


# ---------------- patio deducido para el ANÁLISIS (Juan 2026-11-12) ----------------
def caso_patio_se_deduce_siempre_para_analizar():
    """RE/MAX manda 'descubierto' en 0 cuando el agente no lo completa. Si el terreno (o el total en un apto) da para
    más que lo construido, ese resto ES patio/jardín: la cuenta se hace siempre (solo para analizar, no para filtrar)."""
    pde = R._fila(item(), ficha(dimensionCovered=204, dimensionTotalBuilt=204, dimensionLand=1657, dimensionUncovered=0), 41.25)
    assert pde["m2_homog"] == 495 and pde["m2_cub"] == 204, f"Punta del Este: patio 1.453 ponderado → 495 (filtro sigue 204): {pde['m2_homog']}, {pde['m2_cub']}"
    ph = R._fila(item(), ficha(dimensionCovered=115, dimensionTotalBuilt=115, dimensionLand=495, dimensionUncovered=0), 41.25)
    assert ph["m2_homog"] == 191, f"Playa Hermosa: 115 + 380 ponderado = 191: {ph['m2_homog']}"
    lag = R._fila(item(), ficha(dimensionCovered=97, dimensionSemicovered=14, dimensionTotalBuilt=111, dimensionLand=388, dimensionUncovered=0), 41.25)
    assert lag["m2_homog"] == 164, f"Lagomar: 97 + 14·0,4 + 277 ponderado = 164: {lag['m2_homog']}"
    real = R._fila(item(), ficha(dimensionCovered=100, dimensionLand=600, dimensionUncovered=150), 41.25)
    assert real["m2_homog"] == 100 + round(150 * 0.22), f"si el agente cargó el patio, se usa ese: {real['m2_homog']}"
    pando = R._fila(item(title="Alquiler 1 dormitorio en complejo cerrado"), ficha(dimensionCovered=53, dimensionTotalBuilt=53, dimensionLand=812,
                    dimensionUncovered=0, description="Casa en complejo cerrado"), 41.25)
    assert pando["m2_homog"] == 53, f"complejo: el terreno es de todos, no hay patio propio que sumar: {pando['m2_homog']}"
    terraza = R._fila(item(type={"value": "departamento_estandar"}), ficha(dimensionCovered=80, dimensionTotalBuilt=100, dimensionLand=0, dimensionUncovered=0), 41.25)
    assert terraza["m2_homog"] == 80 + round(20 * 0.25), f"apto: total − construido = terraza/balcón: {terraza['m2_homog']}"
    edificio = R._fila(item(type={"value": "departamento_estandar"}), ficha(dimensionCovered=62, dimensionTotalBuilt=62, dimensionLand=500, dimensionUncovered=0), 41.25)
    assert edificio["m2_homog"] == 62, f"apto con padrón grande (es del edificio entero): el padrón NO suma patio: {edificio['m2_homog']}"


# ---------------- repetidos ----------------
def caso_sin_repetidos():
    filas = [{"slug": "a", "n": 1}, {"slug": "b"}, {"slug": "a", "n": 2}]
    out = R.sin_repetidos(filas)
    assert [f["slug"] for f in out] == ["a", "b"] and out[0]["n"] == 1



# ---------------- RE/MAX bloquea a los robots (2026-11-14): plan B con navegador ----------------
def _con_red_falsa(directo, navegador_resp):
    """Arma un robot con la red simulada: `directo` = lo que pasa al pedir directo; el navegador devuelve navegador_resp."""
    import urllib.error
    llamadas = {"directo": 0, "abrir": 0, "navegador": 0}

    def fake_directo(url, timeout):
        llamadas["directo"] += 1
        if isinstance(directo, int):
            raise urllib.error.HTTPError(url, directo, "x", None, None)
        return directo

    def fake_abrir():
        llamadas["abrir"] += 1

        def nav(url, timeout):
            llamadas["navegador"] += 1
            return navegador_resp
        R._NAVEGADOR = nav

    R._NAVEGADOR = None
    R._http_json_directo, R._abrir_navegador = fake_directo, fake_abrir
    return llamadas


def caso_si_remax_rechaza_sigue_con_navegador():
    orig = (R._http_json_directo, R._abrir_navegador)
    try:
        ll = _con_red_falsa(403, {"data": "ok"})
        assert R._http_json(R.LIST_EP + "?page=1") == {"data": "ok"}, "con 403 sigue por el navegador"
        assert R._http_json(R.LIST_EP + "?page=2") == {"data": "ok"}
        assert ll == {"directo": 1, "abrir": 1, "navegador": 2}, f"el navegador se abre UNA vez y después no reintenta directo: {ll}"
    finally:
        R._http_json_directo, R._abrir_navegador = orig
        R._NAVEGADOR = None


def caso_si_remax_deja_pasar_no_abre_navegador():
    orig = (R._http_json_directo, R._abrir_navegador)
    try:
        ll = _con_red_falsa({"data": "directo"}, None)
        assert R._http_json("https://x/1") == {"data": "directo"}
        assert ll["abrir"] == 0, "si el pedido directo anda, no se abre ningún navegador (más rápido y liviano)"
    finally:
        R._http_json_directo, R._abrir_navegador = orig
        R._NAVEGADOR = None


def caso_otros_errores_no_abren_navegador():
    import urllib.error
    orig = (R._http_json_directo, R._abrir_navegador)
    try:
        ll = _con_red_falsa(500, None)
        try:
            R._http_json("https://x/1")
            assert False, "un error que no es 'prohibido' se informa igual que antes"
        except urllib.error.HTTPError as e:
            assert e.code == 500
        assert ll["abrir"] == 0
    finally:
        R._http_json_directo, R._abrir_navegador = orig
        R._NAVEGADOR = None



# ---------------- RE/MAX cierra la API con llave (401, 2026-12-21): se leen las PÁGINAS públicas ----------------
# Decisión de Juan 2026-12-22: "leer las páginas, como una persona". La web trae adentro (script "ng-state") la
# MISMA respuesta que daba la API, así que el resto del robot no cambia.
def caso_401_tambien_sigue_con_navegador():
    orig = (R._http_json_directo, R._abrir_navegador)
    try:
        ll = _con_red_falsa(401, {"data": "ok"})
        assert R._http_json(R.LIST_EP + "?page=0") == {"data": "ok"}
        assert ll["abrir"] == 1, "con 401 (pide llave) también sigue por las páginas"
    finally:
        R._http_json_directo, R._abrir_navegador = orig
        R._NAVEGADOR = None


def caso_el_dolar_no_pasa_por_el_navegador():
    orig = (R._http_json_directo, R._abrir_navegador)
    try:
        ll = _con_red_falsa({"venta": 40}, {"data": "remax"})
        R._abrir_navegador()   # ya abierto por RE/MAX
        assert R._http_json("https://uy.dolarapi.com/v1/cotizaciones/usd") == {"venta": 40}
        assert ll["navegador"] == 0, "lo que no es de RE/MAX va directo"
    finally:
        R._http_json_directo, R._abrir_navegador = orig
        R._NAVEGADOR = None


def caso_cada_pedido_tiene_su_pagina_publica():
    w = R.REMAX_WEB
    assert R._pagina_web(R.LIST_EP + "?page=7&pageSize=100&sort=-createdAt") == \
        (w + "listings/buy?page=7&in:operationId=1,2,3", "/listings/findAllWithEntrepreneurships")
    assert R._pagina_web(R.DET_EP + "casa-linda") == (w + "listings/casa-linda", "/listings/findBySlug/casa-linda")
    assert R._pagina_web(R.ENT_DET_EP + "torre-x") == (w + "emprendimientos/torre-x", "/entrepreneurships/findBySlug/torre-x")
    assert R._pagina_web("https://uy.dolarapi.com/v1/cotizaciones/usd") == (None, None)


def caso_lee_la_respuesta_escondida_en_la_pagina():
    import json
    estado = {"1": {"u": "https://api-ar.redremax.com/remaxweb-uy/api/operations/findAll", "s": 200, "b": {"x": 1}},
              "2": {"u": R.LIST_EP + "?page=0&pageSize=24", "s": 200, "b": {"data": {"data": [{"slug": "a"}]}}},
              "3": {"u": R.DET_EP + "rota", "s": 404, "b": None}}
    html = '<html><script id="ng-state" type="application/json">' + json.dumps(estado) + '</script></html>'
    assert R.respuesta_en_estado(html, "/listings/findAllWithEntrepreneurships") == {"data": {"data": [{"slug": "a"}]}}
    assert R.respuesta_en_estado(html, "/listings/findBySlug/rota") is None, "si RE/MAX contestó error, no hay datos"
    assert R.respuesta_en_estado("<html>guardia anti-robots</html>", "/listings/") is None
    # la ficha trae también otras cosas con una dirección parecida (ej. similares): se toma la EXACTA
    estado2 = {"1": {"u": R.DET_EP + "casa/similars?page=0", "s": 200, "b": {"data": [{"slug": "otra"}]}},
               "2": {"u": R.DET_EP + "casa-2", "s": 200, "b": {"data": {"slug": "casa-2"}}},
               "3": {"u": R.DET_EP + "casa", "s": 200, "b": {"data": {"slug": "casa"}}}}
    html2 = '<script id="ng-state">' + json.dumps(estado2) + '</script>'
    assert R.respuesta_en_estado(html2, "/listings/findBySlug/casa") == {"data": {"slug": "casa"}}


def caso_ficha_con_forma_rara_queda_sin_ficha():
    orig = R._http_json
    try:
        R._http_json = lambda url, timeout=30.0: {"data": [{"slug": "otra"}]}
        assert R._fetch_ficha({"slug": "casa"}) is None, "si la ficha no es una ficha, se usa la de ayer (no rompe todo)"
        assert R._fetch_detalle("casa") is None
    finally:
        R._http_json = orig


def caso_listado_con_paginas_de_24_trae_todo():
    orig = R._get_pagina
    paginas = [[{"slug": "s%d" % i} for i in range(24)], [{"slug": "s%d" % i} for i in range(23, 47)],
               [{"slug": "t%d" % i} for i in range(10)]]
    pedidas = []
    try:
        R._get_pagina = lambda n: (pedidas.append(n) or (paginas[n] if n < len(paginas) else []))
        todo = R.bajar_listado(pausa=0)
        slugs = [it["slug"] for it in todo]
        assert len(slugs) == len(set(slugs)) == 57, f"sigue con páginas de 24 y no repite: {len(slugs)}"
        assert pedidas == [0, 1, 2], f"para en la última página (más corta): {pedidas}"
    finally:
        R._get_pagina = orig


def caso_por_las_paginas_pide_menos_fichas():
    try:
        R._NAVEGADOR = None
        assert R.cupo_fichas() == R.CUPO_FICHAS
        R._NAVEGADOR = lambda u, t: None
        assert R.cupo_fichas() == R.CUPO_FICHAS_WEB < R.CUPO_FICHAS, "por las páginas es más lento y más visible: menos fichas"
    finally:
        R._NAVEGADOR = None



# ---------------- Fichas: pedir pocas por día (RE/MAX corta después de ~680 seguidas, 2026-11-24) ----------------
def caso_sin_ficha_usa_la_de_ayer():
    """Si hoy no se pidió (o falló) la ficha, los datos de la ficha salen de ayer; lo del listado (precio, estado) es de hoy."""
    ayer = R._fila(item(slug="a", price=150000), ficha(dimensionCovered=100, parkingSpaces=1, expensesPrice=3000,
                                                       expensesCurrency={"value": "UYU"}, displayAddress="Lecocq 1500"), 40.0)
    assert ayer["detalle_ok"] and ayer["cochera"] is True and ayer["m2_cub"] == 100
    hoy = R._fila(item(slug="a", price=140000, listingStatus={"value": "reserved"}), None, 40.0)
    assert not hoy["detalle_ok"] and hoy["cochera"] is None
    R.completar_con_anterior(hoy, ayer)
    assert hoy["detalle_ok"] and hoy["cochera"] is True and hoy["m2_cub"] == 100 and hoy["gastos"] == 3000
    assert hoy["direccion"] == "Lecocq 1500" and hoy["estado"] == "usada"
    assert hoy["precio"] == 140000 and hoy["estado_pub"] == "reserved", "precio y estado: los de HOY"


def caso_sin_ficha_ni_ayer_queda_sin_detalle():
    hoy = R._fila(item(slug="n"), None, 40.0)
    R.completar_con_anterior(hoy, None)
    assert not hoy["detalle_ok"]
    viejo_sin = R._fila(item(slug="n"), None, 40.0)
    R.completar_con_anterior(hoy, viejo_sin)
    assert not hoy["detalle_ok"], "si ayer tampoco tenía ficha, no inventa"


def caso_elige_primero_las_nuevas_y_despues_las_mas_viejas():
    props = [item(slug=s) for s in ("nueva1", "vieja", "reciente", "media", "nueva2")]
    tenidas = {"vieja", "reciente", "media"}
    fechas = {"vieja": "2026-11-01", "reciente": "2026-11-23", "media": "2026-11-10"}
    assert R.elegir_fichas(props, tenidas, fechas, 4) == {"nueva1", "nueva2", "vieja", "media"}
    assert R.elegir_fichas(props, tenidas, fechas, 1) == {"nueva1"}


def caso_si_remax_corta_deja_de_pedir():
    """Tras 3 fallas seguidas no sigue pidiendo (no martillar): el resto sale de ayer."""
    pedidos = []

    def ficha_falla(it):
        pedidos.append(it["slug"])
        return None
    props = [item(slug="p%d" % i) for i in range(20)]
    det = R.bajar_fichas(props, {it["slug"] for it in props}, ficha_falla, pausa=0)
    assert len(pedidos) == 3 and all(v is None for v in det.values()), f"para después de 3 fallas: {len(pedidos)}"
    pedidos.clear()
    ok = R.bajar_fichas(props, {"p1", "p2"}, lambda it: (pedidos.append(it["slug"]) or ficha()), pausa=0)
    assert sorted(pedidos) == ["p1", "p2"] and ok["p1"] and ok["p0"] is None, "solo pide las elegidas"


CASOS = [caso_401_tambien_sigue_con_navegador, caso_el_dolar_no_pasa_por_el_navegador, caso_cada_pedido_tiene_su_pagina_publica,
         caso_lee_la_respuesta_escondida_en_la_pagina, caso_ficha_con_forma_rara_queda_sin_ficha, caso_listado_con_paginas_de_24_trae_todo, caso_por_las_paginas_pide_menos_fichas,
         caso_usa_la_lista_de_barrios_de_la_app, caso_rescata_propiedades_de_todo_el_pais, caso_no_rescata_lo_que_cae_fuera_de_uruguay,
         caso_elige_el_barrio_mas_largo_y_no_un_departamento, caso_emprendimiento_usa_su_propia_ficha,
         caso_emprendimiento_guarda_rangos, caso_propiedad_comun_sin_rangos, caso_temporario_guarda_el_periodo,
         caso_hectareas_no_se_aplican_a_apartamentos, caso_campo_grande_real_se_respeta,
         caso_cochera_por_texto_sin_falsos_positivos, caso_entrada_vehicular_es_duda, caso_manda_caracteristicas_y_la_descripcion_queda_como_duda, caso_datos_absurdos_quedan_como_falta_dato, caso_sin_repetidos,
         caso_guarda_los_m2_construidos_reales, caso_padron_de_complejo_es_dato_dudoso, caso_gastos_absurdos_quedan_vacios,
         caso_historial_guarda_las_reservadas, caso_historial_reserva_caida_se_borra,
         caso_historial_marca_cerrada_si_deja_de_publicarse, caso_historial_descarta_lo_muy_viejo,
         caso_patio_se_deduce_siempre_para_analizar,
         caso_si_remax_rechaza_sigue_con_navegador, caso_si_remax_deja_pasar_no_abre_navegador, caso_otros_errores_no_abren_navegador,
         caso_sin_ficha_usa_la_de_ayer, caso_sin_ficha_ni_ayer_queda_sin_detalle, caso_elige_primero_las_nuevas_y_despues_las_mas_viejas,
         caso_si_remax_corta_deja_de_pedir]


def main():
    fallos = 0
    for caso in CASOS:
        try:
            caso()
            print("OK   ", caso.__name__)
        except AssertionError as e:
            fallos += 1
            print("FALLA", caso.__name__, "->", str(e)[:300])
        except Exception as e:
            fallos += 1
            print("ERROR", caso.__name__, "->", type(e).__name__, str(e)[:250])
    print("\n%d de %d casos OK" % (len(CASOS) - fallos, len(CASOS)))
    return 1 if fallos else 0


if __name__ == "__main__":
    sys.exit(main())
