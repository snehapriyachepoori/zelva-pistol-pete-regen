"""
Agent 5 — Cinematographer & VFX Supervisor (Full 22-Shot Cloud Blender 5.3 Renderer)
Directs all 22 shots of "Why Millions Cheer A Real Killer" (Pistol Pete, 1:45) with:
  - True 3D human-proportioned rigged toon actors (zero rigid 2D cutouts!)
  - High-end action-director cameras: 360deg orbital arcs, low-angle elevations, OTS through
    blurred foreground listeners/props, window-grid framing, steep top-down bird's-eye funeral,
    and dynamic 1v3 saloon shootout sweeps
  - Synchronized 3D VFX: slow-mo -> fast-mo 3D glowing bullets, muzzle-flash blooms, smoke trails,
    dust clouds, sweat drops, warm-vs-cool split lighting, and shallow optical Depth-of-Field.
"""
import argparse
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector, Euler

BASE = Path(__file__).resolve().parent
if str(BASE) not in sys.path:
    sys.path.insert(0, str(BASE))

from agent3_characters import (
    create_human_actor, pose_human, set_expression,
    make_revolver, make_rifle, toon_mat, make_mesh
)
from agent4_worlds_props import (
    setup_world_sky, make_horse, build_western_ground, build_fence,
    build_cabin_facade, build_saloon_exterior, build_saloon_interior,
    build_stadium, spawn_bullet_and_flash
)

TIMINGS_PATH = BASE / "audio" / "shot_timings.json"
FRAMES_DIR = BASE / "frames"
FPS = 30


def parse_args():
    argv = sys.argv
    argv = argv[argv.index("--") + 1:] if "--" in argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--worker", type=int, default=0)
    p.add_argument("--workers", type=int, default=12)
    p.add_argument("--scale", type=float, default=0.5)  # 540x960 -> Lanczos to 1080x1920
    return p.parse_args(argv)


def reset_scene(scale: float):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    # Clear material cache on fresh scene
    import agent3_characters
    agent3_characters._MAT_CACHE.clear()

    scene = bpy.context.scene
    for eng in ("BLENDER_EEVEE_NEXT", "BLENDER_EEVEE"):
        try:
            scene.render.engine = eng
            break
        except Exception:
            continue
    scene.render.resolution_x = int(1080 * scale)
    scene.render.resolution_y = int(1920 * scale)
    scene.render.resolution_percentage = 100
    scene.render.fps = FPS
    scene.render.image_settings.file_format = "JPEG"
    scene.render.image_settings.quality = 90

    ee = scene.eevee
    if hasattr(ee, "taa_render_samples"):
        ee.taa_render_samples = 6
    if hasattr(ee, "use_gtao"):
        ee.use_gtao = False

    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"
    return scene


def make_camera(scene, lens=42.0, dof_fstop=None):
    cd = bpy.data.cameras.new("CinemaCam")
    cd.sensor_fit = "VERTICAL"
    cd.sensor_height = 36.0
    cd.lens = lens
    if dof_fstop:
        cd.dof.use_dof = True
        cd.dof.aperture_fstop = dof_fstop
    co = bpy.data.objects.new("CinemaCam", cd)
    scene.collection.objects.link(co)
    scene.camera = co
    return co, cd


def aim_camera(cam_obj, cam_data, loc: Vector, target: Vector, roll_deg: float = 0.0):
    cam_obj.location = loc
    direction = target - loc
    rot_quat = direction.to_track_quat("-Z", "Y")
    cam_obj.rotation_euler = rot_quat.to_euler()
    if roll_deg != 0.0:
        cam_obj.rotation_euler.rotate_axis("Z", math.radians(roll_deg))
    if cam_data.dof.use_dof:
        cam_data.dof.focus_distance = direction.length


def ease(u: float) -> float:
    u = max(0.0, min(1.0, u))
    return u * u * (3.0 - 2.0 * u)


