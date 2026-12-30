// Regenerates args_fixture.json by running the upstream electron/utils/get-arguments.ts.
// Usage (node >= 22.18): node gen_args_fixture.mjs <repo-root> <empty-work-dir>
import fs from "node:fs";
import path from "node:path";
import { pathToFileURL } from "node:url";

const [root, work] = process.argv.slice(2);
const scale = fs.readFileSync(path.join(root, "common/check-model-scale.ts"), "utf8");
fs.writeFileSync(path.join(work, "scale.ts"), scale);
const src = fs.readFileSync(path.join(root, "electron/utils/get-arguments.ts"), "utf8")
  .replace('"../../common/check-model-scale"', '"./scale.ts"')
  .replace(/import \{ getPlatform \}.*\n/, 'const getPlatform = () => "linux";\n')
  .replace(/import \{ ImageFormat \}.*\n/, "");
fs.writeFileSync(path.join(work, "args.ts"), src);
const m = await import(pathToFileURL(path.join(work, "args.ts")));

const variants = [
  { model: "upscayl-standard-4x", scale: "4", gpuId: "", saveImageAs: "png", customWidth: "", tileSize: 0, compression: "0", ttaMode: false },
  { model: "upscayl-standard-4x", scale: "2", gpuId: "0", saveImageAs: "jpg", customWidth: "", tileSize: 64, compression: "55", ttaMode: true },
  { model: "upscayl-lite-4x", scale: "16", gpuId: "0,1", saveImageAs: "webp", customWidth: "800", tileSize: 0, compression: "100", ttaMode: false },
  { model: "My-Model-2x", scale: "2", gpuId: "", saveImageAs: "png", customWidth: "", tileSize: 32, compression: "0", ttaMode: true },
  { model: "x3-thing", scale: "4", gpuId: "1", saveImageAs: "png", customWidth: "", tileSize: 0, compression: "", ttaMode: false },
];
const cases = variants.map((v) => {
  const base = { ...v, modelsPath: "/res/models", inputDir: "/in dir", outFile: "/out/o.png" };
  const clean = (a) => a.filter((x) => x !== "");
  return {
    model: v.model, scale: v.scale, gpuId: v.gpuId, saveAs: v.saveImageAs, width: v.customWidth,
    tile: v.tileSize, compression: v.compression, tta: v.ttaMode,
    single: clean(m.getSingleImageArguments({ ...base, fileNameWithExt: "a%b.png" })),
    first: clean(m.getDoubleUpscaleArguments({ ...base, fullfileName: "a%b.png" })),
    second: clean(m.getDoubleUpscaleSecondPassArguments(base)),
    batch: clean(m.getBatchArguments({ ...base, outputDir: "/out" })),
  };
});
fs.writeFileSync(new URL("args_fixture.json", import.meta.url), JSON.stringify(cases, null, 1) + "\n");
