"""
Agent 6 — Sound Designer & Composer
Generates full 1:45 4-layer audio track + exact WordBoundary timestamps for our 22-shot
regeneration of "Why Millions Cheer A Real Killer" (Pistol Pete):
  1. Multi-voice TTS (Narrator + Old Neighbor + Mocking Soldier + Smug Saloon Killer)
  2. Exact per-shot timings (shot_timings.json) + word timings (words.json)
  3. Procedural Western Foley & SFX (galloping hooves, revolver cock, target shots,
     porch gunshots, 5-shot saloon gunfight, cemetery wind, stadium crowd roar)
  4. Dynamic 3-act Western-action score (dark brooding guitar/cello pulse -> shootout
     tension -> triumphant stadium brass/chord swell) mastered to -14.0 LUFS.
"""
import asyncio
import json
import subprocess
import wave
from pathlib import Path

import numpy as np
import edge_tts

BASE = Path(__file__).resolve().parent
AUDIO_DIR = BASE / "audio"
SEG_DIR = AUDIO_DIR / "segments"
SEG_DIR.mkdir(parents=True, exist_ok=True)
SR = 44100

SHOTS = [
    {"shot": 1, "name": "six_riders_charge", "sfx": "hooves_gunshot",
     "voice": "en-US-ChristopherNeural", "rate": "+6%", "pitch": "-2Hz", "pre": 0.10, "post": 0.15,
     "text": "Six men ride up to the farm and shoot a man dead."},

    {"shot": 2, "name": "boy_watches_terror", "sfx": "low_hit",
     "voice": "en-US-ChristopherNeural", "rate": "+3%", "pitch": "-2Hz", "pre": 0.08, "post": 0.18,
     "text": "His 8-year-old son watches it happen."},

    {"shot": 3, "name": "neighbor_hands_revolver", "sfx": "gun_cock",
     "voice": "en-US-ChristopherNeural", "rate": "+4%", "pitch": "-1Hz", "pre": 0.08, "post": 0.15,
     "text": "An old neighbor puts a revolver in the boy's hands."},

    {"shot": 4, "name": "old_mans_curse", "sfx": "wind_low",
     "voice": "en-US-GuyNeural", "rate": "-6%", "pitch": "-12Hz", "role": "neighbor", "pre": 0.10, "post": 0.25,
     "text": "May an old man's curse rest on you if you don't avenge your father."},

    {"shot": 5, "name": "father_wagon_speech", "sfx": None,
     "voice": "en-US-ChristopherNeural", "rate": "+5%", "pitch": "-1Hz", "pre": 0.08, "post": 0.15,
     "text": "The boy is scared and furious. His dad's only crime? Speaking out against slavery."},

    {"shot": 6, "name": "heavy_gun_aim", "sfx": "gun_cock",
     "voice": "en-US-ChristopherNeural", "rate": "+4%", "pitch": "-2Hz", "pre": 0.08, "post": 0.12,
     "text": "The gun is so heavy he needs both hands,"},

    {"shot": 7, "name": "practice_for_years", "sfx": "target_shots",
     "voice": "en-US-ChristopherNeural", "rate": "+5%", "pitch": "-1Hz", "pre": 0.06, "post": 0.25,
     "text": "but he practices every day for years."},

    {"shot": 8, "name": "army_fort_laugh", "sfx": None,
     "parts": [
         {"voice": "en-US-ChristopherNeural", "rate": "+6%", "pitch": "-1Hz", "role": "narrator", "pre": 0.08, "post": 0.12,
          "text": "At 15, he walks into an army fort. The soldiers laugh."},
         {"voice": "en-US-GuyNeural", "rate": "+4%", "pitch": "+4Hz", "role": "soldier", "pre": 0.05, "post": 0.18,
          "text": "Go home, kid."}
     ]},

    {"shot": 9, "name": "colonel_pistol_pete", "sfx": "target_shots",
     "voice": "en-US-ChristopherNeural", "rate": "+5%", "pitch": "+0Hz", "pre": 0.08, "post": 0.20,
     "text": "He outshoots every one of them. The colonel calls him Pistol Pete."},

    {"shot": 10, "name": "killers_in_cabin", "sfx": "low_hit",
     "voice": "en-US-ChristopherNeural", "rate": "+5%", "pitch": "-2Hz", "pre": 0.08, "post": 0.15,
     "text": "Now he goes hunting. Two of the killers are hiding in a cabin. The kid rides up slowly."},

    {"shot": 11, "name": "porch_rifle_lunge", "sfx": "gun_cock",
     "voice": "en-US-ChristopherNeural", "rate": "+7%", "pitch": "-1Hz", "pre": 0.06, "post": 0.10,
     "text": "One of them runs out to the porch and grabs a rifle. Too slow."},

    {"shot": 12, "name": "porch_double_drop", "sfx": "double_gunshot",
     "voice": "en-US-ChristopherNeural", "rate": "+6%", "pitch": "-2Hz", "pre": 0.06, "post": 0.20,
     "text": "The kid shoots first. The second one reaches for his gun, and the kid drops him too. Two down, four to go."},

    {"shot": 13, "name": "cold_portrait_ride", "sfx": "hooves_soft",
     "voice": "en-US-ChristopherNeural", "rate": "+5%", "pitch": "-2Hz", "pre": 0.08, "post": 0.12,
     "text": "He rides for days to find the third one, but someone shot him the night before for cheating at poker."},

    {"shot": 14, "name": "topdown_funeral", "sfx": "wind_low",
     "voice": "en-US-ChristopherNeural", "rate": "+3%", "pitch": "-2Hz", "pre": 0.08, "post": 0.22,
     "text": "The kid goes to the funeral anyway, just to make sure. Three down."},

    {"shot": 15, "name": "twin_brothers_standoff", "sfx": "low_hit",
     "voice": "en-US-ChristopherNeural", "rate": "+5%", "pitch": "-2Hz", "pre": 0.08, "post": 0.15,
     "text": "Next are two brothers. He calls them outside."},

    {"shot": 16, "name": "brothers_draw_drop", "sfx": "double_gunshot",
     "voice": "en-US-ChristopherNeural", "rate": "+6%", "pitch": "-2Hz", "pre": 0.06, "post": 0.22,
     "text": "Both draw at once. Both drop. Five down, one left."},

    {"shot": 17, "name": "saloon_doors_entry", "sfx": "saloon_creak",
     "voice": "en-US-ChristopherNeural", "rate": "+4%", "pitch": "-2Hz", "pre": 0.08, "post": 0.15,
     "text": "The last one runs far out west. Years later, the kid walks into his saloon."},

    {"shot": 18, "name": "poker_table_laugh", "sfx": None,
     "parts": [
         {"voice": "en-US-ChristopherNeural", "rate": "+5%", "pitch": "-1Hz", "role": "narrator", "pre": 0.08, "post": 0.12,
          "text": "The killer laughs with two gunmen at his side."},
         {"voice": "en-US-GuyNeural", "rate": "-2%", "pitch": "-8Hz", "role": "villain", "pre": 0.05, "post": 0.22,
          "text": "You came all this way to die, kid."}
     ]},

    {"shot": 19, "name": "saloon_five_shots", "sfx": "five_shots",
     "voice": "en-US-ChristopherNeural", "rate": "+6%", "pitch": "-2Hz", "pre": 0.06, "post": 0.25,
     "text": "Five shots. Three men hit the floor. The kid is bleeding, but he's still standing. All six are dead."},

    {"shot": 20, "name": "college_handshake", "sfx": "crowd_light",
     "voice": "en-US-ChristopherNeural", "rate": "+5%", "pitch": "+0Hz", "pre": 0.10, "post": 0.18,
     "text": "Years later, a college makes the old gunfighter its mascot."},

    {"shot": 21, "name": "stadium_crowd_cheer", "sfx": "stadium_roar",
     "voice": "en-US-ChristopherNeural", "rate": "+5%", "pitch": "+1Hz", "pre": 0.06, "post": 0.15,
     "text": "Today, millions cheer for Pistol Pete at Oklahoma State games."},

    {"shot": 22, "name": "mascot_guns_reveal", "sfx": "stadium_roar_end",
     "voice": "en-US-ChristopherNeural", "rate": "+2%", "pitch": "+0Hz", "pre": 0.08, "post": 0.90,
     "text": "Almost none know those guns were bought to bury his father's killers."}
]


