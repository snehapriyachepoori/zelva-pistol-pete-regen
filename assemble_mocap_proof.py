"""Assembles the 3-second Real Mixamo Human + Horse Mocap Proof Clip + 6-Frame Action Strip."""
import subprocess
from pathlib import Path
from PIL import Image, ImageDraw

BASE = Path(__file__).resolve().parent
FRAMES_DIR = BASE / "mocap_frames"
OUT_FRAMES = BASE / "mocap_frames_out"
REVIEW_DIR = BASE / "mocap_review"
OUT_FRAMES.mkdir(parents=True, exist_ok=True)
REVIEW_DIR.mkdir(parents=True, exist_ok=True)
W, H, FPS = 1080, 1920, 30

frames = sorted(FRAMES_DIR.glob("frame_*.jpg"))
assert frames, "No mocap frames!"
for fp in frames:
    im = Image.open(fp).convert("RGB")
    if im.size != (W, H):
        im = im.resize((W, H), Image.Resampling.LANCZOS)
    im.save(OUT_FRAMES / fp.name, quality=93)

out_mp4 = BASE / "mocap_proof.mp4"
subprocess.run([
    "ffmpeg", "-y", "-framerate", str(FPS),
    "-i", str(OUT_FRAMES / "frame_%05d.jpg"),
    "-c:v", "libx264", "-preset", "medium", "-crf", "17",
    "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(out_mp4)
], check=True)

# 6-frame motion strip (every 0.5s: 0.0s .. 2.5s)
picks = [OUT_FRAMES / f"frame_{i:05d}.jpg" for i in range(0, len(frames), 15)][:6]
tw, th = 270, 480
sheet = Image.new("RGB", (6 * tw, th), (15, 18, 26))
d = ImageDraw.Draw(sheet)
for i, p in enumerate(picks):
    if p.exists():
        sheet.paste(Image.open(p).resize((tw, th), Image.Resampling.LANCZOS), (i * tw, 0))
        d.rectangle([i * tw + 6, 6, i * tw + 68, 28], fill=(0, 0, 0))
        d.text((i * tw + 12, 10), f"{i*0.5:.1f}s", fill=(255, 216, 41))
sheet.save(REVIEW_DIR / "mocap_strip.jpg", quality=93)
print("MOCAP PROOF READY:", out_mp4)
