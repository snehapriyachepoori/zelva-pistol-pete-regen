"""
Agent 3 — Character, Expression & Acting Director (Cloud Blender 5.3)
Builds human-proportioned 3D Toon-Shaded Articulated Human Actors with:
  - Flat 2-tone Zelva comic cel shading (Diffuse -> ShaderToRGB -> Constant ColorRamp)
  - Crisp black Inverted-Hull ink outlines on every limb, hat, coat, and prop
  - Full articulated bone/pivot hierarchy (root, torso, head, L/R shoulders, elbows, hips, knees)
  - Dynamic facial expressions (eyes, blinks, brows, mouth shapes, tears, mustache/beard)
  - Real human acting poses (riding, aiming, firing recoil, quick-draw, falling, cheering, winking)
"""
import math
import bpy
from mathutils import Vector, Euler

_MAT_CACHE = {}


def get_outline_mat():
    if "_INK_OUTLINE" in _MAT_CACHE:
        return _MAT_CACHE["_INK_OUTLINE"]
    mat = bpy.data.materials.new("_INK_OUTLINE")
    mat.use_nodes = True
    mat.use_backface_culling = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    emit = nt.nodes.new("ShaderNodeEmission")
    emit.inputs["Color"].default_value = (0.015, 0.015, 0.022, 1.0)
    emit.inputs["Strength"].default_value = 1.0
    nt.links.new(emit.outputs["Emission"], out.inputs["Surface"])
    _MAT_CACHE["_INK_OUTLINE"] = mat
    return mat


def toon_mat(name: str, base_rgb, shadow_mult: float = 0.56, emit_strength: float = 0.0):
    key = (name, tuple(round(c, 3) for c in base_rgb), round(shadow_mult, 2), round(emit_strength, 2))
    if key in _MAT_CACHE:
        return _MAT_CACHE[key]
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")

    if emit_strength > 0.0:
        em = nt.nodes.new("ShaderNodeEmission")
        em.inputs["Color"].default_value = (*base_rgb, 1.0)
        em.inputs["Strength"].default_value = emit_strength
        nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
    else:
        diff = nt.nodes.new("ShaderNodeBsdfDiffuse")
        diff.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
        s2r = nt.nodes.new("ShaderNodeShaderToRGB")
        ramp = nt.nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.interpolation = "CONSTANT"
        ramp.color_ramp.elements[0].position = 0.0
        ramp.color_ramp.elements[0].color = (
            base_rgb[0] * shadow_mult,
            base_rgb[1] * shadow_mult,
            base_rgb[2] * shadow_mult,
            1.0,
        )
        ramp.color_ramp.elements[1].position = 0.28
        ramp.color_ramp.elements[1].color = (*base_rgb, 1.0)
        em = nt.nodes.new("ShaderNodeEmission")
        em.inputs["Strength"].default_value = 1.0
        nt.links.new(diff.outputs["BSDF"], s2r.inputs["Shader"])
        nt.links.new(s2r.outputs["Color"], ramp.inputs["Fac"])
        nt.links.new(ramp.outputs["Color"], em.inputs["Color"])
        nt.links.new(em.outputs["Emission"], out.inputs["Surface"])

    _MAT_CACHE[key] = mat
    return mat


def add_ink_outline(obj, thickness: float = 0.016):
    """Adds crisp Zelva black comic outline via inverted-hull Solidify."""
    if obj.type != "MESH":
        return
    ink = get_outline_mat()
    if len(obj.data.materials) == 0:
        obj.data.materials.append(toon_mat("DefaultWhite", (0.9, 0.9, 0.9)))
    obj.data.materials.append(ink)
    mod = obj.modifiers.new("InkOutline", "SOLIDIFY")
    mod.thickness = thickness
    mod.offset = 1.0
    mod.use_flip_normals = True
    mod.material_offset = len(obj.data.materials) - 1


def make_mesh(kind: str, name: str, scale, loc=(0, 0, 0), rot=(0, 0, 0), mat=None, parent=None, outline=0.014):
    if kind == "sphere":
        bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=12, radius=1.0, location=loc)
    elif kind == "cyl":
        bpy.ops.mesh.primitive_cylinder_add(vertices=14, radius=1.0, depth=1.0, location=loc)
    elif kind == "cone":
        bpy.ops.mesh.primitive_cone_add(vertices=14, radius1=1.0, radius2=0.2, depth=1.0, location=loc)
    else:
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = scale
    obj.rotation_euler = Euler(tuple(math.radians(a) for a in rot), "XYZ")
    if mat:
        obj.data.materials.append(mat)
    if outline > 0:
        add_ink_outline(obj, outline)
    if parent:
        obj.parent = parent
    return obj


