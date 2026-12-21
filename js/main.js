/* Dentessa site behaviour: mobile menu + click-to-load map. Vanilla JS, no libraries. */
(function () {
  "use strict";

  // Mobile navigation toggle
  var toggle = document.querySelector(".nav-toggle");
  var nav = document.getElementById("site-nav");
  if (toggle && nav) {
    toggle.addEventListener("click", function () {
      var open = nav.classList.toggle("is-open");
      toggle.setAttribute("aria-expanded", String(open));
    });
    // Close the menu with Escape and return focus to the button
    document.addEventListener("keydown", function (e) {
      if (e.key === "Escape" && nav.classList.contains("is-open")) {
        nav.classList.remove("is-open");
        toggle.setAttribute("aria-expanded", "false");
        toggle.focus();
      }
    });
  }

  // Map facade: Google Maps (and its cookies) only load after the visitor asks for it
  var mapButton = document.querySelector("[data-map-src]");
  if (mapButton) {
    mapButton.addEventListener("click", function () {
      var box = mapButton.closest(".map");
      var frame = document.createElement("iframe");
      frame.src = mapButton.getAttribute("data-map-src");
      frame.title = "Dentessa Dental Klinik konumu, Google Haritalar";
      frame.loading = "lazy";
      frame.referrerPolicy = "no-referrer-when-downgrade";
      box.appendChild(frame);
      mapButton.remove();
    });
  }
})();
