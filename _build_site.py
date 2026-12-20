# -*- coding: utf-8 -*-
"""Genera el sitio estatico de romanicomaps.com.

Escribe: index.html (portada), las paginas tematicas (mapa, iglesias, rutas,
monasterios; contenido en _src/paginas/), las legales (_src/*.md), sitemap.xml,
robots.txt y CNAME. Todas con la identidad comun de _src/marca.css.
No toca: las fichas /i/ (las genera _fichas/ con la misma identidad).

REGLAS (detalle en _src/README.md):
  * Nunca se edita a mano index.html ni las paginas legales: se editan los
    ficheros de _src/ y, si hace falta, este script.
  * El SEO (title, description, canonical, Open Graph, datos estructurados)
    vive SOLO aqui, en PAGINAS y en datos_estructurados(). Asi no se pierde
    al regenerar (es lo que paso el 2026-07-06).
  * Antes de escribir, comprueba el resultado. Si algo falla, no escribe nada.

Uso:
  python3 _build_site.py               genera, comprueba y escribe lo que cambie
  python3 _build_site.py --comprobar   solo comprueba lo que hay ahora en disco
"""
import datetime
import html
import json
import pathlib
import re
import sys

import qrcode

RAIZ = pathlib.Path(__file__).resolve().parent
SRC = RAIZ / "_src"
HOY = datetime.date.today()
sys.path.insert(0, str(SRC))
import marca  # noqa: E402  identidad común con las fichas (_src/marca.py + marca.css)

# --- Datos del sitio -----------------------------------------------------------
# Los comunes con las fichas vienen de _src/marca.py. Dominio canonico: el apex;
# www.romanicomaps.com redirige (301) aqui, asi que un canonical con www seria
# una senal contradictoria.
DOMINIO = marca.DOMINIO
NOMBRE = marca.NOMBRE
EMPRESA = "GATE2K MANAGEMENT SOLUTIONS S.L.N.E."
EMAIL = marca.EMAIL
APP_URL = marca.APP_URL
PLAY_URL = marca.PLAY_URL
IMAGEN_SOCIAL = "img/og-romanicomaps.jpg"   # 1200x630, para WhatsApp, redes, etc.
LOGO = marca.LOGO
CIFRA = marca.CIFRA_IGLESIAS

# Precio de Premium (lo que cobran las tiendas). Se usa en la portada y en la FAQ.
PRECIO_PRIMER_ANIO = "0,99 €"
PRECIO_RENOVACION = "2,99 €"

# Newsletter (formulario de Brevo, lista #4 "RM · Newsletter", doble confirmacion).
# STAND-BY (decision de Antonio, 2026-10-08): no se publica en la web hasta ~500 descargas.
NEWSLETTER_WEB = False
NEWSLETTER_FORM = "https://c490c023.sibforms.com/v2/serve/MUIFAKGHIiZIQKfViQYdo1N_2WUCwVhYNNQHwSeqjwTv_0Zu6bWOEwTSvGjW0pr7wAv4OtV_teuEhHEzgwFsM0eGyWOCYCyLJAof_WmL33IUATdbwMB3kVmAyT7eM-IgMcgeE0hcBhZ1xwcutg-ctchuMNGQamxNtwuWoPm91A361hd9LEuoHcXi9ZU4kXhq13F8dr9qtaoCfj73MA=="
NEWSLETTER_LEGAL = ("Tus datos se tratan con Brevo, nuestro proveedor de email. Te enviaremos un correo para "
  "confirmar el alta y podrás darte de baja en cualquier momento desde cualquier envío. "
  "Más información en la <a href=\"privacidad.html\">política de privacidad</a>.")

# Preguntas frecuentes: UNA sola lista para el texto visible y para el esquema FAQPage
# (Google exige que coincidan). Texto plano, sin HTML.
FAQ = [
    ("¿Qué es Románico Maps?",
     f"Románico Maps es una aplicación para iPhone y Android que reúne en un mapa {CIFRA} iglesias, "
     "ermitas y monasterios románicos geolocalizados, con su datación, su historia, su estado de "
     "conservación y sus restos románicos, y el Camino de Santiago, con sus etapas y kilómetros."),
    ("¿Necesito registrarme para usar la app?",
     "No. El mapa, la búsqueda y la navegación funcionan sin cuenta. El registro gratuito añade "
     "favoritos, valoraciones y comentarios."),
    ("¿Qué incluye la suscripción Premium y cuánto cuesta?",
     f"Premium retira los anuncios y te da un mapa más amplio, filtrado avanzado, fichas académicas y la "
     f"galería fotográfica completa, incluidas tus propias fotos en los comentarios. Además, ayuda a "
     f"expandir la comunidad. Cuesta {PRECIO_PRIMER_ANIO} el primer año y, después, "
     f"{PRECIO_RENOVACION} al año. Se gestiona desde la tienda de tu dispositivo."),
    ("¿Puedo usar Románico Maps para preparar rutas románicas?",
     "Sí. Puedes marcar como favoritas las iglesias que quieres ver y filtrar el mapa solo con ellas, y activar "
     "el Camino de Santiago con el botón de la vieira para ver sus etapas y las iglesias románicas que quedan "
     "junto a ellas. Al elegir una iglesia, la app pasa su ubicación a tu aplicación de navegación. Más "
     "adelante podrás crear tus propias rutas románicas y seguir rutas recomendadas."),
    ("¿Cómo veo el Camino de Santiago en el mapa?",
     "Toca el botón de la vieira, a la derecha del mapa. Aparece el trazado del Camino de Santiago, cada ruta "
     "de un color. Toca un tramo para ver la ruta, la etapa y sus kilómetros. Vuelve a tocar la vieira para "
     "ocultarlo."),
    ("¿Qué rutas del Camino de Santiago incluye?",
     "Las 62 rutas del trazado oficial del IGN-CNIG y la Federación de Asociaciones de Amigos del Camino de "
     "Santiago en España y Portugal: el Camino Francés, el del Norte, el Primitivo, el Portugués, la Vía de la "
     "Plata y muchas más, con sus 880 etapas."),
    ("¿Qué tipo de patrimonio incluye la app?",
     "Principalmente iglesias, ermitas, monasterios, colegiatas y catedrales románicas, además de "
     "templos prerrománicos, cada uno con su ficha y su ubicación."),
    ("He visto un dato incorrecto en una iglesia",
     f"Gracias por ayudarnos a mejorar el catálogo. Escríbenos a {EMAIL} con el nombre de la iglesia y su "
     "localidad, o deja un comentario en su ficha indicando el error. Revisamos todos."),
]

