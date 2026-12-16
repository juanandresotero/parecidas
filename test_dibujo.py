"""Prueba de BUSCAR DIBUJANDO EN EL MAPA: se dibuja una zona con el dedo/mouse y la búsqueda trae
solo lo que cae adentro (como un lugar más: se combina con "o" con barrios/departamentos).

Pedido de Juan 2026-12-16 (mostró cómo lo hace RE/MAX con una foto).

Uso:  python test_dibujo.py
"""
from __future__ import annotations

import sys

from playwright.sync_api import sync_playwright

from test_ocultas import servir, pagina_nueva
from test_mapa import preparar

# Un rectángulo alrededor del centro de Pocitos (±0.006 ≈ 600 m) armado con los datos reales.
RECT = """(() => {
  var p = DATA.filter(function (c) { return c.lat != null && norm(c.barrio) === 'pocitos'; });
  p.sort(function (a, b) { return a.lat - b.lat; }); var lat = p[Math.floor(p.length / 2)].lat;
  p.sort(function (a, b) { return a.lng - b.lng; }); var lng = p[Math.floor(p.length / 2)].lng;
  var d = 0.006;
  return [[lat - d, lng - d], [lat - d, lng + d], [lat + d, lng + d], [lat + d, lng - d]];
})()"""

DENTRO_RECT = """(r, c) => c.lat != null && c.lat > r[0][0] && c.lat < r[2][0] && c.lng > r[0][1] && c.lng < r[2][1]"""


def buscar_con_zona(page, extra=""):
    return page.evaluate("""(extra) => { limpiarTodo(); setSeg('f-oper','sale'); setSegMulti('f-tipo', ['apto']);
        ZONA_DIBUJO = [""" + RECT + """]; renderChips(); eval(extra); buscar(); return ZONA_DIBUJO[0]; }""", extra)


def caso_punto_en_poligono(page):
    sq = [[0, 0], [0, 10], [10, 10], [10, 0]]
    assert page.evaluate("(p) => puntoEnPoligono(5, 5, p)", sq)
    assert not page.evaluate("(p) => puntoEnPoligono(15, 5, p)", sq)
    # forma de "L" (no convexa): el hueco de la L queda afuera
    ele = [[0, 0], [0, 10], [4, 10], [4, 4], [10, 4], [10, 0]]
    assert page.evaluate("(p) => puntoEnPoligono(2, 8, p)", ele)
    assert not page.evaluate("(p) => puntoEnPoligono(8, 8, p)", ele), "el hueco de la L tiene que quedar afuera"


def caso_la_busqueda_trae_solo_lo_de_adentro(page):
    rect = buscar_con_zona(page)
    res = page.evaluate("RENDER_RES.map(function (c) { return {lat: c.lat, lng: c.lng}; })")
    assert res, "con la zona dibujada no trajo nada"
    fuera = page.evaluate("([r, res]) => res.filter(function (c) { return !(" + DENTRO_RECT + ")(r, c); }).length", [rect, res])
    assert not fuera, f"trajo {fuera} fuera de la zona dibujada"
    # y trae TODAS las de adentro (mismo filtro sin la zona, contado a mano)
    esperadas = page.evaluate("""(r) => { var f = leerFiltros(); f.dibujos = null;
        return DATA.filter(function (c) { return pasa(c, f, null) && (""" + DENTRO_RECT + """)(r, c); }).length; }""", rect)
    assert page.evaluate("filtrar(leerFiltros(), refDeBusqueda(), null).length") == esperadas, "faltan propiedades de adentro"


def caso_sin_ubicacion_queda_afuera(page):
    buscar_con_zona(page)
    assert page.evaluate("""(() => { var f = leerFiltros();
        return pasa({slug:'x', operacion:'sale', tipo:'Apartamento', barrio:'Pocitos', depto:'Montevideo', lat:null, lng:null}, f, null); })()""") is False


def caso_zona_y_barrio_se_suman(page):
    buscar_con_zona(page, "SELBARRIOS = ['Carrasco']; renderChips();")
    barrios = set(page.evaluate("RENDER_RES.map(function (c) { return norm(c.barrio); })"))
    assert "carrasco" in barrios, f"con zona + Carrasco tiene que traer también Carrasco: {sorted(barrios)[:10]}"


def caso_el_chip_aparece_y_la_x_lo_saca(page):
    buscar_con_zona(page)
    chips = page.evaluate("document.getElementById('barrio-chips').textContent")
    assert "Zona dibujada" in chips, f"falta el chip: {chips!r}"
    page.evaluate("document.querySelector('#barrio-chips [data-zona] button').click()")
    assert page.evaluate("ZONA_DIBUJO") is None
    assert "Zona dibujada" not in page.evaluate("document.getElementById('barrio-chips').textContent")


def caso_se_guarda_y_se_restaura(page):
    rect = buscar_con_zona(page)
    snap = page.evaluate("snapshotForm()")
    assert snap["dibujos"] == [rect]
    page.evaluate("vaciarFiltros()")
    assert page.evaluate("ZONA_DIBUJO") is None, "Limpiar/vaciar tiene que borrar la zona"
    page.evaluate("(s) => restoreForm(s)", snap)
    assert page.evaluate("ZONA_DIBUJO") == [rect]
    assert page.evaluate("leerFiltros().dibujos") == [rect], "el filtro guardado del cliente tiene que llevar la zona"


