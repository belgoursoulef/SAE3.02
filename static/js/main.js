/**
 * main.js — DocSearch Liquid Glass, Upload & SERP Controller
 *
 * Manages specular light refraction, Home/Results state transitions,
 * cancellable live search requests, SERP card rendering, and drag-and-drop uploads.
 */

"use strict";

/* --------------------------------------------------------------------------
   Constants & SVG Icons
   -------------------------------------------------------------------------- */
const ALLOWED_UPLOAD_EXTENSIONS = new Set([".txt", ".html", ".pdf", ".xlsx"]);

const FORMAT_SVGS = {
  TXT: `<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"></path><polyline points="14 2 14 8 20 8"></polyline><line x1="16" y1="13" x2="8" y2="13"></line><line x1="16" y1="17" x2="8" y2="17"></line></svg>`,
  HTML: `<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><polyline points="16 18 22 12 16 6"></polyline><polyline points="8 6 2 12 8 18"></polyline></svg>`,
  PDF: `<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"></path><polyline points="14 2 14 8 20 8"></polyline><path d="M9 13v4"></path><path d="M9 13h2a1.5 1.5 0 0 1 0 3H9"></path></svg>`,
  XLSX: `<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="3" width="18" height="18" rx="2" ry="2"></rect><line x1="3" y1="9" x2="21" y2="9"></line><line x1="3" y1="15" x2="21" y2="15"></line><line x1="9" y1="3" x2="9" y2="21"></line><line x1="15" y1="3" x2="15" y2="21"></line></svg>`,
  WEB: `<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"></circle><line x1="2" y1="12" x2="22" y2="12"></line><path d="M12 2a15.3 15.3 0 0 1 4 10 15.3 15.3 0 0 1-4 10 15.3 15.3 0 0 1-4-10 15.3 15.3 0 0 1 4-10z"></path></svg>`,
};

const MORE_ICON_SVG = `<svg width="18" height="18" viewBox="0 0 24 24" fill="currentColor"><circle cx="12" cy="5" r="1.8"></circle><circle cx="12" cy="12" r="1.8"></circle><circle cx="12" cy="19" r="1.8"></circle></svg>`;

/* --------------------------------------------------------------------------
   DOM Elements
   -------------------------------------------------------------------------- */
const appElement         = document.getElementById("app");
const miniLogo           = document.getElementById("mini-logo");
const searchBarContainer = document.getElementById("search-bar-container");
const searchBarSlot      = document.getElementById("search-bar-slot");
const homeHero           = document.querySelector(".home-hero");
const searchBar          = document.getElementById("search-bar");

const queryInput         = document.getElementById("query-input");
const clearBtn           = document.getElementById("clear-btn");
const regexBtn           = document.getElementById("regex-btn");
const caseBtn            = document.getElementById("case-btn");
const searchBtn          = document.getElementById("search-btn");
const progressBar        = document.getElementById("progress-bar");

const topicContainer     = document.getElementById("topic-container");
const topicInput         = document.getElementById("topic-input");

const helpBtn            = document.getElementById("help-btn");
const helpModal          = document.getElementById("help-modal");
const helpCloseBtn       = document.getElementById("help-close-btn");

const uploadBtn          = document.getElementById("upload-btn");
const fileInput          = document.getElementById("file-input");
const dropOverlay        = document.getElementById("drop-overlay");
const uploadToast        = document.getElementById("upload-toast");
const toastTitle         = document.getElementById("toast-title");
const toastMessage       = document.getElementById("toast-message");

const tabButtons         = document.querySelectorAll(".tab-btn");
const resultsStats       = document.getElementById("results-stats");
const errorBanner        = document.getElementById("error-banner");
const serpList           = document.getElementById("serp-list");
const emptyState         = document.getElementById("empty-state");

/* --------------------------------------------------------------------------
   Application State
   -------------------------------------------------------------------------- */
