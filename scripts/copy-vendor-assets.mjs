import { copyFile, mkdir } from "node:fs/promises";
import { dirname } from "node:path";

const fontsDestination = "frontend/static/fonts";

const vendorFiles = [
  {
    source: "node_modules/htmx.org/dist/htmx.min.js",
    destination: "frontend/static/vendors/js/htmx.min.js",
  },
  {
    source: "node_modules/alpinejs/dist/cdn.min.js",
    destination: "frontend/static/vendors/js/alpine.min.js",
  },
  // Self-hosted brand fonts: no third-party font request on any page.
  {
    source: "node_modules/@fontsource/instrument-serif/files/instrument-serif-latin-400-normal.woff2",
    destination: `${fontsDestination}/instrument-serif-400.woff2`,
  },
  {
    source: "node_modules/@fontsource/instrument-serif/files/instrument-serif-latin-400-italic.woff2",
    destination: `${fontsDestination}/instrument-serif-400-italic.woff2`,
  },
  {
    source: "node_modules/@fontsource-variable/geist/files/geist-latin-wght-normal.woff2",
    destination: `${fontsDestination}/geist-variable.woff2`,
  },
  {
    source: "node_modules/@fontsource-variable/geist-mono/files/geist-mono-latin-wght-normal.woff2",
    destination: `${fontsDestination}/geist-mono-variable.woff2`,
  },
];

for (const file of vendorFiles) {
  await mkdir(dirname(file.destination), { recursive: true });
  await copyFile(file.source, file.destination);
}
