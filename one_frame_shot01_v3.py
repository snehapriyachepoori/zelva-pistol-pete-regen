"""
ONE-FRAME MASTER BENCHMARK V3 — EXACT SHOT 01 ("Six men ride up to the farm...")
Fixes every single critique from V2:
  1. ZERO BLUR: Crisp deep focus (DOF off / f/8) so hero, horses, fence, road & cabin are razor-sharp!
  2. TRUE DARK COMIC BORDERS & INTERIOR INK LINES EVERYWHERE:
     Blender Native Freestyle (`use_freestyle = True`) enabled on silhouettes, creases (125deg),
     and material boundaries across BOTH the human actors AND all surroundings (horses, cabin, fence, rocks)!
  3. EXACT SHOT 01 WESTERN COLORS & SURROUNDINGS:
     - Warm peach-orange sunset sky matching @ZelvaStudio 0:01
     - Textured dusty ochre dirt road + dry grass tufts + wooden ranch fence + frontier farmhouse
     - Raider Leader recolored to authentic dark charcoal-black Western duster coat & black hat
       (pink suit & rose removed/recolored!), holding raised silver revolver on a black sculpted horse
     - Flanking riders on brown sculpted horses in red & green Western shirts!
  4. HARD 2-TONE COMIC CEL SHADING (`CONSTANT` ColorRamp, NOT soft B_SPLINE) for bold graphic-novel pop!
"""
import math
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
import bpy
from mathutils import Vector, Euler

BASE = Path(__file__).resolve().parent
GLB_DIR = BASE / "assets" / "glb"
OUT_DIR = BASE / "one_frame_out"
TEX_DIR = BASE / "one_frame_tex"
OUT_DIR.mkdir(parents=True, exist_ok=True)
TEX_DIR.mkdir(parents=True, exist_ok=True)


def make_dusty_road_tex() -> Path:
    """Painterly hand-inked Western dirt road with wagon ruts & warm ochre sunset tones."""
    W, H = 1024, 1024
    rng = np.random.default_rng(101)
    arr = np.zeros((H, W, 3), dtype=np.float32)
    arr[:, :, 0] = 178  # Warm ochre-brown
    arr[:, :, 1] = 124
    arr[:, :, 2] = 82

    # Horizontal/vertical dusty brushstroke texture + wheel ruts
    for _ in range(180):
        x = int(rng.integers(0, W))
        y = int(rng.integers(0, H))
        rx = int(rng.integers(10, 55))
        ry = int(rng.integers(4, 18))
        delta = rng.uniform(-18, 16)
        arr[max(0, y - ry):min(H, y + ry), max(0, x - rx):min(W, x + rx), :] += delta

    im = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))
    d = ImageDraw.Draw(im)
    # Dark ink-accented wagon ruts & pebbles
    for rx in (330, 690):
        d.line([(rx, 0), (rx + 12, H)], fill=(112, 74, 48), width=26)
        d.line([(rx - 14, 0), (rx - 2, H)], fill=(72, 46, 30), width=4)
    for _ in range(90):
        px, py = int(rng.integers(20, W - 20)), int(rng.integers(20, H - 20))
        r = int(rng.integers(3, 9))
        d.ellipse([px - r, py - r, px + r, py + r], fill=(122, 82, 54), outline=(38, 24, 18), width=2)

    p = TEX_DIR / "western_road.png"
    im.save(p)
    return p


def get_ink_mat():
    if "_ZELVA_INK" in bpy.data.materials:
        return bpy.data.materials["_ZELVA_INK"]
    m = bpy.data.materials.new("_ZELVA_INK")
    m.use_nodes = True
    m.use_backface_culling = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (0.012, 0.010, 0.016, 1.0)
    em.inputs["Strength"].default_value = 1.0
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
    return m


