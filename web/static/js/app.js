/* La Banca — utilidades comunes (Fetch API, tiempos, DOM seguro).
 * Todo texto de usuario se inserta con textContent: nunca se interpreta como HTML (RNF-SEG-05). */
"use strict";

const Banca = (() => {
  const CABECERA_AUTOMATICA = { "X-Actualizacion-Automatica": "1" };  // RF-AUT-25
  let desfase = 0;  // ms entre la hora del servidor y la del navegador (RF-FED-09: hora del sistema)

  /* i18n: los textos vienen del catálogo del idioma de la página, incrustado en <script id="i18n"> (claves «js.*»
   * de web/i18n/<idioma>.json). El idioma es el atributo lang de <html> (es-PE o en-US, S22); la zona horaria es
   * siempre America/Lima (RN-34). Fechas, duraciones, «hace…» y plurales se calculan con Intl desde el dato
   * canónico (instante ISO o número), nunca desde un texto ya formateado. */
  const raiz = typeof document !== "undefined" ? document.documentElement : null;
  const IDIOMA = (raiz && raiz.lang) || "es-PE";
  const ZONA_HORARIA = "America/Lima";
  let catalogo = null;

  function cargarCatalogo() {
    if (catalogo) return catalogo;
    const nodo = typeof document.getElementById === "function" ? document.getElementById("i18n") : null;
    catalogo = nodo ? JSON.parse(nodo.textContent) : {};
    return catalogo;
  }

  function t(clave, parametros = {}) {
    const texto = cargarCatalogo()[clave];
    if (texto === undefined) return clave;  // clave faltante: visible para detectarla en pruebas
    return texto.replace(/\{(\w+)\}/g, (todo, nombre) => (nombre in parametros ? String(parametros[nombre]) : todo));
  }

  const TIPOS = new Proxy({}, { get: (_, tipo) => t(`tipos.${String(tipo)}`) });

  // RF-CHT-11: HH:MM de 24 h en es-PE; en en-US, el formato propio del idioma (9:59 AM)
  const FORMATO_HORA = new Intl.DateTimeFormat(IDIOMA, { timeZone: ZONA_HORARIA, hour: "2-digit", minute: "2-digit",
                                                         ...(IDIOMA === "es-PE" ? { hourCycle: "h23" } : {}) });
  const FORMATO_FECHA = new Intl.DateTimeFormat(IDIOMA, { timeZone: ZONA_HORARIA, dateStyle: "long" });
  // S22 (H-04): fecha y hora de vencimiento, «1 dic. 2026, 9:59 a. m.» / «Dec 1, 2026, 9:59 AM»
  const FORMATO_VENCE = new Intl.DateTimeFormat(IDIOMA, { timeZone: ZONA_HORARIA, dateStyle: "medium", timeStyle: "short" });
  const RELATIVO = new Intl.RelativeTimeFormat(IDIOMA, { numeric: "auto" });
  const PLURAL = new Intl.PluralRules(IDIOMA);
  const UNIDAD = {
    hour: new Intl.NumberFormat(IDIOMA, { style: "unit", unit: "hour", unitDisplay: "short" }),
    minute: new Intl.NumberFormat(IDIOMA, { style: "unit", unit: "minute", unitDisplay: "short" }),
  };

  function formatoHora(fechaIso) { return FORMATO_HORA.format(new Date(fechaIso)); }  // RF-CHT-11: HH:MM en Lima

  function formatoFecha(fecha) {  // «AAAA-MM-DD» se interpreta como ese día en Lima, no en UTC
    const valor = /^\d{4}-\d{2}-\d{2}$/.test(fecha) ? `${fecha}T12:00:00-05:00` : fecha;
    const d = new Date(valor);
    return Number.isNaN(d.getTime()) ? String(fecha) : FORMATO_FECHA.format(d);
  }

  class ErrorApi extends Error {
    constructor(status, datos) {
      super((datos && datos.detail) || t("error_generico"));
      this.status = status;
      this.codigo = datos && datos.codigo;
      this.datos = datos || {};
    }
  }

  function sincronizar(ahoraServidor) {
    if (ahoraServidor) desfase = new Date(ahoraServidor).getTime() - Date.now();
  }

  function ahora() { return Date.now() + desfase; }

  async function api(url, { metodo = "GET", cuerpo, formulario, automatica = false } = {}) {
    const headers = { Accept: "application/json" };
    if (automatica) Object.assign(headers, CABECERA_AUTOMATICA);
    let body;
    if (formulario) body = formulario;
    else if (cuerpo !== undefined) { headers["Content-Type"] = "application/json"; body = JSON.stringify(cuerpo); }
    let respuesta;
    try {
      respuesta = await fetch(url, { method: metodo, headers, body, credentials: "same-origin" });
    } catch (e) {
      throw new ErrorApi(0, { detail: t("sin_conexion") });
    }
    let datos = null;
    if (respuesta.status !== 204) {
      try { datos = await respuesta.json(); } catch (e) { datos = null; }
    }
    if (respuesta.status === 401 && !url.startsWith("/api/sesiones")) {
      location.href = "/login" + (datos && datos.codigo === "sesion_expirada" ? "?motivo=inactividad" : "");
      throw new ErrorApi(401, datos);
    }
    if (!respuesta.ok) throw new ErrorApi(respuesta.status, datos);
    if (datos && datos.ahora) sincronizar(datos.ahora);
    return datos;
  }

  function duracion(minutos) {  // «23 h 59 min» (es-PE) / «23 hr 59 min» (en-US), con Intl.NumberFormat
    const h = Math.floor(minutos / 60), m = minutos % 60;
    if (h === 0) return UNIDAD.minute.format(m);
    return m === 0 ? UNIDAD.hour.format(h) : `${UNIDAD.hour.format(h)} ${UNIDAD.minute.format(m)}`;
  }

  function restante(fechaIso) {  // RNF-USA-01: «X h Y min», «X h», «Y min» o «menos de 1 min»
    const ms = new Date(fechaIso).getTime() - ahora();
    if (ms <= 0) return t("tiempo.expirada");
    const minutos = Math.floor(ms / 60000);
    return minutos < 1 ? t("tiempo.menos_de_un_minuto") : duracion(minutos);
  }

  function hace(fechaIso) {  // S22 (H-02): «hace 12 horas» / «12 hours ago», desde el instante de creación
    const minutos = Math.max(0, Math.floor((ahora() - new Date(fechaIso).getTime()) / 60000));
    if (minutos < 1) return RELATIVO.format(0, "second");                     // «ahora» / «now»
    if (minutos < 60) return RELATIVO.format(-minutos, "minute");
    if (minutos < 1440) return RELATIVO.format(-Math.round(minutos / 60), "hour");  // 715 min → «hace 12 horas»
    return RELATIVO.format(-Math.floor(minutos / 1440), "day");
  }

  function vencimiento(fechaIso) { return FORMATO_VENCE.format(new Date(fechaIso)); }

  /* S22 (H-10): plural con Intl.PluralRules. El catálogo tiene subclaves «one» y «other» (las categorías CLDR). */
  function plural(clave, n, parametros = {}) {
    const forma = `${clave}.${PLURAL.select(n)}`;
    return t(forma in cargarCatalogo() ? forma : `${clave}.other`, { n, ...parametros });
  }

  function el(etiqueta, atributos = {}, ...hijos) {
    const nodo = document.createElement(etiqueta);
    for (const [clave, valor] of Object.entries(atributos)) {
      if (valor === null || valor === undefined || valor === false) continue;
      if (clave === "class") nodo.className = valor;
      else if (clave === "text") nodo.textContent = valor;
      else if (clave.startsWith("on")) nodo.addEventListener(clave.slice(2), valor);
      else nodo.setAttribute(clave, valor === true ? "" : valor);
    }
    for (const hijo of hijos) if (hijo !== null && hijo !== undefined) nodo.append(hijo);
    return nodo;
  }

  function alerta(contenedor, mensaje, tipo = "danger", ...extras) {
    if (!contenedor) return;
    contenedor.replaceChildren(el("div", { class: `alert alert-${tipo}`, role: "alert" }, el("span", { text: mensaje }), ...extras));
  }

  function limpiar(contenedor) { if (contenedor) contenedor.replaceChildren(); }

  /* Iconos de Bootstrap Icons: siempre decorativos (aria-hidden); el texto visible da el nombre accesible. */
  function icono(nombre) { return el("i", { class: `bi ${nombre}`, "aria-hidden": "true" }); }

  function etiquetaTipo(tipo) { return [icono(t(`iconos_tipo.${tipo}`)), ` ${TIPOS[tipo]}`]; }

  /* Perfiles (SRS v2.0): foto, avatar elegido o iniciales sobre un color. Es decorativo (aria-hidden): el
   * nickname visible al lado ya nombra a la persona. */
  function avatar(apariencia, tamano = "") {
    const clases = `avatar${tamano ? ` avatar-${tamano}` : ""}`;
    if (apariencia && apariencia.url) {
      return el("span", { class: clases, "aria-hidden": "true" },
                el("img", { src: apariencia.url, alt: "", loading: "lazy", decoding: "async" }));
    }
    const color = apariencia ? apariencia.color : 1;
    // Las iniciales van en un atributo y se pintan con CSS: no ensucian el texto del nickname de al lado
    return el("span", { class: `${clases} avatar-color-${color}`, "aria-hidden": "true",
                        "data-iniciales": apariencia ? apariencia.iniciales : "?" });
  }

  function pintarAvatar(nodo, apariencia) {  // reemplaza un <span class="avatar …"> que ya está en la plantilla
    if (!nodo) return;
    const nuevo = avatar(apariencia);
    nodo.className = nodo.className.split(" ").filter((c) => c === "avatar" || /^avatar-(sm|md|lg)$/.test(c))
      .concat(nuevo.className.split(" ").filter((c) => c.startsWith("avatar-color-"))).join(" ");
    if (nuevo.dataset.iniciales) nodo.dataset.iniciales = nuevo.dataset.iniciales; else delete nodo.dataset.iniciales;
    nodo.replaceChildren(...nuevo.childNodes);
  }

  function urlPerfil(nickname) { return `/perfiles/${encodeURIComponent(nickname)}`; }

  /* Reacciones (CU-21): una por estudiante. Pulsar la propia la quita; pulsar otra la reemplaza. */
  const REACCIONES = { ME_GUSTA: "👍", ME_ENCANTA: "❤️", ME_DIVIERTE: "😂", ME_ASOMBRA: "😮", ME_ENTRISTECE: "😢" };

  function barraReacciones(publicacionId, inicial) {
    const barra = el("div", { class: "barra-reacciones", role: "group", "aria-label": t("reacciones.grupo") });
    const pintar = (r) => {
      barra.replaceChildren(...Object.entries(REACCIONES).map(([tipo, emoji]) => {
        const n = (r.conteos && r.conteos[tipo]) || 0;
        const mia = r.mia === tipo;
        return el("button", {
          type: "button", class: `reaccion${mia ? " activa" : ""}`, "aria-pressed": String(mia),
          "aria-label": t("reacciones.boton", { nombre: t(`reacciones.${tipo}`), n }),
          onclick: async () => {
            barra.querySelectorAll("button").forEach((b) => { b.disabled = true; });
            try {
              pintar(await api(`/api/publicaciones/${encodeURIComponent(publicacionId)}/reaccion`,
                               { metodo: "PUT", cuerpo: { tipo: mia ? null : tipo } }));
            } catch (error) {
              pintar(r);
              if (error.status !== 401) barra.title = error.message;
            }
          } },
          el("span", { "aria-hidden": "true", text: emoji }), n ? el("span", { class: "conteo", text: String(n) }) : null);
      }));
    };
    pintar(inicial || {});
    return barra;
  }

  function autor(nickname, apariencia, { tamano = "", enlace = true } = {}) {
    // «@nickname» en todas las vistas (Unidad III, ADR-019: tarjetas, detalle, responder y chat)
    const hijos = [avatar(apariencia, tamano), el("span", { class: "nombre-autor", text: `@${nickname}` })];
    return enlace ? el("a", { class: "autor", href: urlPerfil(nickname) }, ...hijos)
                  : el("span", { class: "autor" }, ...hijos);
  }

  /* RNF-USA-03: el mensaje de un dato inválido se muestra junto al campo, enlazado con aria-describedby.
   * El servidor indica el campo en `errores[].campo` (validación) o en `campo` (errores de dominio). */
  function limpiarErrores(formulario) {
    formulario.querySelectorAll("[data-error-de]").forEach((n) => n.remove());
    formulario.querySelectorAll("[aria-invalid]").forEach((campo) => {
      campo.removeAttribute("aria-invalid");
      campo.classList.remove("is-invalid");
      const ids = (campo.getAttribute("aria-describedby") || "").split(" ").filter((i) => i && !i.startsWith("error-"));
      if (ids.length) campo.setAttribute("aria-describedby", ids.join(" ")); else campo.removeAttribute("aria-describedby");
    });
  }

  function errorEnCampo(formulario, nombre, mensaje) {
    const campos = nombre ? [...formulario.querySelectorAll(`[name="${CSS.escape(nombre)}"]`)] : [];
    if (!campos.length) return null;
    const id = `error-${nombre}`;
    formulario.querySelectorAll(`[data-error-de="${CSS.escape(nombre)}"]`).forEach((n) => n.remove());
    const aviso = el("div", { class: "invalid-feedback d-block", id, "data-error-de": nombre, text: mensaje });
    const grupo = campos[0].type === "radio" ? campos[0].closest("fieldset") : null;
    if (grupo) grupo.append(aviso); else campos[0].insertAdjacentElement("afterend", aviso);
    for (const campo of campos) {
      campo.setAttribute("aria-invalid", "true");
      if (!grupo) campo.classList.add("is-invalid");
      const ids = (campo.getAttribute("aria-describedby") || "").split(" ").filter(Boolean);
      if (!ids.includes(id)) campo.setAttribute("aria-describedby", [...ids, id].join(" "));
    }
    return campos[0];
  }

  /* Muestra los errores de un ErrorApi junto a sus campos. Devuelve true si ubicó alguno; si no, el llamador
   * muestra el mensaje general. `general` es el campo para los errores de validación sin campo propio. */
  function mostrarErrores(formulario, error, { general = null } = {}) {
    limpiarErrores(formulario);
    const datos = (error && error.datos) || {};
    let primero = null;
    for (const e of datos.errores || []) {
      const campo = errorEnCampo(formulario, e.campo || general, e.mensaje);
      primero = primero || campo;
    }
    if (!primero && datos.campo) primero = errorEnCampo(formulario, datos.campo, error.message);
    if (primero) primero.focus();
    return Boolean(primero);
  }

  function vaciarContrasenas(formulario) {  // RNF-USA-06: tras un error solo se vacían las contraseñas
    formulario.querySelectorAll('input[type="password"]').forEach((campo) => { campo.value = ""; });
  }

  function contador(campo, salida, maximo) {  // RF-PUB-12
    const actualizar = () => {
      const usados = campo.value.trim().length;
      salida.textContent = t("contador", { usados, maximo });
      salida.classList.toggle("contador-limite", usados >= maximo);  // S21: estado «límite» del contador
    };
    campo.addEventListener("input", actualizar);
    actualizar();
  }

  function refrescarRestantes(raiz = document) {  // RF-FED-09: al menos una vez por minuto
    raiz.querySelectorAll("[data-expira]").forEach((n) => { n.textContent = restante(n.dataset.expira); });
  }

  function ocupado(boton, estado) {
    if (!boton) return;
    boton.disabled = estado;
    if (estado) boton.setAttribute("aria-busy", "true"); else boton.removeAttribute("aria-busy");
  }

  function parametro(nombre) { return new URLSearchParams(location.search).get(nombre); }

  /* Vercel admite solicitudes de hasta 4.5 MB: una imagen de más de 4 MB se redimensiona y se vuelve a
   * codificar con canvas (WebP si el navegador lo soporta, si no JPEG) antes de subirla. El servidor
   * conserva su validación (≤ 5 MB) y la recodificación con Pillow. */
  const LIMITE_SUBIDA = 4 * 1024 * 1024;
  const LADO_MAXIMO = 2560;

  function formatoSalida(lienzo) {
    lienzo.width = lienzo.height = 1;
    return String(lienzo.toDataURL("image/webp")).startsWith("data:image/webp") ? "image/webp" : "image/jpeg";
  }

  async function comprimirImagen(archivo, limite = LIMITE_SUBIDA) {
    if (!archivo || archivo.size <= limite) return archivo;
    let mapa;
    try { mapa = await createImageBitmap(archivo); }
    catch (e) { throw new ErrorApi(422, { detail: t("imagen.danada") }); }
    const lienzo = document.createElement("canvas");
    const formato = formatoSalida(lienzo);
    let escala = Math.min(1, LADO_MAXIMO / Math.max(mapa.width, mapa.height));
    let calidad = 0.85;
    try {
      for (let intento = 0; intento < 10; intento++) {
        lienzo.width = Math.max(1, Math.round(mapa.width * escala));
        lienzo.height = Math.max(1, Math.round(mapa.height * escala));
        lienzo.getContext("2d").drawImage(mapa, 0, 0, lienzo.width, lienzo.height);
        const blob = await new Promise((resolver) => lienzo.toBlob(resolver, formato, calidad));
        if (blob && blob.size <= limite) {
          const nombre = (archivo.name || "imagen").replace(/\.[^.]*$/, "") + (formato === "image/webp" ? ".webp" : ".jpg");
          return new File([blob], nombre, { type: formato });
        }
        if (calidad > 0.6) calidad = Math.round((calidad - 0.1) * 100) / 100; else escala *= 0.75;
      }
    } finally {
      if (mapa.close) mapa.close();
    }
    throw new ErrorApi(422, { detail: t("imagen.no_reducible", { mb: Math.round(limite / 1048576) }) });
  }

  setInterval(() => refrescarRestantes(), 30000);

  /* Nielsen H1: el menú indica cuántos chats tienen mensajes sin leer (los chats expiran tras 24 h sin
   * mensajes; sin este aviso solo se veían entrando en «Mis chats»). Sondeo automático: no reinicia la
   * inactividad de la sesión (RF-AUT-25). */
  async function actualizarNoLeidos() {
    const insignia = document.getElementById("nav-no-leidos");
    try {
      const r = await api("/api/chats", { automatica: true });
      const n = r.items.filter((c) => c.no_leidos).length;
      insignia.textContent = n ? plural("no_leidos", n) : "";
      insignia.classList.toggle("d-none", n === 0);
      insignia.dataset.cargado = "1";
    } catch (e) { /* informativo */ }
  }

  /* «Cerrar publicación» (Unidad III, S18/S19): diálogo de parciales/dialogo_cerrar_publicacion.html que nombra
   * el título y avisa que no se puede reactivar. Devuelve una promesa: true si se confirma. */
  function confirmarCierre(titulo) {
    const dialogo = document.getElementById("dialogo-cerrar-publicacion");
    document.getElementById("texto-cerrar-publicacion").textContent = t("publicaciones.confirmar_cierre", { titulo });
    return new Promise((resolver) => {
      const terminar = (respuesta) => { dialogo.close(); resolver(respuesta); };
      document.getElementById("confirmar-cierre").onclick = () => terminar(true);
      document.getElementById("cancelar-cierre").onclick = () => terminar(false);
      dialogo.oncancel = () => resolver(false);  // tecla Escape
      dialogo.showModal();
      document.getElementById("cancelar-cierre").focus();  // lo seguro primero
    });
  }

  /* Borrador protegido (Unidad III, ADR-019 decisión 4): con texto escrito, los enlaces de salida indicados piden
   * confirmar en parciales/dialogo_descartar.html y el navegador avisa al recargar o cerrar la pestaña.
   * `conBorrador()` dice si hay algo que perder; devuelve { soltar() } para dejar salir sin preguntar. */
  function protegerBorrador(conBorrador, enlaces) {
    const dialogo = document.getElementById("dialogo-descartar");
    let saliendo = false;
    for (const enlace of enlaces) {
      enlace.addEventListener("click", (evento) => {
        if (saliendo || !conBorrador()) return;
        evento.preventDefault();
        document.getElementById("descartar").onclick = () => { saliendo = true; location.href = enlace.getAttribute("href"); };
        document.getElementById("seguir-editando").onclick = () => { dialogo.close(); enlace.focus(); };
        dialogo.showModal();
        document.getElementById("seguir-editando").focus();
      });
    }
    window.addEventListener("beforeunload", (evento) => {
      if (saliendo || !conBorrador()) return;
      evento.preventDefault();
      evento.returnValue = "";
    });
    return { soltar: () => { saliendo = true; } };
  }

  /* Cámara (Fase 3): un botón con data-tomar-foto="idDelInput" toma una foto y la deja en ese <input type=file>
   * como si se hubiera elegido un archivo (se dispara «change», así cada formulario la trata igual).
   * El diálogo se abre al instante: muestra la vista previa cuando el navegador da permiso (getUserMedia) y
   * siempre ofrece «Usar la cámara del sistema» (selector nativo con capture, que en el celular abre la cámara).
   * Así nunca queda esperando si el permiso no se responde o se niega. */
  function dejarEnEntrada(entrada, archivo) {
    const lista = new DataTransfer();
    lista.items.add(archivo);
    entrada.files = lista.files;
    entrada.dispatchEvent(new Event("change", { bubbles: true }));
  }

  function camaraNativa(entrada) {
    const temporal = el("input", { type: "file", accept: "image/*", capture: "environment", hidden: true });
    temporal.addEventListener("change", () => { if (temporal.files[0]) dejarEnEntrada(entrada, temporal.files[0]); temporal.remove(); });
    document.body.append(temporal);
    temporal.click();
  }

  function tomarFoto(entrada) {
    if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) { camaraNativa(entrada); return; }
    let flujo = null;
    const estado = el("p", { class: "small text-body-secondary", role: "status", text: t("camara.esperando") });
    const video = el("video", { class: "vista-camara", autoplay: true, playsinline: true, muted: true, hidden: true });
    const capturar = el("button", { type: "button", class: "btn btn-primary", disabled: true },
      icono("bi-camera"), ` ${t("camara.capturar")}`);
    const cerrar = () => {
      if (flujo) flujo.getTracks().forEach((pista) => pista.stop());
      if (dialogo.open) dialogo.close();
      dialogo.remove();
    };
    const sistema = el("button", { type: "button", class: "btn btn-outline-secondary", "data-camara-sistema": "",
                                   text: t("camara.sistema"), onclick: () => { cerrar(); camaraNativa(entrada); } });
    const dialogo = el("dialog", { class: "dialogo-camara", "aria-label": t("camara.titulo") },
      el("h2", { class: "h5", text: t("camara.titulo") }), estado, video,
      el("div", { class: "d-flex flex-wrap gap-2 justify-content-end mt-3" },
        el("button", { type: "button", class: "btn btn-outline-secondary", text: t("camara.cancelar"), onclick: cerrar }),
        sistema, capturar));
    capturar.addEventListener("click", () => {
      const lienzo = document.createElement("canvas");
      lienzo.width = video.videoWidth;
      lienzo.height = video.videoHeight;
      lienzo.getContext("2d").drawImage(video, 0, 0);
      lienzo.toBlob((blob) => {
        cerrar();
        if (blob) dejarEnEntrada(entrada, new File([blob], `foto-${Date.now()}.jpg`, { type: "image/jpeg" }));
      }, "image/jpeg", 0.9);
    });
    dialogo.addEventListener("close", () => { if (flujo) flujo.getTracks().forEach((pista) => pista.stop()); });
    document.body.append(dialogo);
    dialogo.showModal();
    sistema.focus();
    navigator.mediaDevices.getUserMedia({ video: { facingMode: "environment" }, audio: false }).then((f) => {
      if (!dialogo.isConnected) { f.getTracks().forEach((pista) => pista.stop()); return; }  // ya se cerró
      flujo = f;
      video.srcObject = f;
      video.hidden = false;
      estado.textContent = "";
      capturar.disabled = false;
      capturar.focus();
    }).catch(() => { estado.textContent = t("camara.sin_permiso"); });
  }

  document.addEventListener("click", async (evento) => {  // Fase 5: «Entendido» en la advertencia
    if (!evento.target.closest("[data-aviso-leido]")) return;
    try { await api("/api/cuentas/me/aviso", { metodo: "DELETE" }); } catch (e) { return; }
    document.getElementById("aviso-moderacion").remove();
  });

  document.addEventListener("click", (evento) => {
    const boton = evento.target.closest("[data-tomar-foto]");
    if (!boton) return;
    evento.preventDefault();
    tomarFoto(document.getElementById(boton.dataset.tomarFoto));
  });

  /* Selector de imagen propio: el texto del control nativo depende del idioma del navegador («Choose File»);
   * el botón visible y el nombre del archivo salen del catálogo. El <input> real sigue siendo el control
   * accesible (etiqueta, foco y teclado) y queda superpuesto, transparente, sobre el botón visible. */
  function prepararSelectorArchivo(raiz = document) {
    raiz.querySelectorAll(".selector-archivo").forEach((caja) => {
      const entrada = caja.querySelector("input[type=file]");
      const nombre = caja.querySelector(".nombre-archivo");
      const mostrar = () => { nombre.textContent = entrada.files.length ? entrada.files[0].name : t("imagen.ninguna"); };
      entrada.addEventListener("change", mostrar);
      entrada.closest("form")?.addEventListener("reset", () => setTimeout(mostrar));
    });
  }

  /* Modo claro/oscuro: el <head> ya aplicó la preferencia guardada o la del sistema (prefers-color-scheme).
   * El interruptor (role="switch") alterna y recuerda la elección en este navegador; sin elección guardada,
   * la página sigue los cambios del sistema. */
  const CLAVE_TEMA = "banca.tema";
  function temaActual() { return document.documentElement.getAttribute("data-bs-theme") === "dark" ? "oscuro" : "claro"; }
  function aplicarTema(tema) {
    document.documentElement.setAttribute("data-bs-theme", tema === "oscuro" ? "dark" : "light");
    const boton = document.getElementById("boton-tema");
    if (!boton) return;
    boton.setAttribute("aria-checked", String(tema === "oscuro"));
    const icono = boton.querySelector(".bi");
    if (icono) icono.className = `bi ${tema === "oscuro" ? "bi-sun" : "bi-moon-stars"}`;
  }
  function prepararTema() {
    const boton = document.getElementById("boton-tema");
    if (!boton) return;
    aplicarTema(temaActual());
    boton.addEventListener("click", () => {
      const nuevo = temaActual() === "oscuro" ? "claro" : "oscuro";
      try { localStorage.setItem(CLAVE_TEMA, nuevo); } catch (e) { /* sin almacenamiento: solo esta página */ }
      aplicarTema(nuevo);
    });
    const sistema = window.matchMedia ? window.matchMedia("(prefers-color-scheme: dark)") : null;
    if (sistema && sistema.addEventListener) {
      sistema.addEventListener("change", (e) => {
        let guardado = null;
        try { guardado = localStorage.getItem(CLAVE_TEMA); } catch (err) { /* */ }
        if (!guardado) aplicarTema(e.matches ? "oscuro" : "claro");
      });
    }
  }

  /* S22 (ADR-023): al elegir otro idioma se envía el formulario de la cabecera (POST /idioma guarda la cookie y
   * vuelve a la misma página). Tras recargar, el foco regresa al selector para no perder la posición. */
  function prepararIdioma() {
    const selector = document.querySelector("[data-cambiar-idioma]");
    if (!selector) return;
    try {
      if (sessionStorage.getItem("banca.foco-idioma")) {
        sessionStorage.removeItem("banca.foco-idioma");
        selector.focus();
      }
    } catch (e) { /* sin almacenamiento */ }
    selector.addEventListener("change", () => {
      try { sessionStorage.setItem("banca.foco-idioma", "1"); } catch (e) { /* */ }
      selector.form.submit();
    });
  }

  document.addEventListener("DOMContentLoaded", () => {
    prepararTema();
    prepararIdioma();
    // Fechas visibles formateadas con Intl en America/Lima (p. ej. la versión de los términos)
    document.querySelectorAll("time[data-fecha]").forEach((n) => { n.textContent = formatoFecha(n.getAttribute("datetime")); });
    prepararSelectorArchivo();
    // WCAG 3.3.7 (entrada redundante): el correo escrito en un paso se propone en el siguiente
    // (registro → activación → inicio de sesión → recuperación). Solo en sessionStorage de esta pestaña.
    document.querySelectorAll("[data-recordar]").forEach((campo) => {
      const clave = `banca.${campo.dataset.recordar}`;
      try { if (!campo.value) campo.value = sessionStorage.getItem(clave) || ""; } catch (e) { /* sin almacenamiento */ }
      campo.addEventListener("change", () => { try { sessionStorage.setItem(clave, campo.value.trim()); } catch (e) { /* */ } });
    });
    // Fase 5: los administradores ven en el menú cuántos reportes esperan revisión
    const navReportes = document.getElementById("nav-reportes");
    if (navReportes) {
      const contarReportes = async () => {
        try {
          const r = await api("/api/admin/reportes/pendientes", { automatica: true });
          navReportes.textContent = r.pendientes;
          navReportes.classList.toggle("d-none", !r.pendientes);
          navReportes.setAttribute("aria-label", plural("admin.pendientes", r.pendientes));
        } catch (e) { /* informativo */ }
      };
      contarReportes();
      setInterval(() => { if (document.visibilityState === "visible") contarReportes(); }, 60000);
    }
    if (!document.getElementById("nav-no-leidos")) return;  // sin sesión no hay menú de chats
    actualizarNoLeidos();
    setInterval(() => { if (document.visibilityState === "visible") actualizarNoLeidos(); }, 30000);
  });

  /* ADR-020 (S20): con el menú desplegado por debajo de 768 px, Escape lo cierra y devuelve el foco al botón «Menú» */
  document.addEventListener("keydown", (evento) => {
    if (evento.key !== "Escape") return;
    const menu = document.getElementById("nav-principal");
    const boton = document.getElementById("boton-menu");
    if (!menu || !boton || !menu.classList.contains("show") || !window.bootstrap) return;
    window.bootstrap.Collapse.getOrCreateInstance(menu, { toggle: false }).hide();
    boton.focus();
  });

  document.addEventListener("click", async (evento) => {
    const boton = evento.target.closest("[data-cerrar-sesion]");
    if (!boton) return;
    evento.preventDefault();
    try { await api("/api/sesiones/cerrar", { metodo: "POST" }); } catch (e) { /* se redirige igual */ }
    location.href = "/login";
  });

  return { api, ErrorApi, TIPOS, t, icono, etiquetaTipo, avatar, pintarAvatar, autor, barraReacciones, urlPerfil, formatoHora, formatoFecha, IDIOMA, ZONA_HORARIA, sincronizar, ahora, restante, el,
           duracion, hace, vencimiento, plural,
           alerta, limpiar, contador,
           limpiarErrores, errorEnCampo, mostrarErrores, vaciarContrasenas,
           refrescarRestantes, ocupado, parametro, comprimirImagen, confirmarCierre, protegerBorrador, LIMITE_SUBIDA };
})();
