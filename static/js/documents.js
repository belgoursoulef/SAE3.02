/**
 * documents.js — Document selection panel: list, select/deselect, /documents API.
 */

import {
  docsList, docsCountPill, selectAllDocsBtn, deselectAllDocsBtn, state,
} from "./dom.js";
import { el, CHECK_ICON, createFormatIcon } from "./ui.js";
import { rerunSearch } from "./search.js";

/** Redraw the document list, selection counter and Select/Deselect buttons. */
function renderDocuments() {
  const total = state.allDocuments.length;
  const chosen = state.selectedPaths.size;
  docsCountPill.textContent = `${chosen} / ${total} selected`;
  selectAllDocsBtn.classList.toggle("active", total > 0 && chosen === total);
  deselectAllDocsBtn.classList.toggle("active", total > 0 && chosen === 0);

  docsList.replaceChildren(
    ...state.allDocuments.map((doc) => {
      const isSelected = state.selectedPaths.has(doc.relative_path);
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
        if (isSelected) state.selectedPaths.delete(doc.relative_path);
        else state.selectedPaths.add(doc.relative_path);
        renderDocuments();
        rerunSearch(true);
      });
      return row;
    })
  );
}

/**
 * Load the document list; first load selects all, uploads select the new files.
 * Returns the loaded document paths (used after uploads).
 */
export async function loadDocuments(newPaths = []) {
  try {
    const response = await fetch("/documents");
    if (!response.ok) return;
    state.allDocuments = (await response.json()).documents || [];

    const existing = new Set(state.allDocuments.map((doc) => doc.relative_path));
    if (state.documentsLoaded) {
      state.selectedPaths = new Set([...state.selectedPaths].filter((path) => existing.has(path)));
      newPaths.filter((path) => existing.has(path)).forEach((path) => state.selectedPaths.add(path));
    } else {
      state.selectedPaths = existing;
      state.documentsLoaded = true;
    }
    renderDocuments();
  } catch {
    // the panel simply stays empty while the server is unreachable
  }
}

selectAllDocsBtn.addEventListener("click", () => {
  state.selectedPaths = new Set(state.allDocuments.map((doc) => doc.relative_path));
  renderDocuments();
  rerunSearch(true);
});

deselectAllDocsBtn.addEventListener("click", () => {
  state.selectedPaths.clear();
  renderDocuments();
  rerunSearch(true);
});