def make_revolver(name: str, parent, scale: float = 1.0):
    """Detailed 3D toon silver-and-brass revolver with wooden grip."""
    piv = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(piv)
    piv.parent = parent
    piv.scale = (scale, scale, scale)

    m_steel = toon_mat("RevSteel", (0.76, 0.80, 0.86), 0.50)
    m_brass = toon_mat("RevBrass", (0.86, 0.68, 0.24), 0.55)
    m_wood = toon_mat("RevWood", (0.42, 0.22, 0.11), 0.55)

    # Grip
    make_mesh("cube", f"{name}_grip", (0.045, 0.07, 0.14), (0, -0.02, -0.05), (18, 0, 0), m_wood, piv, 0.008)
    # Brass frame + cylinder
    make_mesh("cube", f"{name}_frame", (0.05, 0.14, 0.07), (0, 0.05, 0.03), (0, 0, 0), m_brass, piv, 0.008)
    make_mesh("cyl", f"{name}_cyl", (0.036, 0.036, 0.085), (0, 0.06, 0.04), (90, 0, 0), m_steel, piv, 0.007)
    # Long barrel pointing +Y
    make_mesh("cyl", f"{name}_barrel", (0.022, 0.022, 0.28), (0, 0.22, 0.055), (90, 0, 0), m_steel, piv, 0.007)
    # Muzzle marker Empty for exact bullet/flash spawn!
    muzzle = bpy.data.objects.new(f"{name}_muzzle", None)
    bpy.context.scene.collection.objects.link(muzzle)
    muzzle.parent = piv
    muzzle.location = Vector((0.0, 0.37, 0.055))
    return piv, muzzle


def make_rifle(name: str, parent, scale: float = 1.0):
    piv = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(piv)
    piv.parent = parent
    piv.scale = (scale, scale, scale)
    m_steel = toon_mat("RifleSteel", (0.28, 0.32, 0.38), 0.50)
    m_wood = toon_mat("RifleWood", (0.46, 0.25, 0.12), 0.55)
    make_mesh("cube", f"{name}_stock", (0.05, 0.42, 0.09), (0, -0.10, -0.02), (8, 0, 0), m_wood, piv, 0.009)
    make_mesh("cyl", f"{name}_barrel", (0.022, 0.022, 0.72), (0, 0.36, 0.03), (90, 0, 0), m_steel, piv, 0.008)
    return piv


