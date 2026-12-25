"""
Assembles the 6-second Continuous Highlight Acting Clip (180 frames @ 30fps):
  - Procedural synced Foley: knee-drop dirt thud (0.9s), metallic revolver handoff clink (1.7s),
    whirring revolver-spin clicks (3.4-4.45s), sharp metallic hammer-lock snap (4.48s),
    and deep heroic Western guitar/bass chord swell!
  - Burns crisp golden-yellow black-outlined Zelva captions
  - Builds a 12-frame Action Strip (every 0.5s) so you can inspect the kneel, handoff, 720-deg spin,
    and heroic head turn frame-by-frame!
"""
import subprocess
import wave
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont

BASE = Path(__file__).resolve().parent
FRAMES_DIR = BASE / "highlight_frames"
OUT_FRAMES = BASE / "highlight_frames_out"
REVIEW_DIR = BASE / "highlight_review"
FPS = 30
SR = 44100
W, H = 1080, 1920


def build_audio(out_wav: Path):
    dur = 6.0
    n = int(dur * SR)
    t = np.linspace(0, dur, n, endpoint=False)
    rng = np.random.default_rng(77)
    buf = np.zeros(n, dtype=np.float32)

    def add(sig, st, g=1.0):
        i0 = int(st * SR)
        ln = min(len(sig), n - i0)
        if ln > 0:
            buf[i0:i0 + ln] += sig[:ln] * g

    # 1) Knee-drop dirt thud at 0.85s
    tk = np.linspace(0, 0.28, int(0.28 * SR), endpoint=False)
    thud = (np.sin(2 * np.pi * 82 * np.exp(-6 * tk) * tk) + rng.normal(0, 0.25, len(tk))) * np.exp(-16 * tk)
    add(thud.astype(np.float32), 0.85, 0.55)

    # 2) Metallic revolver handoff clink at 1.65s
    tc = np.linspace(0, 0.18, int(0.18 * SR), endpoint=False)
    clink = (np.sin(2 * np.pi * 1850 * tc) * 0.6 + np.sin(2 * np.pi * 2740 * tc) * 0.4) * np.exp(-32 * tc)
    add(clink.astype(np.float32), 1.65, 0.42)

    # 3) Whirring revolver-spin metallic clicks (3.35s -> 4.42s)
    for k in range(14):
        st = 3.35 + k * 0.078
        ts = np.linspace(0, 0.04, int(0.04 * SR), endpoint=False)
        clk = (np.sin(2 * np.pi * (2100 + k * 55) * ts) + rng.normal(0, 0.2, len(ts))) * np.exp(-90 * ts)
        add(clk.astype(np.float32), st, 0.34)

    # 4) Sharp heroic hammer-lock SNAP at 4.46s + Western bass drop!
    tl = np.linspace(0, 0.22, int(0.22 * SR), endpoint=False)
    snap = (np.sin(2 * np.pi * 2400 * tl) * 0.7 + rng.normal(0, 0.35, len(tl))) * np.exp(-38 * tl)
    add(snap.astype(np.float32), 4.46, 0.65)
    tb = np.linspace(0, 1.5, int(1.5 * SR), endpoint=False)
    boom = np.sin(2 * np.pi * 58 * np.exp(-0.4 * tb) * tb) * np.exp(-2.2 * tb)
    add(boom.astype(np.float32), 4.46, 0.48)

    # 5) Brooding Western E-minor -> heroic swell at 3.0s
    score = (
        0.40 * np.sin(2 * np.pi * 82.41 * t) +
        0.26 * np.sin(2 * np.pi * 123.47 * t) +
        0.18 * np.sin(2 * np.pi * 164.81 * t) +
        0.14 * np.sin(2 * np.pi * np.where(t < 4.45, 196.00, 207.65) * t)
    ) * np.minimum(1.0, t / 0.4) * np.minimum(1.0, (dur - t) / 0.6) * 0.18
    buf += score.astype(np.float32)

    pk = np.max(np.abs(buf))
    if pk > 0.95:
        buf = buf / pk * 0.95

    raw = out_wav.with_name("hl_raw.wav")
    with wave.open(str(raw), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes((buf * 32767.0).astype(np.int16).tobytes())

    subprocess.run([
        "ffmpeg", "-y", "-i", str(raw),
        "-af", "loudnorm=I=-14:TP=-1.5:LRA=7",
        "-ar", str(SR), "-ac", "2", str(out_wav)
    ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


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
    OUT_FRAMES.mkdir(parents=True, exist_ok=True)
    REVIEW_DIR.mkdir(parents=True, exist_ok=True)
    wav = BASE / "highlight_audio.wav"
    build_audio(wav)
    font = find_font(66)

    caps = [
        (0.15, 1.45, "He drops to his knee", (255, 216, 41)),
        (1.50, 2.90, "and hands him the gun.", (255, 216, 41)),
        (3.15, 4.45, "Pistol Pete.", (255, 255, 255)),
        (4.50, 5.85, "Now he goes hunting.", (255, 216, 41)),
    ]

    frames = sorted(FRAMES_DIR.glob("frame_*.jpg"))
    assert frames, "No highlight frames found!"

    for idx, fp in enumerate(frames):
        t = idx / FPS
        im = Image.open(fp).convert("RGB")
        if im.size != (W, H):
            im = im.resize((W, H), Image.Resampling.LANCZOS)
        draw = ImageDraw.Draw(im)
        for s, e, txt, col in caps:
            if s <= t <= e:
                bb = draw.textbbox((0, 0), txt, font=font, stroke_width=8)
                x = (W - (bb[2] - bb[0])) // 2
                y = int(H * 0.80) - (bb[3] - bb[1]) // 2
                draw.text((x + 4, y + 6), txt, font=font, fill=(0, 0, 0), stroke_width=8, stroke_fill=(0, 0, 0))
                draw.text((x, y), txt, font=font, fill=col, stroke_width=8, stroke_fill=(10, 10, 12))
                break
        im.save(OUT_FRAMES / fp.name, quality=93)

    out_mp4 = BASE / "highlight_revolver.mp4"
    subprocess.run([
        "ffmpeg", "-y", "-framerate", str(FPS),
        "-i", str(OUT_FRAMES / "frame_%05d.jpg"),
        "-i", str(wav),
        "-c:v", "libx264", "-preset", "medium", "-crf", "17",
        "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k",
        "-shortest", "-movflags", "+faststart", str(out_mp4)
    ], check=True)

    # 12-frame Action Strip (every 0.5s: 0.0s .. 5.5s)
    picks = [OUT_FRAMES / f"frame_{i:05d}.jpg" for i in range(0, len(frames), 15)][:12]
    tw, th = 216, 384
    sheet = Image.new("RGB", (6 * tw, 2 * th), (15, 18, 26))
    d = ImageDraw.Draw(sheet)
    for i, p in enumerate(picks):
        if p.exists():
            x, y = (i % 6) * tw, (i // 6) * th
            sheet.paste(Image.open(p).resize((tw, th), Image.Resampling.LANCZOS), (x, y))
            d.rectangle([x + 4, y + 4, x + 64, y + 24], fill=(0, 0, 0))
            d.text((x + 8, y + 7), f"{i*0.5:.1f}s", fill=(255, 216, 41))
    sheet.save(REVIEW_DIR / "highlight_action_strip.jpg", quality=92)
    print(f"HIGHLIGHT SCENE READY: {out_mp4} ({len(frames)} frames)")


if __name__ == "__main__":
    main()
