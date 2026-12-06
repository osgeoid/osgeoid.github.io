// Visitor statistics for every site under osgeo.id: the main site and each tutorial.
//
// ONE FILE FOR ALL SITES. The main site loads it from assets/html/consent.html, and every tutorial
// loads it from https://osgeo.id/assets/js/consent.js (include-after-body in the tutorial's
// _quarto.yml, set up by osgeoid/tutorial-template). A change here reaches all of them on their next
// page load, without rebuilding any tutorial. Because tutorials depend on it, keep it working on its
// own: no other file, stylesheet or library, and test a change on a tutorial page as well.
//
// Google Analytics 4 (G-GB1EXR5QLQ) is loaded only after the visitor agrees. Until they click
// "Allow", nothing is requested from Google: gtag.js is only added to the page by loadAnalytics().
// The choice is kept in browser storage under osgeoid-analytics-consent ("granted" or "denied").
// All sites share the osgeo.id origin, so one choice covers the main site and every tutorial. If
// storage is blocked, the banner asks again on the next page. A link with class "consent-settings"
// (the "Cookie settings" link in each footer) reopens the banner, and withdrawing consent turns
// Analytics off and removes Google's _ga cookies.
//
// Analytics runs only on osgeo.id itself. Anywhere else (a local preview, a copy of the site) the
// banner still appears, so it can be tested, but nothing is sent to Google.
//
// Every page view carries a content group: "osgeo.id" for the main site, or the tutorial's
// repository name, from the first part of the address (osgeo.id/traveling-salesman-problem/...).
// In Analytics, Reports > Engagement > Pages and screens, choose "Content group" to see each
// tutorial's totals. Google's description of the parameter:
// https://support.google.com/analytics/answer/11523339
//
// Why not Quarto's own options: google-analytics loads gtag.js before the visitor chooses, and the
// cookie-consent library has no Bahasa Indonesia and its default text mentions targeted ads, which
// these sites do not have.
//
// What this collects and why: en/privacy.qmd and id/privacy.qmd (osgeo.id/en/privacy.html).
(function () {
  var GA_ID = "G-GB1EXR5QLQ";
  var KEY = "osgeoid-analytics-consent";
  var LIVE = location.hostname === "osgeo.id";
  var MAIN_SECTIONS = ["", "en", "id", "index.html"];   // first path segments of the main site

  var isId = document.documentElement.lang === "id";
  var T = isId ? {
    label: "Persetujuan statistik pengunjung",
    text: "Boleh kami menghitung kunjungan Anda? Dengan izin Anda, Google Analytics mencatat halaman yang dibaca di osgeo.id dan tutorial-tutorialnya, supaya kami tahu materi mana yang berguna. Tidak ada yang dikirim ke Google tanpa persetujuan Anda.",
    allow: "Izinkan",
    deny: "Tidak, terima kasih",
    more: "Privasi",
    href: "/id/privacy.html"
  } : {
    label: "Visitor statistics consent",
    text: "May we count your visit? With your OK, Google Analytics records which pages are read on osgeo.id and its tutorials, so we know what is useful. Nothing is sent to Google unless you agree.",
    allow: "Allow",
    deny: "No thanks",
    more: "Privacy",
    href: "/en/privacy.html"
  };
  if (!LIVE) T.href = "https://osgeo.id" + T.href;       // a preview has no privacy page of its own

  function contentGroup() {
    var first = location.pathname.split("/")[1] || "";
    return MAIN_SECTIONS.indexOf(first) >= 0 ? "osgeo.id" : first;
  }

  function getChoice() {
    try { return localStorage.getItem(KEY); } catch (e) { return null; }
  }
  function setChoice(v) {
    try { localStorage.setItem(KEY, v); } catch (e) { /* storage blocked */ }
  }

  var loaded = false;
  function loadAnalytics() {
    if (loaded || !LIVE) return;
    loaded = true;
    window["ga-disable-" + GA_ID] = false;
    window.dataLayer = window.dataLayer || [];
    window.gtag = function () { window.dataLayer.push(arguments); };
    window.gtag("js", new Date());
    window.gtag("config", GA_ID, { content_group: contentGroup() });
    var s = document.createElement("script");
    s.async = true;
    s.src = "https://www.googletagmanager.com/gtag/js?id=" + GA_ID;
    document.head.appendChild(s);
  }

  function removeGaCookies() {
    // Google's official per-property switch, then expire every _ga cookie on this host and its
    // parent domains.
    window["ga-disable-" + GA_ID] = true;
    var parts = location.hostname.split(".");
    var domains = [""];
    for (var i = 0; i < parts.length - 1; i++) {
      domains.push("; domain=." + parts.slice(i).join("."));
    }
    document.cookie.split(";").forEach(function (c) {
      var name = c.split("=")[0].trim();
      if (name.indexOf("_ga") !== 0) return;
      domains.forEach(function (d) {
        document.cookie = name + "=; expires=Thu, 01 Jan 1970 00:00:00 GMT; path=/" + d;
      });
    });
  }

  // The banner's own styles, so it looks the same on every site whatever its stylesheet. Colours
  // are osgeo.id's: dark #003A40 and green #4DB05B (dark text on green: 4.6:1). Allow and decline
  // are the same size and weight, so neither choice is pushed.
  var CSS =
    ".consent-banner{position:fixed;right:1rem;bottom:1rem;z-index:1080;max-width:26rem;" +
    "background:#fff;color:#003A40;border:1px solid #cfe7d3;border-top:4px solid #4DB05B;" +
    "border-radius:6px;box-shadow:0 6px 24px rgba(0,58,64,.18);padding:1rem 1.1rem;" +
    "font-size:.92rem;line-height:1.5;text-align:left}" +
    ".consent-banner .consent-text{margin:0 0 .8rem}" +
    ".consent-actions{display:flex;flex-wrap:wrap;align-items:center;gap:.5rem .75rem}" +
    ".consent-actions button{font:inherit;font-weight:700;padding:.4rem 1rem;border-radius:4px;" +
    "border:2px solid #003A40;color:#003A40;cursor:pointer}" +
    ".consent-allow{background:#4DB05B}" +
    ".consent-deny{background:#fff}" +
    ".consent-banner .consent-more{color:#003A40;text-decoration:underline}" +
    ".consent-actions button:focus-visible,.consent-banner .consent-more:focus-visible{" +
    "outline:3px solid #003A40;outline-offset:2px}" +
    "@media (max-width:640px){.consent-banner{left:0;right:0;bottom:0;max-width:none;" +
    "border-radius:0;padding:1rem var(--gutter,1rem)}}";
  var styled = false;
  function addStyles() {
    if (styled) return;
    styled = true;
    var st = document.createElement("style");
    st.textContent = CSS;
    document.head.appendChild(st);
  }

  var banner = null;
  function showBanner() {
    if (banner) { banner.querySelector("button").focus(); return; }
    addStyles();
    banner = document.createElement("div");
    banner.className = "consent-banner";
    banner.setAttribute("role", "region");
    banner.setAttribute("aria-label", T.label);
    banner.innerHTML =
      '<p class="consent-text"></p>' +
      '<div class="consent-actions">' +
      '<button type="button" class="consent-allow"></button>' +
      '<button type="button" class="consent-deny"></button>' +
      '<a class="consent-more"></a>' +
      '</div>';
    banner.querySelector(".consent-text").textContent = T.text;
    banner.querySelector(".consent-allow").textContent = T.allow;
    banner.querySelector(".consent-deny").textContent = T.deny;
    var more = banner.querySelector(".consent-more");
    more.textContent = T.more;
    more.setAttribute("href", T.href);
    banner.querySelector(".consent-allow").addEventListener("click", function () {
      setChoice("granted");
      loadAnalytics();
      close();
    });
    banner.querySelector(".consent-deny").addEventListener("click", function () {
      var wasLoaded = loaded;
      setChoice("denied");
      removeGaCookies();
      close();
      // gtag.js cannot be unloaded; a reload makes sure it is gone.
      if (wasLoaded) location.reload();
    });
    document.body.appendChild(banner);
  }
  function close() {
    if (banner) { banner.remove(); banner = null; }
  }

  // The footer link may be written after this script runs, so listen on the document.
  document.addEventListener("click", function (ev) {
    var a = ev.target.closest && ev.target.closest(".consent-settings");
    if (!a) return;
    ev.preventDefault();
    showBanner();
  });

  function start() {
    var choice = getChoice();
    if (choice === "granted") loadAnalytics();
    else if (choice !== "denied") showBanner();
  }
  if (document.body) start();
  else document.addEventListener("DOMContentLoaded", start);
})();
