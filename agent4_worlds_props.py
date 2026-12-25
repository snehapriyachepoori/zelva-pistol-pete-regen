"""
Agent 4 — World, Surroundings, Props & Background Cast (Cloud Blender 5.3)
Builds rich, dark-bordered 3D toon environments, hero props, Zelva warm-vs-cool
color-script skies, and foreground blurred framing elements for all 22 shots.
"""
import math
import bpy
from mathutils import Vector, Euler
from agent3_characters import toon_mat, make_mesh


def setup_world_sky(scene, top_rgb, bottom_rgb, sun_rgb=(1.0, 0.82, 0.55), sun_energy=3.2, sun_rot=(48, 12, -32)):
    """Zelva warm-vs-cool gradient sky + crisp directional toon key light."""
    world = bpy.data.worlds.new("ZelvaSky")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    tc = nt.nodes.new("ShaderNodeTexCoord")

    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (*bottom_rgb, 1.0)
    ramp.color_ramp.elements[1].position = 0.42
    ramp.color_ramp.elements[1].color = (*top_rgb, 1.0)

    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = 1.0
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    # Main key light driving the 2-tone cel shading split
    ldata = bpy.data.lights.new("KeySun", type="SUN")
    ldata.energy = sun_energy
    ldata.color = sun_rgb
    lobj = bpy.data.objects.new("KeySun", ldata)
    scene.collection.objects.link(lobj)
    lobj.rotation_euler = Euler(tuple(math.radians(a) for a in sun_rot), "XYZ")
    return lobj


def make_horse(name: str, loc=(0, 0, 0), rot_z=0.0, coat=(0.14, 0.12, 0.14)):
    piv = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(piv)
    piv.location = Vector(loc)
    piv.rotation_euler = Euler((0, 0, math.radians(rot_z)), "XYZ")
    m_c = toon_mat(f"{name}_coat", coat, 0.50)
    m_m = toon_mat(f"{name}_mane", (0.06, 0.05, 0.06), 0.50)
    make_mesh("cube", f"{name}_body", (0.58, 1.45, 0.62), (0, 0, 1.15), (0, 0, 0), m_c, piv, 0.018)
    make_mesh("cube", f"{name}_neck", (0.28, 0.36, 0.72), (0, 0.68, 1.55), (-32, 0, 0), m_c, piv, 0.015)
    make_mesh("cube", f"{name}_head", (0.24, 0.52, 0.28), (0, 0.96, 1.82), (18, 0, 0), m_c, piv, 0.014)
    make_mesh("cube", f"{name}_mane", (0.10, 0.16, 0.65), (0, 0.54, 1.62), (-32, 0, 0), m_m, piv, 0.010)
    for lx in (-0.22, 0.22):
        for ly in (-0.52, 0.52):
            make_mesh("cyl", f"{name}_leg_{lx}_{ly}", (0.075, 0.075, 0.92), (lx, ly, 0.46), (0, 0, 0), m_c, piv, 0.012)
    return piv


def build_western_ground(color=(0.64, 0.46, 0.30), size=80.0):
    m_g = toon_mat("Ground", color, 0.65)
    return make_mesh("cube", "GroundPlane", (size, size, 0.2), (0, 0, -0.1), (0, 0, 0), m_g, outline=0.0)


def build_fence(x0, x1, y, posts=7):
    m_w = toon_mat("FenceWood", (0.38, 0.24, 0.15), 0.55)
    for i in range(posts):
        px = x0 + (x1 - x0) * (i / max(1, posts - 1))
        make_mesh("cube", f"Post_{i}", (0.12, 0.12, 1.15), (px, y, 0.55), (0, 0, 0), m_w, outline=0.012)
    mid = (x0 + x1) * 0.5
    ln = abs(x1 - x0)
    make_mesh("cube", "RailTop", (ln, 0.08, 0.10), (mid, y, 0.92), (0, 0, 0), m_w, outline=0.010)
    make_mesh("cube", "RailBot", (ln, 0.08, 0.10), (mid, y, 0.48), (0, 0, 0), m_w, outline=0.010)