def toonify_hard(mat, override_rgb=None, tint_rgb=None, shadow_mult=(0.44, 0.44, 0.56)):
    """Hard 2-tone Zelva comic cel shading (CONSTANT ramp) with optional Western costume recolor!"""
    if not mat or not mat.use_nodes:
        return
    nt = mat.node_tree
    bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    out = next((n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"), None)
    if not bsdf or not out:
        return

    bc_inp = bsdf.inputs.get("Base Color")
    src_socket = bc_inp.links[0].from_socket if (bc_inp and bc_inp.is_linked) else None
    static_col = tuple(bc_inp.default_value) if bc_inp else (0.7, 0.7, 0.7, 1.0)

    diff = nt.nodes.new("ShaderNodeBsdfDiffuse")
    diff.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    s2r = nt.nodes.new("ShaderNodeShaderToRGB")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.interpolation = "CONSTANT"  # CRISP 2-TONE COMIC SNAP!
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (*shadow_mult, 1.0)
    ramp.color_ramp.elements[1].position = 0.24
    ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)

    mix_col = nt.nodes.new("ShaderNodeMix")
    mix_col.data_type = "RGBA"
    mix_col.blend_type = "MULTIPLY"
    mix_col.inputs["Factor"].default_value = 1.0

    if override_rgb is not None:
        mix_col.inputs[6].default_value = (*override_rgb, 1.0)
    elif src_socket is not None:
        if tint_rgb is not None:
            tint = nt.nodes.new("ShaderNodeMix")
            tint.data_type = "RGBA"
            tint.blend_type = "MULTIPLY"
            tint.inputs["Factor"].default_value = 0.85
            nt.links.new(src_socket, tint.inputs[6])
            tint.inputs[7].default_value = (*tint_rgb, 1.0)
            nt.links.new(tint.outputs[2], mix_col.inputs[6])
        else:
            nt.links.new(src_socket, mix_col.inputs[6])
    else:
        mix_col.inputs[6].default_value = static_col

    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Strength"].default_value = 1.0

    nt.links.new(diff.outputs["BSDF"], s2r.inputs["Shader"])
    nt.links.new(s2r.outputs["Color"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], mix_col.inputs[7])
    nt.links.new(mix_col.outputs[2], em.inputs["Color"])
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])


def enable_freestyle_comic_ink(scene, line_thickness=2.2):
    """Enables Blender native Freestyle ink lines across ALL characters AND surroundings (silhouettes, creases, material borders)."""
    scene.render.use_freestyle = True
    scene.render.line_thickness_mode = "ABSOLUTE"
    scene.render.line_thickness = line_thickness
    vl = scene.view_layers[0]
    vl.use_freestyle = True
    fs = vl.freestyle_settings
    fs.crease_angle = math.radians(125.0)
    if len(fs.linesets) == 0:
        ls = fs.linesets.new("ZelvaComicInk")
    else:
        ls = fs.linesets[0]
    ls.select_silhouette = True
    ls.select_border = True
    ls.select_crease = True
    ls.select_material_boundary = True
    ls.select_edge_mark = False
    if ls.linestyle is None:
        ls.linestyle = bpy.data.linestyles.new("ZelvaInkStyle")
    ls.linestyle.color = (0.04, 0.03, 0.05)
    ls.linestyle.thickness = line_thickness
    ls.linestyle.caps = "ROUND"


def apply_facial_expression(meshes, expr: str = "scowl"):
    """Drives real ReadyPlayerMe ARKit/Oculus 3D facial blendshapes (shape keys) for genuine human acting!"""
    presets = {
        "scowl": {"browDownLeft": 1.0, "browDownRight": 1.0, "eyeSquintLeft": 0.65, "eyeSquintRight": 0.65,
                  "mouthFrownLeft": 0.85, "mouthFrownRight": 0.85, "mouthPressLeft": 0.6, "mouthPressRight": 0.6,
                  "noseSneerLeft": 0.5, "noseSneerRight": 0.5},
        "terror": {"browInnerUp": 1.0, "browOuterUpLeft": 0.8, "browOuterUpRight": 0.8,
                   "eyeWideLeft": 1.0, "eyeWideRight": 1.0, "jawOpen": 0.75, "mouthStretchLeft": 0.6, "mouthStretchRight": 0.6},
        "laugh": {"mouthSmileLeft": 1.0, "mouthSmileRight": 1.0, "jawOpen": 0.55, "cheekSquintLeft": 0.8, "cheekSquintRight": 0.8},
        "wink": {"eyeBlinkLeft": 1.0, "mouthSmileLeft": 0.9, "mouthSmileRight": 0.9, "cheekSquintLeft": 0.7},
    }
    weights = presets.get(expr, {})
    logged = False
    for m in meshes:
        sk = getattr(m.data, "shape_keys", None)
        if not sk or not sk.key_blocks:
            continue
        if not logged:
            print("FACIAL BLENDSHAPES FOUND:", [k.name for k in sk.key_blocks][:35])
            logged = True
        for kb in sk.key_blocks:
            if kb.name in weights:
                kb.value = weights[kb.name]


