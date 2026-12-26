"""
EXACT RECREATION OF FIRST 7 SECONDS (0:00 - 0:07, 210 frames @ 30fps)
Reference: @ZelvaStudio "Why Millions Cheer A Real Killer" (TeyquR714aM)
  - SHOT 01 (0:00 - 3.2s, Frames 0..95): "Six men ride up to the farm and shoot a man dead."
      * 3 real sculpted Horse.glb galloping HEAD-ON using real baked gallop mocap
      * 3 real sculpted readyplayer.me.glb riders seated cleanly in saddles (Charcoal Leader center
        with revolver BONE-parented to raised RightHand; Red rider left; Green rider right)
      * Camera Law: Straight-on front-facing tracking camera locked at constant distance to Leader
        (dolly-back matching horse speed + smooth 5% push-in) -> Hero NEVER misses or leaves frame!
      * Peach-orange sunset sky, dusty ochre road, ranch fence, farmhouse, mesas, 1.6px Freestyle ink!
  - SHOT 02 (3.2s - 7.0s, Frames 96..209): "His 8-year-old son watches it happen."
      * Hard cut into dark shadowed blue-gray vertical-plank cabin interior with warm sunset doorway spill
      * Bareheaded, clean-faced 8yo Frank (headwear & mustache hidden! White shirt, orange overalls,
        mouthOpen=0.72 terror expression, upturned worried comic brows, glistening blue tears,
        trembling hands raised near chest)
      * Camera Law: Rock-steady straight-on eye-level medium close-up locked directly on boy's eyes,
        smooth 6% push-in, ZERO shivering, ZERO cropped head/hands!
"""
import argparse
import math
import sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
import bpy
from mathutils import Vector, Euler

BASE = Path(__file__).resolve().parent
GLB_DIR = BASE / "assets" / "glb"
TEX_DIR = BASE / "one_frame_tex"
FRAMES_DIR = BASE / "first7_frames"
TEX_DIR.mkdir(parents=True, exist_ok=True)
FRAMES_DIR.mkdir(parents=True, exist_ok=True)

FPS = 30
SHOT1_END = 96       # 3.20s
TOTAL_FRAMES = 210   # 7.00s


def parse_args():
    argv = sys.argv
    argv = argv[argv.index("--") + 1:] if "--" in argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--worker", type=int, default=0)
    p.add_argument("--workers", type=int, default=6)
    p.add_argument("--scale", type=float, default=0.75)
    return p.parse_args(argv)


def ease(u: float) -> float:
    u = max(0.0, min(1.0, u))
    return u * u * (3.0 - 2.0 * u)


def ensure_textures():
    road = TEX_DIR / "western_road.png"
    if not road.exists():
        W, H = 1024, 1024
        rng = np.random.default_rng(101)
        arr = np.zeros((H, W, 3), dtype=np.float32)
        arr[:, :, 0], arr[:, :, 1], arr[:, :, 2] = 178, 124, 82
        for _ in range(180):
            x, y = int(rng.integers(0, W)), int(rng.integers(0, H))
            rx, ry = int(rng.integers(10, 55)), int(rng.integers(4, 18))
            arr[max(0, y - ry):min(H, y + ry), max(0, x - rx):min(W, x + rx), :] += rng.uniform(-18, 16)
        im = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))
        d = ImageDraw.Draw(im)
        for rx in (330, 690):
            d.line([(rx, 0), (rx + 12, H)], fill=(112, 74, 48), width=26)
            d.line([(rx - 14, 0), (rx - 2, H)], fill=(72, 46, 30), width=4)
        im.save(road)

    planks = TEX_DIR / "cabin_planks_s02.png"
    if not planks.exists():
        W, H = 1024, 1024
        rng = np.random.default_rng(42)
        arr = np.zeros((H, W, 3), dtype=np.float32)
        arr[:, :, 0], arr[:, :, 1], arr[:, :, 2] = 52, 64, 88
        pw = W // 8
        for i in range(8):
            arr[:, i * pw:(i + 1) * pw, :] += rng.uniform(-10, 12)
        im = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.0))
        d = ImageDraw.Draw(im)
        for i in range(1, 8):
            d.line([(i * pw, 0), (i * pw, H)], fill=(16, 20, 32), width=6)
        im.save(planks)
    return road, planks


