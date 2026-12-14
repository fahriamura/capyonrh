r"""
Blender 5.3 High-Craft Stylized Cozy Character Builder for Rere (Revva)
Faithfully crafted from her real reference photos in C:\Users\USER\Pictures\rere:
  - Soft sculpted oval-heart chibi face + 5 dynamic expressions (normal/happy/wink/pout/surprised)
  - Chic oversized dark-tortoise rounded glasses
  - Layered glossy black Korean haircut with wispy curtain bangs & inward C-curl ends + 4 hair bones
  - Tailored open butter-cream linen shirt with cursive brush calligraphy over fitted white scoop tee
  - Smooth flared vintage wide-leg blue denim with warm sunlit thigh wash & seams
  - Iconic butter-yellow Adidas-style retro sneakers with 3 hot-pink stripes & blush suede toe cap
  - Silver wristwatch + chain (left wrist) & silver charm bracelet + black hair tie (right wrist)
  - 21-bone expressive skeleton + 12 fluid, natural, contrapposto animations (ZERO stiffness!)

Run via:
  "I:\Blender 5.3\blender.exe" --background --python "I:\for_revva\blender\build_rere.py"
"""

import bpy
import bmesh
import math
import os
from mathutils import Vector, Euler

OUT_DIR = r"I:\for_revva\public\assets\models"
BLEND_DIR = r"I:\for_revva\blender"
TEX_DIR = r"I:\for_revva\blender\textures"
os.makedirs(OUT_DIR, exist_ok=True)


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


def make_mat(name, color_hex, roughness=0.76, metallic=0.02, specular=0.38, image_path=None, normal_path=None, roughness_path=None, normal_strength=0.95):
    mat = bpy.data.materials.new(name=name)
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = hex_to_rgba(color_hex)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = specular

    if image_path and os.path.exists(image_path):
        img = bpy.data.images.load(image_path, check_existing=True)
        img.pack()
        tex_node = nt.nodes.new("ShaderNodeTexImage")
        tex_node.image = img
        nt.links.new(tex_node.outputs["Color"], bsdf.inputs["Base Color"])

    if roughness_path and os.path.exists(roughness_path):
        r_img = bpy.data.images.load(roughness_path, check_existing=True)
        r_img.colorspace_settings.name = 'Non-Color'
        r_img.pack()
        r_node = nt.nodes.new("ShaderNodeTexImage")
        r_node.image = r_img
        nt.links.new(r_node.outputs["Color"], bsdf.inputs["Roughness"])

    if normal_path and os.path.exists(normal_path):
        n_img = bpy.data.images.load(normal_path, check_existing=True)
        n_img.colorspace_settings.name = 'Non-Color'
        n_img.pack()
        n_node = nt.nodes.new("ShaderNodeTexImage")
        n_node.image = n_img
        nmap = nt.nodes.new("ShaderNodeNormalMap")
        nmap.inputs["Strength"].default_value = normal_strength
        nt.links.new(n_node.outputs["Color"], nmap.inputs["Color"])
        nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])

    return mat


def _sample_catmull_rom(ctrl_pts, n_samples):
    """Evaluate a smooth C1 Catmull-Rom spline through exact 3D artistic control points."""
    pts = [Vector(p) for p in ctrl_pts]
    if len(pts) < 2:
        return pts * n_samples
    # Pad phantom start/end points by reflection so endpoints have smooth natural tangents
    ext = [pts[0] * 2.0 - pts[1]] + pts + [pts[-1] * 2.0 - pts[-2]]
    n_seg = len(pts) - 1
    out = []
    for k in range(n_samples):
        u_all = (k / max(1, n_samples - 1)) * n_seg
        seg = min(n_seg - 1, int(u_all))
        t = u_all - seg
        p0, p1, p2, p3 = ext[seg], ext[seg + 1], ext[seg + 2], ext[seg + 3]
        t2 = t * t
        t3 = t2 * t
        pos = 0.5 * (
            (2.0 * p1)
            + (-p0 + p2) * t
            + (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * t2
            + (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * t3
        )
        out.append(pos)
    return out


def sweep_fluted_hair_lock(
    name,
    ctrl_pts,
    mat,
    width_mid=0.085,
    thick_mid=0.042,
    width_root=0.45,
    width_tip=0.14,
    groove_depth=0.16,
    twist_deg=0.0,
    tilt_deg=0.0,
    n_samples=18,
    flute_ridges=3,
    ref_center=(0.0, 0.04, 1.85),
    curl_turns=0.0,
    curl_amp_x=0.0,
    curl_amp_y=0.0,
    curl_phase=0.0,
    uv_u_repeat=1.0,
    root_tuck=0.0,
    z_radial_weight=0.30,
    curl_start_u=0.0,
):
    """
    AAA Stylized Sculpted Hair Ribbon Sweeper (blender-skills hair-groom + stylized-style):
    - Sweeps a smooth 14-segment sculpted fluted crescent hair-bundle along a C1 Catmull-Rom spline
    - Smoothly rounded root dome & soft tapered brushstroke tip (ZERO flat cut edges, ZERO spiky cones!)
    - Outward-aligned Parallel Transport so broad glossy wave faces stay oriented toward viewer!
    - Clean lengthwise ribbon UVs (u across ribbon width, v=1 root..0 tip) for silky PBR normal/roughness maps.
    """
    raw_pts = _sample_catmull_rom(ctrl_pts, n_samples)

    # Optional smooth 3D helical spiral displacement overlaid cleanly onto the Catmull-Rom path
    pts = []
    for k, p in enumerate(raw_pts):
        u = k / max(1, n_samples - 1)
        if curl_turns > 0.001 and (abs(curl_amp_x) > 0.0001 or abs(curl_amp_y) > 0.0001):
            if curl_start_u > 0.0:
                u_eff = max(0.0, (u - curl_start_u) / max(0.01, 1.0 - curl_start_u))
                env = (u_eff ** 1.45) * (0.85 + 0.28 * u_eff)
            else:
                env = math.sin(min(1.0, u / 0.30) * math.pi * 0.5) * (0.72 + 0.36 * u)
            ang = u * curl_turns * math.tau + curl_phase
            dx = curl_amp_x * env * math.sin(ang)
            dy = curl_amp_y * env * math.cos(ang)
            pts.append(Vector((p.x + dx, p.y + dy, p.z)))
        else:
            pts.append(p)

    # Smooth 14-vertex sculpted crescent hair cross-section (soft pillows + subtle sculpted sub-ridges!)
    n_prof = 14
    prof_2d = []
    for j in range(n_prof):
        a = (j / n_prof) * math.tau  # a=0..pi is outward (+N) visible face; pi..2pi is inner back face
        ca = math.cos(a)  # across ribbon width (-1..+1)
        sa = math.sin(a)  # thickness (+1 outward, -1 inward)
        if sa >= 0.0:
            groove = 1.0 + groove_depth * math.cos(ca * math.pi * flute_ridges) * (sa ** 0.75)
            px = ca
            py = sa * groove
        else:
            px = ca
            py = sa * 0.68
        prof_2d.append((px, py, j / n_prof))

    mesh = bpy.data.meshes.new(name + "_Mesh")
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    bm = bmesh.new()

    rc = Vector(ref_center)
    rings_bm = []
    prev_out = None

    for k in range(n_samples):
        u = k / max(1, n_samples - 1)
        p = pts[k].copy()
        if k == 0:
            tang = (pts[1] - pts[0]).normalized()
        elif k == n_samples - 1:
            tang = (pts[-1] - pts[-2]).normalized()
        else:
            tang = (pts[k + 1] - pts[k - 1]).normalized()
        if tang.length < 1e-6:
            tang = Vector((0, 0, -1))

        # Outward normal points away from head/torso spine so sculpted fluted face ALWAYS faces viewer!
        radial = Vector((p.x - rc.x, p.y - rc.y, (p.z - rc.z) * z_radial_weight))
        if radial.length < 1e-4:
            radial = Vector((0, -1, 0))
        else:
            radial.normalize()
        out_n = radial - tang * radial.dot(tang)
        if out_n.length < 1e-4:
            out_n = Vector((0, -1, 0)) - tang * Vector((0, -1, 0)).dot(tang)
        out_n.normalize()
        if prev_out is not None:
            proj_prev = prev_out - tang * prev_out.dot(tang)
            if proj_prev.length > 1e-4:
                proj_prev.normalize()
                out_n = (proj_prev * 0.58 + out_n * 0.42).normalized()
        prev_out = out_n

        # Optional smooth inward tuck at root (u < 0.18) so locks emerge invisibly from scalp/crown!
        if root_tuck > 0.0 and u < 0.22:
            tuck_amt = ((1.0 - u / 0.22) ** 2.0) * root_tuck
            p = p - out_n * tuck_amt

        side_b = tang.cross(out_n).normalized()

        # Gentle controlled tilt + twist (keeps plush broad ribbon faces facing viewer!)
        rot_ang = math.radians(tilt_deg + twist_deg * u)
        cr, sr = math.cos(rot_ang), math.sin(rot_ang)
        ax_w = side_b * cr + out_n * sr
        ax_t = -side_b * sr + out_n * cr

        # Smooth natural stylized hair taper envelope: plush rounded root -> full rich wave -> soft curved brush tip!
        if u < 0.14:
            tr = u / 0.14
            scale_env = width_root + (1.0 - width_root) * math.sin(tr * math.pi * 0.5)
        elif u > 0.74:
            tt = (u - 0.74) / 0.26
            scale_env = (1.0 - (tt ** 1.35)) * (1.0 - width_tip) + width_tip
        else:
            scale_env = 1.0

        w_cur = width_mid * 0.5 * scale_env
        t_cur = thick_mid * 0.5 * scale_env

        ring = []
        for px, py, _ in prof_2d:
            vpos = p + ax_w * (px * w_cur) + ax_t * (py * t_cur)
            ring.append(bm.verts.new(vpos))
        rings_bm.append(ring)

    # Stitch clean quad ribbon strips
    for k in range(n_samples - 1):
        r0 = rings_bm[k]
        r1 = rings_bm[k + 1]
        for j in range(n_prof):
            nj = (j + 1) % n_prof
            bm.faces.new((r0[j], r0[nj], r1[nj], r1[j]))

    # Soft rounded dome cap at root (inward-pulled apex — ZERO harsh flat cut shelf!)
    root_dir = (pts[0] - pts[1]).normalized() if n_samples >= 2 else Vector((0, 0, 1))
    root_apex = bm.verts.new(pts[0] + root_dir * (thick_mid * 0.22))
    first_r = rings_bm[0]
    for j in range(n_prof):
        nj = (j + 1) % n_prof
        bm.faces.new((first_r[nj], first_r[j], root_apex))

    # Soft graceful calligraphy brushstroke tip (naturally tapered, NEVER a chopped-off hose end!)
    tip_dir = (pts[-1] - pts[-2]).normalized() if n_samples >= 2 else Vector((0, 0, -1))
    tip_apex = bm.verts.new(pts[-1] + tip_dir * max(0.014, width_mid * max(0.12, width_tip * 0.65)))
    last_r = rings_bm[-1]
    for j in range(n_prof):
        nj = (j + 1) % n_prof
        bm.faces.new((last_r[j], last_r[nj], tip_apex))

    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()

    # Exact Ribbon UV mapping: u wraps around fluted profile, v runs 1.0 (root) -> 0.0 (tip)!
    uvl = mesh.uv_layers.new(name="UVMap")
    uvl.active = True
    uvl.active_render = True
    root_apex_idx = n_samples * n_prof
    tip_apex_idx = root_apex_idx + 1
    for poly in mesh.polygons:
        poly.use_smooth = True
        for li in poly.loop_indices:
            vi = mesh.loops[li].vertex_index
            if vi == root_apex_idx:
                uvl.data[li].uv = (0.5, 1.0)
            elif vi == tip_apex_idx:
                uvl.data[li].uv = (0.5, 0.0)
            else:
                rk = vi // n_prof
                pj = vi % n_prof
                uu = (pj / n_prof) * uv_u_repeat
                vv = 1.0 - (rk / max(1, n_samples - 1))
                uvl.data[li].uv = (uu, vv)

    mesh.materials.append(mat)
    return obj


def create_lathed_mesh(name, rings, segs=22, mat=None, close_top=True, close_bottom=True, uv_planar=False):
    """
    Create a smooth organic lofted/lathed mesh from profile rings:
      rings = list of (cx, cy, z, rx, ry)
    Produces graceful tapered feminine silhouettes (ZERO harsh bricks!).
    """
    mesh = bpy.data.meshes.new(name + "_Mesh")
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)

    bm = bmesh.new()
    ring_verts = []
    for cx, cy, z, rx, ry in rings:
        rv = []
        for i in range(segs):
            a = (i / segs) * math.pi * 2
            # Angle 0 starts at -Y (front) for clean front-centered UVs!
            x = cx + math.sin(a) * rx
            y = cy - math.cos(a) * ry
            rv.append(bm.verts.new((x, y, z)))
        ring_verts.append(rv)

    for r_idx in range(len(ring_verts) - 1):
        r0 = ring_verts[r_idx]
        r1 = ring_verts[r_idx + 1]
        for i in range(segs):
            ni = (i + 1) % segs
            bm.faces.new((r0[i], r0[ni], r1[ni], r1[i]))

    if close_bottom and len(ring_verts) > 0:
        bm.faces.new(list(reversed(ring_verts[0])))
    if close_top and len(ring_verts) > 0:
        bm.faces.new(ring_verts[-1])

    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()

    # Clean UVs (cylinder wrap or front planar!)
    uv_layer = mesh.uv_layers.new(name="UVMap")
    zs = [v.co.z for v in mesh.vertices]
    xs = [v.co.x for v in mesh.vertices]
    zmin, zmax = min(zs), max(zs)
    xmin, xmax = min(xs), max(xs)
    cx_mid = 0.5 * (xmin + xmax)
    cy_mid = sum(r[1] for r in rings) / len(rings)

    for poly in mesh.polygons:
        poly.use_smooth = True
        for li in poly.loop_indices:
            v = mesh.vertices[mesh.loops[li].vertex_index].co
            vv = (v.z - zmin) / max(0.0001, zmax - zmin)
            if uv_planar:
                u = (v.x - xmin) / max(0.0001, xmax - xmin)
            else:
                # Front (-Y) maps right to u = 0.5 so thigh wash centers cleanly on front of jeans!
                ang = math.atan2(v.x - cx_mid, -(v.y - cy_mid))  # -pi..pi, 0 at front (-Y)
                u = 0.5 + (ang / (math.pi * 2.0))
            uv_layer.data[li].uv = (max(0.0, min(1.0, u)), max(0.0, min(1.0, vv)))

    if mat:
        mesh.materials.append(mat)
    return obj


def create_ribbon_profile(name, width=1.8, thickness=0.68):
    """Plump, rounded-oval hair curl cross-section (thick lush waves, NEVER paper-thin strips!)."""
    c = bpy.data.curves.new(name + "_Prof", type='CURVE')
    c.dimensions = '2D'
    sp = c.splines.new('NURBS')
    pts = [
        (width, 0),
        (width * 0.72, thickness * 0.74),
        (0, thickness),
        (-width * 0.72, thickness * 0.74),
        (-width, 0),
        (-width * 0.72, -thickness * 0.74),
        (0, -thickness),
        (width * 0.72, -thickness * 0.74),
    ]
    sp.points.add(len(pts) - 1)
    for i, (px, py) in enumerate(pts):
        sp.points[i].co = (px, py, 0.0, 1.0)
    sp.use_cyclic_u = True
    obj = bpy.data.objects.new(name, c)
    bpy.context.collection.objects.link(obj)
    return obj


def add_curve_mesh(name, points, radii, mat, profile_obj=None, tilt_deg=0.0, tilt_twist_deg=0.0, bevel_depth=1.0, smooth_res=7, assign_hair_uv=False):
    cd = bpy.data.curves.new(name + "_Curve", type='CURVE')
    cd.dimensions = '3D'
    cd.resolution_u = smooth_res
    if profile_obj is not None:
        cd.bevel_mode = 'OBJECT'
        cd.bevel_object = profile_obj
        cd.use_fill_caps = True
    else:
        cd.bevel_depth = bevel_depth
        cd.bevel_resolution = 4
        cd.use_fill_caps = True

    sp = cd.splines.new('NURBS')
    sp.points.add(len(points) - 1)
    n_pts = max(1, len(points) - 1)
    for i, (pt, rad) in enumerate(zip(points, radii)):
        sp.points[i].co = (pt[0], pt[1], pt[2], 1.0)
        sp.points[i].radius = rad
        t = i / n_pts
        sp.points[i].tilt = math.radians(tilt_deg + tilt_twist_deg * t)
    sp.use_endpoint_u = True
    sp.order_u = min(4, len(points))

    co = bpy.data.objects.new(name, cd)
    bpy.context.collection.objects.link(co)
    bpy.context.view_layer.objects.active = co
    co.select_set(True)
    bpy.ops.object.convert(target='MESH')
    mo = bpy.context.active_object
    mo.select_set(False)
    for p in mo.data.polygons:
        p.use_smooth = True

    if assign_hair_uv:
        while len(mo.data.uv_layers) > 0:
            mo.data.uv_layers.remove(mo.data.uv_layers[0])
        uvl = mo.data.uv_layers.new(name="UVMap")
        uvl.active = True
        uvl.active_render = True
        zs = [v.co.z for v in mo.data.vertices]
        xs = [v.co.x for v in mo.data.vertices]
        zmin, zmax = min(zs), max(zs)
        xmin, xmax = min(xs), max(xs)
        for poly in mo.data.polygons:
            for li in poly.loop_indices:
                v = mo.data.vertices[mo.data.loops[li].vertex_index].co
                u = (v.x - xmin) / max(0.001, xmax - xmin)
                vv = (v.z - zmin) / max(0.001, zmax - zmin)
                uvl.data[li].uv = (max(0.0, min(1.0, u)), max(0.0, min(1.0, vv)))

    mo.data.materials.append(mat)
    return mo


def make_helical_curl_lock(
    name,
    anchors,
    r_root,
    r_mid,
    r_tip,
    mat,
    profile_obj,
    turns=1.75,
    amp_x=0.048,
    amp_y=0.042,
    phase_rad=0.0,
    hook_x=0.0,
    hook_y=0.0,
    hook_z=0.025,
    tilt_deg=0.0,
    twist_deg=260.0,
    n_samples=16,
    smooth_res=4,
):
    """
    Build a TRUE 3D twisted spiral / helical ringlet hair lock along a smooth anchor path!
    Creates genuine bouncy curly hair (like curled locks in the user's exact reference image!)
    with natural J-hook spiral bounce at the bottom tips.
    """
    def interp_path(t):
        seg_f = t * (len(anchors) - 1)
        i0 = min(len(anchors) - 2, int(seg_f))
        frac = seg_f - i0
        p0 = anchors[i0]
        p1 = anchors[i0 + 1]
        # Smoothstep interpolation between anchor control points
        s = frac
        return (
            p0[0] + (p1[0] - p0[0]) * s,
            p0[1] + (p1[1] - p0[1]) * s,
            p0[2] + (p1[2] - p0[2]) * s,
        )

    pts = []
    rads = []
    for k in range(n_samples):
        u = k / (n_samples - 1)
        bx, by, bz = interp_path(u)

        # Ramp curl amplitude smoothly from 0 at root -> full big spiral ringlets through mid & lower hair!
        env = math.sin(min(1.0, u / 0.28) * math.pi * 0.5)
        # Slightly stronger dramatic bounce in the lower half just like real curly hair!
        bounce = 0.72 + 0.42 * (u ** 0.85)
        ang = u * turns * math.pi * 2.0 + phase_rad

        dx = amp_x * env * bounce * math.sin(ang)
        dy = amp_y * env * bounce * math.cos(ang)

        # Playful curled-in J-hook ringlet right at the very bottom end (u > 0.82)!
        dz = 0.0
        if u > 0.82:
            ht = (u - 0.82) / 0.18
            dx += hook_x * (ht ** 1.6)
            dy += hook_y * (ht ** 1.6)
            dz += hook_z * (ht ** 2.0)

        pts.append((bx + dx, by + dy, bz + dz))

        # Plump full curl body, softly tapered at root & playful curled tip
        if u < 0.18:
            t_r = u / 0.18
            r = r_root + (r_mid - r_root) * math.sin(t_r * math.pi * 0.5)
        elif u > 0.76:
            t_r = (u - 0.76) / 0.24
            r = r_mid * (1.0 - t_r ** 1.4) + r_tip * (t_r ** 1.4)
        else:
            # Gentle curl thickness pulse
            r = r_mid * (0.94 + 0.10 * math.sin(ang + 0.5))
        rads.append(r)

    return add_curve_mesh(
        name,
        pts,
        rads,
        mat,
        profile_obj=profile_obj,
        tilt_deg=tilt_deg,
        tilt_twist_deg=twist_deg,
        smooth_res=smooth_res,
        assign_hair_uv=True,
    )


def add_sphere(name, radius, loc=(0, 0, 0), scale=(1, 1, 1), rot=(0, 0, 0), segs=22, rings=16, mat=None):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=segs, ring_count=rings, radius=radius, location=loc)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = Vector(scale)
    obj.rotation_euler = Euler(rot, 'XYZ')
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    for p in obj.data.polygons:
        p.use_smooth = True
    if mat:
        obj.data.materials.append(mat)
    obj.select_set(False)
    return obj


