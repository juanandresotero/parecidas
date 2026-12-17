"""Prueba de la FICHA DEL CLIENTE (la misma de SerchJAO): Parecidas la manda por WhatsApp, entiende la
ficha que devuelve el cliente (llena los filtros) y exporta un cliente "como ficha" para pegar en SerchJAO.

Pedido de Juan 2026-12-17: "que parecidas pueda mandar una ficha para rellenar como hace serchjao" y
"que la planilla de serchjao sea compatible con la de parecidas y viceversa". Eligió: la MISMA ficha
(juanandresotero.github.io/serchjao-ficha) e ida y vuelta completo.

Uso:  python test_ficha.py
"""
from __future__ import annotations

import sys
import unicodedata
from urllib.parse import urlencode, urlparse, parse_qs, unquote

from playwright.sync_api import sync_playwright

from test_ocultas import servir, pagina_nueva

FICHA = "https://juanandresotero.github.io/serchjao-ficha/"

# Las claves que arma la ficha de SerchJAO (construirUrlConDatos) y que lee la app Android (parseUrl).
CLAVES_SERCHJAO = {"nombre", "operacion", "tipo", "barrios", "presMin", "presMax", "dorm", "banos",
                   "cochera", "mCubMin", "mCubMax", "mTerrMin", "mTerrMax", "metodo", "moneda",
                   "garantias", "gcMax", "aEstrenar", "usado", "conRenta", "variasUnidades", "pedidos", "link"}


def ficha(**datos):
    return FICHA + "?" + urlencode(datos)


def pegar_y_traer(page, link):
    page.evaluate("limpiarTodo()")
    page.fill("#link", link)
    page.click("#btn-traer")


COMPRA = ficha(nombre="Ana Pérez", operacion="compra", tipo="casa,apto", barrios="Pocitos, Punta Carretas, Barrio Inventado",
               presMin="100000", presMax="250000", dorm="2", banos="1", cochera="si", mCubMin="60", mCubMax="120",
               gcMax="8000", aEstrenar="si", conRenta="si", metodo="prestamo", garantias="anda,aseguradora",
               pedidos="quiere balcón", link="https://www.remax.com.uy/es-uy/propiedades/x")


def caso_la_ficha_del_cliente_llena_los_filtros(page):
    pegar_y_traer(page, COMPRA)
    s = page.evaluate("snapshotForm()")
    assert s["oper"] == "sale", s["oper"]
    assert s["moneda"] == "USD", s["moneda"]
    assert sorted(s["tipos"]) == ["apto", "casa"], s["tipos"]
    assert "Pocitos" in s["barrios"] and "Punta Carretas" in s["barrios"], s["barrios"]
    assert not any("Inventado" in b for b in s["barrios"]), "un barrio que no existe no puede quedar de filtro"
    num = lambda v: int("".join(ch for ch in (v or "") if ch.isdigit()) or 0)
    assert num(s["precioMin"]) == 100000 and num(s["precioMax"]) == 250000, (s["precioMin"], s["precioMax"])
    assert s["dmin"] == 2 and s["dmax"] is None, (s["dmin"], s["dmax"])
    assert s["bmin"] == 1, s["bmin"]
    assert s["coch"] == "si", s["coch"]
    assert num(s["cubMin"]) == 60 and num(s["cubMax"]) == 120
    assert num(s["gastosMax"]) == 8000, s["gastosMax"]
    assert s["estado"] == "a_estrenar", s["estado"]
    assert s["rentaSel"] == ["con"], s["rentaSel"]
    assert s["link"] == "", "el link de la ficha no tiene que quedar en la caja (no es una propiedad)"
    hint = page.inner_text("#hint")
    assert "Ana Pérez" in hint, f"el aviso tiene que decir de quién es la ficha: {hint!r}"
    assert page.evaluate("$('resultados').style.display") == "" and page.inner_text("#cuenta"), \
        "después de cargar la ficha tiene que buscar sola"


def caso_alquiler_en_pesos_y_varias_unidades(page):
    pegar_y_traer(page, ficha(nombre="Beto", operacion="alquiler", moneda="pesos", tipo="apto", presMax="30000",
                              usado="si", variasUnidades="si", cochera="no"))
    s = page.evaluate("snapshotForm()")
    assert s["oper"] == "rent" and s["moneda"] == "UYU", (s["oper"], s["moneda"])
    assert "30" in (s["precioMax"] or ""), s["precioMax"]
    assert s["estado"] == "usada", s["estado"]
    assert s["rentaSel"] == ["multi"], s["rentaSel"]
    assert s["coch"] == "", "'No / me da igual' en la ficha = Da igual (no filtra)"