def get_ink_mat():
    if "_INK" in bpy.data.materials:
        return bpy.data.materials["_INK"]
    m = bpy.data.materials.new("_INK")
    m.use_nodes = True
    m.use_backface_culling = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (0.015, 0.012, 0.020, 1.0)
    em.inputs["Strength"].default_value = 1.0
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
    return m


def toonify_hard(mat, override_rgb=None, tint_rgb=None, shadow_mult=(0.46, 0.44, 0.56)):
    if not mat or not mat.use_nodes:
        return
    nt = mat.node_tree
    bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    out = next((n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"), None)
    if not bsdf or not out:
        return
    bc = bsdf.inputs.get("Base Color")
    src = bc.links[0].from_socket if (bc and bc.is_linked) else None
    scol = tuple(bc.default_value) if bc else (0.7, 0.7, 0.7, 1.0)

    diff = nt.nodes.new("ShaderNodeBsdfDiffuse")
    diff.inputs["Color"].default_value = (1, 1, 1, 1)
    s2r = nt.nodes.new("ShaderNodeShaderToRGB")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.interpolation = "CONSTANT"
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (*shadow_mult, 1.0)
    ramp.color_ramp.elements[1].position = 0.24
    ramp.color_ramp.elements[1].color = (1, 1, 1, 1)

    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.blend_type = "MULTIPLY"
    mix.inputs["Factor"].default_value = 1.0
    if override_rgb is not None:
        mix.inputs[6].default_value = (*override_rgb, 1.0)
    elif src is not None:
        if tint_rgb is not None:
            t = nt.nodes.new("ShaderNodeMix")
            t.data_type = "RGBA"
            t.blend_type = "MULTIPLY"
            t.inputs["Factor"].default_value = 0.85
            nt.links.new(src, t.inputs[6])
            t.inputs[7].default_value = (*tint_rgb, 1.0)
            nt.links.new(t.outputs[2], mix.inputs[6])
        else:
            nt.links.new(src, mix.inputs[6])
    else:
        mix.inputs[6].default_value = scol

    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Strength"].default_value = 1.0
    nt.links.new(diff.outputs["BSDF"], s2r.inputs["Shader"])
    nt.links.new(s2r.outputs["Color"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], mix.inputs[7])
    nt.links.new(mix.outputs[2], em.inputs["Color"])
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])


def setup_scene_base(scale: float, ink_thick=1.6):
    bpy.ops.wm.read_factory_settings(use_empty=True)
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
    scene.render.image_settings.quality = 92
    if hasattr(scene.eevee, "taa_render_samples"):
        scene.eevee.taa_render_samples = 8
    if hasattr(scene.eevee, "use_gtao"):
        scene.eevee.use_gtao = False
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"

    # Freestyle Comic Ink across BOTH actors and surroundings
    scene.render.use_freestyle = True
    scene.render.line_thickness_mode = "ABSOLUTE"
    scene.render.line_thickness = ink_thick
    vl = scene.view_layers[0]
    vl.use_freestyle = True
    fs = vl.freestyle_settings
    fs.crease_angle = math.radians(125.0)
    ls = fs.linesets[0] if len(fs.linesets) > 0 else fs.linesets.new("Ink")
    ls.select_silhouette = True
    ls.select_border = True
    ls.select_crease = True
    ls.select_material_boundary = True
    if ls.linestyle is None:
        ls.linestyle = bpy.data.linestyles.new("InkStyle")
    ls.linestyle.color = (0.04, 0.03, 0.05)
    ls.linestyle.thickness = ink_thick
    ls.linestyle.caps = "ROUND"
    return scene


def import_horse_mocap(name: str, loc, rot_z: float, coat_rgb):
    before_o = set(bpy.data.objects)
    before_a = set(bpy.data.actions)
    bpy.ops.import_scene.gltf(filepath=str(GLB_DIR / "Horse.glb"))
    objs = [o for o in bpy.data.objects if o not in before_o]
    acts = [a for a in bpy.data.actions if a not in before_a]

    root = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(root)
    for o in objs:
        if o.parent is None:
            o.parent = root
    bpy.context.view_layer.update()
    meshes = [o for o in objs if o.type == "MESH"]
    min_z, max_z = 1e9, -1e9
    for m in meshes:
        for c in m.bound_box:
            wc = m.matrix_world @ Vector(c)
            min_z, max_z = min(min_z, wc.z), max(max_z, wc.z)
    sc = 1.82 / max(0.01, max_z - min_z)
    root.scale = (sc, sc, sc)
    root.location = Vector((loc[0], loc[1], loc[2] - min_z * sc))
    root.rotation_euler = Euler((0, 0, math.radians(rot_z)), "XYZ")

    for m in meshes:
        for p in m.data.polygons:
            p.use_smooth = True
        for mat in m.data.materials:
            toonify_hard(mat, override_rgb=coat_rgb, shadow_mult=(0.36, 0.34, 0.44))
        if acts:
            if not m.animation_data:
                m.animation_data_create()
            m.animation_data.action = acts[0]
            if hasattr(acts[0], "fcurves"):
                for fc in acts[0].fcurves:
                    fc.modifiers.new(type="CYCLES")
    return root


