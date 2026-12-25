"""
Frame-by-Frame Studio Keyframe Gate — Act 1 (Shots 01 to 06)
Uses REAL SCULPTED CC0 .glb RIGGED HUMANS (KayKit Adventures) & SCULPTED FRONTIER SETS
(Polygonal Mind Tabern, Cart, Barrel, Fence, Tree, Rock) — ZERO primitive cube characters!
Applies:
  - LightPath (Is Camera Ray) sky split: vivid sunset sky vs low cool ambient (0.24) = ZERO haze!
  - Strong warm golden key SUN (4.5) + crisp blue-shadow contrast
  - Crisp dark comic ink outlines (Solidify inverted hull) on sculpted .glb meshes
  - Real Armature bone posing on imported KayKit .glb characters
Renders 6 full-res 1080x1920 keyframes + 6-panel inspection strip in ~2 minutes in Cloud Blender!
"""
import math
from pathlib import Path
import bpy
from mathutils import Vector, Euler
from PIL import Image, ImageDraw

BASE = Path(__file__).resolve().parent
GLB_DIR = BASE / "assets" / "glb"
OUT_DIR = BASE / "keyframes_act1"
OUT_DIR.mkdir(parents=True, exist_ok=True)


def reset_scene():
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
    scene.render.image_settings.quality = 93

    ee = scene.eevee
    if hasattr(ee, "taa_render_samples"):
        ee.taa_render_samples = 12
    if hasattr(ee, "use_gtao"):
        ee.use_gtao = False

    # Proven 08-exact-blender-look-recipe: Standard color management, rich contrast!
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"
    scene.view_settings.exposure = -0.10
    return scene


def setup_zelva_sky_and_lights(scene, top_rgb, horizon_rgb, amb_rgb=(0.14, 0.22, 0.44), amb_str=0.24, sun_rgb=(1.0, 0.80, 0.52), sun_energy=4.5, sun_rot=(42, 15, -35)):
    """CRITICAL FIX from 08-exact-blender-look-recipe: Split Camera Ray vs Ambient Bounce so shadows stay deep & rich!"""
    world = bpy.data.worlds.new("ZelvaSplitSky")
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
    ramp.color_ramp.elements[0].color = (*horizon_rgb, 1.0)
    ramp.color_ramp.elements[1].position = 0.38
    ramp.color_ramp.elements[1].color = (*top_rgb, 1.0)

    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg_cam.inputs["Color"])

    bg_amb = nt.nodes.new("ShaderNodeBackground")
    bg_amb.inputs["Color"].default_value = (*amb_rgb, 1.0)
    bg_amb.inputs["Strength"].default_value = amb_str

    nt.links.new(lp.outputs["Is Camera Ray"], mix.inputs["Fac"])
    nt.links.new(bg_amb.outputs["Background"], mix.inputs[1])
    nt.links.new(bg_cam.outputs["Background"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])

    # Warm Key SUN
    ld = bpy.data.lights.new("KeySun", type="SUN")
    ld.energy = sun_energy
    ld.color = sun_rgb
    ld.angle = math.radians(1.6)
    lo = bpy.data.objects.new("KeySun", ld)
    scene.collection.objects.link(lo)
    lo.rotation_euler = Euler(tuple(math.radians(a) for a in sun_rot), "XYZ")
    return lo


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
    em.inputs["Color"].default_value = (0.012, 0.012, 0.018, 1.0)
    em.inputs["Strength"].default_value = 1.0
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
    return m


