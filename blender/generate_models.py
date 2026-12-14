r"""
Blender 5.3 High-Craft Stylized Roblox Character & Capybara Generator
Generates:
  1. public/assets/models/revva.glb    (Rigged Roblox-cozy avatar + 11 clean skeletal animations)
  2. public/assets/models/capybara.glb (Rigged plush stylized Capybara + 4 clean skeletal animations)
  3. blender/revva.blend & blender/capybara.blend
  4. blender/preview_revva_idle.png, preview_revva_peace.png, preview_capybara.png

Run via:
  "I:\Blender 5.3\blender.exe" --background --python "I:\for_revva\blender\generate_models.py"
"""

import bpy
import bmesh
import math
import os
from mathutils import Vector, Euler

OUT_DIR = r"I:\for_revva\public\assets\models"
BLEND_DIR = r"I:\for_revva\blender"
os.makedirs(OUT_DIR, exist_ok=True)
os.makedirs(BLEND_DIR, exist_ok=True)


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def hex_to_rgba(h, alpha=1.0):
    h = h.lstrip('#')
    r = int(h[0:2], 16) / 255.0
    g = int(h[2:4], 16) / 255.0
    b = int(h[4:6], 16) / 255.0

    def lin(c):
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4

    return (lin(r), lin(g), lin(b), alpha)


def make_mat(name, color_hex, roughness=0.78, metallic=0.02, specular=0.35):
    mat = bpy.data.materials.new(name=name)
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = hex_to_rgba(color_hex)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = specular
    return mat


def add_rounded_box(name, size, loc=(0, 0, 0), bevel_width=0.05, segments=4, mat=None, rot=(0, 0, 0)):
    """Exact-dimension smooth beveled Roblox pillow-box (zero subsurf shrinkage!)."""
    mesh = bpy.data.meshes.new(name + "_Mesh")
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)

    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=Vector(size), verts=bm.verts)
    if bevel_width > 0:
        bmesh.ops.bevel(
            bm,
            geom=list(bm.edges),
            offset=bevel_width,
            segments=segments,
            profile=0.55,
            affect='EDGES',
            clamp_overlap=True,
        )
    bm.to_mesh(mesh)
    bm.free()

    obj.location = Vector(loc)
    obj.rotation_euler = Euler(rot, 'XYZ')
    for p in obj.data.polygons:
        p.use_smooth = True
    if mat:
        obj.data.materials.append(mat)
    return obj


def create_ribbon_profile(name, width=1.6, thickness=0.55):
    """Flat oval ribbon cross-section for silky, glossy anime/Roblox wavy hair sheets."""
    c = bpy.data.curves.new(name + "_Prof", type='CURVE')
    c.dimensions = '2D'
    sp = c.splines.new('NURBS')
    pts = [
        (width, 0),
        (width * 0.72, thickness * 0.72),
        (0, thickness),
        (-width * 0.72, thickness * 0.72),
        (-width, 0),
        (-width * 0.72, -thickness * 0.72),
        (0, -thickness),
        (width * 0.72, -thickness * 0.72),
    ]
    sp.points.add(len(pts) - 1)
    for i, (px, py) in enumerate(pts):
        sp.points[i].co = (px, py, 0.0, 1.0)
    sp.use_cyclic_u = True
    obj = bpy.data.objects.new(name, c)
    bpy.context.collection.objects.link(obj)
    return obj


def add_hair_ribbon(name, points, radii, mat, profile_obj=None, tilt_deg=0.0, bevel_depth=1.0, smooth_res=6):
    curve_data = bpy.data.curves.new(name + "_Curve", type='CURVE')
    curve_data.dimensions = '3D'
    curve_data.resolution_u = smooth_res
    if profile_obj is not None:
        curve_data.bevel_mode = 'OBJECT'
        curve_data.bevel_object = profile_obj
        curve_data.use_fill_caps = True
    else:
        curve_data.bevel_depth = bevel_depth
        curve_data.bevel_resolution = 4
        curve_data.use_fill_caps = True

    spline = curve_data.splines.new('NURBS')
    spline.points.add(len(points) - 1)
    for i, (pt, rad) in enumerate(zip(points, radii)):
        spline.points[i].co = (pt[0], pt[1], pt[2], 1.0)
        spline.points[i].radius = rad
        spline.points[i].tilt = math.radians(tilt_deg)
    spline.use_endpoint_u = True
    spline.order_u = min(4, len(points))

    curve_obj = bpy.data.objects.new(name, curve_data)
    bpy.context.collection.objects.link(curve_obj)

    bpy.context.view_layer.objects.active = curve_obj
    curve_obj.select_set(True)
    bpy.ops.object.convert(target='MESH')
    mesh_obj = bpy.context.active_object
    mesh_obj.select_set(False)

    for p in mesh_obj.data.polygons:
        p.use_smooth = True
    mesh_obj.data.materials.append(mat)
    return mesh_obj


def add_cylinder(name, radius_bottom, radius_top, depth, loc=(0, 0, 0), rot=(0, 0, 0), segs=18, mat=None):
    bpy.ops.mesh.primitive_cone_add(
        vertices=segs,
        radius1=radius_bottom,
        radius2=radius_top,
        depth=depth,
        location=loc,
        rotation=rot,
    )
    obj = bpy.context.active_object
    obj.name = name
    for p in obj.data.polygons:
        p.use_smooth = True
    if mat:
        obj.data.materials.append(mat)
    obj.select_set(False)
    return obj


def add_sphere(name, radius, loc=(0, 0, 0), scale=(1, 1, 1), segs=18, rings=14, mat=None):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=segs, ring_count=rings, radius=radius, location=loc)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = Vector(scale)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    for p in obj.data.polygons:
        p.use_smooth = True
    if mat:
        obj.data.materials.append(mat)
    obj.select_set(False)
    return obj


def bind_rigid_to_bone(obj, arm_obj, bone_name):
    vg = obj.vertex_groups.new(name=bone_name)
    vg.add([v.index for v in obj.data.vertices], 1.0, 'REPLACE')
    mod = obj.modifiers.new("Armature", 'ARMATURE')
    mod.object = arm_obj
    obj.parent = arm_obj


def set_pose_rot(arm_obj, bone_name, deg_xyz, frame):
    pb = arm_obj.pose.bones[bone_name]
    pb.rotation_mode = 'XYZ'
    pb.rotation_euler = Euler(
        (math.radians(deg_xyz[0]), math.radians(deg_xyz[1]), math.radians(deg_xyz[2])),
        'XYZ',
    )
    pb.keyframe_insert(data_path="rotation_euler", frame=frame)


