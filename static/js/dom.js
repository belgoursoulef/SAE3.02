/**
 * dom.js — DOM element references and shared UI state.
 * Single place that knows the page's element ids; modules import from here.
 */

export const $ = (id) => document.getElementById(id);

export const app = $("app");
export const searchBarContainer = $("search-bar-container");
export const queryInput = $("query-input");
export const clearBtn = $("clear-btn");
export const progressBar = $("progress-bar");
export const resultsStats = $("results-stats");
export const errorBanner = $("error-banner");
export const emptyState = $("empty-state");
export const serpList = $("serp-list");
export const docsList = $("docs-list");
export const docsCountPill = $("docs-count-pill");
export const selectAllDocsBtn = $("select-all-docs-btn");
export const deselectAllDocsBtn = $("deselect-all-docs-btn");
export const helpBtn = $("help-btn");
export const helpModal = $("help-modal");
export const helpCloseBtn = $("help-close-btn");
export const dropOverlay = $("drop-overlay");
export const uploadToast = $("upload-toast");
export const toastTitle = $("toast-title");
export const toastMessage = $("toast-message");
export const miniLogo = $("mini-logo");
export const caseBtn = $("case-btn");
export const searchBtn = $("search-btn");
export const uploadBtn = $("upload-btn");
export const fileInput = $("file-input");
export const tabButtons = document.querySelectorAll(".tab-btn");

/** Mutable UI state shared between modules. */
export const state = {
  isCaseSensitive: false,
  currentFilter: "all",
  searchController: null,
  allDocuments: [],
  selectedPaths: new Set(),
  documentsLoaded: false,
};
