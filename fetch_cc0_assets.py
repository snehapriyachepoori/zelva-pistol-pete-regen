"""
Downloads curated, verified CC0 .glb rigged human models & sculpted Western/frontier props
directly from official CC0 GitHub repositories into assets/glb/.
"""
import urllib.request
from pathlib import Path

BASE = Path(__file__).resolve().parent
GLB_DIR = BASE / "assets" / "glb"
GLB_DIR.mkdir(parents=True, exist_ok=True)

ASSETS = {
    # Real sculpted rigged human characters (KayKit CC0)
    "Rogue.glb": "https://raw.githubusercontent.com/KayKit-Game-Assets/KayKit-Character-Pack-Adventures-1.0/main/addons/kaykit_character_pack_adventures/Characters/gltf/Rogue.glb",
    "Barbarian.glb": "https://raw.githubusercontent.com/KayKit-Game-Assets/KayKit-Character-Pack-Adventures-1.0/main/addons/kaykit_character_pack_adventures/Characters/gltf/Barbarian.glb",
    "Mage.glb": "https://raw.githubusercontent.com/KayKit-Game-Assets/KayKit-Character-Pack-Adventures-1.0/main/addons/kaykit_character_pack_adventures/Characters/gltf/Mage.glb",
    "Knight.glb": "https://raw.githubusercontent.com/KayKit-Game-Assets/KayKit-Character-Pack-Adventures-1.0/main/addons/kaykit_character_pack_adventures/Characters/gltf/Knight.glb",
    # Real sculpted frontier buildings, wagon, fence, barrels, trees (Polygonal Mind CC0)
    "Tabern.glb": "https://raw.githubusercontent.com/ToxSam/cc0-models-Polygonal-Mind/main/projects/medieval-fair/Tabern.glb",
    "Cart.glb": "https://raw.githubusercontent.com/ToxSam/cc0-models-Polygonal-Mind/main/projects/medieval-fair/Cart.glb",
    "Barrel.glb": "https://raw.githubusercontent.com/ToxSam/cc0-models-Polygonal-Mind/main/projects/medieval-fair/Barrel.glb",
    "Fence.glb": "https://raw.githubusercontent.com/ToxSam/cc0-models-Polygonal-Mind/main/projects/MomusPark/Fence_01_Art.glb",
    "Tree_01.glb": "https://raw.githubusercontent.com/ToxSam/cc0-models-Polygonal-Mind/main/projects/MomusPark/Tree_01_Art.glb",
    "Rock_01.glb": "https://raw.githubusercontent.com/ToxSam/cc0-models-Polygonal-Mind/main/projects/MomusPark/Rock_01_Art.glb",
}


def main():
    for fname, url in ASSETS.items():
        dst = GLB_DIR / fname
        if dst.exists() and dst.stat().st_size > 1000:
            print(f"SKIP (exists): {fname} ({dst.stat().st_size // 1024} KB)")
            continue
        print(f"Downloading {fname}...")
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=30) as resp:
            data = resp.read()
        dst.write_bytes(data)
        print(f"  OK: {fname} ({len(data) // 1024} KB)")


if __name__ == "__main__":
    main()