def set_pose_loc(arm_obj, bone_name, xyz, frame):
    pb = arm_obj.pose.bones[bone_name]
    pb.location = Vector(xyz)
    pb.keyframe_insert(data_path="location", frame=frame)


def reset_all_pose_bones(arm_obj):
    for pb in arm_obj.pose.bones:
        pb.rotation_mode = 'XYZ'
        pb.rotation_euler = Euler((0, 0, 0), 'XYZ')
        pb.location = Vector((0, 0, 0))
        pb.scale = Vector((1, 1, 1))


def push_action_to_nla(arm_obj, action_name, frame_end):
    act = arm_obj.animation_data.action
    act.name = action_name
    track = arm_obj.animation_data.nla_tracks.new()
    track.name = action_name
    strip = track.strips.new(action_name, start=1, action=act)
    strip.action_frame_end = frame_end
    # Mute each track by default so tracks never blend simultaneously on frame 1!
    # (glTF exporter with export_animation_mode='ACTIONS' exports EVERY action cleanly!)
    track.mute = True
    arm_obj.animation_data.action = None


def render_preview(filepath, arm_obj, action_name, frame_num, cam_loc, look_at):
    scene = bpy.context.scene
    scene.render.engine = 'BLENDER_EEVEE'
    scene.render.resolution_x = 512
    scene.render.resolution_y = 512
    scene.render.filepath = filepath

    # Activate only the requested action at frame_num
    arm_obj.animation_data.action = bpy.data.actions.get(action_name)
    scene.frame_set(frame_num)

    world = bpy.data.worlds.new("PreviewWorld")
    scene.world = world
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = hex_to_rgba("#eee7fa")
        bg.inputs["Strength"].default_value = 0.9

    light_data = bpy.data.lights.new("Sun", type='SUN')
    light_data.energy = 2.8
    light_obj = bpy.data.objects.new("Sun", light_data)
    bpy.context.collection.objects.link(light_obj)
    light_obj.rotation_euler = Euler((math.radians(48), math.radians(-18), math.radians(24)), 'XYZ')

    cam_data = bpy.data.cameras.new("PreviewCam")
    cam_data.lens = 50
    cam_obj = bpy.data.objects.new("PreviewCam", cam_data)
    bpy.context.collection.objects.link(cam_obj)
    cam_obj.location = Vector(cam_loc)
    direction = Vector(look_at) - cam_obj.location
    cam_obj.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()
    scene.camera = cam_obj

    bpy.ops.render.render(write_still=True)

    # Cleanup preview camera/light & reset pose
    bpy.data.objects.remove(cam_obj, do_unlink=True)
    bpy.data.objects.remove(light_obj, do_unlink=True)
    arm_obj.animation_data.action = None
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode='POSE')
    reset_all_pose_bones(arm_obj)
    bpy.ops.object.mode_set(mode='OBJECT')


