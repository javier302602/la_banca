/* M05 — Reportar una publicación (CU-13) o un chat (CU-14). */
"use strict";

(() => {
  const { api, alerta, el, limpiar, contador, ocupado, mostrarErrores, limpiarErrores, t } = Banca;
  const formulario = document.getElementById("form-reporte");
  if (!formulario) return;
  const mensajes = document.getElementById("mensajes");
  const destino = document.getElementById("destino").dataset;
  const enviar = document.getElementById("enviar");
  contador(document.getElementById("observacion"), document.getElementById("contador-observacion"), 300);
  const esChat = destino.objeto === "chat";
  const volverTexto = t(esChat ? "reportes.volver_chat" : "reportes.volver_publicacion");

  // Tarjeta de contexto (ADR-019 #19): qué se reporta y de quién, para reconocer sin recordar
  (async () => {
    try {
      // /publicaciones/{id} → /api/publicaciones/{id}; el chat se consulta sin marcarlo como leído
      const datos = await api(destino.volver.replace(/^\//, "/api/") + (esChat ? "?solo_lectura=true" : ""));
      const titulo = esChat ? datos.titulo_publicacion : datos.titulo;
      const quien = esChat ? datos.nickname_contraparte : datos.nickname_autor;
      const tipo = esChat ? datos.tipo_publicacion : datos.tipo;
      document.getElementById("contexto-reporte-de").textContent = `${t(esChat ? "reportes.de_chat" : "reportes.de_publicacion")} @${quien}`;
      const etiqueta = document.getElementById("contexto-reporte-tipo");
      etiqueta.replaceChildren(...Banca.etiquetaTipo(tipo));
      etiqueta.classList.add(`tipo-${tipo}`);
      document.getElementById("contexto-reporte-titulo").textContent = titulo;
      document.getElementById("contexto-reporte").classList.remove("d-none");
    } catch (e) { /* sin contexto, el formulario sigue disponible */ }
  })();

  // RF-REP-03: sin motivo seleccionado no se permite enviar
  formulario.addEventListener("change", () => {
    enviar.disabled = !formulario.querySelector("input[name=codigo_motivo]:checked");
  });

  formulario.addEventListener("submit", async (evento) => {
    evento.preventDefault();
    const motivo = formulario.querySelector("input[name=codigo_motivo]:checked");
    if (!motivo) return;
    ocupado(enviar, true);
    limpiarErrores(formulario);
    try {
      const r = await api(destino.url, { metodo: "POST", cuerpo: {
        codigo_motivo: motivo.value, observacion: document.getElementById("observacion").value || null } });
      formulario.classList.add("d-none");
      // «Reporte registrado. Gracias por avisar» y regreso explícito al origen (detalle o chat)
      alerta(mensajes, r.mensaje, "success", " ", el("a", { class: "alert-link enlace-retorno", href: destino.volver, id: "volver-origen", text: volverTexto }));
      document.getElementById("volver-origen").focus();
    } catch (error) {
      if (error.status !== 401) {
        if (mostrarErrores(formulario, error)) limpiar(mensajes); else alerta(mensajes, error.message);
      }
      ocupado(enviar, false);
    }
  });
})();
