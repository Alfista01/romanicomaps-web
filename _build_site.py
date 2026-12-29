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

from urllib.parse import quote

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
IMAGEN_SOCIAL = "img/og-portada-es.jpg"   # 1200x630, para WhatsApp, redes, etc. (la genera _src/generar_og_portada.py)
# R34 (CMO, 23-dic): tarjeta en el idioma de la página (las genera _src/generar_og_portada.py con el aspecto de la portada) y su texto alternativo
IMAGEN_SOCIAL_IDIOMA = {"es": IMAGEN_SOCIAL, "pt-PT": "img/og-portada-pt.jpg", "en": "img/og-portada-en.jpg"}
ALT_SOCIAL = {
    "es": "Románico Maps: Mil años te esperan a la vuelta de la carretera. Casi 7.000 iglesias románicas en tu bolsillo, gratis para iPhone y Android",
    "pt-PT": "Románico Maps: Mil anos à sua espera na próxima curva da estrada. Quase 7.000 igrejas românicas no seu bolso, grátis para iPhone e Android",
    "en": "Románico Maps: A thousand years await you just around the bend in the road. Nearly 7,000 Romanesque churches in your pocket, free for iPhone and Android",
}
LOGO = marca.LOGO
CIFRA = marca.CIFRA_IGLESIAS

# Precio de Premium (lo que cobran las tiendas). Se usa en la portada y en la FAQ.
PRECIO_ENTRADA = "1,99 €"   # los 6 primeros meses (R29, 29-dic-2026)
PRECIO_RENOVACION = "4,99 €"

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
     f"expandir la comunidad. Cuesta {PRECIO_ENTRADA} los primeros 6 meses y después "
     f"{PRECIO_RENOVACION} al año, o el plan mensual con 7 días gratis para probar. Si ya eres Premium, mantienes tu precio. La suscripción se gestiona desde la tienda de tu móvil."),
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

# --- Idiomas (Antonio, 20-dic-2026: «la página debe ser multilenguaje, y deben ser exactas en los 3 idiomas») ---
# Español en la raíz; portugués de Portugal en /pt/ e inglés en /en/, con los mismos nombres de fichero.
# Cada texto en portugués o en inglés es traducción exacta del español: si cambia uno, se cambian los tres.
IDIOMAS = ("es", "pt-PT", "en")
PREFIJO = {"es": "", "pt-PT": "pt/", "en": "en/"}
CORTO = {"es": "ES", "pt-PT": "PT", "en": "EN"}
CIFRAS = {"es": CIFRA, "pt-PT": "quase 7.000", "en": "almost 7,000"}
PRECIOS = {"es": (PRECIO_ENTRADA, PRECIO_RENOVACION), "pt-PT": ("1,99 €", "4,99 €"), "en": ("€1.99", "€4.99")}
UI = {
    "es": dict(inicio="./", descargar="Descargar", ancla="descargar", idioma="Idioma", tem="El románico",
               portada="Portada", legal="Información legal", qr="Código QR de descarga",
               cta_h2="Ver en <em>Románico Maps</em>",
               cta_p=f"Mapa, fotografías y ficha completa de {CIFRA} iglesias románicas de la Península.",
               relacionadas="Más sobre el románico"),
    "pt-PT": dict(inicio="pt/", descargar="Descarregar", ancla="descarregar", idioma="Idioma", tem="O românico",
                  portada="Início", legal="Informação legal", qr="Código QR de descarregamento",
                  cta_h2="Ver no <em>Románico Maps</em>",
                  cta_p="Mapa, fotografias e ficha completa de quase 7.000 igrejas românicas da Península.",
                  relacionadas="Mais sobre o românico"),
    "en": dict(inicio="en/", descargar="Download", ancla="download", idioma="Language", tem="Romanesque",
               portada="Home", legal="Legal information", qr="Download QR code",
               cta_h2="See it in <em>Románico Maps</em>",
               cta_p="Map, photographs and full church pages for almost 7,000 Romanesque churches across the Peninsula.",
               relacionadas="More on the Romanesque"),
}