# =========================================================================
#  1. BUILD REVVA — HIGH-CRAFT BLENDER ROBLOX AVATAR + 11 CLEAN ANIMATIONS
# =========================================================================
def build_revva():
    clear_scene()
    bpy.context.scene.render.fps = 30

    # --- Materials matching I:\for_revva\assets reference sheets ---
    mat_skin = make_mat("Revva_Skin", "#fde0cc", roughness=0.72)
    mat_face = make_mat("Revva_Face", "#fde0cc", roughness=0.68)  # Dynamic expression UV texture in Three.js!
    mat_hair = make_mat("Revva_Hair", "#241b21", roughness=0.48, specular=0.52)
    mat_glasses = make_mat("Revva_Glasses", "#18151a", roughness=0.22, metallic=0.28)
    mat_tee = make_mat("Revva_WhiteTee", "#fffdf9", roughness=0.84)
    mat_shirt = make_mat("Revva_CreamShirt", "#f5e9d6", roughness=0.82)
    mat_shirt_pattern = make_mat("Revva_ShirtPattern", "#5c4c45", roughness=0.86)
    mat_jeans = make_mat("Revva_Jeans", "#87a4cc", roughness=0.88)
    mat_jeans_cuff = make_mat("Revva_JeansCuff", "#7290bb", roughness=0.88)
    mat_shoe_white = make_mat("Revva_ShoeWhite", "#fffaf6", roughness=0.64)
    mat_shoe_pink = make_mat("Revva_ShoePink", "#f3b5c8", roughness=0.72)
    mat_watch = make_mat("Revva_SilverWatch", "#d4dae3", roughness=0.2, metallic=0.84)
    mat_bracelet = make_mat("Revva_Bracelet", "#3d3742", roughness=0.4, metallic=0.28)

    # --- ARMATURE (facing -Y in Blender => +Z in Three.js) ---
    arm_data = bpy.data.armatures.new("RevvaArmature")
    arm_obj = bpy.data.objects.new("RevvaRig", arm_data)
    bpy.context.collection.objects.link(arm_obj)
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode='EDIT')

    eb = arm_data.edit_bones

    def add_bone(name, head, tail, parent=None):
        b = eb.new(name)
        b.head = Vector(head)
        b.tail = Vector(tail)
        if parent:
            b.parent = eb[parent]
        return b

    # Proportions matching turnaround sheets (total height ~2.38m)
    add_bone("Hips",      (0, 0, 0.94),   (0, 0, 1.08))
    add_bone("Chest",     (0, 0, 1.08),   (0, 0, 1.66), "Hips")
    add_bone("Neck",      (0, 0, 1.66),   (0, 0, 1.77), "Chest")
    add_bone("Head",      (0, 0, 1.77),   (0, 0, 2.38), "Neck")
    add_bone("HairBack",  (0, 0.25, 2.02), (0, 0.28, 1.08), "Head")

    # Facing -Y: Right arm is -X, Left arm is +X!
    add_bone("UpperArmR", (-0.50, 0, 1.56), (-0.50, 0, 1.22), "Chest")
    add_bone("LowerArmR", (-0.50, 0, 1.22), (-0.50, 0, 0.86), "UpperArmR")
    add_bone("HandR",     (-0.50, 0, 0.86), (-0.50, 0, 0.70), "LowerArmR")

    add_bone("UpperArmL", (0.50, 0, 1.56),  (0.50, 0, 1.22), "Chest")
    add_bone("LowerArmL", (0.50, 0, 1.22),  (0.50, 0, 0.86), "UpperArmL")
    add_bone("HandL",     (0.50, 0, 0.86),  (0.50, 0, 0.70), "LowerArmL")

    add_bone("UpperLegR", (-0.21, 0, 0.94), (-0.21, 0, 0.50), "Hips")
    add_bone("LowerLegR", (-0.21, 0, 0.50), (-0.21, 0, 0.08), "UpperLegR")
    add_bone("UpperLegL", (0.21, 0, 0.94),  (0.21, 0, 0.50), "Hips")
    add_bone("LowerLegL", (0.21, 0, 0.50),  (0.21, 0, 0.08), "UpperLegL")

    bpy.ops.object.mode_set(mode='OBJECT')

    # --- 1. TORSO: White inner tee + Open Cream Button-Up Overshirt ---
    tee = add_rounded_box("Torso_Tee", (0.66, 0.37, 0.76), (0, 0, 1.32), 0.055, 3, mat_tee)
    bind_rigid_to_bone(tee, arm_obj, "Chest")

    shirt_back = add_rounded_box("Shirt_Back", (0.76, 0.21, 0.80), (0, 0.11, 1.31), 0.045, 3, mat_shirt)
    shirt_flap_r = add_rounded_box("Shirt_FlapR", (0.25, 0.40, 0.81), (-0.265, 0.0, 1.31), 0.042, 3, mat_shirt)
    shirt_flap_l = add_rounded_box("Shirt_FlapL", (0.25, 0.40, 0.81), (0.265, 0.0, 1.31), 0.042, 3, mat_shirt)
    collar_r = add_rounded_box("Collar_R", (0.16, 0.16, 0.07), (-0.18, -0.15, 1.69), 0.02, 2, mat_shirt, (0.25, 0.18, 0.28))
    collar_l = add_rounded_box("Collar_L", (0.16, 0.16, 0.07), (0.18, -0.15, 1.69), 0.02, 2, mat_shirt, (0.25, -0.18, -0.28))
    for part in (shirt_back, shirt_flap_r, shirt_flap_l, collar_r, collar_l):
        bind_rigid_to_bone(part, arm_obj, "Chest")

    # Cute embroidered dark doodle motif on right chest flap (like Sheet 1 & 2!)
    emblem = add_hair_ribbon(
        "Shirt_Motif",
        [(-0.22, -0.205, 1.50), (-0.28, -0.208, 1.43), (-0.21, -0.208, 1.37), (-0.27, -0.205, 1.31)],
        [0.011, 0.012, 0.011, 0.010],
        mat_shirt_pattern,
        bevel_depth=1.0,
    )
    bind_rigid_to_bone(emblem, arm_obj, "Chest")

    # Jeans Waistband
    waist = add_rounded_box("Jeans_Waist", (0.76, 0.41, 0.22), (0, 0, 0.93), 0.045, 3, mat_jeans)
    bind_rigid_to_bone(waist, arm_obj, "Hips")

    # --- 2. NECK & SEAMLESS UV-MAPPED SMOOTH ROBLOX HEAD ---
    neck = add_cylinder("Neck", 0.13, 0.12, 0.19, (0, 0, 1.74), segs=18, mat=mat_skin)
    bind_rigid_to_bone(neck, arm_obj, "Neck")

    head_mesh = add_rounded_box("Revva_Head", (0.72, 0.64, 0.64), (0, 0, 2.08), 0.15, 5, mat_skin)
    head_mesh.data.materials.append(mat_face)  # slot 1 = Revva_Face

    # Assign Revva_Face material ONLY to front-facing (-Y) face polygons with crisp planar 0..1 UVs!
    uv_layer = head_mesh.data.uv_layers.new(name="UVMap")
    for poly in head_mesh.data.polygons:
        if poly.normal.y < -0.55 and abs(poly.center.x) < 0.30 and abs(poly.center.z) < 0.28:
            poly.material_index = 1
        for loop_idx in poly.loop_indices:
            v = head_mesh.data.vertices[head_mesh.data.loops[loop_idx].vertex_index].co
            # Map x in [-0.30, +0.30] -> u in [0, 1], z in [-0.28, +0.28] -> v in [0, 1]
            # Looking at front (-Y): viewer's left is -X (u=0), viewer's right is +X (u=1)
            u = (v.x + 0.30) / 0.60
            vv = (v.z + 0.28) / 0.56
            uv_layer.data[loop_idx].uv = (max(0.0, min(1.0, u)), max(0.0, min(1.0, vv)))
    bind_rigid_to_bone(head_mesh, arm_obj, "Head")

    # Cute subtle ears
    ear_r = add_sphere("Ear_R", 0.072, (-0.36, 0.0, 2.06), (0.55, 0.85, 1.1), mat=mat_skin)
    ear_l = add_sphere("Ear_L", 0.072, (0.36, 0.0, 2.06), (0.55, 0.85, 1.1), mat=mat_skin)
    bind_rigid_to_bone(ear_r, arm_obj, "Head")
    bind_rigid_to_bone(ear_l, arm_obj, "Head")

    # --- 3. SLEEK 3D BLACK GLASSES (Matching Reference Sheets!) ---
    def build_glasses_rim(side_sign, suf):
        cx = side_sign * 0.145
        pts = [
            (cx - 0.10, -0.335, 2.13),
            (cx,        -0.342, 2.14),
            (cx + 0.10, -0.335, 2.13),
            (cx + 0.105,-0.332, 2.03),
            (cx,        -0.338, 2.00),
            (cx - 0.105,-0.332, 2.03),
            (cx - 0.10, -0.335, 2.13),
        ]
        rim = add_hair_ribbon(f"Glasses_Rim_{suf}", pts, [0.0145] * len(pts), mat_glasses, bevel_depth=1.0)
        bind_rigid_to_bone(rim, arm_obj, "Head")

        tx = side_sign * 0.252
        arm_pts = [(tx, -0.33, 2.12), (side_sign * 0.365, -0.16, 2.11), (side_sign * 0.365, 0.04, 2.08)]
        temple = add_hair_ribbon(f"Glasses_Arm_{suf}", arm_pts, [0.011, 0.010, 0.010], mat_glasses, bevel_depth=1.0)
        bind_rigid_to_bone(temple, arm_obj, "Head")

    build_glasses_rim(-1, "R")
    build_glasses_rim(1, "L")
    bridge = add_hair_ribbon(
        "Glasses_Bridge",
        [(-0.045, -0.34, 2.11), (0.0, -0.345, 2.115), (0.045, -0.34, 2.11)],
        [0.012, 0.013, 0.012],
        mat_glasses,
        bevel_depth=1.0,
    )
    bind_rigid_to_bone(bridge, arm_obj, "Head")

    # --- 4. LUSH SILKY LONG WAVY DARK HAIR (Full Crown + Curtain Bangs + Wavy Back!) ---
    ribbon_prof = create_ribbon_profile("HairRibbonProfile", width=1.65, thickness=0.62)

    head_hair_parts = []
    # Smooth domed hair crown safely above/behind forehead + sleek layered curtain bangs!
    hair_cap_top = add_sphere("Hair_CapTop", 0.39, (0, 0.06, 2.30), (1.09, 0.94, 0.56), segs=22, rings=12, mat=mat_hair)
    hair_cap_back = add_rounded_box("Hair_CapBack", (0.80, 0.36, 0.66), (0, 0.22, 2.02), 0.14, 4, mat_hair)
    head_hair_parts.extend([hair_cap_top, hair_cap_back])

    # Front center-parted curtain bangs & wavy shoulder cascades (layered for full, seamless temple coverage!)
    front_ribbons = [
        ("Hair_CrownSweep_R", [(-0.02, -0.06, 2.49), (-0.18, -0.18, 2.43), (-0.34, -0.22, 2.28), (-0.43, -0.16, 2.04), (-0.45, -0.08, 1.72)], [0.085, 0.115, 0.118, 0.105, 0.065], 12),
        ("Hair_CrownSweep_L", [(0.02, -0.06, 2.49),  (0.18, -0.18, 2.43),  (0.34, -0.22, 2.28),  (0.43, -0.16, 2.04),  (0.45, -0.08, 1.72)],  [0.085, 0.115, 0.118, 0.105, 0.065], -12),
        ("Hair_Bang_R1", [(-0.02, -0.16, 2.46), (-0.21, -0.29, 2.34), (-0.36, -0.27, 2.12), (-0.42, -0.20, 1.84), (-0.36, -0.22, 1.54), (-0.40, -0.18, 1.32)], [0.072, 0.095, 0.10, 0.092, 0.074, 0.028], 24),
        ("Hair_Bang_R2", [(-0.09, -0.02, 2.46), (-0.32, -0.13, 2.30), (-0.45, -0.06, 2.00), (-0.48, -0.02, 1.68), (-0.42, -0.10, 1.38), (-0.45, -0.06, 1.16)], [0.082, 0.108, 0.11, 0.098, 0.08, 0.032], 14),
        ("Hair_Side_R",  [(-0.15, 0.10, 2.42), (-0.40, 0.02, 2.20), (-0.48, 0.08, 1.86), (-0.44, 0.04, 1.50), (-0.48, 0.10, 1.18)], [0.085, 0.108, 0.108, 0.09, 0.034], 5),

        ("Hair_Bang_L1", [(0.02, -0.16, 2.46), (0.21, -0.29, 2.34), (0.36, -0.27, 2.12), (0.42, -0.20, 1.84), (0.36, -0.22, 1.54), (0.40, -0.18, 1.32)], [0.072, 0.095, 0.10, 0.092, 0.074, 0.028], -24),
        ("Hair_Bang_L2", [(0.09, -0.02, 2.46), (0.32, -0.13, 2.30), (0.45, -0.06, 2.00), (0.48, -0.02, 1.68), (0.42, -0.10, 1.38), (0.45, -0.06, 1.16)], [0.082, 0.108, 0.11, 0.098, 0.08, 0.032], -14),
        ("Hair_Side_L",  [(0.15, 0.10, 2.42), (0.40, 0.02, 2.20), (0.48, 0.08, 1.86), (0.44, 0.04, 1.50), (0.48, 0.10, 1.18)], [0.085, 0.108, 0.108, 0.09, 0.034], -5),
    ]
    for sname, pts, rads, tilt in front_ribbons:
        head_hair_parts.append(add_hair_ribbon(sname, pts, rads, mat_hair, profile_obj=ribbon_prof, tilt_deg=tilt))

    # Join all head-bound hair into 1 clean mesh (super fast & compact GLB!)
    bpy.ops.object.select_all(action='DESELECT')
    for hp in head_hair_parts:
        hp.select_set(True)
    bpy.context.view_layer.objects.active = head_hair_parts[0]
    bpy.ops.object.join()
    hair_front_merged = bpy.context.active_object
    hair_front_merged.name = "Revva_HairFront"
    hair_front_merged.select_set(False)
    bind_rigid_to_bone(hair_front_merged, arm_obj, "Head")

    # Flowing layered wavy back hair bound to HairBack bone -> joined into 1 clean mesh!
    back_hair_parts = []
    back_xs = [-0.36, -0.21, -0.07, 0.07, 0.21, 0.36]
    for idx, bx in enumerate(back_xs):
        w = 1 if idx % 2 == 0 else -1
        drop_z = 0.94 if abs(bx) < 0.25 else 1.06
        pts = [
            (bx * 0.65, 0.20, 2.38),
            (bx * 0.96, 0.34, 2.10),
            (bx * 1.06 + w * 0.035, 0.38, 1.72),
            (bx * 1.02 - w * 0.04, 0.33, 1.38),
            (bx * 1.10 + w * 0.035, 0.37, drop_z),
        ]
        rads = [0.088, 0.118, 0.122, 0.104, 0.036]
        back_hair_parts.append(add_hair_ribbon(f"Hair_Back_{idx}", pts, rads, mat_hair, profile_obj=ribbon_prof))

    bpy.ops.object.select_all(action='DESELECT')
    for bp in back_hair_parts:
        bp.select_set(True)
    bpy.context.view_layer.objects.active = back_hair_parts[0]
    bpy.ops.object.join()
    hair_back_merged = bpy.context.active_object
    hair_back_merged.name = "Revva_HairBack"
    hair_back_merged.select_set(False)
    bind_rigid_to_bone(hair_back_merged, arm_obj, "HairBack")

    # Remove helper profile object before export
    bpy.data.objects.remove(ribbon_prof, do_unlink=True)

    # --- 5. ARMS (Short Cream Sleeves + Smooth Blocky Arms + Silver Watch & Beaded Bracelet!) ---
    def build_arm(side_sign, suf):
        x = side_sign * 0.50
        sleeve = add_rounded_box(f"Sleeve_{suf}", (0.31, 0.33, 0.36), (x, 0, 1.46), 0.05, 3, mat_shirt)
        upper_skin = add_rounded_box(f"UpperSkin_{suf}", (0.24, 0.24, 0.18), (x, 0, 1.24), 0.04, 3, mat_skin)
        bind_rigid_to_bone(sleeve, arm_obj, f"UpperArm{suf}")
        bind_rigid_to_bone(upper_skin, arm_obj, f"UpperArm{suf}")

        forearm = add_rounded_box(f"Forearm_{suf}", (0.24, 0.24, 0.38), (x, 0, 1.02), 0.045, 3, mat_skin)
        bind_rigid_to_bone(forearm, arm_obj, f"LowerArm{suf}")

        if suf == "L":
            # Sleek silver wristwatch on Left wrist (+X)
            watch_band = add_rounded_box("Watch_Band", (0.258, 0.258, 0.058), (x, 0, 0.89), 0.015, 2, mat_watch)
            watch_dial = add_cylinder("Watch_Dial", 0.048, 0.048, 0.025, (x + 0.132, 0, 0.89), (0, math.radians(90), 0), segs=12, mat=mat_watch)
            bind_rigid_to_bone(watch_band, arm_obj, "LowerArmL")
            bind_rigid_to_bone(watch_dial, arm_obj, "LowerArmL")
        else:
            # Cute dark beaded bracelet on Right wrist (-X)
            for bi in range(10):
                ang = (bi / 10) * math.pi * 2
                bead = add_sphere(f"Bracelet_{bi}", 0.022, (x + math.cos(ang) * 0.128, math.sin(ang) * 0.128, 0.89), mat=mat_bracelet, segs=8, rings=6)
                bind_rigid_to_bone(bead, arm_obj, "LowerArmR")

        hand = add_rounded_box(f"Hand_{suf}", (0.22, 0.20, 0.16), (x, 0, 0.78), 0.045, 3, mat_skin)
        bind_rigid_to_bone(hand, arm_obj, f"Hand{suf}")

        # Toggleable cute Peace Sign V-fingers on Right Hand (visible during Pose_Peace in Three.js!)
        if suf == "R":
            f1 = add_rounded_box("Peace_Finger1", (0.062, 0.062, 0.18), (x - 0.044, -0.02, 0.65), 0.022, 2, mat_skin, (0, math.radians(-16), 0))
            f2 = add_rounded_box("Peace_Finger2", (0.062, 0.062, 0.18), (x + 0.044, -0.02, 0.65), 0.022, 2, mat_skin, (0, math.radians(16), 0))
            bind_rigid_to_bone(f1, arm_obj, "HandR")
            bind_rigid_to_bone(f2, arm_obj, "HandR")

    build_arm(-1, "R")
    build_arm(1, "L")

    # --- 6. WIDE-LEG FADED DENIM JEANS (with cuffs!) & CHUNKY WHITE-PINK SNEAKERS ---
    def build_leg(side_sign, suf):
        x = side_sign * 0.205
        thigh = add_rounded_box(f"Jeans_Upper_{suf}", (0.36, 0.38, 0.44), (x, 0, 0.70), 0.05, 3, mat_jeans)
        bind_rigid_to_bone(thigh, arm_obj, f"UpperLeg{suf}")

        calf = add_rounded_box(f"Jeans_Lower_{suf}", (0.39, 0.41, 0.34), (x, 0, 0.36), 0.045, 3, mat_jeans)
        cuff = add_rounded_box(f"Jeans_Cuff_{suf}", (0.405, 0.425, 0.095), (x, 0, 0.21), 0.025, 2, mat_jeans_cuff)
        shoe_upper = add_rounded_box(f"Shoe_Upper_{suf}", (0.34, 0.46, 0.14), (x, -0.04, 0.105), 0.045, 3, mat_shoe_white)
        shoe_sole = add_rounded_box(f"Shoe_Sole_{suf}", (0.36, 0.48, 0.06), (x, -0.04, 0.032), 0.02, 2, mat_shoe_pink)

        for part in (calf, cuff, shoe_upper, shoe_sole):
            bind_rigid_to_bone(part, arm_obj, f"LowerLeg{suf}")

    build_leg(-1, "R")
    build_leg(1, "L")

    # =========================================================================
    #  SKELETAL ANIMATIONS (11 CLEAN ACTIONS)
    # =========================================================================
    arm_obj.animation_data_create()
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode='POSE')

    def start_act(name):
        reset_all_pose_bones(arm_obj)
        act = bpy.data.actions.new(name=name)
        arm_obj.animation_data.action = act

    # 1. Idle
    start_act("Idle")
    for f, b in [(1, 0.0), (30, 1.0), (60, 0.0)]:
        set_pose_loc(arm_obj, "Hips", (0, 0, b * 0.02), f)
        set_pose_rot(arm_obj, "Chest", (b * 1.5, 0, 0), f)
        set_pose_rot(arm_obj, "Head", (b * -2.0, math.sin(b * math.pi) * 2.5, b * 2.0), f)
        set_pose_rot(arm_obj, "UpperArmR", (0, -6 - b * 2, 0), f)
        set_pose_rot(arm_obj, "UpperArmL", (0, 6 + b * 2, 0), f)
        set_pose_rot(arm_obj, "LowerArmR", (-6, 0, 0), f)
        set_pose_rot(arm_obj, "LowerArmL", (-6, 0, 0), f)
        set_pose_rot(arm_obj, "HairBack", (2 + b * 2, 0, 0), f)
    push_action_to_nla(arm_obj, "Idle", 60)

    # 2. Walk
    start_act("Walk")
    walk_keys = [
        (1,  +30, -14, -26, -6,  -24, -12, +24, -8,  +0.02, +4),
        (7,   +4, -22,  +4, -4,   -4, -10,  +4, -10, +0.065,+8),
        (13, -26, -6,  +30, -14, +24, -8,  -24, -12, +0.02, +4),
        (19,  +4, -4,   +4, -22,  +4, -10,  -4, -10, +0.065,+8),
        (25, +30, -14, -26, -6,  -24, -12, +24, -8,  +0.02, +4),
    ]
    for f, ulr, llr, ull, lll, uar, lar, ual, lal, bob, hair in walk_keys:
        set_pose_loc(arm_obj, "Hips", (0, 0, bob), f)
        set_pose_rot(arm_obj, "Chest", (4, 0, ulr * 0.14), f)
        set_pose_rot(arm_obj, "UpperLegR", (ulr, 0, 0), f)
        set_pose_rot(arm_obj, "LowerLegR", (llr, 0, 0), f)
        set_pose_rot(arm_obj, "UpperLegL", (ull, 0, 0), f)
        set_pose_rot(arm_obj, "LowerLegL", (lll, 0, 0), f)
        set_pose_rot(arm_obj, "UpperArmR", (uar, -7, 0), f)
        set_pose_rot(arm_obj, "LowerArmR", (lar, 0, 0), f)
        set_pose_rot(arm_obj, "UpperArmL", (ual, 7, 0), f)
        set_pose_rot(arm_obj, "LowerArmL", (lal, 0, 0), f)
        set_pose_rot(arm_obj, "HairBack", (hair, 0, ulr * 0.08), f)
    push_action_to_nla(arm_obj, "Walk", 25)

    # 3. Run
    start_act("Run")
    run_keys = [
        (1,  +46, -30, -38, -12, -42, -32, +42, -22, +0.01, +12),
        (5,   +8, -42,  +6, -8,   -6, -26,  +6, -26, +0.095,+20),
        (10, -38, -12, +46, -30, +42, -22, -42, -32, +0.01, +12),
        (14,  +6, -8,   +8, -42,  +6, -26,  -6, -26, +0.095,+20),
        (19, +46, -30, -38, -12, -42, -32, +42, -22, +0.01, +12),
    ]
    for f, ulr, llr, ull, lll, uar, lar, ual, lal, bob, hair in run_keys:
        set_pose_loc(arm_obj, "Hips", (0, 0, bob), f)
        set_pose_rot(arm_obj, "Chest", (8, 0, ulr * 0.16), f)
        set_pose_rot(arm_obj, "UpperLegR", (ulr, 0, 0), f)
        set_pose_rot(arm_obj, "LowerLegR", (llr, 0, 0), f)
        set_pose_rot(arm_obj, "UpperLegL", (ull, 0, 0), f)
        set_pose_rot(arm_obj, "LowerLegL", (lll, 0, 0), f)
        set_pose_rot(arm_obj, "UpperArmR", (uar, -10, 0), f)
        set_pose_rot(arm_obj, "LowerArmR", (lar, 0, 0), f)
        set_pose_rot(arm_obj, "UpperArmL", (ual, 10, 0), f)
        set_pose_rot(arm_obj, "LowerArmL", (lal, 0, 0), f)
        set_pose_rot(arm_obj, "HairBack", (hair, 0, 0), f)
    push_action_to_nla(arm_obj, "Run", 19)

    # 4. Jump (joyful arms flung high!)
    start_act("Jump")
    for f, t in [(1, 0.0), (10, 1.0), (20, 0.9)]:
        set_pose_rot(arm_obj, "Chest", (-4 * t, 0, 0), f)
        set_pose_rot(arm_obj, "UpperArmR", (-148 * t, -22 * t, 0), f)
        set_pose_rot(arm_obj, "LowerArmR", (-10 * t, 0, 0), f)
        set_pose_rot(arm_obj, "UpperArmL", (-148 * t, 22 * t, 0), f)
        set_pose_rot(arm_obj, "LowerArmL", (-10 * t, 0, 0), f)
        set_pose_rot(arm_obj, "UpperLegR", (28 * t, 0, 0), f)
        set_pose_rot(arm_obj, "LowerLegR", (-36 * t, 0, 0), f)
        set_pose_rot(arm_obj, "UpperLegL", (-16 * t, 0, 0), f)
        set_pose_rot(arm_obj, "LowerLegL", (-24 * t, 0, 0), f)
        set_pose_rot(arm_obj, "HairBack", (26 * t, 0, 0), f)
    push_action_to_nla(arm_obj, "Jump", 20)

    # 5. Interact / Pet
    start_act("Interact")
    for f, pat in [(1, 0), (8, 1), (15, 0.35), (22, 1), (30, 0)]:
        set_pose_rot(arm_obj, "Chest", (10, 0, -5), f)
        set_pose_rot(arm_obj, "Head", (5, 0, -4), f)
        set_pose_rot(arm_obj, "UpperArmR", (-66 - pat * 14, 12, 0), f)
        set_pose_rot(arm_obj, "LowerArmR", (-24 + pat * 14, 0, 0), f)
        set_pose_rot(arm_obj, "UpperArmL", (8, 10, 0), f)
    push_action_to_nla(arm_obj, "Interact", 30)

    # 6. Pose_Peace (✌️ Iconic Hero Pose from Sheet 1 & 2!)
    start_act("Pose_Peace")
    for f, b in [(1, 0.0), (30, 1.0), (60, 0.0)]:
        set_pose_loc(arm_obj, "Hips", (0, 0, b * 0.018), f)
        set_pose_rot(arm_obj, "Chest", (-2, -4, 5), f)
        set_pose_rot(arm_obj, "Head", (-4, 8 + b * 2, -6), f)
        # Raise right arm nicely beside cheek, hand angled forward for peace sign!
        set_pose_rot(arm_obj, "UpperArmR", (-74 - b * 2, -30, 16), f)
        set_pose_rot(arm_obj, "LowerArmR", (-56 - b * 2, 12, 18), f)
        set_pose_rot(arm_obj, "HandR", (-10, 0, -15), f)
        set_pose_rot(arm_obj, "UpperArmL", (8, 14 + b * 2, 0), f)
        set_pose_rot(arm_obj, "LowerArmL", (-14, 0, 0), f)
        set_pose_rot(arm_obj, "UpperLegR", (-5, 0, -4), f)
        set_pose_rot(arm_obj, "UpperLegL", (7, 0, 5), f)
        set_pose_rot(arm_obj, "HairBack", (4 + b * 2, 4, 0), f)
    push_action_to_nla(arm_obj, "Pose_Peace", 60)

    # 7. Pose_Wave (👋 Cheerful Wave!)
    start_act("Pose_Wave")
    for f, w in [(1, -1), (12, 1), (24, -1), (36, 1), (48, -1)]:
        set_pose_rot(arm_obj, "Chest", (-2, w * 3, 0), f)
        set_pose_rot(arm_obj, "Head", (-3, w * 5, 0), f)
        set_pose_rot(arm_obj, "UpperArmR", (-140, -24 + w * 14, 0), f)
        set_pose_rot(arm_obj, "LowerArmR", (-18, w * 15, 0), f)
        set_pose_rot(arm_obj, "UpperArmL", (6, 10, 0), f)
        set_pose_rot(arm_obj, "LowerArmL", (-10, 0, 0), f)
    push_action_to_nla(arm_obj, "Pose_Wave", 48)

    # 8. Pose_Sit (🪑 Cozy Sit Pose from Sheet 1 & 2!)
    start_act("Pose_Sit")
    for f, b in [(1, 0.0), (30, 1.0), (60, 0.0)]:
        set_pose_loc(arm_obj, "Hips", (0, 0, -0.58 + b * 0.015), f)
        set_pose_rot(arm_obj, "Chest", (5 + b * 1.5, 0, 0), f)
        set_pose_rot(arm_obj, "Head", (-3, 4 * b, 0), f)
        set_pose_rot(arm_obj, "UpperLegR", (-85, -8, 0), f)
        set_pose_rot(arm_obj, "LowerLegR", (-10, 0, 0), f)
        set_pose_rot(arm_obj, "UpperLegL", (-85, 8, 0), f)
        set_pose_rot(arm_obj, "LowerLegL", (-10, 0, 0), f)
        set_pose_rot(arm_obj, "UpperArmR", (-24, -12, 0), f)
        set_pose_rot(arm_obj, "LowerArmR", (-18, 0, 0), f)
        set_pose_rot(arm_obj, "UpperArmL", (-24, 12, 0), f)
        set_pose_rot(arm_obj, "LowerArmL", (-18, 0, 0), f)
        set_pose_rot(arm_obj, "HairBack", (14, 0, 0), f)
    push_action_to_nla(arm_obj, "Pose_Sit", 60)

    # 9. Pose_Think (🤔 Cute Thinking Pose!)
    start_act("Pose_Think")
    for f, b in [(1, 0.0), (30, 1.0), (60, 0.0)]:
        set_pose_rot(arm_obj, "Chest", (2, 4, -4), f)
        set_pose_rot(arm_obj, "Head", (5, -10 - b * 2, 6), f)
        set_pose_rot(arm_obj, "UpperArmR", (-64, 20, -14), f)
        set_pose_rot(arm_obj, "LowerArmR", (-82, 16, 10), f)
        set_pose_rot(arm_obj, "UpperArmL", (-36, -24, 0), f)
        set_pose_rot(arm_obj, "LowerArmL", (-68, -28, 0), f)
    push_action_to_nla(arm_obj, "Pose_Think", 60)

    # 10. Pose_Yay (🙌 Happy Jump-Celebrate!)
    start_act("Pose_Yay")
    for f, h in [(1, 0.0), (12, 1.0), (24, 0.0), (36, 1.0), (48, 0.0)]:
        set_pose_loc(arm_obj, "Hips", (0, 0, h * 0.14), f)
        set_pose_rot(arm_obj, "Chest", (-5 * h, 0, 0), f)
        set_pose_rot(arm_obj, "Head", (-7 * h, 0, 0), f)
        set_pose_rot(arm_obj, "UpperArmR", (-148 - h * 10, -24, 0), f)
        set_pose_rot(arm_obj, "UpperArmL", (-148 - h * 10, 24, 0), f)
        set_pose_rot(arm_obj, "UpperLegR", (14 * h, 0, 0), f)
        set_pose_rot(arm_obj, "LowerLegR", (-20 * h, 0, 0), f)
        set_pose_rot(arm_obj, "UpperLegL", (14 * h, 0, 0), f)
        set_pose_rot(arm_obj, "LowerLegL", (-20 * h, 0, 0), f)
        set_pose_rot(arm_obj, "HairBack", (10 + h * 16, 0, 0), f)
    push_action_to_nla(arm_obj, "Pose_Yay", 48)

    # 11. Pose_Love (💖 Sweet Double-Cheek Heart Pose!)
    start_act("Pose_Love")
    for f, b in [(1, 0.0), (30, 1.0), (60, 0.0)]:
        set_pose_loc(arm_obj, "Hips", (0, 0, b * 0.02), f)
        set_pose_rot(arm_obj, "Head", (-3, 8 * (b - 0.5), 0), f)
        set_pose_rot(arm_obj, "UpperArmR", (-74, -22, 18), f)
        set_pose_rot(arm_obj, "LowerArmR", (-68, 20, 20), f)
        set_pose_rot(arm_obj, "UpperArmL", (-74, 22, -18), f)
        set_pose_rot(arm_obj, "LowerArmL", (-68, -20, -20), f)
    push_action_to_nla(arm_obj, "Pose_Love", 60)

    reset_all_pose_bones(arm_obj)
    bpy.ops.object.mode_set(mode='OBJECT')

    # Save editable .blend source
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(BLEND_DIR, "revva.blend"))

    # Visual verification renders (Idle & Peace Sign!)
    render_preview(os.path.join(BLEND_DIR, "preview_revva_idle.png"), arm_obj, "Idle", 1, (-1.1, -3.5, 1.5), (0, 0, 1.25))
    render_preview(os.path.join(BLEND_DIR, "preview_revva_peace.png"), arm_obj, "Pose_Peace", 15, (-0.9, -3.3, 1.55), (0, 0, 1.32))

    # Export clean GLB with ALL 11 Actions!
    glb_path = os.path.join(OUT_DIR, "revva.glb")
    bpy.ops.export_scene.gltf(
        filepath=glb_path,
        export_format='GLB',
        export_yup=True,
        export_apply=False,
        export_animations=True,
        export_animation_mode='ACTIONS',
        export_skins=True,
    )
    print("EXPORTED:", glb_path, os.path.getsize(glb_path))


