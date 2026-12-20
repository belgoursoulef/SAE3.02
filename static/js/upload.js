/**
 * upload.js — Document upload via button and full-window drag & drop.
 */

import { progressBar, dropOverlay, uploadBtn, fileInput, state } from "./dom.js";
import { showToast, UPLOAD_EXTENSIONS } from "./ui.js";
import { loadDocuments } from "./documents.js";
import { rerunSearch } from "./search.js";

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
    // keep the bar visible if a re-run search is still in flight
    if (!state.searchController) progressBar.classList.add("hidden");
  }
}

uploadBtn.addEventListener("click", () => fileInput.click());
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
