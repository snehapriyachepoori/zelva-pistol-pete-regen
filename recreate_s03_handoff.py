"""
EXACT REFERENCE RECREATION — @ZelvaStudio Shot 03 (0:07-0:11)
"An old neighbor puts a revolver in the boy's hands."
3-Keyframe Contact Gate (0.0s Approach -> 1.5s Exact Hand-to-Hand Contact -> 3.0s Boy Gripping Gun)
Strict Agent 8 Camera-Hold & Human-Replica Rules:
  - Rock-steady cameraman framing: tight medium close-up angled 28deg downward directly onto
    the hands + silver-and-brass revolver DEAD-CENTER (zero shivering, zero empty sky!)
  - Revolver physically parented to the real hand bone (ZERO floating gun!)
  - Exact reference surroundings: dark wooden cabin floor inside (bottom/left) vs warm sunlit
    peach-orange yard & inked wooden ranch fence outside doorway threshold (upper-right)
  - Sharp focus (DOF off), zero white haze, crisp 1.8px Freestyle dark comic ink everywhere!
"""
import math
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
import bpy
from mathutils import Vector, Euler

BASE = Path(__file__).resolve().parent
GLB_DIR = BASE / "assets" / "glb"
OUT_DIR = BASE / "s03_gate_out"
TEX_DIR = BASE / "one_frame_tex"
OUT_DIR.mkdir(parents=True, exist_ok=True)
TEX_DIR.mkdir(parents=True, exist_ok=True)


def make_wood_floor_tex() -> Path:
    p = TEX_DIR / "cabin_floor_dark.png"
    W, H = 1024, 1024
    rng = np.random.default_rng(33)
    arr = np.zeros((H, W, 3), dtype=np.float32)
    arr[:, :, 0], arr[:, :, 1], arr[:, :, 2] = 68, 52, 46  # Dark interior cabin plank wood
    pw = W // 6
    for i in range(6):
        arr[:, i * pw:(i + 1) * pw, :] += rng.uniform(-8, 10)
    im = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))
    d = ImageDraw.Draw(im)
    for i in range(1, 6):
        d.line([(i * pw, 0), (i * pw, H)], fill=(20, 16, 18), width=7)
    im.save(p)
    return p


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


def toonify_hard(mat, override_rgb=None, tint_rgb=None, shadow_mult=(0.48, 0.45, 0.54)):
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
    ramp.color_ramp.elements[1].position = 0.22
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


def enable_freestyle(scene, thickness=1.8):
    scene.render.use_freestyle = True
    scene.render.line_thickness_mode = "ABSOLUTE"
    scene.render.line_thickness = thickness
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
    ls.linestyle.thickness = thickness
    ls.linestyle.caps = "ROUND"


def import_human_costumed(name: str, height: float, loc, rot_z: float, top_rgb, bottom_rgb, skin_tint=(1.0, 0.92, 0.86)):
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
            if any(k in mname or k in mn for k in ("bottom", "pants", "trouser")):
                toonify_hard(mat, override_rgb=bottom_rgb, shadow_mult=(0.48, 0.44, 0.54))
            elif any(k in mname or k in mn for k in ("outfit", "top", "jacket", "coat", "shirt", "bowtie", "flower", "rose")):
                toonify_hard(mat, override_rgb=top_rgb, shadow_mult=(0.56, 0.52, 0.62))
            elif any(k in mn or k in mname for k in ("hand", "arm", "skin", "body")):
                toonify_hard(mat, tint_rgb=skin_tint, shadow_mult=(0.72, 0.62, 0.62))
            else:
                toonify_hard(mat, shadow_mult=(0.55, 0.50, 0.60))

        if not any(k in mn for k in ("eye", "teeth", "lash", "cornea", "glasses")):
            m.data.materials.append(ink)
            mod = m.modifiers.new("Ink", "SOLIDIFY")
            mod.thickness = 0.0042 / max(0.15, sc)
            mod.offset = 1.0
            mod.use_flip_normals = True
            mod.material_offset = len(m.data.materials) - 1

    return root, arm, meshes


