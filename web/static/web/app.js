// web/static/web/app.js — Comportamiento común de la web (sin frameworks, W-01; sin JavaScript en línea, W-17).
// Animaciones, sonidos, avisos flotantes, barra de progreso, actividad en vivo, confirmaciones, reporte de errores del
// navegador a la consola del servidor y mejoras de formularios. Todo es progresivo: sin JavaScript la web funciona igual.
(function () {
  "use strict";

  const body = document.body;
  const $ = (sel, root = document) => root.querySelector(sel);
  const $$ = (sel, root = document) => Array.from(root.querySelectorAll(sel));
  const reducido = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  const almacen = {  // localStorage puede no estar disponible (modo privado, políticas): nunca debe romper la página
    get(k, d) { try { const v = window.localStorage.getItem(k); return v === null ? d : v; } catch (e) { return d; } },
    set(k, v) { try { window.localStorage.setItem(k, v); } catch (e) { /* sin almacenamiento */ } },
  };

  // ---------------------------------------------------------------- reporte de errores al servidor (consola)
  let reportes = 0;
  function reportar(tipo, mensaje, detalle) {
    const url = body.dataset.errorUrl;
    if (!url || reportes >= 12) return;
    reportes += 1;
    try {
      fetch(url, {
        method: "POST", credentials: "same-origin", keepalive: true,
        headers: { "Content-Type": "application/json", "X-CSRFToken": body.dataset.csrf || "" },
        body: JSON.stringify({ tipo, mensaje: String(mensaje || "").slice(0, 500), detalle: String(detalle || "").slice(0, 1500),
          pagina: location.pathname + location.search }),
      }).catch(() => {});
    } catch (e) { /* nada */ }
  }
  window.addEventListener("error", (e) => {
    if (e.target && e.target !== window && e.target.tagName) return;  // recursos: se tratan aparte
    reportar("javascript", e.message, `${e.filename || ""}:${e.lineno || ""}:${e.colno || ""} ${e.error && e.error.stack ? e.error.stack : ""}`);
  });
  window.addEventListener("unhandledrejection", (e) => reportar("promesa", e.reason && e.reason.message ? e.reason.message : e.reason,
    e.reason && e.reason.stack ? e.reason.stack : ""));
  window.RiachueloReportar = reportar;

  // ---------------------------------------------------------------- sonidos (mismos archivos que la app móvil)
  const Sonidos = (() => {
    const base = body.dataset.sonidos || "";
    const nombres = ["tap", "toggle", "confirm", "success", "error", "notify"];
    const volumen = { tap: 0.22, toggle: 0.3, confirm: 0.4, success: 0.45, error: 0.4, notify: 0.5 };
    const cache = {};
    let activo = almacen.get("riachuelo.sonido", "1") === "1";
    let listo = false;
    function preparar() {
      if (listo || !base) return;
      listo = true;
      nombres.forEach((n) => { const a = new Audio(`${base}${n}.wav`); a.preload = "auto"; a.volume = volumen[n]; cache[n] = a; });
    }
    function play(n) {
      if (!activo) return;
      preparar();
      const a = cache[n];
      if (!a) return;
      try { const c = a.cloneNode(); c.volume = volumen[n]; const p = c.play(); if (p && p.catch) p.catch(() => {}); } catch (e) { /* sin audio */ }
    }
    function alternar() { activo = !activo; almacen.set("riachuelo.sonido", activo ? "1" : "0"); pintar(); if (activo) play("toggle"); }
    function pintar() {
      const b = $("#boton-sonido");
      if (!b) return;
      b.dataset.sonido = activo ? "1" : "0";
      b.setAttribute("aria-pressed", activo ? "true" : "false");
      b.title = activo ? "Sonidos activados (clic para silenciar)" : "Sonidos silenciados (clic para activar)";
    }
    document.addEventListener("pointerdown", preparar, { once: true, passive: true });
    document.addEventListener("keydown", preparar, { once: true });
    return { play, alternar, pintar };
  })();
  window.RiachueloSonido = Sonidos.play;

  // ---------------------------------------------------------------- barra de progreso
  // v1.5: anima transform (scaleX) en vez de width; al terminar se desvanece llena y vuelve a 0 sin verse.
  const Progreso = (() => {
    const barra = $("#barra-progreso");
    let timer = null, valor = 0, activas = 0, reinicio = null;
    const pintar = (v) => { barra.style.transform = `scaleX(${v / 100})`; };
    function avanzar() { valor = Math.min(90, valor + (90 - valor) * 0.12); pintar(valor); }
    function iniciar() {
      if (!barra) return;
      activas += 1;
      if (activas > 1) return;
      clearTimeout(reinicio);
      valor = 8; barra.classList.add("activa"); pintar(valor);
      clearInterval(timer); timer = setInterval(avanzar, 180);
    }
    function terminar(forzar) {
      if (!barra) return;
      activas = forzar ? 0 : Math.max(0, activas - 1);
      if (activas) return;
      clearInterval(timer); clearTimeout(reinicio);
      if (!barra.classList.contains("activa")) return;
      pintar(100);
      reinicio = setTimeout(() => {
        barra.classList.remove("activa");
        reinicio = setTimeout(() => { barra.style.transition = "none"; pintar(0); void barra.offsetWidth; barra.style.transition = ""; }, 320);
      }, 220);
    }
    return { iniciar, terminar };
  })();

  // ---------------------------------------------------------------- avisos flotantes (toasts)
  const ICONOS = { success: "ok", info: "info", warning: "alerta", error: "circulo-alerta", actividad: "campana" };
  function icono(nombre) {
    const sprite = document.querySelector("use[href*='iconos.svg']");
    const href = sprite ? sprite.getAttribute("href").split("#")[0] : "";
    const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
    svg.setAttribute("class", "ico"); svg.setAttribute("aria-hidden", "true");
    const use = document.createElementNS("http://www.w3.org/2000/svg", "use");
    use.setAttribute("href", `${href}#i-${nombre}`);
    svg.appendChild(use);
    return svg;
  }
  window.RiachueloIcono = icono;
  function toast({ tipo = "info", titulo = "", texto = "", url = null, persistente = false, duracion = 6000, copiar = null, sonido = true }) {
    const cont = $("#toasts");
    if (!cont) return null;
    const t = document.createElement("div");
    t.className = `toast ${tipo}`;
    t.setAttribute("role", tipo === "error" || tipo === "warning" ? "alert" : "status");
    const ico = document.createElement("span"); ico.className = "t-ico"; ico.appendChild(icono(ICONOS[tipo] || "info"));
    const txt = document.createElement("div"); txt.className = "t-txt";
    if (titulo) { const s = document.createElement("strong"); s.textContent = titulo; txt.appendChild(s); }
    if (texto) {
      if (url) { const a = document.createElement("a"); a.href = url; a.textContent = texto; txt.appendChild(a); }
      else { const sp = document.createElement("span"); sp.textContent = texto; txt.appendChild(sp); }
    }
    if (copiar) {
      const b = document.createElement("button"); b.type = "button"; b.className = "btn btn-secundario chico copiar";
      b.textContent = "Copiar contraseña";
      b.addEventListener("click", () => {
        (navigator.clipboard ? navigator.clipboard.writeText(copiar) : Promise.reject()).then(() => { b.textContent = "Copiada ✓"; Sonidos.play("success"); })
          .catch(() => { b.textContent = copiar; });
      });
      txt.appendChild(b);
    }
    const cerrar = document.createElement("button"); cerrar.type = "button"; cerrar.className = "t-cerrar"; cerrar.title = "Cerrar";
    cerrar.appendChild(icono("x"));
    let fuera = false;
    const quitar = () => {  // v1.5: sale con un fundido corto y los demás avisos se deslizan (FLIP) en vez de saltar
      if (fuera) return;
      fuera = true;
      t.classList.add("sale");
      let hecho = false;
      const fin = () => {
        if (hecho) return;
        hecho = true;
        const vecinos = [...cont.children].filter((x) => x !== t);
        const antes = vecinos.map((x) => x.getBoundingClientRect().top);
        t.remove();
        if (reducido) return;
        vecinos.forEach((x, i) => {
          const dy = antes[i] - x.getBoundingClientRect().top;
          if (Math.abs(dy) > 0.5) x.animate([{ transform: `translateY(${dy}px)` }, { transform: "none" }], { duration: 260, easing: "cubic-bezier(.2, .8, .2, 1)" });
        });
      };
      t.addEventListener("animationend", (ev) => { if (ev.target === t) fin(); });
      setTimeout(fin, reducido ? 0 : 240);
    };
    cerrar.addEventListener("click", quitar);
    t.append(ico, txt, cerrar);
    if (!persistente) {
      const barra = document.createElement("span"); barra.className = "t-tiempo"; barra.style.setProperty("--dur", `${duracion}ms`);
      t.appendChild(barra);
      let restante = duracion, inicio = Date.now(), id = setTimeout(quitar, restante);
      t.addEventListener("mouseenter", () => { clearTimeout(id); restante -= Date.now() - inicio; });
      t.addEventListener("mouseleave", () => { inicio = Date.now(); id = setTimeout(quitar, Math.max(1200, restante)); });
    }
    cont.appendChild(t);
    while (cont.children.length > 5) cont.firstElementChild.remove();
    if (sonido) Sonidos.play(tipo === "success" ? "success" : tipo === "error" || tipo === "warning" ? "error" : tipo === "actividad" ? "notify" : "tap");
    return t;
  }
  window.RiachueloToast = toast;

  function mensajesAToasts(root) {
    $$(".mensajes li", root).forEach((li) => {
      if (li.dataset.sinToast || li.dataset.convertido) return;
      li.dataset.convertido = "1";
      const tipo = li.dataset.tipo || "info";
      const persistente = li.classList.contains("persistente");
      const texto = li.textContent.trim();
      const m = persistente ? texto.match(/:\s([A-Za-z0-9]{12})\s—/) : null;  // contraseña temporal: botón «Copiar»
      toast({ tipo, texto, persistente, copiar: m ? m[1] : null, duracion: tipo === "error" ? 9000 : 6500 });
      const lista = li.closest(".mensajes");
      if (!persistente && lista && !lista.closest(".form-tarjeta")) li.hidden = true;
      if (lista && $$("li", lista).every((x) => x.hidden)) lista.hidden = true;
    });
  }

  // ---------------------------------------------------------------- diálogo de confirmación
  function confirmar({ titulo = "¿Confirmas?", texto = "", aceptar = "Sí, continuar", peligro = true, soloAceptar = false }) {
    return new Promise((resolver) => {
      const fondo = document.createElement("div"); fondo.className = "dialogo-fondo";
      const d = document.createElement("div"); d.className = "dialogo"; d.setAttribute("role", "dialog"); d.setAttribute("aria-modal", "true");
      const ico = document.createElement("div"); ico.className = peligro ? "d-ico" : "d-ico info"; ico.appendChild(icono(peligro ? "alerta" : "teclado"));
      const h = document.createElement("h3"); h.textContent = titulo;
      const p = document.createElement("p"); p.textContent = texto;
      const fila = document.createElement("div"); fila.className = "fila-botones";
      const no = document.createElement("button"); no.type = "button"; no.className = "btn btn-secundario"; no.textContent = "Cancelar";
      const si = document.createElement("button"); si.type = "button"; si.className = `btn ${peligro ? "btn-peligro" : "btn-primario"}`; si.textContent = aceptar;
      if (soloAceptar) fila.append(si); else fila.append(no, si);
      d.append(ico, h, p, fila); fondo.appendChild(d); body.appendChild(fondo);
      const previo = document.activeElement;
      let cerrado = false;
      const fin = (v) => {  // v1.5: salida breve y el foco no se escapa del diálogo
        if (cerrado) return;
        cerrado = true;
        document.removeEventListener("keydown", tecla);
        const quitar = () => fondo.remove();
        if (reducido) quitar();
        else { fondo.classList.add("sale"); fondo.addEventListener("animationend", (ev) => { if (ev.target === fondo) quitar(); }); setTimeout(quitar, 220); }
        if (previo && previo.focus) previo.focus();
        resolver(v);
      };
      const tecla = (e) => {
        if (e.key === "Escape") { e.preventDefault(); fin(false); return; }
        if (e.key !== "Tab") return;
        const b = [...d.querySelectorAll("button")], i = b.indexOf(document.activeElement);
        if (i === -1) { e.preventDefault(); b[0].focus(); }
        else if (e.shiftKey && i === 0) { e.preventDefault(); b[b.length - 1].focus(); }
        else if (!e.shiftKey && i === b.length - 1) { e.preventDefault(); b[0].focus(); }
      };
      no.addEventListener("click", () => fin(false));
      si.addEventListener("click", () => fin(true));
      fondo.addEventListener("click", (e) => { if (e.target === fondo) fin(false); });
      document.addEventListener("keydown", tecla);
      Sonidos.play("toggle");
      setTimeout(() => si.focus(), 30);
    });
  }
  window.RiachueloConfirmar = confirmar;

  document.addEventListener("submit", (e) => {
    const form = e.target;
    if (form.dataset.confirmar && !form.dataset.confirmado) {
      e.preventDefault();
      const boton = e.submitter;
      const etiqueta = boton && (boton.dataset.aceptar || boton.textContent.trim() || boton.title || boton.getAttribute("aria-label"));
      confirmar({ titulo: "Confirma la acción", texto: form.dataset.confirmar, aceptar: etiqueta || "Continuar" })
        .then((ok) => { if (ok) { form.dataset.confirmado = "1"; if (boton) boton.setAttribute("aria-busy", "true"); Progreso.iniciar(); form.submit(); } });
      return;
    }
    if (!form.hasAttribute("hx-post") && !form.hasAttribute("hx-get") && !e.defaultPrevented) {
      const boton = e.submitter;
      if (boton && form.method.toLowerCase() === "post") boton.setAttribute("aria-busy", "true");
      if (!(boton && boton.hasAttribute("data-descarga")) && !form.action.endsWith(".csv")) Progreso.iniciar();
    }
  }, true);

  // ---------------------------------------------------------------- clics: navegación, ondas y sonidos
  document.addEventListener("pointerdown", (e) => {
    const b = e.target.closest(".btn, .boton-icono");
    if (!b || reducido) return;
    const r = b.getBoundingClientRect();
    const onda = document.createElement("span");
    const lado = Math.max(r.width, r.height);
    onda.className = "onda";
    onda.style.width = onda.style.height = `${lado}px`;
    onda.style.left = `${e.clientX - r.left - lado / 2}px`;
    onda.style.top = `${e.clientY - r.top - lado / 2}px`;
    b.appendChild(onda);
    setTimeout(() => onda.remove(), 650);
  }, { passive: true });

  document.addEventListener("click", (e) => {
    const sonidoBtn = e.target.closest("#boton-sonido");
    if (sonidoBtn) { Sonidos.alternar(); return; }
    const conSonido = e.target.closest("[data-sonido]:not(#boton-sonido)");
    if (conSonido) Sonidos.play(conSonido.dataset.sonido);
    else if (e.target.closest(".lateral a.item, .btn, .paginacion a, .boton-icono")) Sonidos.play("tap");
    const imprimir = e.target.closest("[data-imprimir]");
    if (imprimir) { e.preventDefault(); window.print(); return; }
    const descarga = e.target.closest("a[data-descarga]");
    if (descarga) toast({ tipo: "info", texto: "Preparando la descarga del CSV…", duracion: 3500, sonido: false });
    // filas de tabla clicables (sin JS cada celda tiene su propio enlace)
    const fila = e.target.closest("tr[data-href]");
    if (fila && !e.target.closest("a, button, input, select, textarea, label, summary, form")) {
      if (e.ctrlKey || e.metaKey) window.open(fila.dataset.href, "_blank"); else { Progreso.iniciar(); location.href = fila.dataset.href; }
      return;
    }
    const enlace = e.target.closest("a[href]");
    if (enlace && !e.defaultPrevented && !enlace.target && !e.ctrlKey && !e.metaKey && !e.shiftKey && e.button === 0 &&
        enlace.origin === location.origin && !enlace.hasAttribute("download") && !enlace.hasAttribute("hx-get") &&
        !enlace.pathname.endsWith(".csv") && !(enlace.pathname === location.pathname && enlace.hash)) {
      Progreso.iniciar();
    }
  });
  document.addEventListener("change", (e) => {
    if (e.target.matches("input[type=checkbox], input[type=radio]")) Sonidos.play("toggle");
    if (e.target.matches("select[data-autoenviar]")) { Progreso.iniciar(); e.target.form.submit(); }
  });
  window.addEventListener("pageshow", () => { Progreso.terminar(true); $$("[aria-busy=true]").forEach((b) => b.removeAttribute("aria-busy")); });

  // ---------------------------------------------------------------- HTMX: progreso, errores y fragmentos
  document.addEventListener("htmx:beforeRequest", (e) => {
    const elt = e.detail.elt;
    // v1.6: los sondeos solo corren con la pestaña visible (antes era un filtro de hx-trigger, que exige eval y la CSP
    // lo bloquea). Cancelar una vuelta no detiene el sondeo: htmx programa la siguiente igual.
    if (elt && elt.hasAttribute("data-solo-visible") && document.visibilityState !== "visible") { e.preventDefault(); return; }
    if (elt && elt.id === "actividad-poll") return;  // los sondeos no muestran barra
    if (elt && elt.id === "bandeja" && !e.detail.requestConfig.triggeringEvent) return;
    Progreso.iniciar();
    const destino = e.detail.target;  // v1.5: atenuar la bandeja solo al filtrar o paginar (no en el sondeo)
    if (destino && destino.id === "bandeja" && elt !== destino) destino.classList.add("cargando");
    const ev = e.detail.requestConfig && e.detail.requestConfig.triggeringEvent;
    const boton = ev && ev.submitter;
    if (boton) { boton.setAttribute("aria-busy", "true"); e.detail.elt._boton = boton; }
  });
  document.addEventListener("htmx:afterRequest", (e) => {
    const elt = e.detail.elt;
    if (!(elt && elt.id === "actividad-poll")) Progreso.terminar();
    if (e.detail.target && e.detail.target.classList) e.detail.target.classList.remove("cargando");
    if (elt && elt._boton) { elt._boton.removeAttribute("aria-busy"); elt._boton = null; }
    const xhr = e.detail.xhr;
    if (xhr && xhr.status >= 500) {
      const codigo = xhr.getResponseHeader("X-Trace-Id") || "";  // v1.6.3 (C-02): código de soporte en el aviso
      toast({ tipo: "error", titulo: "Error del servidor", texto: "La acción no se completó. El problema quedó registrado en la consola de la plataforma." + (codigo ? " Código de soporte: " + codigo : "") });
      reportar("htmx", `HTTP ${xhr.status} en ${e.detail.pathInfo ? e.detail.pathInfo.requestPath : ""}`, xhr.getResponseHeader("X-Trace-Id") || "");
    }
  });
  document.addEventListener("htmx:sendError", (e) => {
    const silencioso = e.detail.elt && (e.detail.elt.id === "actividad-poll" || e.detail.elt.id === "bandeja");
    marcarRed(false);
    if (!silencioso) toast({ tipo: "error", titulo: "Sin conexión", texto: "No se pudo contactar al servidor. Revisa tu internet e inténtalo de nuevo." });
  });
  document.addEventListener("htmx:afterSwap", (e) => {
    marcarRed(true);
    const t = e.detail.target;
    const xhr = e.detail.xhr;
    if (t && t.id === "panel-decision" || (e.detail.elt && e.detail.elt.id === "panel-decision")) {
      const panel = $("#panel-decision");
      if (panel) {
        mensajesAToasts(panel);
        if (xhr && (xhr.status === 409 || xhr.status === 422)) {
          panel.classList.remove("agitar"); void panel.offsetWidth; panel.classList.add("agitar");
          if (xhr.status === 422) { Sonidos.play("error"); const err = $(".errorlist", panel); if (err) err.scrollIntoView({ behavior: "smooth", block: "center" }); }
        }
        document.dispatchEvent(new CustomEvent("riachuelo:panel"));
      }
    }
  });
  // v1.5: marca las fotos ya en caché antes del primer pintado (htmx:load llega ~20 ms después): sin parpadeo
  document.addEventListener("htmx:afterSwap", (e) => { if (e.target && e.target.querySelectorAll) prepararImagenes(e.target); });
  document.addEventListener("htmx:load", (e) => {
    const elt = e.detail.elt;
    if (!elt || !elt.querySelectorAll) return;
    if (elt.id === "actividad-poll") Actividad.recibir(elt);
    if (elt.id === "bandeja") Bandeja.recibir(elt);
    prepararImagenes(elt);
    tiemposRelativos(elt);
  });

  // ---------------------------------------------------------------- estado de la conexión
  const indicador = $("#indicador-vivo");
  function marcarRed(ok) {
    if (!indicador) return;
    indicador.classList.toggle("sin-red", !ok);
    const t = $(".txt-vivo", indicador);
    if (t) t.textContent = ok ? "En vivo" : "Sin conexión";
  }
  window.addEventListener("offline", () => { marcarRed(false); toast({ tipo: "warning", texto: "Te quedaste sin internet: la web se actualizará cuando vuelva la conexión." }); });
  window.addEventListener("online", () => { marcarRed(true); toast({ tipo: "success", texto: "Conexión recuperada.", sonido: false }); });
  const estadoRed = $("#estado-red");
  function pintarRedLogin() {
    if (!estadoRed) return;
    estadoRed.lastChild.textContent = navigator.onLine ? " Con internet" : " Sin internet";
    estadoRed.style.background = navigator.onLine ? "" : "var(--err-bg)";
    estadoRed.style.color = navigator.onLine ? "" : "var(--err-fg)";
  }
  window.addEventListener("online", pintarRedLogin); window.addEventListener("offline", pintarRedLogin);

  // ---------------------------------------------------------------- actividad en vivo (sondeo P-2)
  const Actividad = (() => {
    let primera = true;
    const boton = $("#boton-actividad"), panel = $("#panel-actividad"), lista = $("#lista-actividad"), panelDash = $("#actividad-panel");
    if (boton && panel) {
      boton.addEventListener("click", (e) => {
        e.stopPropagation();
        const abrir = panel.hidden;
        panel.hidden = !abrir; boton.setAttribute("aria-expanded", abrir ? "true" : "false");
        if (abrir) boton.classList.remove("con-nuevo");
      });
      document.addEventListener("click", (e) => { if (!panel.hidden && !e.target.closest(".desplegable")) { panel.hidden = true; boton.setAttribute("aria-expanded", "false"); } });
      document.addEventListener("keydown", (e) => { if (e.key === "Escape" && !panel.hidden) { panel.hidden = true; boton.focus(); } });
    }
    function contador(n) {
      const c = $("#contador-pendientes");
      if (!c) return;
      const previo = c.textContent === "" ? null : parseInt(c.textContent, 10);
      c.textContent = n > 0 ? String(n) : "";
      if (previo !== null && n > previo) { c.classList.remove("salta"); void c.offsetWidth; c.classList.add("salta"); }
      // el panel guarda sus indicadores 60 s en caché: el total de pendientes se mantiene al día con el sondeo
      $$("[data-pendientes-vivo]").forEach((el) => {
        const antes = parseInt(el.textContent.replace(/\D/g, ""), 10);
        el.dataset.contar = String(n);
        contarHasta(el, n, isFinite(antes) ? antes : n);
      });
    }
    function recibir(elt) {
      contador(parseInt(elt.dataset.pendientes || "0", 10));
      const nuevos = $$("li[data-evento]", elt);
      if (!nuevos.length) { primera = false; return; }
      nuevos.forEach((li) => {
        [lista, panelDash].forEach((dest) => {
          if (!dest || dest.querySelector(`[data-evento="${li.dataset.evento}"]`)) return;
          const vacio = dest.querySelector("[data-vacio], .tenue-3");
          if (vacio && dest === lista) vacio.remove();
          if (vacio && dest === panelDash) vacio.remove();
          const copia = li.cloneNode(true); copia.classList.add("nuevo");
          dest.insertBefore(copia, dest.firstChild);
          while (dest.children.length > 15) dest.lastElementChild.remove();
          tiemposRelativos(copia);
        });
      });
      if (!primera) {
        nuevos.slice(-3).forEach((li, i) => setTimeout(() => toast({ tipo: "actividad", titulo: li.dataset.titulo,
          texto: li.dataset.detalle || (li.dataset.url ? "Abrir" : ""), url: li.dataset.url || null, duracion: 7000,
          sonido: i === 0 }), i * 350));
        if (boton && panel && panel.hidden) boton.classList.add("con-nuevo");
      }
      primera = false;
    }
    return { recibir };
  })();

  // ---------------------------------------------------------------- bandeja: casos nuevos en el sondeo
  const Bandeja = (() => {
    let url = null, conocidos = null;
    function ids(elt) { return new Set($$("tr[data-caso]", elt).map((tr) => tr.dataset.caso)); }
    function recibir(elt) {
      const actual = elt.getAttribute("hx-get");
      const set = ids(elt);
      if (conocidos && actual === url) {
        const nuevos = [...set].filter((x) => !conocidos.has(x));
        nuevos.forEach((id) => { const tr = elt.querySelector(`tr[data-caso="${id}"]`); if (tr) tr.classList.add("recien"); });
        if (nuevos.length) toast({ tipo: "actividad", titulo: nuevos.length === 1 ? "Llegó un caso nuevo" : `Llegaron ${nuevos.length} casos nuevos`,
          texto: "La bandeja ya se actualizó.", duracion: 6000 });
      }
      url = actual; conocidos = set;
    }
    const inicial = $("#bandeja");
    if (inicial) recibir(inicial);
    return { recibir };
  })();

  // ---------------------------------------------------------------- imágenes: carga suave y fotos rotas
  function prepararImagenes(root) {
    $$("img.foto-carga", root).forEach((img) => {
      if (img.dataset.preparada) return;
      img.dataset.preparada = "1";
      const ok = () => { img.classList.add("cargada"); const m = img.closest(".marco-mini"); if (m) m.classList.add("con-foto"); };
      const mal = () => {
        img.classList.add("cargada");
        const m = img.closest(".marco-mini, .galeria a, .papelera-foto");
        if (m && !m.querySelector(".foto-rota")) { const r = document.createElement("span"); r.className = "foto-rota"; r.title = "La foto no cargó"; r.appendChild(icono("imagen")); m.appendChild(r); m.classList.add("con-foto"); }
        reportar("foto", "Una foto no cargó (revisa Cloudinary: transformaciones «miniatura» y «revision»)", img.currentSrc ? img.currentSrc.split("?")[0].slice(0, 160) : "");
      };
      if (img.complete) { if (img.naturalWidth) ok(); else mal(); } else { img.addEventListener("load", ok, { once: true }); img.addEventListener("error", mal, { once: true }); }
    });
  }

  // ---------------------------------------------------------------- tiempos relativos y contadores animados
  const rtf = window.Intl && Intl.RelativeTimeFormat ? new Intl.RelativeTimeFormat("es-PE", { numeric: "auto" }) : null;
  function relativo(fecha) {
    const s = (fecha.getTime() - Date.now()) / 1000;
    const abs = Math.abs(s);
    if (!rtf) return fecha.toLocaleString("es-PE");
    if (abs < 45) return "hace un momento";
    if (abs < 3600) return rtf.format(Math.round(s / 60), "minute");
    if (abs < 86400) return rtf.format(Math.round(s / 3600), "hour");
    if (abs < 86400 * 30) return rtf.format(Math.round(s / 86400), "day");
    return fecha.toLocaleDateString("es-PE");
  }
  function tiemposRelativos(root) {
    $$("time[data-relativo]", root).forEach((t) => {
      const f = new Date(t.getAttribute("datetime"));
      if (isNaN(f)) return;
      if (!t.title) t.title = t.textContent;
      t.textContent = relativo(f);
    });
  }
  setInterval(() => tiemposRelativos(document), 30000);

  function contarHasta(el, hasta, desde) {  // v1.5: también anima los cambios en vivo y cancela un conteo anterior
    const fin = hasta === undefined ? parseInt(el.dataset.contar, 10) : hasta;
    if (!isFinite(fin) || fin < 0) return;
    const fmt = new Intl.NumberFormat("es-PE"), ini = desde === undefined ? 0 : desde;
    cancelAnimationFrame(el._conteo || 0);
    if (reducido || fin === ini) { el.textContent = fmt.format(fin); return; }
    const dur = Math.min(1100, 420 + Math.abs(fin - ini) * 6), t0 = performance.now();
    const paso = (t) => {
      const p = Math.min(1, (t - t0) / dur);
      el.textContent = fmt.format(Math.round(ini + (fin - ini) * (1 - Math.pow(1 - p, 3))));
      if (p < 1) el._conteo = requestAnimationFrame(paso);
    };
    el.textContent = fmt.format(ini);
    el._conteo = requestAnimationFrame(paso);
  }

  // ---------------------------------------------------------------- formularios: contraseñas, cuentas demo, contador
  document.addEventListener("click", (e) => {
    const b = e.target.closest("button[data-mostrar]");
    if (b) {
      const input = document.getElementById(b.dataset.mostrar);
      if (!input) return;
      const ver = input.type === "password";
      input.type = ver ? "text" : "password";
      b.textContent = ver ? "Ocultar" : "Mostrar";
      b.setAttribute("aria-pressed", ver ? "true" : "false");
      input.focus();
      return;
    }
    const cuenta = e.target.closest("button[data-cuenta]");
    if (cuenta) {
      const email = $("#id_email"), clave = $("#id_password");
      if (email && clave) {
        email.value = cuenta.dataset.cuenta; clave.value = cuenta.dataset.clave;
        [email, clave].forEach((x) => { x.animate && x.animate([{ boxShadow: "0 0 0 4px rgba(141,198,63,.6)" }, { boxShadow: "0 0 0 0 rgba(141,198,63,0)" }], { duration: 700 }); });
        const enviar = $("#form-ingreso button[type=submit]");
        if (enviar) enviar.focus();
      }
    }
  });
  function contadores(root) {
    $$("[data-contador-de]", root).forEach((c) => {
      const input = document.getElementById(c.dataset.contadorDe);
      if (!input || input.dataset.contado) return;
      input.dataset.contado = "1";
      const max = parseInt(c.dataset.max || "0", 10);
      const pintar = () => { c.textContent = `${input.value.length} / ${max}`; c.style.color = input.value.length > max ? "var(--conf-fg)" : ""; };
      input.addEventListener("input", pintar); pintar();
    });
  }
  document.addEventListener("riachuelo:panel", () => contadores(document));

  const requisitos = $("#requisitos");
  if (requisitos) {
    const p1 = $("#id_new_password1"), p2 = $("#id_new_password2");
    const reglas = {
      largo: (v) => v.length >= 8,
      letras: (v) => /[A-Za-zÁÉÍÓÚÑáéíóúñ]/.test(v) && /\d/.test(v),
      espacios: (v) => v.length > 0 && v.trim() === v,
      iguales: (v, w) => v.length > 0 && v === w,
    };
    const pintar = () => {
      $$("li[data-regla]", requisitos).forEach((li) => {
        const ok = reglas[li.dataset.regla](p1.value, p2.value);
        if (ok && !li.classList.contains("cumple")) Sonidos.play("toggle");
        li.classList.toggle("cumple", ok);
      });
    };
    [p1, p2].forEach((x) => x && x.addEventListener("input", pintar));
  }

  // ---------------------------------------------------------------- v1.1: alta de cuentas (Usuarios → Nueva cuenta)
  // Con «App móvil» se ocultan y desmarcan los roles de la web: el operador de campo va solo (ADR-W-005).
  // Sin JavaScript el formulario funciona igual y el servidor valida la combinación.
  function tipoCuenta(root) {
    $$("[data-tipo-cuenta]", root).forEach((form) => {
      if (form.dataset.tipoListo) return;
      form.dataset.tipoListo = "1";
      const roles = $("[data-solo-web]", form);
      const pintar = () => {
        const elegido = $("input[name=tipo]:checked", form);
        const app = !!elegido && elegido.value === "APP";
        if (!roles) return;
        roles.hidden = app;
        if (app) $$("input[name=roles]", roles).forEach((c) => { c.checked = false; });
      };
      form.addEventListener("change", (e) => { if (e.target.name === "tipo") pintar(); });  // el sonido ya lo pone el oyente global
      pintar();
    });
  }

  // ---------------------------------------------------------------- v1.2: catálogos (vista previa de altas y divisiones)
  // Solo informa; las reglas y los rangos definitivos los calcula el servidor (campo/services.py).
  function vistasCatalogo(root) {
    $$("[data-vista-hileras]", root).forEach((form) => {
      if (form.dataset.vistaLista) return;
      form.dataset.vistaLista = "1";
      const salida = $("[data-vista]", form);
      const pintar = () => {
        const d = parseInt($("input[name=desde]", form).value, 10), h = parseInt($("input[name=hasta]", form).value, 10);
        const p = parseInt($("input[name=plantas]", form).value, 10);
        // v1.4 (ADR-W-010): largo en metros, plantas calculadas y cantidad fija de segmentos por hilera.
        const campoLargo = $("input[name=largo_m]", form), l = campoLargo ? parseInt(campoLargo.value, 10) : NaN;
        const dist = parseFloat(form.dataset.distancia) || 1.5, nseg = parseInt(form.dataset.segmentos, 10) || 10;
        const plantas = p >= 1 ? p : (l >= 1 ? Math.max(1, Math.round(l / dist)) : NaN);
        const division = ($("input[name=division]:checked", form) || {}).value;
        if (!salida) return;
        if (!(d >= 1) || !(h >= d)) { salida.textContent = ""; return; }
        const n = h - d + 1;
        let texto = `Se crearán hasta ${n} hilera(s), de la ${d} a la ${h}`;
        if (plantas >= 1) texto += `, con ${plantas} plantas` + (l >= 1 ? ` (≈${l} m)` : "") + " cada una";
        if (division === "estandar") {
          const partes = plantas >= 1 ? Math.min(nseg, plantas) : nseg;
          texto += `, ${partes} segmentos por hilera` + (l >= 1 ? ` de ≈${Math.round(l / partes)} m` : "") + " y sus marcadores.";
        } else if (division === "completa") {
          texto += ", con su segmento completo y marcadores de inicio y fin.";
        } else texto += ".";
        salida.textContent = texto;
      };
      form.addEventListener("input", pintar); form.addEventListener("change", pintar); pintar();
    });
    $$("[data-vista-division]", root).forEach((form) => {
      if (form.dataset.vistaLista) return;
      form.dataset.vistaLista = "1";
      const salida = $("[data-vista]", form), plantas = parseInt(form.dataset.plantas, 10);
      const pintar = () => {
        const modo = ($("input[name=modo]:checked", form) || {}).value;
        const v = parseInt($("input[name=valor]", form).value, 10);
        if (!salida) return;
        if (!(v >= 1) || !(plantas >= 1)) { salida.textContent = ""; return; }
        const rangos = [];
        if (modo === "cada") {
          for (let i = 1; i <= plantas; i += v) rangos.push([i, Math.min(i + v - 1, plantas)]);
        } else {
          const partes = Math.min(v, plantas), base = Math.floor(plantas / partes), resto = plantas % partes;
          let ini = 1;
          for (let i = 0; i < partes; i++) { const largo = base + (i < resto ? 1 : 0); rangos.push([ini, ini + largo - 1]); ini += largo; }
        }
        const lista = rangos.slice(0, 8).map((r) => `${r[0]}–${r[1]}`).join(", ") + (rangos.length > 8 ? "…" : "");
        const maximo = parseInt(form.dataset.segmentos, 10) || rangos.length;  // v1.4: cantidad fija por hilera
        salida.textContent = rangos.length > maximo
          ? `Saldrían ${rangos.length} segmentos; el máximo por hilera es ${maximo}.`
          : `Quedarán ${rangos.length} segmento(s): ${lista}.`;
      };
      form.addEventListener("input", pintar); form.addEventListener("change", pintar); pintar();
    });
  }

  // ---------------------------------------------------------------- atajos globales
  document.addEventListener("keydown", (e) => {
    const escribiendo = ["INPUT", "TEXTAREA", "SELECT"].includes(document.activeElement && document.activeElement.tagName);
    if (escribiendo || e.ctrlKey || e.metaKey || e.altKey) return;
    if (e.key === "?") {
      e.preventDefault();
      document.dispatchEvent(new CustomEvent("riachuelo:atajos"));
    }
  });
  document.addEventListener("click", (e) => { if (e.target.closest("[data-atajos]")) document.dispatchEvent(new CustomEvent("riachuelo:atajos")); });
  document.addEventListener("riachuelo:atajos", () => {
    const enCaso = !!$("#visor");
    confirmar({ titulo: "Atajos de teclado", peligro: false, aceptar: "Entendido", soloAceptar: true,
      texto: enCaso ? "C confirmar · D descartar · I evidencia insuficiente · Ctrl+Enter guardar · B mostrar u ocultar cajas · + / − zoom · 0 ajustar · F pantalla completa · ? esta ayuda"
        : "? esta ayuda · En un caso: C, D, I para elegir la decisión y Ctrl+Enter para guardar." });
  });

  // ---------------------------------------------------------------- v1.6: «Usar este chat» en Destinatarios
  document.addEventListener("click", (e) => {
    const b = e.target.closest("[data-usar-chat]");
    if (!b) return;
    const form = $("#form-destinatario");
    const chat = form && form.querySelector("[name=telegram_chat_id]");
    if (!chat) return;
    chat.value = b.dataset.usarChat;
    const nombre = form.querySelector("[name=full_name]");
    if (nombre && !nombre.value.trim() && b.dataset.nombreChat && b.dataset.nombreChat !== "—") nombre.value = b.dataset.nombreChat;
    const optIn = form.querySelector("[name=opt_in]");
    form.classList.add("resaltado");
    setTimeout(() => form.classList.remove("resaltado"), 1600);
    form.scrollIntoView({ behavior: matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth", block: "start" });
    (optIn && !optIn.checked ? optIn : chat).focus({ preventScroll: true });
    toast({ tipo: "success", titulo: "Chat copiado al formulario", texto: "Completa la función y los lotes, marca «Aceptó recibir avisos» y pulsa Guardar." });
  });

  // ---------------------------------------------------------------- arranque
  function iniciar() {
    Sonidos.pintar();
    pintarRedLogin();
    mensajesAToasts(document);
    prepararImagenes(document);
    tiemposRelativos(document);
    contadores(document);
    tipoCuenta(document);
    vistasCatalogo(document);
    if ("IntersectionObserver" in window) {
      const io = new IntersectionObserver((entradas) => entradas.forEach((en) => { if (en.isIntersecting) { contarHasta(en.target); io.unobserve(en.target); } }), { threshold: 0.4 });
      $$("[data-contar]").forEach((el) => io.observe(el));
    }
    setTimeout(() => body.classList.remove("entrada"), 1100);
    const splash = $("#splash");
    if (splash) {
      const t0 = performance.now();
      const ocultar = () => setTimeout(() => { splash.classList.add("fuera"); setTimeout(() => splash.remove(), 600); },
        Math.max(0, 900 - (performance.now() - t0)));
      if (document.readyState === "complete") ocultar(); else window.addEventListener("load", ocultar, { once: true });
      setTimeout(() => splash.classList.add("fuera"), 3500);
    }
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", iniciar); else iniciar();
})();
