// Google Analytics 4 for emuskins.com (property "emuskins.com", G-QDSX4RNMQ3).
// Google's tag loads only on the live site, so local runs and CI send no hits.
// Page addresses go to Google without their query or fragment: the editor,
// converter and preview take a download link in ?url=, which may carry a token.
// The submit page doesn't load this file, since it handles upload invites.
(function () {
  if (!/^(www\.)?emuskins\.com$/.test(location.hostname)) return;
  var id = "G-QDSX4RNMQ3";
  function bare(u) {
    try { var p = new URL(u); return p.origin + p.pathname; } catch (e) { return ""; }
  }
  var tag = document.createElement("script");
  tag.async = true;
  tag.src = "https://www.googletagmanager.com/gtag/js?id=" + id;
  document.head.appendChild(tag);
  window.dataLayer = window.dataLayer || [];
  window.gtag = function () { window.dataLayer.push(arguments); };
  window.gtag("js", new Date());
  window.gtag("set", { page_location: bare(location.href), page_referrer: bare(document.referrer) });
  window.gtag("config", id);
})();
