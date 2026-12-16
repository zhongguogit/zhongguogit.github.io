/* 平行中国 · 应用中心 公共工具 */
(function () {
  function $(sel, root) { return (root || document).querySelector(sel); }
  function $$(sel, root) { return Array.prototype.slice.call((root || document).querySelectorAll(sel)); }
  function param(name) {
    try { return (new URLSearchParams(location.search).get(name) || '').trim(); }
    catch (e) { return ''; }
  }
  function money(n) { return '¥' + (Math.round(n * 100) / 100); }
  var toastTimer = null;
  function toast(msg) {
    var el = document.getElementById('toast');
    if (!el) {
      el = document.createElement('div');
      el.id = 'toast';
      el.className = 'toast';
      el.setAttribute('role', 'status');
      el.setAttribute('aria-live', 'polite');
      document.body.appendChild(el);
    }
    el.textContent = msg;
    el.classList.add('show');
    clearTimeout(toastTimer);
    toastTimer = setTimeout(function () { el.classList.remove('show'); }, 2200);
  }
  try {
    if (window.self !== window.top && document.body.classList.contains('page-center')) {
      var back = document.querySelector('.topbar .back');
      if (back) back.setAttribute('target', '_top');
    }
  } catch (e) {}
  window.Apps = { $: $, $$: $$, param: param, money: money, toast: toast };
})();