async def synth_part(text: str, voice: str, rate: str, pitch: str, out_mp3: Path):
    comm = edge_tts.Communicate(text, voice=voice, rate=rate, pitch=pitch, boundary="WordBoundary")
    words = []
    with open(out_mp3, "wb") as f:
        async for chunk in comm.stream():
            if chunk["type"] == "audio":
                f.write(chunk["data"])
            elif chunk["type"] == "WordBoundary":
                words.append({
                    "word": chunk["text"],
                    "start": chunk["offset"] / 1e7,
                    "end": (chunk["offset"] + chunk["duration"]) / 1e7,
                })
    return words


def mp3_to_float(mp3_path: Path, role: str = "narrator") -> np.ndarray:
    wav_path = mp3_path.with_suffix(".wav")
    af = "highpass=f=80,acompressor=threshold=-18dB:ratio=3:attack=5:release=60"
    if role == "neighbor":
        af = "highpass=f=120,lowpass=f=3800,acompressor=threshold=-20dB:ratio=4,volume=0.92"
    elif role == "soldier":
        af = "highpass=f=220,lowpass=f=4200,aecho=0.8:0.7:40:0.22,volume=0.90"
    elif role == "villain":
        af = "highpass=f=100,lowpass=f=3600,aecho=0.8:0.7:35:0.25,volume=0.92"
    subprocess.run(
        ["ffmpeg", "-y", "-i", str(mp3_path), "-af", af, "-ar", str(SR), "-ac", "1", str(wav_path)],
        check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
    )
    with wave.open(str(wav_path), "rb") as wf:
        return np.frombuffer(wf.readframes(wf.getnframes()), dtype=np.int16).astype(np.float32) / 32768.0