let isRegexMode            = false;
let isCaseSensitive        = false;
let currentFilter          = "all";
let activeSearchController = null;

/* --------------------------------------------------------------------------
   Throttled Liquid Glass Light Tracking (requestAnimationFrame)
   -------------------------------------------------------------------------- */
let pointerX = 0;
let pointerY = 0;
let glassRafPending = false;

window.addEventListener("mousemove", (event) => {
  pointerX = event.clientX;
  pointerY = event.clientY;
  if (glassRafPending || !searchBar) return;

  glassRafPending = true;
  requestAnimationFrame(() => {
    glassRafPending = false;
    const rect = searchBar.getBoundingClientRect();
    searchBar.style.setProperty("--glass-x", `${pointerX - rect.left}px`);
    searchBar.style.setProperty("--glass-y", `${pointerY - rect.top}px`);
  });
});

queryInput.addEventListener("input", () => {
  clearBtn.classList.toggle("hidden", queryInput.value.length === 0);
});

/* --------------------------------------------------------------------------
   State Transitions: Home <-> Results
   -------------------------------------------------------------------------- */
function transitionToResultsState() {
  if (appElement.classList.contains("state-home")) {
    appElement.classList.remove("state-home");
    appElement.classList.add("state-results");
    searchBarSlot.appendChild(searchBarContainer);
  }
}

function transitionToHomeState() {
  if (activeSearchController) {
    activeSearchController.abort();
    activeSearchController = null;
  }
  appElement.classList.remove("state-results");
  appElement.classList.add("state-home");
  homeHero.appendChild(searchBarContainer);
  queryInput.value = "";
  clearBtn.classList.add("hidden");
  errorBanner.classList.add("hidden");
  emptyState.classList.add("hidden");
  progressBar.classList.add("hidden");
  resultsStats.textContent = "";
  serpList.innerHTML = "";
  queryInput.focus();
}

miniLogo.addEventListener("click", transitionToHomeState);

/* --------------------------------------------------------------------------
   Toggle Controls & Filter Tabs
   -------------------------------------------------------------------------- */
function updateTopicContainerVisibility() {
  const shouldShow = currentFilter === "web" && isRegexMode;
  topicContainer.classList.toggle("hidden", !shouldShow);
}

regexBtn.addEventListener("click", () => {
  isRegexMode = !isRegexMode;
  regexBtn.classList.toggle("active", isRegexMode);
  updateTopicContainerVisibility();
});

caseBtn.addEventListener("click", () => {
  isCaseSensitive = !isCaseSensitive;
  caseBtn.classList.toggle("active", isCaseSensitive);
});

tabButtons.forEach((tab) => {
  tab.addEventListener("click", () => {
    tabButtons.forEach((t) => t.classList.remove("active"));
    tab.classList.add("active");
    currentFilter = tab.getAttribute("data-filter");
    updateTopicContainerVisibility();

    if (queryInput.value.trim().length > 0) {
      executeSearch();
    }
  });
});

/* --------------------------------------------------------------------------
   Toast Notification Helper
   -------------------------------------------------------------------------- */
let toastTimeoutId = null;

/**
 * Display a floating frosted glass notification toast.
 *
 * @param {string} title - Main header title.
 * @param {string} message - Subtitle explanation.
 * @param {boolean} isError - True if toast represents an error.
 */
function showToast(title, message, isError = false) {
  if (!uploadToast) return;

  toastTitle.textContent = title;
  toastMessage.textContent = message;

  uploadToast.classList.toggle("toast-error", isError);
  uploadToast.classList.remove("hidden");
  uploadToast.classList.add("toast-visible");

  if (toastTimeoutId) {
    clearTimeout(toastTimeoutId);
  }

  toastTimeoutId = setTimeout(() => {
    uploadToast.classList.remove("toast-visible");
    setTimeout(() => uploadToast.classList.add("hidden"), 300);
  }, 4200);
}

/* --------------------------------------------------------------------------
   Google SERP Result Card Construction
   -------------------------------------------------------------------------- */

