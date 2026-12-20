"""Identidad común de romanicomaps.com.

La importan _build_site.py (portada y páginas legales) y
_fichas/generar_fichas_web.py (fichas de cada iglesia). Todo lo que deba verse
igual en las dos (datos de la app, cifra del catálogo, tipografías, colores,
logo e insignias de las tiendas) vive SOLO aquí y en marca.css.
"""
from pathlib import Path
from urllib.parse import quote

SRC = Path(__file__).resolve().parent

DOMINIO = "https://romanicomaps.com"
NOMBRE = "Románico Maps"
EMAIL = "soporte@romanicomaps.com"
APP_ID = "6759716898"
APP_URL = f"https://apps.apple.com/app/id{APP_ID}"
PLAY_URL = "https://play.google.com/store/apps/details?id=com.romanicomaps"
LOGO = "logo_romanico_maps.webp"           # en la raíz del sitio; 384 px (nítido hasta 120 px en pantallas 3×)
LOGO_PNG = "logo_romanico_maps.png"        # 512 px: datos estructurados y enlaces externos (correos)
ICONO = "icono-app-180.png"                # favicon y apple-touch-icon

# Cifra del catálogo tal como se anuncia en la web (portada y fichas).
CIFRA_IGLESIAS = "casi 7.000"

# R21 / R21-b / píxel de Meta (R22). Los identificadores van aquí (configuración), no en
# el código: consentimiento.js los lee de window.RM_CFG. Con un valor vacío no se carga esa etiqueta.
GOOGLE_ADS_ID = "AW-18609108582"                                  # cuenta 625-574-7735
GOOGLE_ADS_CONVERSION = "AW-18609108582/msyDCLv94cMdEObswalF"     # «Clic a tienda (web)»
META_PIXEL_ID = "1934118181274623"

# Cabecera común de todas las páginas (portada, temáticas, legales, /pt/, /g/ y fichas /i/):
# - tipografías alojadas en el propio sitio (R21-b: sin Google Fonts; fuentes/fuentes.css);
# - aviso de cookies y medición, que no carga nada de terceros hasta que se acepta (consentimiento.js).
FUENTES = ('<link href="/fuentes/fuentes.css" rel="stylesheet">'
           '<script>window.RM_CFG={'
           f'googleAds:"{GOOGLE_ADS_ID}",googleAdsConversion:"{GOOGLE_ADS_CONVERSION}",metaPixel:"{META_PIXEL_ID}"'
           '};</script>'
           '<script src="/consentimiento.js" defer></script>')

# Insignias oficiales (Apple Marketing Tools y Google Play), sin modificar.
INSIGNIA_APPLE = "img/tiendas/app-store-es.svg"
INSIGNIA_GOOGLE = "img/tiendas/google-play-es.png"
# Por idioma (20-dic-2026): (Apple, Google, alt Apple, alt Google, ancho Google a 48 px de alto).
# PT: App Store «Descarregar na» (pt-PT) y Google Play «Obter no» (pt); EN: en-GB y en.
INSIGNIAS = {
    "es": (INSIGNIA_APPLE, INSIGNIA_GOOGLE, "Descárgalo en el App Store", "Disponible en Google Play", 162),
    "pt-PT": ("img/tiendas/app-store-pt.svg", "img/tiendas/google-play-pt.png",
              "Descarregar na App Store", "Obter no Google Play", 162),
    "en": ("img/tiendas/app-store-en.svg", "img/tiendas/google-play-en.png",
           "Download on the App Store", "Get it on Google Play", 161),
}


def css():
    """CSS común (tokens, logo, botones, arco, insignias)."""
    return (SRC / "marca.css").read_text(encoding="utf-8")


# R5 (atribución de campañas). Convención: anexo R5 de
# romanico_maps/claude/entrada/CMO_monetizacion.md.
CAMPANA_WEB = "web"            # portada, temáticas y legales
CAMPANA_FICHA = "ficha_web"    # fichas /i/


def url_app_store(ct=None):
    """Enlace al App Store con campaña `ct` (≤ 40 caracteres): App Store Connect
    cuenta las descargas por campaña en Analytics → Fuentes → Campañas."""
    return f"{APP_URL}?ct={quote(ct, safe='')}" if ct else APP_URL


def url_play(**referrer):
    """Enlace a Google Play con `referrer` (utm_source, utm_medium, utm_campaign
    y, en las fichas, idCode). Play lo entrega a la app en el primer arranque."""
    ref = "&".join(f"{k}={v}" for k, v in referrer.items() if v not in (None, ""))
    return f"{PLAY_URL}&referrer={quote(ref, safe='')}" if ref else PLAY_URL


def insignias(raiz="", play_url=None, app_url=None, sangria="      ", idioma="es"):
    """Bloque de insignias. raiz="" para páginas en la raíz; "/" para las fichas (/i/...).
    Por defecto, enlaces con la campaña de la web (R5); las fichas pasan los suyos."""
    play_url = play_url or url_play(utm_source=CAMPANA_WEB, utm_medium="boton")
    app_url = app_url or url_app_store(CAMPANA_WEB)
    apple, google, alt_apple, alt_google, ancho = INSIGNIAS[idioma]
    return (f'{sangria}<div class="marco-tiendas">\n'
            f'{sangria}  <a class="insignia" href="{app_url.replace("&", "&amp;")}"><img src="{raiz}{apple}" '
            f'alt="{alt_apple}" width="144" height="48"></a>\n'
            f'{sangria}  <a class="insignia" href="{play_url.replace("&", "&amp;")}"><img src="{raiz}{google}" '
            f'alt="{alt_google}" width="{ancho}" height="48"></a>\n'
            f'{sangria}</div>')
