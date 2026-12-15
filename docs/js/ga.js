// Google Analytics 4 for emuskins.com (property "emuskins.com", G-QDSX4RNMQ3).
// Google's tag loads only on the live site, so local runs and CI send no hits.
(function () {
  if (!/^(www\.)?emuskins\.com$/.test(location.hostname)) return;
  var id = "G-QDSX4RNMQ3";
  var tag = document.createElement("script");
  tag.async = true;
  tag.src = "https://www.googletagmanager.com/gtag/js?id=" + id;
  document.head.appendChild(tag);
  window.dataLayer = window.dataLayer || [];
  window.gtag = function () { window.dataLayer.push(arguments); };
  window.gtag("js", new Date());
  window.gtag("config", id);
})();