# Paginas que genera este script. La clave es el fichero; el resto, su SEO.
PAGINAS = {
    "index.html": dict(
        titulo="Románico Maps | Mapa del románico y del Camino de Santiago",
        descripcion=(f"{CIFRA[0].upper() + CIFRA[1:]} iglesias y monasterios románicos geolocalizados y el Camino de Santiago "
                     "en el mapa, con datación, historia y estado. Gratis en iPhone y Android."),
        og_tipo="website", prioridad="1.0", frecuencia="monthly", alternos="portada"),
    # CMO-PT2: portada en portugués (pt-PT). Contenido en _src/paginas/pt-index.html; la genera pagina_pt().
    "pt/index.html": dict(
        titulo="Románico Maps · Igrejas românicas de Portugal e Espanha", nombre="Románico Maps em português",
        descripcion=("Quase 7.000 igrejas românicas de Espanha e 184 de Portugal num só mapa, com ficha, "
                     "fotografias e como lá chegar. Aplicação gratuita para iPhone e Android."),
        idioma="pt-PT", og_tipo="website", prioridad="0.9", frecuencia="monthly", alternos="portada"),
    # R27-b: portada en inglés. Contenido en _src/paginas/en-index.html; la genera pagina_en().
    "en/index.html": dict(
        titulo="Románico Maps · The Camino de Santiago and Romanesque Spain & Portugal", nombre="Románico Maps in English",
        descripcion=("The Camino de Santiago and more than 7,000 Romanesque churches across Spain and Portugal on one "
                     "map, with stages and history. Free for iPhone and Android."),
        idioma="en", og_tipo="website", prioridad="0.9", frecuencia="monthly", alternos="portada"),
    # Tematicas: contenido en _src/paginas/<fichero>; aqui solo su SEO.
    "mapa-romanico-espana.html": dict(
        titulo="Mapa del románico en España | Románico Maps", nombre="Mapa del románico en España",
        etiqueta="Mapa del románico", cuerpo="paginas/mapa-romanico-espana.html",
        descripcion="Explora un mapa interactivo del románico en España con iglesias, ermitas, monasterios y catedrales geolocalizadas.",
        og_tipo="article", prioridad="0.8", frecuencia="monthly"),
    "iglesias-romanicas.html": dict(
        titulo="Iglesias románicas en España | Románico Maps", nombre="Iglesias románicas en España",
        etiqueta="Iglesias románicas", cuerpo="paginas/iglesias-romanicas.html",
        descripcion="Encuentra iglesias románicas en España con ubicación, fotografías, datos históricos y filtros para preparar visitas culturales.",
        og_tipo="article", prioridad="0.8", frecuencia="monthly"),
    "rutas-romanicas.html": dict(
        titulo="Rutas románicas por España | Románico Maps", nombre="Rutas románicas por España",
        etiqueta="Rutas románicas", cuerpo="paginas/rutas-romanicas.html",
        descripcion="Prepara tus rutas románicas: localiza iglesias, ermitas y monasterios en el mapa, guárdalos como favoritos y llévalos seleccionados de casa.",
        og_tipo="article", prioridad="0.8", frecuencia="monthly"),
    "monasterios-romanicos.html": dict(
        titulo="Monasterios románicos en España | Románico Maps", nombre="Monasterios románicos en España",
        etiqueta="Monasterios románicos", cuerpo="paginas/monasterios-romanicos.html",
        descripcion="Descubre monasterios románicos en España y otros enclaves medievales con Románico Maps, una guía geolocalizada del patrimonio románico.",
        og_tipo="article", prioridad="0.8", frecuencia="monthly"),
    "privacidad.html": dict(
        titulo="Política de privacidad · Románico Maps",
        descripcion="Política de privacidad de la app y la web de Románico Maps: qué datos se tratan, para qué y cómo ejercer tus derechos.",
        og_tipo="article", prioridad="0.3", frecuencia="yearly", fuente="politica_privacidad.md", cabecera="Privacidad",
        alternos="legal:privacidad.html"),
    "aviso-legal.html": dict(
        titulo="Aviso legal · Románico Maps",
        descripcion="Aviso legal de Románico Maps: titular del sitio y de la app, condiciones de acceso y propiedad intelectual.",
        og_tipo="article", prioridad="0.3", frecuencia="yearly", fuente="aviso_legal.md", cabecera="Aviso legal",
        alternos="legal:aviso-legal.html"),
    "agradecimientos.html": dict(
        titulo="Agradecimientos y fuentes · Románico Maps",
        descripcion="Fuentes y agradecimientos de Románico Maps, proyecto dedicado a la difusión del arte románico y el patrimonio románico.",
        og_tipo="article", prioridad="0.3", frecuencia="yearly", fuente="agradecimientos.md", cabecera="Agradecimientos",
        alternos="legal:agradecimientos.html"),
    "condiciones-uso.html": dict(
        titulo="Condiciones de uso · Románico Maps",
        descripcion="Condiciones de uso de Románico Maps y de la suscripción Premium.",
        og_tipo="article", prioridad="0.3", frecuencia="yearly", fuente="condiciones_uso.md", cabecera="Condiciones de uso",
        alternos="legal:condiciones-uso.html"),
    # R21-b: política de cookies (texto de Antonio revisado en Codex; se enlaza desde el aviso y el pie).
    "cookies.html": dict(
        titulo="Política de cookies · Románico Maps",
        descripcion="Qué cookies usa romanicomaps.com, para qué sirven y cómo aceptarlas, rechazarlas o retirar el consentimiento.",
        og_tipo="article", prioridad="0.3", frecuencia="yearly", fuente="politica_cookies.md", cabecera="Cookies",
        alternos="legal:cookies.html"),
    "pt/cookies.html": dict(
        titulo="Política de cookies · Románico Maps", idioma="pt-PT",
        descripcion="Que cookies utiliza romanicomaps.com, para que servem e como aceitá-los, recusá-los ou retirar o consentimento.",
        og_tipo="article", prioridad="0.3", frecuencia="yearly", fuente="pt/politica_cookies.md",
        cabecera="Cookies", alternos="legal:cookies.html"),
    # L8: legales en portugués (pt-PT), traducción literal de las españolas. Fuentes en _src/pt/;
    # las genera documento_pt(). Mismo nombre de fichero bajo /pt/; las URL en español no cambian.
    "pt/privacidad.html": dict(
        titulo="Política de privacidade · Románico Maps", idioma="pt-PT",
        descripcion=("Política de privacidade da aplicação e do site Románico Maps: que dados são tratados, "
                     "para quê e como exercer os seus direitos."),
        og_tipo="article", prioridad="0.3", frecuencia="yearly", fuente="pt/politica_privacidad.md",
        cabecera="Privacidade", alternos="legal:privacidad.html"),
    "pt/aviso-legal.html": dict(
        titulo="Aviso legal · Románico Maps", idioma="pt-PT",
        descripcion=("Aviso legal do Románico Maps: titular do site e da aplicação, condições de acesso "
                     "e propriedade intelectual."),
        og_tipo="article", prioridad="0.3", frecuencia="yearly", fuente="pt/aviso_legal.md",
        cabecera="Aviso legal", alternos="legal:aviso-legal.html"),
    "pt/agradecimientos.html": dict(
        titulo="Agradecimentos e fontes · Románico Maps", idioma="pt-PT",
        descripcion=("Fontes e agradecimentos do Románico Maps, projeto dedicado à divulgação da arte "
                     "românica e do património românico."),
        og_tipo="article", prioridad="0.3", frecuencia="yearly", fuente="pt/agradecimientos.md",
        cabecera="Agradecimentos", alternos="legal:agradecimientos.html"),
    "pt/condiciones-uso.html": dict(
        titulo="Condições de utilização · Románico Maps", idioma="pt-PT",
        descripcion="Condições de utilização do Románico Maps e da subscrição Premium.",
        og_tipo="article", prioridad="0.3", frecuencia="yearly", fuente="pt/condiciones_uso.md",
        cabecera="Condições de utilização", alternos="legal:condiciones-uso.html"),
}

