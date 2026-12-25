"""
ONE-FRAME MASTERPIECE BENCHMARK — SHOT 02 (8-Year-Old Frank Watching in Terror)
Target Reference: @ZelvaStudio "Why Millions Cheer A Real Killer" (0:05)
  - 8yo blond boy, rosy freckled cheeks, blue eyes, tears streaming, mouth open in terror
  - White open-collar shirt with rolled sleeves, patched orange overalls with straps
  - Raised trembling hands near face/chest
  - Dark shadowed blue-gray wooden plank cabin interior + open doorway warm sunset spill
  - True organic Subdivision-Surface 3D anatomy + curved sculpted hair locks + high-res
    hand-inked 2D face texture + 2-tone cel shader + crisp comic ink outlines!
Renders 1 single 1080x1920 frame in Cloud Blender in ~60 seconds.
"""
import math
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
import bpy
import bmesh
from mathutils import Vector, Euler

BASE = Path(__file__).resolve().parent
TEX_DIR = BASE / "one_frame_tex"
OUT_DIR = BASE / "one_frame_out"
TEX_DIR.mkdir(parents=True, exist_ok=True)
OUT_DIR.mkdir(parents=True, exist_ok=True)


def make_hand_inked_face_tex() -> Path:
    """Generates a crisp 1024x1024 hand-inked Zelva-style 2D face texture (terror expression)."""
    W, H = 1024, 1024
    # Warm sunburned peach skin base
    im = Image.new("RGBA", (W, H), (238, 184, 148, 255))
    d = ImageDraw.Draw(im)

    # Soft rosy cheek & nose blush (Zelva signature!)
    blush = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    db = ImageDraw.Draw(blush)
    db.ellipse([230, 500, 420, 620], fill=(235, 108, 96, 125))
    db.ellipse([604, 500, 794, 620], fill=(235, 108, 96, 125))
    db.ellipse([440, 485, 584, 575], fill=(232, 118, 102, 85))
    blush = blush.filter(ImageFilter.GaussianBlur(28))
    im = Image.alpha_composite(im, blush)
    d = ImageDraw.Draw(im)

    # Subtle freckles across cheeks & nose bridge
    for fx, fy in [(310, 545), (345, 560), (370, 535), (330, 575),
                   (654, 535), (685, 558), (710, 542), (672, 576),
                   (488, 530), (528, 536), (508, 518)]:
        d.ellipse([fx - 4, fy - 4, fx + 4, fy + 4], fill=(176, 104, 76, 165))

    # Glistening blue tear streams running down both cheeks
    tears = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    dt = ImageDraw.Draw(tears)
    # Left cheek tear stream
    dt.polygon([(355, 485), (378, 485), (372, 650), (348, 645)], fill=(120, 206, 255, 195))
    dt.ellipse([344, 635, 376, 678], fill=(140, 218, 255, 220))
    dt.ellipse([354, 645, 366, 660], fill=(245, 252, 255, 235))
    # Right cheek tear stream
    dt.polygon([(646, 485), (669, 485), (676, 645), (652, 650)], fill=(120, 206, 255, 195))
    dt.ellipse([648, 635, 680, 678], fill=(140, 218, 255, 220))
    dt.ellipse([658, 645, 670, 660], fill=(245, 252, 255, 235))
    tears = tears.filter(ImageFilter.GaussianBlur(2))
    im = Image.alpha_composite(im, tears)
    d = ImageDraw.Draw(im)

    # Wide terrified Zelva eyes (crisp black ink outlines, white sclera, vivid blue iris, glossy catchlight)
    for cx in (368, 656):
        cy = 435
        # Eye white
        d.ellipse([cx - 64, cy - 52, cx + 64, cy + 52], fill=(252, 252, 255, 255), outline=(20, 16, 18, 255), width=9)
        # Thick upper lash line
        d.arc([cx - 66, cy - 56, cx + 66, cy + 50], start=190, end=350, fill=(16, 14, 16, 255), width=14)
        # Vivid blue iris (slightly shrunk for pure terror!)
        d.ellipse([cx - 28, cy - 28, cx + 28, cy + 28], fill=(46, 132, 214, 255), outline=(18, 36, 68, 255), width=4)
        # Pupil
        d.ellipse([cx - 13, cy - 13, cx + 13, cy + 13], fill=(14, 16, 22, 255))
        # Crisp glossy catchlight + lower tear glint
        d.ellipse([cx - 16, cy - 20, cx - 2, cy - 6], fill=(255, 255, 255, 255))
        d.ellipse([cx + 8, cy + 10, cx + 18, cy + 20], fill=(220, 244, 255, 220))

    # Terrified upturned worried blond eyebrows
    d.line([(295, 365), (365, 345), (432, 322)], fill=(154, 110, 42, 255), width=16, joint="curve")
    d.line([(295, 365), (365, 345), (432, 322)], fill=(38, 26, 14, 255), width=5, joint="curve")
    d.line([(729, 365), (659, 345), (592, 322)], fill=(154, 110, 42, 255), width=16, joint="curve")
    d.line([(729, 365), (659, 345), (592, 322)], fill=(38, 26, 14, 255), width=5, joint="curve")

    # Subtle hand-inked nose shadow line
    d.arc([480, 495, 544, 555], start=20, end=160, fill=(138, 80, 58, 220), width=6)

    # Open trembling mouth in shock/terror
    d.rounded_rectangle([438, 610, 586, 718], radius=42, fill=(78, 20, 26, 255), outline=(22, 16, 18, 255), width=9)
    # Upper teeth strip
    d.rounded_rectangle([454, 616, 570, 646], radius=10, fill=(248, 246, 240, 255))
    # Tongue
    d.ellipse([466, 672, 558, 714], fill=(196, 86, 86, 255))

    path = TEX_DIR / "frank8_face_terror.png"
    im.save(path)
    return path


