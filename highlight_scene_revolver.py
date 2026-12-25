"""
6-SECOND CONTINUOUS HIGHLIGHT ACTING SCENE (180 frames @ 30fps) — CLOUD BLENDER 5.3
Proves TRUE HUMAN ACTING with real sculpted readyplayer.me.glb + Freestyle Comic Ink + Hard 2-Tone Cel:
  - BEAT 1 (0.0s-3.0s, Frames 0-89): "The Kneeling Revolver Handoff"
      Old Neighbor starts STANDING tall, bends both knees and DROPS ONTO ONE KNEE to Frank's level,
      extends the silver-and-brass revolver forward; Young Frank reaches out and PHYSICALLY RECEIVES
      the revolver while Neighbor nods gravely speaking ("Avenge your father") and Frank lifts his head!
  - BEAT 2 (3.0s-6.0s, Frames 90-179): "The Heroic 720-deg Revolver Spin & Head Turn"
      Dramatic low-angle 45-deg orbital hero camera around Frank: he raises his right arm, SPINS the
      revolver 2 full 360-deg turns (720 deg) with a golden sunset glint, SNAPS it upright into aim,
      and performs a slow HEROIC HEAD TURN into camera with expressive furrowed comic brows & 2-frame blink!
"""
import argparse
import math
import sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
import bpy
from mathutils import Vector, Euler

BASE = Path(__file__).resolve().parent
GLB_DIR = BASE / "assets" / "glb"
FRAMES_DIR = BASE / "highlight_frames"
TEX_DIR = BASE / "one_frame_tex"
FRAMES_DIR.mkdir(parents=True, exist_ok=True)
TEX_DIR.mkdir(parents=True, exist_ok=True)
FPS = 30
TOTAL_FRAMES = 180  # 6.0 seconds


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


def ease_out_back(u: float) -> float:
    u = max(0.0, min(1.0, u))
    c1, c3 = 1.70158, 2.70158
    return 1.0 + c3 * ((u - 1.0) ** 3) + c1 * ((u - 1.0) ** 2)


def make_road_tex() -> Path:
    p = TEX_DIR / "western_road.png"
    if p.exists():
        return p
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

    bc_inp = bsdf.inputs.get("Base Color")
    src_socket = bc_inp.links[0].from_socket if (bc_inp and bc_inp.is_linked) else None
    static_col = tuple(bc_inp.default_value) if bc_inp else (0.7, 0.7, 0.7, 1.0)

    diff = nt.nodes.new("ShaderNodeBsdfDiffuse")
    diff.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    s2r = nt.nodes.new("ShaderNodeShaderToRGB")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.interpolation = "CONSTANT"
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


def enable_freestyle(scene, thickness=1.6):
    scene.render.use_freestyle = True
    scene.render.line_thickness_mode = "ABSOLUTE"
    scene.render.line_thickness = thickness
    vl = scene.view_layers[0]
    vl.use_freestyle = True
    fs = vl.freestyle_settings
    fs.crease_angle = math.radians(125.0)
    ls = fs.linesets[0] if len(fs.linesets) > 0 else fs.linesets.new("ZelvaInk")
    ls.select_silhouette = True
    ls.select_border = True
    ls.select_crease = True
    ls.select_material_boundary = True
    if ls.linestyle is None:
        ls.linestyle = bpy.data.linestyles.new("ZelvaInkStyle")
    ls.linestyle.color = (0.04, 0.03, 0.05)
    ls.linestyle.thickness = thickness
    ls.linestyle.caps = "ROUND"


