(() => {
  const MAX_PUBLICACIONES = 3;

  const posts = [
    {
      id: "LB-018",
      tipo: "Actividad",
      titulo: "Repaso de derivadas",
      autor: "@caro_demo",
      propia: false,
      restante: "23 h 59 min",
      descripcion: "Biblioteca, 25 min. Revisaremos dos ejercicios de regla de la cadena antes de clase."
    },
    {
      id: "LB-017",
      tipo: "Necesito",
      titulo: "Calculadora científica para examen parcial",
      autor: "@beto_demo",
      propia: false,
      restante: "18 h 20 min",
      descripcion: "Pabellón FIIS, aula 204. La devuelvo apenas termine la evaluación de las 4 p. m."
    },
    {
      id: "LB-016",
      tipo: "Ofrezco",
      titulo: "Apuntes limpios de Cálculo I",
      autor: "@ana_demo",
      propia: true,
      restante: "12 h 05 min",
      descripcion: "Presto cuaderno ordenado o copias rápidas frente a la biblioteca central."
    },
    {
      id: "LB-015",
      tipo: "Actividad",
      titulo: "Grupo corto de Física II",
      autor: "@dani_demo",
      propia: false,
      restante: "40 min",
      descripcion: "Sala de lectura, 35 min para resolver dos problemas de electromagnetismo."
    }
  ];

  let selectedId = posts[0].id;
  let activeFilter = "Todos";
  let onlyOwn = false;

  const menuToggle = document.getElementById("menuToggle");
  const nav = document.getElementById("nav");
  const navPublicar = document.getElementById("navPublicar");
  const navMias = document.getElementById("navMias");
  const createToggleBtn = document.getElementById("createToggleBtn");
  const publishDrawer = document.getElementById("publishDrawer");
  const publishForm = document.getElementById("publishForm");
  const publishCancelBtn = document.getElementById("publishCancelBtn");
  const publishSubmitBtn = document.getElementById("publishSubmitBtn");
  const quotaCount = document.getElementById("quotaCount");
  const quotaFullAlert = document.getElementById("quotaFullAlert");
  const goOwnPostsBtn = document.getElementById("goOwnPostsBtn");

  const pubType = document.getElementById("pubType");
  const pubTitle = document.getElementById("pubTitle");
  const pubDesc = document.getElementById("pubDesc");
  const errType = document.getElementById("errType");
  const errTitle = document.getElementById("errTitle");
  const errDesc = document.getElementById("errDesc");
  const titleCounter = document.getElementById("titleCounter");
  const descCounter = document.getElementById("descCounter");

  const typeFilter = document.getElementById("typeFilter");
  const resetFilterBtn = document.getElementById("resetFilterBtn");
  const postList = document.getElementById("postList");
  const resultsCount = document.getElementById("resultsCount");
  const statVisible = document.getElementById("statVisible");
  const statQuota = document.getElementById("statQuota");
  const globalStatus = document.getElementById("globalStatus");
  const crumbCurrent = document.getElementById("crumbCurrent");

  const detailBadges = document.getElementById("detailBadges");
  const detailHeading = document.getElementById("detailHeading");
  const detailAuthor = document.getElementById("detailAuthor");
  const detailRemaining = document.getElementById("detailRemaining");
  const detailDescription = document.getElementById("detailDescription");
  const replySection = document.getElementById("replySection");
  const replyForm = document.getElementById("replyForm");
  const replyAuthor = document.getElementById("replyAuthor");
  const replyInput = document.getElementById("replyInput");
  const replyCounter = document.getElementById("replyCounter");
  const errReply = document.getElementById("errReply");
  const reportBtn = document.getElementById("reportBtn");

  const ownSection = document.getElementById("ownSection");
  const closePostBtn = document.getElementById("closePostBtn");
  const closeConfirmBox = document.getElementById("closeConfirmBox");
  const closeConfirmText = document.getElementById("closeConfirmText");
  const confirmCloseBtn = document.getElementById("confirmCloseBtn");
  const cancelCloseBtn = document.getElementById("cancelCloseBtn");

  function badgeClass(tipo) {
    if (tipo === "Actividad") return "badge-actividad";
    if (tipo === "Necesito") return "badge-necesito";
    return "badge-ofrezco";
  }

  function ownCount() {
    return posts.filter((p) => p.propia).length;
  }

  function filteredPosts() {
    return posts.filter((p) => {
      if (onlyOwn && !p.propia) return false;
      if (activeFilter !== "Todos" && p.tipo !== activeFilter) return false;
      return true;
    });
  }

  function syncQuota() {
    const count = ownCount();
    quotaCount.textContent = String(count);
    statQuota.textContent = `${count} de ${MAX_PUBLICACIONES}`;
    const full = count >= MAX_PUBLICACIONES;
    quotaFullAlert.hidden = !full;
    publishSubmitBtn.disabled = full;
  }

  function renderList() {
    const items = filteredPosts();
    resultsCount.textContent = `${items.length} ${items.length === 1 ? "resultado" : "resultados"}`;
    statVisible.textContent = String(items.length);
    postList.innerHTML = "";

    if (items.length === 0) {
      const empty = document.createElement("p");
      empty.className = "helper-note";
      empty.textContent = activeFilter === "Todos"
        ? "No hay publicaciones activas en este momento."
        : "No hay publicaciones de este tipo en este momento.";
      postList.appendChild(empty);
      return;
    }

    if (!items.some((p) => p.id === selectedId)) {
      selectedId = items[0].id;
    }

    items.forEach((p) => {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "post-card" + (p.id === selectedId ? " is-active" : "");
      btn.dataset.type = p.tipo;
      btn.dataset.id = p.id;
      btn.setAttribute("aria-pressed", String(p.id === selectedId));

      const badges = document.createElement("span");
      badges.className = "card-badges";
      const typeBadge = document.createElement("span");
      typeBadge.className = `badge ${badgeClass(p.tipo)}`;
      typeBadge.textContent = p.tipo;
      badges.appendChild(typeBadge);

      if (p.propia) {
        const ownBadge = document.createElement("span");
        ownBadge.className = "badge badge-own";
        ownBadge.textContent = "Tu publicación";
        badges.appendChild(ownBadge);
      }

      const title = document.createElement("span");
      title.className = "post-title";
      title.textContent = p.titulo;

      const meta = document.createElement("span");
      meta.className = "post-meta";
      meta.textContent = `${p.autor} · ${p.restante}`;

      btn.append(badges, title, meta);
      btn.addEventListener("click", () => {
        selectedId = p.id;
        renderList();
        renderDetail();
      });
      postList.appendChild(btn);
    });
  }

  function renderDetail() {
    const current = posts.find((p) => p.id === selectedId) || posts[0];
    closeConfirmBox.hidden = true;
    errReply.hidden = true;

    if (!current) {
      detailHeading.textContent = "Sin publicación seleccionada";
      detailDescription.textContent = "No quedan avisos activos en este filtro.";
      replySection.hidden = true;
      ownSection.hidden = true;
      return;
    }

    detailBadges.innerHTML = "";
    const tBadge = document.createElement("span");
    tBadge.className = `badge ${badgeClass(current.tipo)}`;
    tBadge.textContent = current.tipo;
    detailBadges.appendChild(tBadge);

    if (current.propia) {
      const oBadge = document.createElement("span");
      oBadge.className = "badge badge-own";
      oBadge.textContent = "Tu publicación";
      detailBadges.appendChild(oBadge);
    }

    detailHeading.textContent = `Detalle · ${current.titulo}`;
    detailAuthor.textContent = current.autor;
    detailRemaining.textContent = current.restante;
    detailDescription.textContent = current.descripcion;

    if (current.propia) {
      replySection.hidden = true;
      ownSection.hidden = false;
    } else {
      ownSection.hidden = true;
      replySection.hidden = false;
      replyAuthor.textContent = current.autor;
    }
  }

  function toggleMenu(forceState) {
    const opened = typeof forceState === "boolean"
      ? nav.classList.toggle("is-open", forceState)
      : nav.classList.toggle("is-open");
    menuToggle.setAttribute("aria-expanded", String(opened));
  }

  menuToggle.addEventListener("click", () => toggleMenu());
  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape" && nav.classList.contains("is-open")) {
      toggleMenu(false);
      menuToggle.focus();
    }
  });

  function setPublishDrawer(open) {
    publishDrawer.hidden = !open;
    createToggleBtn.setAttribute("aria-expanded", String(open));
    if (open) {
      syncQuota();
      pubType.focus();
    }
  }

  createToggleBtn.addEventListener("click", () => setPublishDrawer(publishDrawer.hidden));
  navPublicar.addEventListener("click", (e) => {
    e.preventDefault();
    setPublishDrawer(true);
    toggleMenu(false);
  });

  navMias.addEventListener("click", (e) => {
    e.preventDefault();
    onlyOwn = true;
    crumbCurrent.textContent = "Mis publicaciones";
    globalStatus.textContent = "Mostrando solo tus publicaciones activas.";
    renderList();
    renderDetail();
    toggleMenu(false);
  });

  goOwnPostsBtn.addEventListener("click", () => {
    onlyOwn = true;
    setPublishDrawer(false);
    globalStatus.textContent = "Mostrando solo tus publicaciones activas para liberar cupo.";
    renderList();
    renderDetail();
  });

  pubTitle.addEventListener("input", () => {
    titleCounter.textContent = `${pubTitle.value.trim().length}/80`;
  });

  pubDesc.addEventListener("input", () => {
    descCounter.textContent = `${pubDesc.value.trim().length}/500`;
  });

  replyInput.addEventListener("input", () => {
    replyCounter.textContent = `${replyInput.value.trim().length}/500`;
  });

  publishCancelBtn.addEventListener("click", () => {
    const hasDraft = pubType.value !== "" || pubTitle.value.trim() !== "" || pubDesc.value.trim() !== "";
    if (hasDraft && !publishDrawer.dataset.warned) {
      publishDrawer.dataset.warned = "1";
      globalStatus.textContent = "Tienes texto ingresado sin publicar. Pulsa Cancelar de nuevo si deseas descartarlo.";
      return;
    }
    delete publishDrawer.dataset.warned;
    publishForm.reset();
    titleCounter.textContent = "0/80";
    descCounter.textContent = "0/500";
    errType.hidden = true;
    errTitle.hidden = true;
    errDesc.hidden = true;
    setPublishDrawer(false);
    globalStatus.textContent = "Publicación cancelada sin guardar cambios.";
  });

  publishForm.addEventListener("submit", (e) => {
    e.preventDefault();
    errType.hidden = true;
    errTitle.hidden = true;
    errDesc.hidden = true;

    if (ownCount() >= MAX_PUBLICACIONES) {
      syncQuota();
      globalStatus.textContent = "Límite alcanzado: ya tienes 3 publicaciones activas.";
      return;
    }

    const tipo = pubType.value;
    const titulo = pubTitle.value.trim();
    const desc = pubDesc.value.trim();
    let firstInvalid = null;

    if (!tipo) {
      errType.textContent = "Selecciona un tipo de publicación.";
      errType.hidden = false;
      firstInvalid = firstInvalid || pubType;
    }
    if (titulo.length < 1 || titulo.length > 80) {
      errTitle.textContent = "Escribe un título de 1 a 80 caracteres.";
      errTitle.hidden = false;
      firstInvalid = firstInvalid || pubTitle;
    }
    if (desc.length < 1 || desc.length > 500) {
      errDesc.textContent = "Escribe una descripción de 1 a 500 caracteres.";
      errDesc.hidden = false;
      firstInvalid = firstInvalid || pubDesc;
    }

    if (firstInvalid) {
      firstInvalid.focus();
      globalStatus.textContent = "Corrige los campos marcados. Tus datos ingresados se conservaron.";
      return;
    }

    const newPost = {
      id: `LB-0${20 + posts.length}`,
      tipo,
      titulo,
      autor: "@ana_demo",
      propia: true,
      restante: "24 h",
      descripcion: desc
    };
    posts.unshift(newPost);
    selectedId = newPost.id;
    onlyOwn = false;
    activeFilter = "Todos";
    typeFilter.value = "Todos";
    publishForm.reset();
    delete publishDrawer.dataset.warned;
    titleCounter.textContent = "0/80";
    descCounter.textContent = "0/500";
    setPublishDrawer(false);
    syncQuota();
    renderList();
    renderDetail();
    globalStatus.textContent = `Aviso publicado (${newPost.id}). Visible en Ahora y Mis publicaciones durante 24 h.`;
  });

  typeFilter.addEventListener("change", () => {
    activeFilter = typeFilter.value;
    onlyOwn = false;
    crumbCurrent.textContent = "Ahora";
    renderList();
    renderDetail();
    globalStatus.textContent = activeFilter === "Todos"
      ? "Mostrando todos los tipos de publicación."
      : `Filtro aplicado: ${activeFilter}.`;
  });

  resetFilterBtn.addEventListener("click", () => {
    activeFilter = "Todos";
    onlyOwn = false;
    typeFilter.value = "Todos";
    crumbCurrent.textContent = "Ahora";
    renderList();
    renderDetail();
    globalStatus.textContent = "Filtro restablecido a Todos.";
  });

  replyForm.addEventListener("submit", (e) => {
    e.preventDefault();
    errReply.hidden = true;
    const msg = replyInput.value.trim();
    if (msg.length < 1 || msg.length > 500) {
      errReply.textContent = "Escribe un primer mensaje de 1 a 500 caracteres.";
      errReply.hidden = false;
      replyInput.focus();
      return;
    }
    const current = posts.find((p) => p.id === selectedId);
    replyForm.reset();
    replyCounter.textContent = "0/500";
    globalStatus.textContent = `Chat 1 a 1 iniciado con ${current ? current.autor : "autor"} sobre «${current ? current.titulo : ""}» (demostración local).`;
  });

  reportBtn.addEventListener("click", () => {
    const current = posts.find((p) => p.id === selectedId);
    globalStatus.textContent = `Formulario de reporte para «${current ? current.titulo : ""}» (demostración S20; sin registro real).`;
  });

  closePostBtn.addEventListener("click", () => {
    const current = posts.find((p) => p.id === selectedId);
    if (!current) return;
    closeConfirmText.textContent = `¿Cerrar «${current.titulo}»? No podrás reactivarla.`;
    closeConfirmBox.hidden = false;
  });

  cancelCloseBtn.addEventListener("click", () => {
    closeConfirmBox.hidden = true;
  });

  confirmCloseBtn.addEventListener("click", () => {
    const idx = posts.findIndex((p) => p.id === selectedId);
    if (idx === -1) return;
    const [removed] = posts.splice(idx, 1);
    selectedId = posts[0] ? posts[0].id : "";
    syncQuota();
    renderList();
    renderDetail();
    globalStatus.textContent = `Publicación cerrada: «${removed.titulo}». Cupo disponible actualizado.`;
  });

  document.getElementById("logoutBtn").addEventListener("click", () => {
    globalStatus.textContent = "Cerrar sesión invalida solo la sesión actual y redirige a Iniciar sesión (RF-AUT-10).";
  });

  document.getElementById("linkTerminos").addEventListener("click", (e) => {
    e.preventDefault();
    globalStatus.textContent = "Términos de uso y política de privacidad vigentes (v1.9, derechos ARCO).";
  });

  document.getElementById("linkAyuda").addEventListener("click", (e) => {
    e.preventDefault();
    globalStatus.textContent = "Ayuda: publicaciones duran 24 h desde su creación; chats vencen tras 24 h sin mensajes.";
  });

  syncQuota();
  renderList();
  renderDetail();

  // Parámetros reproducibles para pruebas y capturas automatizadas en Chromium
  const params = new URLSearchParams(window.location.search);
  if (params.get("menu") === "1") {
    toggleMenu(true);
  }
  if (params.get("qa") === "1") {
    const controls = Array.from(document.querySelectorAll("a, button, input, select, textarea"))
      .filter((el) => {
        const rect = el.getBoundingClientRect();
        return rect.width > 0 && rect.height > 0;
      });
    const heights = controls.map((el) => ({
      id: el.id || el.tagName,
      h: Math.round(el.getBoundingClientRect().height * 10) / 10,
      w: Math.round(el.getBoundingClientRect().width * 10) / 10
    }));
    const minH = Math.min(...heights.map((x) => x.h));
    const payload = {
      innerWidth: window.innerWidth,
      clientWidth: document.documentElement.clientWidth,
      scrollWidth: document.documentElement.scrollWidth,
      overflowX: document.documentElement.scrollWidth > document.documentElement.clientWidth,
      ariaExpanded: menuToggle.getAttribute("aria-expanded"),
      minControlHeight: minH,
      controlsCount: heights.length
    };
    const out = document.getElementById("qa-output");
    out.textContent = JSON.stringify(payload);
  }
})();
