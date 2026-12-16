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
        ZONA_DIBUJO = """ + RECT + """; renderChips(); eval(extra); buscar(); return ZONA_DIBUJO; }""", extra)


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
    esperadas = page.evaluate("""(r) => { var f = leerFiltros(); f.poligono = null;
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
    assert snap["poligono"] == rect
    page.evaluate("vaciarFiltros()")
    assert page.evaluate("ZONA_DIBUJO") is None, "Limpiar/vaciar tiene que borrar la zona"
    page.evaluate("(s) => restoreForm(s)", snap)
    assert page.evaluate("ZONA_DIBUJO") == rect
    assert page.evaluate("leerFiltros().poligono") == rect, "el filtro guardado del cliente tiene que llevar la zona"


def caso_dibujar_con_el_mouse(page):
    preparar(page)
    page.evaluate("limpiarTodo(); setSeg('f-oper','sale'); abrirDibujo()")
    page.wait_for_function("window.DIBUJO_MAPA && document.getElementById('dibujo-overlay').style.display !== 'none'", timeout=30000)
    assert page.evaluate("DIBUJO_LAPIZ"), "sin zona todavía tiene que abrir listo para dibujar"
    caja = page.locator("#dibujo-mapa").bounding_box()
    cx, cy = caja["x"] + caja["width"] / 2, caja["y"] + caja["height"] / 2
    page.mouse.move(cx - 80, cy - 80)
    page.mouse.down()
    for x, y in [(cx + 80, cy - 80), (cx + 80, cy + 80), (cx - 80, cy + 80), (cx - 80, cy - 70)]:
        page.mouse.move(x, y, steps=8)
    page.mouse.up()
    n = page.evaluate("DIBUJO_PUNTOS ? DIBUJO_PUNTOS.length : 0")
    assert n >= 3, f"el trazo no quedó dibujado ({n} puntos)"
    page.click("#btn-dibujo-listo")
    assert page.evaluate("document.getElementById('dibujo-overlay').style.display") == "none"
    assert page.evaluate("ZONA_DIBUJO && ZONA_DIBUJO.length") >= 3
    assert "Zona dibujada" in page.evaluate("document.getElementById('barrio-chips').textContent")
    # buscó solo: todo lo que trajo cae dentro de lo dibujado
    assert page.evaluate("RENDER_RES.every(function (c) { return puntoEnPoligono(c.lat, c.lng, ZONA_DIBUJO); })")


def caso_el_robotito_de_avisos_filtra_igual(page):
    """El worker (avisos push) tiene su propio pasa(): tiene que respetar la zona dibujada igual que la app."""
    ok = page.evaluate("""async () => {
      var src = await (await fetch('worker/motor.js')).text();
      var pasaW = new Function(src.replace('export default', 'var __w =').replace(/^export \\{[^}]*\\};?/m, '') + '; return pasa;')();
      var r = """ + RECT + """;
      var f = { operacion: 'sale', tipos: ['apto'], poligono: r };
      var props = DATA.filter(function (c) { return c.operacion === 'sale' && (c._tipoCat || tipoCat(c.tipo)) === 'apto'; }).slice(0, 4000);
      var mal = props.filter(function (c) { return pasaW(c, f, null) !== pasa(c, Object.assign(leerFiltros(), f, {dmin:null,dmax:null,bmin:null,bmax:null}), null); });
      return { mal: mal.length, adentro: props.filter(function (c) { return pasaW(c, f, null); }).length };
    }""")
    assert ok["adentro"] > 0, "el worker no deja pasar nada de adentro"
    assert ok["mal"] == 0, f"el worker y la app no coinciden en {ok['mal']} propiedades"


CASOS = [
    caso_punto_en_poligono, caso_la_busqueda_trae_solo_lo_de_adentro, caso_sin_ubicacion_queda_afuera,
    caso_zona_y_barrio_se_suman, caso_el_chip_aparece_y_la_x_lo_saca, caso_se_guarda_y_se_restaura,
    caso_dibujar_con_el_mouse, caso_el_robotito_de_avisos_filtra_igual,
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
