// Public website behaviour: navigation, service dialog, forms and privacy-friendly tracking.
(function () {
  "use strict";
  document.documentElement.classList.add("js");

  // ---- Tracking (no cookies; the server ignores bots and Do Not Track) ----
  var dnt = navigator.doNotTrack === "1";
  function track(type, label, serviceId) {
    if (dnt) return;
    fetch("/api/v1/track/", {
      method: "POST",
      keepalive: true,
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ event_type: type, label: label || "", service: serviceId || null, path: location.pathname }),
    }).catch(function () {});
  }
  document.addEventListener("click", function (e) {
    var el = e.target.closest("[data-track]");
    if (el) track("click", el.dataset.track);
  });
  // Heartbeat so the dashboard can show how many people are on the site right now.
  setInterval(function () { if (!document.hidden) track("ping"); }, 45000);

  // ---- Navigation ----
  var nav = document.getElementById("nav");
  function onScroll() { nav.classList.toggle("scrolled", window.scrollY > 24); }
  window.addEventListener("scroll", onScroll, { passive: true });
  onScroll();
  var toggle = document.getElementById("navToggle");
  var menu = document.getElementById("menu");
  toggle.addEventListener("click", function () {
    var open = menu.classList.toggle("open");
    toggle.setAttribute("aria-expanded", String(open));
  });
  menu.addEventListener("click", function (e) { if (e.target.tagName === "A") menu.classList.remove("open"); });

  // ---- Scroll reveal ----
  var items = document.querySelectorAll(".reveal");
  if ("IntersectionObserver" in window) {
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (entry) {
        if (entry.isIntersecting) { entry.target.classList.add("in"); io.unobserve(entry.target); }
      });
    }, { threshold: 0.12 });
    items.forEach(function (el) { io.observe(el); });
  } else {
    items.forEach(function (el) { el.classList.add("in"); });
  }

  // ---- Forms: shared JSON submit helper (text is always set via textContent) ----
  function submitForm(form, extra, onDone) {
    var status = form.querySelector(".status");
    var button = form.querySelector("button[type=submit]");
    var values = Object.fromEntries(new FormData(form).entries());
    Object.keys(extra || {}).forEach(function (k) { values[k] = extra[k]; });
    values.service = values.service ? Number(values.service) : null;
    values.source = form.dataset.source;
    status.className = "status";
    status.textContent = "";
    button.disabled = true;
    fetch("/api/v1/inquiries/", {
      method: "POST",
      headers: { "Content-Type": "application/json", Accept: "application/json" },
      body: JSON.stringify(values),
    })
      .then(function (res) {
        return res.json().catch(function () { return {}; }).then(function (data) { return { res: res, data: data }; });
      })
      .then(function (r) {
        if (r.res.ok) {
          form.reset();
          status.className = "status ok";
          status.textContent = r.data.detail || "Thank you! We will contact you soon.";
          if (onDone) onDone();
        } else if (r.res.status === 429) {
          status.className = "status error";
          status.textContent = "Too many requests. Please try again later.";
        } else {
          status.className = "status error";
          status.textContent = "Please check your details and try again.";
        }
      })
      .catch(function () {
        status.className = "status error";
        status.textContent = "Something went wrong. Please try again later.";
      })
      .then(function () { button.disabled = false; });
  }

  var contactForm = document.getElementById("inquiryForm");
  if (contactForm) {
    contactForm.addEventListener("submit", function (event) {
      event.preventDefault();
      submitForm(contactForm, {}, function () { track("click", "contact_form_sent"); });
    });
  }

  // ---- Service dialog ----
  var dialog = document.getElementById("serviceDialog");
  if (!dialog) return;
  var content = document.getElementById("dlgContent");
  var details = document.getElementById("dlgDetails");
  var request = document.getElementById("requestForm");
  var wa = document.getElementById("dlgWhatsapp");
  var current = null;

  function showDetails() { details.hidden = false; request.hidden = true; }

  function openService(card) {
    var id = Number(card.dataset.service);
    var tpl = document.getElementById("svc-" + id);
    if (!tpl) return;
    current = { id: id, title: card.dataset.title };
    content.textContent = "";
    content.appendChild(tpl.content.cloneNode(true));
    document.getElementById("reqServiceName").textContent = current.title;
    request.reset();
    request.querySelector(".status").textContent = "";
    request.elements.message.value = "I am interested in " + current.title + ".";
    if (wa && dialog.dataset.wa) {
      wa.href = dialog.dataset.wa + "?text=" + encodeURIComponent("Hello Jelaan IT, I am interested in " + current.title + ".");
    }
    showDetails();
    dialog.showModal();
    track("service_view", "", id);
  }

  document.querySelectorAll(".card.service").forEach(function (card) {
    card.addEventListener("click", function () { openService(card); });
    card.addEventListener("keydown", function (e) {
      if (e.key === "Enter" || e.key === " ") { e.preventDefault(); openService(card); }
    });
  });

  document.getElementById("getService").addEventListener("click", function () {
    details.hidden = true;
    request.hidden = false;
    track("service_request", "", current.id);
    request.elements.full_name.focus();
  });
  document.getElementById("backToDetails").addEventListener("click", showDetails);
  dialog.addEventListener("click", function (e) {
    if (e.target === dialog || e.target.hasAttribute("data-close")) dialog.close();
  });

  request.addEventListener("submit", function (event) {
    event.preventDefault();
    submitForm(request, { service: current.id }, function () { track("click", "service_form_sent", current.id); });
  });
})();