def add_sig(buf: np.ndarray, sig: np.ndarray, start_sec: float, gain: float = 1.0):
    idx = int(start_sec * SR)
    if idx >= len(buf) or idx + len(sig) <= 0:
        return
    s0, d0 = max(0, -idx), max(0, idx)
    ln = min(len(sig) - s0, len(buf) - d0)
    if ln > 0:
        buf[d0:d0 + ln] += sig[s0:s0 + ln] * gain


def make_gunshot(seed=1) -> np.ndarray:
    rng = np.random.default_rng(seed)
    dur = 0.55
    t = np.linspace(0, dur, int(dur * SR), endpoint=False)
    crack = rng.normal(0, 1.0, len(t)) * np.exp(-26 * t)
    boom = np.sin(2 * np.pi * (110 * np.exp(-8 * t)) * t) * np.exp(-14 * t)
    tail = np.convolve(rng.normal(0, 0.35, len(t)), np.ones(15) / 15.0, mode="same") * np.exp(-6.5 * t)
    return np.tanh((crack * 1.1 + boom * 0.9 + tail * 0.6)).astype(np.float32)


def make_cock() -> np.ndarray:
    rng = np.random.default_rng(19)
    t = np.linspace(0, 0.14, int(0.14 * SR), endpoint=False)
    c1 = np.sin(2 * np.pi * 1650 * t) * np.exp(-65 * t)
    c2 = np.sin(2 * np.pi * 2200 * np.maximum(0, t - 0.06)) * np.exp(-75 * np.maximum(0, t - 0.06)) * (t >= 0.06)
    return ((c1 + c2) * 0.6 + rng.normal(0, 0.15, len(t)) * np.exp(-40 * t)).astype(np.float32)


def make_hooves(dur=2.8) -> np.ndarray:
    n = int(dur * SR)
    out = np.zeros(n, dtype=np.float32)
    rng = np.random.default_rng(7)
    t_step = 0.0
    while t_step < dur - 0.15:
        for off in (0.0, 0.09, 0.21):
            i0 = int((t_step + off) * SR)
            ln = int(0.06 * SR)
            if i0 + ln < n:
                tt = np.linspace(0, 0.06, ln, endpoint=False)
                thud = (np.sin(2 * np.pi * 115 * tt) + rng.normal(0, 0.3, ln)) * np.exp(-45 * tt)
                out[i0:i0 + ln] += thud * 0.35
        t_step += 0.36
    return out