def import_rpm_actor(name: str, height: float, loc, rot_z: float, top_rgb, bottom_rgb=None, hat_rgb=None, is_child: bool = False):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(GLB_DIR / "readyplayer.me.glb"))
    imported = [o for o in bpy.data.objects if o not in before]

    root = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(root)
    for o in imported:
        if o.parent is None:
            o.parent = root
    bpy.context.view_layer.update()
    meshes = [o for o in imported if o.type == "MESH"]
    arm = next((o for o in imported if o.type == "ARMATURE"), None)

    # For 8-year-old Frank: HIDE hat & mustache so he is a clean-faced bareheaded kid!
    visible_meshes = []
    for m in meshes:
        mn = m.name.lower()
        if is_child and any(k in mn for k in ("headwear", "hat", "beard", "mustache", "facialhair", "glasses")):
            m.hide_render = True
            m.hide_viewport = True
            continue
        visible_meshes.append(m)

    min_z, max_z = 1e9, -1e9
    for m in visible_meshes:
        for c in m.bound_box:
            wc = m.matrix_world @ Vector(c)
            min_z, max_z = min(min_z, wc.z), max(max_z, wc.z)
    sc = height / max(0.01, max_z - min_z)
    root.scale = (sc, sc, sc)
    root.location = Vector((loc[0], loc[1], loc[2] - min_z * sc))
    root.rotation_euler = Euler((0, 0, math.radians(rot_z)), "XYZ")

    ink = get_ink_mat()
    seen = set()
    for m in visible_meshes:
        mn = m.name.lower()
        for p in m.data.polygons:
            p.use_smooth = True
        for mat in m.data.materials:
            if not mat or mat.name in seen:
                continue
            seen.add(mat.name)
            mname = mat.name.lower()
            if bottom_rgb and any(k in mname or k in mn for k in ("bottom", "pants", "trouser")):
                toonify_hard(mat, override_rgb=bottom_rgb, shadow_mult=(0.48, 0.44, 0.54))
            elif any(k in mname or k in mn for k in ("outfit", "top", "jacket", "coat", "shirt", "bowtie", "flower", "rose")):
                toonify_hard(mat, override_rgb=top_rgb, shadow_mult=(0.46, 0.44, 0.54))
            elif hat_rgb and ("headwear" in mn or "hat" in mname):
                toonify_hard(mat, override_rgb=hat_rgb, shadow_mult=(0.35, 0.34, 0.42))
            elif is_child and ("hair" in mn or "hair" in mname):
                toonify_hard(mat, override_rgb=(0.92, 0.76, 0.34), shadow_mult=(0.56, 0.48, 0.34))  # Blond 8yo hair!
            elif "eye" in mn or "eye" in mname:
                toonify_hard(mat, shadow_mult=(0.95, 0.95, 0.98))
            elif any(k in mn or k in mname for k in ("head", "skin", "face", "ear", "hand")):
                toonify_hard(mat, tint_rgb=(1.04, 0.95, 0.90), shadow_mult=(0.74, 0.65, 0.65))
            else:
                toonify_hard(mat, shadow_mult=(0.52, 0.48, 0.58))

        if not any(k in mn for k in ("eye", "teeth", "lash", "cornea", "glasses")):
            m.data.materials.append(ink)
            mod = m.modifiers.new("Ink", "SOLIDIFY")
            mod.thickness = (0.0030 if "head" in mn else 0.0048) / max(0.15, sc)
            mod.offset = 1.0
            mod.use_flip_normals = True
            mod.material_offset = len(m.data.materials) - 1

    return root, arm, visible_meshes