def add_capsule_limb(name, p0, p1, r0, r1, segs=16, mat=None):
    """Smooth rounded capsule limb between 3D points p0 and p1."""
    v0 = Vector(p0)
    v1 = Vector(p1)
    d = v1 - v0
    length = d.length
    rings = []
    # Smooth rounded end-cap + gentle mid taper
    steps = [
        (0.0, 0.45),
        (0.05, 0.88),
        (0.14, 1.0),
        (0.5, 0.96),
        (0.86, 1.0),
        (0.95, 0.88),
        (1.0, 0.45),
    ]
    # Build vertical then transform if needed; simplest for axis-aligned Z limbs:
    for t, cap_mul in steps:
        z = v0.z + (v1.z - v0.z) * t
        x = v0.x + (v1.x - v0.x) * t
        y = v0.y + (v1.y - v0.y) * t
        r = (r0 + (r1 - r0) * t) * cap_mul
        rings.append((x, y, z, r, r))
    return create_lathed_mesh(name, rings, segs=segs, mat=mat)


def join_meshes(objs, new_name):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.join()
    res = bpy.context.active_object
    res.name = new_name
    res.select_set(False)
    return res


def bind_rigid(obj, arm_obj, bone_name):
    vg = obj.vertex_groups.new(name=bone_name)
    vg.add([v.index for v in obj.data.vertices], 1.0, 'REPLACE')
    mod = obj.modifiers.new("Armature", 'ARMATURE')
    mod.object = arm_obj
    obj.parent = arm_obj


def bind_smooth_z_blend(obj, arm_obj, bone_low, bone_high, z_low, z_high):
    """Smooth vertical gradient skinning between two bones (no hard seams on waist/hair/legs!)."""
    vg_l = obj.vertex_groups.new(name=bone_low)
    vg_h = obj.vertex_groups.new(name=bone_high)
    for v in obj.data.vertices:
        z = (obj.matrix_world @ v.co).z
        t = max(0.0, min(1.0, (z - z_low) / max(0.0001, z_high - z_low)))
        s = t * t * (3.0 - 2.0 * t)
        if 1.0 - s > 0.001:
            vg_l.add([v.index], 1.0 - s, 'REPLACE')
        if s > 0.001:
            vg_h.add([v.index], s, 'REPLACE')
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
    track.mute = True
    arm_obj.animation_data.action = None


def render_preview(filepath, arm_obj, action_name, frame_num, cam_loc, look_at, show_hand_variant=None):
    scene = bpy.context.scene
    scene.render.engine = 'BLENDER_EEVEE'
    scene.render.resolution_x = 512
    scene.render.resolution_y = 512
    scene.render.filepath = filepath

    # Toggle hand variants cleanly for preview
    for o in bpy.data.objects:
        if o.name.startswith("HandR_Peace"):
            o.hide_render = (show_hand_variant != 'peace')
        elif o.name.startswith("HandR_Rock") or o.name.startswith("HandL_Rock"):
            o.hide_render = (show_hand_variant != 'rock')
        elif o.name.startswith("HandR_Fist") or o.name.startswith("HandL_Fist"):
            o.hide_render = (show_hand_variant != 'fist')
        elif o.name.startswith("HandR_Normal"):
            o.hide_render = (show_hand_variant in ('peace', 'rock', 'fist'))
        elif o.name.startswith("HandL_Normal"):
            o.hide_render = (show_hand_variant in ('rock', 'fist'))

    arm_obj.animation_data.action = bpy.data.actions.get(action_name)
    scene.frame_set(frame_num)

    world = bpy.data.worlds.new("PreviewWorld")
    scene.world = world
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = hex_to_rgba("#efe7f8")
        bg.inputs["Strength"].default_value = 0.78

    key_data = bpy.data.lights.new("KeySun", type='SUN')
    key_data.energy = 2.8
    key_obj = bpy.data.objects.new("KeySun", key_data)
    bpy.context.collection.objects.link(key_obj)
    key_obj.rotation_euler = Euler((math.radians(42), math.radians(-14), math.radians(24)), 'XYZ')

    fill_data = bpy.data.lights.new("FillLight", type='AREA')
    fill_data.energy = 38
    fill_data.size = 3.2
    fill_obj = bpy.data.objects.new("FillLight", fill_data)
    bpy.context.collection.objects.link(fill_obj)
    fill_obj.location = Vector((2.0, -2.6, 2.2))
    fill_obj.rotation_euler = (Vector(look_at) - fill_obj.location).to_track_quat('-Z', 'Y').to_euler()

    rim_data = bpy.data.lights.new("RimLight", type='AREA')
    rim_data.energy = 55
    rim_data.size = 2.4
    rim_obj = bpy.data.objects.new("RimLight", rim_data)
    bpy.context.collection.objects.link(rim_obj)
    rim_obj.location = Vector((-1.6, 2.2, 2.9))
    rim_obj.rotation_euler = (Vector(look_at) - rim_obj.location).to_track_quat('-Z', 'Y').to_euler()

    cam_data = bpy.data.cameras.new("PreviewCam")
    cam_data.lens = 55
    cam_obj = bpy.data.objects.new("PreviewCam", cam_data)
    bpy.context.collection.objects.link(cam_obj)
    cam_obj.location = Vector(cam_loc)
    cam_obj.rotation_euler = (Vector(look_at) - cam_obj.location).to_track_quat('-Z', 'Y').to_euler()
    scene.camera = cam_obj

    bpy.ops.render.render(write_still=True)

    bpy.data.objects.remove(cam_obj, do_unlink=True)
    bpy.data.objects.remove(key_obj, do_unlink=True)
    bpy.data.objects.remove(fill_obj, do_unlink=True)
    bpy.data.objects.remove(rim_obj, do_unlink=True)
    arm_obj.animation_data.action = None
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode='POSE')
    reset_all_pose_bones(arm_obj)
    bpy.ops.object.mode_set(mode='OBJECT')


