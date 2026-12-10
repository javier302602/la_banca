"""Legibilidad en modo claro y oscuro (v2.4.1): campos, botones y placeholders con contraste ≥ 4,5:1 sobre su fondo
real y ningún texto visible por debajo de 13 px. Complementa a axe, que no mide los placeholders ni el tamaño mínimo.
"""
import pytest

from tests.e2e.navegador.test_accesibilidad import escenario  # noqa: F401 (fixture)
from tests.e2e.navegador.test_wcag22 import _abrir, todas

TAMANO_MINIMO_PX = 13
CONTRASTE_MINIMO = 4.5

# Devuelve los problemas de la página: [tipo, descripción del elemento, valor]
REVISAR_JS = """(minimo) => {
  const rgba = (c) => { const m = c.match(/[\\d.]+/g) || [0, 0, 0, 0]; return m.map(Number).concat([1]).slice(0, 4); };
  const mezclar = (a, b) => [0, 1, 2].map((i) => a[i] * a[3] + b[i] * (1 - a[3])).concat([1]);
  const fondo = (el) => {               // compone los fondos semitransparentes hasta llegar a uno opaco
    const capas = [];
    for (let n = el; n; n = n.parentElement) {
      const c = rgba(getComputedStyle(n).backgroundColor);
      if (c[3] > 0) { capas.push(c); if (c[3] >= 1) break; }
    }
    let r = document.documentElement.getAttribute("data-bs-theme") === "dark" ? [0, 0, 0, 1] : [255, 255, 255, 1];
    for (const c of capas.reverse()) r = mezclar(c, r);
    return r;
  };
  const lum = (c) => { const v = c.slice(0, 3).map((x) => { x /= 255; return x <= 0.03928 ? x / 12.92 : ((x + 0.055) / 1.055) ** 2.4; });
                       return 0.2126 * v[0] + 0.7152 * v[1] + 0.0722 * v[2]; };
  const contraste = (a, b) => { const [x, y] = [lum(a), lum(b)].sort((p, q) => q - p); return (x + 0.05) / (y + 0.05); };
  const visible = (el) => { const r = el.getBoundingClientRect(); const s = getComputedStyle(el);
    return r.width > 2 && r.height > 2 && s.visibility !== "hidden" && s.opacity !== "0"; };
  const nombre = (el) => el.tagName.toLowerCase() + (el.id ? "#" + el.id : "") + (el.className && typeof el.className === "string" ? "." + el.className.trim().split(/\\s+/).slice(0, 2).join(".") : "");
  const problemas = [];
  const campos = document.querySelectorAll("input:not([type=hidden]):not([type=radio]):not([type=checkbox]):not([type=file]):not([type=range]):not([type=color]), select, textarea, button, .btn");
  for (const el of campos) {
    if (!visible(el) || el.disabled || el.closest("[aria-hidden=true]")) continue;
    if (el.tagName === "BUTTON" && !el.textContent.trim() && !el.classList.contains("btn")) continue;   // botones solo de ícono sin texto
    const f = fondo(el), texto = rgba(getComputedStyle(el).color);
    const c = contraste(mezclar(texto, f), f);
    if (c < 4.5) problemas.push(["contraste", nombre(el), c.toFixed(2)]);
    if (el.placeholder && !el.value) {
      const p = rgba(getComputedStyle(el, "::placeholder").color);
      const cp = contraste(mezclar(p, f), f);
      if (cp < 4.5) problemas.push(["placeholder", nombre(el), cp.toFixed(2)]);
    }
  }
  const recorrido = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  for (let t = recorrido.nextNode(); t; t = recorrido.nextNode()) {
    const el = t.parentElement;
    if (!t.textContent.trim() || !el || !visible(el) || el.closest("script, style, .visually-hidden, [hidden]")) continue;
    const px = parseFloat(getComputedStyle(el).fontSize);
    if (px < minimo) problemas.push(["tamaño", nombre(el) + " «" + t.textContent.trim().slice(0, 25) + "»", px]);
  }
  return problemas;
}"""


@pytest.mark.timeout(600)
@pytest.mark.parametrize("tema", ["light", "dark"])
def test_campos_legibles_y_texto_de_al_menos_13_px(navegador, servidor, escenario, tema):
    """Recorre todas las páginas en el tema dado (prefers-color-scheme) a 360 y 1280 px."""
    errores = []
    for ruta, correo, listo in todas(escenario):
        for ancho in (360, 1280):
            contexto, pagina = _abrir(navegador, servidor, ruta, correo, listo, color_scheme=tema,
                                      viewport={"width": ancho, "height": 900})
            try:
                for problema in pagina.evaluate(REVISAR_JS, TAMANO_MINIMO_PX):
                    errores.append((ruta, ancho, *problema))
            finally:
                contexto.close()
    assert not errores, "\n".join(map(str, sorted(set(errores))))


def test_el_detector_marca_un_campo_blanco_con_texto_claro_en_modo_oscuro(navegador):
    """Control del detector: un input blanco con texto y placeholder claros y un texto de 12 px deben fallar."""
    pagina = navegador.new_page()
    try:
        pagina.set_content("""<html data-bs-theme="dark"><body style="background:#0b0b0f;color:#ecebf5">
          <input id="malo" placeholder="Buscar" style="background:#fff;color:#ecebf5">
          <style>#malo::placeholder{color:#ddd}</style>
          <select id="bien" style="background:#16161d;color:#ecebf5"><option>Todos</option></select>
          <p style="font-size:12px">pequeño</p></body></html>""")
        tipos = {(tipo, el.split(" ")[0]) for tipo, el, _ in pagina.evaluate(REVISAR_JS, TAMANO_MINIMO_PX)}
    finally:
        pagina.close()
    assert tipos == {("contraste", "input#malo"), ("placeholder", "input#malo"), ("tamaño", "p")}
