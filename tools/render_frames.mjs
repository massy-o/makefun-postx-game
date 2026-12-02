// render_frames.mjs - headless gameplay renderer for NEON BREAKOUT.
//
// Loads the game core out of ../game.html (the <script id="game-core">
// block), runs it in autoplay with the seeded PRNG, rasterizes each
// frame through a fillStyle/fillRect shim into a raw RGB buffer, and
// writes the frames to stdout for ffmpeg:
//
//   node tools/render_frames.mjs [frames] [seed] [stepsPerFrame]
//     | ffmpeg -f rawvideo -pix_fmt rgb24 -s 1280x720 -r 30 -i - ...
//
// Defaults: 390 frames (13 s at 30 fps), seed 20261202, 2 steps/frame
// (the game core steps at 60 Hz, so gameplay runs at real-time speed).

import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const here = path.dirname(fileURLToPath(import.meta.url));
const html = fs.readFileSync(path.join(here, "..", "game.html"), "utf8");

const match = html.match(/<script id="game-core">([\s\S]*?)<\/script>/);
if (!match) {
  console.error("game-core script block not found in game.html");
  process.exit(1);
}
const core = eval(
  match[1] +
    "\n;({ createGame, updateGame, drawGame, GAME_W, GAME_H })",
);
const { createGame, updateGame, drawGame, GAME_W, GAME_H } = core;

// ---- software rasterizer: a ctx with fillStyle + fillRect only ----
const buffer = new Uint8Array(GAME_W * GAME_H * 3);
const colorCache = new Map();
function parseColor(style) {
  let rgb = colorCache.get(style);
  if (!rgb) {
    rgb = [
      parseInt(style.slice(1, 3), 16),
      parseInt(style.slice(3, 5), 16),
      parseInt(style.slice(5, 7), 16),
    ];
    colorCache.set(style, rgb);
  }
  return rgb;
}
const ctx = {
  fillStyle: "#000000",
  fillRect(x, y, w, h) {
    const [r, g, b] = parseColor(this.fillStyle);
    const x0 = Math.max(0, Math.floor(x));
    const y0 = Math.max(0, Math.floor(y));
    const x1 = Math.min(GAME_W, Math.ceil(x + w));
    const y1 = Math.min(GAME_H, Math.ceil(y + h));
    for (let yy = y0; yy < y1; yy++) {
      let idx = (yy * GAME_W + x0) * 3;
      for (let xx = x0; xx < x1; xx++) {
        buffer[idx] = r;
        buffer[idx + 1] = g;
        buffer[idx + 2] = b;
        idx += 3;
      }
    }
  },
};

// ---- run the game in autoplay and stream frames --------------------
const frames = Number(process.argv[2] || 390);
const seed = Number(process.argv[3] || 20261202);
const stepsPerFrame = Number(process.argv[4] || 2);

const state = createGame(seed);
const input = { dir: 0, targetX: null, launch: false, auto: true };

function writeFrame() {
  return new Promise((resolve) => {
    if (process.stdout.write(buffer)) resolve();
    else process.stdout.once("drain", resolve);
  });
}

for (let f = 0; f < frames; f++) {
  for (let s = 0; s < stepsPerFrame; s++) updateGame(state, input);
  drawGame(ctx, state);
  await writeFrame();
}