def caso_monoambiente_y_terreno(page):
    pegar_y_traer(page, ficha(nombre="C", operacion="compra", tipo="monoambiente"))
    s = page.evaluate("snapshotForm()")
    assert s["tipos"] == ["apto"], s["tipos"]
    pegar_y_traer(page, ficha(nombre="D", operacion="compra", tipo="terreno,local", mTerrMin="300", mTerrMax="800"))
    s = page.evaluate("snapshotForm()")
    assert s["tipos"] == ["otros"] and sorted(s["tiposOtros"]) == ["local", "terreno"], (s["tipos"], s["tiposOtros"])
    num = lambda v: int("".join(ch for ch in (v or "") if ch.isdigit()) or 0)
    assert num(s["padronMin"]) == 300 and num(s["padronMax"]) == 800, (s["padronMin"], s["padronMax"])


def caso_lo_que_no_tiene_filtro_queda_en_las_notas(page):
    pegar_y_traer(page, COMPRA)
    page.click("#btn-guardar-busq")
    assert page.input_value("#gb-nombre") == "Ana Pérez", "al guardar, el nombre del cliente ya viene de la ficha"
    page.click("#btn-guardar-ok")
    b = page.evaluate("cargarBusquedas()[0]")
    assert b["nombre"] == "Ana Pérez"
    notas = b.get("notas") or ""
    for pedazo in ["Banco", "ANDA", "Aseguradora", "quiere balcón", "remax.com.uy", "Barrio Inventado"]:
        assert pedazo in notas, f"falta {pedazo!r} en las notas: {notas!r}"
    # la próxima búsqueda guardada (sin ficha) ya no arrastra el nombre ni las notas
    page.evaluate("limpiarTodo(); buscar()")
    page.click("#btn-guardar-busq")
    assert page.input_value("#gb-nombre") == ""


def caso_ficha_vacia_avisa(page):
    pegar_y_traer(page, FICHA + "?agente=%2B59899123456&agenteNombre=Juan")
    hint = page.inner_text("#hint")
    assert "vací" in hint.lower(), f"tiene que avisar que la ficha vino sin datos: {hint!r}"


def caso_copiar_como_ficha_ida_y_vuelta(page):
    page.evaluate("""() => { limpiarTodo(); setSeg('f-oper','rent'); setSeg('f-moneda','UYU');
        setSegMulti('f-tipo', ['apto']); SELBARRIOS = ['Cordón', 'Parque Rodó']; renderChips();
        $('f-precio-max').value = '28.000'; setStep('f-dmin', 2); setStep('f-bmin', 1);
        setSeg('f-coch', 'si'); setSeg('f-estado', 'usada'); setSegMulti('f-renta', ['con', 'multi']);
        $('f-gastos-max').value = '6.000'; toggleGastos(); buscar();
        guardarBusquedaActual('Carla', '099111222', '', false);
        var arr = cargarBusquedas(); arr[0].notas = 'le gusta la luz'; guardarBusquedas(arr); }""")
    url = page.evaluate("fichaDeCliente(cargarBusquedas()[0])")
    assert url.startswith(FICHA + "?"), url
    q = {k: v[0] for k, v in parse_qs(urlparse(url).query).items()}
    assert set(q) <= CLAVES_SERCHJAO, f"claves que SerchJAO no conoce: {set(q) - CLAVES_SERCHJAO}"
    assert q["nombre"] == "Carla" and q["operacion"] == "alquiler" and q["moneda"] == "pesos", q
    assert q["tipo"] == "apto" and q["dorm"] == "2" and q["banos"] == "1" and q["cochera"] == "si", q
    assert q["presMax"] == "28000" and q["gcMax"] == "6000", q
    assert q["usado"] == "si" and q["conRenta"] == "si" and q["variasUnidades"] == "si", q
    assert "Cordón" in q["barrios"] and "Parque Rodó" in q["barrios"], q["barrios"]
    assert q["pedidos"] == "le gusta la luz", q
    # y de vuelta: pegarla en Parecidas deja los mismos filtros
    antes = page.evaluate("JSON.parse(snapshotFiltros())")
    pegar_y_traer(page, url)
    despues = page.evaluate("JSON.parse(snapshotFiltros())")
    for k in ["oper", "moneda", "tipos", "barrios", "dmin", "bmin", "coch", "estado", "rentaSel"]:
        a, d = antes.get(k), despues.get(k)
        if isinstance(a, list):   # barrios: "Cordón" escrito a mano = "Cordon" de RE/MAX (mismo lugar)
            sin = lambda x: unicodedata.normalize("NFD", str(x)).encode("ascii", "ignore").decode().lower()
            a, d = sorted(map(sin, a)), sorted(map(sin, d or []))
        assert a == d, f"{k}: antes {a!r} / después {d!r}"