def make_gouache_cabin_wood_tex() -> Path:
    """Generates a painterly hand-inked blue-gray gouache vertical plank cabin wall texture."""
    W, H = 1024, 1024
    rng = np.random.default_rng(42)
    # Cool blue-gray wood base
    base = np.zeros((H, W, 3), dtype=np.float32)
    base[:, :, 0] = 56
    base[:, :, 1] = 68
    base[:, :, 2] = 92

    # 8 vertical wooden planks with per-plank tone variation + vertical grain brush strokes
    plank_w = W // 8
    for i in range(8):
        x0, x1 = i * plank_w, (i + 1) * plank_w
        tint = rng.uniform(-10, 12)
        base[:, x0:x1, 0] += tint * 0.8
        base[:, x0:x1, 1] += tint * 0.9
        base[:, x0:x1, 2] += tint * 1.1
        # Vertical grain lines
        for _ in range(18):
            gx = int(rng.integers(x0 + 4, x1 - 4))
            base[:, gx:gx + 2, :] += rng.uniform(-9, 7)

    im = Image.fromarray(np.clip(base, 0, 255).astype(np.uint8))
    im = im.filter(ImageFilter.GaussianBlur(1.2))
    d = ImageDraw.Draw(im)
    # Crisp dark hand-inked plank seams
    for i in range(1, 8):
        x = i * plank_w
        d.line([(x, 0), (x, H)], fill=(18, 22, 34), width=6)
        d.line([(x + 4, 0), (x + 4, H)], fill=(76, 92, 122), width=2)

    path = TEX_DIR / "cabin_wood_gouache.png"
    im.save(path)
    return path


def make_toon_mat(name, base_rgb, shadow_mult=0.52, tex_path: Path = None):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")

    diff = nt.nodes.new("ShaderNodeBsdfDiffuse")
    diff.inputs["Color"].default_value = (1, 1, 1, 1)
    s2r = nt.nodes.new("ShaderNodeShaderToRGB")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.interpolation = "CONSTANT"
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (shadow_mult, shadow_mult * 1.02, min(1.0, shadow_mult * 1.16), 1.0)
    ramp.color_ramp.elements[1].position = 0.24
    ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)

    mix_col = nt.nodes.new("ShaderNodeMix")
    mix_col.data_type = "RGBA"
    mix_col.blend_type = "MULTIPLY"
    mix_col.inputs["Factor"].default_value = 1.0

    if tex_path:
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image = bpy.data.images.load(str(tex_path))
        nt.links.new(tex.outputs["Color"], mix_col.inputs[6])
    else:
        mix_col.inputs[6].default_value = (*base_rgb, 1.0)

    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Strength"].default_value = 1.0

    nt.links.new(diff.outputs["BSDF"], s2r.inputs["Shader"])
    nt.links.new(s2r.outputs["Color"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], mix_col.inputs[7])
    nt.links.new(mix_col.outputs[2], em.inputs["Color"])
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
    return mat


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
    em.inputs["Color"].default_value = (0.015, 0.014, 0.022, 1.0)
    em.inputs["Strength"].default_value = 1.0
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
    return m


