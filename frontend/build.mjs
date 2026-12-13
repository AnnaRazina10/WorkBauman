// Сборка клиентской части: TypeScript + React -> dist/assets/main.js, main.css.
import { build } from "esbuild";
import { copyFileSync, mkdirSync } from "node:fs";

mkdirSync("dist/assets", { recursive: true });
await build({
  entryPoints: { main: "src/main.tsx" },
  bundle: true,
  minify: true,
  outdir: "dist/assets",
  jsx: "automatic",
  define: { "process.env.NODE_ENV": '"production"' },
  target: "es2020",
});
copyFileSync("index.html", "dist/index.html");
console.log("Сборка завершена: dist/");
