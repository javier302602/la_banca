/* M02 — Publicaciones: crear (CU-05), ver mis activas (CU-06) y cerrar (CU-07). */
"use strict";

(() => {
  const { api, alerta, el, limpiar, contador, ocupado, restante, refrescarRestantes, mostrarErrores, limpiarErrores,
          errorEnCampo, TIPOS, t, icono, etiquetaTipo, comprimirImagen, vencimiento } = Banca;
  const pagina = document.body.dataset.pagina;
  const mensajes = document.getElementById("mensajes");

  if (pagina === "crear-publicacion") {
    const formulario = document.getElementById("form-publicacion");
    const cupo = document.getElementById("cupo");
    contador(document.getElementById("titulo"), document.getElementById("contador-titulo"), 80);
    contador(document.getElementById("descripcion"), document.getElementById("contador-descripcion"), 500);

    const avisoCupo = document.getElementById("aviso-cupo");
    const cargarCupo = async () => {  // RF-PUB-13
      try {
        const c = await api("/api/publicaciones/cupo");
        cupo.textContent = t("publicaciones.cupo", c);
        // Nielsen H5 (prevenir errores): sin cupo, se avisa antes de escribir y no se permite enviar
        const lleno = c.activas >= c.maximo;
        avisoCupo.replaceChildren(...(lleno ? [
          el("span", { text: `${t("publicaciones.cupo_lleno", c)} ` }),
          el("a", { class: "alert-link", href: "/publicaciones/mias", text: t("publicaciones.ir_a_mias") })] : []));
        avisoCupo.classList.toggle("d-none", !lleno);
        formulario.querySelector("[type=submit]").disabled = lleno;
      } catch (e) { /* informativo */ }
    };
    cargarCupo();

    /* Imágenes (SRS v2.0): hasta 3; se ven antes de publicar y cada una se puede quitar. El <input> real se
     * vacía y la lista elegida vive en `elegidas`, así quitar una no obliga a elegir todas de nuevo. */
    const MAX_IMAGENES = 3;
    const entrada = document.getElementById("imagenes");
    const vista = document.getElementById("vista-previa");
    const nombre = document.getElementById("nombre-imagenes");
    let elegidas = [];
    const urls = new Map();
    const pintarVista = () => {
      urls.forEach((url, archivo) => { if (!elegidas.includes(archivo)) { URL.revokeObjectURL(url); urls.delete(archivo); } });
      vista.replaceChildren(...elegidas.map((archivo) => {
        if (!urls.has(archivo)) urls.set(archivo, URL.createObjectURL(archivo));
        return el("li", {}, el("img", { src: urls.get(archivo), alt: archivo.name }),
          el("button", { type: "button", class: "btn btn-danger btn-sm", "aria-label": t("publicaciones.quitar_imagen", { nombre: archivo.name }),
                         onclick: () => { elegidas = elegidas.filter((a) => a !== archivo); pintarVista(); entrada.focus(); } },
             icono("bi-x")));
      }));
      nombre.textContent = elegidas.length ? t("publicaciones.imagenes_elegidas", { n: elegidas.length }) : t("publicaciones.ninguna_imagen");
    };
    entrada.addEventListener("change", (evento) => {
      evento.stopImmediatePropagation();  // el nombre lo pinta pintarVista, no el selector genérico
      limpiarErrores(formulario);
      const nuevas = Array.from(entrada.files);
      if (elegidas.length + nuevas.length > MAX_IMAGENES) {
        errorEnCampo(formulario, "imagenes", t("publicaciones.demasiadas_imagenes"));
      }
      elegidas = elegidas.concat(nuevas).slice(0, MAX_IMAGENES);
      entrada.value = "";
      pintarVista();
    }, true);

    /* ---- Envío (ADR-018): validar → Enviando → Éxito | Inválido | Fallo | Límite alcanzado -------------------
     * En todos los casos se conservan los datos escritos (RNF-USA-06). */
    const boton = document.getElementById("boton-publicar");
    const estado = document.getElementById("estado-envio");
    const avisoEnvio = document.getElementById("aviso-envio");
    const titulo = document.getElementById("titulo");
    const descripcion = document.getElementById("descripcion");
    const entradaVideo = document.getElementById("video");
    const tipoElegido = () => formulario.querySelector("input[name=tipo]:checked");
    let enviando = false, terminado = false;

    /* v2.4: vista previa del video antes de publicar (sin subirlo) y botón para quitarlo. */
    const vistaVideo = document.getElementById("vista-video");
    let urlVideo = null;
    entradaVideo.addEventListener("change", () => {
      if (urlVideo) URL.revokeObjectURL(urlVideo);
      const archivo = entradaVideo.files[0];
      urlVideo = archivo ? URL.createObjectURL(archivo) : null;
      vistaVideo.hidden = !archivo;
      vistaVideo.replaceChildren(...(archivo ? [
        el("video", { src: urlVideo, controls: "", muted: "", playsinline: "", preload: "metadata",
                      "aria-label": t("publicaciones.vista_video", { nombre: archivo.name }) }),
        el("button", { type: "button", class: "btn btn-outline-danger btn-sm", id: "quitar-video",
                       onclick: () => { entradaVideo.value = ""; entradaVideo.dispatchEvent(new Event("change", { bubbles: true })); entradaVideo.focus(); } },
           icono("bi-x"), " ", t("publicaciones.quitar_video")),
      ] : []));
    });

    function validar() {  // mensajes exactos de 03_mensajes_y_prevencion.csv
      const errores = [];
      if (!tipoElegido()) errores.push(["tipo", t("publicaciones.selecciona_tipo")]);
      const largo = (campo) => campo.value.trim().replace(/\s+/g, " ").length;
      if (largo(titulo) < 1 || largo(titulo) > 80) errores.push(["titulo", t("publicaciones.titulo_invalido")]);
      if (largo(descripcion) < 1 || largo(descripcion) > 500) errores.push(["descripcion", t("publicaciones.descripcion_invalida")]);
      return errores;
    }

    function mostrarAvisoEnvio(...partes) {
      avisoEnvio.replaceChildren(...partes);
      avisoEnvio.classList.toggle("d-none", partes.length === 0);
    }

    async function enviar() {
      if (enviando) return;  // el botón ignora nuevas activaciones mientras se envía
      limpiarErrores(formulario);
      mostrarAvisoEnvio();
      const errores = validar();
      if (errores.length) {  // error junto a cada campo y foco en el primero; lo demás se conserva
        errores.map(([campo, mensaje]) => errorEnCampo(formulario, campo, mensaje))[0].focus();
        return;
      }
      enviando = true;
      ocupado(boton, true);
      estado.textContent = t("publicaciones.publicando");
      try {
        const campos = { tipo: tipoElegido().value, titulo: titulo.value, descripcion: descripcion.value };
        let p;
        const video = entradaVideo.files[0];
        if (elegidas.length || video) {  // multipart; cada imagen se comprime en el navegador si supera 4 MB
          const datos = new FormData();
          Object.entries(campos).forEach(([clave, valor]) => datos.append(clave, valor));
          for (const archivo of elegidas) datos.append("imagenes", await comprimirImagen(archivo));
          if (video) datos.append("video", video);
          p = await api("/api/publicaciones", { metodo: "POST", formulario: datos });
        } else {
          p = await api("/api/publicaciones", { metodo: "POST", cuerpo: campos });
        }
        mostrarConfirmacion(p);
      } catch (error) {
        estado.textContent = "";
        if (error.codigo === "limite_publicaciones") {  // se llenó el cupo (p. ej. desde otra pestaña)
          mostrarAvisoEnvio(el("span", { text: `${error.message} ` }),
            el("a", { class: "alert-link", href: "/publicaciones/mias", text: t("publicaciones.ir_a_mias") }));
        } else if (error.status === 0 || error.status >= 500) {  // fallo técnico o de red
          mostrarAvisoEnvio(el("p", { class: "mb-2", text: t("publicaciones.fallo") }),
            el("button", { type: "button", class: "btn btn-outline-danger btn-sm", id: "reintentar",
                           text: t("publicaciones.reintentar"), onclick: enviar }));
        } else if (!mostrarErrores(formulario, error)) {
          mostrarAvisoEnvio(el("span", { text: error.message }));
        }
        cargarCupo();
      } finally {
        enviando = false;
        if (!terminado) ocupado(boton, false);
      }
    }

    function mostrarConfirmacion(p) {
      terminado = true;
      formulario.hidden = true;
      avisoCupo.classList.add("d-none");
      document.getElementById("codigo-publicacion").textContent = p.codigo;
      document.getElementById("ver-publicacion").href = `/publicaciones/${encodeURIComponent(p.id)}`;  // S22, H-11
      document.getElementById("aviso-revision").hidden = p.estado !== "EN_REVISION";  // v2.4 (ADR-024)
      const datos = document.getElementById("aviso-datos");
      datos.hidden = !(p.avisos && p.avisos.length);
      if (!datos.hidden) datos.textContent = t("publicaciones.datos_sensibles", { datos: p.avisos.join(", ") });
      const confirmacion = document.getElementById("confirmacion");
      confirmacion.hidden = false;
      document.getElementById("titulo-confirmacion").focus();
      cargarCupo();
    }

    formulario.addEventListener("submit", (evento) => { evento.preventDefault(); enviar(); });

    /* ---- Cancelar o salir con un borrador: se advierte antes de descartarlo (ADR-019, flujo F-01) ---------- */
    const conBorrador = () => !terminado && Boolean(tipoElegido() || titulo.value.trim() || descripcion.value.trim()
                                                    || elegidas.length || entradaVideo.files.length);
    Banca.protegerBorrador(conBorrador, [document.getElementById("cancelar")]);
  }

  if (pagina === "mis-publicaciones") {
    const lista = document.getElementById("lista");
    const vacio = document.getElementById("vacio");

    const fila = (p) => el("li", { class: "list-group-item d-flex flex-wrap justify-content-between align-items-center gap-2" },
      el("div", {},
        el("span", { class: `badge etiqueta-tipo tipo-${p.tipo} me-2` }, ...etiquetaTipo(p.tipo)),
        el("a", { href: `/publicaciones/${encodeURIComponent(p.id)}`, text: p.titulo }),
        p.estado === "EN_REVISION" ? el("span", { class: "badge text-bg-warning ms-2", text: t("feed.en_revision") }) : null,
        p.editado ? el("span", { class: "badge text-bg-light border ms-2", text: t("feed.editado") }) : null,
        el("div", { class: "small text-body-secondary" }, t("publicaciones.tiempo_restante"),
          el("span", { "data-expira": p.fecha_expiracion, text: restante(p.fecha_expiracion) }), t("separador"),
          el("time", { datetime: p.fecha_expiracion, text: t("publicaciones.vence", { fecha: vencimiento(p.fecha_expiracion) }) }))),
      el("div", { class: "d-flex gap-2" },
        p.editable ? el("button", { class: "btn btn-outline-primary btn-sm", type: "button",
                                    onclick: (e) => editar(p, e.currentTarget.closest("li")) },
          icono("bi-pencil"), ` ${t("publicaciones.editar")}`) : null,
        el("button", { class: "btn btn-outline-danger btn-sm", type: "button", onclick: (e) => cerrar(p, e.currentTarget) },
          icono("bi-x-circle"), ` ${t("publicaciones.cerrar")}`)));

    /* ---- v2.4, CU-29: edición breve (título y descripción), vuelve a pasar por el filtro --------------------- */
    function editar(p, item) {
      const id = (c) => `editar-${c}-${p.id}`;
      const campo = (c, etiqueta, control) => el("div", { class: "mb-2" },
        el("label", { class: "form-label", for: id(c), text: etiqueta }), control);
      const titulo = el("input", { class: "form-control", id: id("titulo"), maxlength: "80", required: "" });
      const descripcion = el("textarea", { class: "form-control", id: id("descripcion"), rows: "3", maxlength: "500", required: "" });
      titulo.value = p.titulo;
      descripcion.value = p.descripcion;
      const avisos = el("div", { "aria-live": "polite" });
      const guardar = el("button", { class: "btn btn-primary btn-sm", type: "submit" }, t("publicaciones.guardar"));
      const formulario = el("form", { class: "w-100 mt-2", novalidate: "" }, avisos,
        campo("titulo", t("publicaciones.campo_titulo"), titulo),
        campo("descripcion", t("publicaciones.campo_descripcion"), descripcion),
        el("div", { class: "d-flex gap-2" }, guardar,
          el("button", { class: "btn btn-outline-secondary btn-sm", type: "button", onclick: () => cargar() }, t("publicaciones.cancelar_edicion"))));
      formulario.addEventListener("submit", async (evento) => {
        evento.preventDefault();
        ocupado(guardar, true);
        try {
          const r = await api(`/api/publicaciones/${encodeURIComponent(p.id)}`, { metodo: "PATCH",
            cuerpo: { titulo: titulo.value, descripcion: descripcion.value } });
          alerta(mensajes, t(r.estado === "EN_REVISION" ? "publicaciones.editada_revision" : "publicaciones.editada",
                             { titulo: r.titulo }), r.estado === "EN_REVISION" ? "warning" : "success");
          cargar();
        } catch (error) { ocupado(guardar, false); alerta(avisos, error.message); }
      });
      item.append(formulario);
      titulo.focus();
    }

    async function cargar() {
      try {
        const r = await api("/api/publicaciones/mias");
        lista.replaceChildren(...r.items.map(fila));
        vacio.classList.toggle("d-none", r.items.length > 0);
      } catch (error) { if (error.status !== 401) alerta(mensajes, error.message); }
    }

    async function cerrar(p, boton) {  // RF-PUB-08: confirmación que nombra el título (ADR-019 #16)
      if (!await Banca.confirmarCierre(p.titulo)) { boton.focus(); return; }
      ocupado(boton, true);
      try {
        await api(`/api/publicaciones/${encodeURIComponent(p.id)}/cerrar`, { metodo: "POST" });
        alerta(mensajes, t("publicaciones.cerrada", { titulo: p.titulo }), "success");
      } catch (error) { alerta(mensajes, error.message); }
      cargar();
    }

    cargar();
    setInterval(() => refrescarRestantes(lista), 30000);
  }
})();
