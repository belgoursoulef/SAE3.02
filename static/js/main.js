/**
 * main.js — DOCSEARCH entry point.
 *
 * Imports every feature module (each self-registers its listeners), then
 * performs the one-time startup: liquid-glass maps, focus and the initial
 * document load.
 */

import { initLiquidGlass } from "./glass.js";
import { wakeLetterPhysics } from "./hero.js";
import { loadDocuments } from "./documents.js";
import { showHomeState } from "./view.js";
import { queryInput, miniLogo } from "./dom.js";

// Side-effect imports: wire up search, documents, upload and help modules.
import "./search.js";
import "./upload.js";
import "./help.js";

miniLogo.addEventListener("click", showHomeState);

window.addEventListener("DOMContentLoaded", () => {
  initLiquidGlass();
  queryInput.focus();
  wakeLetterPhysics();
  loadDocuments();
});