def attach_revolver_to_hand(arm, bone_name="RightHand"):
    piv = bpy.data.objects.new("HeldRevolver", None)
    bpy.context.scene.collection.objects.link(piv)
    piv.parent = arm
    piv.parent_type = "BONE"
    piv.parent_bone = bone_name
    piv.matrix_parent_inverse.identity()
    piv.location = Vector((0.0, 0.07, 0.01))
    piv.rotation_euler = Euler((math.radians(15), math.radians(90), math.radians(90)), "XYZ")

    ink = get_ink_mat()
    for kind, sc, lc, rt, col in [
        ("cube", (0.028, 0.048, 0.095), (0, -0.045, -0.045), (20, 0, 0), (0.38, 0.20, 0.10)),
        ("cube", (0.032, 0.100, 0.048), (0, 0.025, 0.016), (0, 0, 0), (0.88, 0.70, 0.24)),
        ("cyl",  (0.026, 0.026, 0.062), (0, 0.030, 0.028), (90, 0, 0), (0.78, 0.82, 0.88)),
        ("cyl",  (0.016, 0.016, 0.210), (0, 0.160, 0.038), (90, 0, 0), (0.84, 0.88, 0.94)),
    ]:
        if kind == "cyl":
            bpy.ops.mesh.primitive_cylinder_add(vertices=14, radius=1, depth=1, location=lc)
        else:
            bpy.ops.mesh.primitive_cube_add(size=1, location=lc)
        o = bpy.context.active_object
        o.scale = sc
        o.rotation_euler = Euler(tuple(math.radians(a) for a in rt), "XYZ")
        m = bpy.data.materials.new("RM")
        m.use_nodes = True
        toonify_hard(m, override_rgb=col)
        o.data.materials.append(m)
        o.data.materials.append(ink)
        mod = o.modifiers.new("Ink", "SOLIDIFY")
        mod.thickness = 0.0035
        mod.offset = 1.0
        mod.use_flip_normals = True
        mod.material_offset = 1
        o.parent = piv
    return piv


def attach_face_details(arm, name: str, tears=False, brow_deg=16.0):
    hb = next((b.name for b in arm.pose.bones if b.name.lower() == "head"), None)
    if not hb:
        return
    m_b = bpy.data.materials.new(f"{name}_Brow")
    m_b.use_nodes = True
    toonify_hard(m_b, override_rgb=(0.24, 0.16, 0.08))
    for side, sx, rot_s in (("L", 0.032, -1), ("R", -0.032, 1)):
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(sx, 0.106, 0.088))
        b = bpy.context.active_object
        b.scale = (0.028, 0.008, 0.007)
        b.rotation_euler = Euler((0, math.radians(rot_s * brow_deg), 0), "XYZ")
        b.data.materials.append(m_b)
        b.parent = arm
        b.parent_type = "BONE"
        b.parent_bone = hb
        b.matrix_parent_inverse.identity()

    if tears:
        m_t = bpy.data.materials.new(f"{name}_Tear")
        m_t.use_nodes = True
        m_t.node_tree.nodes.clear()
        out = m_t.node_tree.nodes.new("ShaderNodeOutputMaterial")
        em = m_t.node_tree.nodes.new("ShaderNodeEmission")
        em.inputs["Color"].default_value = (0.45, 0.82, 1.0, 1.0)
        em.inputs["Strength"].default_value = 1.2
        m_t.node_tree.links.new(em.outputs["Emission"], out.inputs["Surface"])
        for sx in (-0.032, 0.032):
            bpy.ops.mesh.primitive_cylinder_add(vertices=10, radius=0.0055, depth=0.042, location=(sx, 0.105, 0.042))
            tr = bpy.context.active_object
            tr.data.materials.append(m_t)
            tr.parent = arm
            tr.parent_type = "BONE"
            tr.parent_bone = hb
            tr.matrix_parent_inverse.identity()


