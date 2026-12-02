#!/usr/bin/env python3
"""make_video.py - assemble the post-x promo video for NEON BREAKOUT.

Segments (1920x1080, 30 fps, ~26 s total):
  A (3 s)   prompt card: the one prompt, typed out (Pillow)
  B (7 s)   editor view: the real text of game.html appearing line by
            line while a status line reports the agent writing it
  C (13 s)  gameplay: frames rendered by tools/render_frames.mjs running
            the actual game core from game.html in autoplay, piped
            through ffmpeg and upscaled 1280x720 -> 1920x1080
  D (3 s)   closing card over a dimmed gameplay still (Pillow)
Then the official make.fun referral end card (transparent VP9) is laid
over the last 2.5 s: the clip underneath blurs (sigma 28) and desaturates
(0.35) fading in over 0.8 s, and the referral code is drawn into the
card's field once it comes to rest (card start + 1.433 s).
"""

import subprocess
import sys
import textwrap
from pathlib import Path

from PIL import Image, ImageDraw, ImageEnhance, ImageFont

TOOLS_DIR = Path(__file__).resolve().parent
REPO_DIR = TOOLS_DIR.parent
PROJECT_DIR = REPO_DIR.parent
WORK_DIR = PROJECT_DIR / "work"
OUT_PATH = PROJECT_DIR / "video.mp4"
CARD_PATH = (
    PROJECT_DIR
    / "press/make-fun-press-kit/referral-card/16x9/makefun-card-16x9-transparent.webm"
)
GAME_HTML = REPO_DIR / "game.html"

W, H, FPS = 1920, 1080, 30
REFERRAL_CODE = "4rp19n25"

DEJAVU = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"
DEJAVU_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"
JB_BOLD = WORK_DIR / "JetBrainsMono-Bold.ttf"
CODE_FONT = str(JB_BOLD) if JB_BOLD.exists() else DEJAVU_BOLD

BG = (5, 6, 15)
PANEL = (13, 18, 38)
INK = (240, 244, 255)
DIM = (120, 132, 180)
CYAN = (0, 246, 255)
MAGENTA = (255, 45, 120)
GREEN = (46, 230, 107)


def font(path, size):
    return ImageFont.truetype(path, size)


def run(cmd, **kw):
    print("+", " ".join(str(c) for c in cmd[:6]), "...", flush=True)
    subprocess.run(cmd, check=True, **kw)