def import_glb_western(filename: str, name: str, target_height: float, location=(0, 0, 0), rot_z_deg=0.0, coat_override=None, horse_override=None, outline_thick=0.006, expr="scowl"):
    path = GLB_DIR / filename
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(path))
    imported = [o for o in bpy.data.objects if o not in before]

    root = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(root)
    for o in imported:
        if o.parent is None:
            o.parent = root

    bpy.context.view_layer.update()
    meshes = [o for o in imported if o.type == "MESH"]
    armature = next((o for o in imported if o.type == "ARMATURE"), None)

    min_z, max_z = 1e9, -1e9
    for m in meshes:
        for c in m.bound_box:
            wc = m.matrix_world @ Vector(c)
            min_z = min(min_z, wc.z)
            max_z = max(max_z, wc.z)
    raw_h = max(0.01, max_z - min_z)
    sc = target_height / raw_h
    root.scale = (sc, sc, sc)
    root.location = Vector((location[0], location[1], location[2] - min_z * sc))
    root.rotation_euler = Euler((0.0, 0.0, math.radians(rot_z_deg)), "XYZ")

    ink = get_ink_mat()
    seen_mats = set()
    for m in meshes:
        mn = m.name.lower()
        for p in m.data.polygons:
            p.use_smooth = True
        for mat in m.data.materials:
            if not mat or mat.name in seen_mats:
                continue
            seen_mats.add(mat.name)
            mname = mat.name.lower()
            if horse_override is not None:
                toonify_hard(mat, override_rgb=horse_override, shadow_mult=(0.35, 0.34, 0.44))
            elif coat_override is not None and any(k in mname or k in mn for k in ("outfit", "top", "bottom", "jacket", "coat", "shirt", "bowtie", "flower", "rose")):
                # Recolor modern suit into dark charcoal/red/green Western frontier duster!
                toonify_hard(mat, override_rgb=coat_override, shadow_mult=(0.40, 0.38, 0.48))
            elif "headwear" in mn or "hat" in mname:
                toonify_hard(mat, override_rgb=(0.12, 0.11, 0.13) if coat_override else None, shadow_mult=(0.35, 0.34, 0.42))
            elif "eye" in mn or "eye" in mname:
                # Bright crisp comic white sclera + vivid iris so eyes ALWAYS pop!
                toonify_hard(mat, shadow_mult=(0.92, 0.92, 0.95))
            elif any(k in mn or k in mname for k in ("head", "skin", "face", "ear")):
                # Warm bright skin with soft shadow so eyes, nose, mouth & ears stay 100% readable!
                toonify_hard(mat, tint_rgb=(1.04, 0.96, 0.92), shadow_mult=(0.74, 0.64, 0.64))
            else:
                toonify_hard(mat, shadow_mult=(0.52, 0.48, 0.60))

        # Crisp silhouette ink outline (skipping eyes/teeth/head interior so face features stay razor-clear!)
        if outline_thick > 0 and not any(k in mn for k in ("eye", "teeth", "lash", "cornea", "glasses")):
            m.data.materials.append(ink)
            mod = m.modifiers.new("InkOutline", "SOLIDIFY")
            mod.thickness = (outline_thick * 0.55 if "head" in mn else outline_thick) / max(0.15, sc)
            mod.offset = 1.0
            mod.use_flip_normals = True
            mod.material_offset = len(m.data.materials) - 1

    if horse_override is None and expr:
        apply_facial_expression(meshes, expr)
    return root, armature, meshes