def caso_el_boton_copiar_como_ficha_del_cliente(page):
    page.evaluate("""() => { limpiarTodo(); setSegMulti('f-tipo', ['casa']); buscar();
        guardarBusquedaActual('Dani', '', '', false); }""")
    page.evaluate("""() => { window.__copiado = null;
        navigator.clipboard.writeText = function (t) { window.__copiado = t; return Promise.resolve(); }; }""")
    page.evaluate("abrirClienteEditor(cargarBusquedas()[0].id)")
    page.click("#btn-ce-ficha")
    page.wait_for_function("window.__copiado", timeout=3000)
    copiado = page.evaluate("window.__copiado")
    assert copiado.startswith(FICHA) and "nombre=Dani" in copiado, copiado


def caso_mandar_ficha_arma_el_link_con_mis_datos(page):
    page.evaluate("() => { window.__abierto = null; window.open = function (u) { window.__abierto = u; }; }")
    page.click("#btn-mandar-ficha")
    page.fill("#mf-nombre", "Juan")
    page.fill("#mf-tel", "099 123 456")
    page.click("#btn-mf-enviar")
    u = page.evaluate("window.__abierto")
    assert u and u.startswith("https://wa.me/?text="), u
    texto = unquote(u.split("text=", 1)[1])
    assert FICHA + "?agente=%2B59899123456&agenteNombre=Juan" in texto, texto
    # la próxima vez ya vienen cargados (se guardan en el aparato)
    page.reload(wait_until="load")
    page.wait_for_function("DATA.length > 0", timeout=20000)
    page.click("#btn-mandar-ficha")
    assert page.input_value("#mf-nombre") == "Juan" and page.input_value("#mf-tel") == "099 123 456"


def caso_mandar_ficha_sin_celular_no_manda(page):
    page.evaluate("() => { window.__abierto = null; window.open = function (u) { window.__abierto = u; }; }")
    page.click("#btn-mandar-ficha")
    page.fill("#mf-tel", "")
    page.click("#btn-mf-enviar")
    assert page.evaluate("window.__abierto") is None, "sin tu celular la ficha no te puede volver: no tiene que mandar"
    assert "celular" in page.inner_text("#mf-msg").lower()


CASOS = [
    caso_la_ficha_del_cliente_llena_los_filtros, caso_alquiler_en_pesos_y_varias_unidades, caso_monoambiente_y_terreno,
    caso_lo_que_no_tiene_filtro_queda_en_las_notas, caso_ficha_vacia_avisa, caso_copiar_como_ficha_ida_y_vuelta,
    caso_el_boton_copiar_como_ficha_del_cliente, caso_mandar_ficha_arma_el_link_con_mis_datos,
    caso_mandar_ficha_sin_celular_no_manda,
]


def main():
    srv = servir()
    fallos = 0
    with sync_playwright() as p:
        br = p.chromium.launch()
        for caso in CASOS:
            page = pagina_nueva(br)
            try:
                caso(page)
                print("OK   ", caso.__name__)
            except AssertionError as e:
                fallos += 1
                print("FALLA", caso.__name__, "->", str(e)[:300])
            except Exception as e:
                fallos += 1
                print("ERROR", caso.__name__, "->", str(e).splitlines()[0][:250])
            page.context.close()
        br.close()
    srv.shutdown()
    print("\n%d de %d casos OK" % (len(CASOS) - fallos, len(CASOS)))
    return 1 if fallos else 0


if __name__ == "__main__":
    sys.exit(main())
