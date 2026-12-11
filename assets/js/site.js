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
     A plain click copies the address and says so; the href stays a real mailto:
     for "Copy Email Address" in the context menu, modifier-clicks and no-JS. */
  var toast = null;
  var toastTimer = 0;

  function showToast(message) {
    if (!toast) {
      toast = document.createElement("div");
      toast.className = "toast";
      toast.setAttribute("role", "status");
      toast.setAttribute("aria-live", "polite");
      document.body.appendChild(toast);
    }
    toast.textContent = message;
    // restart the entrance even if a toast is already showing
    toast.classList.remove("is-on");
    void toast.offsetWidth;
    toast.classList.add("is-on");
    clearTimeout(toastTimer);
    toastTimer = setTimeout(function () { toast.classList.remove("is-on"); }, 2600);
  }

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
    copyText(address).then(
      function () { showToast((zh ? "邮箱已复制：" : "Email copied: ") + address); },
      function () {
        // Could not copy: show the address so it can be copied by hand, and fall back to the mail app.
        showToast(address);
        window.location.href = link.href;
      }
    );
  });
})();
