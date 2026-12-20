# Web romanicomaps.com · cómo se actualiza sin romper nada

La web se publica con GitHub Pages desde `main`. Tiene tres partes y cada una
tiene su único sitio de edición:

| Parte | Ficheros publicados | Dónde se edita | Quién la genera |
|---|---|---|---|
| Portada | `index.html` | `_src/portada.html` (texto y estructura), `_src/portada.css` (estilo), `_build_site.py` (SEO, FAQ, precio) | `python3 _build_site.py` |
| Legales | `privacidad.html`, `aviso-legal.html`, `agradecimientos.html`, `condiciones-uso.html` | `_src/*.md` (texto), `_src/interior.css` (estilo) | `python3 _build_site.py` |
| `sitemap.xml`, `robots.txt`, `CNAME` | — | `_build_site.py` | `python3 _build_site.py` |
| Páginas temáticas | `mapa-romanico-espana.html`, `iglesias-romanicas.html`, `rutas-romanicas.html`, `monasterios-romanicos.html` | `_src/paginas/<fichero>` (texto), `_build_site.py` (SEO en `PAGINAS`), `_src/interior.css` (estilo) | `python3 _build_site.py` |
| Fichas | `i/…` | `_fichas/` (ver su README) | tarea nocturna 23:40 |

## Búsqueda y analítica web

- Las guías del Camino de Santiago y de Portugal se generan en ES, PT y EN. Sus alternos salen de la misma configuración que el sitemap principal. Las fichas conservan su propio sitemap y sus URLs.
- `consentimiento.js` se carga desde la portada, las páginas temáticas y las fichas. Contiene el destino web `G-BGSDRV5NWC` de la propiedad «romanicomaps». Las campañas de Google Ads y Meta se habilitan con una preferencia independiente.
- `clic_tienda` se envía al flujo «Románico Maps · Web» con `plataforma`, `tipo_pagina` e `idioma`. Cuenta un clic hacia una tienda. Las instalaciones se consultan en los flujos de la app o en las consolas de las tiendas. Las redirecciones automáticas de las páginas de campaña no generan este evento de clic.
- En GA4, comprobar `page_view` y `clic_tienda` en «Informes → Resumen en tiempo real». Para excluir la actividad de las aplicaciones, filtrar por el flujo «Románico Maps · Web».

## Identidad común (portada y fichas)

Colores, tipografías, logo, botones, arco, insignias de las tiendas, datos de
la app y la cifra del catálogo («casi 7.000») viven **solo** en
`_src/marca.css` y `_src/marca.py`. Los usan `_build_site.py` (portada) y
`_fichas/generar_fichas_web.py` (fichas `/i/`). Si los cambias, la portada se
actualiza al regenerar y las fichas en la siguiente pasada de la tarea
nocturna (o lanzándola a mano). No copies esos valores en otro fichero.

## Reglas

1. **Nunca edites a mano** `index.html`, las temáticas, las legales,
   `sitemap.xml` ni `robots.txt`: el generador los sobrescribe. Edita `_src/` y regenera.
2. El **SEO de todas las páginas generadas** (title, description, canonical,
   Open Graph, Twitter, datos estructurados) está **solo** en `_build_site.py`
   (`PAGINAS`, `cabecera()`, `datos_estructurados()`). Así no se pierde al
   regenerar, que es lo que pasó el 2026-07-06.
3. Las **preguntas frecuentes** están en la lista `FAQ` de `_build_site.py`:
   de ahí salen a la vez el texto visible y el esquema `FAQPage`.
4. El **precio de Premium** está en `PRECIO_PRIMER_ANIO` y `PRECIO_RENOVACION`.
   Cámbialo solo ahí y solo cuando cambie en las tiendas.
5. El **dominio canónico** es `https://romanicomaps.com` (sin `www`; `www`
   redirige). El generador rechaza cualquier `www.romanicomaps.com`.
6. Las imágenes de la portada van en `img/`. Si cambias una, mantén el nombre
   o actualiza la referencia en `_src/portada.html`.
7. Las cifras del Folio I y II (censo por provincias y siglos) son del export
   del 2026-10-24. Al actualizarlas, cámbialas en `_src/portada.html`.