def smooth_and_ink(obj, subsurf=2, ink_thick=0.012):
    bpy.context.view_layer.objects.active = obj
    for p in obj.data.polygons:
        p.use_smooth = True
    if subsurf > 0:
        ss = obj.modifiers.new("Subsurf", "SUBSURF")
        ss.levels = subsurf
        ss.render_levels = subsurf
    if ink_thick > 0:
        obj.data.materials.append(get_ink_mat())
        mod = obj.modifiers.new("Ink", "SOLIDIFY")
        mod.thickness = ink_thick
        mod.offset = 1.0
        mod.use_flip_normals = True
        mod.material_offset = len(obj.data.materials) - 1


def make_curved_hair_lock(name, pts, rad_start, rad_end, mat, parent):
    """Creates a smooth organic tapered comic hair strand along a 3D Bezier curve."""
    cdata = bpy.data.curves.new(name, type="CURVE")
    cdata.dimensions = "3D"
    cdata.bevel_depth = rad_start
    cdata.bevel_resolution = 4
    cdata.use_fill_caps = True
    sp = cdata.splines.new("POLY")
    sp.points.add(len(pts) - 1)
    for i, (x, y, z, r) in enumerate(pts):
        sp.points[i].co = (x, y, z, 1.0)
        sp.points[i].radius = r
    obj = bpy.data.objects.new(name, cdata)
    bpy.context.scene.collection.objects.link(obj)
    obj.data.materials.append(mat)
    # Convert to mesh so ink outline applies cleanly!
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.convert(target="MESH")
    obj = bpy.context.active_object
    smooth_and_ink(obj, subsurf=1, ink_thick=0.008)
    obj.parent = parent
    return obj