def create_human_actor(
    name: str,
    location=(0, 0, 0),
    rot_z: float = 0.0,
    height_scale: float = 1.0,
    skin=(0.94, 0.74, 0.58),
    shirt=(0.24, 0.44, 0.68),
    pants=(0.56, 0.46, 0.34),
    vest=None,
    duster=None,
    hat="cowboy",      # None, "cowboy", "bowler", "kepi", "shako", "tophat", "straw", "mascot"
    hat_color=(0.76, 0.62, 0.40),
    hair_color=(0.82, 0.68, 0.32),
    beard_color=None,
    mustache_color=None,
    mascot_head: bool = False,
    expression: str = "neutral",
):
    """Creates a fully articulated Zelva-style 3D toon human actor."""
    root = bpy.data.objects.new(f"Actor_{name}", None)
    bpy.context.scene.collection.objects.link(root)
    root.location = Vector(location)
    root.rotation_euler = Euler((0.0, 0.0, math.radians(rot_z)), "XYZ")
    root.scale = (height_scale, height_scale, height_scale)

    m_skin = toon_mat(f"{name}_skin", skin, 0.68)
    m_blush = toon_mat(f"{name}_blush", (0.94, 0.46, 0.42), 0.75)
    m_shirt = toon_mat(f"{name}_shirt", shirt, 0.56)
    m_pants = toon_mat(f"{name}_pants", pants, 0.54)
    m_boot = toon_mat(f"{name}_boot", (0.24, 0.15, 0.09), 0.50)
    m_hair = toon_mat(f"{name}_hair", hair_color, 0.55)
    m_hat = toon_mat(f"{name}_hat", hat_color, 0.54)
    m_belt = toon_mat(f"{name}_belt", (0.28, 0.16, 0.08), 0.50)
    m_white = toon_mat("EyeWhite", (0.98, 0.98, 0.99), 0.90)
    m_black = toon_mat("EyePupil", (0.04, 0.04, 0.06), 0.50)
    m_blue = toon_mat("EyeIris", (0.18, 0.48, 0.82), 0.65)
    m_mouth = toon_mat("MouthDark", (0.28, 0.07, 0.08), 0.60)
    m_tear = toon_mat("TearBlue", (0.42, 0.78, 0.98), 0.85, emit_strength=0.4)

    # Pelvis & Torso pivot
    pelvis = bpy.data.objects.new(f"{name}_pelvis", None)
    bpy.context.scene.collection.objects.link(pelvis)
    pelvis.parent = root
    pelvis.location = Vector((0.0, 0.0, 0.92))

    make_mesh("cube", f"{name}_hips", (0.36, 0.22, 0.18), (0, 0, 0), (0, 0, 0), m_pants, pelvis, 0.013)
    make_mesh("cube", f"{name}_belt", (0.39, 0.24, 0.06), (0, 0, 0.08), (0, 0, 0), m_belt, pelvis, 0.010)

    torso = bpy.data.objects.new(f"{name}_torso", None)
    bpy.context.scene.collection.objects.link(torso)
    torso.parent = pelvis
    torso.location = Vector((0.0, 0.0, 0.10))

    # Ribcage / shirt
    make_mesh("cube", f"{name}_chest", (0.42, 0.24, 0.50), (0, 0, 0.26), (0, 0, 0), m_shirt, torso, 0.015)
    if vest:
        m_vest = toon_mat(f"{name}_vest", vest, 0.55)
        make_mesh("cube", f"{name}_vest", (0.44, 0.255, 0.44), (0, 0.005, 0.24), (0, 0, 0), m_vest, torso, 0.013)
    if duster:
        m_dust = toon_mat(f"{name}_duster", duster, 0.52)
        make_mesh("cube", f"{name}_coat_top", (0.47, 0.27, 0.50), (0, -0.01, 0.25), (0, 0, 0), m_dust, torso, 0.015)
        make_mesh("cone", f"{name}_coat_skirt", (0.34, 0.24, 0.66), (0, -0.02, -0.26), (0, 0, 0), m_dust, pelvis, 0.015)

    # Neck & Head Pivot
    head_piv = bpy.data.objects.new(f"{name}_head", None)
    bpy.context.scene.collection.objects.link(head_piv)
    head_piv.parent = torso
    head_piv.location = Vector((0.0, 0.0, 0.54))

    make_mesh("cyl", f"{name}_neck", (0.075, 0.075, 0.14), (0, 0, 0.04), (0, 0, 0), m_skin, head_piv, 0.010)
    hs = 1.65 if mascot_head else 1.0
    make_mesh("sphere", f"{name}_skull", (0.16 * hs, 0.17 * hs, 0.195 * hs), (0, 0, 0.21 * hs), (0, 0, 0), m_skin, head_piv, 0.015)
    # Nose
    make_mesh("cone", f"{name}_nose", (0.032 * hs, 0.045 * hs, 0.075 * hs), (0, 0.175 * hs, 0.20 * hs), (-80, 0, 0), m_skin, head_piv, 0.008)
    # Rosy Zelva cheek blush
    make_mesh("sphere", f"{name}_blushL", (0.045 * hs, 0.018 * hs, 0.028 * hs), (-0.08 * hs, 0.145 * hs, 0.17 * hs), (0, 0, 0), m_blush, head_piv, 0.0)
    make_mesh("sphere", f"{name}_blushR", (0.045 * hs, 0.018 * hs, 0.028 * hs), (0.08 * hs, 0.145 * hs, 0.17 * hs), (0, 0, 0), m_blush, head_piv, 0.0)

    # Hair cap
    make_mesh("sphere", f"{name}_haircap", (0.17 * hs, 0.18 * hs, 0.14 * hs), (0, -0.02 * hs, 0.29 * hs), (0, 0, 0), m_hair, head_piv, 0.012)

    # Eyes (facing +Y)
    eyes = []
    for side, sx in (("L", -0.058 * hs), ("R", 0.058 * hs)):
        ew = make_mesh("sphere", f"{name}_eyeW_{side}", (0.034 * hs, 0.018 * hs, 0.038 * hs), (sx, 0.155 * hs, 0.235 * hs), (0, 0, 0), m_white, head_piv, 0.005)
        ep = make_mesh("sphere", f"{name}_eyeP_{side}", (0.016 * hs, 0.012 * hs, 0.018 * hs), (sx, 0.168 * hs, 0.235 * hs), (0, 0, 0), m_blue if "frank" in name.lower() or mascot_head else m_black, head_piv, 0.0)
        brow = make_mesh("cube", f"{name}_brow_{side}", (0.065 * hs, 0.022 * hs, 0.018 * hs), (sx, 0.165 * hs, 0.285 * hs), (0, 0, 0), m_hair, head_piv, 0.004)
        lid = make_mesh("cube", f"{name}_lid_{side}", (0.072 * hs, 0.024 * hs, 0.008 * hs), (sx, 0.172 * hs, 0.268 * hs), (0, 0, 0), m_skin, head_piv, 0.0)
        eyes.append((ew, ep, brow, lid))

    # Mouth
    mouth = make_mesh("cube", f"{name}_mouth", (0.075 * hs, 0.020 * hs, 0.022 * hs), (0, 0.162 * hs, 0.135 * hs), (0, 0, 0), m_mouth, head_piv, 0.004)
    tears = []
    if expression == "terror":
        for sx in (-0.062 * hs, 0.062 * hs):
            tears.append(make_mesh("cyl", f"{name}_tear", (0.010, 0.010, 0.08), (sx, 0.162, 0.18), (0, 0, 0), m_tear, head_piv, 0.0))

    # Beard / Mustache
    if mustache_color:
        m_mu = toon_mat(f"{name}_must", mustache_color, 0.55)
        make_mesh("cube", f"{name}_mustache", (0.14 * hs, 0.035 * hs, 0.036 * hs), (0, 0.168 * hs, 0.158 * hs), (0, 0, 0), m_mu, head_piv, 0.008)
    if beard_color:
        m_bd = toon_mat(f"{name}_beard", beard_color, 0.55)
        make_mesh("cone", f"{name}_beard", (0.13 * hs, 0.10 * hs, 0.16 * hs), (0, 0.09 * hs, 0.08 * hs), (180, 0, 0), m_bd, head_piv, 0.010)

    # Hats
    if hat in ("cowboy", "straw", "mascot"):
        brim_r = 0.34 * hs if hat != "mascot" else 0.38 * hs
        make_mesh("cyl", f"{name}_hat_brim", (brim_r, brim_r * 1.05, 0.028 * hs), (0, 0, 0.34 * hs), (-4, 0, 0), m_hat, head_piv, 0.012)
        make_mesh("cyl", f"{name}_hat_crown", (0.165 * hs, 0.175 * hs, 0.16 * hs), (0, 0, 0.42 * hs), (-4, 0, 0), m_hat, head_piv, 0.012)
    elif hat == "bowler":
        make_mesh("cyl", f"{name}_bowler_b", (0.24, 0.24, 0.022), (0, 0, 0.34), (0, 0, 0), m_hat, head_piv, 0.011)
        make_mesh("sphere", f"{name}_bowler_c", (0.16, 0.16, 0.14), (0, 0, 0.38), (0, 0, 0), m_hat, head_piv, 0.011)
    elif hat == "kepi":
        make_mesh("cyl", f"{name}_kepi_c", (0.16, 0.17, 0.12), (0, -0.01, 0.36), (10, 0, 0), m_hat, head_piv, 0.010)
        make_mesh("cube", f"{name}_kepi_v", (0.22, 0.16, 0.02), (0, 0.14, 0.32), (12, 0, 0), m_black, head_piv, 0.008)
    elif hat == "shako":
        make_mesh("cyl", f"{name}_shako", (0.16, 0.16, 0.28), (0, 0, 0.46), (0, 0, 0), m_hat, head_piv, 0.012)
    elif hat == "tophat":
        make_mesh("cyl", f"{name}_top_b", (0.25, 0.25, 0.022), (0, 0, 0.34), (0, 0, 0), m_hat, head_piv, 0.011)
        make_mesh("cyl", f"{name}_top_c", (0.155, 0.155, 0.28), (0, 0, 0.48), (0, 0, 0), m_hat, head_piv, 0.011)

    # Arms (Shoulders -> Elbows -> Hands)
    m_sleeve = toon_mat(f"{name}_sleeve", duster if duster else shirt, 0.56)
    joints = {"root": root, "pelvis": pelvis, "torso": torso, "head": head_piv, "eyes": eyes, "mouth": mouth}
    for side, sx in (("L", -0.26), ("R", 0.26)):
        sh = bpy.data.objects.new(f"{name}_sh_{side}", None)
        bpy.context.scene.collection.objects.link(sh)
        sh.parent = torso
        sh.location = Vector((sx, 0.0, 0.44))
        make_mesh("cyl", f"{name}_uarm_{side}", (0.068, 0.068, 0.30), (0, 0, -0.15), (0, 0, 0), m_sleeve, sh, 0.012)

        el = bpy.data.objects.new(f"{name}_el_{side}", None)
        bpy.context.scene.collection.objects.link(el)
        el.parent = sh
        el.location = Vector((0.0, 0.0, -0.30))
        make_mesh("cyl", f"{name}_farm_{side}", (0.058, 0.058, 0.28), (0, 0, -0.14), (0, 0, 0), m_sleeve, el, 0.011)

        hand = bpy.data.objects.new(f"{name}_hand_{side}", None)
        bpy.context.scene.collection.objects.link(hand)
        hand.parent = el
        hand.location = Vector((0.0, 0.0, -0.29))
        h_mat = m_white if mascot_head else m_skin
        make_mesh("sphere", f"{name}_fist_{side}", (0.058, 0.058, 0.065), (0, 0, 0), (0, 0, 0), h_mat, hand, 0.009)

        joints[f"sh_{side}"] = sh
        joints[f"el_{side}"] = el
        joints[f"hand_{side}"] = hand

    # Legs (Hips -> Knees -> Boots)
    for side, sx in (("L", -0.11), ("R", 0.11)):
        hp = bpy.data.objects.new(f"{name}_hip_{side}", None)
        bpy.context.scene.collection.objects.link(hp)
        hp.parent = pelvis
        hp.location = Vector((sx, 0.0, -0.06))
        make_mesh("cyl", f"{name}_thigh_{side}", (0.082, 0.082, 0.42), (0, 0, -0.21), (0, 0, 0), m_pants, hp, 0.013)

        kn = bpy.data.objects.new(f"{name}_knee_{side}", None)
        bpy.context.scene.collection.objects.link(kn)
        kn.parent = hp
        kn.location = Vector((0.0, 0.0, -0.42))
        make_mesh("cyl", f"{name}_calf_{side}", (0.070, 0.070, 0.40), (0, 0, -0.20), (0, 0, 0), m_pants, kn, 0.012)
        make_mesh("cube", f"{name}_boot_{side}", (0.11, 0.22, 0.14), (0, 0.04, -0.42), (0, 0, 0), m_boot, kn, 0.011)
        joints[f"hip_{side}"] = hp
        joints[f"knee_{side}"] = kn

    set_expression(joints, expression)
    return joints


