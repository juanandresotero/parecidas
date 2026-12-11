"""Prueba de "⚠ Cochera dudosa" (Juan 2026-12-11): manda lo que dicen las CARACTERÍSTICAS de RE/MAX. Si la
descripción dice lo contrario (ej. características 0 cocheras pero "lugar para 2 autos"), la propiedad NO se descarta
en una búsqueda por cochera: se muestra con un cartel amarillo y la frase exacta, para que Juan decida.

Uso: python test_cochera_duda.py
"""
from __future__ import annotations

import sys

from playwright.sync_api import sync_playwright

from test_ocultas import servir, pagina_nueva
from test_padron import BASE

CASA = "{ slug: 'y', estado_pub: 'active', operacion: 'sale', tipo: 'casa', m2_homog: 120, m2_padron: 0, precio_usd: 100000, dorm: 3, banos: 1, cochera: false, estado: 'usada', gastos_usd: 50 }"


def f(extra):
    return "Object.assign({}, %s, %s)" % (BASE, extra)


def caso_sin_duda_filtra_como_siempre(page):
    r = page.evaluate("""() => { var c = %s; return [pasa(c, %s, null), pasa(c, %s, null)]; }"""
                      % (CASA, f("{ cochera: 'si' }"), f("{ cochera: 'no' }")))
    assert r == [False, True], f"características NO y sin duda: no pasa 'con cochera', sí 'sin cochera': {r}"


def caso_dudosa_pasa_los_dos_filtros(page):
    r = page.evaluate("""() => { var c = %s; c.cochera_duda = '…Lugar para 2 autos con portón…';
        var d = Object.assign({}, c, { cochera: true, cochera_duda: '…No tiene cochera…' });
        return [pasa(c, %s, null), pasa(d, %s, null)]; }""" % (CASA, f("{ cochera: 'si' }"), f("{ cochera: 'no' }")))
    assert r == [True, True], f"la dudosa no se descarta (en ninguno de los dos sentidos): {r}"


def caso_la_tarjeta_muestra_la_frase(page):
    page.evaluate("""() => { limpiarTodo(); setSeg('f-oper', 'sale'); setSegMulti('f-tipo', ['apto']);
        SELBARRIOS = ['Pocitos', 'Punta Carretas']; renderChips(); buscar(); }""")
    slug = page.evaluate("RENDER_RES[0].slug")
    page.evaluate("""(s) => { BY_SLUG[s].cochera = false; BY_SLUG[s].cochera_duda = '…Ubicado en Pocitos. Lugar para 2 autos…';
        setSeg('f-coch', 'si'); buscar(); }""", slug)
    txt = page.evaluate("""(s) => { var o = CARDS.filter(function (x) { return x.slug === s; })[0]; return o ? o.card.textContent : null; }""", slug)
    assert txt, "la dudosa tiene que aparecer en la búsqueda 'con cochera'"
    assert "Cochera dudosa" in txt and "Lugar para 2 autos" in txt, f"cartel con la frase: {txt[:400]}"
    assert "características" in txt.lower() and "NO" in txt, f"dice qué dicen las características: {txt[:400]}"


def caso_sin_duda_no_hay_cartel(page):
    page.evaluate("""() => { limpiarTodo(); setSeg('f-oper', 'sale'); setSegMulti('f-tipo', ['apto']);
        SELBARRIOS = ['Pocitos', 'Punta Carretas']; renderChips(); buscar(); }""")
    assert page.evaluate("CARDS.every(function (o) { return o.card.textContent.indexOf('Cochera dudosa') < 0 || BY_SLUG[o.slug].cochera_duda; })")


CASOS = [caso_sin_duda_filtra_como_siempre, caso_dudosa_pasa_los_dos_filtros, caso_la_tarjeta_muestra_la_frase,
         caso_sin_duda_no_hay_cartel]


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
