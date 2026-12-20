/**
 * search.js — Search request lifecycle and search-bar / filter-tab controls.
 */

import {
  queryInput, clearBtn, progressBar, resultsStats, errorBanner,
  emptyState, serpList, caseBtn, searchBtn, tabButtons, state,
} from "./dom.js";
import { renderSerpCard } from "./ui.js";
import { showResultsState } from "./view.js";

/** Re-run the current search; localOnly skips it while the Live Web tab is active. */
export function rerunSearch(localOnly = false) {
  if (queryInput.value.trim() && !(localOnly && state.currentFilter === "web")) {
    executeSearch();
  }
}

/** Send the current query to /search and render the answer. */
async function executeSearch() {
  const query = queryInput.value.trim();
  if (!query) {
    errorBanner.textContent = "Please enter a search keyword.";
    errorBanner.classList.remove("hidden");
    return;
  }

  state.searchController?.abort();
  const controller = new AbortController();
  state.searchController = controller;

  showResultsState();
  errorBanner.classList.add("hidden");
  emptyState.classList.add("hidden");
  serpList.innerHTML = "";
  resultsStats.textContent = "Searching...";
  progressBar.classList.remove("hidden");

  const params = new URLSearchParams({
    q: query,
    case_sensitive: String(state.isCaseSensitive),
    filter: state.currentFilter,
  });
  if (state.documentsLoaded && state.currentFilter !== "web") {
    params.set("use_selection", "true");
    state.selectedPaths.forEach((path) => params.append("selected", path));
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
    if (state.searchController === controller) {
      state.searchController = null;
      progressBar.classList.add("hidden");
    }
  }
}

/* --------------------------------------------------------------------------
   Controls
   -------------------------------------------------------------------------- */

caseBtn.addEventListener("click", (event) => {
  state.isCaseSensitive = !state.isCaseSensitive;
  event.currentTarget.classList.toggle("active", state.isCaseSensitive);
});

tabButtons.forEach((tab) =>
  tab.addEventListener("click", () => {
    tabButtons.forEach((other) => other.classList.toggle("active", other === tab));
    state.currentFilter = tab.dataset.filter;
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

searchBtn.addEventListener("click", executeSearch);