# =========================================================================
#  2. BUILD PLUSH RIGGED CAPYBARA (FAITHFUL TO REFERENCE SHEET 3!)
# =========================================================================
def build_capybara():
    clear_scene()
    bpy.context.scene.render.fps = 30

    mat_fur = make_mat("Capy_Fur", "#cd986c", roughness=0.84)
    mat_snout = make_mat("Capy_Snout", "#7e5a47", roughness=0.86)
    mat_dark = make_mat("Capy_Dark", "#5a3d2d", roughness=0.82)
    mat_eye = make_mat("Capy_Eye", "#181312", roughness=0.1, specular=0.85)
    mat_blush = make_mat("Capy_Blush", "#f4a5b2", roughness=0.85)

    # Armature (facing -Y in Blender => +Z in Three.js)
    arm_data = bpy.data.armatures.new("CapyArmature")
    arm_obj = bpy.data.objects.new("CapyRig", arm_data)
    bpy.context.collection.objects.link(arm_obj)
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode='EDIT')

    eb = arm_data.edit_bones

    def add_bone(name, head, tail, parent=None):
        b = eb.new(name)
        b.head = Vector(head)
        b.tail = Vector(tail)
        if parent:
            b.parent = eb[parent]
        return b

    add_bone("Body",  (0, 0.08, 0.54),    (0, -0.35, 0.60))
    add_bone("Head",  (0, -0.40, 0.72),   (0, -0.82, 0.86), "Body")
    add_bone("EarR",  (-0.24, -0.36, 1.12), (-0.28, -0.36, 1.26), "Head")
    add_bone("EarL",  (0.24, -0.36, 1.12),  (0.28, -0.36, 1.26), "Head")
    add_bone("LegFR", (-0.27, -0.32, 0.32), (-0.27, -0.32, 0.0), "Body")
    add_bone("LegFL", (0.27, -0.32, 0.32),  (0.27, -0.32, 0.0), "Body")
    add_bone("LegBR", (-0.27, 0.42, 0.32),  (-0.27, 0.42, 0.0), "Body")
    add_bone("LegBL", (0.27, 0.42, 0.32),   (0.27, 0.42, 0.0), "Body")

    bpy.ops.object.mode_set(mode='OBJECT')

    # Clean exact-proportion beveled Roblox plush Capybara (zero gap, zero shrinkage!)
    body = add_rounded_box("Capy_Body", (0.94, 1.38, 0.72), (0, 0.08, 0.56), 0.22, 5, mat_fur)
    bind_rigid_to_bone(body, arm_obj, "Body")

    head = add_rounded_box("Capy_Head", (0.68, 0.74, 0.58), (0, -0.52, 0.86), 0.16, 5, mat_fur)
    bind_rigid_to_bone(head, arm_obj, "Head")

    snout = add_rounded_box("Capy_Snout", (0.46, 0.28, 0.34), (0, -0.86, 0.80), 0.08, 4, mat_snout)
    bind_rigid_to_bone(snout, arm_obj, "Head")

    nostril_r = add_sphere("Nostril_R", 0.032, (-0.09, -0.995, 0.85), (1.1, 0.4, 0.75), mat=mat_dark, segs=10, rings=8)
    nostril_l = add_sphere("Nostril_L", 0.032, (0.09, -0.995, 0.85), (1.1, 0.4, 0.75), mat=mat_dark, segs=10, rings=8)
    eye_r = add_sphere("Eye_R", 0.055, (-0.335, -0.64, 0.94), (0.65, 1.0, 1.0), mat=mat_eye, segs=12, rings=10)
    eye_l = add_sphere("Eye_L", 0.055, (0.335, -0.64, 0.94), (0.65, 1.0, 1.0), mat=mat_eye, segs=12, rings=10)
    blush_r = add_sphere("Blush_R", 0.06, (-0.338, -0.69, 0.83), (0.35, 1.25, 0.72), mat=mat_blush, segs=10, rings=8)
    blush_l = add_sphere("Blush_L", 0.06, (0.338, -0.69, 0.83), (0.35, 1.25, 0.72), mat=mat_blush, segs=10, rings=8)
    for p in (nostril_r, nostril_l, eye_r, eye_l, blush_r, blush_l):
        bind_rigid_to_bone(p, arm_obj, "Head")

    ear_r = add_rounded_box("Ear_R", (0.14, 0.11, 0.17), (-0.24, -0.35, 1.15), 0.04, 3, mat_snout, (0, math.radians(-14), 0))
    ear_l = add_rounded_box("Ear_L", (0.14, 0.11, 0.17), (0.24, -0.35, 1.15), 0.04, 3, mat_snout, (0, math.radians(14), 0))
    bind_rigid_to_bone(ear_r, arm_obj, "EarR")
    bind_rigid_to_bone(ear_l, arm_obj, "EarL")

    for lname, lx, ly in [("LegFR", -0.27, -0.32), ("LegFL", 0.27, -0.32), ("LegBR", -0.27, 0.42), ("LegBL", 0.27, 0.42)]:
        leg = add_rounded_box(f"Capy_{lname}", (0.22, 0.23, 0.28), (lx, ly, 0.19), 0.05, 3, mat_fur)
        paw = add_rounded_box(f"Capy_Paw_{lname}", (0.23, 0.25, 0.09), (lx, ly - 0.015, 0.045), 0.025, 2, mat_dark)
        bind_rigid_to_bone(leg, arm_obj, lname)
        bind_rigid_to_bone(paw, arm_obj, lname)

    # --- CAPYBARA ANIMATIONS (4 Clean Actions) ---
    arm_obj.animation_data_create()
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode='POSE')

    def start_act(name):
        reset_all_pose_bones(arm_obj)
        act = bpy.data.actions.new(name=name)
        arm_obj.animation_data.action = act

    start_act("Idle")
    for f, b, tw in [(1, 0, 0), (20, 1, 0), (24, 0.9, 18), (28, 0.8, 0), (45, 0, 0)]:
        set_pose_loc(arm_obj, "Body", (0, 0, b * 0.022), f)
        set_pose_rot(arm_obj, "Head", (b * 3, 0, 0), f)
        set_pose_rot(arm_obj, "EarR", (0, -tw, 0), f)
        set_pose_rot(arm_obj, "EarL", (0, tw, 0), f)
    push_action_to_nla(arm_obj, "Idle", 45)

    start_act("Walk")
    for f, s, tilt in [(1, 26, 3.5), (7, 0, 0), (13, -26, -3.5), (19, 0, 0), (25, 26, 3.5)]:
        set_pose_loc(arm_obj, "Body", (0, 0, abs(s) * 0.0012), f)
        set_pose_rot(arm_obj, "Body", (0, tilt, 0), f)
        set_pose_rot(arm_obj, "Head", (2, -tilt * 0.5, 0), f)
        set_pose_rot(arm_obj, "LegFR", (s, 0, 0), f)
        set_pose_rot(arm_obj, "LegBL", (s, 0, 0), f)
        set_pose_rot(arm_obj, "LegFL", (-s, 0, 0), f)
        set_pose_rot(arm_obj, "LegBR", (-s, 0, 0), f)
    push_action_to_nla(arm_obj, "Walk", 25)

    start_act("Happy")
    for f, h, w in [(1, 0, 0), (7, 0.25, 10), (14, 0, 0), (21, 0.25, -10), (28, 0, 0)]:
        set_pose_loc(arm_obj, "Body", (0, 0, h), f)
        set_pose_rot(arm_obj, "Body", (-5 if h > 0 else 0, w * 0.4, 0), f)
        set_pose_rot(arm_obj, "Head", (-9 if h > 0 else 0, w, 0), f)
        set_pose_rot(arm_obj, "EarR", (0, -22 if h > 0 else 0, 0), f)
        set_pose_rot(arm_obj, "EarL", (0, 22 if h > 0 else 0, 0), f)
    push_action_to_nla(arm_obj, "Happy", 28)

    start_act("Sit")
    for f, b in [(1, 0), (25, 1), (50, 0)]:
        set_pose_loc(arm_obj, "Body", (0, 0, -0.14 + b * 0.015), f)
        set_pose_rot(arm_obj, "Body", (-9, 0, 0), f)
        set_pose_rot(arm_obj, "Head", (7 + b * 3, 0, 0), f)
        set_pose_rot(arm_obj, "LegBR", (-50, 0, 0), f)
        set_pose_rot(arm_obj, "LegBL", (-50, 0, 0), f)
    push_action_to_nla(arm_obj, "Sit", 50)

    reset_all_pose_bones(arm_obj)
    bpy.ops.object.mode_set(mode='OBJECT')

    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(BLEND_DIR, "capybara.blend"))
    render_preview(os.path.join(BLEND_DIR, "preview_capybara.png"), arm_obj, "Idle", 1, (-1.4, -2.5, 1.3), (0, -0.1, 0.55))

    glb_path = os.path.join(OUT_DIR, "capybara.glb")
    bpy.ops.export_scene.gltf(
        filepath=glb_path,
        export_format='GLB',
        export_yup=True,
        export_apply=False,
        export_animations=True,
        export_animation_mode='ACTIONS',
        export_skins=True,
    )
    print("EXPORTED:", glb_path, os.path.getsize(glb_path))


if __name__ == "__main__":
    build_revva()
    build_capybara()
    print("ALL BLENDER MODELS GENERATED SUCCESSFULLY!")
