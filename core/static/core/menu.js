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

// Give table cells their column name so phones can show each row as a card.
document.addEventListener("DOMContentLoaded", function () {
  document.querySelectorAll("#content table.tbl, #content #result_list").forEach(function (table) {
    if (!table.tHead || table.tHead.rows.length !== 1) return;
    var names = Array.prototype.map.call(table.tHead.rows[0].cells, function (c) { return c.innerText.trim(); });
    if (names.length > 9) return; // very wide sheets keep swiping sideways
    Array.prototype.forEach.call(table.tBodies, function (body) {
      Array.prototype.forEach.call(body.rows, function (row) {
        Array.prototype.forEach.call(row.cells, function (cell, i) {
          if (cell.colSpan === 1) cell.setAttribute("data-label", names[i] || "");
        });
      });
    });
    table.classList.add("stack");
  });
});
