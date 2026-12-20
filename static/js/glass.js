/**
 * glass.js — Optical Liquid Glass: SVG SDF displacement maps for Chromium.
 */

/* --------------------------------------------------------------------------
   SVG displacement maps
   -------------------------------------------------------------------------- */

/** Generate a rounded-box convex bezel normal map as a PNG data URL. */
function buildLensMap(width, height, radius, bezel) {
  const canvas = document.createElement("canvas");
  canvas.width = width;
  canvas.height = height;
  const ctx = canvas.getContext("2d");
  const img = ctx.createImageData(width, height);
  const data = img.data;
  const hx = width / 2;
  const hy = height / 2;
  const r = Math.min(radius, hx, hy);

  const sd = (px, py) => {
    const qx = Math.abs(px) - (hx - r);
    const qy = Math.abs(py) - (hy - r);
    return Math.hypot(Math.max(qx, 0), Math.max(qy, 0)) + Math.min(Math.max(qx, qy), 0) - r;
  };

  for (let y = 0; y < height; y++) {
    for (let x = 0; x < width; x++) {
      const px = x + 0.5 - hx;
      const py = y + 0.5 - hy;
      const d = sd(px, py);
      const i = (y * width + x) * 4;
      let red = 128;
      let green = 128;

      if (d < 0 && -d < bezel) {
        const strength = (1 + d / bezel) ** 2.2;
        const gx = sd(px + 1, py) - sd(px - 1, py);
        const gy = sd(px, py + 1) - sd(px, py - 1);
        const len = Math.hypot(gx, gy) || 1;
        red = Math.round(128 + (gx / len) * strength * 127);
        green = Math.round(128 + (gy / len) * strength * 127);
      }

      data[i] = red;
      data[i + 1] = green;
      data[i + 2] = 128;
      data[i + 3] = 255;
    }
  }

  ctx.putImageData(img, 0, 0);
  return canvas.toDataURL("image/png");
}

/** Populate SVG refraction maps and enable optical filters on Chromium. */
export function initLiquidGlass() {
  const isChromium = Boolean(window.chrome) && !/Firefox/.test(navigator.userAgent);
  document.getElementById("lg-pill-map")?.setAttribute("href", buildLensMap(256, 64, 32, 19));
  document.getElementById("lg-orb-map")?.setAttribute("href", buildLensMap(128, 128, 64, 46));
  document.getElementById("lg-card-map")?.setAttribute("href", buildLensMap(256, 192, 22, 26));
  if (isChromium) document.documentElement.classList.add("svg-liquid-glass");
}