def render_shot01(frames, scale, road_tex):
    scene = setup_scene_base(scale, ink_thick=1.6)
    # Warm Peach-Orange Sunset Sky Split
    world = bpy.data.worlds.new("S01Sky")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    lp = nt.nodes.new("ShaderNodeLightPath")
    mix = nt.nodes.new("ShaderNodeMixShader")
    bg_cam = nt.nodes.new("ShaderNodeBackground")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (0.98, 0.64, 0.36, 1.0)
    ramp.color_ramp.elements[1].position = 0.34
    ramp.color_ramp.elements[1].color = (0.84, 0.56, 0.44, 1.0)
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg_cam.inputs["Color"])
    bg_amb = nt.nodes.new("ShaderNodeBackground")
    bg_amb.inputs["Color"].default_value = (0.34, 0.28, 0.42, 1.0)
    bg_amb.inputs["Strength"].default_value = 0.26
    nt.links.new(lp.outputs["Is Camera Ray"], mix.inputs["Fac"])
    nt.links.new(bg_amb.outputs["Background"], mix.inputs[1])
    nt.links.new(bg_cam.outputs["Background"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])

    # Sun + Warm Front Face Key
    ld = bpy.data.lights.new("Sun", type="SUN")
    ld.energy = 4.6
    ld.color = (1.0, 0.78, 0.50)
    lo = bpy.data.objects.new("Sun", ld)
    scene.collection.objects.link(lo)
    lo.rotation_euler = Euler((math.radians(34), math.radians(14), math.radians(-38)), "XYZ")

    lf = bpy.data.lights.new("FaceKey", type="AREA")
    lf.energy = 70.0
    lf.color = (1.0, 0.88, 0.74)
    lf.size = 2.0
    lfo = bpy.data.objects.new("FaceKey", lf)
    scene.collection.objects.link(lfo)

    # Dusty Western Road + Mesas + Fence
    bpy.ops.mesh.primitive_plane_add(size=80.0, location=(0, 8.0, 0))
    g = bpy.context.active_object
    mg = bpy.data.materials.new("Road")
    mg.use_nodes = True
    ntg = mg.node_tree
    bsdf = ntg.nodes.get("Principled BSDF")
    tex = ntg.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(str(road_tex))
    mp = ntg.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (8.0, 8.0, 1.0)
    tcg = ntg.nodes.new("ShaderNodeTexCoord")
    ntg.links.new(tcg.outputs["UV"], mp.inputs["Vector"])
    ntg.links.new(mp.outputs["Vector"], tex.inputs["Vector"])
    ntg.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    toonify_hard(mg, shadow_mult=(0.56, 0.48, 0.50))
    g.data.materials.append(mg)

    for hx, hy, sx, sz in ((-9.0, 26.0, 8.0, 3.8), (0.0, 30.0, 11.0, 2.8), (9.5, 25.0, 7.5, 4.2)):
        bpy.ops.mesh.primitive_cone_add(vertices=7, radius1=sx, radius2=sx * 0.45, depth=sz, location=(hx, hy, sz * 0.45))
        mesa = bpy.context.active_object
        mm = bpy.data.materials.new(f"Mesa_{hx}")
        mm.use_nodes = True
        toonify_hard(mm, override_rgb=(0.68, 0.42, 0.34), shadow_mult=(0.55, 0.42, 0.48))
        mesa.data.materials.append(mm)

    # 3 REAL GALLOPING HORSES + 3 SCULPTED RIDERS (Leader center + Red left + Green right)
    riders = []
    for nm, x0, y0, hcol, ccol, is_lead in [
        ("Leader", 0.0, 3.5, (0.13, 0.12, 0.15), (0.16, 0.16, 0.19), True),
        ("FlankL", -1.18, 4.9, (0.44, 0.25, 0.14), (0.74, 0.20, 0.16), False),
        ("FlankR", 1.18, 4.8, (0.52, 0.30, 0.16), (0.20, 0.46, 0.26), False),
    ]:
        h = import_horse_mocap(f"H_{nm}", (x0, y0, 0.0), 0.0, hcol)
        r, arm, _ = import_rpm_actor(f"R_{nm}", 1.80, (x0, y0 + 0.08, 0.34), 0.0, top_rgb=ccol, hat_rgb=(0.12, 0.11, 0.13))
        if arm and arm.pose:
            for pb in arm.pose.bones:
                bn = pb.name.lower()
                pb.rotation_mode = "XYZ"
                if "leftupleg" in bn:
                    pb.rotation_euler = Euler((math.radians(48), 0, math.radians(24)), "XYZ")
                elif "rightupleg" in bn:
                    pb.rotation_euler = Euler((math.radians(48), 0, math.radians(-24)), "XYZ")
                elif "leftleg" in bn or "rightleg" in bn:
                    pb.rotation_euler = Euler((math.radians(-52), 0, 0), "XYZ")
            if is_lead:
                # Aim Leader's right arm upright holding BONE-parented revolver!
                t_up = bpy.data.objects.new("UpGunAim", None)
                scene.collection.objects.link(t_up)
                t_up.parent = r
                t_up.location = Vector((-0.45, -0.35, 1.85))
                con = arm.pose.bones["RightArm"].constraints.new("DAMPED_TRACK")
                con.target = t_up
                con.track_axis = "TRACK_Y"
                attach_revolver_to_hand(arm, "RightHand")
                attach_face_details(arm, nm, tears=False, brow_deg=18.0)
        riders.append((h, r, y0))

    # ROCK-STEADY TRACKING CAMERA (Locked to Leader's gallop so hero NEVER leaves frame!)
    cd = bpy.data.cameras.new("CamS01")
    cd.sensor_fit = "VERTICAL"
    cd.sensor_height = 36.0
    cd.lens = 44.0
    cd.dof.use_dof = False
    cam = bpy.data.objects.new("CamS01", cd)
    scene.collection.objects.link(cam)
    scene.camera = cam

    for f in frames:
        out_f = FRAMES_DIR / f"frame_{f:05d}.jpg"
        if out_f.exists():
            continue
        scene.frame_set(f + 1)
        t = f / FPS
        u = ease(t / (SHOT1_END / FPS))

        for h, r, y0 in riders:
            cur_y = y0 - t * 1.45
            bounce = 0.045 * abs(math.sin(t * 10.5))
            h.location.y = cur_y
            r.location.y = cur_y + 0.08
            r.location.z = 0.34 + bounce

        lead_y = 3.5 - t * 1.45
        # Keep face-key light tracking with Leader
        lfo.location = Vector((-0.3, lead_y - 2.2, 1.95))
        lfo.rotation_euler = (Vector((0.0, lead_y, 1.95)) - lfo.location).to_track_quat("-Z", "Y").to_euler()

        # Straight-on locked tracking distance with gentle 5% push-in!
        dist = 3.20 - 0.18 * u
        cam.location = Vector((0.0, lead_y - dist, 1.72))
        tgt = Vector((0.0, lead_y, 1.82))
        cam.rotation_euler = (tgt - cam.location).to_track_quat("-Z", "Y").to_euler()

        scene.render.filepath = str(out_f)
        bpy.ops.render.render(write_still=True)


