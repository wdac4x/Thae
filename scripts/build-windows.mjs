import { execFileSync } from "node:child_process";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { build } from "electron-builder";
import { getAppVariant } from "./app-variants.mjs";

const variantName = process.argv.slice(2).find((argument) => !argument.startsWith("-")) || process.env.APP_VARIANT;
const variant = getAppVariant(variantName);
const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");

execFileSync(process.execPath, [path.join(root, "scripts", "stage-web.mjs"), variantName], {
  cwd: root,
  stdio: "inherit"
});

await build({
  config: {
    appId: variant.appId,
    productName: variant.productName,
    directories: { output: "release" },
    portable: {
      artifactName: `Mochi-${variant.fileSlug}-\${version}-Windows-x64-Portable.exe`
    },
    win: {
      target: [{ target: "portable", arch: ["x64"] }]
    }
  }
});