def set_expression(j: dict, expr: str, blink: bool = False):
    """Sets expressive eyebrows, mouth shape, and eye blinks on the 3D head."""
    eyes = j["eyes"]
    mouth = j["mouth"]
    # Blink lids
    for idx, (ew, ep, brow, lid) in enumerate(eyes):
        is_winking = (expr == "wink" and idx == 0)
        if blink or is_winking:
            lid.scale.z = 0.045
            lid.location.z = ew.location.z
        else:
            lid.scale.z = 0.008
            lid.location.z = ew.location.z + 0.032

        if expr in ("scowl", "squint", "angry"):
            brow.rotation_euler = Euler((0, math.radians(-18 if idx == 0 else 18), 0), "XYZ")
        elif expr == "terror":
            brow.rotation_euler = Euler((0, math.radians(18 if idx == 0 else -18), 0), "XYZ")
        else:
            brow.rotation_euler = Euler((0, 0, 0), "XYZ")

    if expr == "terror":
        mouth.scale.z = 0.055
    elif expr in ("laugh", "cheer", "wink"):
        mouth.scale.z = 0.042
        mouth.scale.x = 0.105
    elif expr in ("scowl", "squint"):
        mouth.scale.z = 0.016
        mouth.scale.x = 0.070
    else:
        mouth.scale.z = 0.020
        mouth.scale.x = 0.075


