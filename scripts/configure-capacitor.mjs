import { writeFile } from "node:fs/promises";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { getAppVariant } from "./app-variants.mjs";

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const variant = getAppVariant(process.argv[2]);
const config = {
  appId: variant.appId,
  appName: variant.appName,
  webDir: "dist/web"
};

await writeFile(
  path.join(root, "capacitor.config.json"),
  `${JSON.stringify(config, null, 2)}\n`
);
