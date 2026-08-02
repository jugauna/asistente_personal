/**
 * Offline lista + outbox + detalle — patrón Pescio.
 */
(function () {
  const DB_NAME = "asistente_offline";
  const DB_VER = 3;
  const STORE = "list_cache";
  const OUTBOX = "outbox";
  const DETAIL = "tarea_cache";
  const CACHE_KEY = "tareas_list";

  function openDb() {
    return new Promise((resolve, reject) => {
      const req = indexedDB.open(DB_NAME, DB_VER);
      req.onupgradeneeded = () => {
        const db = req.result;
        if (!db.objectStoreNames.contains(STORE)) {
          db.createObjectStore(STORE, { keyPath: "key" });
        }
        if (!db.objectStoreNames.contains(OUTBOX)) {
          db.createObjectStore(OUTBOX, { keyPath: "id", autoIncrement: true });
        }
        if (!db.objectStoreNames.contains(DETAIL)) {
          db.createObjectStore(DETAIL, { keyPath: "id" });
        }
      };
      req.onsuccess = () => resolve(req.result);
      req.onerror = () => reject(req.error);
    });
  }

  async function saveListSnapshot(payload) {
    const db = await openDb();
    return new Promise((resolve, reject) => {
      const tx = db.transaction(STORE, "readwrite");
      tx.objectStore(STORE).put({ key: CACHE_KEY, ...payload, syncedAt: new Date().toISOString() });
      tx.oncomplete = () => resolve();
      tx.onerror = () => reject(tx.error);
    });
  }

  async function getListSnapshot() {
    const db = await openDb();
    return new Promise((resolve, reject) => {
      const tx = db.transaction(STORE, "readonly");
      const req = tx.objectStore(STORE).get(CACHE_KEY);
      req.onsuccess = () => resolve(req.result || null);
      req.onerror = () => reject(req.error);
    });
  }

  async function saveTareaDetail(payload) {
    const db = await openDb();
    return new Promise((resolve, reject) => {
      const tx = db.transaction(DETAIL, "readwrite");
      tx.objectStore(DETAIL).put({ ...payload, syncedAt: new Date().toISOString() });
      tx.oncomplete = () => resolve();
      tx.onerror = () => reject(tx.error);
    });
  }

  async function getTareaDetail(id) {
    const db = await openDb();
    return new Promise((resolve, reject) => {
      const tx = db.transaction(DETAIL, "readonly");
      const req = tx.objectStore(DETAIL).get(String(id));
      req.onsuccess = () => resolve(req.result || null);
      req.onerror = () => reject(req.error);
    });
  }

  async function enqueueOutbox(entry) {
    const db = await openDb();
    return new Promise((resolve, reject) => {
      const tx = db.transaction(OUTBOX, "readwrite");
      const req = tx.objectStore(OUTBOX).add({
        ...entry,
        createdAt: new Date().toISOString(),
      });
      req.onsuccess = () => resolve(req.result);
      tx.onerror = () => reject(tx.error);
    });
  }

  async function listOutbox() {
    const db = await openDb();
    return new Promise((resolve, reject) => {
      const tx = db.transaction(OUTBOX, "readonly");
      const req = tx.objectStore(OUTBOX).getAll();
      req.onsuccess = () => {
        const rows = req.result || [];
        rows.sort((a, b) => (a.id || 0) - (b.id || 0));
        resolve(rows);
      };
      req.onerror = () => reject(req.error);
    });
  }

  async function outboxCount() {
    const db = await openDb();
    return new Promise((resolve, reject) => {
      const tx = db.transaction(OUTBOX, "readonly");
      const req = tx.objectStore(OUTBOX).count();
      req.onsuccess = () => resolve(req.result || 0);
      req.onerror = () => reject(req.error);
    });
  }

  async function deleteOutbox(id) {
    const db = await openDb();
    return new Promise((resolve, reject) => {
      const tx = db.transaction(OUTBOX, "readwrite");
      tx.objectStore(OUTBOX).delete(id);
      tx.oncomplete = () => resolve();
      tx.onerror = () => reject(tx.error);
    });
  }

  async function flushOutbox() {
    const entries = await listOutbox();
    for (const entry of entries) {
      const res = await fetch(entry.url, {
        method: entry.method,
        credentials: "include",
        headers: { "Content-Type": "application/json" },
        body: entry.body != null ? JSON.stringify(entry.body) : undefined,
        cache: "no-store",
      });
      if (!res.ok) {
        throw new Error("Outbox sync failed: " + entry.url + " (" + res.status + ")");
      }
      await deleteOutbox(entry.id);
    }
    await updateOutboxUi();
  }

  async function updateOutboxUi() {
    const entries = await listOutbox();
    const n = entries.length;
    const panel = document.getElementById("outbox-panel");
    const summary = document.getElementById("outbox-count");
    const list = document.getElementById("outbox-summary");
    if (!panel || !summary || !list) return n;

    if (n === 0) {
      panel.hidden = true;
      list.innerHTML = "";
      return 0;
    }

    summary.textContent =
      n + " pendiente" + (n === 1 ? "" : "s") + " de sincronizar";
    list.innerHTML = entries.map((e) => "<li>" + escapeHtml(summarizeOutboxEntry(e)) + "</li>").join("");
    panel.hidden = false;
    return n;
  }

  function summarizeOutboxEntry(entry) {
    const kind = entry.kind || "";
    const body = entry.body || {};
    if (kind === "create") {
      const title = body.title || entry.label || "Sin título";
      return "Nueva · " + truncate(title, 60);
    }
    if (kind === "done" || kind === "status") {
      const id = String(entry.url || "").match(/\/tareas\/(\d+)/);
      const tid = id ? id[1] : null;
      const st = body.status || (kind === "done" ? "DONE" : "");
      const title =
        entry.label && !String(entry.label).startsWith("DONE")
          ? entry.label
          : tid
            ? "tarea #" + tid
            : "tarea";
      return statusLabel(st) + " · " + truncate(title, 50);
    }
    if (kind === "comment") {
      const id = String(entry.url || "").match(/\/tareas\/(\d+)/);
      const tid = id ? id[1] : null;
      const excerpt = truncate(body.body || entry.label || "", 50);
      return "Comentario" + (tid ? " en #" + tid : "") + " · " + (excerpt || "(vacío)");
    }
    return truncate(entry.label || entry.url || "Acción pendiente", 70);
  }

  function truncate(text, max) {
    const s = String(text || "").trim();
    if (s.length <= max) return s;
    return s.slice(0, max - 1) + "…";
  }

  function reprocessHtmx(root) {
    if (root && window.htmx && typeof window.htmx.process === "function") {
      window.htmx.process(root);
    }
  }

  function setOfflineUi(offline, meta) {
    const banner = document.getElementById("offline-banner");
    if (banner) {
      if (offline) {
        const when = meta?.syncedAt ? " (última sync: " + new Date(meta.syncedAt).toLocaleString() + ")" : "";
        banner.textContent =
          "Sin conexión — mostrando la última lista sincronizada" +
          when +
          ". Podés abrir tareas vistas, crear, marcar hecha o comentar; se sync al reconectar.";
        banner.hidden = false;
      } else {
        banner.hidden = true;
      }
    }
    document.body.classList.toggle("is-offline", offline);
    const filters = document.getElementById("filters");
    if (filters) {
      filters.querySelectorAll("input, select, button").forEach((el) => {
        el.disabled = offline;
      });
    }
    const pageSize = document.getElementById("page-size");
    if (pageSize) pageSize.disabled = offline;
    document.querySelectorAll("[data-testid=pagination-bar] button").forEach((btn) => {
      if (offline) btn.disabled = true;
    });
    updateOutboxUi();
  }

  async function captureListPanel() {
    const panel = document.getElementById("tarea-panel");
    if (!panel) return;
    const limit = document.getElementById("filter-limit")?.value || "10";
    const metaEl = document.querySelector("[data-testid=pagination-meta]");
    await saveListSnapshot({
      html: panel.innerHTML,
      limit,
      metaText: metaEl ? metaEl.textContent.trim() : "",
    });
  }

  async function captureDetailPage() {
    const root = document.getElementById("tarea-detalle");
    if (!root || !navigator.onLine) return;
    const id = root.dataset.tareaId;
    if (!id) return;
    const desc = document.querySelector("[data-testid=tarea-description]");
    const comentarios = document.querySelector("[data-testid=comentarios]");
    await saveTareaDetail({
      id: String(id),
      title: root.dataset.title || document.querySelector("h1.font-display")?.textContent?.trim() || "",
      status: root.dataset.status || "PENDING",
      priority: root.dataset.priority || "P3_LOW",
      due: root.dataset.due || "",
      description: desc ? desc.textContent : "",
      comentariosHtml: comentarios ? comentarios.innerHTML : "",
    });
  }

  async function restoreListIfOffline() {
    if (navigator.onLine) {
      setOfflineUi(false);
      return false;
    }
    const snap = await getListSnapshot();
    setOfflineUi(true, snap);
    hideOfflineDetalle();
    const panel = document.getElementById("tarea-panel");
    if (panel && snap?.html) {
      panel.innerHTML = snap.html;
      reprocessHtmx(panel);
      return true;
    }
    if (panel) {
      panel.innerHTML =
        '<p class="rounded-xl border border-dashed border-ink/20 bg-white/40 px-4 py-10 text-center text-sm text-ink/60">Sin datos offline. Abrí la app con conexión al menos una vez.</p>';
    }
    return false;
  }

  function parseTags(raw) {
    if (!raw || !String(raw).trim()) return [];
    return String(raw)
      .split(",")
      .map((t) => t.trim())
      .filter(Boolean);
  }

  function dueToIso(raw) {
    if (!raw || !String(raw).trim()) return null;
    const d = new Date(raw);
    if (Number.isNaN(d.getTime())) return null;
    return d.toISOString();
  }

  function priorityLabel(p) {
    const map = {
      P1_HIGH: "Alta",
      P3_LOW: "Baja",
      P2_MEDIUM: "Baja",
    };
    return map[p] || p;
  }

  function statusLabel(s) {
    const map = {
      PENDING: "Pendiente",
      IN_PROGRESS: "En curso",
      DONE: "Realizada",
      BLOCKED: "Pendiente",
    };
    return map[s] || s;
  }

  function prependLocalDraft(body) {
    const panel = document.getElementById("tarea-panel");
    if (!panel) return;
    let list = panel.querySelector('[data-testid="tarea-list"]');
    if (!list) {
      list = document.createElement("section");
      list.setAttribute("aria-label", "Lista de tareas");
      list.className = "space-y-2";
      list.dataset.testid = "tarea-list";
      panel.innerHTML = "";
      panel.appendChild(list);
    }
    const empty = list.querySelector('[data-testid="empty-tareas"]');
    if (empty) empty.remove();
    const dueText = body.due_date ? " · " + String(body.due_date).slice(0, 16) : "";
    const article = document.createElement("article");
    article.className =
      "rounded-2xl border border-dashed border-brand/40 bg-brandsoft p-4 shadow-card";
    article.dataset.localDraft = "1";
    article.innerHTML =
      '<div class="mb-2 flex items-start justify-between gap-3">' +
      '<h3 class="truncate text-sm font-bold text-ink">' +
      escapeHtml(body.title) +
      "</h3>" +
      '<span class="shrink-0 rounded-full bg-chip px-2.5 py-1 text-[10px] font-bold uppercase text-white">Pendiente</span></div>' +
      '<p class="mb-3 text-xs font-semibold text-brand">Pendiente de sincronizar</p>' +
      '<p class="text-xs text-muted">Prioridad · ' +
      escapeHtml(priorityLabel(body.priority || "P3_LOW")) +
      dueText +
      "</p>";
    list.insertBefore(article, list.firstChild);
    reprocessHtmx(panel);
  }

  function escapeHtml(s) {
    return String(s)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  function markDoneOptimistic(tareaId) {
    const id = String(tareaId);
    document.querySelectorAll('a[href="/tareas/' + id + '"] h3').forEach((h) => {
      h.classList.add("line-through", "opacity-60");
    });
    document.querySelectorAll('a[href="/tareas/' + id + '"]').forEach((a) => {
      const badge = a.querySelector("span.bg-chip, .bg-chip");
      if (badge) badge.textContent = "Realizada";
      a.classList.remove("bg-statuspending", "bg-statuscurso", "bg-card");
      a.classList.add("bg-statusdone", "opacity-90");
    });
    const title = document.querySelector("h1.font-display");
    if (title && (location.pathname === "/tareas/" + id || document.getElementById("offline-detalle"))) {
      title.classList.add("line-through", "opacity-60");
      document.querySelector('form[action="/tareas/' + id + '/done"]')?.remove();
      document.getElementById("btn-edit-title")?.remove();
      document.getElementById("title-edit")?.remove();
      const offlineDone = document.querySelector("#offline-detalle [data-offline-done]");
      offlineDone?.remove();
    }
    captureListPanel();
  }

  function appendCommentOptimistic(tareaId, body) {
    const onDetail =
      location.pathname === "/tareas/" + String(tareaId) ||
      document.getElementById("offline-detalle")?.dataset.tareaId === String(tareaId);
    if (!onDetail) return;
    const section = document.querySelector('[data-testid="comentarios"]');
    if (!section) return;
    section.querySelectorAll("p").forEach((p) => {
      if (p.textContent && p.textContent.includes("Todavía no hay")) p.remove();
    });
    const article = document.createElement("article");
    article.className = "rounded-xl border border-dashed border-accent/40 bg-accent/5 p-3 text-sm";
    article.innerHTML =
      '<p class="text-[11px] text-accent">Pendiente de sincronizar</p>' +
      '<p class="mt-1 whitespace-pre-wrap">' +
      escapeHtml(body) +
      "</p>";
    section.appendChild(article);
  }

  function hideOfflineDetalle() {
    document.getElementById("offline-detalle")?.remove();
    const filters = document.getElementById("filters");
    if (filters) filters.hidden = false;
    const panel = document.getElementById("tarea-panel");
    if (panel) panel.hidden = false;
    const pagination = document.querySelector("[data-testid=pagination-bar]");
    if (pagination) pagination.hidden = false;
    const btn = document.getElementById("btn-nueva");
    if (btn) btn.hidden = false;
  }

  async function openTareaOffline(id, article) {
    const snap = await getTareaDetail(id);
    let title = snap?.title;
    let status = snap?.status || "PENDING";
    let priority = snap?.priority || "P3_LOW";
    let due = snap?.due || "";
    let description = snap?.description || "";
    let comentariosHtml = snap?.comentariosHtml || "";

    if (!title && article) {
      title = article.querySelector("h3")?.textContent?.trim() || "Tarea #" + id;
      const badges = article.querySelectorAll(".uppercase span, p.uppercase span");
      // best-effort from list card text
      const cardText = article.textContent || "";
      if (cardText.includes("Realizada") || cardText.includes("Hecha") || article.querySelector("h3.line-through")) status = "DONE";
    }
    title = title || "Tarea #" + id;

    const outbox = await listOutbox();
    const pendingDone = outbox.some(
      (e) =>
        (e.kind === "done" || (e.kind === "status" && e.body?.status === "DONE")) &&
        String(e.url || "").includes("/tareas/" + id + "/")
    );
    if (pendingDone) status = "DONE";

    const pendingComments = outbox.filter(
      (e) => e.kind === "comment" && String(e.url || "").includes("/tareas/" + id + "/")
    );

    if (!comentariosHtml) {
      comentariosHtml = '<p class="text-sm text-ink/50">Todavía no hay comentarios.</p>';
    }
    for (const entry of pendingComments) {
      const body = entry.body?.body || entry.label || "";
      comentariosHtml +=
        '<article class="rounded-xl border border-dashed border-accent/40 bg-accent/5 p-3 text-sm">' +
        '<p class="text-[11px] text-accent">Pendiente de sincronizar</p>' +
        '<p class="mt-1 whitespace-pre-wrap">' +
        escapeHtml(body) +
        "</p></article>";
    }

    const filters = document.getElementById("filters");
    const panel = document.getElementById("tarea-panel");
    const pagination = document.querySelector("[data-testid=pagination-bar]");
    if (filters) filters.hidden = true;
    if (panel) panel.hidden = true;
    if (pagination) pagination.hidden = true;
    document.getElementById("btn-nueva")?.setAttribute("hidden", "");

    let view = document.getElementById("offline-detalle");
    if (!view) {
      view = document.createElement("div");
      view.id = "offline-detalle";
      const main = document.querySelector("main") || document.body;
      main.parentNode.insertBefore(view, main.nextSibling);
    }
    view.dataset.tareaId = String(id);
    view.hidden = false;

    const doneBlock =
      '<div class="mt-4 grid grid-cols-3 gap-2" data-offline-status>' +
      ["PENDING", "IN_PROGRESS", "DONE"]
        .map(function (st) {
          const active = status === st;
          return (
            '<button type="button" class="rounded-full px-2 py-2 text-[11px] font-bold ' +
            (active ? "bg-cta text-white" : "bg-paper text-ink") +
            '" data-offline-status-btn="' +
            id +
            '" data-status="' +
            st +
            '">' +
            escapeHtml(statusLabel(st)) +
            "</button>"
          );
        })
        .join("") +
      "</div>";

    view.innerHTML =
      '<div class="px-4 pt-4 pb-10 md:px-8 max-w-3xl mx-auto">' +
      '<button type="button" class="text-xs text-accent" data-offline-back>← Volver</button>' +
      '<h1 class="font-display text-2xl md:text-4xl mt-2 ' +
      (status === "DONE" ? "line-through opacity-60" : "") +
      '">' +
      escapeHtml(title) +
      "</h1>" +
      '<p class="mt-2 flex flex-wrap gap-1.5 text-[11px] uppercase tracking-wide text-ink/55">' +
      '<span class="rounded bg-ink/5 px-1.5 py-0.5">' +
      escapeHtml(statusLabel(status)) +
      "</span>" +
      '<span class="rounded bg-accent/10 px-1.5 py-0.5 text-accent">' +
      escapeHtml(priorityLabel(priority)) +
      "</span>" +
      (due
        ? '<span class="rounded bg-warn/10 px-1.5 py-0.5 text-warn">' + escapeHtml(String(due).slice(0, 16)) + "</span>"
        : "") +
      "</p>" +
      (description
        ? '<p class="mt-3 text-sm text-ink/80 whitespace-pre-wrap">' + escapeHtml(description) + "</p>"
        : '<p class="mt-3 text-xs text-ink/45">Vista offline' +
          (snap ? "" : " (resumen desde la lista; abrí online para cachear detalle completo)") +
          ".</p>") +
      doneBlock +
      '<h2 class="font-display text-xl mt-8 mb-3">Comentarios</h2>' +
      '<section class="space-y-2 mb-6" data-testid="comentarios">' +
      comentariosHtml +
      "</section>" +
      (status === "DONE"
        ? '<p class="rounded-xl bg-white px-4 py-4 text-center text-sm text-muted" data-testid="comentarios-cerrados">Tarea realizada: no se pueden agregar más comentarios.</p>'
        : '<form class="space-y-3 rounded-xl border border-ink/10 bg-white/70 p-4" data-offline-comment="' +
          id +
          '">' +
          '<label class="block text-sm"><span class="mb-1 block font-medium">Agregar comentario</span>' +
          '<textarea name="body" rows="3" required maxlength="4000" class="w-full rounded-lg border border-ink/15 bg-white px-3 py-2.5"></textarea></label>' +
          '<button type="submit" class="rounded-xl bg-accent px-4 py-2.5 text-sm font-semibold text-white">Publicar</button>' +
          "</form>") +
      "</div>";

    history.pushState({ offlineDetalle: id }, "", "/tareas/" + id);
    await updateOutboxUi();
  }

  async function enqueueCreateFromForm(form) {
    const fd = new FormData(form);
    const title = String(fd.get("title") || "").trim();
    if (!title) return false;
    const kind = String(fd.get("kind") || "TASK");
    const body = {
      title,
      description: String(fd.get("description") || "").trim() || null,
      kind,
      priority: String(fd.get("priority") || "P3_LOW"),
      due_date: kind === "TASK" ? dueToIso(fd.get("due_date")) : null,
      tags: parseTags(fd.get("tags")),
    };
    if (kind === "REMINDER") {
      body.recurrence = String(fd.get("recurrence") || "DAILY");
      const dayRaw = String(fd.get("recurrence_day") || "").trim();
      if (dayRaw !== "") body.recurrence_day = Number(dayRaw);
      const nextDue = dueToIso(fd.get("next_due_at"));
      if (nextDue) body.next_due_at = nextDue;
    }
    await enqueueOutbox({
      kind: "create",
      method: "POST",
      url: "/api/v1/tareas",
      body,
      label: title,
    });
    prependLocalDraft(body);
    await captureListPanel();
    await updateOutboxUi();
    form.reset();
    if (typeof closeDrawer === "function") closeDrawer();
    return true;
  }

  async function enqueueStatus(tareaId, newStatus) {
    if (!tareaId || String(tareaId).startsWith("local")) return false;
    const status = String(newStatus || "PENDING");
    const titleEl = document.querySelector('a[href="/tareas/' + tareaId + '"] h3');
    const title =
      titleEl?.textContent?.trim() ||
      document.querySelector("h1.font-display")?.textContent?.trim() ||
      document.querySelector("#offline-detalle h1")?.textContent?.trim() ||
      "tarea #" + tareaId;
    await enqueueOutbox({
      kind: "status",
      method: "PATCH",
      url: "/api/v1/tareas/" + tareaId + "/status",
      body: { status },
      label: title,
    });
    if (status === "DONE") {
      markDoneOptimistic(tareaId);
      if (document.getElementById("tarea-detalle") || document.getElementById("offline-detalle")) {
        window.location.href = "/?status=PENDING";
        return true;
      }
    } else {
      const badge = document.querySelector('#offline-detalle [data-offline-status]');
      // refresh offline detail chips by reopening
      const article = document.querySelector('a[href="/tareas/' + tareaId + '"] article');
      const root = document.getElementById("tarea-detalle");
      if (root) root.dataset.status = status;
      document.querySelectorAll('a[href="/tareas/' + tareaId + '"]').forEach((a) => {
        a.classList.remove("bg-statuspending", "bg-statuscurso", "bg-statusdone", "bg-card");
        if (status === "DONE") a.classList.add("bg-statusdone", "opacity-90");
        else if (status === "IN_PROGRESS") a.classList.add("bg-statuscurso");
        else a.classList.add("bg-statuspending");
        const badge = a.querySelector(".bg-chip");
        if (badge) badge.textContent = statusLabel(status);
      });
      document.querySelectorAll('a[href="/tareas/' + tareaId + '"] .bg-chip').forEach((el) => {
        el.textContent = statusLabel(status);
      });
      document.querySelectorAll("#offline-detalle [data-offline-status-btn]").forEach((btn) => {
        const on = btn.getAttribute("data-status") === status;
        btn.className =
          "rounded-full px-2 py-2 text-[11px] font-bold " + (on ? "bg-cta text-white" : "bg-paper text-ink");
      });
      const h1 = document.querySelector("#offline-detalle h1, h1.font-display");
      if (h1 && status !== "DONE") h1.classList.remove("line-through", "opacity-60");
      void article;
      void badge;
    }
    await captureListPanel();
    await updateOutboxUi();
    return true;
  }

  async function enqueueDone(tareaId) {
    return enqueueStatus(tareaId, "DONE");
  }

  async function enqueueComment(tareaId, bodyText) {
    const cleaned = String(bodyText || "").trim();
    if (!tareaId || !cleaned) return false;
    await enqueueOutbox({
      kind: "comment",
      method: "POST",
      url: "/api/v1/tareas/" + tareaId + "/comentarios",
      body: { body: cleaned },
      label: cleaned,
    });
    appendCommentOptimistic(tareaId, cleaned);
    await updateOutboxUi();
    return true;
  }

  async function pingOnline() {
    if (!navigator.onLine) {
      setOfflineUi(true, await getListSnapshot());
      return false;
    }
    try {
      const res = await fetch("/health", { credentials: "include", cache: "no-store" });
      const ok = res.ok;
      if (ok) {
        setOfflineUi(false);
      } else {
        setOfflineUi(true, await getListSnapshot());
      }
      return ok;
    } catch {
      await restoreListIfOffline();
      return false;
    }
  }

  async function onReconnect() {
    const online = await pingOnline();
    if (!online) return;
    try {
      await flushOutbox();
    } catch (_) {
      await updateOutboxUi();
    }
    window.location.href = "/";
  }

  function registerSw() {
    if (!("serviceWorker" in navigator)) return;
    navigator.serviceWorker.register("/sw.js").catch(() => {});
  }

  function isMutationRequest(path) {
    return (
      /\/tareas\/?$/.test(path) ||
      /\/tareas\/\d+\/done/.test(path) ||
      /\/tareas\/\d+\/comentarios/.test(path) ||
      path.startsWith("/api/v1/tareas")
    );
  }

  document.addEventListener("DOMContentLoaded", async () => {
    registerSw();
    const online = await pingOnline();
    const detailMatch = location.pathname.match(/^\/tareas\/(\d+)\/?$/);

    if (!online) {
      if (detailMatch && document.getElementById("tarea-panel")) {
        // SW sirvió la lista como fallback en /tareas/:id
        await restoreListIfOffline();
        const id = detailMatch[1];
        const article = document.querySelector('a[href="/tareas/' + id + '"]')?.querySelector("article")
          || document.querySelector('a[href="/tareas/' + id + '"]')?.closest("article");
        await openTareaOffline(id, article || null);
      } else if (document.getElementById("tarea-panel")) {
        await restoreListIfOffline();
      } else if (detailMatch) {
        // Detalle cacheado por SW
        setOfflineUi(true, await getListSnapshot());
        await captureDetailPage();
      }
    } else {
      if (document.getElementById("tarea-panel")) {
        await captureListPanel();
      }
      await captureDetailPage();
      try {
        if ((await outboxCount()) > 0) {
          await flushOutbox();
          window.location.href = "/";
          return;
        }
      } catch (_) {
        await updateOutboxUi();
      }
    }
    await updateOutboxUi();
    setInterval(pingOnline, 15000);
  });

  window.addEventListener("online", () => {
    onReconnect();
  });
  window.addEventListener("offline", () => {
    restoreListIfOffline();
  });

  window.addEventListener("popstate", async () => {
    if (!navigator.onLine && document.getElementById("tarea-panel")) {
      if (location.pathname === "/" || location.pathname === "") {
        await restoreListIfOffline();
      }
    }
  });

  document.body.addEventListener("htmx:afterSwap", (evt) => {
    if (evt.detail?.target?.id === "tarea-panel" && navigator.onLine) {
      captureListPanel();
    }
  });

  document.body.addEventListener("htmx:beforeRequest", (evt) => {
    if (navigator.onLine) return;
    const path = new URL(evt.detail.requestConfig.path, location.origin).pathname;
    const elt = evt.detail.elt;

    if (elt && elt.id === "create-form") {
      evt.preventDefault();
      enqueueCreateFromForm(elt);
      return;
    }

    const doneMatch = path.match(/\/tareas\/(\d+)\/done/);
    if (doneMatch) {
      evt.preventDefault();
      enqueueDone(doneMatch[1]);
      return;
    }

    const statusApi = path.match(/\/api\/v1\/tareas\/(\d+)\/status/);
    if (statusApi) {
      evt.preventDefault();
      return;
    }

    if (isMutationRequest(path) || path.startsWith("/partials/")) {
      evt.preventDefault();
      if (path.startsWith("/partials/")) restoreListIfOffline();
    }
  });

  document.addEventListener(
    "click",
    (evt) => {
      if (navigator.onLine) return;

      const back = evt.target.closest("[data-offline-back]");
      if (back) {
        evt.preventDefault();
        hideOfflineDetalle();
        history.pushState({}, "", "/");
        restoreListIfOffline();
        return;
      }

      const statusBtn = evt.target.closest("[data-offline-status-btn]");
      if (statusBtn) {
        evt.preventDefault();
        evt.stopPropagation();
        const id = statusBtn.getAttribute("data-offline-status-btn");
        const st = statusBtn.getAttribute("data-status");
        if (id && st) enqueueStatus(id, st);
        return;
      }

      const doneBtn =
        evt.target.closest("[data-offline-done-btn]") ||
        evt.target.closest('button[hx-post*="/done"]');
      if (doneBtn) {
        evt.preventDefault();
        evt.stopPropagation();
        const fromData = doneBtn.getAttribute("data-offline-done-btn");
        const fromHx = (doneBtn.getAttribute("hx-post") || "").match(/\/tareas\/(\d+)\/done/);
        const id = fromData || (fromHx ? fromHx[1] : null);
        if (id) enqueueDone(id);
        return;
      }

      const link = evt.target.closest('a[href^="/tareas/"]');
      if (!link) return;
      const href = (link.getAttribute("href") || "").split("?")[0];
      const m = href.match(/^\/tareas\/(\d+)\/?$/);
      if (!m) return;
      if (link.closest("[data-local-draft]")) return;
      evt.preventDefault();
      evt.stopPropagation();
      openTareaOffline(m[1], link.querySelector("article") || link.closest("article"));
    },
    true
  );

  document.addEventListener(
    "submit",
    (evt) => {
      if (navigator.onLine) return;
      const form = evt.target;
      if (!(form instanceof HTMLFormElement)) return;

      if (form.id === "create-form") {
        evt.preventDefault();
        evt.stopPropagation();
        enqueueCreateFromForm(form);
        return;
      }

      const offlineComment = form.getAttribute("data-offline-comment");
      if (offlineComment) {
        evt.preventDefault();
        evt.stopPropagation();
        const body = new FormData(form).get("body");
        enqueueComment(offlineComment, body).then((ok) => {
          if (ok) form.reset();
        });
        return;
      }

      const action = form.getAttribute("action") || "";
      const statusMatch = action.match(/\/tareas\/(\d+)\/status/);
      if (statusMatch) {
        evt.preventDefault();
        evt.stopPropagation();
        const st = new FormData(form).get("status");
        enqueueStatus(statusMatch[1], st);
        return;
      }

      const doneMatch = action.match(/\/tareas\/(\d+)\/done/);
      if (doneMatch) {
        evt.preventDefault();
        evt.stopPropagation();
        enqueueDone(doneMatch[1]);
        return;
      }

      const commentMatch = action.match(/\/tareas\/(\d+)\/comentarios/);
      if (commentMatch) {
        evt.preventDefault();
        evt.stopPropagation();
        const body = new FormData(form).get("body");
        enqueueComment(commentMatch[1], body).then((ok) => {
          if (ok) form.reset();
        });
        return;
      }

      if (action.includes("/titulo")) {
        evt.preventDefault();
        evt.stopPropagation();
      }
    },
    true
  );

  window.AsistenteOffline = {
    flushOutbox,
    outboxCount,
    enqueueOutbox,
    listOutbox,
    openTareaOffline,
  };
})();