def attach_expressive_brows(armature, name: str, color=(0.14, 0.09, 0.06)):
    """Parents expressive 3D comic eyebrows + blinking eyelids directly to the Head bone!"""
    head_bone = next((b.name for b in armature.pose.bones if b.name.lower() == "head"), None)
    if not head_bone:
        return {}
    m_brow = bpy.data.materials.new(f"{name}_BrowMat")
    m_brow.use_nodes = True
    toonify_hard(m_brow, override_rgb=color, shadow_mult=(0.4, 0.35, 0.4))
    m_lid = bpy.data.materials.new(f"{name}_LidMat")
    m_lid.use_nodes = True
    toonify_hard(m_lid, override_rgb=(0.86, 0.66, 0.54), shadow_mult=(0.75, 0.65, 0.65))

    parts = {}
    for side, sx in (("L", 0.034), ("R", -0.034)):
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(sx, 0.108, 0.088))
        b = bpy.context.active_object
        b.name = f"{name}_Brow_{side}"
        b.scale = (0.028, 0.008, 0.007)
        b.data.materials.append(m_brow)
        b.parent = armature
        b.parent_type = "BONE"
        b.parent_bone = head_bone
        b.matrix_parent_inverse.identity()
        parts[f"brow_{side}"] = b

        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(sx, 0.106, 0.070))
        l = bpy.context.active_object
        l.name = f"{name}_Lid_{side}"
        l.scale = (0.026, 0.008, 0.001)
        l.data.materials.append(m_lid)
        l.parent = armature
        l.parent_type = "BONE"
        l.parent_bone = head_bone
        l.matrix_parent_inverse.identity()
        parts[f"lid_{side}"] = l
    return parts


def set_actor_expression(meshes, brow_parts: dict, mouth_open=0.0, mouth_smile=0.0, brow_angle_deg=0.0, blink=False):
    for m in meshes:
        sk = getattr(m.data, "shape_keys", None)
        if not sk or not sk.key_blocks:
            continue
        for kb in sk.key_blocks:
            if kb.name == "mouthOpen":
                kb.value = mouth_open
            elif kb.name == "mouthSmile":
                kb.value = mouth_smile
    if "brow_L" in brow_parts:
        brow_parts["brow_L"].rotation_euler = Euler((0, math.radians(-brow_angle_deg), 0), "XYZ")
        brow_parts["brow_R"].rotation_euler = Euler((0, math.radians(brow_angle_deg), 0), "XYZ")
        for s in ("L", "R"):
            brow_parts[f"lid_{s}"].scale.z = 0.015 if blink else 0.001


def import_human(name: str, height: float, loc, rot_z: float, coat_rgb, hat_rgb):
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

    min_z, max_z = 1e9, -1e9
    for m in meshes:
        for c in m.bound_box:
            wc = m.matrix_world @ Vector(c)
            min_z, max_z = min(min_z, wc.z), max(max_z, wc.z)
    sc = height / max(0.01, max_z - min_z)
    root.scale = (sc, sc, sc)
    root.location = Vector((loc[0], loc[1], loc[2] - min_z * sc))
    root.rotation_euler = Euler((0, 0, math.radians(rot_z)), "XYZ")

    ink = get_ink_mat()
    seen = set()
    for m in meshes:
        mn = m.name.lower()
        for p in m.data.polygons:
            p.use_smooth = True
        for mat in m.data.materials:
            if not mat or mat.name in seen:
                continue
            seen.add(mat.name)
            mname = mat.name.lower()
            if any(k in mname or k in mn for k in ("outfit", "top", "bottom", "jacket", "coat", "shirt", "bowtie", "flower", "rose")):
                toonify_hard(mat, override_rgb=coat_rgb, shadow_mult=(0.44, 0.42, 0.52))
            elif "headwear" in mn or "hat" in mname:
                toonify_hard(mat, override_rgb=hat_rgb, shadow_mult=(0.38, 0.36, 0.44))
            elif "eye" in mn or "eye" in mname:
                toonify_hard(mat, shadow_mult=(0.94, 0.94, 0.96))
            elif any(k in mn or k in mname for k in ("head", "skin", "face", "ear")):
                toonify_hard(mat, tint_rgb=(1.04, 0.96, 0.92), shadow_mult=(0.74, 0.65, 0.65))
            else:
                toonify_hard(mat, shadow_mult=(0.50, 0.48, 0.58))

        if not any(k in mn for k in ("eye", "teeth", "lash", "cornea", "glasses")):
            m.data.materials.append(ink)
            mod = m.modifiers.new("Ink", "SOLIDIFY")
            mod.thickness = (0.0032 if "head" in mn else 0.0052) / max(0.15, sc)
            mod.offset = 1.0
            mod.use_flip_normals = True
            mod.material_offset = len(m.data.materials) - 1

    brows = attach_expressive_brows(arm, name) if arm else {}
    return root, arm, meshes, brows