def build_and_render_shot(shot_id: int, items: list, scale: float):
    """Builds the 3D scene for shot_id ONCE, then animates & renders all frames assigned to this worker."""
    scene = reset_scene(scale)
    cam, cd = make_camera(scene, lens=42.0)

    actors = {}
    props = {}

    # === BUILD EACH OF THE 22 SHOTS WITH DEDICATED SETS, ACTORS & CAMERA CHOREOGRAPHY ===
    if shot_id == 1:
        # Six men ride up to the farm at sunset (charging head-on!)
        setup_world_sky(scene, (0.35, 0.38, 0.62), (0.98, 0.62, 0.34), (1.0, 0.72, 0.42), 3.4)
        build_western_ground((0.68, 0.48, 0.30))
        build_fence(-10, 10, 8.0)
        for idx, (x, y, hcol, scol, htype) in enumerate([
            (0.0, 2.5, (0.10, 0.09, 0.11), (0.14, 0.14, 0.16), "cowboy"),
            (-1.9, 4.0, (0.38, 0.22, 0.12), (0.76, 0.22, 0.18), "bowler"),
            (1.9, 3.8, (0.44, 0.26, 0.14), (0.22, 0.48, 0.28), "cowboy"),
            (-0.9, 6.2, (0.28, 0.18, 0.12), (0.42, 0.38, 0.32), "cowboy"),
        ]):
            props[f"horse_{idx}"] = make_horse(f"Horse_{idx}", (x, y, 0), rot_z=180, coat=hcol)
            a = create_human_actor(
                f"Raider_{idx}", (x, y, 0.65), rot_z=180, shirt=scol,
                duster=(0.12, 0.12, 0.14) if idx == 0 else None,
                hat=htype, hat_color=(0.14, 0.14, 0.16) if idx < 2 else (0.74, 0.60, 0.38),
                beard_color=(0.52, 0.52, 0.54) if idx == 0 else (0.48, 0.22, 0.12),
                expression="scowl"
            )
            make_revolver(f"Rev_{idx}", a["hand_R"])
            actors[f"r_{idx}"] = a

    elif shot_id == 2:
        # 8-year-old Frank watching in terror inside dark blue-gray cabin
        setup_world_sky(scene, (0.14, 0.18, 0.28), (0.24, 0.28, 0.40), (1.0, 0.78, 0.52), 2.5, (35, 0, -25))
        m_w = toon_mat("CabIn", (0.22, 0.28, 0.38), 0.55)
        make_mesh("cube", "BackWall", (8, 0.3, 6), (0, 2.2, 2.5), (0, 0, 0), m_w, outline=0.0)
        make_mesh("cube", "DoorFrame", (0.25, 0.35, 5), (-1.4, 1.5, 2.2), (0, 0, 0), toon_mat("Trim", (0.12, 0.15, 0.22)), outline=0.015)
        actors["frank"] = create_human_actor(
            "Frank8", (0, 0, 0), rot_z=180, height_scale=0.68,
            shirt=(0.94, 0.92, 0.88), pants=(0.86, 0.44, 0.16), vest=(0.86, 0.44, 0.16),
            hat=None, hair_color=(0.90, 0.76, 0.36), expression="terror"
        )

    elif shot_id == 3:
        # Tight insert: old neighbor puts heavy silver-and-brass revolver in boy's hands
        setup_world_sky(scene, (0.20, 0.24, 0.36), (0.94, 0.62, 0.32), (1.0, 0.78, 0.45), 3.0)
        build_western_ground((0.36, 0.26, 0.18))
        actors["frank"] = create_human_actor(
            "Frank8", (-0.55, 0, 0), rot_z=-90, height_scale=0.68,
            shirt=(0.94, 0.92, 0.88), pants=(0.86, 0.44, 0.16), hat=None, hair_color=(0.90, 0.76, 0.36)
        )
        actors["neighbor"] = create_human_actor(
            "Neighbor", (0.65, 0, 0), rot_z=90, height_scale=1.0,
            shirt=(0.40, 0.42, 0.46), pants=(0.30, 0.40, 0.56), hat="straw", hat_color=(0.76, 0.64, 0.44),
            hair_color=(0.88, 0.88, 0.90), beard_color=(0.88, 0.88, 0.90)
        )
        rev, _ = make_revolver("BigRev", actors["neighbor"]["hand_R"], scale=1.35)
        props["rev"] = rev

    elif shot_id == 4:
        # Old neighbor points backward at Frank's dead father ("May an old man's curse...")
        setup_world_sky(scene, (0.34, 0.40, 0.60), (0.98, 0.64, 0.36), (1.0, 0.74, 0.44), 3.2)
        build_western_ground((0.26, 0.30, 0.40))
        build_fence(-10, 10, 9.0)
        actors["neighbor"] = create_human_actor(
            "Neighbor", (-0.35, 0, 0), rot_z=160, shirt=(0.44, 0.46, 0.50), pants=(0.56, 0.58, 0.62),
            hat="straw", hat_color=(0.78, 0.66, 0.46), hair_color=(0.90, 0.90, 0.92), expression="scowl"
        )
        actors["dad"] = create_human_actor(
            "DeadDad", (0.6, 5.2, 0), rot_z=65, shirt=(0.92, 0.90, 0.86), pants=(0.42, 0.44, 0.48),
            vest=(0.82, 0.24, 0.18), hat=None, hair_color=(0.55, 0.52, 0.48)
        )
        pose_human(actors["dad"], "dead_flat", 0.0)

    elif shot_id == 5:
        # Father giving fiery anti-slavery speech from wagon behind blurred foreground listener (OTS)
        setup_world_sky(scene, (0.48, 0.66, 0.86), (0.94, 0.78, 0.66), (1.0, 0.86, 0.68), 3.2)
        build_western_ground((0.68, 0.56, 0.40))
        cd.dof.use_dof = True
        cd.dof.aperture_fstop = 1.8
        make_mesh("cube", "WagonBed", (2.4, 1.5, 0.9), (0, 2.2, 0.65), (0, 0, 0), toon_mat("WagonW", (0.46, 0.28, 0.16)), outline=0.018)
        actors["dad"] = create_human_actor(
            "DadSpeech", (0, 2.2, 0.65), rot_z=180, shirt=(0.94, 0.92, 0.88),
            vest=(0.84, 0.24, 0.16), pants=(0.42, 0.44, 0.48), hat="straw", hat_color=(0.90, 0.78, 0.40),
            beard_color=(0.48, 0.45, 0.42), expression="angry"
        )
        # Blurred foreground listener (stays still!)
        actors["listener"] = create_human_actor(
            "FGListener", (0.55, -1.6, -0.15), rot_z=10, shirt=(0.32, 0.26, 0.22),
            hat=None, hair_color=(0.34, 0.22, 0.14)
        )

    elif shot_id == 6:
        # 8yo Frank aiming heavy silver revolver two-handed straight at camera (360-style orbital arc!)
        setup_world_sky(scene, (0.18, 0.34, 0.64), (0.98, 0.62, 0.26), (1.0, 0.72, 0.36), 3.5)
        build_western_ground((0.62, 0.54, 0.28))
        build_fence(-10, 10, 7.0)
        make_mesh("sphere", "SunOrb", (2.2, 2.2, 2.2), (6.0, 24.0, 4.5), (0, 0, 0), toon_mat("Sun", (1.0, 0.86, 0.42), emit_strength=3.0), outline=0.0)
        actors["frank"] = create_human_actor(
            "Frank8", (0, 0, 0), rot_z=180, height_scale=0.72,
            shirt=(0.94, 0.92, 0.88), pants=(0.86, 0.44, 0.16), vest=(0.86, 0.44, 0.16),
            hat=None, hair_color=(0.90, 0.76, 0.36), expression="squint"
        )
        make_revolver("HeavyRev", actors["frank"]["hand_R"], scale=1.35)

    elif shot_id == 7:
        # Pre-teen Frank practicing target shooting every day at twilight (side profile + bullet & smoke!)
        setup_world_sky(scene, (0.12, 0.20, 0.42), (0.46, 0.42, 0.54), (1.0, 0.76, 0.46), 3.0)
        build_western_ground((0.36, 0.32, 0.36))
        build_fence(-12, 12, 5.0)
        make_mesh("cyl", "TargetPost", (0.16, 0.16, 1.5), (4.6, 0, 0.75), (0, 0, 0), toon_mat("TPost", (0.28, 0.18, 0.12)), outline=0.015)
        actors["frank"] = create_human_actor(
            "Frank12", (-1.8, 0, 0), rot_z=-90, height_scale=0.84,
            shirt=(0.24, 0.46, 0.72), pants=(0.62, 0.52, 0.36), hat="cowboy", hat_color=(0.76, 0.62, 0.40),
            hair_color=(0.88, 0.74, 0.36), expression="squint"
        )
        _, muzzle = make_revolver("PracRev", actors["frank"]["hand_R"], scale=1.15)
        props["muzzle"] = muzzle

    elif shot_id == 8:
        # 15yo Frank walks into Fort Gibson; two soldiers laugh & point ("Go home, kid.")
        setup_world_sky(scene, (0.46, 0.64, 0.84), (0.94, 0.78, 0.46), (1.0, 0.86, 0.58), 3.2)
        build_western_ground((0.68, 0.54, 0.34))
        make_mesh("cube", "FortWall", (14, 0.5, 4.5), (0, 6.0, 2.2), (0, 0, 0), toon_mat("FortW", (0.44, 0.30, 0.18)), outline=0.020)
        actors["frank"] = create_human_actor(
            "Frank15", (0, 0, 0), rot_z=180, height_scale=0.90,
            shirt=(0.24, 0.46, 0.72), pants=(0.64, 0.54, 0.38), hat="cowboy", hat_color=(0.78, 0.64, 0.42),
            hair_color=(0.88, 0.74, 0.36), expression="neutral"
        )
        for sx, nm in ((-1.15, "SolL"), (1.15, "SolR")):
            actors[nm] = create_human_actor(
                nm, (sx, 0.5, 0), rot_z=180 + (-18 if sx < 0 else 18), height_scale=1.05,
                shirt=(0.14, 0.22, 0.38), pants=(0.44, 0.58, 0.74), hat="kepi", hat_color=(0.14, 0.22, 0.38),
                mustache_color=(0.36, 0.24, 0.14), expression="laugh"
            )

    elif shot_id == 9:
        # Fort colonel shakes Frank's hand & calls him Pistol Pete
        setup_world_sky(scene, (0.48, 0.64, 0.84), (0.92, 0.78, 0.52), (1.0, 0.88, 0.64), 3.2)
        build_western_ground((0.68, 0.56, 0.38))
        actors["frank"] = create_human_actor(
            "Frank15", (-0.62, 0, 0), rot_z=-90, height_scale=0.90,
            shirt=(0.24, 0.46, 0.72), pants=(0.64, 0.54, 0.38), hat="cowboy", hat_color=(0.78, 0.64, 0.42),
            hair_color=(0.88, 0.74, 0.36), expression="neutral"
        )
        actors["colonel"] = create_human_actor(
            "Colonel", (0.62, 0, 0), rot_z=90, height_scale=1.05,
            shirt=(0.14, 0.22, 0.38), vest=(0.90, 0.74, 0.22), pants=(0.44, 0.58, 0.74),
            hat="shako", hat_color=(0.14, 0.22, 0.38), hair_color=(0.94, 0.94, 0.96), beard_color=(0.94, 0.94, 0.96),
            expression="laugh"
        )

    elif shot_id == 10:
        # Symmetrical 4-pane window framing: Two killers hiding inside glowing orange cabin
        setup_world_sky(scene, (0.14, 0.20, 0.34), (0.22, 0.28, 0.44), (1.0, 0.68, 0.28), 3.2)
        m_wall = toon_mat("BlueCab", (0.18, 0.24, 0.36), 0.55)
        m_in = toon_mat("OrangeIn", (0.92, 0.52, 0.18), emit_strength=1.1)
        make_mesh("cube", "InBack", (6, 0.2, 5), (0, 2.5, 2.0), (0, 0, 0), m_in, outline=0.0)
        # 4-pane window mullions in front of killers!
        make_mesh("cube", "MullV", (0.12, 0.12, 4.5), (0, -0.7, 1.6), (0, 0, 0), m_wall, outline=0.012)
        make_mesh("cube", "MullH", (4.5, 0.12, 0.12), (0, -0.7, 1.5), (0, 0, 0), m_wall, outline=0.012)
        actors["k1"] = create_human_actor(
            "Killer1", (-0.52, 0.3, 0), rot_z=180, shirt=(0.76, 0.24, 0.18), vest=(0.20, 0.18, 0.18),
            hat="bowler", hat_color=(0.14, 0.14, 0.16), beard_color=(0.14, 0.12, 0.12), expression="scowl"
        )
        make_rifle("K1Rifle", actors["k1"]["hand_R"])
        actors["k2"] = create_human_actor(
            "Killer2", (0.55, 0.3, 0), rot_z=180, shirt=(0.78, 0.68, 0.30), duster=(0.38, 0.40, 0.44),
            hat="cowboy", hat_color=(0.36, 0.38, 0.42), hair_color=(0.10, 0.10, 0.12), expression="scowl"
        )

    elif shot_id == 11:
        # Killer #1 lunges onto porch grabbing rifle in panic ("Too slow.")
        setup_world_sky(scene, (0.16, 0.20, 0.36), (0.96, 0.58, 0.22), (1.0, 0.68, 0.26), 3.4)
        build_cabin_facade((0, 2.2, 0))
        actors["k1"] = create_human_actor(
            "Killer1", (0, 0.5, 0.35), rot_z=180, shirt=(0.76, 0.24, 0.18), vest=(0.20, 0.18, 0.18),
            hat="bowler", hat_color=(0.14, 0.14, 0.16), beard_color=(0.14, 0.12, 0.12), expression="terror"
        )
        make_rifle("K1Rifle", actors["k1"]["hand_R"], scale=1.15)

    elif shot_id == 12:
        # Porch shoot-first climax: Killer #1 dead on porch steps, Killer #2 draws in glowing orange doorway + SLOW-MO BULLET!
        setup_world_sky(scene, (0.16, 0.18, 0.34), (0.44, 0.34, 0.52), (1.0, 0.62, 0.24), 3.2)
        build_western_ground((0.28, 0.24, 0.34))
        build_cabin_facade((0, 2.4, 0), glow_door=True)
        actors["k1"] = create_human_actor(
            "K1Dead", (0.2, 0.4, 0.05), rot_z=170, shirt=(0.76, 0.24, 0.18), vest=(0.20, 0.18, 0.18),
            hat=None, beard_color=(0.14, 0.12, 0.12)
        )
        pose_human(actors["k1"], "dead_flat", 0.0)
        actors["k2"] = create_human_actor(
            "K2Door", (0.0, 2.1, 0.35), rot_z=180, shirt=(0.82, 0.72, 0.32), duster=(0.38, 0.40, 0.44),
            hat="cowboy", hat_color=(0.36, 0.38, 0.42), hair_color=(0.10, 0.10, 0.12), expression="scowl"
        )
        make_revolver("K2Rev", actors["k2"]["hand_R"])

    elif shot_id == 13:
        # Tight cold portrait close-up of hardened young adult Frank riding for days
        setup_world_sky(scene, (0.36, 0.44, 0.66), (0.94, 0.70, 0.48), (1.0, 0.80, 0.54), 3.2)
        build_western_ground((0.72, 0.58, 0.36))
        cd.dof.use_dof = True
        cd.dof.aperture_fstop = 2.0
        actors["frank"] = create_human_actor(
            "FrankAdult", (0, 0, 0), rot_z=180, height_scale=1.0,
            shirt=(0.24, 0.46, 0.72), pants=(0.64, 0.54, 0.38), hat="cowboy", hat_color=(0.76, 0.62, 0.40),
            hair_color=(0.86, 0.72, 0.34), expression="squint"
        )

    elif shot_id == 14:
        # STEEP TOP-DOWN BIRD'S-EYE FUNERAL! Open blue-lined coffin, Frank + 4 motionless mourners!
        setup_world_sky(scene, (0.46, 0.64, 0.84), (0.92, 0.82, 0.62), (1.0, 0.88, 0.62), 3.4)
        build_western_ground((0.28, 0.50, 0.24))
        # Dug grave dirt + open coffin with blue lining
        make_mesh("cube", "GraveDirt", (1.2, 2.4, 0.12), (0, -2.0, 0.04), (0, 0, 0), toon_mat("Dirt", (0.34, 0.24, 0.16)), outline=0.015)
        make_mesh("cube", "CoffinWood", (1.05, 2.25, 0.45), (0, 0, 0.22), (0, 0, 0), toon_mat("CofW", (0.36, 0.22, 0.12)), outline=0.018)
        make_mesh("cube", "CoffinBlue", (0.88, 2.05, 0.48), (0, 0, 0.25), (0, 0, 0), toon_mat("CofB", (0.28, 0.46, 0.72)), outline=0.0)
        # Crosses
        make_mesh("cube", "CrossV", (0.18, 0.18, 1.6), (-2.2, 1.8, 0.8), (0, 0, 0), toon_mat("Stone", (0.62, 0.62, 0.64)), outline=0.015)
        make_mesh("cube", "CrossH", (0.95, 0.18, 0.18), (-2.2, 1.8, 1.2), (0, 0, 0), toon_mat("Stone", (0.62, 0.62, 0.64)), outline=0.015)
        # Killer #3 inside coffin
        actors["k3"] = create_human_actor("K3Dead", (0, 0, 0.38), rot_z=0, shirt=(0.76, 0.22, 0.18), vest=(0.18, 0.18, 0.20), hat="bowler", hat_color=(0.14, 0.14, 0.16))
        pose_human(actors["k3"], "dead_flat", 0.0)
        # Frank + 4 motionless mourners standing in semicircle (BG STILLNESS RULE!)
        actors["frank"] = create_human_actor("FrankFun", (0, 1.6, 0), rot_z=180, shirt=(0.24, 0.46, 0.72), hat="cowboy", hat_color=(0.76, 0.62, 0.40))
        for idx, (mx, my, mcol, mhat) in enumerate([
            (-1.5, 0.6, (0.42, 0.28, 0.18), "cowboy"),
            (-1.3, -0.8, (0.90, 0.88, 0.84), None),
            (1.4, 0.7, (0.90, 0.88, 0.84), "straw"),
            (1.5, -0.7, (0.94, 0.80, 0.20), None),
        ]):
            actors[f"m_{idx}"] = create_human_actor(f"Mourner_{idx}", (mx, my, 0), rot_z=math.degrees(math.atan2(-my, -mx)) - 90, shirt=mcol, hat=mhat)

    elif shot_id == 15:
        # Twin red-bearded brothers standoff under SALOON overhang (ORBITAL CAMERA ARC!)
        setup_world_sky(scene, (0.44, 0.60, 0.82), (0.94, 0.76, 0.50), (1.0, 0.84, 0.58), 3.2)
        build_western_ground((0.72, 0.58, 0.38))
        build_saloon_exterior((0, 2.8, 0))
        for idx, sx in enumerate((-0.72, 0.72)):
            actors[f"b_{idx}"] = create_human_actor(
                f"Twin_{idx}", (sx, 0.5, 0), rot_z=180, shirt=(0.24, 0.52, 0.30), vest=(0.62, 0.46, 0.28),
                hat="cowboy", hat_color=(0.76, 0.62, 0.40), beard_color=(0.72, 0.26, 0.12), expression="scowl"
            )
            make_revolver(f"BRev_{idx}", actors[f"b_{idx}"]["hand_R"])

    elif shot_id == 16:
        # Both draw at once, both drop -> Frank stands calm holding upright silver revolver in dusty street!
        setup_world_sky(scene, (0.50, 0.70, 0.90), (0.94, 0.82, 0.62), (1.0, 0.88, 0.66), 3.3)
        build_western_ground((0.74, 0.60, 0.42))
        build_saloon_exterior((-5.5, 5.0, 0))
        build_saloon_exterior((5.5, 5.0, 0))
        actors["frank"] = create_human_actor(
            "FrankDuel", (0, 0, 0), rot_z=180, shirt=(0.24, 0.46, 0.72), pants=(0.64, 0.54, 0.38),
            hat="cowboy", hat_color=(0.76, 0.62, 0.40), hair_color=(0.86, 0.72, 0.34), expression="squint"
        )
        _, muzzle = make_revolver("DuelRev", actors["frank"]["hand_R"], scale=1.2)
        props["muzzle"] = muzzle

    elif shot_id == 17:
        # OTS rear shot: Older Frank in dark charcoal duster walks into warm glowing swinging saloon doors
        setup_world_sky(scene, (0.08, 0.12, 0.24), (0.16, 0.22, 0.36), (1.0, 0.70, 0.26), 3.0)
        build_western_ground((0.20, 0.22, 0.30))
        build_saloon_exterior((0, 3.0, 0))
        actors["frank"] = create_human_actor(
            "FrankOld", (0, 0, 0), rot_z=0, shirt=(0.24, 0.38, 0.56), duster=(0.18, 0.20, 0.24),
            hat=None, hair_color=(0.68, 0.56, 0.34)
        )

    elif shot_id == 18:
        # Killer #6 in pink suit laughs at green-felt poker table flanked by 2 duster bodyguards under golden chandelier!
        setup_world_sky(scene, (0.28, 0.16, 0.08), (0.48, 0.26, 0.12), (1.0, 0.78, 0.36), 3.6)
        build_saloon_interior()
        actors["boss"] = create_human_actor(
            "Killer6", (0, 1.5, 0), rot_z=180, shirt=(0.94, 0.80, 0.26), duster=(0.86, 0.44, 0.54),
            hat=None, hair_color=(0.76, 0.76, 0.78), mustache_color=(0.90, 0.90, 0.92), expression="laugh"
        )
        for idx, (gx, hcol) in enumerate(((-1.45, (0.14, 0.14, 0.16)), (1.45, (0.42, 0.26, 0.14)))):
            actors[f"g_{idx}"] = create_human_actor(
                f"Guard_{idx}", (gx, 1.2, 0), rot_z=180, shirt=(0.14, 0.14, 0.16), duster=(0.68, 0.56, 0.38),
                hat="cowboy", hat_color=hcol, mustache_color=(0.12, 0.10, 0.10), expression="scowl"
            )
            make_revolver(f"GRev_{idx}", actors[f"g_{idx}"]["hand_R"])

    elif shot_id == 19:
        # CLIMAX: 5 SHOTS, 3 MEN HIT THE FLOOR! Dynamic orbiting action camera + SLOW-MO -> FAST-MO 3D BULLETS!
        setup_world_sky(scene, (0.18, 0.22, 0.36), (0.58, 0.36, 0.18), (1.0, 0.70, 0.30), 3.5)
        build_saloon_interior()
        actors["frank"] = create_human_actor(
            "FrankClimax", (-1.1, -1.6, 0), rot_z=-18, shirt=(0.24, 0.38, 0.56), duster=(0.54, 0.48, 0.34),
            hat=None, hair_color=(0.68, 0.56, 0.34), expression="squint"
        )
        _, muzzle = make_revolver("ClimaxRev", actors["frank"]["hand_R"], scale=1.25)
        props["muzzle"] = muzzle
        for idx, (ex, ey, scol) in enumerate([
            (0.0, 1.6, (0.86, 0.44, 0.54)),
            (-1.2, 1.2, (0.68, 0.56, 0.38)),
            (1.3, 1.3, (0.68, 0.56, 0.38)),
        ]):
            actors[f"e_{idx}"] = create_human_actor(f"Fallen_{idx}", (ex, ey, 0), rot_z=180, duster=scol, hat="cowboy")

    elif shot_id == 20:
        # College handshake: Older Frank shakes hands with monocled top-hat official while townsfolk cheer behind!
        setup_world_sky(scene, (0.48, 0.56, 0.80), (0.86, 0.78, 0.68), (1.0, 0.88, 0.68), 3.3)
        build_western_ground((0.70, 0.58, 0.42))
        actors["frank"] = create_human_actor(
            "FrankOld", (0.62, 0, 0), rot_z=90, shirt=(0.48, 0.68, 0.84), duster=(0.68, 0.58, 0.40),
            hat="cowboy", hat_color=(0.76, 0.62, 0.40), hair_color=(0.74, 0.68, 0.52), expression="neutral"
        )
        actors["official"] = create_human_actor(
            "Official", (-0.62, 0, 0), rot_z=-90, height_scale=0.90,
            shirt=(0.30, 0.48, 0.74), vest=(0.94, 0.94, 0.96), hat="tophat", hat_color=(0.12, 0.12, 0.14),
            expression="laugh"
        )
        # Moving background townsfolk cheering!
        for idx, cx in enumerate((-2.8, -1.6, 1.6, 2.8)):
            actors[f"bg_{idx}"] = create_human_actor(
                f"Town_{idx}", (cx, 3.8, 0), rot_z=180, shirt=(0.4 + 0.12 * idx, 0.45, 0.6), hat="cowboy"
            )

    elif shot_id == 21:
        # Cheering nighttime stadium crowd (Oklahoma State games!)
        setup_world_sky(scene, (0.06, 0.12, 0.28), (0.14, 0.24, 0.46), (1.0, 0.94, 0.84), 3.6)
        build_stadium()
        colors = [(0.96, 0.44, 0.10), (0.94, 0.80, 0.20), (0.24, 0.48, 0.82), (0.94, 0.94, 0.96)]
        for i in range(8):
            rx = -2.6 + (i % 4) * 1.7
            ry = 6.2 + (i // 4) * 1.6
            rz = 0.0 if i < 4 else 1.1
            actors[f"fan_{i}"] = create_human_actor(
                f"Fan_{i}", (rx, ry, rz), rot_z=180, shirt=colors[i % 4],
                hat="cowboy" if i % 2 == 0 else None, hat_color=(0.96, 0.44, 0.10), expression="cheer"
            )

    elif shot_id == 22:
        # ICONIC TWIST REVEAL: Pistol Pete mascot on night stadium field pointing twin revolvers -> V-pose wink!
        setup_world_sky(scene, (0.05, 0.10, 0.26), (0.14, 0.24, 0.48), (1.0, 0.96, 0.86), 3.8)
        build_stadium()
        actors["pete"] = create_human_actor(
            "PistolPete", (0, 1.2, 0), rot_z=180, height_scale=1.05,
            shirt=(0.20, 0.46, 0.82), vest=(0.82, 0.18, 0.16), pants=(0.18, 0.34, 0.62),
            hat="mascot", hat_color=(0.96, 0.46, 0.10), hair_color=(0.92, 0.78, 0.34),
            mustache_color=(0.82, 0.64, 0.26), mascot_head=True, expression="laugh"
        )
        make_revolver("PeteRevL", actors["pete"]["hand_L"], scale=1.25)
        make_revolver("PeteRevR", actors["pete"]["hand_R"], scale=1.25)

    # === ANIMATE & RENDER EVERY FRAME ASSIGNED TO THIS WORKER ===
    for f, t, sh in items:
        out_file = FRAMES_DIR / f"frame_{f:05d}.jpg"
        if out_file.exists():
            continue
        lt = t - sh["start"]
        dur = max(0.05, sh["duration"])
        u = ease(lt / dur)
        blink = (int(lt * 10) % 24 == 11)
        temp_vfx = []

        # Update dynamic human poses & camera choreography per shot
        if shot_id == 1:
            for idx in range(4):
                actors[f"r_{idx}"]["root"].location.y = (2.5 + idx * 1.1) - lt * 1.35
                props[f"horse_{idx}"].location.y = (2.5 + idx * 1.1) - lt * 1.35
                pose_human(actors[f"r_{idx}"], "ride_gun_up", lt + idx * 0.3)
            aim_camera(cam, cd, Vector((0.4 - 0.8 * u, -2.4, 1.35)), Vector((0, 2.0 - lt * 1.1, 1.85)))

        elif shot_id == 2:
            pose_human(actors["frank"], "terror_hands", lt)
            set_expression(actors["frank"], "terror", blink)
            aim_camera(cam, cd, Vector((0, -2.2 + 0.45 * u, 1.05)), Vector((0, 0, 1.05)))

        elif shot_id == 3:
            pose_human(actors["frank"], "handshake_right", lt)
            pose_human(actors["neighbor"], "handshake_right", lt)
            aim_camera(cam, cd, Vector((0.0, -1.65 + 0.25 * u, 1.25)), Vector((0.05, 0.0, 0.92)))

        elif shot_id == 4:
            pose_human(actors["neighbor"], "point_curse", lt)
            set_expression(actors["neighbor"], "scowl", blink)
            aim_camera(cam, cd, Vector((-0.8 + 0.4 * u, -2.3, 1.48)), Vector((0.0, 1.2, 1.28)))

        elif shot_id == 5:
            pose_human(actors["dad"], "speech_fist", lt)
            set_expression(actors["dad"], "angry", blink)
            aim_camera(cam, cd, Vector((0.65 - 0.35 * u, -2.8, 1.65)), Vector((0.0, 2.2, 1.95)))

        elif shot_id == 6:
            # HIGH-END ACTION ORBIT AROUND 8YO FRANK AIMING HEAVY REVOLVER!
            pose_human(actors["frank"], "aim_two_hands", lt)
            set_expression(actors["frank"], "squint", blink)
            ang = math.radians(-26 + 52 * u)
            rad = 2.4 - 0.35 * u
            aim_camera(cam, cd, Vector((math.sin(ang) * rad, -math.cos(ang) * rad, 1.02)), Vector((0, 0, 1.05)))

        elif shot_id == 7:
            pose_human(actors["frank"], "aim_two_hands", lt)
            set_expression(actors["frank"], "squint", blink)
            # Slow-mo/fast-mo glowing bullet on practice shots
            shot_cyc = (lt % 0.75) / 0.75
            if 0.15 < shot_cyc < 0.48:
                temp_vfx.extend(spawn_bullet_and_flash(f"B7_{f}", Vector((-0.8, 0, 1.25)), Vector((4.5, 0, 1.25)), (shot_cyc - 0.15) / 0.33))
            aim_camera(cam, cd, Vector((1.2, -5.6 + 0.4 * u, 1.35)), Vector((1.2, 0, 1.15)))

        elif shot_id == 8:
            pose_human(actors["frank"], "walk_forward", lt * 0.3)
            pose_human(actors["SolL"], "laugh_point", lt)
            pose_human(actors["SolR"], "laugh_point", lt + 0.5)
            aim_camera(cam, cd, Vector((0, -3.8 + 0.5 * u, 1.40)), Vector((0, 0.2, 1.30)))

        elif shot_id == 9:
            pose_human(actors["frank"], "handshake_right", lt)
            pose_human(actors["colonel"], "handshake_right", lt)
            aim_camera(cam, cd, Vector((-0.3 + 0.6 * u, -3.0, 1.42)), Vector((0, 0, 1.32)))

        elif shot_id == 10:
            pose_human(actors["k1"], "aim_two_hands", lt * 0.2)
            pose_human(actors["k2"], "quick_draw_hover", lt)
            aim_camera(cam, cd, Vector((0, -3.2 + 0.4 * u, 1.45)), Vector((0, 0.3, 1.38)))

        elif shot_id == 11:
            pose_human(actors["k1"], "aim_two_hands", lt)
            set_expression(actors["k1"], "terror", blink)
            aim_camera(cam, cd, Vector((0.35 - 0.35 * u, -2.5 + 0.6 * u, 1.55)), Vector((0, 0.5, 1.65)))

        elif shot_id == 12:
            # Porch shoot-first: Killer #2 draws then drops as glowing 3D bullet streaks in!
            if lt < 2.2:
                pose_human(actors["k2"], "quick_draw_hover", lt)
            else:
                pose_human(actors["k2"], "dead_flat", lt)
            if 1.85 < lt < 2.25:
                temp_vfx.extend(spawn_bullet_and_flash(f"B12_{f}", Vector((0, -2.5, 1.4)), Vector((0, 2.0, 1.5)), (lt - 1.85) / 0.40))
            aim_camera(cam, cd, Vector((0, -4.6 + 0.7 * u, 1.35)), Vector((0, 1.8, 1.30)))

        elif shot_id == 13:
            pose_human(actors["frank"], "ride_gun_up", lt * 0.4)
            set_expression(actors["frank"], "squint", blink)
            aim_camera(cam, cd, Vector((0.25 - 0.5 * u, -1.75, 1.62)), Vector((0, 0, 1.58)))

        elif shot_id == 14:
            # STEEP TOP-DOWN BIRD'S-EYE FUNERAL (mourners stay completely still!)
            aim_camera(cam, cd, Vector((0, -0.4, 8.2 - 0.7 * u)), Vector((0, 0.1, 0.3)))

        elif shot_id == 15:
            # ORBITAL ACTION ARC AROUND TWIN BROTHERS STANDOFF!
            pose_human(actors["b_0"], "quick_draw_hover", lt)
            pose_human(actors["b_1"], "quick_draw_hover", lt + 0.4)
            ang = math.radians(-22 + 44 * u)
            aim_camera(cam, cd, Vector((math.sin(ang) * 3.8, -math.cos(ang) * 3.8, 1.35)), Vector((0, 0.5, 1.30)))

        elif shot_id == 16:
            pose_human(actors["frank"], "aim_shoot_right", lt)
            set_expression(actors["frank"], "squint", blink)
            if 0.50 < lt < 0.90:
                temp_vfx.extend(spawn_bullet_and_flash(f"B16_{f}", Vector((0.3, -0.6, 1.38)), Vector((0.3, -4.2, 1.38)), (lt - 0.50) / 0.40))
            aim_camera(cam, cd, Vector((0.35 - 0.7 * u, -3.2 + 0.4 * u, 1.30)), Vector((0, 0, 1.32)))

        elif shot_id == 17:
            # OTS Rear shot walking into glowing saloon doors
            actors["frank"]["root"].location.y = lt * 0.55
            pose_human(actors["frank"], "walk_forward", lt)
            aim_camera(cam, cd, Vector((0.55, -2.4 + lt * 0.45, 1.55)), Vector((0, 2.8, 1.45)))

        elif shot_id == 18:
            pose_human(actors["boss"], "laugh_point", lt)
            pose_human(actors["g_0"], "quick_draw_hover", lt)
            pose_human(actors["g_1"], "quick_draw_hover", lt + 0.3)
            aim_camera(cam, cd, Vector((-0.5 + 1.0 * u, -3.4 + 0.4 * u, 1.55)), Vector((0, 1.4, 1.40)))

        elif shot_id == 19:
            # 5-SHOT SALOON CLIMAX! Camera sweeps dynamically + 3D slow-mo/fast-mo bullets + 3 men drop!
            pose_human(actors["frank"], "aim_shoot_right", lt)
            for idx, drop_t in enumerate((0.55, 1.15, 1.65)):
                if lt < drop_t:
                    pose_human(actors[f"e_{idx}"], "quick_draw_hover", lt)
                else:
                    pose_human(actors[f"e_{idx}"], "dead_flat", lt)
            # Fire 5 glowing bullets with slow-mo -> fast-mo ramp!
            for k in range(5):
                bt = 0.15 + k * 0.28
                if bt <= lt <= bt + 0.24:
                    prog = ((lt - bt) / 0.24) ** 1.6  # Slow-mo exit -> fast-mo streak!
                    tgt = Vector(((-1.2, 0.0, 1.3)[k % 3], 1.4, 1.35))
                    temp_vfx.extend(spawn_bullet_and_flash(f"B19_{f}_{k}", Vector((-0.85, -1.0, 1.38)), tgt, prog))
            shake = 0.08 * math.sin(lt * 55) if lt < 1.8 else 0.0
            ang = math.radians(-18 + 38 * u)
            aim_camera(cam, cd, Vector((-0.6 + math.sin(ang) * 2.2 + shake, -3.6 + 0.6 * u, 1.55 + shake)), Vector((0, 1.0, 1.25)))

        elif shot_id == 20:
            pose_human(actors["frank"], "handshake_right", lt)
            pose_human(actors["official"], "handshake_right", lt)
            for idx in range(4):
                pose_human(actors[f"bg_{idx}"], "cheer_jump", lt + idx * 0.25)
            aim_camera(cam, cd, Vector((0, -3.4 + 0.4 * u, 1.42)), Vector((0, 0.3, 1.35)))

        elif shot_id == 21:
            # Cheering night stadium crowd jumping & waving!
            for i in range(8):
                pose_human(actors[f"fan_{i}"], "cheer_jump", lt + i * 0.22)
            aim_camera(cam, cd, Vector((-0.6 + 1.2 * u, 2.2, 1.15)), Vector((0, 6.8, 1.85)))

        elif shot_id == 22:
            # ICONIC TWIST REVEAL: Pointing twin revolvers -> Full-body V-pose WINK under stadium floodlights!
            if u < 0.52:
                pose_human(actors["pete"], "aim_two_hands", lt)
                set_expression(actors["pete"], "laugh", False)
                aim_camera(cam, cd, Vector((0, -2.0, 1.75)), Vector((0, 1.2, 1.75)))
            else:
                pose_human(actors["pete"], "mascot_v_pose", lt)
                set_expression(actors["pete"], "wink", False)
                u2 = ease((u - 0.52) / 0.48)
                aim_camera(cam, cd, Vector((0, -2.0 - 2.4 * u2, 1.75 - 0.35 * u2)), Vector((0, 1.2, 1.45)))

        scene.render.filepath = str(out_file)
        bpy.ops.render.render(write_still=True)
        for o in temp_vfx:
            bpy.data.objects.remove(o, do_unlink=True)


def main():
    args = parse_args()
    FRAMES_DIR.mkdir(parents=True, exist_ok=True)
    timings = json.loads(TIMINGS_PATH.read_text(encoding="utf-8"))
    total_sec = timings[-1]["end"]
    total_frames = int(math.ceil(total_sec * FPS))

    by_shot = {}
    for f in range(total_frames):
        if f % args.workers != args.worker:
            continue
        t = f / FPS
        sh = timings[-1]
        for s in timings:
            if s["start"] <= t < s["end"]:
                sh = s
                break
        by_shot.setdefault(sh["shot"], []).append((f, t, sh))

    for sid, items in sorted(by_shot.items()):
        build_and_render_shot(sid, items, args.scale)

    print(f"Worker {args.worker}/{args.workers} DONE ({sum(len(v) for v in by_shot.values())} frames)")


if __name__ == "__main__":
    main()