/**
 * Format a relative path or URL into Google-style breadcrumbs.
 *
 * @param {string} rawPath - Relative file path or full URL.
 * @returns {string} Formatted breadcrumb string.
 */
function formatBreadcrumbPath(rawPath) {
  if (!rawPath) return "";
  if (rawPath.startsWith("http://") || rawPath.startsWith("https://")) {
    try {
      const parsedUrl = new URL(rawPath);
      const cleanPath = parsedUrl.pathname.replace(/^\/|\/$/g, "");
      const segments = cleanPath ? cleanPath.split("/").join(" › ") : "";
      return segments ? `${parsedUrl.origin} › ${segments}` : parsedUrl.origin;
    } catch {
      return rawPath;
    }
  }
  return rawPath.replace(/[\\/]/g, " › ");
}

/**
 * Extract clean display source name from a search result record.
 *
 * @param {object} item - Result item dictionary.
 * @returns {string} Display brand or filename.
 */
function extractSourceName(item) {
  if (item.file_type === "WEB" && item.url) {
    try {
      const host = new URL(item.url).hostname.replace(/^www\./, "");
      const [brand] = host.split(".");
      return brand ? brand.charAt(0).toUpperCase() + brand.slice(1) : host;
    } catch {
      return "Web Page";
    }
  }
  return item.file_name;
}

/**
 * Create a circular favicon or format icon badge.
 *
 * @param {object} item - Result item dictionary.
 * @returns {HTMLElement} Circular icon badge element.
 */
function createFormatIcon(item) {
  const circle = document.createElement("div");
  circle.className = `serp-icon-circle format-${item.file_type.toLowerCase()}`;

  if (item.file_type === "WEB" && item.url) {
    try {
      const parsed = new URL(item.url);
      const img = document.createElement("img");
      img.className = "serp-favicon-img";
      img.src = `https://www.google.com/s2/favicons?domain=${parsed.hostname}&sz=64`;
      img.alt = parsed.hostname;
      img.loading = "lazy";

      const fallback = document.createElement("span");
      fallback.className = "serp-icon-fallback hidden";
      fallback.innerHTML = FORMAT_SVGS.WEB;

      img.onerror = () => {
        img.remove();
        fallback.classList.remove("hidden");
      };

      circle.appendChild(img);
      circle.appendChild(fallback);
      return circle;
    } catch {
      // Fall through to SVG icon
    }
  }

  circle.innerHTML = FORMAT_SVGS[item.file_type] || FORMAT_SVGS.WEB;
  return circle;
}

/**
 * Build a Google SERP result card DOM element.
 *
 * @param {object} item - Result item dictionary from server.
 * @returns {HTMLElement} Result card article element.
 */
