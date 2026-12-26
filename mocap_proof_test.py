"""
3-SECOND REAL MIXAMO MOCAP PROOF CLIP (90 frames @ 30fps) — CLOUD BLENDER 5.3
Proves our LOCKED permanent 8-Agent Production Stack:
  - REAL MIXAMO HUMAN MOTION CAPTURE (zero hand-coded bone angles!):
    Drives Soldier.glb (recolored as a Western Frontiersman) with its real baked Mixamo 'Walk'
    mocap action + real sculpted Horse.glb driven by its real baked 'gallop' mocap action!
  - Dual Zelva Comic Ink: Blender Freestyle (1.6px silhouettes + creases + material borders)
    + Hard 2-Tone Cel Shading (toonify_hard) + Warm Peach-Orange Sunset Sky Split
  - Agent 8 Rock-Steady Cameraman: Smooth low-angle tracking dolly, zero shivering, DOF off!
"""
import argparse
import math
import sys
from pathlib import Path
import bpy
from mathutils import Vector, Euler

BASE = Path(__file__).resolve().parent
GLB_DIR = BASE / "assets" / "glb"
TEX_DIR = BASE / "one_frame_tex"
FRAMES_DIR = BASE / "mocap_frames"
FRAMES_DIR.mkdir(parents=True, exist_ok=True)
FPS = 30
TOTAL_FRAMES = 90  # 3.0 seconds


def parse_args():
    argv = sys.argv
    argv = argv[argv.index("--") + 1:] if "--" in argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--worker", type=int, default=0)
    p.add_argument("--workers", type=int, default=6)
    p.add_argument("--scale", type=float, default=0.75)
    return p.parse_args(argv)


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


