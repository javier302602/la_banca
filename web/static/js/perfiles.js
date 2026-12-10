/* M07 — Perfiles (SRS v2.0): editar foto, avatar y biografía (CU-19) y ver un perfil (CU-20). */
"use strict";

(() => {
  const { api, alerta, el, icono, limpiar, ocupado, mostrarErrores, limpiarErrores, contador, comprimirImagen, pintarAvatar,
          formatoFecha, t } = Banca;
  const pagina = document.body.dataset.pagina;
  const TAMANO_MAX_FOTO = 2 * 1024 * 1024;

  /* ---- CU-19: /perfil ---------------------------------------------------------------------------------------- */
  function mostrarPerfil(r) {
    pintarAvatar(document.getElementById("vista-avatar"), r.apariencia);
    // La muestra de «Mis iniciales» usa siempre las iniciales, aunque haya foto o avatar
    pintarAvatar(document.getElementById("muestra-iniciales"),
                 { tipo: "iniciales", iniciales: r.apariencia.iniciales, color: r.apariencia.color });
    document.getElementById("quitar-foto").classList.toggle("d-none", !r.tiene_foto);
  }

  async function prepararEdicion() {
    const avisos = document.getElementById("mensajes-perfil");
    const avisosIdentidad = document.getElementById("mensajes-identidad");
    const formFoto = document.getElementById("form-foto");
    const formPerfil = document.getElementById("form-perfil");
    const formIdentidad = document.getElementById("form-identidad");
    const biografia = document.getElementById("biografia");
    const entradaFoto = document.getElementById("foto");
    contador(biografia, document.getElementById("contador-biografia"), 160);

    // v2.4: lo que la persona ya escribió no se pisa si la carga llega después (p. ej. con la red lenta)
    const editados = new Set();
    let rellenando = false;  // los eventos que dispara la propia carga no cuentan como edición
    [biografia, document.getElementById("nombre"), document.getElementById("carrera")].forEach((campo) => {
      ["input", "change"].forEach((tipo) => campo.addEventListener(tipo, () => { if (!rellenando) editados.add(campo); }));
    });
    const poner = (campo, valor) => { if (!editados.has(campo)) campo.value = valor; };
    const cargar = async () => {
      const r = await api("/api/cuentas/me/perfil");
      poner(biografia, r.biografia);
      poner(document.getElementById("nombre"), r.nombre);
      poner(document.getElementById("carrera"), r.carrera);
      rellenando = true;
      biografia.dispatchEvent(new Event("input"));
      rellenando = false;
      const elegido = document.getElementById(r.avatar ? `avatar-${r.avatar}` : "avatar-ninguno");
      if (elegido) elegido.checked = true;
      mostrarPerfil(r);
    };
    try { await cargar(); } catch (e) { alerta(avisos, e.message); }
    document.addEventListener("banca:nickname", () => { cargar().catch(() => {}); });

    formIdentidad.addEventListener("submit", async (evento) => {  // Fase 4: nombre y carrera
      evento.preventDefault();
      const boton = formIdentidad.querySelector("[type=submit]");
      ocupado(boton, true);
      limpiarErrores(formIdentidad);
      limpiar(avisosIdentidad);
      try {
        await api("/api/cuentas/me/identidad", { metodo: "PATCH", cuerpo: {
          nombre: document.getElementById("nombre").value, carrera: document.getElementById("carrera").value } });
        alerta(avisosIdentidad, t("perfil.guardado"), "success");
      } catch (error) {
        if (!mostrarErrores(formIdentidad, error)) alerta(avisosIdentidad, error.message);
      } finally { ocupado(boton, false); }
    });

    formPerfil.addEventListener("submit", async (evento) => {
      evento.preventDefault();
      const boton = formPerfil.querySelector("[type=submit]");
      ocupado(boton, true);
      limpiarErrores(formPerfil);
      limpiar(avisos);
      try {
        const elegido = formPerfil.querySelector("input[name=avatar]:checked");
        const r = await api("/api/cuentas/me/perfil", { metodo: "PATCH", cuerpo: {
          biografia: biografia.value, avatar: elegido && elegido.value ? elegido.value : null } });
        mostrarPerfil(r);
        alerta(avisos, t("perfil.guardado"), "success");
      } catch (error) {
        if (!mostrarErrores(formPerfil, error)) alerta(avisos, error.message);
      } finally { ocupado(boton, false); }
    });

    formFoto.addEventListener("submit", async (evento) => {
      evento.preventDefault();
      const boton = formFoto.querySelector("[type=submit]");
      limpiarErrores(formFoto);
      limpiar(avisos);
      ocupado(boton, true);
      try {
        // Compresión en el navegador (como en el chat); el servidor vuelve a validar y recortar
        const archivo = await comprimirImagen(entradaFoto.files[0], TAMANO_MAX_FOTO);
        const datos = new FormData();
        if (archivo) datos.append("foto", archivo);
        const r = await api("/api/cuentas/me/foto", { metodo: "PUT", formulario: datos });
        formFoto.reset();
        mostrarPerfil(r);
        alerta(avisos, t("perfil.foto_subida"), "success");
      } catch (error) {
        if (!mostrarErrores(formFoto, error)) alerta(avisos, error.message);
      } finally { ocupado(boton, false); }
    });

    document.getElementById("quitar-foto").addEventListener("click", async (evento) => {
      const boton = evento.currentTarget;
      limpiar(avisos);
      ocupado(boton, true);
      try {
        mostrarPerfil(await api("/api/cuentas/me/foto", { metodo: "DELETE" }));
        alerta(avisos, t("perfil.foto_quitada"), "success");
        document.getElementById("foto").focus();  // el botón desaparece: el foco no se pierde
      } catch (error) { alerta(avisos, error.message); } finally { ocupado(boton, false); }
    });
  }

  /* ---- CU-20: /perfiles/{nickname} --------------------------------------------------------------------------- */
  async function mostrarPublico() {
    const tarjeta = document.getElementById("perfil");
    try {
      const p = await api(`/api/perfiles/${encodeURIComponent(tarjeta.dataset.nickname)}`);
      pintarAvatar(document.getElementById("perfil-avatar"), p.apariencia);
      document.getElementById("perfil-nickname").textContent = t("perfil.titulo", { nickname: p.nickname });
      document.getElementById("perfil-ingreso").textContent = t("perfil.ingreso", { fecha: formatoFecha(p.fecha_ingreso) });
      const bio = document.getElementById("perfil-biografia");
      bio.textContent = p.biografia || t("perfil.sin_biografia");
      bio.classList.toggle("text-body-secondary", !p.biografia);
      if (p.es_propio) {
        document.getElementById("perfil-propio-texto").textContent = t("perfil.es_propio");
        document.getElementById("perfil-propio").hidden = false;
      } else prepararBloqueo(p.nickname, p.bloqueado);
      document.title = t("perfil.ver", { nickname: p.nickname }) + " · " + document.title.split(" · ").pop();
      tarjeta.hidden = false;
    } catch (error) {
      alerta(document.getElementById("mensajes"), error.message, error.status === 404 ? "warning" : "danger");
    }
  }

  /* ---- v2.4, CU-30: bloquear o desbloquear ------------------------------------------------------------------- */
  function prepararBloqueo(nickname, bloqueado) {
    const boton = document.getElementById("boton-bloqueo");
    const avisos = document.getElementById("mensajes");
    const pintar = () => {
      boton.replaceChildren(icono(bloqueado ? "bi-unlock" : "bi-slash-circle"),
                            ` ${t(bloqueado ? "perfil.desbloquear" : "perfil.bloquear", { nickname })}`);
      boton.className = `btn btn-sm ${bloqueado ? "btn-outline-secondary" : "btn-outline-danger"}`;
    };
    boton.addEventListener("click", async () => {
      if (!bloqueado && !window.confirm(t("perfil.confirmar_bloqueo", { nickname }))) return;
      ocupado(boton, true);
      try {
        await api(`/api/bloqueos/${encodeURIComponent(nickname)}`, { metodo: bloqueado ? "DELETE" : "PUT" });
        bloqueado = !bloqueado;
        alerta(avisos, t(bloqueado ? "perfil.bloqueado" : "perfil.desbloqueado", { nickname }), "success");
        pintar();
      } catch (error) { alerta(avisos, error.message); } finally { ocupado(boton, false); boton.focus(); }
    });
    pintar();
    document.getElementById("perfil-bloqueo").hidden = false;
  }

  async function listarBloqueados() {
    const lista = document.getElementById("lista-bloqueados");
    const avisos = document.getElementById("mensajes-bloqueos");
    try {
      const r = await api("/api/bloqueos");
      lista.replaceChildren(...(r.items.length ? r.items.map((b) => el("li", { class: "list-group-item d-flex justify-content-between align-items-center gap-2" },
        el("span", { text: `@${b.nickname}` }),
        el("button", { class: "btn btn-outline-secondary btn-sm", type: "button", onclick: async (e) => {
          ocupado(e.currentTarget, true);
          try {
            await api(`/api/bloqueos/${encodeURIComponent(b.nickname)}`, { metodo: "DELETE" });
            alerta(avisos, t("perfil.desbloqueado", { nickname: b.nickname }), "success");
            listarBloqueados();
          } catch (error) { ocupado(e.currentTarget, false); alerta(avisos, error.message); }
        } }, t("perfil.desbloquear", { nickname: b.nickname })))) :
        [el("li", { class: "list-group-item text-body-secondary", text: t("perfil.sin_bloqueados") })]));
    } catch (error) { if (error.status !== 401) alerta(avisos, error.message); }
  }

  /* ---- v2.6 (CU-31): cambiar la contraseña ------------------------------------------------------------------ */
  function prepararContrasena() {
    const form = document.getElementById("form-contrasena");
    const avisos = document.getElementById("mensajes-seguridad");
    form.addEventListener("submit", async (evento) => {
      evento.preventDefault();
      const boton = form.querySelector("[type=submit]");
      ocupado(boton, true);
      limpiarErrores(form);
      limpiar(avisos);
      try {
        const r = await api("/api/cuentas/me/contrasena", { metodo: "PUT", cuerpo: {
          actual: form.actual.value, nueva: form.nueva.value, confirmacion: form.confirmacion.value } });
        form.reset();
        alerta(avisos, r.mensaje, "success");
      } catch (error) {
        if (!mostrarErrores(form, error)) alerta(avisos, error.message, error.status === 429 ? "warning" : "danger");
        form.actual.value = "";  // no se deja escrita la contraseña actual tras un error
      } finally { ocupado(boton, false); }
    });
  }

  /* ---- v2.6: menú de secciones (desde 1024 px se ve solo la elegida; en pantallas chicas, todas) ------------ */
  function prepararSecciones() {
    const layout = document.getElementById("perfil-layout");
    const enlaces = [...document.querySelectorAll(".enlace-seccion")];
    const ids = enlaces.map((a) => a.dataset.seccion);
    const elegir = (enfocar) => {
      const id = ids.includes(location.hash.slice(1)) ? location.hash.slice(1) : ids[0];
      document.querySelectorAll(".perfil-seccion").forEach((s) => s.classList.toggle("activa", s.id === id));
      enlaces.forEach((a) => { if (a.dataset.seccion === id) a.setAttribute("aria-current", "true"); else a.removeAttribute("aria-current"); });
      if (enfocar) document.querySelector(`#${id} h2`).focus({ preventScroll: true });
    };
    layout.classList.add("con-menu");
    document.querySelectorAll(".perfil-seccion h2").forEach((h) => h.setAttribute("tabindex", "-1"));
    elegir(false);
    window.addEventListener("hashchange", () => elegir(true));
  }

  document.addEventListener("DOMContentLoaded", () => {
    if (pagina === "perfil") { prepararSecciones(); prepararEdicion(); prepararContrasena(); listarBloqueados(); }
    if (pagina === "ver-perfil") mostrarPublico();
  });
})();