function renderSerpCard(item) {
  const card = document.createElement("article");
  card.className = "serp-card";

  // 1. Header Row
  const headerRow = document.createElement("div");
  headerRow.className = "serp-header-row";
  headerRow.appendChild(createFormatIcon(item));

  const metaStack = document.createElement("div");
  metaStack.className = "serp-meta-stack";

  const sourceName = document.createElement("div");
  sourceName.className = "serp-source-name";
  sourceName.textContent = extractSourceName(item);
  metaStack.appendChild(sourceName);

  const targetReference = item.url || item.relative_path;
  const pathDisplay = document.createElement("div");
  pathDisplay.className = "serp-path";
  pathDisplay.textContent = formatBreadcrumbPath(targetReference);
  metaStack.appendChild(pathDisplay);
  headerRow.appendChild(metaStack);

  const actionsRight = document.createElement("div");
  actionsRight.className = "serp-actions-right";

  if (item.location) {
    const locationPill = document.createElement("span");
    locationPill.className = "location-pill";
    locationPill.textContent = item.location;
    actionsRight.appendChild(locationPill);
  }

  const moreBtn = document.createElement("button");
  moreBtn.type = "button";
  moreBtn.className = "serp-more-btn";
  moreBtn.title = "Copy path or URL";
  moreBtn.setAttribute("aria-label", "Copy path or URL");
  moreBtn.innerHTML = MORE_ICON_SVG;
  moreBtn.addEventListener("click", () => {
    if (navigator.clipboard && targetReference) {
      navigator.clipboard.writeText(targetReference).then(() => {
        showToast("Copied to Clipboard", `${targetReference} (${item.location})`);
      });
    }
  });
  actionsRight.appendChild(moreBtn);

  headerRow.appendChild(actionsRight);
  card.appendChild(headerRow);

  // 2. Title Row
  const titleRow = document.createElement("h2");
  titleRow.className = "serp-title";

  const titleLink = document.createElement("a");
  if (item.url) {
    titleLink.href = item.url;
    titleLink.target = "_blank";
    titleLink.rel = "noopener noreferrer";
  } else {
    titleLink.href = `#${encodeURIComponent(item.file_name)}`;
  }
  titleLink.textContent = item.file_name;
  titleRow.appendChild(titleLink);
  card.appendChild(titleRow);

  // 3. Highlighted Context Snippet
  const snippet = document.createElement("p");
  snippet.className = "serp-snippet";
  snippet.innerHTML = item.context;
  card.appendChild(snippet);

  return card;
}

/* --------------------------------------------------------------------------
   Search Execution & Network Request
   -------------------------------------------------------------------------- */
async function executeSearch() {
  const query = queryInput.value.trim();
  if (!query) {
    errorBanner.textContent = "Please enter a search keyword or regex pattern.";
    errorBanner.classList.remove("hidden");
    return;
  }

  if (activeSearchController) {
    activeSearchController.abort();
  }
  const controller = new AbortController();
  activeSearchController = controller;

  transitionToResultsState();

  errorBanner.classList.add("hidden");
  emptyState.classList.add("hidden");
  serpList.innerHTML = "";
  resultsStats.textContent = "Searching...";
  progressBar.classList.remove("hidden");

  const searchUrl = new URL("/search", window.location.origin);
  searchUrl.searchParams.set("q", query);
  searchUrl.searchParams.set("mode", isRegexMode ? "regex" : "word");
  searchUrl.searchParams.set("case_sensitive", String(isCaseSensitive));
  searchUrl.searchParams.set("filter", currentFilter);
  searchUrl.searchParams.set("topic", topicInput.value.trim());

  try {
    const response = await fetch(searchUrl.toString(), {
      signal: controller.signal,
    });
    if (!response.ok) {
      throw new Error(`Server returned HTTP ${response.status}`);
    }

    const data = await response.json();

    if (data.error) {
      errorBanner.textContent = data.error;
      errorBanner.classList.remove("hidden");
      resultsStats.textContent = "Search encountered an issue.";
      return;
    }

    const resultCount = data.count || 0;
    const timeTaken = data.execution_time || "0.000s";
    resultsStats.textContent = `About ${resultCount} result${resultCount === 1 ? "" : "s"} found in ${timeTaken}`;

    if (resultCount === 0) {
      emptyState.classList.remove("hidden");
      return;
    }

    const fragment = document.createDocumentFragment();
    data.results.forEach((resultItem) => {
      fragment.appendChild(renderSerpCard(resultItem));
    });
    serpList.appendChild(fragment);
  } catch (err) {
    if (err.name === "AbortError") return;
    errorBanner.textContent = `Network error: ${err.message}`;
    errorBanner.classList.remove("hidden");
    resultsStats.textContent = "";
  } finally {
    if (activeSearchController === controller) {
      activeSearchController = null;
      progressBar.classList.add("hidden");
    }
  }
}

/* --------------------------------------------------------------------------
   Input Triggers
   -------------------------------------------------------------------------- */
searchBtn.addEventListener("click", executeSearch);