def make_revolver_attached(arm, bone_name: str, local_loc=(0, 0.08, 0.02), local_rot=(0, 0, 0), scale=1.0):
    """Creates the silver-and-brass revolver PHYSICALLY PARENTED to the real hand bone (ZERO floating!)."""
    piv = bpy.data.objects.new("AttachedRevolver", None)
    bpy.context.scene.collection.objects.link(piv)
    piv.parent = arm
    piv.parent_type = "BONE"
    piv.parent_bone = bone_name
    piv.matrix_parent_inverse.identity()
    piv.location = Vector(local_loc)
    piv.rotation_euler = Euler(tuple(math.radians(a) for a in local_rot), "XYZ")
    piv.scale = (scale, scale, scale)

    ink = get_ink_mat()

    def part(kind, sc, lc, rt, col):
        if kind == "cyl":
            bpy.ops.mesh.primitive_cylinder_add(vertices=18, radius=1, depth=1, location=lc)
        else:
            bpy.ops.mesh.primitive_cube_add(size=1, location=lc)
        o = bpy.context.active_object
        o.scale = sc
        o.rotation_euler = Euler(tuple(math.radians(a) for a in rt), "XYZ")
        m = bpy.data.materials.new("RevPart")
        m.use_nodes = True
        toonify_hard(m, override_rgb=col, shadow_mult=(0.48, 0.46, 0.54))
        o.data.materials.append(m)
        o.data.materials.append(ink)
        mod = o.modifiers.new("Ink", "SOLIDIFY")
        mod.thickness = 0.004
        mod.offset = 1.0
        mod.use_flip_normals = True
        mod.material_offset = 1
        o.parent = piv

    # Exact @ZelvaStudio 0:09 large silver-and-brass revolver with wooden grip!
    part("cube", (0.030, 0.052, 0.105), (0, -0.050, -0.052), (20, 0, 0), (0.40, 0.21, 0.10))  # Wood grip
    part("cube", (0.036, 0.115, 0.054), (0, 0.028, 0.018), (0, 0, 0), (0.90, 0.72, 0.26))     # Brass frame
    part("cyl", (0.030, 0.030, 0.070), (0, 0.035, 0.032), (90, 0, 0), (0.80, 0.84, 0.90))     # Silver cylinder
    part("cyl", (0.018, 0.018, 0.235), (0, 0.180, 0.044), (90, 0, 0), (0.84, 0.88, 0.94))     # Long silver barrel
    return piv


def aim_arm_toward(arm, side: str, target_world: Vector):
    """Uses exact world-space vector math to point the real .glb shoulder + forearm straight at the target handoff point!"""
    bpy.context.view_layer.update()
    u_name = f"{side}Arm"
    f_name = f"{side}ForeArm"
    pb_u = arm.pose.bones.get(u_name)
    pb_f = arm.pose.bones.get(f_name)
    if not pb_u or not pb_f:
        return
    # Use Track-To constraint on the upper arm so it ALWAYS points straight at the exact target in world space!
    tgt_empty = bpy.data.objects.new(f"Aim_{arm.name}_{side}", None)
    bpy.context.scene.collection.objects.link(tgt_empty)
    tgt_empty.location = target_world

    # Clear old constraints
    for c in list(pb_u.constraints):
        pb_u.constraints.remove(c)
    con = pb_u.constraints.new("DAMPED_TRACK")
    con.target = tgt_empty
    con.track_axis = "TRACK_Y"

    # Slight natural elbow bend + curled gripping fingers!
    pb_f.rotation_mode = "XYZ"
    pb_f.rotation_euler = Euler((math.radians(24), 0, 0), "XYZ")
    for pb in arm.pose.bones:
        bn = pb.name.lower()
        if side.lower() in bn and any(k in bn for k in ("index", "middle", "ring", "pinky")):
            pb.rotation_mode = "XYZ"
            pb.rotation_euler = Euler((math.radians(42), 0, 0), "XYZ")
    return tgt_empty


