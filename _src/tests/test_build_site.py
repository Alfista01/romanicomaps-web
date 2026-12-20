"""Pruebas del generador de la web (portada, legales, sitemap, robots).

Cubren lo que no puede volver a romperse: el SEO de la portada, que la FAQ
visible coincida con la del esquema, el dominio canonico y que el generador se
niegue a escribir si algo falla. No escriben nada en disco.

    cd _src && python3 -m unittest discover -s tests
"""
import importlib.util
import json
import re
import sys
import unittest
from pathlib import Path

SCRIPT = Path(__file__).parents[2] / "_build_site.py"
SPEC = importlib.util.spec_from_file_location("_build_site", SCRIPT)
MOD = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
sys.modules[SPEC.name] = MOD
SPEC.loader.exec_module(MOD)


class TestSitio(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.salida = MOD.construir()
        cls.idx = cls.salida["index.html"]

    def test_botones_de_tienda_con_campana_web(self):
        # R5: la web principal mide sus descargas como campaña "web".
        for nombre in ("index.html", "mapa-romanico-espana.html"):
            html = self.salida[nombre]
            self.assertIn("apps.apple.com/app/id6759716898?ct=web", html, nombre)
            self.assertIn("referrer=utm_source%3Dweb%26utm_medium%3Dboton", html, nombre)

    def test_todo_lo_generado_pasa_las_comprobaciones(self):
        self.assertEqual(MOD.comprobar(self.salida), [])

    def test_portada_conserva_el_seo(self):
        for marca in ('<link rel="canonical" href="https://romanicomaps.com/">',
                      'property="og:image" content="https://romanicomaps.com/img/og-romanicomaps.jpg"',
                      'name="twitter:card"', 'application/ld+json'):
            self.assertIn(marca, self.idx)

    def test_faq_visible_igual_a_faq_del_esquema(self):
        bloque = re.search(r'<script type="application/ld\+json">(.*?)</script>', self.idx, re.S).group(1)
        faq = [n for n in json.loads(bloque)["@graph"] if n["@type"] == "FAQPage"][0]
        self.assertEqual([q["name"] for q in faq["mainEntity"]], [q for q, _ in MOD.FAQ])

    def test_paginas_legales_con_canonical_propio(self):
        for archivo in ("privacidad.html", "aviso-legal.html", "agradecimientos.html", "condiciones-uso.html"):
            self.assertIn(f'<link rel="canonical" href="https://romanicomaps.com/{archivo}">', self.salida[archivo])

    def test_precio_coherente_en_portada_y_faq(self):
        self.assertIn(MOD.PRECIO_PRIMER_ANIO, self.idx)
        self.assertIn(MOD.PRECIO_RENOVACION, self.idx)
        self.assertTrue(any(MOD.PRECIO_PRIMER_ANIO in a for _, a in MOD.FAQ))

    def test_robots_y_sitemap(self):
        self.assertIn("Sitemap: https://romanicomaps.com/i/sitemap.xml", self.salida["robots.txt"])
        self.assertNotIn("Disallow: /", self.salida["robots.txt"])
        for archivo in MOD.TEMATICAS:
            self.assertIn(f"<loc>https://romanicomaps.com/{archivo}</loc>", self.salida["sitemap.xml"])

    # El comprobador tiene que detectar las roturas tipicas.
    def test_detecta_portada_sin_canonical(self):
        roto = dict(self.salida, **{"index.html": re.sub(r'<link rel="canonical"[^>]*>', "", self.idx)})
        self.assertTrue(any("canonical" in e for e in MOD.comprobar(roto)))

    def test_detecta_www(self):
        roto = dict(self.salida, **{"index.html": self.idx.replace("https://romanicomaps.com/", "https://www.romanicomaps.com/", 1)})
        self.assertTrue(any("www" in e for e in MOD.comprobar(roto)))

    def test_detecta_faq_descuadrada(self):
        roto = dict(self.salida, **{"index.html": self.idx.replace("<summary>", "<summary>X", 1)})
        self.assertTrue(any("FAQPage" in e for e in MOD.comprobar(roto)))

    def test_detecta_imagen_inexistente(self):
        roto = dict(self.salida, **{"index.html": self.idx.replace("img/mapa-iglesias.webp", "img/no-existe.webp")})
        self.assertTrue(any("no-existe" in e for e in MOD.comprobar(roto)))

    def test_detecta_disallow(self):
        roto = dict(self.salida, **{"robots.txt": "User-agent: *\nDisallow: /\n"})
        self.assertTrue(any("Disallow" in e or "falta" in e for e in MOD.comprobar(roto)))

    def test_todas_las_paginas_con_la_identidad_comun(self):
        for archivo, doc in self.salida.items():
            if archivo.endswith(".html"):
                self.assertIn("--pergamino", doc, archivo)
                self.assertNotIn("--piedra-2", doc, archivo)
                self.assertIn(MOD.marca.LOGO, doc, archivo)

    def test_tematicas_generadas_con_su_seo(self):
        for archivo in MOD.TEMATICAS:
            doc = self.salida[archivo]
            self.assertIn(f'<link rel="canonical" href="https://romanicomaps.com/{archivo}">', doc)
            self.assertIn('"@type": "WebPage"', doc)
            if MOD.PAGINAS[archivo].get("idioma", "es") == "es":
                self.assertIn("img/tiendas/app-store-es.svg", doc)
            else:   # /pt/ y /en/: botones de tienda en texto (las insignias oficiales están en español)
                self.assertIn('class="insignia-texto"', doc)
        self.assertEqual(len(MOD.TEMATICAS), 12)   # 4 temáticas × 3 idiomas (20-dic-2026)

    def test_portadas_pt_en_misma_estructura_que_la_espanola(self):
        roto = dict(self.salida, **{"en/index.html": self.salida["en/index.html"].replace("<h3>", "<p>", 1)})
        self.assertTrue(any("misma estructura" in e for e in MOD.comprobar(roto)))

    def test_detecta_estilo_antiguo(self):
        roto = dict(self.salida, **{"privacidad.html": self.salida["privacidad.html"].replace("--pergamino", "--piedra-2")})
        self.assertTrue(any("identidad" in e for e in MOD.comprobar(roto)))

    def test_marca_sin_valor_para_el_generador(self):
        with self.assertRaises(SystemExit):
            MOD.rellenar("<p>{{NO_EXISTE}}</p>", {}, "prueba")


class TestUrlsLegales(unittest.TestCase):
    """L6: las cuatro URLs legales no pueden desaparecer ni cambiar de nombre."""

    @classmethod
    def setUpClass(cls):
        cls.salida = MOD.construir()

    def test_las_cuatro_se_generan(self):
        for archivo in MOD.URLS_LEGALES:
            self.assertIn(archivo, self.salida)

    def test_falla_si_falta_una(self):
        for archivo in MOD.URLS_LEGALES:
            salida = {k: v for k, v in self.salida.items() if k != archivo}
            self.assertTrue(any(archivo in e for e in MOD.comprobar(salida)), archivo)

    def test_falla_si_se_renombra_una(self):
        original = dict(MOD.PAGINAS)
        try:
            MOD.PAGINAS["terminos.html"] = MOD.PAGINAS.pop("condiciones-uso.html")
            salida = dict(self.salida)
            salida["terminos.html"] = salida.pop("condiciones-uso.html")
            errores = MOD.comprobar(salida)
        finally:
            MOD.PAGINAS.clear()
            MOD.PAGINAS.update(original)
        self.assertTrue(any("condiciones-uso.html" in e for e in errores))


if __name__ == "__main__":
    unittest.main()


class TestEnlacesCampana(unittest.TestCase):
    """R15: /g/<campaña>/ con tarjeta de Facebook y redirección por dispositivo."""

    @classmethod
    def setUpClass(cls):
        cls.salida = MOD.construir()

    def test_una_pagina_por_campana(self):
        for c in MOD.campanas():
            self.assertIn(f"g/{c}/index.html", self.salida)

    def test_enlaces_con_campana(self):
        doc = self.salida["g/pasion/index.html"]
        self.assertIn("https://apps.apple.com/app/apple-store/id6759716898?pt=128264524&ct=fb_grupo_pasion&mt=8", doc)
        self.assertIn("utm_source%3Dfacebook%26utm_medium%3Dgrupo%26utm_campaign%3Dpasion", doc)

    def test_tarjeta_canonical_base_y_noindex(self):
        doc = self.salida["g/norte/index.html"]
        self.assertIn('<link rel="canonical" href="https://romanicomaps.com/g/norte/">', doc)
        self.assertIn('<meta property="og:url" content="https://romanicomaps.com/g/norte/">', doc)
        self.assertIn('<meta property="og:image" content="https://romanicomaps.com/img/og-romanicomaps.jpg">', doc)
        self.assertIn('<base href="/">', doc)
        self.assertIn('content="noindex, follow"', doc)

    def test_fuera_del_sitemap(self):
        self.assertNotIn("/g/", self.salida["sitemap.xml"])

    def test_nombre_de_campana_no_valido(self):
        self.assertIsNone(MOD.RE_CAMPANA.match("Pasión con espacios"))
        self.assertIsNotNone(MOD.RE_CAMPANA.match("romanico-espana"))


class TestPortadaPortugues(unittest.TestCase):
    """CMO-PT2: portada en portugués de Portugal en /pt/."""

    @classmethod
    def setUpClass(cls):
        cls.salida = MOD.construir()
        cls.pt = cls.salida["pt/index.html"]

    def test_idioma_canonical_y_base(self):
        self.assertIn('<html lang="pt-PT">', self.pt)
        self.assertIn('<link rel="canonical" href="https://romanicomaps.com/pt/">', self.pt)
        self.assertIn('<base href="/">', self.pt)
        self.assertIn('content="pt_PT"', self.pt)

    def test_hreflang_reciproco(self):
        for doc in (self.pt, self.salida["index.html"]):
            self.assertIn('<link rel="alternate" hreflang="es" href="https://romanicomaps.com/">', doc)
            self.assertIn('<link rel="alternate" hreflang="pt-PT" href="https://romanicomaps.com/pt/">', doc)

    def test_botones_con_campana_portugal(self):
        self.assertIn("apps.apple.com/pt/app/id6759716898?pt=128264524&amp;ct=web_portugal", self.pt)
        self.assertIn("hl=pt_PT&amp;referrer=utm_source%3Dweb%26utm_medium%3Dlanding%26utm_campaign%3Dportugal", self.pt)

    def test_en_el_sitemap(self):
        self.assertIn("<loc>https://romanicomaps.com/pt/</loc>", self.salida["sitemap.xml"])

    def test_l8_legales_en_portugues_con_selector(self):
        for archivo in MOD.URLS_LEGALES:
            es, pt = self.salida[archivo], self.salida[f"pt/{archivo}"]
            # Las URL en español no cambian (L6) y siguen en español.
            self.assertIn(f'<link rel="canonical" href="https://romanicomaps.com/{archivo}">', es)
            self.assertIn('<html lang="es">', es)
            self.assertIn('<html lang="pt-PT">', pt)
            self.assertIn(f'<link rel="canonical" href="https://romanicomaps.com/pt/{archivo}">', pt)
            # Selector en los dos sentidos.
            self.assertIn(f'<a href="pt/{archivo}" hreflang="pt-PT" lang="pt-PT">PT</a>', es)
            self.assertIn(f'<a href="{archivo}" hreflang="es" lang="es">ES</a>', pt)
            for doc in (es, pt):
                self.assertIn(f'hreflang="pt-PT" href="https://romanicomaps.com/pt/{archivo}"', doc)
                self.assertIn(f'hreflang="es" href="https://romanicomaps.com/{archivo}"', doc)

    def test_portada_pt_enlaza_las_legales_en_portugues(self):
        for archivo in MOD.URLS_LEGALES:
            self.assertIn(f'<a href="pt/{archivo}">', self.pt)
