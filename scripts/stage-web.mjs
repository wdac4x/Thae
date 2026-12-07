import { mkdir, copyFile } from "node:fs/promises";
import path from "node:path";
import { fileURLToPath } from "node:url";

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const output = path.join(root, "dist", "web");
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
  "for-her/icons/mochi-512.png"
];

await mkdir(output, { recursive: true });
await Promise.all(assets.map(async (asset) => {
  const destination = path.join(output, asset);
  await mkdir(path.dirname(destination), { recursive: true });
  await copyFile(path.join(root, asset), destination);
}));
console.log(`Staged ${assets.length} web assets in dist/web`);
