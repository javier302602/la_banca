/* Modo claro/oscuro antes de pintar: la elección guardada o, si no hay, prefers-color-scheme.
   Archivo propio (no <script> en línea) para que la CSP solo permita scripts de 'self' (v2.4, ADR-024). */
(() => {
  let tema = null;
  try { tema = localStorage.getItem("banca.tema"); } catch (e) { /* sin almacenamiento */ }
  if (tema !== "claro" && tema !== "oscuro") {
    tema = window.matchMedia("(prefers-color-scheme: dark)").matches ? "oscuro" : "claro";
  }
  document.documentElement.setAttribute("data-bs-theme", tema === "oscuro" ? "dark" : "light");
})();