def pose_human(j: dict, pose: str, t: float = 0.0):
    """Applies dynamic, living human acting poses + breathing/recoil/walk/ride motion."""
    breath = 0.015 * math.sin(t * 2.6)
    j["torso"].location.z = 0.10 + breath
    j["pelvis"].rotation_euler = Euler((0, 0, 0), "XYZ")
    j["torso"].rotation_euler = Euler((0, 0, 0), "XYZ")
    j["head"].rotation_euler = Euler((0, 0, math.radians(3 * math.sin(t * 1.2))), "XYZ")

    # Reset limbs
    for s in ("L", "R"):
        j[f"sh_{s}"].rotation_euler = Euler((0, 0, 0), "XYZ")
        j[f"el_{s}"].rotation_euler = Euler((0, 0, 0), "XYZ")
        j[f"hip_{s}"].rotation_euler = Euler((0, 0, 0), "XYZ")
        j[f"knee_{s}"].rotation_euler = Euler((0, 0, 0), "XYZ")

    if pose == "ride_gun_up":
        bounce = 0.06 * abs(math.sin(t * 9.5))
        j["pelvis"].location.z = 0.92 + bounce
        j["hip_L"].rotation_euler = Euler((math.radians(32), math.radians(-18), 0), "XYZ")
        j["hip_R"].rotation_euler = Euler((math.radians(32), math.radians(18), 0), "XYZ")
        j["knee_L"].rotation_euler = Euler((math.radians(-42), 0, 0), "XYZ")
        j["knee_R"].rotation_euler = Euler((math.radians(-42), 0, 0), "XYZ")
        j["sh_R"].rotation_euler = Euler((math.radians(110 + 8 * math.sin(t * 9.5)), 0, 0), "XYZ")
        j["el_R"].rotation_euler = Euler((math.radians(35), 0, 0), "XYZ")
        j["sh_L"].rotation_euler = Euler((math.radians(45), 0, 0), "XYZ")

    elif pose == "terror_hands":
        tremble = 4.0 * math.sin(t * 24.0)
        j["sh_L"].rotation_euler = Euler((math.radians(78 + tremble), math.radians(-15), 0), "XYZ")
        j["el_L"].rotation_euler = Euler((math.radians(65), 0, 0), "XYZ")
        j["sh_R"].rotation_euler = Euler((math.radians(78 - tremble), math.radians(15), 0), "XYZ")
        j["el_R"].rotation_euler = Euler((math.radians(65), 0, 0), "XYZ")
        j["head"].rotation_euler = Euler((math.radians(5), 0, math.radians(tremble * 0.5)), "XYZ")

    elif pose == "point_curse":
        j["sh_R"].rotation_euler = Euler((math.radians(88 + 6 * math.sin(t * 5.0)), math.radians(10), 0), "XYZ")
        j["el_R"].rotation_euler = Euler((math.radians(12), 0, 0), "XYZ")
        j["torso"].rotation_euler = Euler((math.radians(8), 0, math.radians(-12)), "XYZ")
        j["head"].rotation_euler = Euler((math.radians(-5), 0, math.radians(14)), "XYZ")

    elif pose == "speech_fist":
        j["sh_R"].rotation_euler = Euler((math.radians(135 + 14 * math.sin(t * 6.0)), math.radians(10), 0), "XYZ")
        j["el_R"].rotation_euler = Euler((math.radians(22), 0, 0), "XYZ")
        j["sh_L"].rotation_euler = Euler((math.radians(65 + 10 * math.cos(t * 5.0)), math.radians(-15), 0), "XYZ")

    elif pose == "aim_two_hands":
        recoil = max(0.0, math.sin(t * 8.0)) * 12.0 if t > 0.4 else 0.0
        j["sh_R"].rotation_euler = Euler((math.radians(88 + recoil), math.radians(-14), 0), "XYZ")
        j["sh_L"].rotation_euler = Euler((math.radians(88 + recoil), math.radians(14), 0), "XYZ")
        j["el_R"].rotation_euler = Euler((math.radians(10), 0, 0), "XYZ")
        j["el_L"].rotation_euler = Euler((math.radians(10), 0, 0), "XYZ")
        j["torso"].rotation_euler = Euler((math.radians(-6), 0, 0), "XYZ")

    elif pose == "aim_shoot_right":
        kick = 18.0 * math.exp(-8.0 * (t % 0.6)) if t > 0.2 else 0.0
        j["sh_R"].rotation_euler = Euler((math.radians(92 + kick), 0, 0), "XYZ")
        j["el_R"].rotation_euler = Euler((math.radians(6), 0, 0), "XYZ")
        j["sh_L"].rotation_euler = Euler((math.radians(-18), math.radians(-14), 0), "XYZ")
        j["torso"].rotation_euler = Euler((0, 0, math.radians(-18)), "XYZ")
        j["head"].rotation_euler = Euler((0, 0, math.radians(18)), "XYZ")

    elif pose == "quick_draw_hover":
        j["sh_L"].rotation_euler = Euler((math.radians(18), math.radians(-18), 0), "XYZ")
        j["el_L"].rotation_euler = Euler((math.radians(38), 0, 0), "XYZ")
        j["sh_R"].rotation_euler = Euler((math.radians(18), math.radians(18), 0), "XYZ")
        j["el_R"].rotation_euler = Euler((math.radians(38), 0, 0), "XYZ")
        j["hip_L"].rotation_euler = Euler((0, math.radians(-8), 0), "XYZ")
        j["hip_R"].rotation_euler = Euler((0, math.radians(8), 0), "XYZ")

    elif pose == "dead_flat":
        j["pelvis"].location.z = 0.18
        j["pelvis"].rotation_euler = Euler((math.radians(90), 0, math.radians(15)), "XYZ")
        j["sh_L"].rotation_euler = Euler((math.radians(35), math.radians(-40), 0), "XYZ")
        j["sh_R"].rotation_euler = Euler((math.radians(20), math.radians(55), 0), "XYZ")

    elif pose == "laugh_point":
        j["torso"].rotation_euler = Euler((math.radians(-8 + 5 * math.sin(t * 10)), 0, 0), "XYZ")
        j["sh_R"].rotation_euler = Euler((math.radians(75), math.radians(-15), 0), "XYZ")
        j["sh_L"].rotation_euler = Euler((math.radians(35), math.radians(20), 0), "XYZ")

    elif pose == "handshake_right":
        j["sh_R"].rotation_euler = Euler((math.radians(62 + 6 * math.sin(t * 6.0)), math.radians(-8), 0), "XYZ")
        j["el_R"].rotation_euler = Euler((math.radians(22), 0, 0), "XYZ")

    elif pose == "walk_forward":
        sw = math.sin(t * 6.5)
        j["hip_L"].rotation_euler = Euler((math.radians(28 * sw), 0, 0), "XYZ")
        j["hip_R"].rotation_euler = Euler((math.radians(-28 * sw), 0, 0), "XYZ")
        j["sh_L"].rotation_euler = Euler((math.radians(-22 * sw), 0, 0), "XYZ")
        j["sh_R"].rotation_euler = Euler((math.radians(22 * sw), 0, 0), "XYZ")
        j["pelvis"].location.z = 0.92 + 0.04 * abs(sw)

    elif pose == "cheer_jump":
        hop = 0.14 * abs(math.sin(t * 7.0))
        j["pelvis"].location.z = 0.92 + hop
        j["sh_L"].rotation_euler = Euler((math.radians(155 + 12 * math.sin(t * 8.0)), math.radians(-18), 0), "XYZ")
        j["sh_R"].rotation_euler = Euler((math.radians(155 - 12 * math.sin(t * 8.0)), math.radians(18), 0), "XYZ")

    elif pose == "mascot_v_pose":
        j["sh_L"].rotation_euler = Euler((math.radians(135 + 6 * math.sin(t * 4.0)), math.radians(-28), 0), "XYZ")
        j["sh_R"].rotation_euler = Euler((math.radians(135 + 6 * math.sin(t * 4.0)), math.radians(28), 0), "XYZ")
        j["head"].rotation_euler = Euler((math.radians(-6), 0, math.radians(5 * math.sin(t * 2.5))), "XYZ")