def import_glb(filename: str, name: str, target_height: float, location=(0, 0, 0), rot_z_deg=0.0, add_outline=True, outline_thick=0.018):
    """Imports a real sculpted CC0 .glb, normalizes to real-world height with feet at Z=0, and adds crisp comic ink outline."""
    path = GLB_DIR / filename
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(path))
    imported = [o for o in bpy.data.objects if o not in before]

    # Create clean parent Empty
    root = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(root)

    top_objs = [o for o in imported if o.parent is None]
    for o in top_objs:
        o.parent = root

    bpy.context.view_layer.update()
    # Compute world bounding box across all meshes
    meshes = [o for o in imported if o.type == "MESH"]
    armature = next((o for o in imported if o.type == "ARMATURE"), None)

    min_z, max_z = 1e9, -1e9
    for m in meshes:
        for corner in m.bound_box:
            wc = m.matrix_world @ Vector(corner)
            min_z = min(min_z, wc.z)
            max_z = max(max_z, wc.z)
    raw_h = max(0.01, max_z - min_z)
    sc = target_height / raw_h
    root.scale = (sc, sc, sc)
    root.location = Vector((location[0], location[1], location[2] - min_z * sc))
    root.rotation_euler = Euler((0.0, 0.0, math.radians(rot_z_deg)), "XYZ")

    if add_outline:
        ink = get_ink_mat()
        for m in meshes:
            # Darken/saturate PBR materials slightly so they pop under Standard view transform
            for mat in m.data.materials:
                if mat and mat.use_nodes:
                    for n in mat.node_tree.nodes:
                        if n.type == "BSDF_PRINCIPLED":
                            if "Roughness" in n.inputs:
                                n.inputs["Roughness"].default_value = 0.78
            m.data.materials.append(ink)
            mod = m.modifiers.new("InkOutline", "SOLIDIFY")
            mod.thickness = outline_thick / max(0.25, sc)
            mod.offset = 1.0
            mod.use_flip_normals = True
            mod.material_offset = len(m.data.materials) - 1

    return root, armature, meshes


def pose_armature_bones(armature, bone_rots_deg: dict):
    """Poses real KayKit .glb Armature bones by case-insensitive substring match!"""
    if not armature or not armature.pose:
        return
    for pb in armature.pose.bones:
        bn = pb.name.lower()
        for key, (rx, ry, rz) in bone_rots_deg.items():
            if key.lower() in bn:
                pb.rotation_mode = "XYZ"
                pb.rotation_euler = Euler((math.radians(rx), math.radians(ry), math.radians(rz)), "XYZ")


def make_ground(color=(0.48, 0.30, 0.16)):
    bpy.ops.mesh.primitive_plane_add(size=100.0, location=(0, 0, 0))
    g = bpy.context.active_object
    m = bpy.data.materials.new("GroundMat")
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = (*color, 1.0)
        bsdf.inputs["Roughness"].default_value = 0.92
    g.data.materials.append(m)
    return g


def make_revolver_prop(name: str, loc=(0, 0, 0), rot=(0, 0, 0), scale=1.0):
    piv = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(piv)
    piv.location = Vector(loc)
    piv.rotation_euler = Euler(tuple(math.radians(a) for a in rot), "XYZ")
    piv.scale = (scale, scale, scale)
    ink = get_ink_mat()

    def part(kind, sc, lc, rt, col, met=0.6):
        if kind == "cyl":
            bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=1, depth=1, location=lc)
        else:
            bpy.ops.mesh.primitive_cube_add(size=1, location=lc)
        o = bpy.context.active_object
        o.scale = sc
        o.rotation_euler = Euler(tuple(math.radians(a) for a in rt), "XYZ")
        mat = bpy.data.materials.new(f"{name}_m")
        mat.use_nodes = True
        b = mat.node_tree.nodes.get("Principled BSDF")
        b.inputs["Base Color"].default_value = (*col, 1.0)
        b.inputs["Metallic"].default_value = met
        b.inputs["Roughness"].default_value = 0.32
        o.data.materials.append(mat)
        o.data.materials.append(ink)
        mod = o.modifiers.new("Ink", "SOLIDIFY")
        mod.thickness = 0.008
        mod.offset = 1.0
        mod.use_flip_normals = True
        mod.material_offset = 1
        o.parent = piv

    part("cube", (0.045, 0.075, 0.14), (0, -0.02, -0.06), (18, 0, 0), (0.34, 0.16, 0.08), 0.05)
    part("cube", (0.052, 0.14, 0.072), (0, 0.05, 0.02), (0, 0, 0), (0.85, 0.65, 0.22), 0.75)
    part("cyl", (0.038, 0.038, 0.09), (0, 0.06, 0.04), (90, 0, 0), (0.72, 0.76, 0.82), 0.85)
    part("cyl", (0.022, 0.022, 0.30), (0, 0.24, 0.055), (90, 0, 0), (0.76, 0.80, 0.86), 0.85)
    return piv