def make_hero_revolver():
    """Real-scale silver-and-brass Western revolver with trigger-guard spin pivot!"""
    piv = bpy.data.objects.new("HeroRevolverPivot", None)
    bpy.context.scene.collection.objects.link(piv)
    ink = get_ink_mat()

    def part(kind, sc, lc, rt, col):
        if kind == "cyl":
            bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=1, depth=1, location=lc)
        else:
            bpy.ops.mesh.primitive_cube_add(size=1, location=lc)
        o = bpy.context.active_object
        o.scale = sc
        o.rotation_euler = Euler(tuple(math.radians(a) for a in rt), "XYZ")
        m = bpy.data.materials.new("HRevM")
        m.use_nodes = True
        toonify_hard(m, override_rgb=col, shadow_mult=(0.45, 0.45, 0.55))
        o.data.materials.append(m)
        o.data.materials.append(ink)
        mod = o.modifiers.new("Ink", "SOLIDIFY")
        mod.thickness = 0.004
        mod.offset = 1.0
        mod.use_flip_normals = True
        mod.material_offset = 1
        o.parent = piv

    # Centered cleanly at trigger guard (0,0,0) so spinning rotates authentically around finger!
    part("cube", (0.026, 0.044, 0.088), (0, -0.045, -0.045), (22, 0, 0), (0.38, 0.20, 0.10))  # Wood grip
    part("cube", (0.030, 0.088, 0.042), (0, 0.020, 0.015), (0, 0, 0), (0.88, 0.70, 0.24))     # Brass frame
    part("cyl", (0.024, 0.024, 0.056), (0, 0.025, 0.026), (90, 0, 0), (0.78, 0.82, 0.88))     # Cylinder
    part("cyl", (0.014, 0.014, 0.195), (0, 0.145, 0.034), (90, 0, 0), (0.82, 0.86, 0.92))     # Silver barrel
    return piv


def set_bone(arm, substr: str, rx=0.0, ry=0.0, rz=0.0):
    if not arm or not arm.pose:
        return
    for pb in arm.pose.bones:
        if pb.name.lower() == substr.lower():
            pb.rotation_mode = "XYZ"
            pb.rotation_euler = Euler((math.radians(rx), math.radians(ry), math.radians(rz)), "XYZ")
            return


def reset_pose(arm):
    if not arm or not arm.pose:
        return
    for pb in arm.pose.bones:
        pb.rotation_mode = "XYZ"
        pb.rotation_euler = Euler((0, 0, 0), "XYZ")
        pb.location = Vector((0, 0, 0))


def build_environment(scene):
    # Warm peach-orange sunset sky + low ambient bounce
    world = bpy.data.worlds.new("HighlightSunset")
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
    ramp.color_ramp.elements[0].color = (0.98, 0.60, 0.30, 1.0)
    ramp.color_ramp.elements[1].position = 0.34
    ramp.color_ramp.elements[1].color = (0.72, 0.48, 0.56, 1.0)
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg_cam.inputs["Color"])

    bg_amb = nt.nodes.new("ShaderNodeBackground")
    bg_amb.inputs["Color"].default_value = (0.30, 0.26, 0.42, 1.0)
    bg_amb.inputs["Strength"].default_value = 0.25

    nt.links.new(lp.outputs["Is Camera Ray"], mix.inputs["Fac"])
    nt.links.new(bg_amb.outputs["Background"], mix.inputs[1])
    nt.links.new(bg_cam.outputs["Background"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])

    # Sun Key + Dedicated Front Warm Face Key
    ld = bpy.data.lights.new("SunKey", type="SUN")
    ld.energy = 4.6
    ld.color = (1.0, 0.78, 0.50)
    lo = bpy.data.objects.new("SunKey", ld)
    scene.collection.objects.link(lo)
    lo.rotation_euler = Euler((math.radians(32), math.radians(14), math.radians(-38)), "XYZ")

    lf = bpy.data.lights.new("FaceKey", type="AREA")
    lf.energy = 75.0
    lf.color = (1.0, 0.88, 0.74)
    lf.size = 2.0
    lfo = bpy.data.objects.new("FaceKey", lf)
    scene.collection.objects.link(lfo)
    lfo.location = Vector((-0.2, -2.2, 1.65))
    lfo.rotation_euler = (Vector((0.0, 0.0, 1.35)) - lfo.location).to_track_quat("-Z", "Y").to_euler()

    # Dusty Western ground
    road_tex = make_road_tex()
    bpy.ops.mesh.primitive_plane_add(size=60.0, location=(0, 4.0, 0))
    g = bpy.context.active_object
    mg = bpy.data.materials.new("GroundM")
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

    # Background Frontier Cabin (Tabern.glb) + Sunset Mesas + Ranch Fence
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(GLB_DIR / "Tabern.glb"))
    cab = [o for o in bpy.data.objects if o not in before]
    croot = bpy.data.objects.new("CabinBG", None)
    scene.collection.objects.link(croot)
    for o in cab:
        if o.parent is None:
            o.parent = croot
        if o.type == "MESH":
            for m in o.data.materials:
                toonify_hard(m, shadow_mult=(0.45, 0.42, 0.54))
    croot.scale = (0.55, 0.55, 0.55)
    croot.location = Vector((-4.2, 8.5, 0.0))
    croot.rotation_euler = Euler((0, 0, math.radians(22)), "XYZ")

    for hx, hy, sx, sz in ((-8.0, 22.0, 7.0, 3.2), (1.0, 26.0, 10.0, 2.5), (9.0, 21.0, 6.5, 3.6)):
        bpy.ops.mesh.primitive_cone_add(vertices=7, radius1=sx, radius2=sx * 0.45, depth=sz, location=(hx, hy, sz * 0.45))
        mesa = bpy.context.active_object
        mm = bpy.data.materials.new(f"Mesa_{hx}")
        mm.use_nodes = True
        toonify_hard(mm, override_rgb=(0.68, 0.42, 0.34), shadow_mult=(0.55, 0.42, 0.48))
        mesa.data.materials.append(mm)