def trazo(page, cx, cy, r=60):
    page.mouse.move(cx - r, cy - r)
    page.mouse.down()
    for x, y in [(cx + r, cy - r), (cx + r, cy + r), (cx - r, cy + r), (cx - r, cy - r + 10)]:
        page.mouse.move(x, y, steps=8)
    page.mouse.up()


def caso_primero_se_navega_y_despues_se_dibujan_varias(page):
    preparar(page)
    page.evaluate("limpiarTodo(); setSeg('f-oper','sale'); abrirDibujo()")
    page.wait_for_function("window.DIBUJO_MAPA && document.getElementById('dibujo-overlay').style.display !== 'none'", timeout=30000)
    page.wait_for_timeout(200)
    assert not page.evaluate("DIBUJO_LAPIZ"), "al abrir tiene que dejar MOVERSE por el mapa, no dibujar"
    caja = page.locator("#dibujo-mapa").bounding_box()
    cx, cy = caja["x"] + caja["width"] / 2, caja["y"] + caja["height"] / 2
    antes = page.evaluate("DIBUJO_MAPA.getCenter().lng")
    page.mouse.move(cx, cy); page.mouse.down(); page.mouse.move(cx - 150, cy, steps=10); page.mouse.up()   # sin lápiz: arrastrar mueve
    assert page.evaluate("DIBUJO_MAPA.getCenter().lng") != antes, "arrastrar no movió el mapa"
    assert page.evaluate("DIBUJO_ZONAS.length") == 0, "sin el lápiz no tiene que dibujar"
    # 1ª zona
    page.click("#btn-dibujo-lapiz")
    trazo(page, cx - 100, cy)
    assert page.evaluate("DIBUJO_ZONAS.length") == 1
    assert not page.evaluate("DIBUJO_LAPIZ"), "después de dibujar vuelve a poder moverse"
    # 2ª zona en otro lado
    page.click("#btn-dibujo-lapiz")
    trazo(page, cx + 100, cy + 150)
    assert page.evaluate("DIBUJO_ZONAS.length") == 2, "tiene que poder dibujar más de una zona"
    page.click("#btn-dibujo-listo")
    assert page.evaluate("document.getElementById('dibujo-overlay').style.display") == "none"
    assert page.evaluate("ZONA_DIBUJO.length") == 2
    assert "2 zonas dibujadas" in page.evaluate("document.getElementById('barrio-chips').textContent")
    assert page.evaluate("""RENDER_RES.every(function (c) { return ZONA_DIBUJO.some(function (z) {
        return puntoEnPoligono(c.lat, c.lng, z); }); })"""), "trajo algo fuera de las zonas"
    # reabrir y deshacer la última
    page.evaluate("abrirDibujo()"); page.wait_for_timeout(200)
    assert page.evaluate("DIBUJO_ZONAS.length") == 2, "al reabrir tienen que estar las dos"
    page.click("#btn-dibujo-deshacer")
    assert page.evaluate("DIBUJO_ZONAS.length") == 1


def caso_busqueda_guardada_con_la_version_de_una_zona(page):
    """La 1ª versión (2026-12-16 a la mañana) guardaba `poligono` = una sola zona: tiene que seguir andando."""
    page.evaluate("limpiarTodo()")
    rect = page.evaluate(RECT)
    s = page.evaluate("snapshotForm()")
    s.pop("dibujos", None); s["poligono"] = rect
    page.evaluate("(s) => restoreForm(s)", s)
    assert page.evaluate("ZONA_DIBUJO") == [rect]
    assert page.evaluate("""(r) => { var f = leerFiltros(); delete f.dibujos; f.poligono = r;
        return DATA.filter(function (c) { return pasa(c, f, null); }).every(function (c) { return puntoEnPoligono(c.lat, c.lng, r); }); }""", rect)


def caso_el_robotito_de_avisos_filtra_igual(page):
    """El worker (avisos push) tiene su propio pasa(): tiene que respetar la zona dibujada igual que la app."""
    ok = page.evaluate("""async () => {
      var src = await (await fetch('worker/motor.js')).text();
      var pasaW = new Function(src.replace('export default', 'var __w =').replace(/^export \\{[^}]*\\};?/m, '') + '; return pasa;')();
      var r = """ + RECT + """;
      var f = { operacion: 'sale', tipos: ['apto'], dibujos: [r] };
      var props = DATA.filter(function (c) { return c.operacion === 'sale' && (c._tipoCat || tipoCat(c.tipo)) === 'apto'; }).slice(0, 4000);
      var mal = props.filter(function (c) { return pasaW(c, f, null) !== pasa(c, Object.assign(leerFiltros(), f, {dmin:null,dmax:null,bmin:null,bmax:null}), null); });
      return { mal: mal.length, adentro: props.filter(function (c) { return pasaW(c, f, null); }).length };
    }""")
    assert ok["adentro"] > 0, "el worker no deja pasar nada de adentro"
    assert ok["mal"] == 0, f"el worker y la app no coinciden en {ok['mal']} propiedades"


CASOS = [
    caso_punto_en_poligono, caso_la_busqueda_trae_solo_lo_de_adentro, caso_sin_ubicacion_queda_afuera,
    caso_zona_y_barrio_se_suman, caso_el_chip_aparece_y_la_x_lo_saca, caso_se_guarda_y_se_restaura,
    caso_primero_se_navega_y_despues_se_dibujan_varias, caso_busqueda_guardada_con_la_version_de_una_zona,
    caso_el_robotito_de_avisos_filtra_igual,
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