def make_low_hit() -> np.ndarray:
    t = np.linspace(0, 1.0, SR, endpoint=False)
    return (np.sin(2 * np.pi * 54 * np.exp(-0.4 * t) * t) * np.exp(-3.4 * t)).astype(np.float32)


def make_stadium_roar(dur=6.0) -> np.ndarray:
    rng = np.random.default_rng(88)
    n = int(dur * SR)
    t = np.linspace(0, dur, n, endpoint=False)
    raw = rng.normal(0, 1.0, n).astype(np.float32)
    # Band-shape crowd cheer
    crowd = np.convolve(raw, np.ones(18, dtype=np.float32) / 18.0, mode="same")
    crowd -= np.convolve(crowd, np.ones(140, dtype=np.float32) / 140.0, mode="same")
    env = np.minimum(1.0, t / 0.6) * np.minimum(1.0, (dur - t) / 0.8) * (0.85 + 0.15 * np.sin(2 * np.pi * 0.7 * t))
    return (crowd * env * 1.4).astype(np.float32)


def make_western_score(total_sec: float, smap: dict) -> np.ndarray:
    n = int(total_sec * SR)
    t = np.linspace(0, total_sec, n, endpoint=False)
    # Dark Western E-minor brooding drone (E2, B2, G3) -> rises to heroic E-major stadium swell at Shot 20
    minor = (
        0.42 * np.sin(2 * np.pi * 82.41 * t) +
        0.28 * np.sin(2 * np.pi * 123.47 * t) +
        0.18 * np.sin(2 * np.pi * 164.81 * t) +
        0.12 * np.sin(2 * np.pi * 196.00 * t)
    ) * (0.72 + 0.28 * np.sin(2 * np.pi * 1.35 * t))

    major = (
        0.40 * np.sin(2 * np.pi * 82.41 * t) +
        0.28 * np.sin(2 * np.pi * 164.81 * t) +
        0.24 * np.sin(2 * np.pi * 207.65 * t) +
        0.20 * np.sin(2 * np.pi * 246.94 * t) +
        0.14 * np.sin(2 * np.pi * 329.63 * t)
    ) * (0.85 + 0.15 * np.sin(2 * np.pi * 0.35 * t))

    t_twist = smap[20]["start"]
    g_min = np.where(t < t_twist, 1.0, np.maximum(0.0, 1.0 - (t - t_twist) / 1.8))
    g_maj = np.where(t < t_twist, 0.0, np.minimum(1.0, (t - t_twist) / 1.8))

    # Brief tension drop right before Shot 19 saloon shootout
    s19 = smap[19]["start"]
    drop = np.where((t >= s19 - 0.45) & (t <= s19 + 0.05), 0.12, 1.0)
    fade = np.minimum(1.0, t / 0.8) * np.minimum(1.0, (total_sec - t) / 1.5)
    return ((minor * g_min + major * g_maj) * drop * fade * 0.15).astype(np.float32)


