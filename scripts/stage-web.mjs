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
  "LICENSE-three.txt"
];

await mkdir(output, { recursive: true });
await Promise.all(assets.map((asset) => copyFile(path.join(root, asset), path.join(output, asset))));
console.log(`Staged ${assets.length} web assets in dist/web`);