def build_doorway_threshold(scene):
    """Exact @ZelvaStudio 0:09 background: dark wooden cabin floor inside vs warm sunlit orange yard & wooden fence outside upper-right."""
    world = bpy.data.worlds.new("ThresholdSky")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    lp = nt.nodes.new("ShaderNodeLightPath")
    mix = nt.nodes.new("ShaderNodeMixShader")
    bg_cam = nt.nodes.new("ShaderNodeBackground")
    bg_cam.inputs["Color"].default_value = (0.98, 0.66, 0.36, 1.0)
    bg_amb = nt.nodes.new("ShaderNodeBackground")
    bg_amb.inputs["Color"].default_value = (0.36, 0.30, 0.40, 1.0)
    bg_amb.inputs["Strength"].default_value = 0.30
    nt.links.new(lp.outputs["Is Camera Ray"], mix.inputs["Fac"])
    nt.links.new(bg_amb.outputs["Background"], mix.inputs[1])
    nt.links.new(bg_cam.outputs["Background"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])

    # Warm sunset light pouring in from the open doorway (upper right)
    ld = bpy.data.lights.new("DoorSun", type="SUN")
    ld.energy = 4.4
    ld.color = (1.0, 0.80, 0.54)
    lo = bpy.data.objects.new("DoorSun", ld)
    scene.collection.objects.link(lo)
    lo.rotation_euler = Euler((math.radians(38), math.radians(-18), math.radians(-35)), "XYZ")

    lf = bpy.data.lights.new("HandsKey", type="AREA")
    lf.energy = 60.0
    lf.color = (1.0, 0.88, 0.72)
    lf.size = 1.6
    lfo = bpy.data.objects.new("HandsKey", lf)
    scene.collection.objects.link(lfo)
    lfo.location = Vector((0.3, -1.4, 1.6))
    lfo.rotation_euler = (Vector((0, 0, 0.9)) - lfo.location).to_track_quat("-Z", "Y").to_euler()

    # Dark cabin plank floor (left/foreground)
    floor_tex = make_wood_floor_tex()
    bpy.ops.mesh.primitive_plane_add(size=10.0, location=(-2.0, 0.0, 0.0))
    fl = bpy.context.active_object
    mf = bpy.data.materials.new("CabinFloor")
    mf.use_nodes = True
    ntf = mf.node_tree
    bsdf = ntf.nodes.get("Principled BSDF")
    tex = ntf.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(str(floor_tex))
    ntf.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    toonify_hard(mf, shadow_mult=(0.55, 0.50, 0.56))
    fl.data.materials.append(mf)

    # Warm sunlit orange dirt yard outside doorway (upper right!)
    bpy.ops.mesh.primitive_plane_add(size=18.0, location=(6.5, 4.5, -0.02))
    yd = bpy.context.active_object
    my = bpy.data.materials.new("SunYard")
    my.use_nodes = True
    toonify_hard(my, override_rgb=(0.88, 0.56, 0.28), shadow_mult=(0.68, 0.52, 0.44))
    yd.data.materials.append(my)

    # Wooden cabin door jamb framing left edge & wooden ranch fence outside upper right
    for px in (1.2, 2.4, 3.6):
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(px, 3.8, 0.55))
        p = bpy.context.active_object
        p.scale = (0.12, 0.12, 1.1)
        mp = bpy.data.materials.new(f"FP_{px}")
        mp.use_nodes = True
        toonify_hard(mp, override_rgb=(0.44, 0.26, 0.15))
        p.data.materials.append(mp)
    for rz in (0.42, 0.86):
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(2.4, 3.8, rz))
        r = bpy.context.active_object
        r.scale = (3.4, 0.08, 0.10)
        mr = bpy.data.materials.new(f"FR_{rz}")
        mr.use_nodes = True
        toonify_hard(mr, override_rgb=(0.48, 0.28, 0.16))
        r.data.materials.append(mr)


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    for eng in ("BLENDER_EEVEE_NEXT", "BLENDER_EEVEE"):
        try:
            scene.render.engine = eng
            break
        except Exception:
            continue
    scene.render.resolution_x = 810
    scene.render.resolution_y = 1440
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "JPEG"
    scene.render.image_settings.quality = 94
    if hasattr(scene.eevee, "taa_render_samples"):
        scene.eevee.taa_render_samples = 12
    if hasattr(scene.eevee, "use_gtao"):
        scene.eevee.use_gtao = False
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"

    enable_freestyle(scene, thickness=1.8)
    build_doorway_threshold(scene)

    # Exact @ZelvaStudio 0:09 Cast standing close across the doorway threshold:
    # Left: 8yo Frank (white shirt, orange overalls/pants)
    boy_root, boy_arm, _ = import_human_costumed(
        "Boy8", 1.32, (-0.36, 0.0, 0.0), rot_z=86.0,
        top_rgb=(0.94, 0.92, 0.88), bottom_rgb=(0.86, 0.44, 0.16)
    )
    # Right: Old Neighbor (dark gray shirt, blue patched pants)
    neigh_root, neigh_arm, _ = import_human_costumed(
        "Neighbor", 1.72, (0.40, 0.0, -0.20), rot_z=-86.0,
        top_rgb=(0.36, 0.38, 0.42), bottom_rgb=(0.28, 0.38, 0.56)
    )

    # ROCK-STEADY CAMERAMAN (38mm portrait lens, auto-locked onto exact world-space hand-handoff midpoint!)
    cd = bpy.data.cameras.new("CamS03")
    cd.sensor_fit = "VERTICAL"
    cd.sensor_height = 36.0
    cd.lens = 38.0
    cd.dof.use_dof = False
    cam = bpy.data.objects.new("CamS03", cd)
    scene.collection.objects.link(cam)
    scene.camera = cam

    # Compute exact handoff height from boy's waist/chest so hands meet naturally in center!
    bpy.context.view_layer.update()
    b_sh = boy_arm.matrix_world @ boy_arm.pose.bones["RightArm"].head
    n_sh = neigh_arm.matrix_world @ neigh_arm.pose.bones["RightArm"].head
    mid = (b_sh + n_sh) * 0.5
    hand_z = mid.z - 0.16
    print(f"AUTO-FRAME HANDOFF CENTER: mid=({mid.x:.2f},{mid.y:.2f},{hand_z:.2f})")

    # Rock-steady downward 22deg insert locked DEAD-CENTER on the hands!
    cam_loc = Vector((mid.x, mid.y - 1.55, hand_z + 0.52))
    tgt = Vector((mid.x, mid.y, hand_z - 0.04))
    cam.location = cam_loc
    cam.rotation_euler = (tgt - cam_loc).to_track_quat("-Z", "Y").to_euler()

    # Render 3 Contact Gate Keyframes:
    states = [
        ("K1_approach", Vector((mid.x + 0.16, mid.y - 0.05, hand_z + 0.04)), Vector((mid.x - 0.16, mid.y - 0.05, hand_z - 0.04)), "neighbor"),
        ("K2_contact",  Vector((mid.x + 0.02, mid.y - 0.05, hand_z + 0.01)), Vector((mid.x - 0.02, mid.y - 0.05, hand_z)),        "neighbor"),
        ("K3_gripped",  Vector((mid.x + 0.24, mid.y - 0.05, hand_z + 0.08)), Vector((mid.x - 0.04, mid.y - 0.05, hand_z + 0.02)), "boy"),
    ]

    rev = None
    for label, n_tgt, b_tgt, holder in states:
        aim_arm_toward(neigh_arm, "Right", n_tgt)
        aim_arm_toward(boy_arm, "Right", b_tgt)
        aim_arm_toward(boy_arm, "Left", b_tgt + Vector((0.0, 0.04, -0.02)))

        if rev is not None:
            for ch in list(rev.children):
                bpy.data.objects.remove(ch, do_unlink=True)
            bpy.data.objects.remove(rev, do_unlink=True)

        if holder == "neighbor":
            rev = make_revolver_attached(neigh_arm, "RightHand", local_loc=(0.0, 0.06, 0.01), local_rot=(0, 90, 90), scale=0.85)
        else:
            rev = make_revolver_attached(boy_arm, "RightHand", local_loc=(0.0, 0.06, 0.01), local_rot=(0, -90, -90), scale=0.85)

        bpy.context.view_layer.update()
        scene.render.filepath = str(OUT_DIR / f"{label}.jpg")
        bpy.ops.render.render(write_still=True)

    # Combine into 3-panel Contact Verification Strip
    tw, th = 405, 720
    strip = Image.new("RGB", (tw * 3, th), (15, 18, 24))
    d = ImageDraw.Draw(strip)
    for i, (label, _, _, _) in enumerate(states):
        im = Image.open(OUT_DIR / f"{label}.jpg").resize((tw, th), Image.Resampling.LANCZOS)
        strip.paste(im, (i * tw, 0))
        d.rectangle([i * tw + 8, 8, i * tw + 165, 36], fill=(0, 0, 0))
        d.text((i * tw + 14, 14), label, fill=(255, 216, 41))
    strip.save(OUT_DIR / "s03_contact_gate.jpg", quality=94)
    print("S03 3-KEYFRAME CONTACT GATE COMPLETE!")


if __name__ == "__main__":
    main()