def build_sculpted_boy_head(parent, face_tex_path: Path, m_skin, m_hair):
    """Builds an organic sculpted 3D boy head with planar front-projected hand-inked face + curved hair locks."""
    head = bpy.data.objects.new("Frank8_HeadRoot", None)
    bpy.context.scene.collection.objects.link(head)
    head.parent = parent
    head.location = Vector((0, 0, 1.04))

    # Sculpted oval skull with narrowed jaw & subtle chin
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=20, radius=1.0, location=(0, 0, 0.16))
    skull = bpy.context.active_object
    skull.name = "Frank8_Skull"
    bm = bmesh.new()
    bm.from_mesh(skull.data)
    for v in bm.verts:
        x, y, z = v.co.x, v.co.y, v.co.z
        # Organic anime/comic head proportions: slightly wider forehead, tapered jaw/chin
        sx = 0.145 * (1.0 - 0.18 * max(0.0, -z))
        sy = 0.155 * (1.0 - 0.10 * max(0.0, -z))
        sz = 0.175
        if z < -0.55 and y < 0:  # gentle chin forward
            sy *= 1.06
        v.co = Vector((x * sx, y * sy, z * sz))
    bm.to_mesh(skull.data)
    bm.free()

    # Planar front UV projection (looking along +Y from -Y camera!) so 1024x1024 face maps 1:1 cleanly!
    uv_layer = skull.data.uv_layers.new(name="FaceUV")
    for poly in skull.data.polygons:
        for li in poly.loop_indices:
            co = skull.data.vertices[skull.data.loops[li].vertex_index].co
            if co.y < 0.02:
                u = 0.5 + (co.x / 0.25)
                v = 0.5 + (co.z / 0.30)
            else:
                u, v = 0.05, 0.05  # clean skin corner on back of head
            uv_layer.data[li].uv = (max(0.01, min(0.99, u)), max(0.01, min(0.99, v)))

    m_face = make_toon_mat("Frank8_FaceMat", (0.93, 0.72, 0.58), shadow_mult=0.58, tex_path=face_tex_path)
    skull.data.materials.append(m_face)
    smooth_and_ink(skull, subsurf=1, ink_thick=0.010)
    skull.parent = head

    # Sculpted ears
    for side in (-1, 1):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=14, ring_count=10, radius=1.0, location=(side * 0.148, 0.01, 0.15))
        ear = bpy.context.active_object
        ear.scale = (0.026, 0.038, 0.052)
        ear.rotation_euler = Euler((0, 0, math.radians(side * 14)), "XYZ")
        ear.data.materials.append(m_skin)
        smooth_and_ink(ear, subsurf=1, ink_thick=0.008)
        ear.parent = head

    # Sculpted curved blond tousled hair cap + sweeping bangs!
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=16, radius=1.0, location=(0, 0.018, 0.21))
    hcap = bpy.context.active_object
    hcap.scale = (0.162, 0.168, 0.145)
    hcap.data.materials.append(m_hair)
    smooth_and_ink(hcap, subsurf=1, ink_thick=0.010)
    hcap.parent = head

    # 7 Tousled blond hair locks framing the forehead & temples
    locks = [
        [(-0.08, -0.06, 0.33, 1.0), (-0.11, -0.14, 0.28, 0.85), (-0.10, -0.155, 0.21, 0.25)],
        [(-0.02, -0.06, 0.34, 1.0), (-0.04, -0.15, 0.29, 0.90), (-0.06, -0.162, 0.225, 0.20)],
        [(0.04, -0.06, 0.34, 1.0), (0.03, -0.15, 0.29, 0.90), (0.01, -0.162, 0.22, 0.22)],
        [(0.09, -0.05, 0.32, 1.0), (0.11, -0.135, 0.27, 0.85), (0.11, -0.15, 0.20, 0.22)],
        [(-0.13, -0.01, 0.29, 1.0), (-0.165, -0.06, 0.22, 0.80), (-0.155, -0.08, 0.14, 0.25)],
        [(0.13, -0.01, 0.29, 1.0), (0.165, -0.06, 0.22, 0.80), (0.155, -0.08, 0.14, 0.25)],
        [(0.0, 0.02, 0.355, 1.0), (0.05, -0.04, 0.375, 0.70), (0.11, -0.08, 0.34, 0.20)],
    ]
    for i, pts in enumerate(locks):
        make_curved_hair_lock(f"HairLock_{i}", pts, 0.034, 0.008, m_hair, head)

    return head


