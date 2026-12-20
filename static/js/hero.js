/**
 * hero.js — Interactive Roman letter wave on the home title.
 * Letters lift and tilt toward the cursor with spring-like easing.
 */

import { app } from "./dom.js";

const letters = [...document.querySelectorAll(".roman-letter")].map((node, index, all) => {
  // the last letters rest on a slight arch, like the reference video
  const edge = Math.max(0, index / (all.length - 1) - 0.72) / 0.28;
  return { node, y: 0, rot: 0, restY: -10 * edge ** 2, restRot: -9 * edge ** 2 };
});

const pointer = { x: -9999, y: -9999 };
let physicsFrame = null;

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
export function wakeLetterPhysics() {
  if (!physicsFrame && app.classList.contains("state-home")) {
    physicsFrame = requestAnimationFrame(stepLetterPhysics);
  }
}

window.addEventListener("mousemove", (event) => {
  pointer.x = event.clientX;
  pointer.y = event.clientY;
  wakeLetterPhysics();
});

window.addEventListener("mouseleave", () => {
  pointer.x = pointer.y = -9999;
  wakeLetterPhysics();
});