queryInput.addEventListener("keydown", (event) => {
  if (event.key === "Enter") {
    executeSearch();
  } else if (event.key === "Escape") {
    queryInput.value = "";
    clearBtn.classList.add("hidden");
  }
});

clearBtn.addEventListener("click", () => {
  queryInput.value = "";
  clearBtn.classList.add("hidden");
  queryInput.focus();
});

/* --------------------------------------------------------------------------
   Help / Information Modal Controller
   -------------------------------------------------------------------------- */
function setHelpModalOpen(isOpen) {
  if (!helpModal) return;
  helpModal.classList.toggle("hidden", !isOpen);
  helpModal.setAttribute("aria-hidden", String(!isOpen));
}

helpBtn.addEventListener("click", () => {
  setHelpModalOpen(helpModal.classList.contains("hidden"));
});

helpCloseBtn.addEventListener("click", () => setHelpModalOpen(false));

helpModal.addEventListener("click", (event) => {
  if (event.target === helpModal) {
    setHelpModalOpen(false);
  }
});

window.addEventListener("keydown", (event) => {
  if (event.key === "Escape" && !helpModal.classList.contains("hidden")) {
    setHelpModalOpen(false);
  }
});

/* --------------------------------------------------------------------------
   File Upload & Drag-and-Drop Controller
   -------------------------------------------------------------------------- */
async function uploadFiles(fileList) {
  if (!fileList || fileList.length === 0) return;

  const formData = new FormData();
  let count = 0;

  for (const file of fileList) {
    const dotIndex = file.name.lastIndexOf(".");
    const ext = dotIndex >= 0 ? file.name.slice(dotIndex).toLowerCase() : "";
    if (ALLOWED_UPLOAD_EXTENSIONS.has(ext)) {
      formData.append("files", file);
      count++;
    }
  }

  if (count === 0) {
    showToast(
      "Unsupported Format",
      "Only .txt, .html, .pdf, and .xlsx files are supported.",
      true
    );
    return;
  }

  progressBar.classList.remove("hidden");

  try {
    const response = await fetch("/upload", {
      method: "POST",
      body: formData,
    });
    const data = await response.json();

    if (!response.ok || !data.success) {
      throw new Error(data.error || "Failed to upload document(s).");
    }

    const fileNames = data.files.map((f) => f.filename).join(", ");
    showToast(
      "Document Added",
      `Saved to relative folder (${fileNames}) · Immediately searchable!`
    );

    if (queryInput.value.trim().length > 0) {
      executeSearch();
    }
  } catch (err) {
    showToast("Upload Error", err.message, true);
  } finally {
    if (!activeSearchController) {
      progressBar.classList.add("hidden");
    }
  }
}

uploadBtn.addEventListener("click", () => fileInput.click());

fileInput.addEventListener("change", () => {
  if (fileInput.files && fileInput.files.length > 0) {
    uploadFiles(fileInput.files);
    fileInput.value = "";
  }
});

let dragCounter = 0;

window.addEventListener("dragenter", (event) => {
  event.preventDefault();
  dragCounter++;
  dropOverlay.classList.remove("hidden");
});

window.addEventListener("dragover", (event) => {
  event.preventDefault();
});

window.addEventListener("dragleave", (event) => {
  event.preventDefault();
  dragCounter = Math.max(0, dragCounter - 1);
  if (dragCounter === 0) {
    dropOverlay.classList.add("hidden");
  }
});

window.addEventListener("drop", (event) => {
  event.preventDefault();
  dragCounter = 0;
  dropOverlay.classList.add("hidden");

  if (event.dataTransfer && event.dataTransfer.files.length > 0) {
    uploadFiles(event.dataTransfer.files);
  }
});

/* --------------------------------------------------------------------------
   Initial Setup
   -------------------------------------------------------------------------- */
window.addEventListener("DOMContentLoaded", () => {
  queryInput.focus();
  searchBar.style.setProperty("--glass-x", "50%");
  searchBar.style.setProperty("--glass-y", "50%");
});