# =========================================================================
#  SCULPT, RIG & ANIMATE RERE (ORGANIC CHIBI-ROBLOX STYLE!)
# =========================================================================
def build_rere():
    clear_scene()
    bpy.context.scene.render.fps = 30

    # --- High-Craft Materials matching Reference Sheet (Character Turnaround + Expressions!) ---
    mat_skin = make_mat("Revva_Skin", "#fad0b8", roughness=0.68, specular=0.28)
    mat_face = make_mat(
        "Revva_Face",
        "#ffffff",
        roughness=0.68,
        specular=0.28,
        image_path=os.path.join(TEX_DIR, "rere_face_default.png"),
    )
    mat_hair = make_mat(
        "Revva_Hair",
        "#ffffff",
        roughness=0.44,
        specular=0.58,
        image_path=os.path.join(TEX_DIR, "rere_hair_waves.png"),
        normal_path=os.path.join(TEX_DIR, "rere_hair_normal.png"),
        roughness_path=os.path.join(TEX_DIR, "rere_hair_roughness.png"),
        normal_strength=0.42,
    )
    mat_glasses = make_mat("Revva_Glasses", "#281a15", roughness=0.24, metallic=0.12)  # Sleek dark espresso frames!
    mat_tee = make_mat("Revva_WhiteTee", "#fffdf9", roughness=0.84)
    mat_shirt = make_mat(
        "Revva_CreamShirt",
        "#ffffff",
        roughness=0.82,
        image_path=os.path.join(TEX_DIR, "rere_shirt_butter.png"),
    )
    mat_shirt_solid = make_mat("Revva_CreamShirtSolid", "#f2e0ae", roughness=0.82)
    mat_jeans = make_mat(
        "Revva_Jeans",
        "#ffffff",
        roughness=0.88,
        image_path=os.path.join(TEX_DIR, "rere_jeans_washed.png"),
    )
    mat_jeans_waist = make_mat("Revva_JeansWaist", "#6b8eb5", roughness=0.88)

    # Iconic Adidas Samba-style Butter-Yellow + Hot-Pink 3-Stripe Sneakers!
    mat_shoe_yellow = make_mat("Revva_ShoeYellow", "#f6dc84", roughness=0.64)
    mat_shoe_pink = make_mat("Revva_ShoePinkStripe", "#ea5590", roughness=0.58)
    mat_shoe_toe = make_mat("Revva_ShoeBlushToe", "#ebb8c2", roughness=0.76)
    mat_shoe_sole = make_mat("Revva_ShoeSole", "#f7ece0", roughness=0.70)

    mat_silver = make_mat("Revva_SilverWatch", "#d8dfe8", roughness=0.18, metallic=0.88)
    mat_hairtie = make_mat("Revva_HairTie", "#221e24", roughness=0.72)

    # =====================================================================
    #  1. EXPRESSIVE 21-BONE ARMATURE (facing -Y in Blender => +Z in Three.js)
    # =====================================================================
    arm_data = bpy.data.armatures.new("RevvaArmature")
    arm_obj = bpy.data.objects.new("RevvaRig", arm_data)
    bpy.context.collection.objects.link(arm_obj)
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode='EDIT')

    eb = arm_data.edit_bones

    def add_bone(name, head, tail, parent=None, roll_vec=(0, -1, 0)):
        b = eb.new(name)
        b.head = Vector(head)
        b.tail = Vector(tail)
        b.align_roll(Vector(roll_vec))
        if parent:
            b.parent = eb[parent]
        return b

    # Natural graceful chibi-stylized proportions (total height ~2.30m)
    # Every bone aligned with local +Z = Forward (-Y_world) for 100% deterministic axes!
    add_bone("Hips",       (0, 0, 0.96),   (0, 0, 1.12))
    add_bone("Spine",      (0, 0, 1.12),   (0, 0, 1.36), "Hips")
    add_bone("Chest",      (0, 0, 1.36),   (0, 0, 1.62), "Spine")
    add_bone("Neck",       (0, 0, 1.62),   (0, 0, 1.72), "Chest")
    add_bone("Head",       (0, 0, 1.72),   (0, 0, 2.34), "Neck")

    # 4 Dedicated Hair Bones for silky secondary bounce & sway!
    add_bone("HairBack1",  (0, 0.22, 1.98), (0, 0.26, 1.54), "Head")
    add_bone("HairBack2",  (0, 0.26, 1.54), (0, 0.25, 1.14), "HairBack1")
    add_bone("HairFrontR", (-0.28, -0.10, 1.88), (-0.24, -0.15, 1.34), "Head")
    add_bone("HairFrontL", (0.28, -0.10, 1.88),  (0.24, -0.15, 1.34),  "Head")

    # Arms with Clavicle/Shoulder bones (Right = -X, Left = +X when facing -Y!)
    add_bone("ShoulderR",  (-0.10, 0, 1.55), (-0.33, 0, 1.53), "Chest")
    add_bone("UpperArmR",  (-0.33, 0, 1.53), (-0.37, 0, 1.22), "ShoulderR")
    add_bone("LowerArmR",  (-0.37, 0, 1.22), (-0.37, 0, 0.92), "UpperArmR")
    add_bone("HandR",      (-0.37, 0, 0.92), (-0.37, 0, 0.78), "LowerArmR")

    add_bone("ShoulderL",  (0.10, 0, 1.55),  (0.33, 0, 1.53),  "Chest")
    add_bone("UpperArmL",  (0.33, 0, 1.53),  (0.37, 0, 1.22),  "ShoulderL")
    add_bone("LowerArmL",  (0.37, 0, 1.22),  (0.37, 0, 0.92),  "UpperArmL")
    add_bone("HandL",      (0.37, 0, 0.92),  (0.37, 0, 0.78),  "LowerArmL")

    # Legs with Ankle/Foot bones!
    add_bone("UpperLegR",  (-0.16, 0, 0.96), (-0.17, 0, 0.54), "Hips")
    add_bone("LowerLegR",  (-0.17, 0, 0.54), (-0.17, 0, 0.13), "UpperLegR")
    add_bone("FootR",      (-0.17, 0, 0.13), (-0.17, -0.22, 0.05), "LowerLegR", roll_vec=(0, 0, 1))

    add_bone("UpperLegL",  (0.16, 0, 0.96),  (0.17, 0, 0.54),  "Hips")
    add_bone("LowerLegL",  (0.17, 0, 0.54),  (0.17, 0, 0.13),  "UpperLegL")
    add_bone("FootL",      (0.17, 0, 0.13),  (0.17, -0.22, 0.05),  "LowerLegL", roll_vec=(0, 0, 1))

    bpy.ops.object.mode_set(mode='OBJECT')

    # =====================================================================
    #  2. EXACT COZY ROBLOX CUSHION-CUBE HEAD + EXPRESSIVE FACE UV + SLIM GLASSES
    #     (100% Match to Zoomed Reference Crop — flat soft chin, marshmallow cheeks!)
    # =====================================================================
    neck = create_lathed_mesh(
        "Rere_Neck",
        [
            (0, 0, 1.56, 0.125, 0.115),
            (0, 0, 1.63, 0.095, 0.090),
            (0, 0, 1.72, 0.100, 0.095),
        ],
        segs=16,
        mat=mat_skin,
    )
    bind_rigid(neck, arm_obj, "Neck")

    # Cozy Roblox rounded-cube marshmallow head (flat soft horizontal chin & cheeks — exact crop match!)
    head_mesh = add_sphere("Revva_Head", 1.0, (0, 0, 1.940), (1.0, 1.0, 1.0), segs=28, rings=22, mat=mat_skin)
    def sq_pow(val, p):
        return math.copysign(abs(val) ** p, val)

    for v in head_mesh.data.vertices:
        nx, ny, nz = v.co.x, v.co.y, v.co.z
        # Marshmallow cushion-rectangle superellipsoid (flat-ish horizontal chin + chubby soft lower cheeks!)
        px = sq_pow(nx, 0.54) * 0.308
        py = sq_pow(ny, 0.62) * 0.272
        pz = sq_pow(nz, 0.52) * 0.256
        v.co.x, v.co.y, v.co.z = px, py, pz
    head_mesh.data.update()
    head_mesh.data.materials.append(mat_face)  # slot 1 = Revva_Face

    # CRITICAL: Remove default spherical UVMap before creating crisp planar Face UVMap!
    while len(head_mesh.data.uv_layers) > 0:
        head_mesh.data.uv_layers.remove(head_mesh.data.uv_layers[0])
    uv_layer = head_mesh.data.uv_layers.new(name="UVMap")
    uv_layer.active = True
    uv_layer.active_render = True

    # Aligned planar Face UVs matching large winged eyes & slim wide glasses!
    for poly in head_mesh.data.polygons:
        c = poly.center
        if poly.normal.y < -0.35 and abs(c.x) < 0.298 and c.z > -0.242 and c.z < 0.236:
            poly.material_index = 1
        for li in poly.loop_indices:
            v = head_mesh.data.vertices[head_mesh.data.loops[li].vertex_index].co
            u = 0.5 + (v.x / 0.630)
            vv = 0.465 + ((v.z + 0.015) / 0.515)
            uv_layer.data[li].uv = (max(0.0, min(1.0, u)), max(0.0, min(1.0, vv)))
    bind_rigid(head_mesh, arm_obj, "Head")

    # Cute subtle ears tucked inside fluffy side hair curls
    ear_r = add_sphere("Ear_R", 0.048, (-0.305, 0.01, 1.915), (0.45, 0.8, 1.0), mat=mat_skin, segs=10, rings=8)
    ear_l = add_sphere("Ear_L", 0.048, (0.305, 0.01, 1.915), (0.45, 0.8, 1.0), mat=mat_skin, segs=10, rings=8)
    bind_rigid(ear_r, arm_obj, "Head")
    bind_rigid(ear_l, arm_obj, "Head")

    # --- REFINED SLIM ROUNDED-RECTANGULAR ESPRESSO GLASSES (Spans ~88% of cheek width — exact crop!) ---
    glasses_parts = []
    for side, suf in [(-1, "R"), (1, "L")]:
        cx = side * 0.118
        cz = 1.926
        rx = 0.104   # Wide chic frame filling visible face cleanly
        ry = 0.064   # Sleek neat wayfarer height
        rim_pts = []
        n_pts = 16
        for k in range(n_pts + 1):
            ang = (k / n_pts) * math.pi * 2
            ca, sa = math.cos(ang), math.sin(ang)
            sx = math.copysign(abs(ca) ** 0.58, ca) * rx * (1.0 - 0.05 * max(0.0, -sa))
            sz = math.copysign(abs(sa) ** 0.54, sa) * ry
            px = cx + sx
            pz = cz + sz
            py = -0.281 + ((px ** 2) * 0.16)
            rim_pts.append((px, py, pz))
        glasses_parts.append(add_curve_mesh(f"Glasses_Rim_{suf}", rim_pts, [0.0080] * len(rim_pts), mat_glasses, smooth_res=3))

        tx = side * 0.222
        arm_pts = [(tx, -0.272, cz + 0.020), (side * 0.310, -0.12, cz + 0.018), (side * 0.310, 0.04, cz + 0.008)]
        glasses_parts.append(add_curve_mesh(f"Glasses_Arm_{suf}", arm_pts, [0.0068, 0.0065, 0.0065], mat_glasses, smooth_res=3))

    glasses_parts.append(
        add_curve_mesh(
            "Glasses_Bridge",
            [(-0.018, -0.281, 1.946), (0.0, -0.284, 1.948), (0.018, -0.281, 1.946)],
            [0.0076, 0.0082, 0.0076],
            mat_glasses,
            smooth_res=3,
        )
    )
    glasses_merged = join_meshes(glasses_parts, "Rere_Glasses")
    bind_rigid(glasses_merged, arm_obj, "Head")

    # =====================================================================
    #  3. AAA SEAMLESS SCULPTED CURLY HAIR (Pass 2 — blender-skills hair-groom!)
    #     100% faithful to media_1797223356859_757e1b9a.jpg & Turnaround Sheet:
    #       Layer 1: ONE continuous velvet-smooth parted crown dome (ZERO stepped layers,
    #                ZERO pointed inverted-V peak -> exact soft blunt-rounded U forehead arch!)
    #                + flush blended feathered curtain-bang cheek-wings (« »)
    #       Layer 2: 3-wave interlocking plush front chest S-wave curl clusters with smooth
    #                tapered curled-in J-tips + soft rounded shoulder bells
    #       Layer 3: Continuous sculpted diagonal S-wave back waterfall (ZERO upper-back step,
    #                ZERO mid-back bumps, ZERO spiky saw-teeth!)
    # =====================================================================

    # --- 3A. UNIFIED VELVET-SMOOTH PARTED CROWN DOME (Single seamless BMesh dome — ZERO layered steps!) ---
    def build_sculpted_parted_crown():
        mesh = bpy.data.meshes.new("Hair_PartedCrown_Mesh")
        obj = bpy.data.objects.new("Hair_PartedCrown", mesh)
        bpy.context.collection.objects.link(obj)
        bm = bmesh.new()

        cx0, cy0, cz0 = 0.0, 0.048, 1.995
        n_lat = 30
        n_lon = 60
        rings = []

        for i in range(n_lat):
            t_lat = i / (n_lat - 1)
            theta = 0.030 + t_lat * (math.pi * 0.70)
            st = math.sin(theta)
            ct = math.cos(theta)

            row = []
            for j in range(n_lon):
                phi = (j / n_lon) * math.tau
                phi_s = math.atan2(math.sin(phi), math.cos(phi))

                nx = st * math.sin(phi)
                ny = -st * math.cos(phi)
                nz = ct

                # High plush egg-smooth single-dome silhouette matching media_1797223356859_757e1b9a.jpg!
                rx = 0.408
                # Match rear depth cleanly to BackCore (0.332 -> y_back = +0.380) so ZERO mushroom-cap overhang!
                ry = 0.358 if ny < 0.0 else 0.330
                rz = 0.382

                # Soft subtle lower-temple wave swell right around glasses/cheekbone level
                cheek_wave = 0.012 * math.exp(-(((t_lat - 0.62) / 0.16) ** 2)) * (abs(math.sin(phi)) ** 1.4)
                px = nx * (rx + cheek_wave)
                py = ny * ry
                pz = nz * rz

                # Smooth continuous center-part valley flowing from crown apex right down to blunt forehead arch!
                front_part_mask = max(0.0, min(1.0, (pz - 0.06) / 0.30)) * max(0.0, min(1.0, (-ny * 0.65 + 0.55)))
                part_dip = math.exp(-((px / 0.036) ** 2)) * 0.016 * front_part_mask
                pz -= part_dip
                py += part_dip * 0.45 * max(0.0, -ny)

                # Soft silky flowing strand ripples radiating gently away from the center part!
                flow_ang = abs(phi_s)
                ripple_mask = st * max(0.0, min(1.0, (t_lat - 0.08) / 0.24))
                ripple = (
                    0.0052 * math.cos(flow_ang * 12.0 - t_lat * 4.2)
                    + 0.0026 * math.cos(flow_ang * 22.0 + t_lat * 2.8)
                ) * ripple_mask
                px += nx * ripple
                py += ny * ripple

                # EXACT BLUNT-ROUNDED INVERTED-U FOREHEAD ARCH (∩ — ZERO pointy inverted-V peak!)
                world_z = cz0 + pz
                world_y = cy0 + py
                if world_y < -0.02:
                    ux = min(1.0, abs(px) / 0.258)
                    z_hair = 2.144 - 0.282 * (ux ** 2.55)
                    if world_z < z_hair + 0.022 and abs(px) < 0.275:
                        open_z = max(0.0, min(1.0, (z_hair + 0.022 - world_z) / 0.052))
                        open_x = max(0.0, min(1.0, (0.275 - abs(px)) / 0.050))
                        tuck = (open_z * open_x) ** 1.25
                        world_y = world_y * (1.0 - tuck) + (0.04) * tuck

                # Tuck lower rear edge gently inside BackCore below z=2.04 so dome blends with ZERO horizontal rim!
                if world_y > 0.06 and world_z < 2.04:
                    t_back = min(1.0, (2.04 - world_z) / 0.22)
                    world_y -= 0.055 * (t_back ** 1.5)
                    px *= (1.0 - 0.06 * (t_back ** 1.5))

                if world_z < 1.82 and world_y < 0.02:
                    t_low = min(1.0, (1.82 - world_z) / 0.20)
                    world_y = max(world_y, -0.06 + t_low * 0.14)

                row.append(bm.verts.new((cx0 + px, world_y, world_z)))
            rings.append(row)

        for i in range(n_lat - 1):
            r0 = rings[i]
            r1 = rings[i + 1]
            for j in range(n_lon):
                nj = (j + 1) % n_lon
                bm.faces.new((r0[j], r1[j], r1[nj], r0[nj]))

        top_apex = bm.verts.new((cx0, cy0, cz0 + 0.372))
        first_r = rings[0]
        for j in range(n_lon):
            nj = (j + 1) % n_lon
            bm.faces.new((top_apex, first_r[j], first_r[nj]))

        bm.faces.new(rings[-1])
        bm.normal_update()
        bm.to_mesh(mesh)
        bm.free()

        # FLOW-ALIGNED PARTED CROWN UVs: silky hair strands comb naturally OUTWARD from center part (x=0)!
        uvl = mesh.uv_layers.new(name="UVMap")
        uvl.active = True
        uvl.active_render = True
        for poly in mesh.polygons:
            poly.use_smooth = True
            for li in poly.loop_indices:
                v = mesh.vertices[mesh.loops[li].vertex_index].co
                lx = v.x - cx0
                ly = v.y - cy0
                lz = v.z - cz0
                flow_d = math.sqrt((abs(lx) * 1.15) ** 2 + max(0.0, 0.382 - lz) ** 2 + max(0.0, ly - 0.04) ** 2 * 0.55)
                vv = max(0.0, min(1.0, 1.0 - flow_d / 0.72))
                uu = (0.5 + math.atan2(ly - 0.01, abs(lx) + 0.09) / math.pi) * 2.2
                uvl.data[li].uv = (uu, vv)

        mesh.materials.append(mat_hair)
        return obj

    # --- 3B. FLUSH RAZOR-BLENDED CURTAIN-BANG CHEEK WINGS + DELICATE TEMPLE WISPS ---
    # Upper roots deeply flush inside dome -> ZERO protruding caterpillar bump at top forehead!
    crown_parts = [build_sculpted_parted_crown()]
    for side in (-1, 1):
        # 1. Flush Curtain-Bang Forehead-to-Cheek Wing (blends invisibly out of dome -> feathered cheek-wing!)
        crown_parts.append(
            sweep_fluted_hair_lock(
                f"BangCurtainInner_{side}",
                [
                    (side * 0.040, -0.140, 2.240),  # Deeply buried inside smooth dome!
                    (side * 0.115, -0.215, 2.172),  # Emerges invisibly tangent along upper brow curve!
                    (side * 0.188, -0.252, 2.092),  # Smoothly hugs outside eyebrow
                    (side * 0.268, -0.238, 1.968),  # Hugs tightly beside outer glasses rim!
                    (side * 0.358, -0.182, 1.868),  # Iconic soft feathered cheek-wing (« »)!
                    (side * 0.384, -0.146, 1.802),  # Smooth tapered wing tip blending down into curls!
                ],
                mat_hair,
                width_mid=0.092,
                thick_mid=0.028,
                width_root=0.22,
                width_tip=0.05,
                groove_depth=0.09,
                tilt_deg=side * -10,
                twist_deg=side * 8,
                n_samples=20,
                flute_ridges=3,
                ref_center=(0, 0.04, 1.98),
                root_tuck=0.055,
                z_radial_weight=1.0,
            )
        )
        # 2. Sleek Outer Layered Cheek-Wing Accent (subtle feathered temple step — zero top bump!)
        crown_parts.append(
            sweep_fluted_hair_lock(
                f"BangCurtainWing_{side}",
                [
                    (side * 0.180, -0.145, 2.230),  # Deeply buried inside dome!
                    (side * 0.285, -0.178, 2.110),
                    (side * 0.358, -0.148, 1.976),
                    (side * 0.404, -0.112, 1.856),  # Soft outer feathered temple wing!
                    (side * 0.388, -0.090, 1.768),
                ],
                mat_hair,
                width_mid=0.096,
                thick_mid=0.028,
                width_root=0.22,
                width_tip=0.06,
                groove_depth=0.08,
                tilt_deg=side * -6,
                twist_deg=side * 6,
                n_samples=18,
                flute_ridges=3,
                ref_center=(0, 0.04, 1.98),
                root_tuck=0.055,
                z_radial_weight=1.0,
            )
        )
        # 3. Delicate Airy Temple Micro-Wisp
        crown_parts.append(
            sweep_fluted_hair_lock(
                f"TempleWispA_{side}",
                [
                    (side * 0.205, -0.232, 2.148),
                    (side * 0.310, -0.214, 2.038),
                    (side * 0.386, -0.166, 1.936),
                    (side * 0.404, -0.144, 1.880),
                ],
                mat_hair,
                width_mid=0.020,
                thick_mid=0.014,
                width_root=0.38,
                width_tip=0.04,
                groove_depth=0.08,
                n_samples=12,
                flute_ridges=2,
                ref_center=(0, 0.04, 1.98),
                root_tuck=0.016,
                z_radial_weight=1.0,
            )
        )

    hair_head_merged = join_meshes(crown_parts, "Rere_HairCrown")
    bind_rigid(hair_head_merged, arm_obj, "Head")

    # --- 3C. LUSH 3-WAVE INTERLOCKING FRONT CHEST CURL CLUSTERS + SOFT SHOULDER BELL + SILKY TIPS ---
    for side, bone_name in [(-1, "HairFrontR"), (1, "HairFrontL")]:
        asym_x = 0.016 if side == 1 else 0.0
        asym_z = 0.010 if side == 1 else 0.0
        front_locks = [
            # 1. PRIMARY CHEST S-WAVE CURL (lush glossy velvet S-wave tapering cleanly to a soft inward J-curl!)
            sweep_fluted_hair_lock(
                f"{bone_name}_HeroChestWave",
                [
                    (side * 0.290, -0.108, 2.045),
                    (side * 0.340, -0.160, 1.870),
                    (side * 0.326, -0.205, 1.712),
                    (side * 0.258, -0.244, 1.560),
                    (side * (0.316 + asym_x), -0.264, 1.404),
                    (side * (0.262 + asym_x * 0.5), -0.254, 1.258),
                    (side * 0.210, -0.238, 1.162 + asym_z),
                    (side * 0.172, -0.228, 1.168 + asym_z),
                ],
                mat_hair,
                width_mid=0.162,
                thick_mid=0.084,
                width_root=0.52,
                width_tip=0.04,
                groove_depth=0.16,
                twist_deg=side * 26.0,
                tilt_deg=side * -12.0,
                n_samples=26,
                flute_ridges=4,
                ref_center=(0, 0.02, 1.56),
                root_tuck=0.026,
            ),
            # 2. INNER COLLARBONE COMPANION WAVE (nested snugly on inner chest side -> rich fluffy multi-curl volume!)
            sweep_fluted_hair_lock(
                f"{bone_name}_InnerChestWave",
                [
                    (side * 0.268, -0.125, 1.985),
                    (side * 0.292, -0.184, 1.805),
                    (side * 0.236, -0.230, 1.648),
                    (side * 0.280, -0.252, 1.495),
                    (side * 0.232, -0.250, 1.345),
                    (side * 0.248, -0.238, 1.228 - asym_z),
                    (side * 0.208, -0.225, 1.182 - asym_z),
                ],
                mat_hair,
                width_mid=0.114,
                thick_mid=0.064,
                width_root=0.46,
                width_tip=0.04,
                groove_depth=0.14,
                twist_deg=side * 32.0,
                tilt_deg=side * -14.0,
                n_samples=22,
                flute_ridges=3,
                ref_center=(0, 0.02, 1.54),
                root_tuck=0.024,
            ),
            # 3. INTERLOCKING OUTER-FRONT CHEST WAVE (plush sculpted outer wave contour!)
            sweep_fluted_hair_lock(
                f"{bone_name}_OuterChestWave",
                [
                    (side * 0.330, -0.092, 2.025),
                    (side * 0.378, -0.132, 1.845),
                    (side * 0.376, -0.182, 1.682),
                    (side * 0.314, -0.226, 1.534),
                    (side * (0.372 + asym_x * 0.5), -0.244, 1.380),
                    (side * 0.324, -0.234, 1.246),
                    (side * 0.264, -0.220, 1.188),
                ],
                mat_hair,
                width_mid=0.132,
                thick_mid=0.070,
                width_root=0.48,
                width_tip=0.04,
                groove_depth=0.15,
                twist_deg=side * 32.0,
                tilt_deg=side * -6.0,
                n_samples=24,
                flute_ridges=3,
                ref_center=(0, 0.02, 1.56),
                root_tuck=0.026,
            ),
            # 4. SOFT ROUNDED SHOULDER BELL WAVE (smooth cohesive side contour flowing softly down beside sleeve!)
            sweep_fluted_hair_lock(
                f"{bone_name}_OuterShoulderBell",
                [
                    (side * 0.348, -0.025, 2.040),
                    (side * 0.402, -0.040, 1.868),
                    (side * 0.384, -0.048, 1.745),
                    (side * 0.436, -0.052, 1.622),
                    (side * 0.418, -0.068, 1.505),
                    (side * 0.362, -0.085, 1.415),
                ],
                mat_hair,
                width_mid=0.132,
                thick_mid=0.064,
                width_root=0.48,
                width_tip=0.05,
                groove_depth=0.14,
                twist_deg=side * 16.0,
                n_samples=20,
                flute_ridges=3,
                ref_center=(0, 0.04, 1.72),
                root_tuck=0.032,
            ),
            # 5. SLEEK SIDE-TO-BACK CONTINUOUS WAVE BRIDGE (smooth cohesive side turnaround silhouette!)
            sweep_fluted_hair_lock(
                f"{bone_name}_SideBackBridge",
                [
                    (side * 0.342,  0.075, 2.065),
                    (side * 0.398,  0.095, 1.858),
                    (side * 0.388,  0.132, 1.655),
                    (side * 0.402,  0.118, 1.460),
                    (side * 0.364,  0.135, 1.280),
                    (side * 0.306,  0.120, 1.172),
                ],
                mat_hair,
                width_mid=0.172,
                thick_mid=0.078,
                width_root=0.52,
                width_tip=0.08,
                groove_depth=0.12,
                twist_deg=side * 14.0,
                n_samples=20,
                flute_ridges=3,
                ref_center=(0, 0.06, 1.60),
                root_tuck=0.038,
            ),
            # 6. SCULPTED PLAYFUL INNER LAPEL CURL (hugs lapel naturally matching reference right-chest C-loop!)
            sweep_fluted_hair_lock(
                f"{bone_name}_AiryInnerLoop",
                (
                    [
                        (0.258, -0.236, 1.595),
                        (0.206, -0.264, 1.495),
                        (0.174, -0.272, 1.402),
                        (0.196, -0.268, 1.322),
                        (0.242, -0.256, 1.298),
                    ]
                    if side == 1
                    else [
                        (-0.256, -0.234, 1.595),
                        (-0.216, -0.262, 1.482),
                        (-0.196, -0.268, 1.374),
                        (-0.220, -0.260, 1.278),
                        (-0.190, -0.246, 1.226),
                    ]
                ),
                mat_hair,
                width_mid=0.052,
                thick_mid=0.032,
                width_root=0.58,
                width_tip=0.04,
                groove_depth=0.11,
                twist_deg=side * 34.0,
                n_samples=16,
                flute_ridges=2,
                ref_center=(0, 0.02, 1.44),
                root_tuck=0.014,
            ),
            # 7. SCULPTED OUTER CHEST RINGLET (graceful outer lower chest curve!)
            sweep_fluted_hair_lock(
                f"{bone_name}_AiryOuterRinglet",
                [
                    (side * 0.344, -0.218, 1.535),
                    (side * 0.392, -0.240, 1.414),
                    (side * 0.398, -0.236, 1.304),
                    (side * 0.358, -0.228, 1.228),
                    (side * 0.314, -0.222, 1.244),
                ],
                mat_hair,
                width_mid=0.052,
                thick_mid=0.032,
                width_root=0.56,
                width_tip=0.04,
                groove_depth=0.11,
                twist_deg=side * 32.0,
                n_samples=16,
                flute_ridges=2,
                ref_center=(0, 0.02, 1.39),
                root_tuck=0.014,
            ),
            # 8. SOFT SHOULDER-RESTING CURL WISP (tucked softly along outer sleeve bell!)
            sweep_fluted_hair_lock(
                f"{bone_name}_ShoulderBellWisp",
                [
                    (side * 0.395, -0.048, 1.745),
                    (side * 0.440, -0.052, 1.648),
                    (side * 0.454, -0.056, 1.578),
                    (side * 0.434, -0.058, 1.542),
                ],
                mat_hair,
                width_mid=0.040,
                thick_mid=0.026,
                width_root=0.50,
                width_tip=0.04,
                groove_depth=0.10,
                n_samples=12,
                flute_ridges=2,
                ref_center=(0, 0.04, 1.66),
                root_tuck=0.012,
            ),
        ]
        merged = join_meshes(front_locks, f"Rere_{bone_name}")
        bind_smooth_z_blend(merged, arm_obj, bone_name, "Head", 1.56, 1.88)

    # --- 3D. CONTINUOUS SCULPTED DIAGONAL S-WAVE BACK WATERFALL (ZERO upper-back step, ZERO mid-back bumps!) ---
    def build_curly_back_core():
        mesh = bpy.data.meshes.new("Hair_BackCore_Mesh")
        obj = bpy.data.objects.new("Hair_BackCore", mesh)
        bpy.context.collection.objects.link(obj)
        bm = bmesh.new()

        n_rings = 40
        n_segs = 52
        ring_verts = []
        for r_i in range(n_rings):
            t = r_i / (n_rings - 1)  # 0 = soft plush U-hem (1.08), 1 = flush dome transition (2.335)
            z_base = 1.08 + t * 1.255

            top_env = math.sin(min(1.0, (1.0 - t) / 0.30) * math.pi * 0.5)
            bot_env = math.sin(min(1.0, t / 0.24) * math.pi * 0.5)
            env = top_env * bot_env
            wave_fade = max(0.0, min(1.0, (0.72 - t) / 0.38)) ** 1.5

            wave_w = 0.034 * math.sin(t * math.pi * 3.4) * env * wave_fade
            rx_base = (0.04 + 0.376 * env) + wave_w
            ry_base = (0.025 + 0.184 * env) + 0.024 * math.sin(t * math.pi * 3.0) * env * wave_fade

            # Tangentially matches PartedCrown rear surface (y_back ≈ +0.380 at z=2.04) -> ZERO horizontal rim!
            top_pull = (max(0.0, (t - 0.56) / 0.44) ** 1.65) * 0.145
            hem_curl = (max(0.0, (0.20 - t) / 0.20) ** 1.6) * 0.050
            cy_wave = 0.204 + 0.038 * math.sin((1.0 - t) * math.pi * 2.8 - 0.22) * env * wave_fade - top_pull - hem_curl

            rv = []
            for s_i in range(n_segs):
                ang = (s_i / n_segs) * math.tau
                back_mask = max(0.0, -math.cos(ang) * 0.5 + 0.5)
                wave_phase = math.sin(t * math.pi * 3.3) * 1.50
                flute = (
                    0.028 * math.cos(ang * 5.0 + wave_phase)
                    + 0.015 * math.cos(ang * 9.0 - wave_phase * 0.85)
                    + 0.006 * math.cos(ang * 15.0 + wave_phase * 1.2)
                ) * back_mask * env * wave_fade

                rx = rx_base + flute
                ry = ry_base + flute * 0.85
                vx = math.sin(ang) * rx
                vy = cy_wave - math.cos(ang) * ry
                if vy < 0.09 and t < 0.72:
                    vy = 0.09 + (vy - 0.09) * 0.20
                hem_scallop = (1.0 - t) ** 2.6 * (0.025 * math.cos(ang * 5.0 + 0.4) * back_mask)
                u_hem_lift = ((1.0 - t) ** 2.2) * (0.145 * (abs(math.sin(ang)) ** 1.7)) + hem_scallop
                vz = z_base + u_hem_lift
                rv.append(bm.verts.new((vx, vy, vz)))
            ring_verts.append(rv)

        for r_i in range(n_rings - 1):
            r0 = ring_verts[r_i]
            r1 = ring_verts[r_i + 1]
            for s_i in range(n_segs):
                ns = (s_i + 1) % n_segs
                bm.faces.new((r0[s_i], r0[ns], r1[ns], r1[s_i]))

        bm.faces.new(list(reversed(ring_verts[0])))
        bm.faces.new(ring_verts[-1])
        bm.normal_update()
        bm.to_mesh(mesh)
        bm.free()

        uvl = mesh.uv_layers.new(name="UVMap")
        uvl.active = True
        uvl.active_render = True
        for poly in mesh.polygons:
            poly.use_smooth = True
            for li in poly.loop_indices:
                v = mesh.vertices[mesh.loops[li].vertex_index].co
                ang = math.atan2(v.x, -(v.y - 0.19))
                u = (0.5 + ang / math.tau) * 3.0
                vv = (v.z - 1.08) / 1.22
                uvl.data[li].uv = (u, max(0.0, min(1.0, vv)))

        mesh.materials.append(mat_hair)
        return obj

    back_parts = [build_curly_back_core()]

    # 4 Subtle Lower-Hem Sculpted Wave Accents framing the bottom U-hem (deeply tucked roots -> ZERO poking nubs!)
    for idx, (bx, end_z) in enumerate([(-0.25, 1.24), (-0.11, 1.15), (0.11, 1.15), (0.25, 1.24)]):
        sw = 1 if bx >= 0 else -1
        y_arch = 1.0 - (abs(bx) / 0.42) ** 2 * 0.28
        back_parts.append(
            sweep_fluted_hair_lock(
                f"HairBackAccent_{idx}",
                [
                    (bx * 0.65, 0.20 * y_arch, 1.72),
                    (bx * 0.88, 0.32 * y_arch, 1.50),
                    (bx * 0.84, 0.31 * y_arch, 1.32),
                    (bx * 0.72 - sw * 0.022, 0.24 * y_arch, end_z),
                ],
                mat_hair,
                width_mid=0.145,
                thick_mid=0.046,
                width_root=0.30,
                width_tip=0.08,
                groove_depth=0.10,
                twist_deg=sw * 16.0,
                n_samples=16,
                flute_ridges=3,
                ref_center=(0, 0.04, 1.48),
                curl_turns=0.75,
                curl_amp_x=sw * 0.018,
                curl_amp_y=0.014,
                curl_phase=idx * 1.1,
                root_tuck=0.068,
            )
        )

    hair_back_merged = join_meshes(back_parts, "Rere_HairBack")
    vg_h = hair_back_merged.vertex_groups.new(name="Head")
    vg_b1 = hair_back_merged.vertex_groups.new(name="HairBack1")
    vg_b2 = hair_back_merged.vertex_groups.new(name="HairBack2")
    for v in hair_back_merged.data.vertices:
        z = (hair_back_merged.matrix_world @ v.co).z
        if z >= 1.98:
            vg_h.add([v.index], 1.0, 'REPLACE')
        elif z >= 1.64:
            t = (z - 1.64) / (1.98 - 1.64)
            s = t * t * (3.0 - 2.0 * t)
            vg_h.add([v.index], s, 'REPLACE')
            vg_b1.add([v.index], 1.0 - s, 'REPLACE')
        elif z >= 1.30:
            t = (z - 1.30) / (1.64 - 1.30)
            s = t * t * (3.0 - 2.0 * t)
            vg_b1.add([v.index], s, 'REPLACE')
            vg_b2.add([v.index], 1.0 - s, 'REPLACE')
        else:
            vg_b2.add([v.index], 1.0, 'REPLACE')
    mod_hb = hair_back_merged.modifiers.new("Armature", 'ARMATURE')
    mod_hb.object = arm_obj
    hair_back_merged.parent = arm_obj

    # =====================================================================
    #  4. TAILORED ORGANIC FEMININE TORSO + BUTTER-CREAM LINEN GRAPHIC SHIRT
    # =====================================================================
    # Fitted white scoop-neck tee (smooth natural waist & shoulder taper!)
    torso_tee = create_lathed_mesh(
        "Rere_WhiteTee",
        [
            (0, 0.01, 0.96, 0.26, 0.17),
            (0, 0.01, 1.08, 0.23, 0.155),
            (0, 0.00, 1.22, 0.22, 0.15),   # Natural tapered waist
            (0, -0.02, 1.38, 0.255, 0.175),  # Soft feminine bust silhouette
            (0, -0.01, 1.52, 0.25, 0.155),
            (0, 0.00, 1.61, 0.18, 0.125),  # Smooth sloped shoulder transition
        ],
        segs=22,
        mat=mat_tee,
    )
    bind_smooth_z_blend(torso_tee, arm_obj, "Spine", "Chest", 1.12, 1.46)

    # Draped open butter-cream linen overshirt (left flap, right flap, back panel & collar)
    # Build as curved custom garment shells hugging the torso organically!
    def build_shirt_shell(name, angle_start_deg, angle_end_deg, mat_use, u_range=(0.0, 1.0)):
        mesh = bpy.data.meshes.new(name + "_Mesh")
        obj = bpy.data.objects.new(name, mesh)
        bpy.context.collection.objects.link(obj)
        bm = bmesh.new()
        profile = [
            (0.92, 0.340, 0.258),  # Relaxed flared open hem clearing jeans cleanly in all poses!
            (1.05, 0.312, 0.228),
            (1.22, 0.282, 0.202),
            (1.40, 0.295, 0.208),
            (1.54, 0.290, 0.188),
            (1.62, 0.215, 0.145),
        ]
        n_ang = 12
        grid = []
        for z, rx, ry in profile:
            row = []
            for i in range(n_ang + 1):
                a = math.radians(angle_start_deg + (angle_end_deg - angle_start_deg) * (i / n_ang))
                x = math.sin(a) * rx
                y = -math.cos(a) * ry
                row.append(bm.verts.new((x, y, z)))
            grid.append(row)

        for r in range(len(grid) - 1):
            for c in range(n_ang):
                bm.faces.new((grid[r][c], grid[r][c + 1], grid[r + 1][c + 1], grid[r + 1][c]))

        bm.normal_update()
        bm.to_mesh(mesh)
        bm.free()

        # Solidify slightly for crisp fabric thickness!
        sol = obj.modifiers.new("Solidify", 'SOLIDIFY')
        sol.thickness = 0.022
        sol.offset = 1.0
        bpy.context.view_layer.objects.active = obj
        obj.select_set(True)
        bpy.ops.object.modifier_apply(modifier=sol.name)
        obj.select_set(False)

        uv_layer = obj.data.uv_layers.new(name="UVMap")
        u0, u1 = u_range
        for poly in obj.data.polygons:
            poly.use_smooth = True
            for li in poly.loop_indices:
                v = obj.data.vertices[obj.data.loops[li].vertex_index].co
                vv = (v.z - 0.89) / (1.62 - 0.89)
                ang = math.degrees(math.atan2(v.x, -v.y))
                # Normalize angle across panel span
                t_a = (ang - angle_start_deg) / max(0.01, (angle_end_deg - angle_start_deg))
                u = u0 + max(0.0, min(1.0, t_a)) * (u1 - u0)
                uv_layer.data[li].uv = (u, max(0.0, min(1.0, vv)))

        obj.data.materials.append(mat_use)
        return obj

    # Open front right flap (-115° to -22°), left flap (+22° to +115°), and smooth back wrap!
    flap_r = build_shirt_shell("Shirt_FlapR", -115, -22, mat_shirt, (0.02, 0.47))
    flap_l = build_shirt_shell("Shirt_FlapL", 22, 115, mat_shirt, (0.53, 0.98))
    shirt_back = build_shirt_shell("Shirt_Back", 112, 248, mat_shirt_solid, (0.0, 1.0))

    # Soft folded shirt collar wings
    collar_r = add_curve_mesh("Collar_R", [(-0.08, 0.08, 1.63), (-0.16, -0.02, 1.62), (-0.14, -0.14, 1.59)], [0.032, 0.036, 0.026], mat_shirt_solid, smooth_res=4)
    collar_l = add_curve_mesh("Collar_L", [(0.08, 0.08, 1.63),  (0.16, -0.02, 1.62),  (0.14, -0.14, 1.59)],  [0.032, 0.036, 0.026], mat_shirt_solid, smooth_res=4)

    shirt_merged = join_meshes([flap_r, flap_l, shirt_back, collar_r, collar_l], "Rere_Overshirt")
    bind_smooth_z_blend(shirt_merged, arm_obj, "Spine", "Chest", 1.06, 1.48)

    # =====================================================================
    #  5. RELAXED SLOPED ARMS + ZERO-PINCH SLEEVES + SCULPTED HANDS + ACCESSORIES!
    # =====================================================================
    def build_arm(side, suf):
        sx = side * 0.34
        # Soft draped short sleeve with rounded cap centered on shoulder pivot (ZERO shoulder spikes!)
        sleeve = create_lathed_mesh(
            f"Sleeve_{suf}",
            [
                (sx + side * 0.03, 0, 1.27, 0.132, 0.130),  # Relaxed wide short-sleeve cuff
                (sx + side * 0.02, 0, 1.39, 0.125, 0.124),
                (sx,               0, 1.49, 0.114, 0.114),
                (sx - side * 0.03, 0, 1.545, 0.098, 0.098),
                (sx - side * 0.06, 0, 1.565, 0.068, 0.072),  # Soft rounded shoulder blend!
            ],
            segs=16,
            mat=mat_shirt_solid,
        )
        # Smooth skin blend across shoulder joint so lifting arms folds softly with ZERO pointed horns!
        bind_smooth_z_blend(sleeve, arm_obj, f"UpperArm{suf}", "Chest", 1.44, 1.56)

        # Smooth tapered skin upper arm + seamless rounded elbow joint + forearm
        u_arm = add_capsule_limb(f"UpperArm_{suf}", (sx, 0, 1.50), (side * 0.37, 0, 1.185), 0.080, 0.071, segs=14, mat=mat_skin)
        bind_rigid(u_arm, arm_obj, f"UpperArm{suf}")

        l_arm_body = add_capsule_limb(f"LowerArmBody_{suf}", (side * 0.37, 0, 1.225), (side * 0.37, 0, 0.90), 0.070, 0.055, segs=14, mat=mat_skin)
        elbow_cap = add_sphere(f"ElbowCap_{suf}", 0.068, (side * 0.37, 0, 1.22), (1.0, 1.0, 1.0), mat=mat_skin, segs=12, rings=8)
        l_arm = join_meshes([l_arm_body, elbow_cap], f"LowerArm_{suf}")
        bind_rigid(l_arm, arm_obj, f"LowerArm{suf}")

        # Wrist accessories matching Photos 1–3!
        wx = side * 0.37
        if suf == "L":
            # Silver metal wristwatch + delicate silver chain bracelet!
            w_band = create_lathed_mesh(
                "Watch_Band",
                [(wx, 0, 0.945, 0.065, 0.065), (wx, 0, 0.985, 0.065, 0.065)],
                segs=14,
                mat=mat_silver,
            )
            w_dial = add_sphere("Watch_Dial", 0.035, (wx + 0.056, -0.01, 0.965), (0.45, 1.0, 1.0), mat=mat_silver, segs=12, rings=8)
            watch_m = join_meshes([w_band, w_dial], "Rere_Watch")
            bind_rigid(watch_m, arm_obj, "LowerArmL")
        else:
            # Silver charm beaded bracelet + thin black hair-tie above it (exact match to Photos 2 & 3!)
            acc = []
            for bi in range(10):
                a = (bi / 10) * math.pi * 2
                acc.append(add_sphere(f"Bead_{bi}", 0.014, (wx + math.cos(a) * 0.063, math.sin(a) * 0.063, 0.955), mat=mat_silver, segs=8, rings=6))
            tie = create_lathed_mesh(
                "HairTie",
                [(wx, 0, 0.988, 0.062, 0.062), (wx, 0, 1.002, 0.062, 0.062)],
                segs=14,
                mat=mat_hairtie,
            )
            acc.append(tie)
            brac_m = join_meshes(acc, "Rere_Bracelet")
            bind_rigid(brac_m, arm_obj, "LowerArmR")

        # Cute sculpted chibi hand (smooth organic lofted hand + tucked thumb — NO snowman spheres!)
        hand_body = create_lathed_mesh(
            f"HandBody_{suf}",
            [
                (wx, -0.006, 0.775, 0.036, 0.022),  # Soft rounded fingertip curve
                (wx, -0.008, 0.815, 0.054, 0.034),
                (wx, -0.002, 0.862, 0.058, 0.042),  # Full cute palm
                (wx,  0.000, 0.910, 0.046, 0.044),  # Seamless wrist join
            ],
            segs=14,
            mat=mat_skin,
        )
        thumb = add_capsule_limb(
            f"Thumb_{suf}",
            (wx - side * 0.042, -0.010, 0.880),
            (wx - side * 0.058, -0.024, 0.822),
            0.022,
            0.017,
            segs=10,
            mat=mat_skin,
        )
        hand_normal = join_meshes([hand_body, thumb], f"Hand{suf}_Normal")
        bind_rigid(hand_normal, arm_obj, f"Hand{suf}")

        # 🥺 Adorable Cute Tucked Fist (exact Photo 2 pose!)
        f_fist = add_sphere(f"FistBody_{suf}", 0.062, (wx, -0.008, 0.858), (0.95, 0.84, 0.92), mat=mat_skin, segs=12, rings=10)
        f_th = add_capsule_limb(
            f"FistThumb_{suf}",
            (wx - side * 0.044, -0.020, 0.885),
            (wx - side * 0.015, -0.052, 0.848),
            0.021,
            0.018,
            segs=8,
            mat=mat_skin,
        )
        hand_fist = join_meshes([f_fist, f_th], f"Hand{suf}_Fist")
        bind_rigid(hand_fist, arm_obj, f"Hand{suf}")

        # Expressive Posed Hand Variants (toggled cleanly in Three.js!)
        if suf == "R":
            # ✌️ Peace Sign Hand (crisp spread V-fingers!)
            p_palm = add_sphere("P_Palm", 0.060, (wx, 0, 0.865), (0.86, 0.68, 0.92), mat=mat_skin, segs=12, rings=8)
            p_f1 = add_capsule_limb("P_F1", (wx - 0.020, -0.008, 0.842), (wx - 0.058, -0.012, 0.708), 0.021, 0.015, segs=10, mat=mat_skin)
            p_f2 = add_capsule_limb("P_F2", (wx + 0.020, -0.008, 0.842), (wx + 0.056, -0.012, 0.712), 0.021, 0.015, segs=10, mat=mat_skin)
            p_th = add_sphere("P_Th", 0.026, (wx + 0.030, -0.028, 0.845), (0.88, 0.75, 1.10), mat=mat_skin, segs=8, rings=6)
            hand_peace = join_meshes([p_palm, p_f1, p_f2, p_th], "HandR_Peace")
            bind_rigid(hand_peace, arm_obj, "HandR")

        # 🤘 Rock-On Hand (Photo 1!) on BOTH hands!
        r_palm = add_sphere(f"R_Palm_{suf}", 0.060, (wx, 0, 0.865), (0.86, 0.68, 0.92), mat=mat_skin, segs=12, rings=8)
        r_idx = add_capsule_limb(f"R_Idx_{suf}", (wx - side * 0.036, -0.008, 0.842), (wx - side * 0.064, -0.012, 0.712), 0.020, 0.014, segs=10, mat=mat_skin)
        r_pnk = add_capsule_limb(f"R_Pnk_{suf}", (wx + side * 0.036, -0.008, 0.842), (wx + side * 0.066, -0.012, 0.722), 0.018, 0.013, segs=10, mat=mat_skin)
        r_th = add_capsule_limb(f"R_Th_{suf}", (wx - side * 0.044, -0.015, 0.865), (wx - side * 0.115, -0.020, 0.822), 0.021, 0.015, segs=10, mat=mat_skin)
        hand_rock = join_meshes([r_palm, r_idx, r_pnk, r_th], f"Hand{suf}_Rock")
        bind_rigid(hand_rock, arm_obj, f"Hand{suf}")

    build_arm(-1, "R")
    build_arm(1, "L")

    # =====================================================================
    #  6. FLARED VINTAGE WASHED WIDE-LEG JEANS + ICONIC YELLOW/PINK 3-STRIPE SNEAKERS!
    # =====================================================================
    # Seamless sculpted high-waisted jeans pelvis + cute silver button!
    jeans_hips_body = create_lathed_mesh(
        "Rere_JeansHipsBody",
        [
            (0, 0.005, 0.86, 0.258, 0.175),  # Tucks smoothly inside top of jeans legs!
            (0, 0.005, 0.96, 0.278, 0.188),
            (0, 0.005, 1.03, 0.252, 0.168),
            (0, 0.005, 1.06, 0.246, 0.164),  # Clean high waistband
        ],
        segs=18,
        mat=mat_jeans_waist,
    )
    jeans_btn = add_sphere("Jeans_Btn", 0.017, (0, -0.166, 1.032), (1.0, 0.45, 1.0), mat=mat_silver, segs=10, rings=8)
    jeans_hips = join_meshes([jeans_hips_body, jeans_btn], "Rere_JeansHips")
    bind_rigid(jeans_hips, arm_obj, "Hips")

    def build_leg_and_sneaker(side, suf):
        lx = side * 0.162
        # Seamless smooth wide-leg flared jeans cylinder (hem raised slightly so iconic sneakers pop!)
        leg_jeans = create_lathed_mesh(
            f"Rere_JeansLeg_{suf}",
            [
                (lx, 0.0, 0.152, 0.174, 0.180),  # Wide flared retro hem cuff!
                (lx, 0.0, 0.25,  0.168, 0.174),
                (lx, 0.0, 0.44,  0.154, 0.160),  # Relaxed wide knee
                (lx, 0.0, 0.66,  0.156, 0.166),
                (lx, 0.0, 0.87,  0.162, 0.172),
                (lx, 0.0, 0.98,  0.152, 0.162),  # Blends seamlessly into Rere_JeansHips!
            ],
            segs=18,
            mat=mat_jeans,
        )
        bind_smooth_z_blend(leg_jeans, arm_obj, f"LowerLeg{suf}", f"UpperLeg{suf}", 0.44, 0.66)

        # --- ICONIC BUTTER-YELLOW & HOT-PINK 3-STRIPE RETRO SNEAKER (Exact Match to Photos 2 & 3!) ---
        shoe_parts = []
        sole = create_lathed_mesh(
            f"Shoe_Sole_{suf}",
            [
                (lx, -0.060, 0.005, 0.118, 0.198),
                (lx, -0.060, 0.048, 0.122, 0.205),
            ],
            segs=16,
            mat=mat_shoe_sole,
        )
        shoe_parts.append(sole)

        # Butter-yellow sporty low-top upper
        upper = add_sphere(f"Shoe_Upper_{suf}", 0.125, (lx, -0.050, 0.090), (0.94, 1.56, 0.68), mat=mat_shoe_yellow, segs=16, rings=10)
        for v in upper.data.vertices:
            if v.co.z < -0.044:
                v.co.z = -0.044
        upper.data.update()
        shoe_parts.append(upper)

        # Soft blush-pink suede T-toe cap overlay at front!
        toe = add_sphere(f"Shoe_Toe_{suf}", 0.112, (lx, -0.145, 0.074), (0.92, 0.98, 0.48), mat=mat_shoe_toe, segs=12, rings=8)
        for v in toe.data.vertices:
            if v.co.z < -0.028:
                v.co.z = -0.028
        toe.data.update()
        shoe_parts.append(toe)

        # THREE CRISP HOT-PINK ADIDAS-STYLE STRIPES on outer & inner flanks!
        for flank in (-1, 1):
            fx = lx + flank * 0.116
            for si, dy in enumerate([-0.055, -0.005, 0.045]):
                stripe_pts = [
                    (fx, -0.050 + dy - 0.015, 0.052),
                    (fx + flank * 0.004, -0.050 + dy, 0.088),
                    (fx - flank * 0.006, -0.050 + dy + 0.018, 0.120),
                ]
                shoe_parts.append(add_curve_mesh(f"Stripe_{suf}_{flank}_{si}", stripe_pts, [0.0135, 0.0135, 0.0125], mat_shoe_pink, smooth_res=3))

        # Cute cream shoelaces across instep
        for ly, lz in [(-0.088, 0.130), (-0.122, 0.115)]:
            shoe_parts.append(add_curve_mesh(f"Lace_{suf}_{ly}", [(lx - 0.045, ly, lz), (lx, ly - 0.008, lz + 0.008), (lx + 0.045, ly, lz)], [0.009] * 3, mat_shoe_sole, smooth_res=3))

        # Hot-pink heel tab
        heel = add_sphere(f"Shoe_Heel_{suf}", 0.056, (lx, 0.130, 0.106), (1.15, 0.42, 0.72), mat=mat_shoe_pink, segs=10, rings=8)
        shoe_parts.append(heel)

        sneaker_m = join_meshes(shoe_parts, f"Rere_Sneaker_{suf}")
        bind_rigid(sneaker_m, arm_obj, f"Foot{suf}")

    build_leg_and_sneaker(-1, "R")
    build_leg_and_sneaker(1, "L")

    # =====================================================================
    #  7. FLUID, NATURAL, EXPRESSIVE ANIMATIONS (13 ACTIONS — VERIFIED AXES!)
    #  Axis Guide (all bones aligned with local +Z = Forward -Y_world):
    #    Upward bones (Hips/Spine/Chest/Head):
    #      +X = nod forward (chin down), +Y = turn Right (-X), +Z = tilt Right (-X)
    #    Downward limbs (Arms/Legs/Hair):
    #      +X = swing FORWARD (-Y_world), -X = swing BACKWARD (+Y_world)
    #      -Z = swing toward her RIGHT (-X_world), +Z = swing toward her LEFT (+X_world)
    # =====================================================================
    arm_obj.animation_data_create()
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode='POSE')

    def start_act(name):
        reset_all_pose_bones(arm_obj)
        act = bpy.data.actions.new(name=name)
        arm_obj.animation_data.action = act

    # --- 1. IDLE (Relaxed natural feminine contrapposto stance — warm & approachable!) ---
    start_act("Idle")
    for f, b, sway in [(1, 0.0, -1), (30, 1.0, 1), (60, 0.0, -1)]:
        set_pose_loc(arm_obj, "Hips", (sway * 0.016, 0, b * 0.015), f)
        set_pose_rot(arm_obj, "Hips", (0, -3 + sway * 1.5, 3), f)
        set_pose_rot(arm_obj, "Spine", (2 + b * 1.2, 2 - sway * 1.0, -2), f)
        set_pose_rot(arm_obj, "Chest", (-1 + b * 1.5, 0, -2), f)
        set_pose_rot(arm_obj, "Head", (3 - b * 1.2, 2 + sway * 2.0, 4 + sway * 1.5), f)
        # Relaxed arms hanging naturally with gentle outward drape & soft forward elbow bend!
        set_pose_rot(arm_obj, "UpperArmR", (4, 0, -9 - b * 1.5), f)
        set_pose_rot(arm_obj, "LowerArmR", (16 + b * 3, 0, 5), f)
        set_pose_rot(arm_obj, "UpperArmL", (6, 0, 10 + b * 1.5), f)
        set_pose_rot(arm_obj, "LowerArmL", (18 + b * 3, 0, -5), f)
        # Soft contrapposto legs
        set_pose_rot(arm_obj, "UpperLegR", (-3, 0, -3), f)
        set_pose_rot(arm_obj, "LowerLegR", (-4, 0, 0), f)
        set_pose_rot(arm_obj, "UpperLegL", (7, 0, 6), f)
        set_pose_rot(arm_obj, "LowerLegL", (-9, 0, 0), f)
        # Gentle living hair sway
        set_pose_rot(arm_obj, "HairBack1", (-3 - b * 2.5, 0, sway * 2.0), f)
        set_pose_rot(arm_obj, "HairBack2", (-4 - b * 3.0, 0, sway * 3.0), f)
        set_pose_rot(arm_obj, "HairFrontR", (-b * 1.5, 0, -2 + sway * 1.5), f)
        set_pose_rot(arm_obj, "HairFrontL", (-b * 1.5, 0, 2 + sway * 1.5), f)
    push_action_to_nla(arm_obj, "Idle", 60)

    # --- 2. WALK (Breezy natural feminine stride with hip sway, knee bend & hair bounce!) ---
    start_act("Walk")
    # Values: ulr, llr (knee<=0), fr, ull, lll (knee<=0), fl, uar, lar (>=0), ual, lal (>=0), bob, hip_y, chest_y
    walk_frames = [
        (1,  +26, -12, +8,  -22, -16, -6,  -20, +18, +22, +14, +0.015, +6,  -5),
        (7,   +4, -26, +12,  +4,  -6,  0,   -4, +14,  +4, +16, +0.055, +2,   0),
        (13, -22, -16, -6,  +26, -12, +8,  +22, +14, -20, +18, +0.015, -6,  +5),
        (19,  +4,  -6,  0,   +4, -26, +12,  +4, +16,  -4, +14, +0.055, -2,   0),
        (25, +26, -12, +8,  -22, -16, -6,  -20, +18, +22, +14, +0.015, +6,  -5),
    ]
    for f, ulr, llr, fr, ull, lll, fl, uar, lar, ual, lal, bob, hip_y, chest_y in walk_frames:
        set_pose_loc(arm_obj, "Hips", (hip_y * 0.003, 0, bob), f)
        set_pose_rot(arm_obj, "Hips", (2, hip_y, hip_y * 0.55), f)
        set_pose_rot(arm_obj, "Spine", (3, chest_y * 0.6, -hip_y * 0.35), f)
        set_pose_rot(arm_obj, "Chest", (2, chest_y, -hip_y * 0.25), f)
        set_pose_rot(arm_obj, "Head", (2, -chest_y * 0.5, 0), f)
        set_pose_rot(arm_obj, "UpperLegR", (ulr, 0, -2), f)
        set_pose_rot(arm_obj, "LowerLegR", (llr, 0, 0), f)
        set_pose_rot(arm_obj, "FootR", (fr, 0, 0), f)
        set_pose_rot(arm_obj, "UpperLegL", (ull, 0, 2), f)
        set_pose_rot(arm_obj, "LowerLegL", (lll, 0, 0), f)
        set_pose_rot(arm_obj, "FootL", (fl, 0, 0), f)
        set_pose_rot(arm_obj, "UpperArmR", (uar, 0, -9), f)
        set_pose_rot(arm_obj, "LowerArmR", (lar, 0, 4), f)
        set_pose_rot(arm_obj, "UpperArmL", (ual, 0, 9), f)
        set_pose_rot(arm_obj, "LowerArmL", (lal, 0, -4), f)
        set_pose_rot(arm_obj, "HairBack1", (-7 - bob * 100, 0, hip_y * 0.6), f)
        set_pose_rot(arm_obj, "HairBack2", (-10 - bob * 140, 0, hip_y * 0.9), f)
        set_pose_rot(arm_obj, "HairFrontR", (-bob * 70, 0, -3 + hip_y * 0.4), f)
        set_pose_rot(arm_obj, "HairFrontL", (-bob * 70, 0, 3 + hip_y * 0.4), f)
    push_action_to_nla(arm_obj, "Walk", 25)

    # --- 3. RUN (Energetic joyful sprint!) ---
    start_act("Run")
    run_frames = [
        (1,  +44, -28, +10, -34, -20, -10, -36, +42, +38, +32, +0.01, +8),
        (5,   +8, -46, +18,  +6, -10,  0,   -6, +32,  +6, +34, +0.085, 0),
        (10, -34, -20, -10, +44, -28, +10, +38, +32, -36, +42, +0.01, -8),
        (14,  +6, -10,  0,   +8, -46, +18,  +6, +34,  -6, +32, +0.085, 0),
        (19, +44, -28, +10, -34, -20, -10, -36, +42, +38, +32, +0.01, +8),
    ]
    for f, ulr, llr, fr, ull, lll, fl, uar, lar, ual, lal, bob, twist in run_frames:
        set_pose_loc(arm_obj, "Hips", (0, 0, bob), f)
        set_pose_rot(arm_obj, "Hips", (6, twist, twist * 0.4), f)
        set_pose_rot(arm_obj, "Chest", (8, -twist * 1.1, 0), f)
        set_pose_rot(arm_obj, "Head", (-4, 0, 0), f)
        set_pose_rot(arm_obj, "UpperLegR", (ulr, 0, 0), f)
        set_pose_rot(arm_obj, "LowerLegR", (llr, 0, 0), f)
        set_pose_rot(arm_obj, "FootR", (fr, 0, 0), f)
        set_pose_rot(arm_obj, "UpperLegL", (ull, 0, 0), f)
        set_pose_rot(arm_obj, "LowerLegL", (lll, 0, 0), f)
        set_pose_rot(arm_obj, "FootL", (fl, 0, 0), f)
        set_pose_rot(arm_obj, "UpperArmR", (uar, 0, -12), f)
        set_pose_rot(arm_obj, "LowerArmR", (lar, 0, 6), f)
        set_pose_rot(arm_obj, "UpperArmL", (ual, 0, 12), f)
        set_pose_rot(arm_obj, "LowerArmL", (lal, 0, -6), f)
        set_pose_rot(arm_obj, "HairBack1", (-16 - bob * 120, 0, 0), f)
        set_pose_rot(arm_obj, "HairBack2", (-22 - bob * 140, 0, 0), f)
    push_action_to_nla(arm_obj, "Run", 19)

    # --- 4. JUMP (Joyful light leap!) ---
    start_act("Jump")
    for f, t in [(1, 0.0), (9, 1.0), (20, 0.88)]:
        set_pose_rot(arm_obj, "Spine", (-4 * t, 0, 0), f)
        set_pose_rot(arm_obj, "UpperArmR", (128 * t, 0, -34 * t), f)
        set_pose_rot(arm_obj, "LowerArmR", (22 * t, 0, 0), f)
        set_pose_rot(arm_obj, "UpperArmL", (128 * t, 0, 34 * t), f)
        set_pose_rot(arm_obj, "LowerArmL", (22 * t, 0, 0), f)
        set_pose_rot(arm_obj, "UpperLegR", (32 * t, 0, -4 * t), f)
        set_pose_rot(arm_obj, "LowerLegR", (-48 * t, 0, 0), f)
        set_pose_rot(arm_obj, "UpperLegL", (-12 * t, 0, 6 * t), f)
        set_pose_rot(arm_obj, "LowerLegL", (-34 * t, 0, 0), f)
        set_pose_rot(arm_obj, "HairBack1", (-22 * t, 0, 0), f)
        set_pose_rot(arm_obj, "HairBack2", (-28 * t, 0, 0), f)
    push_action_to_nla(arm_obj, "Jump", 20)

    # --- 5. INTERACT / PETTING ---
    start_act("Interact")
    for f, pat in [(1, 0), (8, 1), (15, 0.35), (22, 1), (30, 0)]:
        set_pose_rot(arm_obj, "Spine", (8, -4, 0), f)
        set_pose_rot(arm_obj, "Chest", (8, -4, 0), f)
        set_pose_rot(arm_obj, "Head", (6, -4, 5), f)
        set_pose_rot(arm_obj, "UpperArmR", (60 + pat * 14, 0, 12), f)
        set_pose_rot(arm_obj, "LowerArmR", (28 - pat * 16, 0, 0), f)
        set_pose_rot(arm_obj, "UpperArmL", (-8, 0, 16), f)
        set_pose_rot(arm_obj, "LowerArmL", (24, 0, -14), f)
    push_action_to_nla(arm_obj, "Interact", 30)

    # --- 6. POSE_PEACE (✌️ EXACT PHOTO 3! Right ✌️ arm clearly out to right side + Left hand on hip!) ---
    start_act("Pose_Peace")
    for f, b in [(1, 0.0), (30, 1.0), (60, 0.0)]:
        set_pose_loc(arm_obj, "Hips", (0.025, 0, b * 0.015), f)
        set_pose_rot(arm_obj, "Hips", (0, -6, -4), f)
        set_pose_rot(arm_obj, "Spine", (2, 4, 3), f)
        set_pose_rot(arm_obj, "Chest", (1 + b * 1.5, 4, 2), f)
        set_pose_rot(arm_obj, "Head", (4, -4, 9 + b * 2.0), f)  # Sweet slight tilt toward right!
        # Right arm (-X): abducted OUTWARD (-Z) & slightly forward (+X), elbow bent UPWARD (-Z) flashing ✌️!
        set_pose_rot(arm_obj, "UpperArmR", (22 + b * 2, 14, -62), f)
        set_pose_rot(arm_obj, "LowerArmR", (24 + b * 2, 12, -88), f)
        set_pose_rot(arm_obj, "HandR", (6, 0, -10), f)
        # Left arm (+X): elbow popped OUT (+Z) & forearm folded INWARD (-Z) resting cleanly on left hip (Photo 3!)
        set_pose_rot(arm_obj, "UpperArmL", (-4, 0, 48), f)
        set_pose_rot(arm_obj, "LowerArmL", (14, 0, -96), f)
        set_pose_rot(arm_obj, "HandL", (0, 0, -18), f)
        # Chic contrapposto legs
        set_pose_rot(arm_obj, "UpperLegR", (-5, 0, -5), f)
        set_pose_rot(arm_obj, "LowerLegR", (-4, 0, 0), f)
        set_pose_rot(arm_obj, "UpperLegL", (11, 0, 9), f)
        set_pose_rot(arm_obj, "LowerLegL", (-14, 0, 0), f)
        set_pose_rot(arm_obj, "HairBack1", (-4 - b * 2, 0, 5), f)
        set_pose_rot(arm_obj, "HairBack2", (-6 - b * 3, 0, 8), f)
    push_action_to_nla(arm_obj, "Pose_Peace", 60)

    # --- 7. POSE_CUTE (🥺 EXACT PHOTO 2! Double cute tucked fists near shoulders + sweet head tilt!) ---
    start_act("Pose_Cute")
    for f, b in [(1, 0.0), (30, 1.0), (60, 0.0)]:
        set_pose_loc(arm_obj, "Hips", (-0.015, 0, b * 0.014), f)
        set_pose_rot(arm_obj, "Hips", (0, 5, 3), f)
        set_pose_rot(arm_obj, "Spine", (4, -3, -2), f)
        set_pose_rot(arm_obj, "Chest", (2 + b * 1.5, -2, -2), f)
        set_pose_rot(arm_obj, "Head", (5, 4, -12 - b * 2.5), f)  # Adorable sweet tilt (Photo 2!)
        # Both elbows gently tucked down/forward, both forearms raised neatly near shoulders with cute fists!
        set_pose_rot(arm_obj, "UpperArmR", (32 + b * 2, -16, -24), f)
        set_pose_rot(arm_obj, "LowerArmR", (108 + b * 3, 0, -28), f)
        set_pose_rot(arm_obj, "HandR", (14, 0, 8), f)
        set_pose_rot(arm_obj, "UpperArmL", (32 + b * 2, 16, 24), f)
        set_pose_rot(arm_obj, "LowerArmL", (108 + b * 3, 0, 28), f)
        set_pose_rot(arm_obj, "HandL", (14, 0, -8), f)
        set_pose_rot(arm_obj, "UpperLegR", (7, 0, -6), f)
        set_pose_rot(arm_obj, "LowerLegR", (-8, 0, 0), f)
        set_pose_rot(arm_obj, "UpperLegL", (-4, 0, 6), f)
        set_pose_rot(arm_obj, "HairBack1", (-4, 0, -7), f)
        set_pose_rot(arm_obj, "HairFrontR", (-3, 0, -5), f)
        set_pose_rot(arm_obj, "HairFrontL", (-3, 0, -5), f)
    push_action_to_nla(arm_obj, "Pose_Cute", 60)

    # --- 8. POSE_ROCK (🤘 EXACT PHOTO 1! Playful double rock-on hands lifted out wide on both sides!) ---
    start_act("Pose_Rock")
    for f, b in [(1, 0.0), (20, 1.0), (40, 0.0)]:
        set_pose_loc(arm_obj, "Hips", (0, 0, b * 0.022), f)
        set_pose_rot(arm_obj, "Spine", (-2, 0, 0), f)
        set_pose_rot(arm_obj, "Chest", (-2 - b * 2, 4 * (b - 0.5), 0), f)
        set_pose_rot(arm_obj, "Head", (2, -3, 10 - b * 5), f)
        # Right arm out wide to right (-Z), elbow bent UP flashing 🤘!
        set_pose_rot(arm_obj, "UpperArmR", (22 + b * 4, 16, -68), f)
        set_pose_rot(arm_obj, "LowerArmR", (22 + b * 4, 10, -82), f)
        set_pose_rot(arm_obj, "HandR", (0, 0, -14), f)
        # Left arm out wide to left (+Z), elbow bent UP flashing 🤘!
        set_pose_rot(arm_obj, "UpperArmL", (22 + b * 4, -16, 68), f)
        set_pose_rot(arm_obj, "LowerArmL", (22 + b * 4, -10, 82), f)
        set_pose_rot(arm_obj, "HandL", (0, 0, 14), f)
        set_pose_rot(arm_obj, "UpperLegR", (-6, 0, -7), f)
        set_pose_rot(arm_obj, "UpperLegL", (6, 0, 8), f)
        set_pose_rot(arm_obj, "HairBack1", (-7 - b * 5, 0, 0), f)
        set_pose_rot(arm_obj, "HairBack2", (-10 - b * 7, 0, 0), f)
    push_action_to_nla(arm_obj, "Pose_Rock", 40)

    # --- 9. POSE_WAVE (👋 Cheerful upbeat wave high up + left hand on hip!) ---
    start_act("Pose_Wave")
    for f, w in [(1, -1), (12, 1), (24, -1), (36, 1), (48, -1)]:
        set_pose_rot(arm_obj, "Hips", (0, -4, -3), f)
        set_pose_rot(arm_obj, "Chest", (0, 3, w * 3), f)
        set_pose_rot(arm_obj, "Head", (3, -2, 6 + w * 4), f)
        # Right arm lifted high waving side-to-side!
        set_pose_rot(arm_obj, "UpperArmR", (20, 0, -128 + w * 8), f)
        set_pose_rot(arm_obj, "LowerArmR", (12, 0, -24 + w * 18), f)
        # Left hand resting on hip
        set_pose_rot(arm_obj, "UpperArmL", (-4, 0, 46), f)
        set_pose_rot(arm_obj, "LowerArmL", (14, 0, -94), f)
        set_pose_rot(arm_obj, "HairBack1", (-4, 0, w * 4), f)
    push_action_to_nla(arm_obj, "Pose_Wave", 48)

    # --- 10. POSE_SIT (🪑 Graceful feminine seated pose with natural downward knees!) ---
    start_act("Pose_Sit")
    for f, b in [(1, 0.0), (30, 1.0), (60, 0.0)]:
        set_pose_loc(arm_obj, "Hips", (0, 0.04, -0.50 + b * 0.012), f)
        set_pose_rot(arm_obj, "Hips", (-6, 0, 3), f)
        set_pose_rot(arm_obj, "Spine", (8 + b * 1.5, 0, -2), f)
        set_pose_rot(arm_obj, "Head", (3, -3, 7 + b * 2), f)
        # Thighs forward (+80°), knees bent gracefully downward (-72°)!
        set_pose_rot(arm_obj, "UpperLegR", (82, 0, -8), f)
        set_pose_rot(arm_obj, "LowerLegR", (-74, 0, 6), f)
        set_pose_rot(arm_obj, "FootR", (12, 0, 0), f)
        set_pose_rot(arm_obj, "UpperLegL", (78, 0, 10), f)
        set_pose_rot(arm_obj, "LowerLegL", (-68, 0, -6), f)
        set_pose_rot(arm_obj, "FootL", (14, 0, 0), f)
        # Hands resting gently beside thighs
        set_pose_rot(arm_obj, "UpperArmR", (22, 0, -16), f)
        set_pose_rot(arm_obj, "LowerArmR", (28, 0, 12), f)
        set_pose_rot(arm_obj, "UpperArmL", (22, 0, 16), f)
        set_pose_rot(arm_obj, "LowerArmL", (28, 0, -12), f)
        set_pose_rot(arm_obj, "HairBack1", (-12, 0, 0), f)
        set_pose_rot(arm_obj, "HairBack2", (-16, 0, 0), f)
    push_action_to_nla(arm_obj, "Pose_Sit", 60)

    # --- 11. POSE_THINK (🤔 Thoughtful chin rest!) ---
    start_act("Pose_Think")
    for f, b in [(1, 0.0), (30, 1.0), (60, 0.0)]:
        set_pose_rot(arm_obj, "Hips", (0, 5, 3), f)
        set_pose_rot(arm_obj, "Spine", (3, -4, -3), f)
        set_pose_rot(arm_obj, "Head", (6, 5, -10 - b * 2), f)
        set_pose_rot(arm_obj, "UpperArmR", (54, 0, -18), f)
        set_pose_rot(arm_obj, "LowerArmR", (96, 0, 26), f)
        set_pose_rot(arm_obj, "UpperArmL", (28, 0, 16), f)
        set_pose_rot(arm_obj, "LowerArmL", (74, 0, -44), f)
    push_action_to_nla(arm_obj, "Pose_Think", 60)

    # --- 12. POSE_LOVE (💖 Sweet flower-cup cheek frame!) ---
    start_act("Pose_Love")
    for f, b in [(1, 0.0), (30, 1.0), (60, 0.0)]:
        set_pose_loc(arm_obj, "Hips", (0, 0, b * 0.016), f)
        set_pose_rot(arm_obj, "Hips", (0, -3, -2), f)
        set_pose_rot(arm_obj, "Chest", (2 + b * 1.5, 0, 2), f)
        set_pose_rot(arm_obj, "Head", (4, 0, 8 * (b - 0.5) + 4), f)
        set_pose_rot(arm_obj, "UpperArmR", (60, 0, -30), f)
        set_pose_rot(arm_obj, "LowerArmR", (98, 0, 32), f)
        set_pose_rot(arm_obj, "UpperArmL", (60, 0, 30), f)
        set_pose_rot(arm_obj, "LowerArmL", (98, 0, -32), f)
        set_pose_rot(arm_obj, "UpperLegR", (-4, 0, -5), f)
        set_pose_rot(arm_obj, "UpperLegL", (7, 0, 8), f)
    push_action_to_nla(arm_obj, "Pose_Love", 60)

    # --- 13. POSE_YAY (🎉 Joyful celebration bounce!) ---
    start_act("Pose_Yay")
    for f, h in [(1, 0.0), (12, 1.0), (24, 0.0), (36, 1.0), (48, 0.0)]:
        set_pose_loc(arm_obj, "Hips", (0, 0, h * 0.14), f)
        set_pose_rot(arm_obj, "Chest", (-5 * h, 0, 0), f)
        set_pose_rot(arm_obj, "Head", (-4 * h, 0, 5 * (h - 0.5)), f)
        set_pose_rot(arm_obj, "UpperArmR", (22, 0, -138 - h * 10), f)
        set_pose_rot(arm_obj, "UpperArmL", (22, 0, 138 + h * 10), f)
        set_pose_rot(arm_obj, "UpperLegR", (18 * h, 0, -4), f)
        set_pose_rot(arm_obj, "LowerLegR", (-30 * h, 0, 0), f)
        set_pose_rot(arm_obj, "UpperLegL", (18 * h, 0, 4), f)
        set_pose_rot(arm_obj, "LowerLegL", (-30 * h, 0, 0), f)
        set_pose_rot(arm_obj, "HairBack1", (-14 - h * 16, 0, 0), f)
        set_pose_rot(arm_obj, "HairBack2", (-18 - h * 20, 0, 0), f)
    push_action_to_nla(arm_obj, "Pose_Yay", 48)

    reset_all_pose_bones(arm_obj)
    bpy.ops.object.mode_set(mode='OBJECT')

    # Save editable .blend source
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(BLEND_DIR, "revva.blend"))

    # Render 6 Turnaround + Close-Up verification views (exact bust framing matching reference crop!)
    render_preview(os.path.join(BLEND_DIR, "rere_v3_face_close.png"), arm_obj, "Idle", 15, (0.0, -2.55, 1.82), (0, 0, 1.80), show_hand_variant=None)
    render_preview(os.path.join(BLEND_DIR, "rere_v3_turn_front.png"), arm_obj, "Idle", 15, (0.0, -4.15, 1.48), (0, 0, 1.24), show_hand_variant=None)
    render_preview(os.path.join(BLEND_DIR, "rere_v3_turn_side.png"), arm_obj, "Idle", 15, (-4.15, 0.0, 1.48), (0, 0, 1.24), show_hand_variant=None)
    render_preview(os.path.join(BLEND_DIR, "rere_v3_turn_back.png"), arm_obj, "Idle", 15, (0.0, 4.15, 1.48), (0, 0, 1.24), show_hand_variant=None)
    render_preview(os.path.join(BLEND_DIR, "rere_v3_peace.png"), arm_obj, "Pose_Peace", 15, (-0.30, -3.95, 1.50), (0, 0, 1.26), show_hand_variant='peace')
    render_preview(os.path.join(BLEND_DIR, "rere_v3_cute.png"), arm_obj, "Pose_Cute", 15, (0.30, -3.65, 1.54), (0, 0, 1.32), show_hand_variant='fist')

    # Restore visibility on all hand variants before GLB export so Three.js can toggle them dynamically!
    for o in bpy.data.objects:
        o.hide_render = False
        o.hide_viewport = False

    glb_path = os.path.join(OUT_DIR, "revva.glb")
    bpy.ops.export_scene.gltf(
        filepath=glb_path,
        export_format='GLB',
        export_yup=True,
        export_apply=False,
        export_animations=True,
        export_animation_mode='ACTIONS',
        export_optimize_animation_size=True,
        export_skins=True,
    )
    print("EXPORTED RERE V2:", glb_path, os.path.getsize(glb_path))


if __name__ == "__main__":
    build_rere()
    print("RERE V2 BLENDER PIPELINE COMPLETE!")
