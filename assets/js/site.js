/* Qixuan Wang — language and theme toggles. No dependencies.
   The inline script in each page's <head> sets data-lang / data-theme before first paint;
   this file only wires up the buttons and keeps titles and labels in sync. */
(function () {
  "use strict";

  var doc = document.documentElement;
  var LANG_KEY = "qw-lang";
  var THEME_KEY = "qw-theme";

  function store(key, value) {
    try { localStorage.setItem(key, value); } catch (e) {}
  }
  function read(key) {
    try { return localStorage.getItem(key); } catch (e) { return null; }
  }

  /* ---------- Language ---------- */
  function applyLang(lang) {
    doc.setAttribute("data-lang", lang);
    doc.lang = lang === "zh" ? "zh-CN" : "en";
    var t = doc.getAttribute("data-title-" + lang);
    if (t) document.title = t;
    var d = doc.getAttribute("data-desc-" + lang);
    var meta = document.querySelector('meta[name="description"]');
    if (d && meta) meta.setAttribute("content", d);
    document.querySelectorAll("[data-aria-en]").forEach(function (el) {
      el.setAttribute("aria-label", el.getAttribute("data-aria-" + lang) || "");
    });
    document.querySelectorAll("[data-alt-en]").forEach(function (el) {
      el.setAttribute("alt", el.getAttribute("data-alt-" + lang) || "");
    });
  }

  function toggleLang() {
    var next = doc.getAttribute("data-lang") === "zh" ? "en" : "zh";
    store(LANG_KEY, next);
    applyLang(next);
    if (/[?&]lang=/.test(location.search) && window.history && history.replaceState) {
      var url = new URL(location.href);
      url.searchParams.set("lang", next);
      history.replaceState(null, "", url.toString());
    }
  }

  /* ---------- Theme ---------- */
  function applyTheme(theme) {
    doc.setAttribute("data-theme", theme);
    var meta = document.querySelector('meta[name="theme-color"]');
    if (meta) meta.setAttribute("content", theme === "dark" ? "#000000" : "#ffffff");
  }

  function toggleTheme() {
    var next = doc.getAttribute("data-theme") === "dark" ? "light" : "dark";
    store(THEME_KEY, next);
    applyTheme(next);
  }

  var mq = window.matchMedia ? window.matchMedia("(prefers-color-scheme: dark)") : null;
  if (mq) {
    var onScheme = function (e) {
      var saved = read(THEME_KEY);
      if (saved !== "dark" && saved !== "light") applyTheme(e.matches ? "dark" : "light");
    };
    if (mq.addEventListener) mq.addEventListener("change", onScheme);
    else if (mq.addListener) mq.addListener(onScheme);
  }

  /* ---------- Wire up ---------- */
  applyLang(doc.getAttribute("data-lang") === "zh" ? "zh" : "en");
  applyTheme(doc.getAttribute("data-theme") === "dark" ? "dark" : "light");

  document.querySelectorAll("[data-action='lang']").forEach(function (btn) {
    btn.addEventListener("click", toggleLang);
  });
  document.querySelectorAll("[data-action='theme']").forEach(function (btn) {
    btn.addEventListener("click", toggleTheme);
  });

  document.querySelectorAll("[data-year]").forEach(function (el) {
    el.textContent = String(new Date().getFullYear());
  });

  /* ---------- Email: clicking an address copies it ----------
     Many visitors have no mail app set up, so a bare mailto: link does nothing.
     A plain click copies the address and confirms it in a small bubble right at the
     link, so the confirmation appears where the visitor is looking. The href stays a real mailto:
     for "Copy Email Address" in the context menu, modifier-clicks and no-JS. */
  var tip = null;
  var tipTimer = 0;
  var live = document.createElement("div");   // screen readers hear the same message
  live.className = "vh";
  live.setAttribute("role", "status");
  live.setAttribute("aria-live", "polite");
  document.body.appendChild(live);

  function hideTip() {
    clearTimeout(tipTimer);
    if (tip) tip.classList.remove("is-on");
  }

  function showTip(link, point, title, address, ok) {
    if (!tip) {
      tip = document.createElement("div");
      tip.className = "copied";
      tip.setAttribute("aria-hidden", "true");
      tip.innerHTML =
        '<svg class="copied__icon" viewBox="0 0 20 20"><circle cx="10" cy="10" r="10"/>' +
        '<path class="copied__ok" d="M5.9 10.3l2.7 2.7 5.5-5.9"/><path class="copied__no" d="M10 5.6v5.4M10 14.2v.2"/></svg>' +
        '<span class="copied__body"><span class="copied__title"></span><span class="copied__addr"></span></span>' +
        '<span class="copied__arrow"></span>';
      document.body.appendChild(tip);
    }
    tip.querySelector(".copied__title").textContent = title;
    tip.querySelector(".copied__addr").textContent = address;
    tip.classList.toggle("is-error", !ok);

    // Anchor to the line of the link that was clicked (a link can wrap onto two lines).
    var rects = link.getClientRects();
    var r = rects[0] || link.getBoundingClientRect();
    for (var i = 0; point && i < rects.length; i++) {
      if (point.y >= rects[i].top - 2 && point.y <= rects[i].bottom + 2) { r = rects[i]; break; }
    }
    tip.classList.remove("is-on", "is-below");
    var w = tip.offsetWidth, h = tip.offsetHeight;
    var vw = document.documentElement.clientWidth;
    var gap = 10, edge = 12;
    var cx = r.left + r.width / 2;
    var left = Math.max(edge, Math.min(cx - w / 2, vw - edge - w));
    var below = r.top - h - gap < edge;          // no room above: show it under the link
    var top = below ? r.bottom + gap : r.top - h - gap;
    tip.classList.toggle("is-below", below);
    tip.style.left = Math.round(left + window.pageXOffset) + "px";
    tip.style.top = Math.round(top + window.pageYOffset) + "px";
    tip.style.setProperty("--arrow-x", Math.round(Math.max(18, Math.min(cx - left, w - 18))) + "px");
    void tip.offsetWidth;                          // restart the entrance if it is already showing
    tip.classList.add("is-on");

    live.textContent = "";
    setTimeout(function () { live.textContent = title + " " + address; }, 30);
    clearTimeout(tipTimer);
    tipTimer = setTimeout(hideTip, ok ? 2400 : 6000);
  }

  document.addEventListener("keydown", function (e) { if (e.key === "Escape") hideTip(); });
  window.addEventListener("resize", hideTip);
  document.addEventListener("pointerdown", function (e) {
    if (tip && !tip.contains(e.target) && !(e.target.closest && e.target.closest('a[href^="mailto:"]'))) hideTip();
  });

  function copyText(text) {
    if (navigator.clipboard && window.isSecureContext) {
      return navigator.clipboard.writeText(text).catch(function () { return legacyCopy(text); });
    }
    return legacyCopy(text);
  }

  function legacyCopy(text) {
    return new Promise(function (resolve, reject) {
      var ta = document.createElement("textarea");
      ta.value = text;
      ta.setAttribute("readonly", "");
      ta.style.cssText = "position:fixed;top:0;left:0;opacity:0;pointer-events:none";
      document.body.appendChild(ta);
      ta.select();
      var ok = false;
      try { ok = document.execCommand("copy"); } catch (e) {}
      document.body.removeChild(ta);
      if (ok) resolve(); else reject(new Error("copy failed"));
    });
  }

  document.addEventListener("click", function (e) {
    var link = e.target && e.target.closest ? e.target.closest('a[href^="mailto:"]') : null;
    if (!link || e.defaultPrevented || e.button !== 0 || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return;
    var address = decodeURIComponent(link.getAttribute("href").slice(7).split("?")[0]);
    if (!address) return;
    e.preventDefault();
    var zh = doc.getAttribute("data-lang") === "zh";
    var point = e.detail ? { x: e.clientX, y: e.clientY } : null;   // null: activated from the keyboard
    copyText(address).then(
      function () { showTip(link, point, zh ? "邮箱已复制，可直接粘贴" : "Email copied, ready to paste", address, true); },
      function () {
        // Could not copy: show the address so it can be copied by hand, and fall back to the mail app.
        showTip(link, point, zh ? "无法自动复制，请手动复制" : "Couldn’t copy automatically", address, false);
        window.location.href = link.href;
      }
    );
  });
})();
