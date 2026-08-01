/**
 * Offline lista + outbox — patrón Pescio (última página + FIFO sync).
 */
(function () {
  const DB_NAME = "asistente_offline";
  const DB_VER = 2;
  const STORE = "list_cache";
  const OUTBOX = "outbox";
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
    if (kind === "done") {
      const id = String(entry.url || "").match(/\/tareas\/(\d+)/)?.[1];
      const title = entry.label && !String(entry.label).startsWith("DONE")
        ? entry.label
        : id
          ? "tarea #" + id
          : "tarea";
      return "Hecha · " + truncate(title, 60);
    }
    if (kind === "comment") {
      const id = String(entry.url || "").match(/\/tareas\/(\d+)/)?.[1];
      const excerpt = truncate(body.body || entry.label || "", 50);
      return "Comentario" + (id ? " en #" + id : "") + " · " + (excerpt || "(vacío)");
    }
    return truncate(entry.label || entry.url || "Acción pendiente", 70);
  }

  function truncate(text, max) {
    const s = String(text || "").trim();
    if (s.length <= max) return s;
    return s.slice(0, max - 1) + "…";
  }

  function setOfflineUi(offline, meta) {
    const banner = document.getElementById("offline-banner");
    if (banner) {
      if (offline) {
        const when = meta?.syncedAt ? " (última sync: " + new Date(meta.syncedAt).toLocaleString() + ")" : "";
        banner.textContent =
          "Sin conexión — mostrando la última lista sincronizada" +
          when +
          ". Podés crear, marcar hecha o comentar; se sync al reconectar.";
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

  async function restoreListIfOffline() {
    if (navigator.onLine) {
      setOfflineUi(false);
      return false;
    }
    const snap = await getListSnapshot();
    setOfflineUi(true, snap);
    const panel = document.getElementById("tarea-panel");
    if (panel && snap?.html) {
      panel.innerHTML = snap.html;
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
      P0_CRITICAL: "Crítica",
      P1_HIGH: "Alta",
      P2_MEDIUM: "Media",
      P3_LOW: "Baja",
    };
    return map[p] || p;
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
    const due =
      body.due_date
        ? '<span class="rounded bg-warn/10 px-1.5 py-0.5 text-warn">' +
          String(body.due_date).slice(0, 16) +
          "</span>"
        : "";
    const article = document.createElement("article");
    article.className =
      "rounded-xl border border-dashed border-accent/40 bg-accent/5 p-3 shadow-sm backdrop-blur-sm";
    article.dataset.localDraft = "1";
    article.innerHTML =
      '<div class="flex items-start justify-between gap-3">' +
      '<div class="min-w-0 flex-1">' +
      '<h3 class="truncate font-semibold text-ink">' +
      escapeHtml(body.title) +
      "</h3>" +
      '<p class="mt-1.5 text-xs text-accent">Pendiente de sincronizar</p>' +
      '<p class="mt-1.5 flex flex-wrap gap-1.5 text-[11px] uppercase tracking-wide text-ink/55">' +
      '<span class="rounded bg-ink/5 px-1.5 py-0.5">Pendiente</span>' +
      '<span class="rounded bg-accent/10 px-1.5 py-0.5 text-accent">' +
      escapeHtml(priorityLabel(body.priority || "P2_MEDIUM")) +
      "</span>" +
      due +
      "</p></div></div>";
    list.insertBefore(article, list.firstChild);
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
      const article = a.closest("article");
      article?.querySelector("button")?.remove();
    });
    const title = document.querySelector("h1.font-display");
    if (title && location.pathname === "/tareas/" + id) {
      title.classList.add("line-through", "opacity-60");
      document.querySelector('form[action="/tareas/' + id + '/done"]')?.remove();
    }
  }

  function appendCommentOptimistic(tareaId, body) {
    if (location.pathname !== "/tareas/" + String(tareaId)) return;
    const section = document.querySelector('[data-testid="comentarios"]');
    if (!section) return;
    const empty = section.querySelector("p.text-ink\\/50, p.text-sm.text-ink\\/50");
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

  async function enqueueCreateFromForm(form) {
    const fd = new FormData(form);
    const title = String(fd.get("title") || "").trim();
    if (!title) return false;
    const body = {
      title,
      description: String(fd.get("description") || "").trim() || null,
      priority: String(fd.get("priority") || "P2_MEDIUM"),
      due_date: dueToIso(fd.get("due_date")),
      tags: parseTags(fd.get("tags")),
    };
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

  function extractTareaIdFromPath(path) {
    const m = String(path).match(/\/tareas\/(\d+)(?:\/|$)/);
    return m ? m[1] : null;
  }

  async function enqueueDone(tareaId) {
    if (!tareaId || String(tareaId).startsWith("local")) return false;
    const titleEl = document.querySelector('a[href="/tareas/' + tareaId + '"] h3');
    const title =
      titleEl?.textContent?.trim() ||
      document.querySelector("h1.font-display")?.textContent?.trim() ||
      "tarea #" + tareaId;
    await enqueueOutbox({
      kind: "done",
      method: "PATCH",
      url: "/api/v1/tareas/" + tareaId + "/status",
      body: { status: "DONE" },
      label: title,
    });
    markDoneOptimistic(tareaId);
    await captureListPanel();
    await updateOutboxUi();
    return true;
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
    window.location.reload();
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
    if (!online) {
      await restoreListIfOffline();
    } else {
      await captureListPanel();
      try {
        if ((await outboxCount()) > 0) {
          await flushOutbox();
          window.location.reload();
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

    if (isMutationRequest(path) || path.startsWith("/partials/")) {
      evt.preventDefault();
      if (path.startsWith("/partials/")) restoreListIfOffline();
    }
  });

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

      const action = form.getAttribute("action") || "";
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
  };
})();
