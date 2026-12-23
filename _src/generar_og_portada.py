#!/usr/bin/env python3
"""R34-b (Antonio, 23-dic-2026) · Tarjetas para compartir (og:image, 1200x630) con el aspecto ACTUAL de la portada.

Fotografía con Chrome sin ventana la cabecera de la portada de cada idioma (Beato de Silos, móvil con el mapa,
titular «Mil años te esperan…»), con los textos de la propia portada, y escribe:
  img/og-portada-es.jpg · img/og-portada-pt.jpg · img/og-portada-en.jpg
(nombres nuevos a propósito: Facebook guarda en caché las imágenes por su dirección)
Uso: python3 _src/generar_og_portada.py   (después: python3 _build_site.py no hace falta; las rutas no cambian)
Necesita Google Chrome y Pillow. No toca ningún HTML publicado: usa copias temporales que borra al acabar."""
import base64, http.server, os, re, socketserver, subprocess, sys, tempfile, threading, time
from pathlib import Path
from PIL import Image

WEB = Path(__file__).resolve().parent.parent
CHROME = '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'
PUERTO = 8766
IDIOMAS = {  # página de origen, fichero de salida, frase final (precio y plataformas)
    'es': ('index.html', 'img/og-portada-es.jpg', 'Casi 7.000 iglesias románicas en tu bolsillo · Gratis para iPhone y Android'),
    'pt': ('pt/index.html', 'img/og-portada-pt.jpg', 'Quase 7.000 igrejas românicas no seu bolso · Grátis para iPhone e Android'),
    'en': ('en/index.html', 'img/og-portada-en.jpg', 'Nearly 7,000 Romanesque churches in your pocket · Free for iPhone and Android'),
}
ESTILO = """<style id="og-tarjeta">
html,body{width:1200px;height:630px;overflow:hidden!important}
body>header,header.cabecera,.cabecera,footer,section:not(#incipit),.credito,.pastilla-camino__env,
.tambem-pt,.tambien,.also,[class*="consent"],[id*="consent"],[class*="cookie"],[id*="cookie"]{display:none!important}
.incipit{height:630px!important;padding:0!important;box-sizing:border-box;display:flex!important;align-items:center}
.incipit .lema{font-size:17px!important;max-width:760px!important}
.incipit .wrap{padding-left:64px!important;padding-right:0!important;margin:0!important;max-width:none!important}
.incipit .rubrica{font-size:24px!important;letter-spacing:.22em!important}
.incipit h1{font-size:68px!important;max-width:800px!important;margin-top:18px!important}
.incipit .entradilla{font-size:25px!important;line-height:1.35!important;max-width:720px!important;margin-top:22px!important}
</style>
<script>
document.addEventListener('DOMContentLoaded',function(){
  var r=document.querySelector('.incipit .rubrica'); if(r) r.textContent='Románico Maps';
  var e=document.querySelector('.incipit .entradilla');
  if(e){ var p=FRASE.split(' · '); e.textContent=p[0]; e.appendChild(document.createElement('br')); var s=document.createElement('strong'); s.textContent=p[1]; e.appendChild(s); }
  document.querySelectorAll('img[loading]').forEach(function(i){ i.loading='eager'; });
});
</script>"""


def servidor():
    class Silencio(http.server.SimpleHTTPRequestHandler):
        def __init__(self, *a, **k): super().__init__(*a, directory=str(WEB), **k)
        def log_message(self, *a): pass
    socketserver.ThreadingTCPServer.allow_reuse_address = True
    s = socketserver.ThreadingTCPServer(('127.0.0.1', PUERTO), Silencio)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    return s


def main(solo=None):
    s = servidor()
    try:
        for idioma, (origen, destino, frase) in IDIOMAS.items():
            if solo and idioma not in solo:
                continue
            html = (WEB / origen).read_text(encoding='utf-8')
            html = html.replace('</head>', ESTILO.replace('FRASE', repr(frase)) + '</head>', 1)
            # Insignias de las tiendas incrustadas: Chrome sin ventana a veces hace la foto antes de cargarlas
            def incrustar(m):
                f = (WEB / origen).parent / m.group(2)
                if not f.exists():
                    f = WEB / re.sub(r'^(\.\./)+', '', m.group(2))
                tipo = 'image/svg+xml' if f.suffix == '.svg' else 'image/png'
                return f'{m.group(1)}data:{tipo};base64,{base64.b64encode(f.read_bytes()).decode()}"'
            html = re.sub(r'(src=")((?:\.\./)*img/tiendas/[^"]+)"', incrustar, html)
            tmp = (WEB / origen).parent / f'_og_tmp_{idioma}.html'   # junto a su página, para que valgan sus rutas
            tmp.write_text(html, encoding='utf-8')
            png = Path(tempfile.gettempdir()) / f'og_{idioma}.png'
            try:
                subprocess.run([CHROME, '--headless=new', '--disable-gpu', '--hide-scrollbars', '--force-device-scale-factor=1',
                                '--virtual-time-budget=10000', f'--window-size=1200,630', f'--screenshot={png}',
                                f'http://127.0.0.1:{PUERTO}/{tmp.relative_to(WEB).as_posix()}'], check=True, capture_output=True, timeout=90)
            finally:
                tmp.unlink(missing_ok=True)
            im = Image.open(png).convert('RGB')
            assert im.size == (1200, 630), im.size
            im.save(WEB / destino, 'JPEG', quality=88, optimize=True, progressive=True)
            png.unlink(missing_ok=True)
            print('escrita', destino)
    finally:
        s.shutdown()


if __name__ == '__main__':
    main(sys.argv[1:] or None)