FAQ_PT = [
    ("O que é o Románico Maps?",
     "O Románico Maps é uma aplicação para iPhone e Android que reúne num mapa quase 7.000 igrejas, "
     "ermidas e mosteiros românicos geolocalizados, com a sua datação, a sua história, o seu estado de "
     "conservação e os seus vestígios românicos, e o Caminho de Santiago, com as suas etapas e quilómetros."),
    ("Preciso de me registar para usar a aplicação?",
     "Não. O mapa, a pesquisa e a navegação funcionam sem conta. O registo gratuito acrescenta "
     "favoritas, avaliações e comentários."),
    ("O que inclui a subscrição Premium e quanto custa?",
     "O Premium retira os anúncios e dá-lhe um mapa mais amplo, filtragem avançada, fichas académicas e a "
     "galeria fotográfica completa, incluindo as suas próprias fotografias nos comentários. Além disso, ajuda a "
     f"expandir a comunidade. Custa {PRECIOS['pt-PT'][0]} nos primeiros 6 meses e depois "
     f"{PRECIOS['pt-PT'][1]} por ano, ou o plano mensal com 7 dias grátis para experimentar. Se já é Premium, mantém o seu preço. A subscrição é gerida na loja do seu telemóvel."),
    ("Posso usar o Románico Maps para preparar rotas românicas?",
     "Sim. Pode marcar como favoritas as igrejas que quer ver e filtrar o mapa só com elas, e ativar "
     "o Caminho de Santiago com o botão da vieira para ver as suas etapas e as igrejas românicas que ficam "
     "junto a elas. Ao escolher uma igreja, a aplicação passa a sua localização para a sua aplicação de "
     "navegação. Mais tarde poderá criar as suas próprias rotas românicas e seguir rotas recomendadas."),
    ("Como vejo o Caminho de Santiago no mapa?",
     "Toque no botão da vieira, à direita do mapa. Aparece o traçado do Caminho de Santiago, cada rota "
     "de uma cor. Toque num troço para ver a rota, a etapa e os seus quilómetros. Volte a tocar na vieira para "
     "o ocultar."),
    ("Que rotas do Caminho de Santiago inclui?",
     "As 62 rotas do traçado oficial do IGN-CNIG e da Federação de Associações de Amigos do Caminho de "
     "Santiago em Espanha e Portugal: o Caminho Francês, o do Norte, o Primitivo, o Português, a Via da "
     "Prata e muitas mais, com as suas 880 etapas."),
    ("Que tipo de património inclui a aplicação?",
     "Principalmente igrejas, ermidas, mosteiros, colegiadas e catedrais românicas, além de "
     "templos pré-românicos, cada um com a sua ficha e a sua localização."),
    ("Vi um dado incorreto numa igreja",
     f"Obrigado por nos ajudar a melhorar o catálogo. Escreva-nos para {EMAIL} com o nome da igreja e a sua "
     "localidade, ou deixe um comentário na sua ficha a indicar o erro. Revemos todos."),
]

FAQ_EN = [
    ("What is Románico Maps?",
     "Románico Maps is an app for iPhone and Android that brings together on one map almost 7,000 geolocated "
     "Romanesque churches, hermitages and monasteries, with their dating, their history, their state of "
     "conservation and their Romanesque remains, and the Camino de Santiago, with its stages and kilometres."),
    ("Do I need to register to use the app?",
     "No. The map, search and navigation work without an account. Free registration adds "
     "favourites, ratings and comments."),
    ("What does the Premium subscription include and how much does it cost?",
     "Premium removes the ads and gives you a wider map, advanced filtering, academic church pages and the "
     "full photo gallery, including your own photos in comments. It also helps the community grow. "
     f"It costs {PRECIOS['en'][0]} for the first 6 months, then {PRECIOS['en'][1]} a year, or the monthly plan with a 7-day free trial. If you’re already Premium, your price stays the same. "
     "Your subscription is managed from your phone’s app store."),
    ("Can I use Románico Maps to plan Romanesque routes?",
     "Yes. You can mark the churches you want to see as favourites and filter the map to show only those, and "
     "turn on the Camino de Santiago with the scallop-shell button to see its stages and the Romanesque churches "
     "beside them. When you choose a church, the app passes its location to your navigation app. Later on "
     "you will be able to create your own Romanesque routes and follow recommended routes."),
    ("How do I see the Camino de Santiago on the map?",
     "Tap the scallop-shell button on the right of the map. The Camino de Santiago appears, each route "
     "in its own colour. Tap a section to see the route, the stage and its kilometres. Tap the shell again "
     "to hide it."),
    ("Which routes of the Camino de Santiago are included?",
     "The 62 routes of the official route map by IGN-CNIG and the Federation of Associations of Friends of the "
     "Camino de Santiago in Spain and Portugal: the French Way, the Northern Way, the Primitive Way, the "
     "Portuguese Way, the Vía de la Plata and many more, with their 880 stages."),
    ("What kind of heritage does the app include?",
     "Mainly Romanesque churches, hermitages, monasteries, collegiate churches and cathedrals, as well as "
     "pre-Romanesque churches, each with its own page and location."),
    ("I've spotted incorrect information about a church",
     f"Thank you for helping us improve the catalogue. Email us at {EMAIL} with the church's name and town, "
     "or leave a comment on its page pointing out the error. We review them all."),
]
FAQS = {"es": FAQ, "pt-PT": FAQ_PT, "en": FAQ_EN}

