/* Románico Maps · páginas de gestión (moderación; usuarios y dispositivos con el paso 2.4).
 * Inicio de sesión con la cuenta de Supabase del moderador y llamadas al servidor
 * (airtable-proxy), que comprueba en cada operación que la cuenta está en `moderadores`.
 * Sin secretos: la clave «anon» es pública (la llevan también las apps). */
(function () {
  'use strict';
  var URL_SB = 'https://pghrrhyoohmjivulbtbw.supabase.co';
  var ANON = 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6InBnaHJyaHlvb2htaml2dWxidGJ3Iiwicm9sZSI6ImFub24iLCJpYXQiOjE3NjAyNzY2NzQsImV4cCI6MjA3NTg1MjY3NH0.FzmGtXEsFI9xWBsJ0WriMpK1ziSLgQ54KYFV8Hr8ISw';
  var PROXY = URL_SB + '/functions/v1/airtable-proxy';
  var sb = window.supabase.createClient(URL_SB, ANON, { auth: { persistSession: true, detectSessionInUrl: true } });
  var sesion = null;
  function $(id) { return document.getElementById(id); }
  function esc(t) {
    return String(t == null ? '' : t).replace(/[&<>"']/g, function (c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c];
    });
  }
  function aviso(id, t, err) { $(id).innerHTML = t ? '<div class="aviso' + (err ? ' error' : '') + '">' + esc(t) + '</div>' : ''; }
  function fecha(s) {
    if (!s) return '';
    try { return new Date(s).toLocaleString('es-ES', { dateStyle: 'medium', timeStyle: 'short' }); } catch (e) { return s; }
  }
  function alertaEn(el, t) {
    var d = el.querySelector('.err') || el.appendChild(Object.assign(document.createElement('div'), { className: 'aviso error err' }));
    d.textContent = t;
  }
  async function proxy(operation, params) {
    var r = await fetch(PROXY, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', apikey: ANON, Authorization: 'Bearer ' + sesion.access_token },
      body: JSON.stringify({ operation: operation, params: params || {} })
    });
    var j = {};
    try { j = await r.json(); } catch (e) {}
    if (!r.ok) throw new Error(j.detalle || j.error || ('Error ' + r.status));
    return j;
  }

  /** Muestra el acceso o la aplicación. opYo comprueba el permiso; alEntrar pinta la página. */
  function iniciar(opYo, alEntrar) {
    async function arrancar() {
      var s = await sb.auth.getSession();
      sesion = s.data.session;
      if (!sesion) { $('login').hidden = false; $('app').hidden = true; $('salir').hidden = true; $('yo').textContent = ''; return; }
      try {
        var yo = await proxy(opYo);
        $('yo').textContent = yo.nombre + ' · ' + yo.email;
        $('login').hidden = true; $('app').hidden = false; $('salir').hidden = false;
        alEntrar(yo);
      } catch (e) {
        $('login').hidden = false; $('app').hidden = true; $('salir').hidden = false;
        aviso('msgLogin', 'Esta cuenta no tiene permiso (' + e.message + ').', true);
      }
    }
    $('entrar').onclick = async function () {
      aviso('msgLogin', '');
      var r = await sb.auth.signInWithPassword({ email: $('email').value.trim(), password: $('clave').value });
      if (r.error) { aviso('msgLogin', 'No se pudo entrar: ' + r.error.message, true); return; }
      arrancar();
    };
    $('enlace').onclick = async function () {
      var r = await sb.auth.signInWithOtp({
        email: $('email').value.trim(),
        options: { shouldCreateUser: false, emailRedirectTo: location.origin + location.pathname }
      });
      aviso('msgLogin', r.error ? 'No se pudo enviar: ' + r.error.message : 'Te hemos enviado un enlace a tu correo.', !!r.error);
    };
    $('salir').onclick = async function () { await sb.auth.signOut(); location.reload(); };
    sb.auth.onAuthStateChange(function (ev) { if (ev === 'SIGNED_IN' && !sesion) arrancar(); });
    arrancar();
  }

  window.RM_ADMIN = { $: $, esc: esc, aviso: aviso, fecha: fecha, alertaEn: alertaEn, proxy: proxy, iniciar: iniciar };
})();
