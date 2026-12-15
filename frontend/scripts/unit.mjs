// Bundles tests/*.test.ts with esbuild and runs them with node:test (no extra test framework needed).
import { build } from "esbuild";
import { readdirSync, mkdirSync } from "node:fs";
import { spawnSync } from "node:child_process";
const files = readdirSync("tests").filter((f) => f.endsWith(".test.ts")).map((f) => `tests/${f}`);
mkdirSync("tests/.out", { recursive: true });
await build({ entryPoints: files, bundle: true, platform: "node", format: "esm", outdir: "tests/.out", outExtension: { ".js": ".mjs" }, logLevel: "warning" });
const r = spawnSync(process.execPath, ["--test", ...files.map((f) => f.replace("tests/", "tests/.out/").replace(/\.ts$/, ".mjs"))], { stdio: "inherit" });
process.exit(r.status ?? 1);