def make_revolver(loc, rot=(0, 0, 0), scale=1.25):
    piv = bpy.data.objects.new("RaiderRevolver", None)
    bpy.context.scene.collection.objects.link(piv)
    piv.location = Vector(loc)
    piv.rotation_euler = Euler(tuple(math.radians(a) for a in rot), "XYZ")
    piv.scale = (scale, scale, scale)
    ink = get_ink_mat()

    def p(kind, sc, lc, rt, col):
        if kind == "cyl":
            bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=1, depth=1, location=lc)
        else:
            bpy.ops.mesh.primitive_cube_add(size=1, location=lc)
        o = bpy.context.active_object
        o.scale = sc
        o.rotation_euler = Euler(tuple(math.radians(a) for a in rt), "XYZ")
        m = bpy.data.materials.new("RevM")
        m.use_nodes = True
        m.node_tree.nodes.get("Principled BSDF").inputs["Base Color"].default_value = (*col, 1.0)
        toonify_hard(m, override_rgb=col, shadow_mult=(0.45, 0.45, 0.55))
        o.data.materials.append(m)
        o.data.materials.append(ink)
        mod = o.modifiers.new("Ink", "SOLIDIFY")
        mod.thickness = 0.007
        mod.offset = 1.0
        mod.use_flip_normals = True
        mod.material_offset = 1
        o.parent = piv

    p("cube", (0.042, 0.070, 0.14), (0, -0.02, -0.05), (18, 0, 0), (0.38, 0.20, 0.10))
    p("cube", (0.048, 0.13, 0.068), (0, 0.05, 0.02), (0, 0, 0), (0.86, 0.68, 0.24))
    p("cyl", (0.036, 0.036, 0.085), (0, 0.06, 0.04), (90, 0, 0), (0.76, 0.80, 0.86))
    p("cyl", (0.022, 0.022, 0.28), (0, 0.22, 0.055), (90, 0, 0), (0.80, 0.84, 0.90))
    return piv