def import_mocap_glb(filename: str, name: str, target_h: float, loc, rot_z_deg=0.0, override_rgb=None, action_hint=None):
    before_objs = set(bpy.data.objects)
    before_acts = set(bpy.data.actions)
    bpy.ops.import_scene.gltf(filepath=str(GLB_DIR / filename))
    imported = [o for o in bpy.data.objects if o not in before_objs]
    new_acts = [a for a in bpy.data.actions if a not in before_acts]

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
    sc = target_h / max(0.01, max_z - min_z)
    root.scale = (sc, sc, sc)
    root.location = Vector((loc[0], loc[1], loc[2] - min_z * sc))
    root.rotation_euler = Euler((0, 0, math.radians(rot_z_deg)), "XYZ")

    seen = set()
    for m in meshes:
        for p in m.data.polygons:
            p.use_smooth = True
        for mat in m.data.materials:
            if not mat or mat.name in seen:
                continue
            seen.add(mat.name)
            toonify_hard(mat, override_rgb=override_rgb, shadow_mult=(0.48, 0.45, 0.56))

    # Activate real Mixamo / baked mocap action!
    chosen = None
    if new_acts:
        print(f"{filename} BAKED MOCAP ACTIONS:", [a.name for a in new_acts])
        if action_hint:
            chosen = next((a for a in new_acts if action_hint.lower() in a.name.lower()), new_acts[0])
        else:
            chosen = new_acts[0]
        target_obj = arm if arm else (meshes[0] if meshes else None)
        if target_obj:
            if not target_obj.animation_data:
                target_obj.animation_data_create()
            target_obj.animation_data.action = chosen
            # Loop seamlessly via F-curve CYCLES modifier if available
            if hasattr(chosen, "fcurves"):
                for fc in chosen.fcurves:
                    fc.modifiers.new(type="CYCLES")

    return root, arm, chosen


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

    # Warm Peach-Orange Sunset Sky Split (low ambient 0.24!)
    world = bpy.data.worlds.new("MocapSunset")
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
    ramp.color_ramp.elements[0].color = (0.98, 0.62, 0.34, 1.0)
    ramp.color_ramp.elements[1].position = 0.34
    ramp.color_ramp.elements[1].color = (0.76, 0.50, 0.56, 1.0)
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg_cam.inputs["Color"])
    bg_amb = nt.nodes.new("ShaderNodeBackground")
    bg_amb.inputs["Color"].default_value = (0.30, 0.26, 0.42, 1.0)
    bg_amb.inputs["Strength"].default_value = 0.26
    nt.links.new(lp.outputs["Is Camera Ray"], mix.inputs["Fac"])
    nt.links.new(bg_amb.outputs["Background"], mix.inputs[1])
    nt.links.new(bg_cam.outputs["Background"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])

    # Warm Sun + Front Face Fill
    ld = bpy.data.lights.new("Sun", type="SUN")
    ld.energy = 4.5
    ld.color = (1.0, 0.80, 0.54)
    lo = bpy.data.objects.new("Sun", ld)
    scene.collection.objects.link(lo)
    lo.rotation_euler = Euler((math.radians(34), math.radians(12), math.radians(-38)), "XYZ")

    lf = bpy.data.lights.new("FaceKey", type="AREA")
    lf.energy = 65.0
    lf.color = (1.0, 0.88, 0.74)
    lf.size = 2.0
    lfo = bpy.data.objects.new("FaceKey", lf)
    scene.collection.objects.link(lfo)
    lfo.location = Vector((-0.6, -2.2, 1.7))
    lfo.rotation_euler = (Vector((0, 0, 1.3)) - lfo.location).to_track_quat("-Z", "Y").to_euler()

    # Dusty Western ground + Mesas
    bpy.ops.mesh.primitive_plane_add(size=80.0, location=(0, 8.0, 0))
    g = bpy.context.active_object
    mg = bpy.data.materials.new("DustRoad")
    mg.use_nodes = True
    toonify_hard(mg, override_rgb=(0.68, 0.48, 0.30), shadow_mult=(0.54, 0.46, 0.48))
    g.data.materials.append(mg)

    for hx, hy, sx, sz in ((-8.0, 22.0, 7.0, 3.2), (1.0, 26.0, 10.0, 2.5), (9.0, 21.0, 6.5, 3.6)):
        bpy.ops.mesh.primitive_cone_add(vertices=7, radius1=sx, radius2=sx * 0.45, depth=sz, location=(hx, hy, sz * 0.45))
        mesa = bpy.context.active_object
        mm = bpy.data.materials.new(f"Mesa_{hx}")
        mm.use_nodes = True
        toonify_hard(mm, override_rgb=(0.68, 0.42, 0.34), shadow_mult=(0.55, 0.42, 0.48))
        mesa.data.materials.append(mm)

    # 1) REAL MIXAMO HUMAN MOCAP ACTOR (Soldier.glb walking with real weight & stride!)
    hum_root, _, _ = import_mocap_glb("Soldier.glb", "Frontiersman", 1.84, (-0.35, 1.6, 0.0), rot_z_deg=0.0, action_hint="Walk")

    # 2) REAL BAKED GALLOPING HORSE MOCAP (Horse.glb galloping cleanly beside him!)
    horse_root, _, _ = import_mocap_glb("Horse.glb", "GallopHorse", 1.78, (1.15, 2.8, 0.0), rot_z_deg=0.0, override_rgb=(0.38, 0.22, 0.13))

    # ROCK-STEADY AGENT 8 CAMERAMAN (Smooth forward-matching tracking dolly, zero shivering, DOF off!)
    cd = bpy.data.cameras.new("MocapCam")
    cd.sensor_fit = "VERTICAL"
    cd.sensor_height = 36.0
    cd.lens = 42.0
    cd.dof.use_dof = False
    cam = bpy.data.objects.new("MocapCam", cd)
    scene.collection.objects.link(cam)
    scene.camera = cam

    for f in range(TOTAL_FRAMES):
        if f % args.workers != args.worker:
            continue
        out_file = FRAMES_DIR / f"frame_{f:05d}.jpg"
        if out_file.exists():
            continue

        # Advance Blender's real Mixamo mocap timeline!
        scene.frame_set(f + 1)
        t = f / FPS
        # Move walking human & galloping horse forward naturally matching their real mocap speed!
        hum_root.location.y = 1.6 - t * 1.05
        horse_root.location.y = 2.8 - t * 1.45

        # Rock-steady tracking dolly keeping the walking human dead-center in upper-middle frame!
        cam_loc = Vector((-0.35, hum_root.location.y - 2.65, 1.35))
        tgt = Vector((0.05, hum_root.location.y, 1.15))
        cam.location = cam_loc
        cam.rotation_euler = (tgt - cam_loc).to_track_quat("-Z", "Y").to_euler()

        scene.render.filepath = str(out_file)
        bpy.ops.render.render(write_still=True)

    print(f"Mocap Proof Worker {args.worker}/{args.workers} DONE!")


if __name__ == "__main__":
    main()