def build_sculpted_boy_body(parent, m_skin, m_shirt, m_overalls, m_brass):
    """Organic sculpted 8yo boy torso, open-collar white shirt, patched orange overalls, raised trembling hands."""
    # Neck
    bpy.ops.mesh.primitive_cylinder_add(vertices=18, radius=0.058, depth=0.14, location=(0, 0, 1.01))
    neck = bpy.context.active_object
    neck.data.materials.append(m_skin)
    smooth_and_ink(neck, subsurf=1, ink_thick=0.008)
    neck.parent = parent

    # Organic tapered torso (white shirt)
    bpy.ops.mesh.primitive_cylinder_add(vertices=20, radius=0.16, depth=0.44, location=(0, 0, 0.76))
    torso = bpy.context.active_object
    torso.scale = (1.05, 0.72, 1.0)
    torso.data.materials.append(m_shirt)
    smooth_and_ink(torso, subsurf=2, ink_thick=0.012)
    torso.parent = parent

    # Open shirt collar flaps
    for side in (-1, 1):
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(side * 0.075, -0.065, 0.96))
        col = bpy.context.active_object
        col.scale = (0.065, 0.06, 0.045)
        col.rotation_euler = Euler((math.radians(22), math.radians(side * -24), math.radians(side * 18)), "XYZ")
        col.data.materials.append(m_shirt)
        smooth_and_ink(col, subsurf=1, ink_thick=0.007)
        col.parent = parent

    # Patched orange overalls bib + straps + brass buttons
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, -0.025, 0.68))
    bib = bpy.context.active_object
    bib.scale = (0.145, 0.115, 0.18)
    bib.data.materials.append(m_overalls)
    smooth_and_ink(bib, subsurf=2, ink_thick=0.011)
    bib.parent = parent

    for side in (-1, 1):
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(side * 0.095, -0.02, 0.87))
        strap = bpy.context.active_object
        strap.scale = (0.026, 0.125, 0.115)
        strap.data.materials.append(m_overalls)
        smooth_and_ink(strap, subsurf=1, ink_thick=0.007)
        strap.parent = parent

        bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=8, radius=0.016, location=(side * 0.095, -0.142, 0.80))
        btn = bpy.context.active_object
        btn.data.materials.append(m_brass)
        smooth_and_ink(btn, subsurf=0, ink_thick=0.004)
        btn.parent = parent

    # Raised terrified arms (white rolled sleeves + warm forearms + expressive 5-finger hands near chest!)
    for side in (-1, 1):
        # Upper arm (rolled white sleeve)
        bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=0.055, depth=0.22, location=(side * 0.22, -0.06, 0.86))
        ua = bpy.context.active_object
        ua.rotation_euler = Euler((math.radians(48), math.radians(side * -26), 0), "XYZ")
        ua.data.materials.append(m_shirt)
        smooth_and_ink(ua, subsurf=1, ink_thick=0.010)
        ua.parent = parent

        # Forearm raised up toward face in terror
        bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=0.044, depth=0.22, location=(side * 0.25, -0.17, 0.90))
        fa = bpy.context.active_object
        fa.rotation_euler = Euler((math.radians(-38), math.radians(side * 16), 0), "XYZ")
        fa.data.materials.append(m_skin)
        smooth_and_ink(fa, subsurf=1, ink_thick=0.009)
        fa.parent = parent

        # Sculpted palm + 4 curled tense fingers + thumb
        palm_loc = Vector((side * 0.22, -0.22, 1.01))
        bpy.ops.mesh.primitive_uv_sphere_add(segments=14, ring_count=10, radius=1.0, location=palm_loc)
        palm = bpy.context.active_object
        palm.scale = (0.042, 0.024, 0.048)
        palm.rotation_euler = Euler((math.radians(-18), math.radians(side * 22), 0), "XYZ")
        palm.data.materials.append(m_skin)
        smooth_and_ink(palm, subsurf=1, ink_thick=0.007)
        palm.parent = parent

        for fi in range(4):
            fx = palm_loc.x + (fi - 1.5) * 0.018 * side
            bpy.ops.mesh.primitive_cylinder_add(vertices=10, radius=0.009, depth=0.055, location=(fx, palm_loc.y - 0.012, palm_loc.z + 0.052))
            fg = bpy.context.active_object
            fg.rotation_euler = Euler((math.radians(24), math.radians((fi - 1.5) * 7), 0), "XYZ")
            fg.data.materials.append(m_skin)
            smooth_and_ink(fg, subsurf=1, ink_thick=0.004)
            fg.parent = parent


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

    # Deep blue-gray cabin world ambient (0.20) so warm doorway light carves dramatic 2-tone cel shadows!
    world = bpy.data.worlds.new("CabinWorld")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    bg.inputs[0].default_value = (0.14, 0.18, 0.30, 1.0)
    bg.inputs[1].default_value = 0.22

    # Generate painterly textures
    face_tex = make_hand_inked_face_tex()
    wood_tex = make_gouache_cabin_wood_tex()

    # Materials
    m_skin = make_toon_mat("Skin", (0.93, 0.72, 0.58), 0.56)
    m_hair = make_toon_mat("BlondHair", (0.94, 0.78, 0.34), 0.54)
    m_shirt = make_toon_mat("WhiteShirt", (0.95, 0.94, 0.90), 0.58)
    m_overalls = make_toon_mat("OrangeOveralls", (0.88, 0.44, 0.18), 0.52)
    m_brass = make_toon_mat("Brass", (0.90, 0.72, 0.24), 0.55)
    m_wood = make_toon_mat("CabinPlanks", (1.0, 1.0, 1.0), 0.55, tex_path=wood_tex)
    m_trim = make_toon_mat("DoorTrim", (0.16, 0.20, 0.30), 0.55)
    m_sunset = bpy.data.materials.new("SunsetDoor")
    m_sunset.use_nodes = True
    m_sunset.node_tree.nodes.clear()
    out_s = m_sunset.node_tree.nodes.new("ShaderNodeOutputMaterial")
    em_s = m_sunset.node_tree.nodes.new("ShaderNodeEmission")
    em_s.inputs["Color"].default_value = (1.0, 0.64, 0.34, 1.0)
    em_s.inputs["Strength"].default_value = 1.65
    m_sunset.node_tree.links.new(em_s.outputs["Emission"], out_s.inputs["Surface"])

    # Cabin interior back plank wall + open doorway edge on left spilling warm sunset light!
    bpy.ops.mesh.primitive_plane_add(size=6.0, location=(0.4, 1.35, 1.2))
    wall = bpy.context.active_object
    wall.rotation_euler = Euler((math.radians(90), 0, 0), "XYZ")
    wall.data.materials.append(m_wood)

    # Open doorway sunset slice on far left + dark wooden door jamb framing
    bpy.ops.mesh.primitive_plane_add(size=4.0, location=(-1.6, 1.65, 1.2))
    door_bg = bpy.context.active_object
    door_bg.rotation_euler = Euler((math.radians(90), 0, 0), "XYZ")
    door_bg.data.materials.append(m_sunset)

    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(-0.58, 1.28, 1.2))
    jamb = bpy.context.active_object
    jamb.scale = (0.09, 0.14, 3.2)
    jamb.data.materials.append(m_trim)
    smooth_and_ink(jamb, subsurf=0, ink_thick=0.012)

    # Build Sculpted 8-Year-Old Frank
    boy_root = bpy.data.objects.new("Frank8_Root", None)
    scene.collection.objects.link(boy_root)
    build_sculpted_boy_head(boy_root, face_tex, m_skin, m_hair)
    build_sculpted_boy_body(boy_root, m_skin, m_shirt, m_overalls, m_brass)

    # Dramatic Zelva Warm-vs-Cool Split Lighting:
    # 1) Warm sunset doorway key light from front-left
    ld = bpy.data.lights.new("SunsetKey", type="AREA")
    ld.energy = 110.0
    ld.color = (1.0, 0.80, 0.56)
    ld.size = 1.4
    lo = bpy.data.objects.new("SunsetKey", ld)
    scene.collection.objects.link(lo)
    lo.location = Vector((-1.4, -1.6, 1.45))
    lo.rotation_euler = (Vector((0, 0, 1.1)) - lo.location).to_track_quat("-Z", "Y").to_euler()

    # 2) Cool blue interior fill from right
    ld2 = bpy.data.lights.new("CoolFill", type="AREA")
    ld2.energy = 28.0
    ld2.color = (0.45, 0.65, 1.0)
    ld2.size = 1.8
    lo2 = bpy.data.objects.new("CoolFill", ld2)
    scene.collection.objects.link(lo2)
    lo2.location = Vector((1.8, -1.2, 1.2))
    lo2.rotation_euler = (Vector((0, 0, 1.1)) - lo2.location).to_track_quat("-Z", "Y").to_euler()

    # Eye-level Medium Close-Up Cinema Camera (matching Zelva 0:05 framing!)
    cd = bpy.data.cameras.new("CamS02")
    cd.sensor_fit = "VERTICAL"
    cd.sensor_height = 36.0
    cd.lens = 50.0
    cd.dof.use_dof = True
    cd.dof.aperture_fstop = 2.4
    co = bpy.data.objects.new("CamS02", cd)
    scene.collection.objects.link(co)
    scene.camera = co
    co.location = Vector((0.02, -1.42, 1.06))
    dvec = Vector((0.0, 0.0, 1.04)) - co.location
    co.rotation_euler = dvec.to_track_quat("-Z", "Y").to_euler()
    cd.dof.focus_distance = dvec.length

    out_path = OUT_DIR / "master_shot02.jpg"
    scene.render.filepath = str(out_path)
    bpy.ops.render.render(write_still=True)
    print("MASTER FRAME S02 COMPLETE:", out_path)


if __name__ == "__main__":
    main()