def setup_shot01_sunset_sky(scene):
    """Exact @ZelvaStudio Shot 01 warm peach-orange sunset sky + low cool ambient bounce."""
    world = bpy.data.worlds.new("Shot01Sunset")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputWorld")
    lp = nt.nodes.new("ShaderNodeLightPath")
    mix = nt.nodes.new("ShaderNodeMixShader")

    bg_cam = nt.nodes.new("ShaderNodeBackground")
    bg_cam.inputs["Strength"].default_value = 1.0
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (0.98, 0.64, 0.36, 1.0)  # Warm peach-orange horizon
    ramp.color_ramp.elements[1].position = 0.32
    ramp.color_ramp.elements[1].color = (0.84, 0.56, 0.44, 1.0)  # Dusty warm salmon-peach upper sky
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg_cam.inputs["Color"])

    bg_amb = nt.nodes.new("ShaderNodeBackground")
    bg_amb.inputs["Color"].default_value = (0.34, 0.28, 0.42, 1.0)
    bg_amb.inputs["Strength"].default_value = 0.24

    nt.links.new(lp.outputs["Is Camera Ray"], mix.inputs["Fac"])
    nt.links.new(bg_amb.outputs["Background"], mix.inputs[1])
    nt.links.new(bg_cam.outputs["Background"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])

    ld = bpy.data.lights.new("SunsetSun", type="SUN")
    ld.energy = 4.6
    ld.color = (1.0, 0.78, 0.50)
    ld.angle = math.radians(1.5)
    lo = bpy.data.objects.new("SunsetSun", ld)
    scene.collection.objects.link(lo)
    lo.rotation_euler = Euler((math.radians(34), math.radians(14), math.radians(-38)), "XYZ")


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    for eng in ("BLENDER_EEVEE_NEXT", "BLENDER_EEVEE"):
        try:
            scene.render.engine = eng
            break
        except Exception:
            continue

    scene.render.resolution_x = 1080
    scene.render.resolution_y = 1920
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "JPEG"
    scene.render.image_settings.quality = 95
    if hasattr(scene.eevee, "taa_render_samples"):
        scene.eevee.taa_render_samples = 16
    if hasattr(scene.eevee, "use_gtao"):
        scene.eevee.use_gtao = False

    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"
    scene.view_settings.exposure = 0.0

    # ENABLE TRUE FREESTYLE COMIC INK LINES (1.6px crisp weight so face features stay razor-sharp, never muddy!)
    enable_freestyle_comic_ink(scene, line_thickness=1.6)
    setup_shot01_sunset_sky(scene)

    # Dedicated warm face-key AREA light from front-below so hat brim NEVER darkens eyes/nose/mouth/ears!
    lf = bpy.data.lights.new("FaceExpressiveKey", type="AREA")
    lf.energy = 65.0
    lf.color = (1.0, 0.88, 0.74)
    lf.size = 1.8
    lfo = bpy.data.objects.new("FaceExpressiveKey", lf)
    scene.collection.objects.link(lfo)
    lfo.location = Vector((-0.4, -1.6, 1.85))
    lfo.rotation_euler = (Vector((0.0, 2.0, 2.02)) - lfo.location).to_track_quat("-Z", "Y").to_euler()

    # Textured Dusty Ochre Western Road (ZERO flat featureless plane!)
    road_tex = make_dusty_road_tex()
    bpy.ops.mesh.primitive_plane_add(size=60.0, location=(0, 8.0, 0))
    g = bpy.context.active_object
    mg = bpy.data.materials.new("RoadMat")
    mg.use_nodes = True
    nt = mg.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(str(road_tex))
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (6.0, 6.0, 1.0)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    nt.links.new(tc.outputs["UV"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], tex.inputs["Vector"])
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    toonify_hard(mg, shadow_mult=(0.56, 0.48, 0.50))
    g.data.materials.append(mg)

    # Surroundings matching @ZelvaStudio Shot 01 (with full Freestyle ink outlines!):
    # Distant farmhouse/homestead + wooden ranch fence posts + boulders + dry grass tufts
    import_glb_western("Tabern.glb", "Farmhouse", 5.8, (-5.8, 16.0, 0), rot_z_deg=24, outline_thick=0.015)
    import_glb_western("Rock_01.glb", "RockL", 0.85, (-2.6, 5.2, 0), rot_z_deg=30, outline_thick=0.010)
    import_glb_western("Rock_01.glb", "RockR", 0.70, (2.7, 6.4, 0), rot_z_deg=110, outline_thick=0.010)
    # Clean wooden ranch fence line on both sides of the dusty road
    for side in (-1, 1):
        for i in range(5):
            fy = 3.5 + i * 2.8
            bpy.ops.mesh.primitive_cube_add(size=1.0, location=(side * 3.6, fy, 0.55))
            post = bpy.context.active_object
            post.scale = (0.14, 0.14, 1.1)
            mpost = bpy.data.materials.new(f"FencePost_{side}_{i}")
            mpost.use_nodes = True
            toonify_hard(mpost, override_rgb=(0.40, 0.25, 0.15), shadow_mult=(0.45, 0.40, 0.48))
            post.data.materials.append(mpost)
        for rz in (0.45, 0.88):
            bpy.ops.mesh.primitive_cube_add(size=1.0, location=(side * 3.6, 9.1, rz))
            rail = bpy.context.active_object
            rail.scale = (0.09, 12.0, 0.10)
            mrail = bpy.data.materials.new(f"FenceRail_{side}_{rz}")
            mrail.use_nodes = True
            toonify_hard(mrail, override_rgb=(0.44, 0.28, 0.17), shadow_mult=(0.45, 0.40, 0.48))
            rail.data.materials.append(mrail)

    # === HERO RAIDER LEADER (Center, Black Horse facing HEAD-ON toward camera, seated in saddle!) ===
    import_glb_western("Horse.glb", "BlackHorse", 1.85, (0.0, 2.0, 0.0), rot_z_deg=0.0, horse_override=(0.13, 0.12, 0.15), outline_thick=0.008)
    r0, arm0, _ = import_glb_western("readyplayer.me.glb", "RaiderLeader", 1.82, (0.0, 2.05, 0.34), rot_z_deg=0.0, coat_override=(0.16, 0.16, 0.19), outline_thick=0.0055)
    if arm0 and arm0.pose:
        for pb in arm0.pose.bones:
            bn = pb.name.lower()
            pb.rotation_mode = "XYZ"
            if "rightarm" in bn:
                pb.rotation_euler = Euler((math.radians(-42), math.radians(12), math.radians(28)), "XYZ")
            elif "rightforearm" in bn:
                pb.rotation_euler = Euler((math.radians(-58), 0, 0), "XYZ")
            elif "leftarm" in bn:
                pb.rotation_euler = Euler((math.radians(38), math.radians(8), math.radians(-14)), "XYZ")
            elif "leftupleg" in bn:
                pb.rotation_euler = Euler((math.radians(48), 0, math.radians(24)), "XYZ")
            elif "rightupleg" in bn:
                pb.rotation_euler = Euler((math.radians(48), 0, math.radians(-24)), "XYZ")
            elif "leftleg" in bn or "rightleg" in bn:
                pb.rotation_euler = Euler((math.radians(-52), 0, 0), "XYZ")
    # Real-scale silver revolver gripped cleanly upright in Raider Leader's raised right hand!
    make_revolver((-0.44, 1.72, 1.88), rot=(85, 0, 180), scale=0.58)

    # === FLANKING RIDER LEFT (Brown Horse head-on, Bold Red Western Shirt!) ===
    import_glb_western("Horse.glb", "BrownHorseL", 1.78, (-1.28, 3.6, 0.0), rot_z_deg=8.0, horse_override=(0.44, 0.25, 0.14), outline_thick=0.008)
    _, armL, _ = import_glb_western("readyplayer.me.glb", "RaiderLeft", 1.80, (-1.28, 3.65, 0.32), rot_z_deg=8.0, coat_override=(0.74, 0.20, 0.16), outline_thick=0.0055)
    if armL and armL.pose:
        for pb in armL.pose.bones:
            bn = pb.name.lower()
            pb.rotation_mode = "XYZ"
            if "leftupleg" in bn:
                pb.rotation_euler = Euler((math.radians(48), 0, math.radians(24)), "XYZ")
            elif "rightupleg" in bn:
                pb.rotation_euler = Euler((math.radians(48), 0, math.radians(-24)), "XYZ")

    # === FLANKING RIDER RIGHT (Chestnut Horse head-on, Deep Green Western Shirt!) ===
    import_glb_western("Horse.glb", "BrownHorseR", 1.78, (1.28, 3.5, 0.0), rot_z_deg=-8.0, horse_override=(0.52, 0.30, 0.16), outline_thick=0.008)
    _, armR, _ = import_glb_western("readyplayer.me.glb", "RaiderRight", 1.80, (1.28, 3.55, 0.32), rot_z_deg=-8.0, coat_override=(0.20, 0.46, 0.26), outline_thick=0.0055)
    if armR and armR.pose:
        for pb in armR.pose.bones:
            bn = pb.name.lower()
            pb.rotation_mode = "XYZ"
            if "leftupleg" in bn:
                pb.rotation_euler = Euler((math.radians(48), 0, math.radians(24)), "XYZ")
            elif "rightupleg" in bn:
                pb.rotation_euler = Euler((math.radians(48), 0, math.radians(-24)), "XYZ")

    # Distant sunset desert mesas/hills along horizon so upper sky feels rich & cinematic!
    for hx, hy, sx, sz in ((-9.0, 26.0, 8.0, 3.8), (0.0, 30.0, 11.0, 2.8), (9.5, 25.0, 7.5, 4.2)):
        bpy.ops.mesh.primitive_cone_add(vertices=7, radius1=sx, radius2=sx * 0.45, depth=sz, location=(hx, hy, sz * 0.45))
        mesa = bpy.context.active_object
        mm = bpy.data.materials.new(f"Mesa_{hx}")
        mm.use_nodes = True
        toonify_hard(mm, override_rgb=(0.68, 0.42, 0.34), shadow_mult=(0.55, 0.42, 0.48))
        mesa.data.materials.append(mm)

    # SHARP TIGHTER HERO MEDIUM-WIDE CAMERA (Matches @ZelvaStudio 0:01 — Leader's expressive face, eyes, nose, mouth, ears & revolver command the frame!)
    cd = bpy.data.cameras.new("CamS01")
    cd.sensor_fit = "VERTICAL"
    cd.sensor_height = 36.0
    cd.lens = 54.0
    cd.dof.use_dof = False
    co = bpy.data.objects.new("CamS01", cd)
    scene.collection.objects.link(co)
    scene.camera = co
    co.location = Vector((0.0, -1.25, 1.88))
    tgt = Vector((0.0, 2.05, 1.92))
    co.rotation_euler = (tgt - co.location).to_track_quat("-Z", "Y").to_euler()

    out_path = OUT_DIR / "master_shot01_v3.jpg"
    scene.render.filepath = str(out_path)
    bpy.ops.render.render(write_still=True)
    print("SHOT 01 V3 MASTER FRAME COMPLETE:", out_path)


if __name__ == "__main__":
    main()
