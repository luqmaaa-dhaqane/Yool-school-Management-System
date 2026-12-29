// Phone and tablet drop-down menu.
document.addEventListener("DOMContentLoaded", function () {
  var nav = document.getElementById("yool-side");
  var button = nav && nav.querySelector(".menu-btn");
  if (!button) return;
  function set(open) {
    nav.classList.toggle("open", open);
    button.setAttribute("aria-expanded", open ? "true" : "false");
  }
  button.addEventListener("click", function () { set(!nav.classList.contains("open")); });
  document.addEventListener("click", function (e) { if (!nav.contains(e.target)) set(false); });
  document.addEventListener("keydown", function (e) { if (e.key === "Escape") set(false); });
});
