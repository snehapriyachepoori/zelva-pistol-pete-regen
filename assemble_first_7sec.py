"""Assembles the exact First 7 Seconds (0:00 - 0:07, 210 frames) with real audio, yellow captions & 14-frame strip."""
import json
import subprocess
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

BASE = Path(__file__).resolve().parent
FRAMES_DIR = BASE / "first7_frames"
OUT_FRAMES = BASE / "first7_frames_out"
REVIEW_DIR = BASE / "first7_review"
OUT_FRAMES.mkdir(parents=True, exist_ok=True)
REVIEW_DIR.mkdir(parents=True, exist_ok=True)
W, H, FPS = 1080, 1920, 30


def find_font(size: int):
    for c in [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
        "C:/Windows/Fonts/arialbd.ttf",
    ]:
        if Path(c).exists():
            return ImageFont.truetype(c, size)
    return ImageFont.load_default()


def main():
    font = find_font(68)
    # Trim exact first 7.0 seconds of our mastered 4-layer audio/mix.wav (Shot 01 + Shot 02!)
    audio_7s = BASE / "first7_audio.wav"
    subprocess.run([
        "ffmpeg", "-y", "-i", str(BASE / "audio" / "mix.wav"),
        "-t", "7.0", "-c:a", "pcm_s16le", str(audio_7s)
    ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    words = json.loads((BASE / "audio" / "words.json").read_text(encoding="utf-8"))
    words = [w for w in words if w["start"] < 7.0]
    chunks, cur = [], []
    for w in words:
        if cur:
            if (w["shot"] != cur[-1]["shot"]) or len(cur) >= 3 or cur[-1]["word"].endswith((".", "!", "?")):
                chunks.append({"text": " ".join(x["word"] for x in cur), "start": cur[0]["start"], "end": cur[-1]["end"] + 0.08})
                cur = []
        cur.append(w)
    if cur:
        chunks.append({"text": " ".join(x["word"] for x in cur), "start": cur[0]["start"], "end": cur[-1]["end"] + 0.12})

    frames = sorted(FRAMES_DIR.glob("frame_*.jpg"))
    assert frames, "No first7 frames!"
    for idx, fp in enumerate(frames):
        t = idx / FPS
        im = Image.open(fp).convert("RGB")
        if im.size != (W, H):
            im = im.resize((W, H), Image.Resampling.LANCZOS)
        draw = ImageDraw.Draw(im)
        for ch in chunks:
            if ch["start"] <= t <= ch["end"]:
                bb = draw.textbbox((0, 0), ch["text"], font=font, stroke_width=8)
                x = (W - (bb[2] - bb[0])) // 2
                y = int(H * 0.79) - (bb[3] - bb[1]) // 2
                draw.text((x + 4, y + 6), ch["text"], font=font, fill=(0, 0, 0), stroke_width=8, stroke_fill=(0, 0, 0))
                draw.text((x, y), ch["text"], font=font, fill=(255, 216, 41), stroke_width=8, stroke_fill=(10, 10, 12))
                break
        im.save(OUT_FRAMES / fp.name, quality=93)

    out_mp4 = BASE / "first_7sec.mp4"
    subprocess.run([
        "ffmpeg", "-y", "-framerate", str(FPS),
        "-i", str(OUT_FRAMES / "frame_%05d.jpg"),
        "-i", str(audio_7s),
        "-c:v", "libx264", "-preset", "medium", "-crf", "17",
        "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k",
        "-shortest", "-movflags", "+faststart", str(out_mp4)
    ], check=True)

    # 12-frame Verification Strip (every 0.55s across 0:00 - 7.0s)
    picks = [OUT_FRAMES / f"frame_{i:05d}.jpg" for i in range(0, len(frames), 17)][:12]
    tw, th = 216, 384
    sheet = Image.new("RGB", (6 * tw, 2 * th), (15, 18, 26))
    d = ImageDraw.Draw(sheet)
    for i, p in enumerate(picks):
        if p.exists():
            x, y = (i % 6) * tw, (i // 6) * th
            sheet.paste(Image.open(p).resize((tw, th), Image.Resampling.LANCZOS), (x, y))
            d.rectangle([x + 4, y + 4, x + 64, y + 24], fill=(0, 0, 0))
            d.text((x + 8, y + 7), f"{(i*17)/30:.1f}s", fill=(255, 216, 41))
    sheet.save(REVIEW_DIR / "first7_strip.jpg", quality=93)
    print("FIRST 7 SECONDS READY:", out_mp4)


if __name__ == "__main__":
    main()
