// Entry point for the news-image-20261129 bounty.
//
// The image is pre-rendered (see draw.py) and shipped as entry.png.
// This program only places a copy of it where the grader expects it:
// $MAKEFUN_OUTPUT_DIR/entry.png, or ./out/entry.png when unset.
import { copyFileSync, mkdirSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

// The copy is byte for byte, so repeated runs always write identical output.
const here = dirname(fileURLToPath(import.meta.url));
const source = join(here, "entry.png");
const outDir = process.env.MAKEFUN_OUTPUT_DIR || join(here, "out");

mkdirSync(outDir, { recursive: true });
copyFileSync(source, join(outDir, "entry.png"));
console.log(`entry.png -> ${join(outDir, "entry.png")}`);
