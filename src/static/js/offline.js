/**
 * Offline lista — patrón Pescio (última página en IndexedDB).
 */
(function () {
  const DB_NAME = "asistente_offline";
  const DB_VER = 1;
  const STORE = "list_cache";
  const CACHE_KEY = "tareas_list";

  function openDb() {
    return new Promise((resolve, reject) => {
      const req = indexedDB.open(DB_NAME, DB_VER);
      req.onupgradeneeded = () => {
        const db = req.result;
        if (!db.objectStoreNames.contains(STORE)) {
          db.createObjectStore(STORE, { keyPath: "key" });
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

  function setOfflineUi(offline, meta) {
    const banner = document.getElementById("offline-banner");
    if (banner) {
      if (offline) {
        const when = meta?.syncedAt ? ` (última sync: ${new Date(meta.syncedAt).toLocaleString()})` : "";
        banner.textContent =
          "Sin conexión — mostrando la última lista sincronizada" + when + ". Reconectá para crear o paginar.";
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
    const nueva = document.getElementById("btn-nueva");
    if (nueva) nueva.disabled = offline;
    const pageSize = document.getElementById("page-size");
    if (pageSize) pageSize.disabled = offline;
    document.querySelectorAll("[data-testid=pagination-bar] button").forEach((btn) => {
      btn.disabled = offline || btn.disabled;
    });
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

  function registerSw() {
    if (!("serviceWorker" in navigator)) return;
    navigator.serviceWorker.register("/sw.js").catch(() => {});
  }

  document.addEventListener("DOMContentLoaded", async () => {
    registerSw();
    const online = await pingOnline();
    if (!online) {
      await restoreListIfOffline();
    } else {
      await captureListPanel();
    }
    setInterval(pingOnline, 15000);
  });

  window.addEventListener("online", () => {
    pingOnline().then((ok) => {
      if (ok) window.location.reload();
    });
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
    if (!navigator.onLine) {
      evt.preventDefault();
      restoreListIfOffline();
    }
  });
})();
