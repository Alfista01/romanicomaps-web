#!/usr/bin/env python3
"""R34 (CMO, 23-dic-2026) · Tarjetas para compartir (og:image, 1200x630) de /pt/ y /en/.

Parte de la tarjeta española img/og-romanicomaps.jpg: conserva el fondo del Beato y el marco translúcido,
rellena el recuadro de pergamino y escribe los textos en cada idioma con las tipografías y colores de la
web (Marcellus SC, EB Garamond, tinta y almagre de marca.css). Los tamaños y posiciones se ajustan
midiendo la tarjeta española, para que las tres sean iguales.

  python3 _src/generar_og_idiomas.py            # escribe img/og-romanicomaps-pt.jpg y -en.jpg
  python3 _src/generar_og_idiomas.py --es DEST  # además, una réplica española para comparar
Necesita Pillow. Fuentes en /Volumes/DevSSD_2TB/RomanicoMaps/_diseno_web/fonts."""
import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

WEB = Path(__file__).resolve().parent.parent
FUENTES = Path('/Volumes/DevSSD_2TB/RomanicoMaps/_diseno_web/fonts')
BASE = WEB / 'img/og-romanicomaps.jpg'
RECUADRO = (202, 97, 999, 534)          # interior del pergamino en la tarjeta española (medido)
PERGAMINO = (241, 233, 220)
TINTA, TINTA2, ALMAGRE = (0x23, 0x1D, 0x15), (0x4F, 0x45, 0x35), (0x9B, 0x3A, 0x2E)
CX = 600

# Medidas de la tarjeta española (bbox de cada línea: x0, x1, y0, y1) para calibrar tamaños.
ES = {
    'lema': ('LA GUÍA VISUAL DEL ROMÁNICO', (303, 897, 142, 166)),
    'nombre': ('Románico Maps', (327, 875, 214, 270)),
    'linea1': ('Casi 7.000 iglesias románicas', (362, 840, 319, 362)),
    'linea2': ('en tu bolsillo', (499, 700, 372, 403)),
    'gratis': ('Gratis para iPhone y Android', (432, 767, 464, 494)),
}
TEXTOS = {
    'pt': {'lema': 'O GUIA VISUAL DO ROMÂNICO', 'nombre': 'Románico Maps', 'linea1': 'Quase 7.000 igrejas românicas',
           'linea2': 'no seu bolso', 'gratis': 'Grátis para iPhone e Android'},
    'en': {'lema': 'THE VISUAL GUIDE TO ROMANESQUE', 'nombre': 'Románico Maps', 'linea1': 'Nearly 7,000 Romanesque churches',
           'linea2': 'in your pocket', 'gratis': 'Free for iPhone and Android'},
}
FUENTE = {'lema': 'MarcellusSC-Regular.ttf', 'nombre': 'MarcellusSC-Regular.ttf', 'linea1': 'EBGaramond-Italic.ttf',
          'linea2': 'EBGaramond-Italic.ttf', 'gratis': 'EBGaramond.ttf'}
COLOR = {'lema': ALMAGRE, 'nombre': TINTA, 'linea1': ALMAGRE, 'linea2': ALMAGRE, 'gratis': TINTA2}


def fuente(clave, tam):
    return ImageFont.truetype(str(FUENTES / FUENTE[clave]), tam)


def ancho(texto, f, sep):
    caja = [f.getbbox(c) for c in texto]
    return sum(f.getlength(c) for c in texto) + sep * (len(texto) - 1), caja


def medir(texto, f, sep):
    """bbox (x0, y0, x1, y1) del texto dibujado desde (0, línea base 0) con separación sep entre letras."""
    x, x0, x1, y0, y1 = 0.0, None, None, None, None
    for c in texto:
        b = f.getbbox(c, anchor='ls')
        if b[2] > b[0]:
            x0 = x + b[0] if x0 is None else min(x0, x + b[0]); x1 = x + b[2] if x1 is None else max(x1, x + b[2])
            y0 = b[1] if y0 is None else min(y0, b[1]); y1 = b[3] if y1 is None else max(y1, b[3])
        x += f.getlength(c) + sep
    return x0, y0, x1, y1


def calibrar():
    """Para cada línea: tamaño, separación entre letras y línea base que reproducen la tarjeta española."""
    p = {}
    for clave, (texto, (x0, x1, y0, y1)) in ES.items():
        alto = y1 - y0
        if clave == 'lema':   # mayúsculas espaciadas: el alto fija el tamaño y el ancho la separación
            tam = min(range(14, 80), key=lambda s: abs((lambda m: m[3] - m[1])(medir(texto, fuente(clave, s), 0)) - alto))
            f = fuente(clave, tam); m0 = medir(texto, f, 0)
            sep = ((x1 - x0) - (m0[2] - m0[0])) / (len(texto) - 1)
        else:
            sep = 0
            tam = min(range(14, 120), key=lambda s: abs((lambda m: m[2] - m[0])(medir(texto, fuente(clave, s), 0)) - (x1 - x0)))
        m = medir(texto, fuente(clave, tam), sep)
        p[clave] = dict(tam=tam, sep=sep, base=y1 - m[3])
    return p


def dibujar(textos, p, destino):
    im = Image.open(BASE).convert('RGB')
    d = ImageDraw.Draw(im)
    d.rectangle(RECUADRO, fill=PERGAMINO)
    d.line([(520, 435), (680, 435)], fill=ALMAGRE, width=2)
    for clave, texto in textos.items():
        f, sep = fuente(clave, p[clave]['tam']), p[clave]['sep']
        m = medir(texto, f, sep)
        x = CX - (m[0] + m[2]) / 2
        assert x + m[0] > RECUADRO[0] + 20 and x + m[2] < RECUADRO[2] - 20, f'{clave} no cabe: {texto}'
        for c in texto:
            d.text((x, p[clave]['base']), c, font=f, fill=COLOR[clave], anchor='ls')
            x += f.getlength(c) + sep
    im.save(destino, 'JPEG', quality=90, optimize=True, progressive=True)
    print('escrita', destino)


if __name__ == '__main__':
    p = calibrar()
    print({k: (v['tam'], round(v['sep'], 2), round(v['base'], 1)) for k, v in p.items()})
    for idioma, textos in TEXTOS.items():
        dibujar(textos, p, WEB / f'img/og-romanicomaps-{idioma}.jpg')
    if '--es' in sys.argv:
        dibujar({k: v[0] for k, v in ES.items()}, p, sys.argv[sys.argv.index('--es') + 1])
