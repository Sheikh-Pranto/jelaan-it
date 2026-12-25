// Dashboard behaviour: mobile sidebar and bulk-selection helper.
(function () {
  "use strict";
  var app = document.getElementById("app");
  var btn = document.getElementById("menuBtn");
  if (app && btn) btn.addEventListener("click", function () { app.classList.toggle("open"); });

  var all = document.getElementById("selectAll");
  if (all) {
    all.addEventListener("change", function () {
      document.querySelectorAll("input[name=ids]").forEach(function (box) { box.checked = all.checked; });
    });
  }
})();

// Live visitor counter: refresh every 20 seconds while the tab is visible.
(function () {
  "use strict";
  var el = document.getElementById("liveCount");
  if (!el) return;
  function refresh() {
    if (document.hidden) return;
    fetch(el.dataset.url, { headers: { Accept: "application/json" }, credentials: "same-origin" })
      .then(function (r) { return r.ok ? r.json() : null; })
      .then(function (data) { if (data) el.textContent = data.online; })
      .catch(function () {});
  }
  setInterval(refresh, 20000);
})();
