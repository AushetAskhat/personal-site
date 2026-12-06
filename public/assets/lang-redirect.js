// Send the visitor to a saved or browser-preferred language; default Russian.
(function () {
  var ok = ["kk", "ru", "en"], pick = null;
  try { pick = localStorage.getItem("lang"); } catch (e) {}
  if (ok.indexOf(pick) < 0) {
    var langs = navigator.languages || [navigator.language || ""];
    for (var i = 0; i < langs.length && !pick; i++) {
      var l = String(langs[i]).slice(0, 2).toLowerCase();
      if (ok.indexOf(l) >= 0) pick = l;
    }
  }
  location.replace((pick || "ru") + "/" + location.hash);
})();
