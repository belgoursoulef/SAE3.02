/**
 * main.js — DOCSEARCH controller
 *
 * Home/Results states, interactive Roman letter wave, search requests,
 * result cards, document selection panel and drag-and-drop upload.
 */

"use strict";

/* --------------------------------------------------------------------------
   Helpers & icons
   -------------------------------------------------------------------------- */
const $ = (id) => document.getElementById(id);

/** Create an element with an optional class name and text content. */
function el(tag, className = "", text = undefined) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text !== undefined) node.textContent = text;
  return node;
}

/** Wrap SVG shapes into a 24x24 outline icon. */
const icon = (shapes, size = 15, stroke = 2.1) =>
  `<svg width="${size}" height="${size}" viewBox="0 0 24 24" fill="none" stroke="currentColor" ` +
  `stroke-width="${stroke}" stroke-linecap="round" stroke-linejoin="round">${shapes}</svg>`;

const PAGE_SHAPES =
  '<path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/>';

const FORMAT_ICONS = {
  TXT: icon(`${PAGE_SHAPES}<path d="M16 13H8M16 17H8"/>`),
  HTML: icon('<polyline points="16 18 22 12 16 6"/><polyline points="8 6 2 12 8 18"/>'),
  PDF: icon(`${PAGE_SHAPES}<path d="M9 13v4M9 13h2a1.5 1.5 0 0 1 0 3H9"/>`),
  XLSX: icon('<rect x="3" y="3" width="18" height="18" rx="2"/><path d="M3 9h18M3 15h18M9 3v18M15 3v18"/>'),
  WEB: icon('<circle cx="12" cy="12" r="10"/><path d="M2 12h20M12 2a15.3 15.3 0 0 1 4 10 15.3 15.3 0 0 1-4 10 15.3 15.3 0 0 1-4-10 15.3 15.3 0 0 1 4-10z"/>'),
};
const CHECK_ICON = icon('<polyline points="20 6 9 17 4 12"/>', 12, 3.2);
const UPLOAD_EXTENSIONS = [".txt", ".html", ".pdf", ".xlsx"];

/* --------------------------------------------------------------------------
   Elements & state
   -------------------------------------------------------------------------- */
const app = $("app");
const searchBar = $("search-bar");
const searchBarContainer = $("search-bar-container");
const queryInput = $("query-input");
const clearBtn = $("clear-btn");
const progressBar = $("progress-bar");
const resultsStats = $("results-stats");
const errorBanner = $("error-banner");
const emptyState = $("empty-state");
const serpList = $("serp-list");
const docsList = $("docs-list");
const helpModal = $("help-modal");
const dropOverlay = $("drop-overlay");
const uploadToast = $("upload-toast");
const tabButtons = document.querySelectorAll(".tab-btn");

let isRegexMode = false;
let isCaseSensitive = false;
let currentFilter = "all";
let searchController = null;

let allDocuments = [];
let selectedPaths = new Set();
let documentsLoaded = false;

/* --------------------------------------------------------------------------
   Interactive Roman letter wave (home title) & search-bar light tracking
   -------------------------------------------------------------------------- */
const letters = [...document.querySelectorAll(".roman-letter")].map((node, index, all) => {
  // the last letters rest on a slight arch, like the reference video
  const edge = Math.max(0, index / (all.length - 1) - 0.72) / 0.28;
  return { node, y: 0, rot: 0, restY: -10 * edge ** 2, restRot: -9 * edge ** 2 };
});

const pointer = { x: -9999, y: -9999 };
let physicsFrame = null;
let glassFrame = null;

/** Ease every letter toward its target lift/tilt around the cursor. */
function stepLetterPhysics() {
  physicsFrame = null;
  if (!app.classList.contains("state-home")) return;

  let moving = false;
  for (const letter of letters) {
    const box = letter.node.getBoundingClientRect();
    const dx = box.left + box.width / 2 - pointer.x;
    const dy = box.top + box.height / 2 - letter.y - pointer.y;
    const influence = Math.exp(-(dx * dx) / (2 * 110 ** 2)) * Math.exp(-(dy * dy) / (2 * 165 ** 2));

    const targetY = letter.restY - 22 * influence;
    const targetRot = letter.restRot + Math.max(-16, Math.min(16, (dx / 85) * 14 * influence));
    letter.y += (targetY - letter.y) * 0.14;
    letter.rot += (targetRot - letter.rot) * 0.14;
    moving ||= Math.abs(targetY - letter.y) > 0.04 || Math.abs(targetRot - letter.rot) > 0.04;

    letter.node.style.transform =
      `translate3d(0, ${letter.y.toFixed(2)}px, 0) rotate(${letter.rot.toFixed(2)}deg)`;
  }
  if (moving) physicsFrame = requestAnimationFrame(stepLetterPhysics);
}