# Paginas tematicas (generadas desde _src/paginas/, con bloque de descarga y enlaces cruzados).
TEMATICAS = [a for a, p in PAGINAS.items() if "cuerpo" in p]
LEGALES = [a for a, p in PAGINAS.items() if "fuente" in p and p.get("idioma", "es") == "es"]
LEGALES_PT = [a for a, p in PAGINAS.items() if "fuente" in p and p.get("idioma", "es").startswith("pt")]   # L8
# L6: estas cuatro URLs las enlazan la app (1.7.14+), el paywall de RevenueCat,
# el EULA de App Store Connect y el estado de operador de Play Console.
# No se pueden borrar ni renombrar sin cambiar esos cuatro sitios.
URLS_LEGALES = ("condiciones-uso.html", "privacidad.html", "aviso-legal.html", "agradecimientos.html")


# hreflang (CMO-PT2): grupos de páginas equivalentes en cada idioma. Una página con
# alternos="<grupo>" enlaza a todas las de su grupo (Google exige que sea recíproco).
ALTERNOS = {
    "portada": {"es": "index.html", "pt-PT": "pt/index.html", "en": "en/index.html", "x-default": "index.html"},
}
# L8: cada legal en español con su hermana en /pt/.
ALTERNOS.update({f"legal:{a}": {"es": a, "pt-PT": f"pt/{a}", "x-default": a}
                 for a in URLS_LEGALES + ("cookies.html",)})


# --- Utilidades ----------------------------------------------------------------
def url_de(archivo):
    if archivo == "index.html":
        return f"{DOMINIO}/"
    if archivo.endswith("/index.html"):   # p. ej. g/pasion/index.html → /g/pasion/
        return f"{DOMINIO}/{archivo[:-len('index.html')]}"
    return f"{DOMINIO}/{archivo}"


def esc(texto):
    return html.escape(texto, quote=True)


def qr_svg(data, module=4, color="#231D15"):
    qr = qrcode.QRCode(error_correction=qrcode.constants.ERROR_CORRECT_M, border=2)
    qr.add_data(data)
    qr.make(fit=True)
    m = qr.get_matrix()
    size = len(m) * module
    parts = [f"M{x*module},{y*module}h{module}v{module}h-{module}z"
             for y, row in enumerate(m) for x, v in enumerate(row) if v]
    return (f'<svg viewBox="0 0 {size} {size}" xmlns="http://www.w3.org/2000/svg" '
            f'role="img" aria-label="Código QR de descarga">'
            f'<path d="{"".join(parts)}" fill="{color}"/></svg>')


def rellenar(plantilla, valores, nombre):
    """Sustituye las marcas {{ASI}}. Para en seco si falta o sobra alguna."""
    marcas = set(re.findall(r"\{\{([A-Z_]+)\}\}", plantilla))
    faltan = marcas - valores.keys()
    sobran = valores.keys() - marcas
    if faltan or sobran:
        raise SystemExit(f"STOP {nombre}: marcas sin valor {sorted(faltan)}; valores sin marca {sorted(sobran)}")
    return re.sub(r"\{\{([A-Z_]+)\}\}", lambda m: valores[m.group(1)], plantilla)


def sin_comentario_inicial(texto):
    return re.sub(r"\A\s*<!--.*?-->\s*", "", texto, count=1, flags=re.S)


def inline(t):
    t = re.sub(r'`([^`]+)`', r'<code>\1</code>', t)
    t = re.sub(r'\[([^\]]+)\]\(([^)]+)\)', r'<a href="\2">\1</a>', t)
    t = re.sub(r'\*\*([^*]+)\*\*', r'<strong>\1</strong>', t)
    t = re.sub(r'\*([^*]+)\*', r'<em>\1</em>', t)
    t = re.sub(r'(?<![\">/])\b([\w.+-]+@[\w.-]+\.\w+)\b', r'<a href="mailto:\1">\1</a>', t)
    return t


def md2html(md):
    out, ul, ol = [], [], []

    def flush_ul():
        nonlocal ul
        if ul:
            out.append("<ul>" + "".join(f"<li>{inline(x)}</li>" for x in ul) + "</ul>")
            ul = []

    def flush_ol():
        nonlocal ol
        if ol:
            out.append("<ol>" + "".join(f"<li>{inline(x)}</li>" for x in ol) + "</ol>")
            ol = []

    tabla = []

    def flush_tabla():
        """Tabla Markdown sencilla (R21-b): cabecera, separador |---| y filas."""
        nonlocal tabla
        if tabla:
            filas = [[inline(c.strip()) for c in f.strip().strip("|").split("|")]
                     for f in tabla if not re.match(r"^\|[\s:|-]+\|$", f.strip())]
            cab, cuerpo = filas[0], filas[1:]
            out.append('<div class="tabla"><table><thead><tr>' + "".join(f"<th>{c}</th>" for c in cab)
                       + "</tr></thead><tbody>" + "".join("<tr>" + "".join(f"<td>{c}</td>" for c in f) + "</tr>"
                                                        for f in cuerpo) + "</tbody></table></div>")
            tabla = []

    for raw in md.splitlines():
        line = raw.rstrip()
        if line.lstrip().startswith("|"):
            flush_ul(); flush_ol(); tabla.append(line); continue
        flush_tabla()
        if not line.strip():
            flush_ul(); flush_ol(); continue
        if line.startswith("### "):
            flush_ul(); flush_ol(); out.append(f"<h3>{inline(line[4:])}</h3>"); continue
        if line.startswith("## "):
            flush_ul(); flush_ol(); out.append(f"<h2>{inline(line[3:])}</h2>"); continue
        if line.startswith("# "):
            flush_ul(); flush_ol(); out.append(f"<h1>{inline(line[2:])}</h1>"); continue
        if line.strip() == "---":
            flush_ul(); flush_ol(); out.append("<hr>"); continue
        if line.startswith("- "):
            flush_ol(); ul.append(line[2:]); continue
        m = re.match(r'^\d+\.\s+(.*)', line)
        if m:
            flush_ul(); ol.append(m.group(1)); continue
        flush_ul(); flush_ol(); out.append(f"<p>{inline(line)}</p>")
    flush_ul(); flush_ol(); flush_tabla()
    return "\n".join(out)


# --- Cabecera comun (SEO) --------------------------------------------------------
FUENTES_PORTADA = marca.FUENTES


def cabecera(archivo, extra="", robots="index, follow"):
    p = PAGINAS[archivo]
    url = url_de(archivo)
    imagen = f"{DOMINIO}/{p.get('imagen', IMAGEN_SOCIAL)}"   # CMO-FB1: tarjeta propia por página
    t, d = esc(p["titulo"]), esc(p["descripcion"])
    idioma = p.get("idioma", "es")
    locale = "pt_PT" if idioma.startswith("pt") else "en_GB" if idioma.startswith("en") else "es_ES"
    alternos = "".join(f'<link rel="alternate" hreflang="{h}" href="{url_de(a)}">\n'
                       for h, a in ALTERNOS.get(p.get("alternos"), {}).items())
    return f"""<!DOCTYPE html>
<html lang="{idioma}"><head><meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{t}</title>
<meta name="description" content="{d}">
<meta name="robots" content="{robots}">
<link rel="canonical" href="{url}">
{alternos}<meta name="theme-color" content="#F1EADB">
<link rel="icon" href="{LOGO}">
<link rel="apple-touch-icon" href="{LOGO}">
<meta property="og:site_name" content="{esc(NOMBRE)}">
<meta property="og:title" content="{t}">
<meta property="og:description" content="{d}">
<meta property="og:image" content="{imagen}">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:url" content="{url}">
<meta property="og:type" content="{p['og_tipo']}">
<meta property="og:locale" content="{locale}">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{t}">
<meta name="twitter:description" content="{d}">
<meta name="twitter:image" content="{imagen}">
<meta name="apple-itunes-app" content="app-id=6759716898">
{extra}"""