def main():
    args = parse_args()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    for eng in ("BLENDER_EEVEE_NEXT", "BLENDER_EEVEE"):
        try:
            scene.render.engine = eng
            break
        except Exception:
            continue

    scene.render.resolution_x = int(1080 * args.scale)
    scene.render.resolution_y = int(1920 * args.scale)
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

    enable_freestyle(scene, thickness=1.6)
    build_environment(scene)

    # TWO REAL SCULPTED HUMAN ACTORS:
    # 1) Young Frank (Left, x = -0.58, blue Western shirt, tan cowboy hat)
    frank_root, frank_arm, frank_meshes, frank_brows = import_human(
        "YoungFrank", 1.66, (-0.58, 0.0, 0.0), rot_z=68.0,
        coat_rgb=(0.24, 0.46, 0.72), hat_rgb=(0.76, 0.62, 0.40)
    )
    # 2) Old Neighbor (Right, x = +0.58, dark worn gray frontier coat, charcoal hat)
    neigh_root, neigh_arm, neigh_meshes, neigh_brows = import_human(
        "OldNeighbor", 1.84, (0.58, 0.0, 0.0), rot_z=-68.0,
        coat_rgb=(0.30, 0.32, 0.36), hat_rgb=(0.22, 0.20, 0.18)
    )
    rev = make_hero_revolver()

    # Golden glint star when revolver finishes spinning!
    bpy.ops.mesh.primitive_uv_sphere_add(segments=8, ring_count=6, radius=0.055, location=(0, 0, -10))
    glint = bpy.context.active_object
    mg = bpy.data.materials.new("GlintStar")
    mg.use_nodes = True
    mg.node_tree.nodes.clear()
    out_g = mg.node_tree.nodes.new("ShaderNodeOutputMaterial")
    em_g = mg.node_tree.nodes.new("ShaderNodeEmission")
    em_g.inputs["Color"].default_value = (1.0, 0.94, 0.58, 1.0)
    em_g.inputs["Strength"].default_value = 5.0
    mg.node_tree.links.new(em_g.outputs["Emission"], out_g.inputs["Surface"])
    glint.data.materials.append(mg)

    # Cinema Camera (Sharp deep focus!)
    cd = bpy.data.cameras.new("HighlightCam")
    cd.sensor_fit = "VERTICAL"
    cd.sensor_height = 36.0
    cd.lens = 44.0
    cd.dof.use_dof = False
    cam = bpy.data.objects.new("HighlightCam", cd)
    scene.collection.objects.link(cam)
    scene.camera = cam

    for f in range(TOTAL_FRAMES):
        if f % args.workers != args.worker:
            continue
        out_file = FRAMES_DIR / f"frame_{f:05d}.jpg"
        if out_file.exists():
            continue

        t = f / FPS
        reset_pose(frank_arm)
        reset_pose(neigh_arm)
        glint.location = Vector((0, 0, -10))

        if t < 3.0:
            # =====================================================================
            # BEAT 1 (0.0s - 3.0s): NEIGHBOR STANDING -> DROPS TO KNEE -> HANDS OVER REVOLVER!
            # =====================================================================
            neigh_root.hide_render = False
            u_kneel = ease(t / 1.05)                       # 0.0 -> 1.05s: Standing -> Dropping to one knee!
            u_offer = ease((t - 0.85) / 0.85)              # 0.85 -> 1.70s: Extending revolver forward
            u_take = ease((t - 1.35) / 0.75)               # 1.35 -> 2.10s: Frank reaches out & takes gun
            u_vow = ease((t - 2.05) / 0.90)                # 2.05 -> 3.00s: Neighbor nods curse, Frank lifts head determined!

            # Neighbor physically drops down onto one knee!
            neigh_root.location.z = -0.44 * u_kneel
            set_bone(neigh_arm, "Spine", rx=14 * u_kneel)
            set_bone(neigh_arm, "RightUpLeg", rx=72 * u_kneel)
            set_bone(neigh_arm, "RightLeg", rx=-92 * u_kneel)
            set_bone(neigh_arm, "LeftUpLeg", rx=-22 * u_kneel)
            set_bone(neigh_arm, "LeftLeg", rx=-88 * u_kneel)
            # Neighbor extends right arm offering revolver
            set_bone(neigh_arm, "RightArm", rx=56 * u_offer, ry=10, rz=14)
            set_bone(neigh_arm, "RightForeArm", rx=18 * u_offer)
            set_bone(neigh_arm, "LeftArm", rx=24 * u_kneel, rz=-12)
            # Neighbor head nods gravely while speaking curse (1.9s..2.9s)
            talk_open = 0.45 * abs(math.sin((t - 1.9) * 14.0)) if 1.9 <= t <= 2.9 else 0.0
            set_bone(neigh_arm, "Head", rx=10 * u_vow + 5 * math.sin(t * 7.0) * u_vow)
            set_actor_expression(neigh_meshes, neigh_brows, mouth_open=talk_open, brow_angle_deg=18.0, blink=(1.20 <= t <= 1.28))

            # Young Frank stands watching, reaches both hands out to take revolver, then lifts head!
            frank_root.location = Vector((-0.58, 0.0, 0.0))
            frank_root.rotation_euler = Euler((0, 0, math.radians(68.0)), "XYZ")
            set_bone(frank_arm, "RightArm", rx=52 * u_take, rz=-14 * u_take)
            set_bone(frank_arm, "RightForeArm", rx=24 * u_take)
            set_bone(frank_arm, "LeftArm", rx=48 * u_take, rz=14 * u_take)
            set_bone(frank_arm, "LeftForeArm", rx=24 * u_take)
            # Frank looks down at gun then lifts head into grim resolve!
            f_head_pitch = 16 * u_take * (1.0 - u_vow) - 6 * u_vow
            set_bone(frank_arm, "Head", rx=f_head_pitch, ry=-10 * u_vow)
            set_actor_expression(frank_meshes, frank_brows, mouth_open=0.15 * (1.0 - u_vow), brow_angle_deg=6 + 16 * u_vow, blink=(2.30 <= t <= 2.38))

            # Revolver travels cleanly from Neighbor's hand -> center handoff -> Frank's hand!
            p_neigh = Vector((0.32, -0.18, 1.30 - 0.36 * u_kneel))
            p_handoff = Vector((-0.02, -0.22, 0.96))
            p_frank = Vector((-0.26, -0.20, 1.02))
            if t < 1.65:
                rev.location = p_neigh.lerp(p_handoff, u_offer)
            else:
                rev.location = p_handoff.lerp(p_frank, ease((t - 1.65) / 0.70))
            rev.rotation_euler = Euler((math.radians(8), 0, math.radians(-90)), "XYZ")

            # Smooth 3/4 Cinematic Orbital Camera capturing the kneel + handoff!
            u_cam = ease(t / 3.0)
            ang = math.radians(-14 + 24 * u_cam)
            rad = 2.65 - 0.55 * u_cam
            cam_loc = Vector((math.sin(ang) * rad, -math.cos(ang) * rad, 1.32 - 0.16 * u_kneel))
            tgt = Vector((0.0, 0.0, 1.12 - 0.14 * u_kneel))
            cam.location = cam_loc
            cam.rotation_euler = (tgt - cam_loc).to_track_quat("-Z", "Y").to_euler()
            cd.lens = 42.0

        else:
            # =====================================================================
            # BEAT 2 (3.0s - 6.0s): HEROIC 720-DEG REVOLVER SPIN + ICONIC HEAD TURN!
            # =====================================================================
            lt = t - 3.0  # 0.0 -> 3.0s
            neigh_root.hide_render = True  # Clean solo hero elevation frame!
            frank_root.location = Vector((0.0, 0.0, 0.0))
            frank_root.rotation_euler = Euler((0, 0, math.radians(-28.0)), "XYZ")  # Starts in heroic 3/4 profile!

            u_raise = ease(lt / 0.45)                        # 0.0 -> 0.45s: Raises gun arm
            u_spin = ease((lt - 0.35) / 1.15)                # 0.35 -> 1.50s: 2 full 360-deg (720-deg) spins!
            u_lock = ease_out_back((lt - 1.45) / 0.35)       # 1.45 -> 1.80s: Snappy upright lock with recoil!
            u_turn = ease((lt - 1.55) / 1.05)                # 1.55 -> 2.60s: Iconic slow HEROIC HEAD TURN into lens!

            # Right arm raises cleanly and snaps up with recoil on spin lock!
            recoil = 10.0 * math.sin(max(0.0, min(1.0, (lt - 1.45) / 0.30)) * math.pi)
            set_bone(frank_arm, "RightArm", rx=62 * u_raise + recoil, ry=-12, rz=16)
            set_bone(frank_arm, "RightForeArm", rx=38 * u_raise)
            set_bone(frank_arm, "LeftArm", rx=14, rz=-12)
            # Slow heroic head turn from profile straight into camera + subtle chin drop!
            set_bone(frank_arm, "Head", rx=-4 + 7 * u_turn, ry=28.0 * u_turn)
            # Expressive fearless squint + subtle confident heroic smirk + crisp 2-frame blink!
            set_actor_expression(
                frank_meshes, frank_brows,
                mouth_open=0.0, mouth_smile=0.28 * u_turn,
                brow_angle_deg=14.0 + 8.0 * u_turn,
                blink=(2.15 <= lt <= 2.23)
            )

            # Revolver positioned cleanly at Frank's raised right hand + 720-DEGREE SPIN!
            rev.location = Vector((-0.34, -0.38, 1.18 + 0.14 * u_raise + 0.04 * (u_lock if lt > 1.45 else 0.0)))
            spin_deg = 720.0 * u_spin
            rev.rotation_euler = Euler((math.radians(82 - spin_deg), math.radians(12), math.radians(150)), "XYZ")

            # Golden glint flash right as revolver locks upright (1.45s..1.72s)!
            if 1.45 <= lt <= 1.72:
                g_env = math.sin(((lt - 1.45) / 0.27) * math.pi)
                glint.location = rev.location + Vector((0.0, -0.08, 0.12))
                glint.scale = (1.6 * g_env, 1.6 * g_env, 1.6 * g_env)

            # DRAMATIC LOW-ANGLE 45-DEG ORBITAL HERO CAMERA!
            u_orb = ease(lt / 3.0)
            ang = math.radians(-26 + 46 * u_orb)
            rad = 1.85 - 0.25 * u_orb
            cam_loc = Vector((math.sin(ang) * rad, -math.cos(ang) * rad, 1.24 + 0.12 * u_orb))
            tgt = Vector((-0.08, -0.05, 1.40))
            cam.location = cam_loc
            cam.rotation_euler = (tgt - cam_loc).to_track_quat("-Z", "Y").to_euler()
            cd.lens = 48.0

        scene.render.filepath = str(out_file)
        bpy.ops.render.render(write_still=True)

    print(f"Highlight Worker {args.worker}/{args.workers} DONE!")


if __name__ == "__main__":
    main()