/** Start the letter animation if it is not already running. */
function wakeLetterPhysics() {
  if (!physicsFrame && app.classList.contains("state-home")) {
    physicsFrame = requestAnimationFrame(stepLetterPhysics);
  }
}

window.addEventListener("mousemove", (event) => {
  pointer.x = event.clientX;
  pointer.y = event.clientY;
  wakeLetterPhysics();

  if (!glassFrame) {
    glassFrame = requestAnimationFrame(() => {
      glassFrame = null;
      const box = searchBar.getBoundingClientRect();
      searchBar.style.setProperty("--glass-x", `${pointer.x - box.left}px`);
      searchBar.style.setProperty("--glass-y", `${pointer.y - box.top}px`);
    });
  }
});

window.addEventListener("mouseleave", () => {
  pointer.x = pointer.y = -9999;
  wakeLetterPhysics();
});

/* --------------------------------------------------------------------------
   Home <-> Results states
   -------------------------------------------------------------------------- */
/** Switch to the results layout and move the search bar into the top bar. */
function showResultsState() {
  if (app.classList.contains("state-results")) return;
  app.classList.replace("state-home", "state-results");
  $("search-bar-slot").appendChild(searchBarContainer);
}

/** Return to the landing page and reset the search. */
function showHomeState() {
  searchController?.abort();
  searchController = null;
  app.classList.replace("state-results", "state-home");
  document.querySelector(".home-hero").appendChild(searchBarContainer);
  queryInput.value = "";
  [clearBtn, errorBanner, emptyState, progressBar].forEach((node) => node.classList.add("hidden"));
  resultsStats.textContent = "";
  serpList.innerHTML = "";
  wakeLetterPhysics();
  queryInput.focus();
}

$("mini-logo").addEventListener("click", showHomeState);

/* --------------------------------------------------------------------------
   Search options & filter tabs
   -------------------------------------------------------------------------- */
/** Show the web-topic field only for regex searches on the Live Web tab. */
function updateTopicVisibility() {
  $("topic-container").classList.toggle("hidden", !(currentFilter === "web" && isRegexMode));
}

/** Re-run the current search; localOnly skips it while the Live Web tab is active. */
function rerunSearch(localOnly = false) {
  if (queryInput.value.trim() && !(localOnly && currentFilter === "web")) executeSearch();
}

$("regex-btn").addEventListener("click", (event) => {
  isRegexMode = !isRegexMode;
  event.currentTarget.classList.toggle("active", isRegexMode);
  updateTopicVisibility();
});

$("case-btn").addEventListener("click", (event) => {
  isCaseSensitive = !isCaseSensitive;
  event.currentTarget.classList.toggle("active", isCaseSensitive);
});

tabButtons.forEach((tab) =>
  tab.addEventListener("click", () => {
    tabButtons.forEach((other) => other.classList.toggle("active", other === tab));
    currentFilter = tab.dataset.filter;
    updateTopicVisibility();
    rerunSearch();
  })
);

queryInput.addEventListener("input", () =>
  clearBtn.classList.toggle("hidden", !queryInput.value)
);

queryInput.addEventListener("keydown", (event) => {
  if (event.key === "Enter") executeSearch();
  if (event.key === "Escape") clearBtn.click();
});

clearBtn.addEventListener("click", () => {
  queryInput.value = "";
  clearBtn.classList.add("hidden");
  queryInput.focus();
});

$("search-btn").addEventListener("click", executeSearch);

/* --------------------------------------------------------------------------
   Toast
   -------------------------------------------------------------------------- */
let toastTimer = null;

/** Show a short notification at the bottom right; isError turns the icon red. */
function showToast(title, message, isError = false) {
  $("toast-title").textContent = title;
  $("toast-message").textContent = message;
  uploadToast.classList.toggle("toast-error", isError);
  uploadToast.classList.remove("hidden");
  requestAnimationFrame(() => uploadToast.classList.add("toast-visible"));

  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => {
    uploadToast.classList.remove("toast-visible");
    setTimeout(() => uploadToast.classList.add("hidden"), 300);
  }, 4200);
}

/* --------------------------------------------------------------------------
   Result cards
   -------------------------------------------------------------------------- */