def datos_estructurados():
    org = f"{DOMINIO}/#organization"
    grafo = {
        "@context": "https://schema.org",
        "@graph": [
            {"@type": "Organization", "@id": org, "name": EMPRESA, "url": f"{DOMINIO}/",
             "logo": f"{DOMINIO}/{LOGO}",
             "contactPoint": {"@type": "ContactPoint", "email": EMAIL,
                              "contactType": "customer support", "availableLanguage": ["es"]}},
            {"@type": "WebSite", "@id": f"{DOMINIO}/#website", "url": f"{DOMINIO}/", "name": NOMBRE,
             "description": "Guía visual de las iglesias románicas de la Península Ibérica.",
             "inLanguage": "es", "publisher": {"@id": org}},
            {"@type": ["MobileApplication", "SoftwareApplication"], "@id": f"{DOMINIO}/#app",
             "name": NOMBRE, "applicationCategory": "TravelApplication", "operatingSystem": "iOS, Android",
             "url": f"{DOMINIO}/", "image": f"{DOMINIO}/{IMAGEN_SOCIAL}",
             "description": (f"Aplicación móvil con {CIFRA} iglesias, ermitas y monasterios románicos "
                             "geolocalizados, con su datación, historia, estado de conservación y restos románicos."),
             "offers": {"@type": "Offer", "price": "0", "priceCurrency": "EUR"},
             "publisher": {"@id": org}, "sameAs": [APP_URL, PLAY_URL]},
            {"@type": "FAQPage", "@id": f"{DOMINIO}/#faq",
             "mainEntity": [{"@type": "Question", "name": q,
                             "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in FAQ]},
        ],
    }
    texto = json.dumps(grafo, ensure_ascii=False, indent=2).replace("</", "<\\/")
    return f'<script type="application/ld+json">\n{texto}\n</script>'


# --- Portada ---------------------------------------------------------------------
def faq_html():
    bloques = []
    for i, (q, a) in enumerate(FAQ):
        abierto = " open" if i == 0 else ""
        bloques.append(f"        <details{abierto}><summary>{esc(q)}</summary><p>{esc(a)}</p></details>")
    return "\n".join(bloques)


# --- R19: bloque temporal con un código de canje en la portada ----------------------------
# Sin precios. Se ve solo entre DESDE y HASTA (hora de Madrid), con doble cierre: el
# generador deja de incluirlo pasado HASTA y, mientras siga publicado, el navegador lo
# oculta fuera de fechas (sin JavaScript no se ve nunca). Para quitarlo: PROMO = None.
# Última campaña: BLACKFRIDAY (R19), del 27-nov al 1-dic de 2026; retirada el 2-dic.
# Ejemplo para la próxima:
#   PROMO = dict(codigo="…", campana="…", titulo="…", fechas="del … al …",
#                desde="AAAA-MM-DDT00:00:00+01:00", hasta="AAAA-MM-DDT23:59:59+01:00")
PROMO = None


def bloque_promo():
    p = PROMO
    if not p or HOY > datetime.date.fromisoformat(p["hasta"][:10]):
        return ""
    # Como R15: con `pt` para que App Store Connect atribuya la descarga a la campaña `ct`.
    ios = (f"https://apps.apple.com/app/apple-store/id{marca.APP_ID}"
           f"?pt={APP_STORE_PT}&ct=web_bloque_{p['campana']}&mt=8")
    android = marca.url_play(utm_source="web", utm_medium="bloque", utm_campaign=p["campana"])
    canje_ios = f"https://apps.apple.com/redeem?ctx=offercodes&id={marca.APP_ID}&code={p['codigo']}"
    c = esc(p["codigo"])
    return f'''<section id="promo" class="promo" aria-label="{esc(p['titulo'])}" hidden data-desde="{p['desde']}" data-hasta="{p['hasta']}">
  <div class="wrap">
    <p class="rubrica">{esc(p['titulo'])} · {esc(p['fechas'])}</p>
    <h2>3 meses de Premium <em>gratis</em></h2>
    <p class="promo__codigo">Código <strong>{c}</strong></p>
    <div class="promo__pasos">
      <div><h3>En iPhone</h3><ol><li>Instala Románico Maps.</li><li><a href="{canje_ios.replace("&", "&amp;")}">Canjea el código en el App Store</a>: se abre con el código ya escrito.</li></ol></div>
      <div><h3>En Android</h3><ol><li>Instala Románico Maps y crea tu cuenta gratuita.</li><li>En <em>Cuenta → Canjear código</em>, escribe <strong>{c}</strong>.</li></ol></div>
    </div>
{marca.insignias(play_url=android, app_url=ios, sangria="    ")}
    <p class="promo__letra">Solo para quien aún no ha probado Premium. Un código por cuenta. Canjes limitados.</p>
  </div>
</section>
<script>(function(){{var b=document.getElementById("promo"),n=Date.now();
if(b&&n>=Date.parse(b.dataset.desde)&&n<=Date.parse(b.dataset.hasta))b.hidden=false;}})();</script>
'''


def portada():
    css = marca.css() + (SRC / "portada.css").read_text(encoding="utf-8")
    cuerpo = sin_comentario_inicial((SRC / "portada.html").read_text(encoding="utf-8"))
    cuerpo = rellenar(cuerpo, {
        "TIENDAS": marca.insignias(), "EMAIL": EMAIL, "FAQ": faq_html(),
        "QR_APP": qr_svg(marca.url_app_store("web_qr")),
        "QR_PLAY": qr_svg(marca.url_play(utm_source=marca.CAMPANA_WEB, utm_medium="qr")),
        "PRECIO_PRIMER_ANIO": PRECIO_PRIMER_ANIO, "PRECIO_RENOVACION": PRECIO_RENOVACION,
        "ANIO": str(HOY.year),
        "ENLACE_NEWSLETTER": '\n      <a href="newsletter.html">Newsletter</a>' if NEWSLETTER_WEB else "",
        "PROMO": bloque_promo(),
        # R27-a: botones de la sección del Camino de Santiago, medidos aparte (utm_content=camino).
        "TIENDAS_CAMINO": marca.insignias(
            play_url=marca.url_play(utm_source=marca.CAMPANA_WEB, utm_medium="boton", utm_content="camino"),
            app_url=marca.url_app_store("web_camino"), sangria="      "),
    }, "portada.html")
    extra = ('<link rel="preload" as="image" href="img/beato-silos-dragon.webp">\n'
             f"{FUENTES_PORTADA}\n{datos_estructurados()}\n<style>\n{css}</style>")
    return cabecera("index.html", extra) + "</head>\n<body>\n" + cuerpo + "</body></html>\n"


# --- Paginas interiores (tematicas y legales) --------------------------------------
# Misma identidad que la portada y las fichas: marca.css + _src/interior.css.
def webpage_ld(archivo):
    p, url = PAGINAS[archivo], url_de(archivo)
    datos = {"@context": "https://schema.org", "@type": "WebPage", "@id": f"{url}#webpage", "url": url,
             "name": p["nombre"], "description": p["descripcion"], "inLanguage": p.get("idioma", "es"),
             "isPartOf": {"@id": f"{DOMINIO}/#website"}}
    texto = json.dumps(datos, ensure_ascii=False).replace("</", "<\\/")
    return f'<script type="application/ld+json">\n{texto}\n</script>\n'


def pie_interior():
    tem = "".join(f'\n    <a href="{a}">{esc(PAGINAS[a]["etiqueta"])}</a>' for a in TEMATICAS)
    leg = "".join(f'\n    <a href="{a}">{esc(PAGINAS[a]["cabecera"])}</a>' for a in LEGALES)
    if NEWSLETTER_WEB:
        leg += '\n    <a href="newsletter.html">Newsletter</a>'
    return (f'<footer class="pie"><div class="env">\n  <nav aria-label="El románico">\n    <a href="./">Portada</a>{tem}\n  </nav>\n'
            f'  <nav aria-label="Información legal">{leg}\n  </nav>\n'
            f'  <p>© {HOY.year} Románico Maps · GATE2K Management Solutions · romanicomaps.com</p>\n</div></footer>\n')


def pagina_interior(archivo, cuerpo_html, robots="index, follow", con_descarga=False):
    p = PAGINAS[archivo]
    css = marca.css() + (SRC / "interior.css").read_text(encoding="utf-8")
    ld = webpage_ld(archivo) if "nombre" in p else ""
    selector = ""
    if p.get("alternos"):   # L8: selector ES | PT en las legales con versión portuguesa
        css += (SRC / "idiomas.css").read_text(encoding="utf-8")
        selector = ('  <nav class="idiomas" aria-label="Idioma"><span aria-current="page">ES</span>'
                    f'<a href="{ALTERNOS[p["alternos"]]["pt-PT"]}" hreflang="pt-PT" lang="pt-PT">PT</a></nav>\n')
    bloque = ""
    if con_descarga:
        otras = "".join(f'<a href="{a}">{esc(PAGINAS[a]["etiqueta"])}</a>' for a in TEMATICAS if a != archivo)
        bloque = (f'<section class="cta">\n  <h2>Ver en <em>Románico Maps</em></h2>\n'
                  f'  <p>Mapa, fotografías y ficha completa de {CIFRA} iglesias románicas de la Península.</p>\n'
                  f'{marca.insignias(sangria="  ")}\n</section>\n'
                  f'<nav class="relacionadas" aria-label="Más sobre el románico">{otras}</nav>\n')
    return (cabecera(archivo, f"{marca.FUENTES}\n{ld}<style>\n{css}</style>", robots) + "</head>\n<body>\n"
            '<header class="cabecera"><div class="env barra">\n'
            f'  <a class="marca" href="./"><img src="{LOGO}" alt="" width="38" height="38"><span>Románico Maps</span></a>\n'
            + selector +
            '  <a class="btn btn--almagre" href="./#descargar">Descargar</a>\n</div></header>\n'
            f'<main class="env doc">\n{cuerpo_html}\n{bloque}</main>\n'
            + pie_interior() + "</body></html>\n")


def paginas_newsletter():
    """Solo si NEWSLETTER_WEB. La de confirmacion no se indexa."""
    PAGINAS["newsletter.html"] = dict(
        titulo="Newsletter · Románico Maps", cabecera="Newsletter", og_tipo="article",
        descripcion="Newsletter gratuita de Románico Maps: una iglesia, una escapada y un término del glosario cada semana.",
        prioridad="0.5", frecuencia="monthly")
    PAGINAS["newsletter-confirmada.html"] = dict(
        titulo="Alta confirmada · Románico Maps", cabecera="Newsletter", og_tipo="article",
        descripcion="Alta en la newsletter de Románico Maps confirmada.", sitemap=False)
    iframe = (f'<iframe class="nl-frame" src="{NEWSLETTER_FORM}" height="250" '
              f'title="Formulario de alta en la newsletter" loading="lazy" frameborder="0" scrolling="auto"></iframe>')
    alta = ("<h1>El románico, cada semana</h1>\n<p>Apúntate a la newsletter gratuita de Románico Maps: una iglesia "
            "para descubrir, una escapada de fin de semana y un término del glosario. Un correo a la semana, sin compromiso.</p>\n"
            f'{iframe}<p class="nl-legal">{NEWSLETTER_LEGAL}</p>')
    ok = ("<h1>¡Alta confirmada!</h1>\n<p>Gracias por suscribirte. El próximo envío de la newsletter llegará a tu correo.</p>\n"
          f'{marca.insignias(sangria="")}')
    return {"newsletter.html": pagina_interior("newsletter.html", alta),
            "newsletter-confirmada.html": pagina_interior("newsletter-confirmada.html", ok, robots="noindex, follow")}


# --- R15: enlaces cortos de campaña /g/<campaña>/ ------------------------------------------
# Provider token de App Store Connect (Analytics → Campañas): sin él, App Store
# Connect no atribuye la descarga a la campaña `ct`.
APP_STORE_PT = "128264524"
RE_CAMPANA = re.compile(r"^[a-z0-9][a-z0-9-]{1,38}[a-z0-9]$")


def campanas():
    """Nombres de _src/campanas.txt (sin comentarios ni líneas vacías), validados."""
    nombres = [l.strip() for l in (SRC / "campanas.txt").read_text(encoding="utf-8").splitlines()
               if l.strip() and not l.strip().startswith("#")]
    malos = [n for n in nombres if not RE_CAMPANA.match(n)]
    if malos or len(set(nombres)) != len(nombres):
        raise SystemExit(f"_src/campanas.txt: nombres no válidos o repetidos: {malos or nombres}")
    return nombres


def detalle_campanas():
    """CMO-FB1: etiquetas, tarjeta e idioma propios de algunas campañas (_src/campanas_detalle.json)."""
    f = SRC / "campanas_detalle.json"
    d = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}
    return {k: v for k, v in d.items() if not k.startswith("_")}


UTM = ("utm_source", "utm_medium", "utm_campaign", "utm_content")


def enlaces_campana(c, det=None):
    """(iOS, Android, web) con la campaña: ct + pt para App Store Connect; utm para Google Play
    y la web. Sin detalle, las etiquetas de R15 (facebook / grupo / <campaña>)."""
    det = det or {}
    ct = det.get("ct") or f"fb_grupo_{c}"
    if len(ct) > 40:
        raise SystemExit(f"campaña {c}: ct de más de 40 caracteres ({ct})")
    utm = {k: det[k] for k in UTM if det.get(k)} or dict(utm_source="facebook", utm_medium="grupo", utm_campaign=c)
    ios = f"https://apps.apple.com/app/apple-store/id{marca.APP_ID}?pt={APP_STORE_PT}&ct={ct}&mt=8"
    android = marca.url_play(**utm)
    web = f"{DOMINIO}/?" + "&".join(f"{k}={v}" for k, v in utm.items())
    return ios, android, web


def paginas_campana():
    """Una página por campaña: tarjeta para Facebook y redirección a la tienda
    según el dispositivo (iPhone/iPad → App Store; Android → Google Play;
    ordenador → los dos botones). Fuera del sitemap y con noindex."""
    salida = {}
    titulo = f"Románico Maps · Casi 7.000 iglesias románicas en tu bolsillo"
    detalles = detalle_campanas()
    sobran = sorted(set(detalles) - set(campanas()))
    if sobran:
        raise SystemExit(f"_src/campanas_detalle.json: campañas que no están en campanas.txt: {sobran}")
    for c in campanas():
        archivo = f"g/{c}/index.html"
        det = detalles.get(c, {})
        en = det.get("idioma") == "en"
        camino = c.startswith("camino-")
        if camino and en:
            t, desc = ("Románico Maps · The Camino de Santiago on the map",
                       "The Camino de Santiago on the map: every route with its stages and distances, and the "
                       "Romanesque churches nearby. Free for iPhone and Android.")
            h1, texto, conoce = ("The Camino de Santiago on the map",
                                 "Every route of the Camino de Santiago with its stages and distances, and the "
                                 "Romanesque churches along the way. Free for iPhone and Android (the app is in Spanish).",
                                 "Discover Románico Maps")
        elif camino:
            t, desc = ("Románico Maps · El Camino de Santiago, en el mapa",
                       "El Camino de Santiago en el mapa: cada tramo con su etapa y sus kilómetros, y las "
                       "iglesias románicas cercanas. Gratis para iPhone y Android.")
            h1, texto, conoce = ("El Camino de Santiago, en el mapa",
                                 "Cada tramo del Camino de Santiago con su etapa y sus kilómetros, y las iglesias "
                                 "románicas que te vas a encontrar. Gratis para iPhone y Android.",
                                 "Conoce Románico Maps")
        else:
            t, desc = (titulo, f"Descarga gratis Románico Maps: el mapa de las {CIFRA} iglesias románicas "
                                "de la Península, con fotos, fichas y cómo llegar.")
            h1, texto, conoce = ("Románico Maps", "Casi 7.000 iglesias románicas en tu bolsillo: mapa, fotos, "
                                 "fichas y cómo llegar. Gratis para iPhone y Android.", "Conoce Románico Maps")
        PAGINAS[archivo] = dict(titulo=t, cabecera="Descargar", og_tipo="website", sitemap=False, descripcion=desc)
        if det.get("imagen"):
            PAGINAS[archivo]["imagen"] = det["imagen"]
        if en:
            PAGINAS[archivo]["idioma"] = "en"
        ios, android, web = enlaces_campana(c, det)
        resto = f"else location.replace({json.dumps(web)});" if det.get("ordenador") == "web" else ""
        js = (f"<script>(function(){{var u=navigator.userAgent||'';"
              f"if(/bot|crawl|spider|facebookexternalhit|Facebot/i.test(u))return;"
              f"var ios=/iPhone|iPad|iPod/.test(u)||(navigator.platform==='MacIntel'&&navigator.maxTouchPoints>1);"
              f"if(ios)location.replace({json.dumps(ios)});"
              f"else if(/Android/i.test(u))location.replace({json.dumps(android)});{resto}}})();</script>")
        cuerpo = (f"<h1>{esc(h1)}</h1>\n<p>{esc(texto)}</p>\n"
                  f'{marca.insignias(play_url=android, app_url=ios, sangria="")}\n'
                  f'<p><a href="{esc(web) if det else "./"}">{esc(conoce)}</a></p>\n{js}')
        doc = pagina_interior(archivo, cuerpo, robots="noindex, follow")
        # Página anidada: <base> para que logo, estilos y enlaces relativos apunten a la raíz.
        salida[archivo] = doc.replace('<meta charset="UTF-8">', '<meta charset="UTF-8">\n<base href="/">', 1)
    return salida


# --- CMO-PT2: portada en portugués /pt/ ---------------------------------------------------
# Botones con la campaña «portugal» (convención R5, textos del CMO). Las insignias oficiales
# del repositorio están en español: aquí van botones de texto en portugués.
PT_IOS = f"https://apps.apple.com/pt/app/id{marca.APP_ID}?pt={APP_STORE_PT}&ct=web_portugal"
PT_PLAY = (f"{marca.PLAY_URL}&hl=pt_PT&referrer="
           "utm_source%3Dweb%26utm_medium%3Dlanding%26utm_campaign%3Dportugal")


def botones_pt(sangria=""):
    return (f'{sangria}<div class="botones-pt">\n'
            f'{sangria}  <a class="btn btn--tinta" href="{esc(PT_IOS)}">Descarregar na App Store</a>\n'
            f'{sangria}  <a class="btn btn--tinta" href="{esc(PT_PLAY)}">Disponível no Google Play</a>\n'
            f'{sangria}</div>')


def pagina_pt():
    cuerpo = sin_comentario_inicial((SRC / "paginas" / "pt-index.html").read_text(encoding="utf-8")).strip()
    cuerpo = rellenar(cuerpo, {"BOTOES": botones_pt("  ")}, "pt-index.html")
    return documento_pt("pt/index.html", cuerpo, (SRC / "pt.css").read_text(encoding="utf-8"))


def documento_pt(archivo, cuerpo_html, css_extra=""):
    """Página en portugués (portada /pt/ y legales L8): cabecera, selector ES | PT y pie en pt-PT."""
    p = PAGINAS[archivo]
    css = (marca.css() + (SRC / "interior.css").read_text(encoding="utf-8")
           + (SRC / "idiomas.css").read_text(encoding="utf-8") + css_extra)
    es = ALTERNOS[p["alternos"]]["es"]
    es = "./" if es == "index.html" else es
    ld = webpage_ld(archivo) if "nombre" in p else ""
    leg = "".join(f'\n    <a href="{a}">{esc(PAGINAS[a]["cabecera"])}</a>' for a in LEGALES_PT)
    doc = (cabecera(archivo, f"{marca.FUENTES}\n{ld}<style>\n{css}</style>") + "</head>\n<body>\n"
           '<header class="cabecera"><div class="env barra">\n'
           f'  <a class="marca" href="pt/"><img src="{LOGO}" alt="" width="38" height="38"><span>Románico Maps</span></a>\n'
           f'  <nav class="idiomas" aria-label="Idioma"><a href="{es}" hreflang="es" lang="es">ES</a>'
           '<span aria-current="page">PT</span><a href="en/" hreflang="en" lang="en">EN</a></nav>\n'
           '  <a class="btn btn--almagre" href="pt/#descarregar">Descarregar</a>\n</div></header>\n'
           f'<main class="env doc">\n{cuerpo_html}\n</main>\n'
           '<footer class="pie"><div class="env">\n'
           '  <nav aria-label="Idioma">\n    <a href="pt/">Início</a>\n'
           f'    <a href="{es}" hreflang="es" lang="es">Versión en español</a>\n  </nav>\n'
           f'  <nav aria-label="Informação legal">{leg}\n  </nav>\n'
           f'  <p>© {HOY.year} Románico Maps · GATE2K Management Solutions · romanicomaps.com</p>\n</div></footer>\n'
           "</body></html>\n")
    # Página anidada: <base> para que logo, estilos y enlaces relativos apunten a la raíz (como /g/).
    return doc.replace('<meta charset="UTF-8">', '<meta charset="UTF-8">\n<base href="/">', 1)


# --- R27-b: portada en inglés /en/ ----------------------------------------------------------
# Botones de texto en inglés (como /pt/): las insignias del repositorio están en español.
EN_IOS = f"https://apps.apple.com/app/id{marca.APP_ID}?pt={APP_STORE_PT}&ct=web_en"
EN_PLAY = (f"{marca.PLAY_URL}&hl=en&referrer="
           "utm_source%3Dweb%26utm_medium%3Dlanding%26utm_campaign%3Denglish")
# Legales: de momento enlazan a las españolas, avisando «(in Spanish)», hasta que estén traducidas (R27-b).
LEGALES_EN = [("privacidad.html", "Privacy (in Spanish)"), ("aviso-legal.html", "Legal notice (in Spanish)"),
              ("condiciones-uso.html", "Terms of use (in Spanish)"), ("cookies.html", "Cookies (in Spanish)"),
              ("agradecimientos.html", "Credits (in Spanish)")]


def botones_en(sangria=""):
    return (f'{sangria}<div class="botones-pt">\n'
            f'{sangria}  <a class="btn btn--tinta" href="{esc(EN_IOS)}">Download on the App Store</a>\n'
            f'{sangria}  <a class="btn btn--tinta" href="{esc(EN_PLAY)}">Get it on Google Play</a>\n'
            f'{sangria}</div>')


def pagina_en():
    archivo = "en/index.html"
    p = PAGINAS[archivo]
    cuerpo = sin_comentario_inicial((SRC / "paginas" / "en-index.html").read_text(encoding="utf-8")).strip()
    cuerpo = rellenar(cuerpo, {"BOTONES": botones_en("  ")}, "en-index.html")
    css = (marca.css() + (SRC / "interior.css").read_text(encoding="utf-8")
           + (SRC / "idiomas.css").read_text(encoding="utf-8") + (SRC / "pt.css").read_text(encoding="utf-8")
           + (SRC / "en.css").read_text(encoding="utf-8"))
    ld = webpage_ld(archivo) if "nombre" in p else ""
    leg = "".join(f'\n    <a href="{a}" hreflang="es">{esc(t)}</a>' for a, t in LEGALES_EN)
    doc = (cabecera(archivo, f"{marca.FUENTES}\n{ld}<style>\n{css}</style>") + "</head>\n<body>\n"
           '<header class="cabecera"><div class="env barra">\n'
           f'  <a class="marca" href="en/"><img src="{LOGO}" alt="" width="38" height="38"><span>Románico Maps</span></a>\n'
           '  <nav class="idiomas" aria-label="Language"><a href="./" hreflang="es" lang="es">ES</a>'
           '<a href="pt/" hreflang="pt-PT" lang="pt-PT">PT</a><span aria-current="page">EN</span></nav>\n'
           '  <a class="btn btn--almagre" href="en/#download">Download</a>\n</div></header>\n'
           f'<main class="env doc">\n{cuerpo}\n</main>\n'
           '<footer class="pie"><div class="env">\n'
           '  <nav aria-label="Language">\n    <a href="en/">Home</a>\n'
           '    <a href="./" hreflang="es" lang="es">Versión en español</a>\n'
           '    <a href="pt/" hreflang="pt-PT" lang="pt-PT">Versão em português</a>\n  </nav>\n'
           f'  <nav aria-label="Legal information">{leg}\n  </nav>\n'
           f'  <p>© {HOY.year} Románico Maps · GATE2K Management Solutions · romanicomaps.com</p>\n</div></footer>\n'
           "</body></html>\n")
    return doc.replace('<meta charset="UTF-8">', '<meta charset="UTF-8">\n<base href="/">', 1)


# --- sitemap.xml y robots.txt ------------------------------------------------------------
def lastmods_actuales():
    """Fecha de cada URL en el sitemap publicado (por ruta, con o sin www)."""
    f = RAIZ / "sitemap.xml"
    if not f.exists():
        return {}
    pares = re.findall(r"<loc>https?://(?:www\.)?romanicomaps\.com/([^<]*)</loc>\s*<lastmod>([^<]+)</lastmod>",
                       f.read_text(encoding="utf-8"))
    return {(ruta + "index.html" if ruta.endswith("/") or not ruta else ruta): fecha for ruta, fecha in pares}


def sitemap(salida):
    previas = lastmods_actuales()
    filas = []
    entradas = [(a, p["prioridad"], p["frecuencia"]) for a, p in PAGINAS.items() if p.get("sitemap", True)]
    for archivo, prioridad, frecuencia in entradas:
        disco = RAIZ / archivo
        sin_cambios = archivo not in salida or (disco.exists() and disco.read_text(encoding="utf-8") == salida[archivo])
        fecha = previas.get(archivo) if sin_cambios and previas.get(archivo) else HOY.isoformat()
        filas.append(f"  <url>\n    <loc>{url_de(archivo)}</loc>\n    <lastmod>{fecha}</lastmod>\n"
                     f"    <changefreq>{frecuencia}</changefreq>\n    <priority>{prioridad}</priority>\n  </url>")
    return ('<?xml version="1.0" encoding="UTF-8"?>\n'
            '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + "\n".join(filas) + "\n</urlset>\n")


def robots():
    # Las fichas /i/ tienen su propio sitemap (lo genera _fichas/). No poner Disallow: rompe su indexacion.
    return (f"User-agent: *\nAllow: /\n\nSitemap: {DOMINIO}/sitemap.xml\nSitemap: {DOMINIO}/i/sitemap.xml\n")


# --- Construccion ----------------------------------------------------------------------
def construir():
    """Devuelve {fichero: contenido} sin escribir nada."""
    salida = {"index.html": portada()}
    for archivo, p in list(PAGINAS.items()):
        if "fuente" in p:
            md = (SRC / p["fuente"]).read_text(encoding="utf-8")
            hacer = documento_pt if p.get("idioma", "es").startswith("pt") else pagina_interior   # L8
            salida[archivo] = hacer(archivo, md2html(md))
        elif "cuerpo" in p:
            cuerpo = sin_comentario_inicial((SRC / p["cuerpo"]).read_text(encoding="utf-8")).strip()
            salida[archivo] = pagina_interior(archivo, cuerpo, con_descarga=True)
    if NEWSLETTER_WEB:
        salida.update(paginas_newsletter())
    salida.update(paginas_campana())   # R15
    salida["pt/index.html"] = pagina_pt()   # CMO-PT2
    salida["en/index.html"] = pagina_en()   # R27-b
    salida["sitemap.xml"] = sitemap(salida)
    salida["robots.txt"] = robots()
    salida["CNAME"] = "romanicomaps.com"
    return salida


# --- Comprobaciones ----------------------------------------------------------------------
def _meta(doc, atributo, nombre):
    return re.findall(rf'<meta {atributo}="{re.escape(nombre)}" content="([^"]*)"', doc)


def comprobar_pagina(archivo, doc, existe):
    """Errores de SEO basico y de enlaces locales de una pagina HTML."""
    e = []
    url = url_de(archivo)
    idioma = PAGINAS.get(archivo, {}).get("idioma", "es")
    if f'<html lang="{idioma}">' not in doc:
        e.append(f"falta lang={idioma}")
    for h, a in ALTERNOS.get(PAGINAS.get(archivo, {}).get("alternos"), {}).items():
        if f'<link rel="alternate" hreflang="{h}" href="{url_de(a)}">' not in doc:
            e.append(f"falta hreflang {h}")
    if len(re.findall(r"<title>[^<]+</title>", doc)) != 1:
        e.append("debe tener exactamente un <title>")
    desc = _meta(doc, "name", "description")
    if len(desc) != 1 or not (50 <= len(html.unescape(desc[0])) <= 170):
        e.append("meta description ausente, repetida o fuera de 50-170 caracteres")
    canon = re.findall(r'<link rel="canonical" href="([^"]+)"', doc)
    if canon != [url]:
        e.append(f"canonical {canon} != {url}")
    for prop in ("og:title", "og:description", "og:image", "og:url", "og:type"):
        if len(_meta(doc, "property", prop)) != 1:
            e.append(f"falta {prop}")
    if _meta(doc, "property", "og:url") not in ([url], []):
        e.append("og:url distinto del canonical")
    for img in _meta(doc, "property", "og:image"):
        if img.startswith(DOMINIO + "/") and not existe(img[len(DOMINIO) + 1:]):
            e.append(f"og:image no existe: {img}")
    if not _meta(doc, "name", "twitter:card"):
        e.append("falta twitter:card")
    robots_meta = _meta(doc, "name", "robots")
    if not robots_meta or not robots_meta[0].startswith(("index", "noindex")):
        e.append("falta meta robots")
    if "www.romanicomaps.com" in doc:
        e.append("aparece www.romanicomaps.com (el dominio canonico es el apex)")
    for bloque in re.findall(r'<script type="application/ld\+json">(.*?)</script>', doc, re.S):
        try:
            json.loads(bloque)
        except ValueError as err:
            e.append(f"JSON-LD invalido: {err}")
    # Enlaces y recursos locales
    refs = re.findall(r'(?:src|href)="([^"]+)"', doc) + re.findall(r"url\(([^)]+)\)", doc)
    for ref in refs:
        ref = ref.strip("'\"")
        if re.match(r"^(https?:|mailto:|tel:|data:|#|\./?$|/$)", ref):
            continue
        ruta = ref.split("#")[0].split("?")[0]
        if ruta.endswith("/"):
            ruta += "index.html"   # p. ej. pt/ → pt/index.html
        if ruta and not existe(ruta):
            e.append(f"enlace o recurso local inexistente: {ref}")
    return [f"{archivo}: {x}" for x in e]


def comprobar(salida):
    """Lista de errores (vacia = todo bien)."""
    def existe(ruta):
        ruta = ruta.lstrip("/")   # R21-b: rutas absolutas del sitio (/fuentes/, /consentimiento.js)
        return ruta in salida or (RAIZ / ruta).exists()

    errores = []
    paginas = {a: c for a, c in salida.items() if a.endswith(".html")}
    for archivo in PAGINAS:
        if PAGINAS[archivo].get("sitemap", True) and archivo not in paginas:
            errores.append(f"{archivo}: no se ha generado")
    for archivo in URLS_LEGALES:
        if archivo not in PAGINAS or archivo not in paginas:
            errores.append(f"{archivo}: página legal ausente o renombrada (la enlazan la app, "
                           "el paywall y las tiendas; ver _src/README.md)")
    for archivo, doc in paginas.items():
        errores += comprobar_pagina(archivo, doc, existe)
        # Todas con la identidad común (y sin restos del estilo anterior).
        if "--pergamino" not in doc or "--piedra-2" in doc:
            errores.append(f"{archivo}: no usa la identidad común (_src/marca.css)")
        if len(re.findall(r"<h1[ >]", doc)) != 1:
            errores.append(f"{archivo}: debe haber exactamente un <h1>")
    for archivo in TEMATICAS:
        if '"@type": "WebPage"' not in paginas.get(archivo, ""):
            errores.append(f"{archivo}: faltan los datos estructurados WebPage")

    # Portada: datos estructurados, FAQ visible = FAQ del esquema, h1, contacto y tiendas.
    idx = salida.get("index.html", "")
    tipos, preguntas_ld = set(), []
    for bloque in re.findall(r'<script type="application/ld\+json">(.*?)</script>', idx, re.S):
        try:
            datos = json.loads(bloque)
        except ValueError:
            continue
        for nodo in datos.get("@graph", [datos]):
            t = nodo.get("@type")
            tipos.update(t if isinstance(t, list) else [t])
            if t == "FAQPage":
                preguntas_ld = [q["name"] for q in nodo.get("mainEntity", [])]
    for tipo in ("Organization", "WebSite", "MobileApplication", "FAQPage"):
        if tipo not in tipos:
            errores.append(f"index.html: falta {tipo} en los datos estructurados")
    visibles = [html.unescape(s) for s in re.findall(r"<summary>(.*?)</summary>", idx, re.S)]
    if len(visibles) < 3 or visibles != preguntas_ld:
        errores.append("index.html: las preguntas visibles no coinciden con el FAQPage")
    if len(re.findall(r"<h1[ >]", idx)) != 1:
        errores.append("index.html: debe haber exactamente un <h1>")
    for imprescindible in (f"mailto:{EMAIL}", APP_URL, PLAY_URL, "id=\"soporte\""):
        if imprescindible not in idx:
            errores.append(f"index.html: falta {imprescindible}")
    if re.search(r"\{\{[A-Z_]+\}\}", idx):
        errores.append("index.html: quedan marcas {{...}} sin rellenar")
    if CIFRA.lower() not in idx.lower():
        errores.append(f"index.html: no aparece la cifra del catálogo ({CIFRA})")
    for recurso in (marca.LOGO, marca.INSIGNIA_APPLE, marca.INSIGNIA_GOOGLE):  # también los usan las fichas
        if not existe(recurso):
            errores.append(f"falta {recurso} (lo usan la portada y las fichas)")

    # sitemap y robots
    sm = salida.get("sitemap.xml", "")
    for archivo in [a for a, p in PAGINAS.items() if p.get("sitemap", True)] + TEMATICAS:
        if f"<loc>{url_de(archivo)}</loc>" not in sm:
            errores.append(f"sitemap.xml: falta {archivo}")
    if "www.romanicomaps.com" in sm:
        errores.append("sitemap.xml: contiene www.romanicomaps.com")
    rb = salida.get("robots.txt", "")
    for linea in (f"Sitemap: {DOMINIO}/sitemap.xml", f"Sitemap: {DOMINIO}/i/sitemap.xml"):
        if linea not in rb:
            errores.append(f"robots.txt: falta '{linea}'")
    if re.search(r"^Disallow:\s*/\S*", rb, re.M):
        errores.append("robots.txt: hay un Disallow (romperia la indexacion de las fichas)")
    return errores


def en_disco():
    nombres = list(PAGINAS) + ["sitemap.xml", "robots.txt", "CNAME"]
    return {n: (RAIZ / n).read_text(encoding="utf-8") for n in nombres if (RAIZ / n).exists()}


def main(argv):
    if "--comprobar" in argv:
        errores = comprobar(en_disco())
        print("\n".join(errores) if errores else "COMPROBACION OK: el sitio en disco cumple todo")
        return 1 if errores else 0
    if NEWSLETTER_WEB is False:
        PAGINAS.pop("newsletter.html", None)
    salida = construir()
    errores = comprobar(salida)
    if errores:
        print("NO SE HA ESCRITO NADA. Errores:\n  - " + "\n  - ".join(errores))
        return 1
    cambiados = []
    for nombre, contenido in salida.items():
        destino = RAIZ / nombre
        destino.parent.mkdir(parents=True, exist_ok=True)
        if not destino.exists() or destino.read_text(encoding="utf-8") != contenido:
            destino.write_text(contenido, encoding="utf-8")
            cambiados.append(nombre)
    print("SITIO GENERADO OK. Cambiados: " + (", ".join(cambiados) if cambiados else "ninguno"))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
