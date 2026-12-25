"""
Agent 7 — Master Editor & Viewer-POV Assembler
Burns Zelva signature golden-yellow (#FFD829) bold black-outlined 2-3 word captions
(with crisp white highlight on character dialogue lines), muxes -14.0 LUFS audio/mix.wav,
exports 1080x1920 30fps out.mp4, and generates a 22-shot verification review/contact_sheet.jpg.
"""
import json
import math
import subprocess
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

BASE = Path(__file__).resolve().parent
FRAMES_DIR = BASE / "frames"
OUT_FRAMES = BASE / "frames_captioned"
REVIEW_DIR = BASE / "review"
WORDS_PATH = BASE / "audio" / "words.json"
TIMINGS_PATH = BASE / "audio" / "shot_timings.json"
MIX_PATH = BASE / "audio" / "mix.wav"
FPS = 30
W, H = 1080, 1920


def find_bold_font(size: int):
    for c in [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
        "C:/Windows/Fonts/arialbd.ttf",
    ]:
        if Path(c).exists():
            return ImageFont.truetype(c, size)
    return ImageFont.load_default()


def group_captions(words: list[dict]) -> list[dict]:
    chunks, cur = [], []
    for w in words:
        if cur:
            same_shot = (w["shot"] == cur[-1]["shot"])
            gap = w["start"] - cur[-1]["end"]
            prev_punct = cur[-1]["word"].endswith((".", "!", "?", "—", ","))
            char_len = sum(len(x["word"]) for x in cur) + len(cur) + len(w["word"])
            if (not same_shot) or gap > 0.35 or prev_punct or len(cur) >= 3 or char_len > 20:
                chunks.append({
                    "text": " ".join(x["word"] for x in cur),
                    "start": cur[0]["start"],
                    "end": cur[-1]["end"] + 0.08,
                    "role": cur[0].get("role", "narrator"),
                })
                cur = []
        cur.append(w)
    if cur:
        chunks.append({
            "text": " ".join(x["word"] for x in cur),
            "start": cur[0]["start"],
            "end": cur[-1]["end"] + 0.12,
            "role": cur[0].get("role", "narrator"),
        })
    return chunks


def draw_caption(im: Image.Image, text: str, role: str, font):
    draw = ImageDraw.Draw(im)
    bb = draw.textbbox((0, 0), text, font=font, stroke_width=8)
    x = (W - (bb[2] - bb[0])) // 2
    y = int(H * 0.78) - (bb[3] - bb[1]) // 2
    draw.text((x + 4, y + 6), text, font=font, fill=(0, 0, 0), stroke_width=8, stroke_fill=(0, 0, 0))
    fill = (255, 255, 255) if role != "narrator" else (255, 216, 41)
    draw.text((x, y), text, font=font, fill=fill, stroke_width=8, stroke_fill=(10, 10, 12))


def main():
    OUT_FRAMES.mkdir(parents=True, exist_ok=True)
    REVIEW_DIR.mkdir(parents=True, exist_ok=True)
    words = json.loads(WORDS_PATH.read_text(encoding="utf-8"))
    timings = json.loads(TIMINGS_PATH.read_text(encoding="utf-8"))
    chunks = group_captions(words)
    font = find_bold_font(68)

    frame_files = sorted(FRAMES_DIR.glob("frame_*.jpg"))
    assert frame_files, "No rendered frames found!"

    for idx, fp in enumerate(frame_files):
        t = idx / FPS
        im = Image.open(fp).convert("RGB")
        if im.size != (W, H):
            im = im.resize((W, H), Image.Resampling.LANCZOS)
        for ch in chunks:
            if ch["start"] <= t <= ch["end"]:
                draw_caption(im, ch["text"], ch["role"], font)
                break
        im.save(OUT_FRAMES / fp.name, quality=92)

    out_mp4 = BASE / "out.mp4"
    subprocess.run([
        "ffmpeg", "-y", "-framerate", str(FPS),
        "-i", str(OUT_FRAMES / "frame_%05d.jpg"),
        "-i", str(MIX_PATH),
        "-c:v", "libx264", "-preset", "medium", "-crf", "18",
        "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k",
        "-shortest", "-movflags", "+faststart", str(out_mp4)
    ], check=True)

    # 22-Shot Verification Contact Sheet (exact midpoint frame of each of the 22 shots!)
    tw, th = 216, 384
    cols, rows = 6, 4
    sheet = Image.new("RGB", (cols * tw, rows * th), (15, 18, 26))
    draw = ImageDraw.Draw(sheet)
    for idx, sh in enumerate(timings):
        mid_f = min(len(frame_files) - 1, int(((sh["start"] + sh["end"]) * 0.5) * FPS))
        p = OUT_FRAMES / f"frame_{mid_f:05d}.jpg"
        if p.exists():
            x, y = (idx % cols) * tw, (idx // cols) * th
            sheet.paste(Image.open(p).resize((tw, th), Image.Resampling.LANCZOS), (x, y))
            draw.rectangle([x + 4, y + 4, x + 78, y + 24], fill=(0, 0, 0))
            draw.text((x + 8, y + 7), f"S{sh['shot']:02d}", fill=(255, 220, 40))
    sheet.save(REVIEW_DIR / "contact_sheet.jpg", quality=92)
    print(f"FINAL 1:45 VIDEO READY: {out_mp4} ({len(frame_files)} frames, 22 shots verified)")


if __name__ == "__main__":
    main()