def build_cabin_facade(loc=(0, 3.0, 0), wall_col=(0.24, 0.28, 0.38), glow_door=True):
    piv = bpy.data.objects.new("Cabin", None)
    bpy.context.scene.collection.objects.link(piv)
    piv.location = Vector(loc)
    m_wall = toon_mat("CabinWall", wall_col, 0.55)
    m_roof = toon_mat("CabinRoof", (0.18, 0.16, 0.24), 0.55)
    m_porch = toon_mat("PorchWood", (0.34, 0.24, 0.18), 0.55)
    m_glow = toon_mat("DoorGlow", (1.0, 0.64, 0.20), emit_strength=1.9)

    make_mesh("cube", "CabinMain", (7.5, 4.0, 3.8), (0, 2.0, 2.1), (0, 0, 0), m_wall, piv, 0.024)
    make_mesh("cone", "CabinRoof", (5.8, 3.4, 1.8), (0, 2.0, 4.9), (0, 0, 45), m_roof, piv, 0.024)
    make_mesh("cube", "PorchDeck", (7.6, 2.2, 0.35), (0, -0.9, 0.18), (0, 0, 0), m_porch, piv, 0.020)
    # Glowing orange doorway
    if glow_door:
        make_mesh("cube", "DoorGlowPane", (1.35, 0.15, 2.35), (0, 0.02, 1.52), (0, 0, 0), m_glow, piv, 0.0)
    return piv


def build_saloon_exterior(loc=(0, 3.5, 0)):
    piv = bpy.data.objects.new("SaloonExt", None)
    bpy.context.scene.collection.objects.link(piv)
    piv.location = Vector(loc)
    m_wall = toon_mat("SaloonWall", (0.28, 0.32, 0.42), 0.55)
    m_sign = toon_mat("SaloonSign", (0.86, 0.72, 0.32), 0.70)
    m_door = toon_mat("BatwingDoor", (0.48, 0.28, 0.16), 0.55)
    m_glow = toon_mat("SaloonGlow", (1.0, 0.68, 0.22), emit_strength=1.7)

    make_mesh("cube", "SaloonBody", (9.0, 4.0, 5.2), (0, 2.0, 2.6), (0, 0, 0), m_wall, piv, 0.025)
    make_mesh("cube", "SaloonSignBoard", (4.8, 0.25, 1.15), (0, -0.1, 4.2), (0, 0, 0), m_sign, piv, 0.020)
    make_mesh("cube", "SaloonOverhang", (9.2, 2.6, 0.25), (0, -1.0, 3.15), (0, 0, 0), m_wall, piv, 0.020)
    make_mesh("cube", "SaloonInnerGlow", (1.8, 0.12, 2.4), (0, 0.04, 1.35), (0, 0, 0), m_glow, piv, 0.0)
    make_mesh("cube", "DoorL", (0.72, 0.10, 1.35), (-0.52, -0.12, 1.25), (0, 0, 14), m_door, piv, 0.015)
    make_mesh("cube", "DoorR", (0.72, 0.10, 1.35), (0.52, -0.12, 1.25), (0, 0, -14), m_door, piv, 0.015)
    return piv