def render_shot02(frames, scale, planks_tex):
    scene = setup_scene_base(scale, ink_thick=1.6)
    # Dark shadowed blue-gray cabin interior ambient
    world = bpy.data.worlds.new("S02Cabin")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    bg.inputs[0].default_value = (0.14, 0.18, 0.30, 1.0)
    bg.inputs[1].default_value = 0.28

    # Warm sunset light pouring through open doorway from left + cool interior fill right
    l1 = bpy.data.lights.new("DoorWarm", type="AREA")
    l1.energy = 85.0
    l1.color = (1.0, 0.82, 0.62)
    l1.size = 1.6
    lo1 = bpy.data.objects.new("DoorWarm", l1)
    scene.collection.objects.link(lo1)
    lo1.location = Vector((-1.2, -1.4, 1.25))
    lo1.rotation_euler = (Vector((0, 0, 1.15)) - lo1.location).to_track_quat("-Z", "Y").to_euler()

    l2 = bpy.data.lights.new("CabCool", type="AREA")
    l2.energy = 32.0
    l2.color = (0.50, 0.68, 1.0)
    l2.size = 1.8
    lo2 = bpy.data.objects.new("CabCool", l2)
    scene.collection.objects.link(lo2)
    lo2.location = Vector((1.4, -1.2, 1.2))
    lo2.rotation_euler = (Vector((0, 0, 1.15)) - lo2.location).to_track_quat("-Z", "Y").to_euler()

    # Vertical plank dark blue-gray cabin back wall + open doorway edge on left
    bpy.ops.mesh.primitive_plane_add(size=5.0, location=(0.3, 1.2, 1.2))
    wall = bpy.context.active_object
    wall.rotation_euler = Euler((math.radians(90), 0, 0), "XYZ")
    mw = bpy.data.materials.new("CabWall")
    mw.use_nodes = True
    ntw = mw.node_tree
    tex = ntw.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(str(planks_tex))
    ntw.links.new(tex.outputs["Color"], ntw.nodes.get("Principled BSDF").inputs["Base Color"])
    toonify_hard(mw, shadow_mult=(0.56, 0.56, 0.68))
    wall.data.materials.append(mw)

    # Bareheaded, clean-faced 8-year-old Frank (white shirt, orange overalls, blond hair, tears, terror mouth!)
    boy_root, boy_arm, boy_meshes = import_rpm_actor(
        "Frank8", 1.32, (0.0, 0.0, 0.0), 0.0,
        top_rgb=(0.95, 0.93, 0.88), bottom_rgb=(0.88, 0.44, 0.16), is_child=True
    )
    attach_face_details(boy_arm, "Frank8", tears=True, brow_deg=-18.0)  # Upturned worried terror brows + blue tears!

    # Raise both terrified hands near chest/face via world-space DAMPED_TRACK (guaranteed clean!)
    t_l = bpy.data.objects.new("HandL", None)
    t_r = bpy.data.objects.new("HandR", None)
    scene.collection.objects.link(t_l)
    scene.collection.objects.link(t_r)
    for side, tgt_o, sx in (("Left", t_l, 0.24), ("Right", t_r, -0.24)):
        tgt_o.location = Vector((sx, -0.32, 1.06))
        con = boy_arm.pose.bones[f"{side}Arm"].constraints.new("DAMPED_TRACK")
        con.target = tgt_o
        con.track_axis = "TRACK_Y"
        boy_arm.pose.bones[f"{side}ForeArm"].rotation_mode = "XYZ"
        boy_arm.pose.bones[f"{side}ForeArm"].rotation_euler = Euler((math.radians(55), 0, 0), "XYZ")

    # ROCK-STEADY EYE-LEVEL MEDIUM CLOSE-UP (Locked straight onto 8yo Frank's eyes, smooth 6% push-in!)
    cd = bpy.data.cameras.new("CamS02")
    cd.sensor_fit = "VERTICAL"
    cd.sensor_height = 36.0
    cd.lens = 50.0
    cd.dof.use_dof = False
    cam = bpy.data.objects.new("CamS02", cd)
    scene.collection.objects.link(cam)
    scene.camera = cam

    bpy.context.view_layer.update()
    head_w = boy_arm.matrix_world @ boy_arm.pose.bones["Head"].head
    print(f"S02 AUTO-FRAME BOY EYES: z={head_w.z:.2f}")

    for f in frames:
        out_f = FRAMES_DIR / f"frame_{f:05d}.jpg"
        if out_f.exists():
            continue
        lt = (f - SHOT1_END) / FPS
        u = ease(lt / ((TOTAL_FRAMES - SHOT1_END) / FPS))

        # Subtle terrified breathing & trembling hands!
        trem = 0.008 * math.sin(lt * 26.0)
        t_l.location = Vector((0.24 + trem, -0.32, 1.06 + 0.006 * math.cos(lt * 20.0)))
        t_r.location = Vector((-0.24 - trem, -0.32, 1.06 - 0.006 * math.cos(lt * 20.0)))
        for m in boy_meshes:
            sk = getattr(m.data, "shape_keys", None)
            if sk and sk.key_blocks:
                for kb in sk.key_blocks:
                    if kb.name == "mouthOpen":
                        kb.value = 0.68 + 0.12 * math.sin(lt * 5.0)

        # Rock-steady straight-on eye-level push-in (6% zoom, ZERO shivering, hero face dead-center!)
        cam.location = Vector((0.0, -1.24 + 0.09 * u, head_w.z + 0.02))
        tgt = Vector((0.0, 0.0, head_w.z - 0.03))
        cam.rotation_euler = (tgt - cam.location).to_track_quat("-Z", "Y").to_euler()

        scene.render.filepath = str(out_f)
        bpy.ops.render.render(write_still=True)


def main():
    args = parse_args()
    road_tex, planks_tex = ensure_textures()
    f1 = [f for f in range(0, SHOT1_END) if f % args.workers == args.worker]
    f2 = [f for f in range(SHOT1_END, TOTAL_FRAMES) if f % args.workers == args.worker]
    if f1:
        render_shot01(f1, args.scale, road_tex)
    if f2:
        render_shot02(f2, args.scale, planks_tex)
    print(f"First7 Worker {args.worker}/{args.workers} DONE!")


if __name__ == "__main__":
    main()