# Paginas que genera este script. La clave es el fichero; el resto, su SEO.
PAGINAS = {
    "index.html": dict(
        titulo="Románico Maps | Mapa del románico y del Camino de Santiago",
        descripcion=(f"{CIFRA[0].upper() + CIFRA[1:]} iglesias y monasterios románicos geolocalizados y el Camino de Santiago "
                     "en el mapa, con datación, historia y estado. Gratis en iPhone y Android."),
        og_tipo="website", prioridad="1.0", frecuencia="monthly", alternos="portada"),
    # Portadas en portugués y en inglés: traducción exacta de la española (_src/portada.pt.html y .en.html).
    "pt/index.html": dict(
        titulo="Románico Maps | Mapa do românico e do Caminho de Santiago",
        descripcion=("Quase 7.000 igrejas e mosteiros românicos geolocalizados e o Caminho de Santiago no mapa, "
                     "com datação, história e estado. Grátis no iPhone e Android."),
        idioma="pt-PT", og_tipo="website", prioridad="0.9", frecuencia="monthly", alternos="portada"),
    "en/index.html": dict(
        titulo="Románico Maps | Map of the Romanesque and the Camino de Santiago",
        descripcion=("Almost 7,000 geolocated Romanesque churches and monasteries and the Camino de Santiago on the "
                     "map, with dating, history and condition. Free on iPhone and Android."),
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
    "romanico-camino-de-santiago.html": dict(
        titulo="Románico en el Camino de Santiago | Románico Maps", nombre="Románico en el Camino de Santiago",
        etiqueta="Románico en el Camino", cuerpo="paginas/romanico-camino-de-santiago.html",
        descripcion="Localiza iglesias románicas cerca del Camino de Santiago. Consulta ejemplos del Camino Francés, activa el trazado y planifica paradas por etapa.",
        og_tipo="article", prioridad="0.8", frecuencia="monthly"),
    "romanico-portugal.html": dict(
        titulo="Románico en Portugal: mapa e iglesias | Románico Maps", nombre="Románico en Portugal",
        etiqueta="Románico en Portugal", cuerpo="paginas/romanico-portugal.html",
        descripcion="Explora el románico de Portugal en el mapa y consulta fichas de monasterios como Pombeiro, Paço de Sousa y Vila Boa do Bispo.",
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
    # las genera pagina_interior(). Mismo nombre de fichero bajo /pt/; las URL en español no cambian.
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

# Temáticas y legales en /pt/ y /en/ (20-dic-2026): mismo nombre de fichero que las españolas.
# Contenido en _src/paginas/<pt|en>/ (temáticas) y _src/<pt|en>/ (legales); aquí solo su SEO.
TRAD_TEMATICAS = {
    "mapa-romanico-espana.html": {
        "pt-PT": ("Mapa do românico em Espanha | Románico Maps", "Mapa do românico em Espanha", "Mapa do românico",
                  "Explore um mapa interativo do românico em Espanha com igrejas, ermidas, mosteiros e catedrais geolocalizados."),
        "en": ("Map of Romanesque Spain | Románico Maps", "Map of Romanesque Spain", "Romanesque map",
               "Explore an interactive map of Romanesque Spain with geolocated churches, hermitages, monasteries and cathedrals.")},
    "iglesias-romanicas.html": {
        "pt-PT": ("Igrejas românicas em Espanha | Románico Maps", "Igrejas românicas em Espanha", "Igrejas românicas",
                  "Encontre igrejas românicas em Espanha com localização, fotografias, dados históricos e filtros para preparar visitas culturais."),
        "en": ("Romanesque churches in Spain | Románico Maps", "Romanesque churches in Spain", "Romanesque churches",
               "Find Romanesque churches in Spain with their location, photographs, history and filters to plan cultural visits.")},
    "rutas-romanicas.html": {
        "pt-PT": ("Rotas românicas por Espanha | Románico Maps", "Rotas românicas por Espanha", "Rotas românicas",
                  "Prepare as suas rotas românicas: localize igrejas, ermidas e mosteiros no mapa, guarde-os como favoritos e leve-os selecionados de casa."),
        "en": ("Romanesque routes across Spain | Románico Maps", "Romanesque routes across Spain", "Romanesque routes",
               "Plan your Romanesque routes: find churches, hermitages and monasteries on the map, save them as favourites and take them with you from home.")},
    "monasterios-romanicos.html": {
        "pt-PT": ("Mosteiros românicos em Espanha | Románico Maps", "Mosteiros românicos em Espanha", "Mosteiros românicos",
                  "Descubra mosteiros românicos em Espanha e outros locais medievais com o Románico Maps, um guia geolocalizado do património românico."),
        "en": ("Romanesque monasteries in Spain | Románico Maps", "Romanesque monasteries in Spain", "Romanesque monasteries",
               "Discover Romanesque monasteries in Spain and other medieval sites with Románico Maps, a geolocated guide to Romanesque heritage.")},
    "romanico-camino-de-santiago.html": {
        "pt-PT": ("Românico no Caminho de Santiago | Románico Maps", "Românico no Caminho de Santiago", "Românico no Caminho",
                  "Encontre igrejas românicas perto do Caminho de Santiago. Veja exemplos do Caminho Francês, ative o traçado e planeie paragens por etapa."),
        "en": ("Romanesque churches on the Camino de Santiago | Románico Maps", "Romanesque churches on the Camino de Santiago", "Romanesque on the Camino",
               "Find Romanesque churches near the Camino de Santiago, explore examples on the French Way and plan stops stage by stage.")},
    "romanico-portugal.html": {
        "pt-PT": ("Românico em Portugal: mapa e igrejas | Románico Maps", "Românico em Portugal", "Românico em Portugal",
                  "Explore o românico de Portugal no mapa e consulte fichas de mosteiros como Pombeiro, Paço de Sousa e Vila Boa do Bispo."),
        "en": ("Romanesque architecture in Portugal: map and churches | Románico Maps", "Romanesque architecture in Portugal", "Romanesque in Portugal",
               "Explore Romanesque Portugal on the map and see the catalogue entries for Pombeiro, Paço de Sousa and Vila Boa do Bispo monasteries.")},
}
for _a, _trad in TRAD_TEMATICAS.items():
    PAGINAS[_a]["alternos"] = f"tem:{_a}"
    for _i, (_t, _n, _e, _d) in _trad.items():
        PAGINAS[PREFIJO[_i] + _a] = dict(titulo=_t, nombre=_n, etiqueta=_e, descripcion=_d, idioma=_i,
                                         cuerpo=f"paginas/{PREFIJO[_i]}{_a}", og_tipo="article", prioridad="0.7",
                                         frecuencia="monthly", alternos=f"tem:{_a}")

LEGALES_EN_SEO = {
    "privacidad.html": ("Privacy policy · Románico Maps", "Privacy",
                        "Privacy policy for the Románico Maps app and website: which data are processed, why and how to exercise your rights.",
                        "politica_privacidad.md"),
    "aviso-legal.html": ("Legal notice · Románico Maps", "Legal notice",
                         "Legal notice for Románico Maps: owner of the website and the app, conditions of access and intellectual property.",
                         "aviso_legal.md"),
    "agradecimientos.html": ("Credits and sources · Románico Maps", "Credits",
                             "Sources and credits of Románico Maps, a project devoted to spreading knowledge of Romanesque art and heritage.",
                             "agradecimientos.md"),
    "condiciones-uso.html": ("Terms of use · Románico Maps", "Terms of use",
                             "Terms of use for Románico Maps and for its Premium subscription.", "condiciones_uso.md"),
    "cookies.html": ("Cookie policy · Románico Maps", "Cookies",
                     "Which cookies romanicomaps.com uses, what they are for and how to accept, reject or withdraw your consent.",
                     "politica_cookies.md"),
}
for _a, (_t, _c, _d, _f) in LEGALES_EN_SEO.items():
    PAGINAS[f"en/{_a}"] = dict(titulo=_t, descripcion=_d, idioma="en", og_tipo="article", prioridad="0.3",
                               frecuencia="yearly", fuente=f"en/{_f}", cabecera=_c, alternos=f"legal:{_a}")

# Paginas tematicas (generadas desde _src/paginas/, con bloque de descarga y enlaces cruzados).
TEMATICAS = [a for a, p in PAGINAS.items() if "cuerpo" in p]


def de_idioma(archivos, idioma):
    return [a for a in archivos if PAGINAS[a].get("idioma", "es") == idioma]


LEGALES_TODAS = [a for a, p in PAGINAS.items() if "fuente" in p]
LEGALES = de_idioma(LEGALES_TODAS, "es")
# L6: estas cuatro URLs las enlazan la app (1.7.14+), el paywall de RevenueCat,
# el EULA de App Store Connect y el estado de operador de Play Console.
# No se pueden borrar ni renombrar sin cambiar esos cuatro sitios.
URLS_LEGALES = ("condiciones-uso.html", "privacidad.html", "aviso-legal.html", "agradecimientos.html")


# hreflang (CMO-PT2): grupos de páginas equivalentes en cada idioma. Una página con
# alternos="<grupo>" enlaza a todas las de su grupo (Google exige que sea recíproco).
ALTERNOS = {
    "portada": {"es": "index.html", "pt-PT": "pt/index.html", "en": "en/index.html", "x-default": "index.html"},
}
# L8 y multilingüe (20-dic-2026): cada legal y cada temática en español, con sus hermanas en /pt/ y /en/.
ALTERNOS.update({f"legal:{a}": {"es": a, "pt-PT": f"pt/{a}", "en": f"en/{a}", "x-default": a}
                 for a in URLS_LEGALES + ("cookies.html",)})
ALTERNOS.update({f"tem:{a}": {"es": a, "pt-PT": f"pt/{a}", "en": f"en/{a}", "x-default": a}
                 for a in TRAD_TEMATICAS})


# --- Utilidades ----------------------------------------------------------------
def url_de(archivo):
    if archivo == "index.html":
        return f"{DOMINIO}/"
    if archivo.endswith("/index.html"):   # p. ej. g/pasion/index.html → /g/pasion/
        return f"{DOMINIO}/{archivo[:-len('index.html')]}"
    return f"{DOMINIO}/{archivo}"


def esc(texto):
    return html.escape(texto, quote=True)


def enlace(archivo):
    """Href de una página del sitio; las portadas, como carpeta (./, pt/, en/)."""
    if archivo == "index.html":
        return "./"
    return archivo[:-len("index.html")] if archivo.endswith("/index.html") else archivo


def con_base(archivo, doc):
    """Página anidada (/pt/, /en/, /g/): <base> para que logo, estilos y enlaces relativos apunten a la raíz."""
    if "/" not in archivo:
        return doc
    return doc.replace('<meta charset="UTF-8">', '<meta charset="UTF-8">\n<base href="/">', 1)


def selector_idiomas(archivo, clase="idiomas"):
    """Selector ES · PT · EN con las versiones de la página (grupo de ALTERNOS)."""
    p = PAGINAS[archivo]
    actual, grupo = p.get("idioma", "es"), ALTERNOS.get(p.get("alternos"), {})
    if not grupo:
        return ""
    partes = [f'<span aria-current="page">{CORTO[h]}</span>' if h == actual
              else f'<a href="{enlace(grupo[h])}" hreflang="{h}" lang="{h}">{CORTO[h]}</a>'
              for h in IDIOMAS if h in grupo]
    return f'<nav class="{clase}" aria-label="{UI[actual]["idioma"]}">{"".join(partes)}</nav>'


def qr_svg(data, module=4, color="#231D15", etiqueta="Código QR de descarga"):
    qr = qrcode.QRCode(error_correction=qrcode.constants.ERROR_CORRECT_M, border=2)
    qr.add_data(data)
    qr.make(fit=True)
    m = qr.get_matrix()
    size = len(m) * module
    parts = [f"M{x*module},{y*module}h{module}v{module}h-{module}z"
             for y, row in enumerate(m) for x, v in enumerate(row) if v]
    return (f'<svg viewBox="0 0 {size} {size}" xmlns="http://www.w3.org/2000/svg" '
            f'role="img" aria-label="{etiqueta}">'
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
    # sin «:» delante: no tocar el correo de un enlace mailto: ya hecho (se veía «">soporte@…» en cookies.html)
    t = re.sub(r'(?<![\">/:])\b([\w.+-]+@[\w.-]+\.\w+)\b', r'<a href="mailto:\1">\1</a>', t)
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


def cabecera(archivo, extra="", robots="index, follow, max-image-preview:large"):
    p = PAGINAS[archivo]
    url = url_de(archivo)
    idioma = p.get("idioma", "es")
    # CMO-FB1: tarjeta propia por página; si no la tiene, la de su idioma (R34)
    imagen = f"{DOMINIO}/{p.get('imagen', IMAGEN_SOCIAL_IDIOMA.get(idioma, IMAGEN_SOCIAL))}"
    alt = "" if "imagen" in p else f'<meta property="og:image:alt" content="{esc(ALT_SOCIAL.get(idioma, ALT_SOCIAL["es"]))}">\n'
    t, d = esc(p["titulo"]), esc(p["descripcion"])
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
<link rel="icon" href="{marca.ICONO}">
<link rel="apple-touch-icon" href="{marca.ICONO}">
<meta property="og:site_name" content="{esc(NOMBRE)}">
<meta property="og:title" content="{t}">
<meta property="og:description" content="{d}">
<meta property="og:image" content="{imagen}">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
{alt}<meta property="og:url" content="{url}">
<meta property="og:type" content="{p['og_tipo']}">
<meta property="og:locale" content="{locale}">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{t}">
<meta name="twitter:description" content="{d}">
<meta name="twitter:image" content="{imagen}">
{alt.replace('property="og:image:alt"', 'name="twitter:image:alt"')}<meta name="apple-itunes-app" content="app-id=6759716898">
{extra}"""


DESC_WEB = {"es": "Guía visual de las iglesias románicas de la Península Ibérica.",
            "pt-PT": "Guia visual das igrejas românicas da Península Ibérica.",
            "en": "Visual guide to the Romanesque churches of the Iberian Peninsula."}
DESC_APP = {"es": (f"Aplicación móvil con {CIFRA} iglesias, ermitas y monasterios románicos "
                   "geolocalizados, con su datación, historia, estado de conservación y restos románicos."),
            "pt-PT": ("Aplicação móvel com quase 7.000 igrejas, ermidas e mosteiros românicos geolocalizados, "
                      "com a sua datação, história, estado de conservação e vestígios românicos."),
            "en": ("Mobile app with almost 7,000 geolocated Romanesque churches, hermitages and monasteries, "
                   "with their dating, history, state of conservation and Romanesque remains.")}


def datos_estructurados(idioma="es"):
    org = f"{DOMINIO}/#organization"
    url = url_de(PREFIJO[idioma] + "index.html")
    grafo = {
        "@context": "https://schema.org",
        "@graph": [
            {"@type": "Organization", "@id": org, "name": EMPRESA, "url": f"{DOMINIO}/",
             "logo": f"{DOMINIO}/{marca.LOGO_PNG}",
             "contactPoint": {"@type": "ContactPoint", "email": EMAIL,
                              "contactType": "customer support", "availableLanguage": ["es"]}},
            {"@type": "WebSite", "@id": f"{DOMINIO}/#website", "url": f"{DOMINIO}/", "name": NOMBRE,
             "description": DESC_WEB[idioma], "inLanguage": list(IDIOMAS), "publisher": {"@id": org}},
            {"@type": ["MobileApplication", "SoftwareApplication"], "@id": f"{DOMINIO}/#app",
             "name": NOMBRE, "applicationCategory": "TravelApplication", "operatingSystem": "iOS, Android",
             "url": url, "image": f"{DOMINIO}/{IMAGEN_SOCIAL}", "description": DESC_APP[idioma],
             "offers": {"@type": "Offer", "price": "0", "priceCurrency": "EUR"},
             "publisher": {"@id": org}, "sameAs": [APP_URL, PLAY_URL]},
            {"@type": "FAQPage", "@id": f"{url}#faq", "inLanguage": idioma,
             "mainEntity": [{"@type": "Question", "name": q,
                             "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in FAQS[idioma]]},
        ],
    }
    texto = json.dumps(grafo, ensure_ascii=False, indent=2).replace("</", "<\\/")
    return f'<script type="application/ld+json">\n{texto}\n</script>'


# --- Portada ---------------------------------------------------------------------
def faq_html(faq=FAQ):
    bloques = []
    for i, (q, a) in enumerate(faq):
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


PLANTILLA_PORTADA = {"es": "portada.html", "pt-PT": "portada.pt.html", "en": "portada.en.html"}


def portada(idioma="es"):
    archivo = PREFIJO[idioma] + "index.html"
    plantilla = PLANTILLA_PORTADA[idioma]
    css = marca.css() + (SRC / "portada.css").read_text(encoding="utf-8")
    cuerpo = sin_comentario_inicial((SRC / plantilla).read_text(encoding="utf-8"))
    primer, renovacion = PRECIOS[idioma]
    valores = {"EMAIL": EMAIL, "FAQ": faq_html(FAQS[idioma]), "ANIO": str(HOY.year),
               "PRECIO_ENTRADA": primer, "PRECIO_RENOVACION": renovacion}
    if idioma == "es":
        valores.update({
            "TIENDAS": marca.insignias(),
            "QR_APP": qr_svg(marca.url_app_store("web_qr")),
            "QR_PLAY": qr_svg(marca.url_play(utm_source=marca.CAMPANA_WEB, utm_medium="qr")),
            "ENLACE_NEWSLETTER": '\n      <a href="newsletter.html">Newsletter</a>' if NEWSLETTER_WEB else "",
            "PROMO": bloque_promo(),
            # R27-a: botones de la sección del Camino de Santiago, medidos aparte (utm_content=camino).
            "TIENDAS_CAMINO": marca.insignias(
                play_url=marca.url_play(utm_source=marca.CAMPANA_WEB, utm_medium="boton", utm_content="camino"),
                app_url=marca.url_app_store("web_camino"), sangria="      "),
        })
    else:
        ios_qr, play_qr = enlaces_tienda(idioma, "qr")
        valores.update({
            "TIENDAS": insignias_texto(idioma),
            "TIENDAS_CAMINO": insignias_texto(idioma, "camino", sangria="      "),
            "QR_APP": qr_svg(ios_qr, etiqueta=UI[idioma]["qr"]),
            "QR_PLAY": qr_svg(play_qr, etiqueta=UI[idioma]["qr"]),
        })
    cuerpo = rellenar(cuerpo, valores, plantilla)
    extra = ('<link rel="preload" as="image" href="img/beato-silos-dragon.webp" media="(max-width:1199px)">\n'
             '<link rel="preload" as="image" href="img/beato-app-escritorio.webp" media="(min-width:1200px)">\n'
             f"{FUENTES_PORTADA}\n{datos_estructurados(idioma)}\n<style>\n{css}</style>")
    return con_base(archivo, cabecera(archivo, extra) + "</head>\n<body>\n" + cuerpo + "</body></html>\n")


# --- Paginas interiores (tematicas y legales) --------------------------------------
# Misma identidad que la portada y las fichas: marca.css + _src/interior.css.
def webpage_ld(archivo):
    p, url = PAGINAS[archivo], url_de(archivo)
    idioma = p.get("idioma", "es")
    inicio = url_de(PREFIJO[idioma] + "index.html")
    migas = {
        "@type": "BreadcrumbList", "@id": f"{url}#migas",
        "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": UI[idioma]["portada"], "item": inicio},
            {"@type": "ListItem", "position": 2, "name": p["nombre"], "item": url},
        ],
    }
    datos = {"@context": "https://schema.org", "@type": "WebPage", "@id": f"{url}#webpage", "url": url,
             "name": p["nombre"], "description": p["descripcion"], "inLanguage": idioma,
             "breadcrumb": migas, "about": {"@id": f"{DOMINIO}/#app"},
             "isPartOf": {"@id": f"{DOMINIO}/#website"},
             "publisher": {"@id": f"{DOMINIO}/#organization"}}
    texto = json.dumps(datos, ensure_ascii=False).replace("</", "<\\/")
    return f'<script type="application/ld+json">\n{texto}\n</script>\n'


def tiendas_idioma(idioma, sangria):
    return marca.insignias(sangria=sangria) if idioma == "es" else insignias_texto(idioma, sangria=sangria)


def pie_interior(idioma="es"):
    u = UI[idioma]
    tem = "".join(f'\n    <a href="{a}">{esc(PAGINAS[a]["etiqueta"])}</a>' for a in de_idioma(TEMATICAS, idioma))
    leg = "".join(f'\n    <a href="{a}">{esc(PAGINAS[a]["cabecera"])}</a>' for a in de_idioma(LEGALES_TODAS, idioma))
    if NEWSLETTER_WEB and idioma == "es":
        leg += '\n    <a href="newsletter.html">Newsletter</a>'
    return (f'<footer class="pie"><div class="env">\n  <nav aria-label="{u["tem"]}">\n'
            f'    <a href="{u["inicio"]}">{u["portada"]}</a>{tem}\n  </nav>\n'
            f'  <nav aria-label="{u["legal"]}">{leg}\n  </nav>\n'
            f'  <p>© {HOY.year} Románico Maps · GATE2K Management Solutions · romanicomaps.com</p>\n</div></footer>\n')


def pagina_interior(archivo, cuerpo_html, robots="index, follow, max-image-preview:large", con_descarga=False):
    """Temáticas, legales y páginas de campaña, en cualquiera de los tres idiomas."""
    p = PAGINAS[archivo]
    idioma = p.get("idioma", "es")
    u = UI[idioma]
    css = marca.css() + (SRC / "interior.css").read_text(encoding="utf-8")
    ld = webpage_ld(archivo) if "nombre" in p else ""
    selector = selector_idiomas(archivo)
    if selector:   # L8: selector ES · PT · EN en las páginas con versiones en otros idiomas
        css += (SRC / "idiomas.css").read_text(encoding="utf-8")
        selector = f"  {selector}\n"
    bloque = ""
    migas = ""
    if con_descarga:
        migas = (f'<nav class="migas" aria-label="{u["portada"]}"><a href="{u["inicio"]}">{u["portada"]}</a>'
                 f' <span aria-hidden="true">/</span> <span aria-current="page">{esc(p["nombre"])}</span></nav>\n')
        otras = "".join(f'<a href="{a}">{esc(PAGINAS[a]["etiqueta"])}</a>'
                        for a in de_idioma(TEMATICAS, idioma) if a != archivo)
        bloque = (f'<section class="cta">\n  <h2>{u["cta_h2"]}</h2>\n  <p>{u["cta_p"]}</p>\n'
                  f'{tiendas_idioma(idioma, "  ")}\n</section>\n'
                  f'<nav class="relacionadas" aria-label="{u["relacionadas"]}">{otras}</nav>\n')
    doc = (cabecera(archivo, f"{marca.FUENTES}\n{ld}<style>\n{css}</style>", robots) + "</head>\n<body>\n"
           '<header class="cabecera"><div class="env barra">\n'
           f'  <a class="marca" href="{u["inicio"]}"><img src="{LOGO}" alt="" width="38" height="38"><span>Románico Maps</span></a>\n'
           + selector +
           f'  <a class="btn btn--almagre" href="{u["inicio"]}#{u["ancla"]}">{u["descargar"]}</a>\n</div></header>\n'
           f'<main class="env doc">\n{migas}{cuerpo_html}\n{bloque}</main>\n'
           + pie_interior(idioma) + "</body></html>\n")
    return con_base(archivo, doc)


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
    raiz = "/en/" if det.get("idioma") == "en" else "/"   # 20-dic: la campaña en inglés lleva a /en/
    web = f"{DOMINIO}{raiz}?" + "&".join(f"{k}={v}" for k, v in utm.items())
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
        salida[archivo] = pagina_interior(archivo, cuerpo, robots="noindex, follow")   # anidada: con <base>
    return salida


# --- Tiendas en /pt/ y /en/ ----------------------------------------------------------------------
# Campañas de CMO-PT2 («portugal») y R27-b («english»). Insignias oficiales en portugués y en inglés.
TIENDA_IDIOMA = {"pt-PT": dict(pais="pt/", ct="web_portugal", hl="pt_PT", campana="portugal"),
                 "en": dict(pais="", ct="web_en", hl="en", campana="english")}


def enlaces_tienda(idioma, uso=""):
    """(App Store, Google Play) de /pt/ y /en/. uso: "" (botones), "camino" (sección del Camino de
    Santiago, utm_content=camino) o "qr"."""
    t = TIENDA_IDIOMA[idioma]
    ct = t["ct"] + (f"_{uso}" if uso else "")
    ios = f"https://apps.apple.com/{t['pais']}app/id{marca.APP_ID}?pt={APP_STORE_PT}&ct={ct}"
    ref = dict(utm_source="web", utm_medium="qr" if uso == "qr" else "landing", utm_campaign=t["campana"])
    if uso == "camino":
        ref["utm_content"] = "camino"
    android = (f"{marca.PLAY_URL}&hl={t['hl']}&referrer="
               + quote("&".join(f"{k}={v}" for k, v in ref.items()), safe=""))
    return ios, android


def insignias_texto(idioma, uso="", sangria="      "):
    """Insignias oficiales en el idioma de la página (PT y EN, 20-dic-2026) con su campaña."""
    ios, android = enlaces_tienda(idioma, uso)
    return marca.insignias(play_url=android, app_url=ios, sangria=sangria, idioma=idioma)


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
    for archivo, pagina in PAGINAS.items():
        if not pagina.get("sitemap", True):
            continue
        disco = RAIZ / archivo
        sin_cambios = archivo not in salida or (disco.exists() and disco.read_text(encoding="utf-8") == salida[archivo])
        fecha = previas.get(archivo) if sin_cambios and previas.get(archivo) else HOY.isoformat()
        alternos = "".join(f'    <xhtml:link rel="alternate" hreflang="{h}" href="{url_de(a)}"/>\n'
                           for h, a in ALTERNOS.get(pagina.get("alternos"), {}).items())
        filas.append(f"  <url>\n    <loc>{url_de(archivo)}</loc>\n    <lastmod>{fecha}</lastmod>\n{alternos}  </url>")
    return ('<?xml version="1.0" encoding="UTF-8"?>\n'
            '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" '
            'xmlns:xhtml="http://www.w3.org/1999/xhtml">\n' + "\n".join(filas) + "\n</urlset>\n")


def robots():
    # Las fichas /i/ tienen su propio sitemap (lo genera _fichas/). No poner Disallow: rompe su indexacion.
    return (f"User-agent: *\nAllow: /\n\nSitemap: {DOMINIO}/sitemap.xml\nSitemap: {DOMINIO}/i/sitemap.xml\n")


# --- Construccion ----------------------------------------------------------------------
def construir():
    """Devuelve {fichero: contenido} sin escribir nada."""
    salida = {PREFIJO[i] + "index.html": portada(i) for i in IDIOMAS}
    for archivo, p in list(PAGINAS.items()):
        if "fuente" in p:
            md = (SRC / p["fuente"]).read_text(encoding="utf-8")
            salida[archivo] = pagina_interior(archivo, md2html(md))
        elif "cuerpo" in p:
            cuerpo = sin_comentario_inicial((SRC / p["cuerpo"]).read_text(encoding="utf-8")).strip()
            salida[archivo] = pagina_interior(archivo, cuerpo, con_descarga=True)
    if NEWSLETTER_WEB:
        salida.update(paginas_newsletter())
    salida.update(paginas_campana())   # R15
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

    # Portadas (es, pt, en): datos estructurados, FAQ visible = FAQ del esquema, h1, contacto y tiendas.
    # Las de /pt/ y /en/ deben tener la misma estructura que la española (traducción exacta, 20-dic-2026).
    def estructura(doc):
        # El aviso de idioma de /pt/ y /en/ es propio de cada idioma (Antonio, 20-dic 21:11): no cuenta.
        doc = re.sub(r'<section class="aviso-idioma.*?</section>', "", doc, flags=re.S)
        cuenta = {t: len(re.findall(rf"<{t}[ >]", doc)) for t in ("section", "h2", "h3", "li", "figure", "dt", "details", "a")}
        cuenta["img"] = len(re.findall(r'<img (?![^>]*img/tiendas/)', doc))   # sin las insignias en español
        return cuenta

    base_es = None
    for idioma in IDIOMAS:
        nombre = PREFIJO[idioma] + "index.html"
        idx = salida.get(nombre, "")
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
                errores.append(f"{nombre}: falta {tipo} en los datos estructurados")
        visibles = [html.unescape(s) for s in re.findall(r"<summary>(.*?)</summary>", idx, re.S)]
        if len(visibles) < 3 or visibles != preguntas_ld:
            errores.append(f"{nombre}: las preguntas visibles no coinciden con el FAQPage")
        if len(re.findall(r"<h1[ >]", idx)) != 1:
            errores.append(f"{nombre}: debe haber exactamente un <h1>")
        for imprescindible in (f"mailto:{EMAIL}", "apps.apple.com", "play.google.com"):
            if imprescindible not in idx:
                errores.append(f"{nombre}: falta {imprescindible}")
        if re.search(r"\{\{[A-Z_]+\}\}", idx):
            errores.append(f"{nombre}: quedan marcas {{{{...}}}} sin rellenar")
        if CIFRAS[idioma].lower() not in idx.lower():
            errores.append(f"{nombre}: no aparece la cifra del catálogo ({CIFRAS[idioma]})")
        if idioma == "es":
            base_es = estructura(idx)
            for imprescindible in (APP_URL, PLAY_URL, "id=\"soporte\""):
                if imprescindible not in idx:
                    errores.append(f"index.html: falta {imprescindible}")
        elif estructura(idx) != base_es:
            errores.append(f"{nombre}: no tiene la misma estructura que la portada española "
                           f"(debe ser traducción exacta): {estructura(idx)} != {base_es}")
    for idioma in ("pt-PT", "en"):
        if 'class="aviso-idioma' not in salida.get(PREFIJO[idioma] + "index.html", ""):
            errores.append(f"{PREFIJO[idioma]}index.html: falta el aviso de idioma de la app")
        for recurso in marca.INSIGNIAS[idioma][:2]:
            if not existe(recurso):
                errores.append(f"falta {recurso} (insignia oficial de {idioma})")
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
