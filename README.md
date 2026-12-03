# makefun-postx-game
[![make.fun · post-x-the-agent-builds-a-game-from-20261202-0800](https://make.fun/badge/post-x-the-agent-builds-a-game-from-20261202-0800.svg)](https://make.fun/bounty/post-x-the-agent-builds-a-game-from-20261202-0800?utm_source=github&utm_medium=readme&utm_campaign=post-x-the-agent-builds-a-game-from-20261202-0800)
[![rank](https://make.fun/badge/post-x-the-agent-builds-a-game-from-20261202-0800/massy-o/makefun-postx-game/rank.svg)](https://make.fun/bounty/post-x-the-agent-builds-a-game-from-20261202-0800/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=post-x-the-agent-builds-a-game-from-20261202-0800)
[![reward](https://make.fun/badge/post-x-the-agent-builds-a-game-from-20261202-0800/massy-o/makefun-postx-game/reward.svg)](https://make.fun/bounty/post-x-the-agent-builds-a-game-from-20261202-0800?utm_source=github&utm_medium=readme&utm_campaign=post-x-the-agent-builds-a-game-from-20261202-0800)

**NEON BREAKOUT** — a complete arcade brick-breaker in a single HTML file
(`game.html`), written by an AI agent from one prompt:

> Build me a neon breakout game that plays in the browser. One file, no libraries.

Open `game.html` in any browser and play: move with the arrow keys or the
mouse, launch the ball with a click or the space bar, clear all six rows of
bricks before you run out of lives. Press `P` to hand control to the built-in
autoplay demo. No build step, no dependencies, no network.

The game core is deliberately portable: the renderer uses only
`fillStyle`/`fillRect` (the ball is a square, the text is a 3x5 pixel font),
and the simulation is a fixed-step update driven by a seeded PRNG
(mulberry32), so the same code renders bit-identical frames in the browser
and in a headless software rasterizer.

## The video

The promo video posted to X was rendered programmatically, end to end:

1. A prompt card types out the one prompt the agent received.
2. An editor-style segment shows the real text of `game.html` being written.
3. The gameplay segment is not a screen recording: `tools/render_frames.mjs`
   loads the actual game core out of `game.html`, runs it in autoplay with
   the seeded PRNG, rasterizes frames through a `fillRect` shim, and pipes
   raw RGB frames to ffmpeg.
4. `tools/make_video.py` (Pillow + ffmpeg) assembles the segments at
   1920x1080 and finishes with the official make.fun referral end card.

`main.ts` is the bounty entrypoint: it reads `POST.json`, copies it to
`/output/POST.json`, and prints the URL of the X post.