def build_saloon_interior():
    m_floor = toon_mat("SalFloor", (0.42, 0.24, 0.12), 0.55)
    m_wall = toon_mat("SalBackWall", (0.34, 0.18, 0.10), 0.55)
    m_felt = toon_mat("PokerFelt", (0.14, 0.46, 0.24), 0.65)
    m_gold = toon_mat("ChandelierGold", (1.0, 0.78, 0.25), emit_strength=2.2)

    make_mesh("cube", "Floor", (16, 16, 0.2), (0, 0, -0.1), (0, 0, 0), m_floor, outline=0.0)
    make_mesh("cube", "BackWall", (16, 0.4, 8), (0, 5.5, 4.0), (0, 0, 0), m_wall, outline=0.0)
    make_mesh("cube", "BarCounter", (7.5, 1.1, 1.25), (0, 4.2, 0.62), (0, 0, 0), m_floor, outline=0.020)
    # Round green-felt poker table
    make_mesh("cyl", "PokerTable", (1.15, 1.15, 0.12), (0, 0.8, 0.88), (0, 0, 0), m_felt, outline=0.018)
    make_mesh("cyl", "PokerBase", (0.20, 0.20, 0.85), (0, 0.8, 0.42), (0, 0, 0), m_floor, outline=0.015)
    # Glowing chandelier overhead
    make_mesh("cyl", "ChandelierRing", (1.1, 1.1, 0.12), (0, 0.8, 3.6), (0, 0, 0), m_gold, outline=0.012)
    for k in range(6):
        ang = k * (math.pi / 3.0)
        make_mesh("sphere", f"Bulb_{k}", (0.14, 0.14, 0.20), (math.cos(ang) * 0.95, 0.8 + math.sin(ang) * 0.95, 3.8), (0, 0, 0), m_gold, outline=0.0)


def build_stadium():
    m_turf = toon_mat("TurfGreen", (0.14, 0.48, 0.20), 0.70)
    m_line = toon_mat("YardLine", (0.95, 0.96, 0.98), emit_strength=0.9)
    m_stand = toon_mat("Stands", (0.12, 0.16, 0.28), 0.55)
    m_orange = toon_mat("OSUOrange", (0.96, 0.44, 0.10), 0.75)
    m_light = toon_mat("FloodLight", (1.0, 0.96, 0.86), emit_strength=4.5)

    make_mesh("cube", "Field", (40, 40, 0.2), (0, 0, -0.1), (0, 0, 0), m_turf, outline=0.0)
    for y in (-3, 0, 3, 6, 9):
        make_mesh("cube", f"Yard_{y}", (30, 0.16, 0.04), (0, y, 0.02), (0, 0, 0), m_line, outline=0.0)
    # Stadium stands + OSU orange barrier
    make_mesh("cube", "OrangeWall", (28, 0.4, 1.3), (0, 8.5, 0.65), (0, 0, 0), m_orange, outline=0.020)
    for tier in range(5):
        make_mesh("cube", f"Tier_{tier}", (32, 1.8, 1.2), (0, 10.5 + tier * 1.9, 1.2 + tier * 1.1), (0, 0, 0), m_stand, outline=0.020)
    # Blazing floodlight tower directly behind mascot!
    make_mesh("cyl", "TowerPole", (0.28, 0.28, 13.0), (0, 16.0, 6.5), (0, 0, 0), m_stand, outline=0.020)
    make_mesh("cube", "LightBank", (5.2, 0.5, 2.2), (0, 15.6, 12.6), (12, 0, 0), m_light, outline=0.0)


def spawn_bullet_and_flash(name: str, start_pos: Vector, end_pos: Vector, progress: float):
    """Agent 5 VFX helper: glowing slow-mo/fast-mo 3D brass bullet + tapered smoke trail + muzzle flash."""
    m_bul = toon_mat("BulletGlow", (1.0, 0.84, 0.30), emit_strength=3.8)
    m_fl = toon_mat("MuzzleFlash", (1.0, 0.58, 0.12), emit_strength=4.8)
    m_smk = toon_mat("GunSmoke", (0.86, 0.88, 0.94), emit_strength=0.6)

    created = []
    pos = start_pos.lerp(end_pos, progress)
    created.append(make_mesh("cyl", f"{name}_bul", (0.035, 0.035, 0.18), tuple(pos), (90, 0, 0), m_bul, outline=0.008))
    trail_mid = start_pos.lerp(pos, 0.5)
    trail_len = max(0.05, (pos - start_pos).length)
    created.append(make_mesh("cyl", f"{name}_trail", (0.025, 0.025, trail_len), tuple(trail_mid), (90, 0, 0), m_smk, outline=0.0))
    if progress < 0.28:
        sc = 0.32 * (1.0 - progress / 0.28)
        created.append(make_mesh("sphere", f"{name}_flash", (sc, sc * 1.4, sc), tuple(start_pos), (0, 0, 0), m_fl, outline=0.0))
    return created