/** Return a "documents › pdf › file.pdf" style breadcrumb for a path or URL. */
function breadcrumb(reference) {
  if (!/^https?:\/\//.test(reference)) return reference.split(/[\\/]/).join(" › ");
  try {
    const url = new URL(reference);
    return [url.origin, ...url.pathname.split("/").filter(Boolean)].join(" › ");
  } catch {
    return reference;
  }
}

/** Return the site brand for web results, or the file name for local ones. */
function sourceName(item) {
  if (item.file_type !== "WEB") return item.file_name;
  try {
    const brand = new URL(item.url).hostname.replace(/^www\./, "").split(".")[0];
    return brand[0].toUpperCase() + brand.slice(1);
  } catch {
    return "Web Page";
  }
}

/** Create the round format icon; web results swap in the site favicon once loaded. */
function createFormatIcon({ file_type: type, url }) {
  const circle = el("div", `serp-icon-circle format-${type.toLowerCase()}`);
  circle.innerHTML = FORMAT_ICONS[type] || FORMAT_ICONS.WEB;

  if (type === "WEB" && url) {
    const favicon = el("img", "serp-favicon-img");
    favicon.alt = "";
    favicon.onload = () => circle.replaceChildren(favicon);
    try {
      favicon.src = `https://www.google.com/s2/favicons?domain=${new URL(url).hostname}&sz=64`;
    } catch {
      // invalid URL: keep the generic web icon
    }
  }
  return circle;
}

/** Build one result card for a search match. */
function renderSerpCard(item) {
  const card = el("article", "serp-card sanded-glass");

  const meta = el("div", "serp-meta-stack");
  meta.append(
    el("div", "serp-source-name", sourceName(item)),
    el("div", "serp-path", breadcrumb(item.url || item.relative_path))
  );
  const header = el("div", "serp-header-row");
  header.append(createFormatIcon(item), meta);
  if (item.location) header.append(el("span", "location-pill", item.location));

  const link = el("a", "", item.file_name);
  if (item.url) {
    link.href = item.url;
    link.target = "_blank";
    link.rel = "noopener noreferrer";
  } else {
    link.href = `#${encodeURIComponent(item.file_name)}`;
  }
  const title = el("h2", "serp-title");
  title.append(link);

  const snippet = el("p", "serp-snippet");
  snippet.innerHTML = item.context; // already HTML-escaped by the server, <mark> only

  card.append(header, title, snippet);
  return card;
}

/* --------------------------------------------------------------------------
   Search request
   -------------------------------------------------------------------------- */
/** Send the current query to /search and render the answer. */
async function executeSearch() {
  const query = queryInput.value.trim();
  if (!query) {
    errorBanner.textContent = "Please enter a search keyword or regex pattern.";
    errorBanner.classList.remove("hidden");
    return;
  }

  searchController?.abort();
  const controller = new AbortController();
  searchController = controller;

  showResultsState();
  errorBanner.classList.add("hidden");
  emptyState.classList.add("hidden");
  serpList.innerHTML = "";
  resultsStats.textContent = "Searching...";
  progressBar.classList.remove("hidden");

  const params = new URLSearchParams({
    q: query,
    mode: isRegexMode ? "regex" : "word",
    case_sensitive: String(isCaseSensitive),
    filter: currentFilter,
    topic: $("topic-input").value.trim(),
  });
  if (documentsLoaded && currentFilter !== "web") {
    params.set("use_selection", "true");
    selectedPaths.forEach((path) => params.append("selected", path));
  }

  try {
    const response = await fetch(`/search?${params}`, { signal: controller.signal });
    if (!response.ok) throw new Error(`Server returned HTTP ${response.status}`);
    const data = await response.json();

    if (data.error) {
      errorBanner.textContent = data.error;
      errorBanner.classList.remove("hidden");
      resultsStats.textContent = "Search encountered an issue.";
      return;
    }

    const count = data.count || 0;
    resultsStats.textContent =
      `About ${count} result${count === 1 ? "" : "s"} found in ${data.execution_time}`;
    emptyState.classList.toggle("hidden", count > 0);
    serpList.append(...data.results.map(renderSerpCard));
  } catch (error) {
    if (error.name === "AbortError") return;
    errorBanner.textContent = `Network error: ${error.message}`;
    errorBanner.classList.remove("hidden");
    resultsStats.textContent = "";
  } finally {
    if (searchController === controller) {
      searchController = null;
      progressBar.classList.add("hidden");
    }
  }
}

/* --------------------------------------------------------------------------
   Document selection panel
   -------------------------------------------------------------------------- */
/** Redraw the document list, selection counter and Select/Deselect buttons. */
function renderDocuments() {
  const total = allDocuments.length;
  const chosen = selectedPaths.size;
  $("docs-count-pill").textContent = `${chosen} / ${total} selected`;
  $("select-all-docs-btn").classList.toggle("active", total > 0 && chosen === total);
  $("deselect-all-docs-btn").classList.toggle("active", total > 0 && chosen === 0);

  docsList.replaceChildren(
    ...allDocuments.map((doc) => {
      const isSelected = selectedPaths.has(doc.relative_path);
      const row = el("button", `doc-select-item${isSelected ? " is-selected" : ""}`);
      row.type = "button";
      row.title = doc.relative_path;
      row.setAttribute("aria-pressed", String(isSelected));

      const checkbox = el("span", "doc-checkbox");
      checkbox.innerHTML = CHECK_ICON;

      const folder = doc.relative_path.split("/").slice(0, -1).join(" › ");
      const meta = el("div", "doc-select-meta");
      meta.append(el("span", "doc-select-name", doc.file_name), el("span", "doc-select-folder", folder));

      row.append(checkbox, createFormatIcon(doc), meta);
      row.addEventListener("click", () => {
        if (isSelected) selectedPaths.delete(doc.relative_path);
        else selectedPaths.add(doc.relative_path);
        renderDocuments();
        rerunSearch(true);
      });
      return row;
    })
  );
}

/** Load the document list; first load selects all, uploads select the new files. */
async function loadDocuments(newPaths = []) {
  try {
    const response = await fetch("/documents");
    if (!response.ok) return;
    allDocuments = (await response.json()).documents || [];

    const existing = new Set(allDocuments.map((doc) => doc.relative_path));
    if (documentsLoaded) {
      selectedPaths = new Set([...selectedPaths].filter((path) => existing.has(path)));
      newPaths.filter((path) => existing.has(path)).forEach((path) => selectedPaths.add(path));
    } else {
      selectedPaths = existing;
      documentsLoaded = true;
    }
    renderDocuments();
  } catch {
    // the panel simply stays empty while the server is unreachable
  }
}

$("select-all-docs-btn").addEventListener("click", () => {
  selectedPaths = new Set(allDocuments.map((doc) => doc.relative_path));
  renderDocuments();
  rerunSearch(true);
});

$("deselect-all-docs-btn").addEventListener("click", () => {
  selectedPaths.clear();
  renderDocuments();
  rerunSearch(true);
});

/* --------------------------------------------------------------------------
   Help modal
   -------------------------------------------------------------------------- */
/** Open or close the help modal. */
function setHelpOpen(isOpen) {
  helpModal.classList.toggle("hidden", !isOpen);
  helpModal.setAttribute("aria-hidden", String(!isOpen));
}

$("help-btn").addEventListener("click", () => setHelpOpen(helpModal.classList.contains("hidden")));
$("help-close-btn").addEventListener("click", () => setHelpOpen(false));
helpModal.addEventListener("click", (event) => event.target === helpModal && setHelpOpen(false));
window.addEventListener("keydown", (event) => event.key === "Escape" && setHelpOpen(false));

/* --------------------------------------------------------------------------
   Upload (button + drag and drop)
   -------------------------------------------------------------------------- */
/** Upload supported files to /upload, refresh the panel and re-run the search. */
async function uploadFiles(fileList) {
  const files = [...fileList].filter((file) =>
    UPLOAD_EXTENSIONS.some((extension) => file.name.toLowerCase().endsWith(extension))
  );
  if (!files.length) {
    showToast("Unsupported Format", "Only .txt, .html, .pdf, and .xlsx files are supported.", true);
    return;
  }

  const formData = new FormData();
  files.forEach((file) => formData.append("files", file));
  progressBar.classList.remove("hidden");

  try {
    const response = await fetch("/upload", { method: "POST", body: formData });
    const data = await response.json();
    if (!response.ok || !data.success) throw new Error(data.error || "Upload failed.");

    await loadDocuments(data.files.map((file) => file.path));
    showToast("Document Added", `${data.files.map((file) => file.filename).join(", ")} · Immediately searchable!`);
    rerunSearch(true);
  } catch (error) {
    showToast("Upload Error", error.message, true);
  } finally {
    if (!searchController) progressBar.classList.add("hidden");
  }
}

const fileInput = $("file-input");
$("upload-btn").addEventListener("click", () => fileInput.click());
fileInput.addEventListener("change", () => {
  uploadFiles(fileInput.files);
  fileInput.value = "";
});

let dragDepth = 0;
window.addEventListener("dragenter", (event) => {
  event.preventDefault();
  dragDepth++;
  dropOverlay.classList.remove("hidden");
});
window.addEventListener("dragover", (event) => event.preventDefault());
window.addEventListener("dragleave", (event) => {
  event.preventDefault();
  dragDepth = Math.max(0, dragDepth - 1);
  if (!dragDepth) dropOverlay.classList.add("hidden");
});
window.addEventListener("drop", (event) => {
  event.preventDefault();
  dragDepth = 0;
  dropOverlay.classList.add("hidden");
  if (event.dataTransfer.files.length) uploadFiles(event.dataTransfer.files);
});

/* --------------------------------------------------------------------------
   Start
   -------------------------------------------------------------------------- */
window.addEventListener("DOMContentLoaded", () => {
  queryInput.focus();
  wakeLetterPhysics();
  loadDocuments();
});