## Textos legales (única fuente)

Los textos legales viven **solo** en `_src/*.md` (Condiciones de uso, Política
de privacidad, Aviso legal y Agradecimientos). La app no lleva copias desde la
1.7.14: abre estas páginas en su navegador in-app. Las Condiciones de uso
tienen un cuerpo neutro y un anexo por tienda (Apple App Store y Google Play);
el Aviso legal es solo informativo y remite a ellas para todo lo contractual.

`condiciones-uso.html` está enlazada desde **cuatro sitios**: la app, el paywall
de RevenueCat, el EULA de App Store Connect y el estado de operador de Play
Console. Las otras tres URLs legales las enlaza la app. **Cambiar o borrar
cualquiera obliga a actualizar esos sitios**; el generador falla si falta
alguna (`URLS_LEGALES` en `_build_site.py`).

## Flujo

```bash
cd /Volumes/DevSSD_2TB/RomanicoMaps/romanicomaps-web
git switch -c web/lo-que-sea            # nunca directamente en main
# … editar _src/ o _build_site.py …
python3 _build_site.py                  # genera, comprueba y solo escribe si todo está bien
(cd _src && python3 -m unittest discover -s tests)
python3 -m http.server 8000             # vista previa: http://localhost:8000
git add -A && git commit                # y merge a main --no-ff tras revisarlo
```

Si el generador encuentra un problema, **no escribe nada** y lista los errores.
`python3 _build_site.py --comprobar` revisa lo que hay ahora en disco sin
generar (útil para revisar lo publicado).

No publiques entre las 23:30 y las 00:30: a esa hora la tarea nocturna de las
fichas trabaja sobre `main`.

## Qué comprueba

- Cada página: `lang="es"`, un solo `<title>`, description de 50–170
  caracteres, canonical exacto, Open Graph completo, `twitter:card`, robots,
  JSON-LD válido, ningún `www.romanicomaps.com` y ningún enlace o imagen local
  que no exista.
- Portada: Organization, WebSite, MobileApplication y FAQPage; preguntas
  visibles idénticas a las del esquema; un solo `<h1>`; correo de soporte y
  enlaces a las dos tiendas; ninguna marca `{{…}}` sin rellenar.
- `sitemap.xml` con todas las páginas y `robots.txt` con los dos sitemaps y
  sin `Disallow`.

## Web multilingüe (ES · PT · EN) — 20-dic-2026

Decisión de Antonio: «la página debe ser multilenguaje, y deben ser exactas en los 3 idiomas».

- Español en la raíz; portugués de Portugal en `/pt/` e inglés en `/en/`, **con los mismos nombres de fichero**
  (`pt/privacidad.html`, `en/rutas-romanicas.html`…). Todas enlazadas entre sí con `hreflang` (grupos de `ALTERNOS`).
- Portada: `_src/portada.html` (ES), `_src/portada.pt.html` y `_src/portada.en.html`. FAQ en `FAQ`, `FAQ_PT` y `FAQ_EN`.
- Temáticas: `_src/paginas/*.html` (ES), `_src/paginas/pt/` y `_src/paginas/en/`; su SEO en `TRAD_TEMATICAS`.
- Legales: `_src/*.md` (ES), `_src/pt/` y `_src/en/`; el SEO en inglés en `LEGALES_EN_SEO`. Prevalece la española.
- Textos comunes de cabecera y pie por idioma: `UI`. Aviso de cookies: `consentimiento.js` (según `<html lang>`).
- **Si cambia un texto en español, se cambia en los tres.** El generador se niega a escribir si la portada en
  portugués o en inglés no tiene la misma estructura que la española (secciones, títulos, listas, imágenes, enlaces).
- Insignias oficiales de las tiendas en cada idioma (`marca.INSIGNIAS`; PT y EN descargadas el 20-dic de Apple
  Marketing Tools y de Google Play). Campañas: `web_portugal*` / `portugal` y `web_en*` / `english` (`enlaces_tienda`).
- Única diferencia de contenido permitida: el aviso del idioma de la app en `/pt/` y `/en/` (`<section class="aviso-idioma">`,
  decisión de Antonio del 20-dic 21:11). El resto, idéntico a la española.
