import { mkdir, copyFile } from "node:fs/promises";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { getAppVariant } from "./app-variants.mjs";

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const output = path.join(root, "dist", "web");
const variantName = process.argv[2];
const variant = variantName ? getAppVariant(variantName) : null;
const assets = [
  "index.html",
  "her.html",
  "friends.html",
  "tree3d.html",
  "three.min.js",
  "og.png",
  "LICENSE-three.txt",
  "manifest.webmanifest",
  "service-worker.js",
  "pwa-register.js",
  "icons/mochi-180.png",
  "icons/mochi-192.png",
  "icons/mochi-512.png",
  "for-her/index.html",
  "for-her/manifest.webmanifest",
  "for-her/service-worker.js",
  "for-her/pwa-register.js",
  "for-her/icons/mochi-180.png",
  "for-her/icons/mochi-192.png",
  "for-her/icons/mochi-512.png",
  "her/index.html",
  "friends/index.html",
  "heart/index.html"
];

await mkdir(output, { recursive: true });
await Promise.all(assets.map(async (asset) => {
  const destination = path.join(output, asset);
  await mkdir(path.dirname(destination), { recursive: true });
  await copyFile(path.join(root, asset), destination);
}));

if (variant) {
  await copyFile(path.join(root, variant.entry), path.join(output, "index.html"));
  if (variantName === "her") {
    await Promise.all([
      copyFile(path.join(root, "for-her/manifest.webmanifest"), path.join(output, "manifest.webmanifest")),
      copyFile(path.join(root, "for-her/service-worker.js"), path.join(output, "service-worker.js")),
      copyFile(path.join(root, "for-her/pwa-register.js"), path.join(output, "pwa-register.js")),
      copyFile(path.join(root, "for-her/icons/mochi-180.png"), path.join(output, "icons/mochi-180.png")),
      copyFile(path.join(root, "for-her/icons/mochi-192.png"), path.join(output, "icons/mochi-192.png")),
      copyFile(path.join(root, "for-her/icons/mochi-512.png"), path.join(output, "icons/mochi-512.png"))
    ]);
  }
}

console.log(`Staged ${assets.length} web assets in dist/web`);
