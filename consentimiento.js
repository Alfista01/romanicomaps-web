/* Románico Maps · consentimiento para analítica y medición de campañas.
 *
 * Fuente única: este fichero, incluido en todas las páginas desde _src/marca.py (FUENTES).
 * La configuración de Google Ads y Meta viene de marca.py en window.RM_CFG.
 * El destino web de GA4 está aquí para que lo usen también las fichas ya publicadas.
 *
 * Comportamiento (política de cookies de Antonio y Codex, 3-dic-2026):
 *  - Consent Mode BÁSICO: antes de elegir o si se rechaza no se carga ninguna etiqueta
 *    (ni Google ni Meta) y no se envía nada a terceros.
 *  - rm_cookies (localStorage): elección, fecha y versión; caduca a los 12 meses o si cambia VERSION.
 *  - rm_origen (sessionStorage): UTM de llegada, solo con consentimiento de campañas.
 *  - «Configurar cookies» en el pie de cada página; retirar es tan fácil como aceptar.
 */
(function () {
  'use strict';
  if (location.origin !== 'https://romanicomaps.com') return;
  var CFG = window.RM_CFG || {};
  var GA4 = 'G-BGSDRV5NWC';
  var VERSION = '2026-12-20';           // nueva finalidad: se vuelve a preguntar
  var DOCE_MESES = 365 * 24 * 3600 * 1000;
  var CLAVE = 'rm_cookies', ORIGEN = 'rm_origen';
  var LANG = (document.documentElement.lang || '').toLowerCase();
  var PT = LANG.indexOf('pt') === 0, EN = LANG.indexOf('en') === 0;   // ES · PT · EN (20-dic-2026)
  var T = PT ? {
    texto: 'Com a sua autorização, usamos o Google Analytics para medir visitas e cliques nas lojas de aplicações, e o Google Ads e a Meta para medir campanhas. Pode escolher cada finalidade.',
    aceptar: 'Aceitar tudo', rechazar: 'Recusar tudo', politica: 'Política de cookies', configurar: 'Configurar cookies',
    analitica: 'Análise de visitas e cliques', campanas: 'Medição de campanhas publicitárias',
    guardar: 'Guardar preferências', url: '/pt/cookies.html'
  } : EN ? {
    texto: 'With your permission, we use Google Analytics to measure visits and app store clicks, and Google Ads and Meta to measure campaigns. You can choose each purpose.',
    aceptar: 'Accept all', rechazar: 'Reject all', politica: 'Cookie policy', configurar: 'Cookie settings',
    analitica: 'Visit and click analytics', campanas: 'Advertising campaign measurement',
    guardar: 'Save preferences', url: '/en/cookies.html'
  } : {
    texto: 'Con tu permiso, usamos Google Analytics para medir visitas y clics hacia las tiendas, y Google Ads y Meta para medir campañas. Puedes elegir cada finalidad.',
    aceptar: 'Aceptar todo', rechazar: 'Rechazar todo', politica: 'Política de cookies', configurar: 'Configurar cookies',
    analitica: 'Analítica de visitas y clics', campanas: 'Medición de campañas publicitarias',
    guardar: 'Guardar preferencias', url: '/cookies.html'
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
      var fecha = Date.parse(d.f);
      if (d.v !== VERSION || !Number.isFinite(fecha) || (Date.now() - fecha) > DOCE_MESES) {
        borrar('localStorage', CLAVE);          // vencida o de otra versión: se vuelve a preguntar
        return null;
      }
      return {a: d.a === true, c: d.c === true};
    } catch (e) { borrar('localStorage', CLAVE); return null; }
  }

  function guardar(e) {
    escribir('localStorage', CLAVE, JSON.stringify({ a: e.a, c: e.c, f: new Date().toISOString(), v: VERSION }));
  }

  // --- Limpieza al rechazar o retirar --------------------------------------------------------
  var COOKIES_OPCIONALES = ['_gcl_au', '_gcl_aw', '_gcl_dc', '_gcl_gb', '_fbp', '_fbc'];
  function borrarCookies(nombres) {
    var host = location.hostname, dominios = ['', host, '.' + host];
    var partes = host.split('.');
    if (partes.length > 2) dominios.push('.' + partes.slice(-2).join('.'));
    if (host.indexOf('romanicomaps.com') !== -1) dominios.push('.romanicomaps.com');
    nombres.forEach(function (n) {
      dominios.forEach(function (d) {
        document.cookie = n + '=; expires=Thu, 01 Jan 1970 00:00:00 GMT; path=/' + (d ? '; domain=' + d : '');
      });
    });
  }

  function limpiar(e) {
    if (!e.a) {
      window['ga-disable-' + GA4] = true;
      borrarCookies(['_ga', '_ga_' + GA4.slice(2), 'rm_ga', 'rm_ga_' + GA4.slice(2)]);
    }
    if (!e.c) {
      borrar('sessionStorage', ORIGEN);
      borrarCookies(COOKIES_OPCIONALES);
    }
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

  function plataforma(a) {
    var u = new URL(a.href, location.href);
    if (u.hostname === 'apps.apple.com' && /\/id6759716898\/?$/.test(u.pathname)) return 'ios';
    if (u.hostname === 'play.google.com' && u.pathname === '/store/apps/details' &&
        u.searchParams.get('id') === 'com.romanicomaps') return 'android';
    return null;
  }

  function aplicarOrigen(o) {
    if (!o) return;
    document.querySelectorAll('a.insignia[href]').forEach(function (a) {
      try {
        var u = new URL(a.href);
        var destino = plataforma(a);
        if (destino === 'ios') u.searchParams.set('ct', ctIos(o));
        if (destino === 'android') {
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
  var activo = {a: false, c: false};
  function cargarScript(src) {
    var s = document.createElement('script'); s.async = true; s.src = src;
    document.head.appendChild(s);
  }

  function urlAnalitica(direccion, campana) {
    if (!direccion) return '';
    var u = new URL(direccion);
    if (u.protocol !== 'https:' && u.protocol !== 'http:') return '';
    var limpia = new URL(u.origin);
    limpia.pathname = u.pathname;
    if (campana) {
      ['utm_source', 'utm_medium', 'utm_campaign', 'utm_content', 'utm_term'].forEach(function (nombre) {
        var valor = u.searchParams.get(nombre);
        if (valor && /^[\p{L}\p{N} _.-]{1,80}$/u.test(valor)) limpia.searchParams.set(nombre, valor);
      });
    }
    return limpia.href;
  }

  function activar(e) {
    activo = e;
    var destinoAds = e.c && CFG.googleAds;
    var destino = destinoAds || (e.a && GA4);
    if (destino) {
      window['ga-disable-' + GA4] = !e.a;
      window.dataLayer = window.dataLayer || [];
      window.gtag = function () { window.dataLayer.push(arguments); };
      window.gtag('consent', 'default', {
        ad_storage: e.c ? 'granted' : 'denied', ad_user_data: e.c ? 'granted' : 'denied',
        ad_personalization: 'denied', analytics_storage: e.a ? 'granted' : 'denied'
      });
      window.gtag('js', new Date());
      if (destinoAds) window.gtag('config', destinoAds, { allow_ad_personalization_signals: false });
      if (e.a) {
        window.gtag('config', GA4, {
          allow_google_signals: false, allow_ad_personalization_signals: false,
          cookie_domain: 'none', cookie_expires: 180 * 86400, cookie_update: false,
          page_location: urlAnalitica(location.href, true), page_referrer: urlAnalitica(document.referrer, false)
        });
      }
      cargarScript('https://www.googletagmanager.com/gtag/js?id=' + encodeURIComponent(destino));
    }
    if (e.c && CFG.metaPixel) {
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
    if (e.c) aplicarOrigen(origen());
  }

  function medirClic(ev) {
    if (!activo.a && !activo.c) return;
    var a = ev.target.closest && ev.target.closest('a[href]');
    var pl = a && plataforma(a);
    if (!pl) return;
    try {
      if (activo.a && window.gtag) {
        var ruta = location.pathname;
        var tipo = ruta.indexOf('/i/') === 0 ? 'ficha' : ruta.indexOf('/g/') === 0 ? 'campana' :
          /^\/(?:pt\/|en\/)?$/.test(ruta) ? 'portada' : 'interior';
        window.gtag('event', 'clic_tienda', {
          send_to: GA4, plataforma: pl, tipo_pagina: tipo, idioma: PT ? 'pt' : EN ? 'en' : 'es'
        });
      }
      if (activo.c && window.gtag && CFG.googleAdsConversion) {
        window.gtag('event', 'conversion', { send_to: CFG.googleAdsConversion, transport_type: 'beacon' });
      }
      if (activo.c && window.fbq) window.fbq('trackCustom', 'ClicTienda', { plataforma: pl });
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
      '.rm-cookies .rm-c-bot{display:flex;flex-wrap:wrap;gap:10px}' +
      '.rm-cookies button{font:inherit;min-width:118px;padding:8px 16px;border-radius:6px;cursor:pointer;' +
      'border:1px solid #E8C77A;background:#E8C77A;color:#231D15;font-weight:600}' +
      '.rm-cookies details{flex-basis:100%}.rm-cookies summary{cursor:pointer;color:#E8C77A}' +
      '.rm-cookies label{display:block;margin:6px 0}.rm-cookies{max-height:80vh;overflow:auto}' +
      '.rm-c-pie{background:none;border:0;padding:0;font:inherit;color:inherit;text-decoration:underline;cursor:pointer}';
    document.head.appendChild(css);
  }

  function mostrarAviso(conEstado) {
    estilos();
    cerrarAviso();
    var actual = eleccion() || {a: false, c: false};
    aviso = document.createElement('div');
    aviso.className = 'rm-cookies';
    aviso.setAttribute('role', 'dialog');
    aviso.setAttribute('aria-live', 'polite');
    aviso.setAttribute('aria-label', T.configurar);
    // Los dos botones tienen el mismo estilo y tamaño: mismo peso visual.
    aviso.innerHTML = '<div class="rm-c-env"><p>' + T.texto + ' <a href="' + T.url + '">' + T.politica + '</a>.</p>' +
      '<div class="rm-c-bot"><button type="button" data-rm="rechazar">' + T.rechazar + '</button>' +
      '<button type="button" data-rm="aceptar">' + T.aceptar + '</button></div>' +
      '<details' + (conEstado ? ' open' : '') + '><summary>' + T.configurar + '</summary>' +
      '<label><input type="checkbox" name="rm-analitica"' + (actual.a ? ' checked' : '') + '> ' + T.analitica + '</label>' +
      '<label><input type="checkbox" name="rm-campanas"' + (actual.c ? ' checked' : '') + '> ' + T.campanas + '</label>' +
      '<button type="button" data-rm="guardar">' + T.guardar + '</button></details>' +
      '</div>';
    aviso.addEventListener('click', function (ev) {
      var b = ev.target.closest('button[data-rm]');
      if (!b) return;
      var opcion = b.getAttribute('data-rm');
      if (opcion === 'guardar') {
        decidir({a: aviso.querySelector('[name="rm-analitica"]').checked,
          c: aviso.querySelector('[name="rm-campanas"]').checked});
      } else {
        decidir({a: opcion === 'aceptar', c: opcion === 'aceptar'});
      }
    });
    document.body.appendChild(aviso);
  }

  function cerrarAviso() { if (aviso && aviso.parentNode) aviso.parentNode.removeChild(aviso); aviso = null; }

  function decidir(e) {
    var cambia = activo.a !== e.a || activo.c !== e.c;
    var cargadas = activo.a || activo.c;
    guardar(e);
    cerrarAviso();
    limpiar(e);
    if (cargadas && cambia) {
      activo = {a: false, c: false};
      location.reload();
    } else if (cambia) activar(e);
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
    if (e) {
      limpiar(e);
      activar(e);
    } else {
      limpiar(activo);
      mostrarAviso(false);
    }
    window.addEventListener('storage', function (ev) {
      if (ev.key !== CLAVE && ev.key !== null) return;
      var otras = eleccion() || {a: false, c: false};
      if (activo.a === otras.a && activo.c === otras.c) return;
      limpiar(otras);
      location.reload();
    });
  }

  window.addEventListener('pageshow', function (ev) {
    if (!ev.persisted) return;
    var actual = eleccion();
    if ((activo.a || activo.c) && (!actual || actual.a !== activo.a || actual.c !== activo.c)) {
      limpiar(actual || {a: false, c: false});
      location.reload();
    }
  });

  window.RM_COOKIES = { configurar: function () { mostrarAviso(true); } };
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', iniciar);
  else iniciar();
})();
