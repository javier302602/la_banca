/* M03 — Feed «Ahora» (CU-08) y detalle de publicación (CU-09). */
"use strict";

(() => {
  const { api, alerta, limpiar, el, restante, refrescarRestantes, TIPOS, t, icono, etiquetaTipo, autor, barraReacciones,
          hace, vencimiento, plural } = Banca;
  const pagina = document.body.dataset.pagina;
  const mensajes = document.getElementById("mensajes");

  /* ---- Detalle de una publicación (CU-09). Lo usan la página /publicaciones/{id} y el panel lateral de Ahora
   * desde 1024 px, con la misma plantilla parcial (parciales/detalle_publicacion.html; ADR-022, decisión 2).
   * Cada llamada repinta todo el detalle. ---------------------------------------------------------------------- */
  const avisoDetalle = () => document.getElementById("mensajes-detalle");

  function mostrarGaleria(p) {  // imagen grande y miniaturas; la miniatura activa lleva aria-current
    const galeria = document.getElementById("galeria");
    const miniaturas = document.getElementById("galeria-miniaturas");
    miniaturas.replaceChildren();
    galeria.hidden = !(p.imagenes && p.imagenes.length);
    if (galeria.hidden) return;
    const total = p.imagenes.length;
    const grande = document.getElementById("galeria-imagen");
    const ver = (i) => {
      grande.src = p.imagenes[i];
      grande.alt = t("galeria.alt", { n: i + 1, total, titulo: p.titulo });
      miniaturas.querySelectorAll("button").forEach((b, j) => b.setAttribute("aria-current", String(i === j)));
    };
    if (total > 1) {
      miniaturas.replaceChildren(...p.imagenes.map((url, i) => el("button", {
        type: "button", "aria-label": t("galeria.miniatura", { n: i + 1, total }), onclick: () => ver(i) },
        el("img", { src: url, alt: "", loading: "lazy" }))));
    }
    ver(0);
  }

  function botonCerrar(p, enlaceId) {  // ADR-019 #15: también se cierra desde el detalle, con confirmación por título
    const cerrar = el("button", { type: "button", class: "btn btn-outline-danger", id: "cerrar-publicacion" },
      icono("bi-x-circle"), ` ${t("publicaciones.cerrar")}`);
    cerrar.addEventListener("click", async () => {
      if (!await Banca.confirmarCierre(p.titulo)) { cerrar.focus(); return; }
      try {
        await api(`/api/publicaciones/${enlaceId}/cerrar`, { metodo: "POST" });
        alerta(avisoDetalle(), t("publicaciones.cerrada_ir_mias", { titulo: p.titulo }), "success");
        setTimeout(() => { location.href = "/publicaciones/mias"; }, 1200);  // wireflow: GUI-02 → GUI-07
      } catch (error) { if (error.status !== 401) alerta(avisoDetalle(), error.message); }
    });
    return cerrar;
  }

  async function mostrarDetalle(id) {
    const tarjeta = document.getElementById("detalle");
    const enlaceId = encodeURIComponent(id);
    limpiar(avisoDetalle());
    try {
      const p = await api(`/api/publicaciones/${enlaceId}`);
      const tipo = document.getElementById("tipo");
      tipo.replaceChildren(...etiquetaTipo(p.tipo));
      tipo.className = `badge etiqueta-tipo tipo-${p.tipo}`;  // Gestalt: mismo color que en el feed (similitud)
      document.getElementById("titulo").textContent = p.titulo;
      document.getElementById("descripcion").textContent = p.descripcion;
      mostrarGaleria(p);
      const video = document.getElementById("video");
      video.hidden = !p.video;
      if (p.video) {
        video.src = p.video;
        video.setAttribute("aria-label", t("galeria.video_de", { titulo: p.titulo }));
      } else video.removeAttribute("src");
      document.getElementById("reacciones").replaceChildren(barraReacciones(p.id, p.reacciones));
      document.getElementById("autor").replaceChildren(autor(p.nickname_autor, p.apariencia_autor));  // enlace al perfil
      const r = document.getElementById("restante");
      r.dataset.expira = p.fecha_expiracion;
      r.textContent = restante(p.fecha_expiracion);
      const publicado = document.getElementById("publicado");  // S22: datos canónicos → Intl, en America/Lima
      publicado.dateTime = p.fecha_creacion;
      publicado.textContent = hace(p.fecha_creacion);
      const vence = document.getElementById("vence");
      vence.dateTime = p.fecha_expiracion;
      vence.textContent = vencimiento(p.fecha_expiracion);
      document.getElementById("propia").classList.toggle("d-none", !p.es_propia);
      document.getElementById("en-revision").classList.toggle("d-none", p.estado !== "EN_REVISION");  // v2.4
      document.getElementById("editado").classList.toggle("d-none", !p.editado);
      const acciones = document.getElementById("acciones");
      acciones.replaceChildren();
      if (p.puede_responder) acciones.append(el("a", { class: "btn btn-primary", href: `/publicaciones/${enlaceId}/responder` }, icono("bi-reply"), ` ${t("feed.responder")}`));
      if (p.chat_existente_id) acciones.append(el("a", { class: "btn btn-primary", href: `/chats/${encodeURIComponent(p.chat_existente_id)}` }, icono("bi-chat-text"), ` ${t("feed.abrir_chat")}`));
      if (p.puede_reportar) acciones.append(el("a", { class: "btn btn-outline-danger", href: `/publicaciones/${enlaceId}/reportar` }, icono("bi-flag"), ` ${t("feed.reportar")}`));
      if (p.es_propia) acciones.append(botonCerrar(p, enlaceId));
      tarjeta.classList.remove("d-none");
    } catch (error) {
      tarjeta.classList.add("d-none");
      if (error.status !== 401) alerta(avisoDetalle(), error.message, error.status === 410 ? "secondary" : "danger");  // RF-FED-10
    }
  }

  if (pagina === "feed") {
    const lista = document.getElementById("lista");
    const vacio = document.getElementById("vacio");
    const centinela = document.getElementById("centinela");
    const filtro = document.getElementById("filtro-tipo");
    const quitarFiltro = document.getElementById("quitar-filtro");
    const busqueda = document.getElementById("busqueda");  // v2.4 (PA-34): ?q= en título y descripción
    const panel = document.getElementById("panel-detalle");
    const conPanel = () => window.matchMedia("(min-width: 1024px)").matches;  // ADR-020: maestro–detalle desde 1024 px
    let siguiente = null, bloquesCargados = 0, cargando = false, seleccionada = null;

    /* Tarjeta: medio (imagen o video) → tipo y caducidad → título y extracto → autor → reacciones.
     * El enlace al detalle va en el medio y en el título; las reacciones quedan fuera del enlace. */
    const medio = (p, href) => {
      if (p.miniatura) {
        return el("a", { class: "medio-publicacion", href, tabindex: "-1", "aria-hidden": "true" },
          el("img", { src: p.miniatura, loading: "lazy", alt: "" }),
          p.video ? el("span", { class: "marca-video" }, icono("bi-play-fill")) : null);
      }
      if (p.video) {
        return el("div", { class: "medio-publicacion" },
          el("video", { src: p.video, controls: true, preload: "metadata", playsinline: true,
                        "aria-label": t("galeria.video_de", { titulo: p.titulo }) }));
      }
      return null;
    };

    const tarjeta = (p) => {
      const href = `/publicaciones/${encodeURIComponent(p.id)}`;
      const nodo = el("article", { class: `card h-100 tarjeta-publicacion tipo-${p.tipo}`, "data-id": p.id },
        medio(p, href),
        el("div", { class: "card-body" },
          el("div", { class: "d-flex flex-wrap align-items-center gap-2" },
            el("span", { class: "badge etiqueta-tipo" }, ...etiquetaTipo(p.tipo)),
            p.es_propia ? el("span", { class: "badge etiqueta-propia", text: t("feed.tu_publicacion") }) : null,
            p.editado ? el("span", { class: "badge text-bg-light border", text: t("feed.editado") }) : null,
            el("span", { class: "chip-expira ms-auto" }, icono("bi-clock"), ` ${t("feed.expira_en")} `,
              el("span", { "data-expira": p.fecha_expiracion, text: restante(p.fecha_expiracion) }))),
          el("h2", { class: "h6 card-title" }, el("a", { href, class: "enlace-titulo", text: p.titulo })),
          p.extracto ? el("p", { class: "extracto text-body-secondary", text: p.extracto }) : null,
          el("p", { class: "small text-body-secondary d-flex align-items-center flex-wrap gap-2" },
            autor(p.nickname_autor, p.apariencia_autor, { enlace: false }),
            p.num_imagenes ? el("span", {}, icono("bi-images"),
              ` ${plural("galeria.imagenes", p.num_imagenes)}`) : null,
            p.video ? el("span", {}, icono("bi-camera-video"), ` ${t("galeria.con_video")}`) : null)),
        el("div", { class: "card-footer" }, barraReacciones(p.id, p.reacciones)));
      if (p.id === seleccionada) nodo.setAttribute("aria-current", "true");
      return nodo;
    };

    const url = (cursor) => {
      const q = new URLSearchParams();
      if (filtro.value) q.set("tipo", filtro.value);  // RF-FED-17: el filtro se mantiene al actualizar
      if (busqueda.value.trim()) q.set("q", busqueda.value.trim());
      if (cursor) q.set("cursor", cursor);
      return `/api/feed?${q}`;
    };

    /* Resumen (S20): avisos visibles en la bandeja («20+» si hay más por cargar) y cupo propio. */
    function pintarResumen() {
      const visibles = lista.querySelectorAll(".tarjeta-publicacion").length;
      document.getElementById("dato-visibles").textContent = siguiente ? `${visibles}+` : String(visibles);
    }
    api("/api/publicaciones/cupo").then((c) => {
      document.getElementById("dato-cupo").textContent = t("feed.cupo_valor", { activas: c.activas, maximo: c.maximo });
    }).catch(() => {});

    /* Desde 1024 px, elegir una tarjeta muestra su detalle en el panel (sin salir de Ahora) y la marca como
     * seleccionada con aria-current (no solo con color). Por debajo, el enlace abre /publicaciones/{id}
     * (Opción B del ADR-020; ADR-022). */
    function seleccionar(id) {
      seleccionada = id;
      lista.querySelectorAll(".tarjeta-publicacion").forEach((n) => {
        if (n.dataset.id === id) n.setAttribute("aria-current", "true"); else n.removeAttribute("aria-current");
      });
      document.getElementById("panel-vacio").hidden = true;
      return mostrarDetalle(id);
    }
    lista.addEventListener("click", (evento) => {
      const enlace = evento.target.closest("a[href^='/publicaciones/']");
      const nodo = enlace && enlace.closest(".tarjeta-publicacion");
      if (!nodo || !conPanel()) return;
      evento.preventDefault();
      seleccionar(nodo.dataset.id).then(() => document.getElementById("titulo").focus({ preventScroll: true }));
    });
    document.getElementById("titulo").tabIndex = -1;  // destino del foco al elegir una tarjeta

    async function cargarDesdeCero({ automatica = false } = {}) {  // RF-FED-08 / RF-FED-11
      if (cargando) return;
      cargando = true;
      const bloques = Math.max(1, bloquesCargados);
      try {
        let items = [], cursor = null, ultima = null;
        for (let i = 0; i < bloques; i++) {
          ultima = await api(url(cursor), { automatica });
          items = items.concat(ultima.items);
          cursor = ultima.siguiente_cursor;
          if (!cursor) break;
        }
        siguiente = cursor;
        bloquesCargados = Math.ceil(items.length / ultima.tamano_bloque) || 1;
        lista.replaceChildren(...items.map(tarjeta));
        pintarResumen();
        if (conPanel() && items.length && !items.some((p) => p.id === seleccionada)) seleccionar(items[0].id);
        // RF-FED-06/15: el texto sale del catálogo del idioma; el servidor solo indica si la bandeja está vacía
        document.getElementById("vacio-texto").textContent = ultima.mensaje_vacio
          ? t(busqueda.value.trim() ? "feed.vacio_busqueda" : filtro.value ? "feed.vacio_tipo" : "feed.vacio") : "";
        vacio.classList.toggle("d-none", !ultima.mensaje_vacio);
        centinela.textContent = siguiente ? t("feed.cargando_mas") : "";
        limpiar(mensajes);
      } catch (error) { if (error.status !== 401) alerta(mensajes, error.message); }
      finally { cargando = false; }
    }

    async function cargarSiguiente() {  // RF-FED-19
      if (cargando || !siguiente) return;
      cargando = true;
      try {
        const r = await api(url(siguiente));
        lista.append(...r.items.map(tarjeta));
        siguiente = r.siguiente_cursor;
        bloquesCargados += 1;
        pintarResumen();
        centinela.textContent = siguiente ? t("feed.cargando_mas") : "";
      } catch (error) { if (error.status !== 401) alerta(mensajes, error.message); }
      finally { cargando = false; }
    }

    // Tipo y búsqueda viven también en la URL (?tipo=ACTIVIDAD&q=calculo): se mantienen al recargar (S19, P-02)
    const enUrl = new URLSearchParams(location.search);
    const tipoUrl = enUrl.get("tipo");
    if (tipoUrl && [...filtro.options].some((o) => o.value === tipoUrl)) filtro.value = tipoUrl;
    busqueda.value = (enUrl.get("q") || "").slice(0, 60);
    function aplicarFiltros() {
      const q = new URLSearchParams();
      if (filtro.value) q.set("tipo", filtro.value);
      if (busqueda.value.trim()) q.set("q", busqueda.value.trim());
      quitarFiltro.classList.toggle("d-none", !q.toString());
      history.replaceState(null, "", q.toString() ? `?${q}` : location.pathname);
      bloquesCargados = 0;
      cargarDesdeCero();
    }
    quitarFiltro.classList.toggle("d-none", !filtro.value && !busqueda.value);
    filtro.addEventListener("change", aplicarFiltros);
    document.getElementById("form-busqueda").addEventListener("submit", (evento) => {
      evento.preventDefault();
      aplicarFiltros();
    });
    busqueda.addEventListener("search", aplicarFiltros);  // la «x» del campo de búsqueda limpia y recarga
    quitarFiltro.addEventListener("click", () => {  // RF-FED-16
      filtro.value = "";
      busqueda.value = "";
      aplicarFiltros();
    });
    document.getElementById("actualizar").addEventListener("click", () => cargarDesdeCero());

    new IntersectionObserver((entradas) => {
      if (entradas.some((e) => e.isIntersecting)) cargarSiguiente();
    }, { rootMargin: "200px" }).observe(centinela);

    cargarDesdeCero();
    setInterval(() => { if (document.visibilityState === "visible") cargarDesdeCero({ automatica: true }); }, 60000);
    setInterval(() => { refrescarRestantes(lista); refrescarRestantes(panel); }, 30000);
  }

  if (pagina === "detalle") {
    mostrarDetalle(document.getElementById("publicacion").dataset.id);
    setInterval(() => refrescarRestantes(document.getElementById("detalle")), 30000);
  }
})();
