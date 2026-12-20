/**
 * help.js — Help / architecture modal open & close behavior.
 */

import { helpBtn, helpModal, helpCloseBtn } from "./dom.js";

/** Open or close the help modal. */
function setHelpOpen(isOpen) {
  helpModal.classList.toggle("hidden", !isOpen);
  helpModal.setAttribute("aria-hidden", String(!isOpen));
}

helpBtn.addEventListener("click", () => setHelpOpen(helpModal.classList.contains("hidden")));
helpCloseBtn.addEventListener("click", () => setHelpOpen(false));
helpModal.addEventListener("click", (event) => event.target === helpModal && setHelpOpen(false));
window.addEventListener("keydown", (event) => event.key === "Escape" && setHelpOpen(false));