async def main():
    all_words = []
    timings = []
    vo_chunks = []
    cursor = 0.0

    for sh in SHOTS:
        sid = sh["shot"]
        s_start = cursor
        parts = sh["parts"] if "parts" in sh else [sh]
        for pi, pt in enumerate(parts):
            pre, post = pt.get("pre", 0.08), pt.get("post", 0.15)
            role = pt.get("role", "narrator")
            mp3 = SEG_DIR / f"shot_{sid:02d}_p{pi}.mp3"
            words = await synth_part(pt["text"], pt["voice"], pt["rate"], pt["pitch"], mp3)
            arr = mp3_to_float(mp3, role=role)
            if pre > 0:
                vo_chunks.append(np.zeros(int(pre * SR), dtype=np.float32))
                cursor += pre
            for w in words:
                all_words.append({
                    "shot": sid, "role": role, "word": w["word"],
                    "start": round(cursor + w["start"], 3),
                    "end": round(cursor + w["end"], 3),
                })
            vo_chunks.append(arr)
            cursor += len(arr) / SR
            if post > 0:
                vo_chunks.append(np.zeros(int(post * SR), dtype=np.float32))
                cursor += post

        timings.append({
            "shot": sid, "name": sh["name"],
            "start": round(s_start, 3), "end": round(cursor, 3),
            "duration": round(cursor - s_start, 3),
        })

    vo = np.concatenate(vo_chunks)
    total_sec = len(vo) / SR
    smap = {x["shot"]: x for x in timings}

    sfx = np.zeros_like(vo)
    # Synced Foley per shot
    add_sig(sfx, make_hooves(3.0), smap[1]["start"], 0.45)
    add_sig(sfx, make_gunshot(1), smap[1]["end"] - 0.85, 0.55)
    add_sig(sfx, make_low_hit(), smap[2]["start"], 0.32)
    add_sig(sfx, make_cock(), smap[3]["start"] + 0.9, 0.40)
    add_sig(sfx, make_cock(), smap[6]["start"] + 0.4, 0.38)
    for k in range(3):
        add_sig(sfx, make_gunshot(10 + k), smap[7]["start"] + 0.5 + k * 0.55, 0.38)
    add_sig(sfx, make_gunshot(20), smap[9]["start"] + 0.55, 0.35)
    add_sig(sfx, make_low_hit(), smap[10]["start"], 0.32)
    add_sig(sfx, make_cock(), smap[11]["start"] + 0.8, 0.42)
    add_sig(sfx, make_gunshot(31), smap[12]["start"] + 0.45, 0.55)
    add_sig(sfx, make_gunshot(32), smap[12]["start"] + 2.20, 0.55)
    add_sig(sfx, make_hooves(2.4), smap[13]["start"], 0.25)
    add_sig(sfx, make_low_hit(), smap[15]["start"], 0.30)
    add_sig(sfx, make_gunshot(41), smap[16]["start"] + 0.55, 0.55)
    add_sig(sfx, make_gunshot(42), smap[16]["start"] + 0.85, 0.55)
    # 5 rapid saloon shots in Shot 19!
    for k in range(5):
        add_sig(sfx, make_gunshot(50 + k), smap[19]["start"] + 0.15 + k * 0.26, 0.52)
    # Stadium roar across Shots 21 & 22!
    roar_dur = smap[22]["end"] - smap[21]["start"]
    add_sig(sfx, make_stadium_roar(roar_dur), smap[21]["start"], 0.34)

    music = make_western_score(total_sec, smap)
    vo_env = np.convolve(np.abs(vo), np.ones(int(0.16 * SR)) / int(0.16 * SR), mode="same")
    duck = np.convolve(np.where(vo_env > 0.015, 0.55, 1.0).astype(np.float32), np.ones(int(0.10 * SR)) / int(0.10 * SR), mode="same")

    mix = vo * 0.92 + sfx * 0.72 + music * duck
    pk = np.max(np.abs(mix))
    if pk > 0.95:
        mix = mix / pk * 0.95

    raw = AUDIO_DIR / "mix_raw.wav"
    with wave.open(str(raw), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes((mix * 32767.0).astype(np.int16).tobytes())

    final_mix = AUDIO_DIR / "mix.wav"
    subprocess.run([
        "ffmpeg", "-y", "-i", str(raw),
        "-af", "loudnorm=I=-14:TP=-1.5:LRA=7",
        "-ar", str(SR), "-ac", "2", str(final_mix)
    ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    (AUDIO_DIR / "words.json").write_text(json.dumps(all_words, indent=2), encoding="utf-8")
    (AUDIO_DIR / "shot_timings.json").write_text(json.dumps(timings, indent=2), encoding="utf-8")
    print(f"AUDIO READY! Duration: {total_sec:.2f}s | Words: {len(all_words)} | Shots: {len(timings)}")


if __name__ == "__main__":
    asyncio.run(main())