def pipe_frames_to_ffmpeg(frame_iter, out_path, seconds):
    """Feed raw RGB frames from a generator into an ffmpeg encoder."""
    cmd = [
        "ffmpeg", "-y", "-v", "error",
        "-f", "rawvideo", "-pix_fmt", "rgb24",
        "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
        "-an", "-c:v", "libx264", "-pix_fmt", "yuv420p",
        "-crf", "18", "-preset", "medium", "-t", str(seconds),
        str(out_path),
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for frame in frame_iter:
        proc.stdin.write(frame.tobytes())
    proc.stdin.close()
    if proc.wait() != 0:
        raise RuntimeError(f"ffmpeg failed for {out_path}")


# ---------------------------------------------------------------- A --
PROMPT = (
    "Build me a neon breakout game that plays in the browser. "
    "One file, no libraries."
)


def segment_a_frames():
    heading_f = font(DEJAVU_BOLD, 56)
    prompt_f = font(DEJAVU, 40)
    wrapped = textwrap.wrap(PROMPT, width=44)
    total_chars = sum(len(line) for line in wrapped)
    n_frames = 3 * FPS
    for f in range(n_frames):
        img = Image.new("RGB", (W, H), BG)
        d = ImageDraw.Draw(img)
        # card
        d.rectangle([300, 240, 1620, 840], fill=PANEL, outline=MAGENTA, width=3)
        d.rectangle([300, 240, 1620, 330], fill=(9, 12, 28))
        d.text((340, 258), "ONE PROMPT:", font=heading_f, fill=INK)
        d.rectangle([340, 322, 620, 328], fill=MAGENTA)
        # typed prompt
        typed = int(total_chars * min(1.0, max(0.0, (f - 12) / 58)))
        cursor_on = (f // 12) % 2 == 0
        y = 420
        remaining = typed
        for line in wrapped:
            show = line[:remaining]
            remaining -= len(show)
            d.text((360, y), "> " if y == 420 else "  ", font=prompt_f, fill=GREEN)
            d.text((432, y), show, font=prompt_f, fill=(210, 225, 255))
            if remaining <= 0:
                if cursor_on:
                    cx = 432 + d.textlength(show, font=prompt_f)
                    d.rectangle([cx + 6, y + 6, cx + 30, y + 48], fill=CYAN)
                break
            y += 64
        yield img


# ---------------------------------------------------------------- B --
def segment_b_frames():
    lines = GAME_HTML.read_text(encoding="utf8").splitlines()
    code_f = font(DEJAVU, 26)
    bar_f = font(DEJAVU_BOLD, 28)
    status_f = font(DEJAVU, 28)
    line_h = 36
    visible = (H - 64 - 60) // line_h
    target = min(len(lines), 170)
    n_frames = 7 * FPS
    for f in range(n_frames):
        progress = f / (n_frames - 1)
        shown = 1 + int(progress * (target - 1))
        top = max(0, shown - visible)
        img = Image.new("RGB", (W, H), (8, 10, 22))
        d = ImageDraw.Draw(img)
        # title bar
        d.rectangle([0, 0, W, 64], fill=PANEL)
        for i, col in enumerate([(255, 95, 86), (255, 189, 46), (39, 201, 63)]):
            d.ellipse([28 + i * 44, 20, 52 + i * 44, 44], fill=col)
        d.text((190, 16), "game.html", font=bar_f, fill=INK)
        # code
        for row in range(visible):
            idx = top + row
            if idx >= shown or idx >= len(lines):
                break
            y = 76 + row * line_h
            d.text((24, y), f"{idx + 1:>4}", font=code_f, fill=(70, 80, 120))
            text = lines[idx].replace("\t", "  ")
            color = (110, 190, 120) if text.lstrip().startswith("//") else (205, 216, 255)
            d.text((130, y), text[:110], font=code_f, fill=color)
        # caret at the end of the newest line
        if shown <= len(lines):
            last = lines[shown - 1].replace("\t", "  ")[:110]
            row = shown - 1 - top
            if 0 <= row < visible:
                cx = 130 + d.textlength(last, font=code_f)
                if (f // 10) % 2 == 0:
                    d.rectangle([cx + 4, 76 + row * line_h + 4,
                                 cx + 20, 76 + row * line_h + 30], fill=CYAN)
        # status bar
        d.rectangle([0, H - 60, W, H], fill=PANEL)
        dots = "." * (1 + (f // 12) % 3)
        d.text((28, H - 46),
               f"agent: writing game.html{dots}  line {shown} / {len(lines)}",
               font=status_f, fill=CYAN)
        yield img


# ---------------------------------------------------------------- C --
def segment_c(out_path):
    node = subprocess.Popen(
        ["node", str(TOOLS_DIR / "render_frames.mjs"), "390", "20261202", "2"],
        stdout=subprocess.PIPE,
    )
    cmd = [
        "ffmpeg", "-y", "-v", "error",
        "-f", "rawvideo", "-pix_fmt", "rgb24",
        "-s", "1280x720", "-r", str(FPS), "-i", "-",
        "-vf", "scale=1920:1080:flags=neighbor",
        "-an", "-c:v", "libx264", "-pix_fmt", "yuv420p",
        "-crf", "18", "-preset", "medium",
        str(out_path),
    ]
    run(cmd, stdin=node.stdout)
    node.stdout.close()
    if node.wait() != 0:
        raise RuntimeError("render_frames.mjs failed")


# ---------------------------------------------------------------- D --
def segment_d(seg_c_path, out_path):
    still = WORK_DIR / "segD_bg.png"
    run(["ffmpeg", "-y", "-v", "error", "-ss", "8", "-i", str(seg_c_path),
         "-frames:v", "1", str(still)])
    img = Image.open(still).convert("RGB")
    img = ImageEnhance.Brightness(img).enhance(0.32)
    d = ImageDraw.Draw(img)
    line1 = "Built by my AI agent from one prompt"
    line2 = "Come build on make.fun"
    f1 = font(DEJAVU_BOLD, 60)
    f2 = font(DEJAVU_BOLD, 54)
    w1 = d.textlength(line1, font=f1)
    w2 = d.textlength(line2, font=f2)
    d.text(((W - w1) / 2, 440), line1, font=f1, fill=INK)
    d.text(((W - w2) / 2, 540), line2, font=f2, fill=(255, 120, 190))
    img.save(WORK_DIR / "segD.png")
    run(["ffmpeg", "-y", "-v", "error", "-loop", "1", "-t", "3",
         "-i", str(WORK_DIR / "segD.png"),
         "-r", str(FPS), "-c:v", "libx264", "-pix_fmt", "yuv420p",
         "-crf", "18", "-preset", "medium", str(out_path)])


# ------------------------------------------------------------- final --
def assemble(seg_paths, total_seconds):
    base = WORK_DIR / "base.mp4"
    listfile = WORK_DIR / "concat.txt"
    listfile.write_text("".join(f"file '{p}'\n" for p in seg_paths))
    run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0",
         "-i", str(listfile), "-c", "copy", str(base)])

    card_start = total_seconds - 2.5
    code_start = card_start + 1.433
    filt = (
        "[0:v]split=2[base][toblur];"
        f"[toblur]eq=saturation=0.35,gblur=sigma=28,format=rgba,"
        f"fade=t=in:st={card_start}:d=0.8:alpha=1[blur];"
        "[base][blur]overlay=0:0[step1];"
        "[step1][1:v]overlay=0:0:format=auto[step2];"
        f"[step2]drawbox=x=430:y=692:w=9:h=81:color=white:t=fill:"
        f"enable='gte(t,{code_start})',"
        f"drawtext=fontfile={CODE_FONT}:text='{REFERRAL_CODE}':fontsize=62:"
        f"fontcolor=0x191419:x=432:y='733-th/2':enable='gte(t,{code_start})'"
        "[vout]"
    )
    run([
        "ffmpeg", "-y", "-v", "error",
        "-i", str(base),
        "-c:v", "libvpx-vp9", "-itsoffset", str(card_start),
        "-i", str(CARD_PATH),
        "-filter_complex", filt, "-map", "[vout]",
        "-c:v", "libx264", "-pix_fmt", "yuv420p",
        "-crf", "18", "-preset", "medium", "-movflags", "+faststart",
        str(OUT_PATH),
    ])


def main():
    WORK_DIR.mkdir(parents=True, exist_ok=True)
    seg_a = WORK_DIR / "segA.mp4"
    seg_b = WORK_DIR / "segB.mp4"
    seg_c = WORK_DIR / "segC.mp4"
    seg_d = WORK_DIR / "segD.mp4"
    pipe_frames_to_ffmpeg(segment_a_frames(), seg_a, 3)
    pipe_frames_to_ffmpeg(segment_b_frames(), seg_b, 7)
    segment_c(seg_c)
    segment_d(seg_c, seg_d)
    assemble([seg_a, seg_b, seg_c, seg_d], 26)
    print("wrote", OUT_PATH)


if __name__ == "__main__":
    sys.exit(main())