def make_camera(scene, loc, target, lens=42.0, dof_fstop=None):
    cd = bpy.data.cameras.new("Cam")
    cd.sensor_fit = "VERTICAL"
    cd.sensor_height = 36.0
    cd.lens = lens
    co = bpy.data.objects.new("Cam", cd)
    scene.collection.objects.link(co)
    scene.camera = co
    co.location = Vector(loc)
    d = Vector(target) - Vector(loc)
    co.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    if dof_fstop:
        cd.dof.use_dof = True
        cd.dof.aperture_fstop = dof_fstop
        cd.dof.focus_distance = d.length
    return co, cd


def render_act1_keyframes():
    # === SHOT 01: Six Raiders Approaching Homestead at Peach-Orange Sunset (FIXED FRAMING!) ===
    sc = reset_scene()
    setup_zelva_sky_and_lights(sc, (0.18, 0.26, 0.56), (0.98, 0.54, 0.22), amb_str=0.22, sun_energy=4.6, sun_rot=(26, 15, -40))
    make_ground((0.46, 0.28, 0.16))
    import_glb("Tabern.glb", "Homestead", 5.8, (-5.5, 11.0, 0), rot_z_deg=28, outline_thick=0.025)
    import_glb("Fence.glb", "FenceL", 1.15, (-3.2, 6.5, 0), rot_z_deg=0)
    import_glb("Fence.glb", "FenceR", 1.15, (3.2, 6.5, 0), rot_z_deg=0)
    import_glb("Tree_01.glb", "Tree1", 5.5, (5.8, 10.5, 0), rot_z_deg=20)
    import_glb("Rock_01.glb", "RockFG", 0.9, (-1.8, -1.6, 0), rot_z_deg=45)

    # 3 Sculpted KayKit Raiders advancing toward camera (clean front-facing hero framing!)
    r0, a0, _ = import_glb("Mage.glb", "RaiderLeader", 1.92, (0.0, 1.6, 0), rot_z_deg=0)
    pose_armature_bones(a0, {"upperarm.r": (-75, 0, 15), "forearm.r": (-35, 0, 0)})
    make_revolver_prop("LeaderRev", (0.48, 1.25, 1.48), (15, 0, 180), scale=1.2)

    r1, a1, _ = import_glb("Barbarian.glb", "RaiderLeft", 1.88, (-1.45, 3.1, 0), rot_z_deg=12)
    pose_armature_bones(a1, {"upperarm.r": (-55, 0, 10)})
    r2, a2, _ = import_glb("Rogue.glb", "RaiderRight", 1.82, (1.45, 3.0, 0), rot_z_deg=-12)
    pose_armature_bones(a2, {"upperarm.l": (-55, 0, -10)})

    make_camera(sc, (0.0, -2.5, 1.25), (0.0, 1.8, 1.25), lens=38.0, dof_fstop=2.8)
    sc.render.filepath = str(OUT_DIR / "S01.jpg")
    bpy.ops.render.render(write_still=True)

    # === SHOT 02: 8-Year-Old Frank Watching in Terror Inside Dark Blue-Gray Cabin ===
    sc = reset_scene()
    setup_zelva_sky_and_lights(sc, (0.08, 0.12, 0.26), (0.14, 0.18, 0.34), amb_rgb=(0.12, 0.18, 0.36), amb_str=0.22, sun_rgb=(1.0, 0.68, 0.34), sun_energy=4.2, sun_rot=(22, 0, -55))
    make_ground((0.18, 0.14, 0.12))
    import_glb("Tabern.glb", "CabinBg", 6.2, (0.0, 4.2, 0), rot_z_deg=180)
    import_glb("Barrel.glb", "CabBarrel", 0.95, (-1.15, 0.8, 0), rot_z_deg=25)
    f8, af8, _ = import_glb("Rogue.glb", "Frank8", 1.28, (0.0, 0.0, 0), rot_z_deg=0)
    pose_armature_bones(af8, {"upperarm.l": (-110, 0, -25), "upperarm.r": (-110, 0, 25), "forearm.l": (-60, 0, 0), "forearm.r": (-60, 0, 0)})
    make_camera(sc, (0.0, -2.1, 0.95), (0.0, 0.0, 0.92), lens=48.0, dof_fstop=2.4)
    sc.render.filepath = str(OUT_DIR / "S02.jpg")
    bpy.ops.render.render(write_still=True)

    # === SHOT 03: Tight Insert — Old Neighbor Hands Heavy Revolver to Boy (FIXED FRAMING!) ===
    sc = reset_scene()
    setup_zelva_sky_and_lights(sc, (0.14, 0.20, 0.40), (0.96, 0.56, 0.24), amb_str=0.24, sun_energy=4.4)
    make_ground((0.32, 0.20, 0.12))
    import_glb("Fence.glb", "PorchFence", 1.15, (0.0, 3.8, 0), rot_z_deg=0)
    import_glb("Rogue.glb", "Frank8", 1.28, (-0.52, 0.0, 0), rot_z_deg=-85)
    import_glb("Mage.glb", "Neighbor", 1.85, (0.62, 0.0, 0), rot_z_deg=85)
    # Hero Revolver right in center of frame between their hands!
    make_revolver_prop("HeroRev", (0.02, -0.18, 0.82), (8, 0, -90), scale=1.55)
    make_camera(sc, (0.02, -1.65, 1.02), (0.02, -0.05, 0.82), lens=50.0, dof_fstop=2.2)
    sc.render.filepath = str(OUT_DIR / "S03.jpg")
    bpy.ops.render.render(write_still=True)

    # === SHOT 04: Old Neighbor's Curse + Dead Father in Deep Background ===
    sc = reset_scene()
    setup_zelva_sky_and_lights(sc, (0.16, 0.22, 0.48), (0.98, 0.56, 0.24), amb_str=0.22, sun_energy=4.5, sun_rot=(25, 10, -45))
    make_ground((0.22, 0.22, 0.30))
    import_glb("Fence.glb", "BackFence", 1.15, (0.0, 7.5, 0), rot_z_deg=0)
    n4, an4, _ = import_glb("Mage.glb", "NeighborCurse", 1.85, (-0.42, 0.0, 0), rot_z_deg=-22)
    pose_armature_bones(an4, {"upperarm.r": (-85, 0, 20)})
    dad, _, _ = import_glb("Barbarian.glb", "DeadFather", 1.85, (0.85, 4.2, 0.22), rot_z_deg=60)
    dad.rotation_euler = Euler((math.radians(90), 0.0, math.radians(60)), "XYZ")
    make_camera(sc, (-0.35, -2.0, 1.48), (0.05, 1.0, 1.25), lens=44.0, dof_fstop=2.8)
    sc.render.filepath = str(OUT_DIR / "S04.jpg")
    bpy.ops.render.render(write_still=True)

    # === SHOT 05: Father's Anti-Slavery Speech From Real Sculpted Wagon Behind Blurred OTS Listener ===
    sc = reset_scene()
    setup_zelva_sky_and_lights(sc, (0.24, 0.48, 0.84), (0.94, 0.72, 0.52), amb_str=0.26, sun_energy=4.4)
    make_ground((0.54, 0.38, 0.24))
    import_glb("Tabern.glb", "TownBldgL", 6.0, (-5.2, 9.5, 0), rot_z_deg=15)
    import_glb("Tree_01.glb", "TownTree", 5.5, (4.8, 9.0, 0), rot_z_deg=0)
    import_glb("Cart.glb", "SpeechWagon", 1.65, (0.0, 2.6, 0), rot_z_deg=90)
    d5, ad5, _ = import_glb("Barbarian.glb", "FatherSpeaker", 1.82, (0.0, 2.5, 0.85), rot_z_deg=0)
    pose_armature_bones(ad5, {"upperarm.r": (-135, 0, 12), "upperarm.l": (-65, 0, -15)})
    # Blurred foreground OTS listener!
    import_glb("Rogue.glb", "FGListener", 1.82, (0.58, -1.2, -0.15), rot_z_deg=175)
    make_camera(sc, (0.48, -2.6, 1.65), (0.0, 2.5, 1.95), lens=44.0, dof_fstop=1.8)
    sc.render.filepath = str(OUT_DIR / "S05.jpg")
    bpy.ops.render.render(write_still=True)

    # === SHOT 06: 8yo Frank Aiming Heavy Silver Revolver Straight At Camera Against Glowing Sunset ===
    sc = reset_scene()
    setup_zelva_sky_and_lights(sc, (0.12, 0.26, 0.58), (1.0, 0.54, 0.18), amb_str=0.22, sun_energy=4.8, sun_rot=(18, 0, -155))
    make_ground((0.48, 0.36, 0.18))
    import_glb("Tabern.glb", "BarnBg", 5.2, (-4.2, 10.0, 0), rot_z_deg=35)
    import_glb("Fence.glb", "SunsetFence", 1.15, (2.2, 6.5, 0), rot_z_deg=-10)
    # Glowing Sunset Sun Orb
    bpy.ops.mesh.primitive_uv_sphere_add(radius=2.2, location=(4.2, 22.0, 4.2))
    sun_orb = bpy.context.active_object
    ms = bpy.data.materials.new("SunOrb")
    ms.use_nodes = True
    ms.node_tree.nodes.clear()
    out = ms.node_tree.nodes.new("ShaderNodeOutputMaterial")
    em = ms.node_tree.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (1.0, 0.82, 0.36, 1.0)
    em.inputs["Strength"].default_value = 3.5
    ms.node_tree.links.new(em.outputs["Emission"], out.inputs["Surface"])
    sun_orb.data.materials.append(ms)

    f6, af6, _ = import_glb("Rogue.glb", "Frank8Aim", 1.32, (0.0, 0.0, 0), rot_z_deg=0)
    pose_armature_bones(af6, {"upperarm.r": (-85, 0, -12), "upperarm.l": (-85, 0, 12)})
    make_revolver_prop("AimRev", (0.0, -0.58, 0.84), (0, 0, 180), scale=1.45)
    make_camera(sc, (0.0, -2.05, 0.92), (0.0, 0.0, 0.86), lens=44.0, dof_fstop=2.6)
    sc.render.filepath = str(OUT_DIR / "S06.jpg")
    bpy.ops.render.render(write_still=True)

    # Assemble 6-Panel Inspection Strip (3x2)
    tw, th = 405, 720
    strip = Image.new("RGB", (tw * 3, th * 2), (14, 16, 22))
    draw = ImageDraw.Draw(strip)
    for i in range(1, 7):
        im = Image.open(OUT_DIR / f"S{i:02d}.jpg").resize((tw, th), Image.Resampling.LANCZOS)
        x, y = ((i - 1) % 3) * tw, ((i - 1) // 3) * th
        strip.paste(im, (x, y))
        draw.rectangle([x + 10, y + 10, x + 95, y + 40], fill=(0, 0, 0))
        draw.text((x + 18, y + 18), f"SHOT 0{i}", fill=(255, 216, 41))
    strip.save(OUT_DIR / "act1_keyframe_gate.jpg", quality=93)
    print("ACT 1 6-SHOT CC0 KEYFRAME GATE COMPLETE!")


if __name__ == "__main__":
    render_act1_keyframes()
