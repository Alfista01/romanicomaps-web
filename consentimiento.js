/* Románico Maps · aviso de cookies y medición de campañas (R21 / R21-b / píxel de Meta de R22).
 *
 * Fuente única: este fichero, incluido en todas las páginas desde _src/marca.py (FUENTES).
 * Los identificadores (Google Ads, conversión, píxel de Meta) vienen de marca.py en window.RM_CFG.
 *
 * Comportamiento (política de cookies de Antonio y Codex, 3-dic-2026):
 *  - Consent Mode BÁSICO: antes de elegir o si se rechaza no se carga ninguna etiqueta
 *    (ni Google ni Meta) y no se envía nada a terceros.
 *  - rm_cookies (localStorage): elección, fecha y versión; caduca a los 12 meses o si cambia VERSION.
 *  - rm_origen (sessionStorage): UTM de llegada, solo tras aceptar; se borra al rechazar o retirar.
 *  - Los botones de tienda llevan las UTM de llegada solo con consentimiento; si no, las fijas («web»).
 *  - «Configurar cookies» en el pie de cada página; retirar es tan fácil como aceptar.
 */
(function () {
  'use strict';
  var CFG = window.RM_CFG || {};
  var VERSION = '2026-12-16';           // cambia si cambian finalidades o proveedores: se vuelve a preguntar
  var DOCE_MESES = 365 * 24 * 3600 * 1000;
  var CLAVE = 'rm_cookies', ORIGEN = 'rm_origen';
  var LANG = (document.documentElement.lang || '').toLowerCase();
  var PT = LANG.indexOf('pt') === 0, EN = LANG.indexOf('en') === 0;   // ES · PT · EN (20-dic-2026)
  var T = PT ? {
    texto: 'Com o seu consentimento, utilizamos cookies para medir que campanhas da Google e da Meta trazem descarregamentos da aplicação. Se recusar, o site e os descarregamentos funcionam igual.',
    aceptar: 'Aceitar', rechazar: 'Recusar', politica: 'Política de cookies', configurar: 'Configurar cookies',
    estadoSi: 'Escolha atual: aceite.', estadoNo: 'Escolha atual: recusada.', url: '/pt/cookies.html'
  } : EN ? {
    texto: 'With your consent, we use cookies to measure which Google and Meta campaigns bring app downloads. If you reject them, the website and downloads work just the same.',
    aceptar: 'Accept', rechazar: 'Reject', politica: 'Cookie policy', configurar: 'Cookie settings',
    estadoSi: 'Current choice: accepted.', estadoNo: 'Current choice: rejected.', url: '/en/cookies.html'
  } : {
    texto: 'Si nos das permiso, usamos cookies para medir qué campañas de Google y Meta traen descargas de la app. Si las rechazas, la web y las descargas funcionan igual.',
    aceptar: 'Aceptar', rechazar: 'Rechazar', politica: 'Política de cookies', configurar: 'Configurar cookies',
    estadoSi: 'Elección actual: aceptadas.', estadoNo: 'Elección actual: rechazadas.', url: '/cookies.html'
  };

  // --- Almacenamiento (nunca rompe la página si el navegador lo bloquea) -------------------
  function leer(store, k) { try { return window[store].getItem(k); } catch (e) { return null; } }
  function escribir(store, k, v) { try { window[store].setItem(k, v); } catch (e) {} }
  function borrar(store, k) { try { window[store].removeItem(k); } catch (e) {} }

  function eleccion() {
    var raw = leer('localStorage', CLAVE);
    if (!raw) return null;
    try {
      var d = JSON.parse(raw);
      if (d.v !== VERSION || !d.f || (Date.now() - Date.parse(d.f)) > DOCE_MESES) {
        borrar('localStorage', CLAVE);          // vencida o de otra versión: se vuelve a preguntar
        return null;
      }
      return d.e === 'aceptar' ? 'aceptar' : 'rechazar';
    } catch (e) { borrar('localStorage', CLAVE); return null; }
  }

  function guardar(e) {
    escribir('localStorage', CLAVE, JSON.stringify({ e: e, f: new Date().toISOString(), v: VERSION }));
  }

  // --- Limpieza al rechazar o retirar --------------------------------------------------------
  var COOKIES_OPCIONALES = ['_gcl_au', '_gcl_aw', '_gcl_dc', '_gcl_gb', '_fbp', '_fbc'];
  function borrarCookies() {
    var host = location.hostname, dominios = ['', host, '.' + host];
    var partes = host.split('.');
    if (partes.length > 2) dominios.push('.' + partes.slice(-2).join('.'));
    if (host.indexOf('romanicomaps.com') !== -1) dominios.push('.romanicomaps.com');
    COOKIES_OPCIONALES.forEach(function (n) {
      dominios.forEach(function (d) {
        document.cookie = n + '=; expires=Thu, 01 Jan 1970 00:00:00 GMT; path=/' + (d ? '; domain=' + d : '');
      });
    });
  }

  // --- Origen de campaña (solo con consentimiento) ------------------------------------------
  function utmDeLaUrl() {
    var p = new URLSearchParams(location.search), o = {};
    ['utm_source', 'utm_medium', 'utm_campaign'].forEach(function (k) {
      var v = p.get(k);
      if (v) o[k] = v.slice(0, 60);
    });
    return o.utm_source ? o : null;
  }

  function origen() {
    var nuevo = utmDeLaUrl();
    if (nuevo) { escribir('sessionStorage', ORIGEN, JSON.stringify(nuevo)); return nuevo; }
    try { return JSON.parse(leer('sessionStorage', ORIGEN) || 'null'); } catch (e) { return null; }
  }

  function ctIos(o) {
    return [o.utm_source, o.utm_medium, o.utm_campaign].filter(Boolean).join('_')
      .toLowerCase().replace(/[^a-z0-9_-]/g, '').slice(0, 40);
  }

  function enlacesTienda() {
    return Array.prototype.filter.call(document.querySelectorAll('a[href]'), function (a) {
      return /apps\.apple\.com|play\.google\.com/.test(a.href);
    });
  }

  function plataforma(a) { return /play\.google\.com/.test(a.href) ? 'android' : 'ios'; }

  function aplicarOrigen(o) {
    if (!o) return;
    enlacesTienda().forEach(function (a) {
      try {
        var u = new URL(a.href);
        if (/apps\.apple\.com/.test(u.hostname)) {
          if (u.pathname.indexOf('/redeem') === -1) u.searchParams.set('ct', ctIos(o));
        } else {
          var ref = new URLSearchParams(u.searchParams.get('referrer') || '');
          ['utm_source', 'utm_medium', 'utm_campaign'].forEach(function (k) {
            if (o[k]) ref.set(k, o[k]); else ref.delete(k);
          });
          u.searchParams.set('referrer', ref.toString());
        }
        a.href = u.toString();
      } catch (e) {}
    });
  }

  // --- Etiquetas (solo tras aceptar) ---------------------------------------------------------
  var activo = false;
  function cargarScript(src) {
    var s = document.createElement('script'); s.async = true; s.src = src;
    document.head.appendChild(s);
  }

  function activar() {
    if (activo) return;
    activo = true;
    if (CFG.googleAds) {
      window.dataLayer = window.dataLayer || [];
      window.gtag = function () { window.dataLayer.push(arguments); };
      // Básico: solo se llega aquí con consentimiento. Sin personalización ni analítica.
      window.gtag('consent', 'default', {
        ad_storage: 'granted', ad_user_data: 'granted',
        ad_personalization: 'denied', analytics_storage: 'denied'
      });
      window.gtag('js', new Date());
      window.gtag('config', CFG.googleAds, { allow_ad_personalization_signals: false });
      cargarScript('https://www.googletagmanager.com/gtag/js?id=' + encodeURIComponent(CFG.googleAds));
    }
    if (CFG.metaPixel) {
      /* Código base del píxel de Meta (fbevents.js), solo tras aceptar. */
      var f = window, b = document, n;
      if (!f.fbq) {
        n = f.fbq = function () { n.callMethod ? n.callMethod.apply(n, arguments) : n.queue.push(arguments); };
        if (!f._fbq) f._fbq = n;
        n.push = n; n.loaded = true; n.version = '2.0'; n.queue = [];
        cargarScript('https://connect.facebook.net/en_US/fbevents.js');
      }
      f.fbq('init', CFG.metaPixel);
      f.fbq('track', 'PageView');
    }
    aplicarOrigen(origen());
  }

  function medirClic(ev) {
    if (!activo) return;
    var a = ev.target.closest && ev.target.closest('a[href]');
    if (!a || !/apps\.apple\.com|play\.google\.com/.test(a.href)) return;
    var pl = plataforma(a);
    try {
      if (window.gtag && CFG.googleAdsConversion) {
        window.gtag('event', 'conversion', { send_to: CFG.googleAdsConversion, transport_type: 'beacon' });
        window.gtag('event', 'clic_tienda', { plataforma: pl, transport_type: 'beacon' });
      }
      if (window.fbq) window.fbq('trackCustom', 'ClicTienda', { plataforma: pl });
    } catch (e) {}
  }

  // --- Aviso ------------------------------------------------------------------------------------
  var aviso = null;
  function estilos() {
    if (document.getElementById('rm-cookies-css')) return;
    var css = document.createElement('style'); css.id = 'rm-cookies-css';
    css.textContent =
      '.rm-cookies{position:fixed;left:0;right:0;bottom:0;z-index:2147483000;background:#231D15;color:#F4EBDA;' +
      'box-shadow:0 -4px 18px rgba(0,0,0,.25);font:16px/1.45 "EB Garamond",Georgia,serif}' +
      '.rm-cookies .rm-c-env{max-width:960px;margin:0 auto;padding:14px 18px;display:flex;flex-wrap:wrap;gap:10px 18px;align-items:center}' +
      '.rm-cookies p{margin:0;flex:1 1 420px}' +
      '.rm-cookies a{color:#E8C77A}' +
      '.rm-cookies .rm-c-bot{display:flex;gap:10px;flex:0 0 auto}' +
      '.rm-cookies button{font:inherit;min-width:118px;padding:8px 16px;border-radius:6px;cursor:pointer;' +
      'border:1px solid #E8C77A;background:#E8C77A;color:#231D15;font-weight:600}' +
      '.rm-cookies .rm-c-estado{flex-basis:100%;font-size:14px;opacity:.85;margin:0}' +
      '.rm-c-pie{background:none;border:0;padding:0;font:inherit;color:inherit;text-decoration:underline;cursor:pointer}';
    document.head.appendChild(css);
  }

  function mostrarAviso(conEstado) {
    estilos();
    cerrarAviso();
    var actual = eleccion();
    aviso = document.createElement('div');
    aviso.className = 'rm-cookies';
    aviso.setAttribute('role', 'dialog');
    aviso.setAttribute('aria-live', 'polite');
    aviso.setAttribute('aria-label', T.configurar);
    // Los dos botones tienen el mismo estilo y tamaño: mismo peso visual.
    aviso.innerHTML = '<div class="rm-c-env"><p>' + T.texto + ' <a href="' + T.url + '">' + T.politica + '</a>.</p>' +
      '<div class="rm-c-bot"><button type="button" data-rm="rechazar">' + T.rechazar + '</button>' +
      '<button type="button" data-rm="aceptar">' + T.aceptar + '</button></div>' +
      (conEstado && actual ? '<p class="rm-c-estado">' + (actual === 'aceptar' ? T.estadoSi : T.estadoNo) + '</p>' : '') +
      '</div>';
    aviso.addEventListener('click', function (ev) {
      var b = ev.target.closest('button[data-rm]');
      if (!b) return;
      decidir(b.getAttribute('data-rm'));
    });
    document.body.appendChild(aviso);
  }

  function cerrarAviso() { if (aviso && aviso.parentNode) aviso.parentNode.removeChild(aviso); aviso = null; }

  function decidir(e) {
    var antes = activo;
    guardar(e);
    cerrarAviso();
    if (e === 'aceptar') { activar(); return; }
    borrar('sessionStorage', ORIGEN);
    borrarCookies();
    // Si las etiquetas ya estaban cargadas, se recarga para que no vuelvan a escribir nada.
    if (antes) location.reload();
  }

  function enlacePie() {
    var pie = document.querySelector('footer .env') || document.querySelector('footer');
    if (!pie || pie.querySelector('.rm-c-pie')) return;
    var p = document.createElement('p');
    var b = document.createElement('button');
    b.type = 'button'; b.className = 'rm-c-pie'; b.textContent = T.configurar;
    b.addEventListener('click', function () { mostrarAviso(true); });
    p.appendChild(b);
    pie.appendChild(p);
  }

  function iniciar() {
    enlacePie();
    document.addEventListener('click', medirClic, true);
    var e = eleccion();
    if (e === 'aceptar') activar();
    else if (e === null) { borrar('sessionStorage', ORIGEN); mostrarAviso(false); }
    // Con «rechazar» no se carga nada y no se muestra el aviso (se cambia desde el pie).
  }

  window.RM_COOKIES = { configurar: function () { mostrarAviso(true); } };
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', iniciar);
  else iniciar();
})();
