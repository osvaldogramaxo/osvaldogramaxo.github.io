// Build the mailto link on click so the address never appears in the page source.
document.addEventListener("click", function (e) {
  var a = e.target.closest("a.email-link");
  if (!a) return;
  a.href = "mailto:" + a.dataset.u + "@" + a.dataset.d;
});
