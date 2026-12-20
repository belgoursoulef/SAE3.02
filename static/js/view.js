/**
 * view.js — Home <-> Results layout states.
 */

import {
  app, searchBarContainer, queryInput, clearBtn, progressBar,
  resultsStats, errorBanner, emptyState, serpList, state,
} from "./dom.js";
import { wakeLetterPhysics } from "./hero.js";

/** Switch to the results layout and move the search bar into the top bar. */
export function showResultsState() {
  if (app.classList.contains("state-results")) return;
  app.classList.replace("state-home", "state-results");
  document.getElementById("search-bar-slot").appendChild(searchBarContainer);
}

/** Return to the landing page and reset the search. */
export function showHomeState() {
  state.searchController?.abort();
  state.searchController = null;
  app.classList.replace("state-results", "state-home");
  document.querySelector(".home-hero").appendChild(searchBarContainer);
  queryInput.value = "";
  [clearBtn, errorBanner, emptyState, progressBar].forEach((node) => node.classList.add("hidden"));
  resultsStats.textContent = "";
  serpList.innerHTML = "";
  wakeLetterPhysics();
  queryInput.focus();
}
