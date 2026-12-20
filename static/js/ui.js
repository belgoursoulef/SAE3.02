/**
 * ui.js — DOM builders, format icons, result cards and the toast notification.
 */

import { uploadToast, toastTitle, toastMessage } from "./dom.js";

/* --------------------------------------------------------------------------
   Helpers & icons
   -------------------------------------------------------------------------- */

/** Create an element with an optional class name and text content. */
export function el(tag, className = "", text = undefined) {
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
export const UPLOAD_EXTENSIONS = [".txt", ".html", ".pdf", ".xlsx"];

/* --------------------------------------------------------------------------
   Toast
   -------------------------------------------------------------------------- */

let toastTimer = null;

/** Show a short notification at the bottom right; isError turns the icon red. */
export function showToast(title, message, isError = false) {
  toastTitle.textContent = title;
  toastMessage.textContent = message;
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
export function createFormatIcon({ file_type: type, url }) {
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

export { CHECK_ICON };

/** Build one result card for a search match. */
export function renderSerpCard(item) {
  const card = el("article", "serp-card liquid-glass lg-card");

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
