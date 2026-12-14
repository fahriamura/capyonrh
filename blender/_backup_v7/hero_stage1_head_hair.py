r"""
STAGE 1 — EXTREME REFERENCE MATCH RECONSTRUCTION (Primary Ref: media_1797231815335_6236ac3f.jpg)
Builds directly inside the connected Blender 5.3 scene:
  - Collection hierarchy (COL_Revva_Head, COL_Revva_Hair, COL_Revva_Accessories, etc.)
  - Collectible-grade materials (soft peach SSS-inspired skin, glossy dark brown-black PBR hair,
    polished black frames, transparent lens glint)
  - Oversized cushion-rounded chibi head with ACTUAL 3D sculpted cheeks, chin, button nose,
    smiling lower-eyelid cheek puffs, 3D curved closed smiling eyes, 3D brows, 3D smile (+ toggleable 3D open eyes!)
  - Real 3D beveled rounded-rectangular black glasses with bridge, hinges, temples & subtle lenses
  - Voluminous asymmetric multi-clump wavy dark brown-black hair matching Image 1's exact silhouette!
"""

import os
import math
import bpy
import bmesh
from mathutils import Vector, Euler

TEX_DIR = r"I:\for_revva\blender\textures_hero"
OUT_DIR = r"I:\for_revva\blender"


def hex_to_rgba(hex_str, alpha=1.0):
    h = hex_str.lstrip("#")
    r, g, b = int(h[0:2], 16) / 255.0, int(h[2:4], 16) / 255.0, int(h[4:6], 16) / 255.0
    def lin(c):
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    return (lin(r), lin(g), lin(b), alpha)


def sq_pow(val, p):
    return math.copysign(abs(val) ** p, val)


def ensure_collection(name, parent=None):
    col = bpy.data.collections.get(name)
    if col is None:
        col = bpy.data.collections.new(name)
        if parent is None:
            bpy.context.scene.collection.children.link(col)
        else:
            parent.children.link(col)
    return col


def link_to_collection(obj, col):
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    col.objects.link(obj)


def clear_scene():
    # Cleanly remove all objects, collections & orphan datablocks while preserving the user's live Blender UI!
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    for col in list(bpy.data.collections):
        bpy.data.collections.remove(col)
    for datablock_col in (
        bpy.data.meshes,
        bpy.data.materials,
        bpy.data.armatures,
        bpy.data.actions,
        bpy.data.cameras,
        bpy.data.lights,
        bpy.data.curves,
    ):
        for item in list(datablock_col):
            if item.users == 0:
                datablock_col.remove(item)
    bpy.context.scene.render.fps = 30
    bpy.context.scene.unit_settings.system = 'METRIC'


def make_mat(
    name,
    color_hex="#ffffff",
    roughness=0.7,
    metallic=0.0,
    specular=0.4,
    subsurface=0.0,
    alpha=1.0,
    image_path=None,
    normal_path=None,
    roughness_path=None,
    normal_strength=0.45,
):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = hex_to_rgba(color_hex)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = specular
    if subsurface > 0.0 and "Subsurface Weight" in bsdf.inputs:
        bsdf.inputs["Subsurface Weight"].default_value = subsurface
        if "Subsurface Radius" in bsdf.inputs:
            bsdf.inputs["Subsurface Radius"].default_value = (0.8, 0.35, 0.25)
        if "Subsurface Scale" in bsdf.inputs:
            bsdf.inputs["Subsurface Scale"].default_value = 0.012
    if alpha < 1.0 and "Alpha" in bsdf.inputs:
        bsdf.inputs["Alpha"].default_value = alpha
        if hasattr(mat, "blend_method"):
            mat.blend_method = 'BLEND'

    if image_path and os.path.exists(image_path):
        tex = nt.nodes.new("ShaderNodeTexImage")
        img = bpy.data.images.load(image_path, check_existing=True)
        try:
            img.pack()
        except Exception:
            pass
        tex.image = img
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])

    if roughness_path and os.path.exists(roughness_path):
        rtex = nt.nodes.new("ShaderNodeTexImage")
        rimg = bpy.data.images.load(roughness_path, check_existing=True)
        rimg.colorspace_settings.name = 'Non-Color'
        try:
            rimg.pack()
        except Exception:
            pass
        rtex.image = rimg
        nt.links.new(rtex.outputs["Color"], bsdf.inputs["Roughness"])

    if normal_path and os.path.exists(normal_path):
        ntex = nt.nodes.new("ShaderNodeTexImage")
        nimg = bpy.data.images.load(normal_path, check_existing=True)
        nimg.colorspace_settings.name = 'Non-Color'
        try:
            nimg.pack()
        except Exception:
            pass
        ntex.image = nimg
        nmap = nt.nodes.new("ShaderNodeNormalMap")
        nmap.inputs["Strength"].default_value = normal_strength
        nt.links.new(ntex.outputs["Color"], nmap.inputs["Color"])
        nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _sample_catmull_rom(ctrl_pts, n_samples):
    vecs = [Vector(p) for p in ctrl_pts]
    if len(vecs) < 2:
        return vecs
    padded = [vecs[0] + (vecs[0] - vecs[1])] + vecs + [vecs[-1] + (vecs[-1] - vecs[-2])]
    n_seg = len(vecs) - 1
    out = []
    for i in range(n_samples):
        s = (i / max(1, n_samples - 1)) * n_seg
        seg = min(int(s), n_seg - 1)
        t = s - seg
        p0, p1, p2, p3 = padded[seg], padded[seg + 1], padded[seg + 2], padded[seg + 3]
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


def sweep_hair_clump(
    name,
    ctrl_pts,
    mat,
    col,
    width_mid=0.14,
    thick_mid=0.068,
    width_root=0.60,
    width_tip=0.05,
    groove_depth=0.16,
    twist_deg=0.0,
    tilt_deg=0.0,
    n_samples=22,
    flute_ridges=3,
    ref_center=(0.0, 0.04, 1.90),
    z_radial_weight=0.30,
    root_tuck=0.0,
    curl_turns=0.0,
    curl_amp_x=0.0,
    curl_amp_y=0.0,
    curl_phase=0.0,
    curl_start_u=0.0,
):
    """
    Collectible Sculpted Multi-Groove Hair Clump Sweeper:
    - 14-vertex sculpted crescent bundle cross-section with soft convex waves
    - Smooth outward Parallel Transport (zero twist kinks!)
    - Clean root dome + calligraphy tapered tip (zero flat cuts!)
    - Exact lengthwise UVs for PBR silk albedo + normal + roughness maps
    """
    raw_pts = _sample_catmull_rom(ctrl_pts, n_samples)
    pts = []
    for k, p in enumerate(raw_pts):
        u = k / max(1, n_samples - 1)
        if curl_turns > 0.001 and (abs(curl_amp_x) > 0.0001 or abs(curl_amp_y) > 0.0001):
            if curl_start_u > 0.0:
                u_eff = max(0.0, (u - curl_start_u) / max(0.01, 1.0 - curl_start_u))
                env = (u_eff ** 1.35) * (0.85 + 0.30 * u_eff)
            else:
                env = math.sin(min(1.0, u / 0.28) * math.pi * 0.5) * (0.75 + 0.35 * u)
            ang = u * curl_turns * math.tau + curl_phase
            dx = curl_amp_x * env * math.sin(ang)
            dy = curl_amp_y * env * math.cos(ang)
            pts.append(Vector((p.x + dx, p.y + dy, p.z)))
        else:
            pts.append(p)

    n_prof = 14
    prof_2d = []
    for j in range(n_prof):
        a = (j / n_prof) * math.tau
        ca, sa = math.cos(a), math.sin(a)
        if sa >= 0.0:
            groove = 1.0 + groove_depth * math.cos(ca * math.pi * flute_ridges) * (sa ** 0.72)
            prof_2d.append((ca, sa * groove))
        else:
            prof_2d.append((ca, sa * 0.66))

    mesh = bpy.data.meshes.new(name + "_Mesh")
    obj = bpy.data.objects.new(name, mesh)
    link_to_collection(obj, col)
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
                out_n = (proj_prev * 0.56 + out_n * 0.44).normalized()
        prev_out = out_n

        if root_tuck > 0.0 and u < 0.22:
            tuck_amt = ((1.0 - u / 0.22) ** 2.0) * root_tuck
            p = p - out_n * tuck_amt

        side_b = tang.cross(out_n).normalized()
        rot_ang = math.radians(tilt_deg + twist_deg * u)
        cr, sr = math.cos(rot_ang), math.sin(rot_ang)
        ax_w = side_b * cr + out_n * sr
        ax_t = -side_b * sr + out_n * cr

        if u < 0.14:
            tr = u / 0.14
            scale_env = width_root + (1.0 - width_root) * math.sin(tr * math.pi * 0.5)
        elif u > 0.72:
            tt = (u - 0.72) / 0.28
            scale_env = (1.0 - (tt ** 1.38)) * (1.0 - width_tip) + width_tip
        else:
            scale_env = 1.0

        w_cur = width_mid * 0.5 * scale_env
        t_cur = thick_mid * 0.5 * scale_env

        ring = []
        for px, py in prof_2d:
            ring.append(bm.verts.new(p + ax_w * (px * w_cur) + ax_t * (py * t_cur)))
        rings_bm.append(ring)

    for k in range(n_samples - 1):
        r0, r1 = rings_bm[k], rings_bm[k + 1]
        for j in range(n_prof):
            nj = (j + 1) % n_prof
            bm.faces.new((r0[j], r0[nj], r1[nj], r1[j]))

    root_dir = (pts[0] - pts[1]).normalized() if n_samples >= 2 else Vector((0, 0, 1))
    root_apex = bm.verts.new(pts[0] + root_dir * (thick_mid * 0.20))
    for j in range(n_prof):
        nj = (j + 1) % n_prof
        bm.faces.new((rings_bm[0][nj], rings_bm[0][j], root_apex))

    tip_dir = (pts[-1] - pts[-2]).normalized() if n_samples >= 2 else Vector((0, 0, -1))
    tip_apex = bm.verts.new(pts[-1] + tip_dir * max(0.014, width_mid * max(0.12, width_tip * 0.65)))
    for j in range(n_prof):
        nj = (j + 1) % n_prof
        bm.faces.new((rings_bm[-1][j], rings_bm[-1][nj], tip_apex))

    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()

    uvl = mesh.uv_layers.new(name="UVMap")
    uvl.active = True
    uvl.active_render = True
    n_body = n_samples * n_prof
    for poly in mesh.polygons:
        poly.use_smooth = True
        for li in poly.loop_indices:
            vi = mesh.loops[li].vertex_index
            if vi >= n_body:
                uvl.data[li].uv = (0.5, 1.0 if vi == n_body else 0.0)
            else:
                rk = vi // n_prof
                pj = vi % n_prof
                uvl.data[li].uv = (pj / n_prof, 1.0 - (rk / max(1, n_samples - 1)))

    mesh.materials.append(mat)
    return obj


def sweep_tube(name, ctrl_pts, radii, mat, col, segs=12, rect_bevel=False, n_samples=20):
    """Build crisp 3D beveled tube/strap geometry (for glasses frames, 3D brows, 3D lashes, 3D smile!)."""
    pts = _sample_catmull_rom(ctrl_pts, n_samples) if len(ctrl_pts) >= 3 else [Vector(p) for p in ctrl_pts]
    n_pts = len(pts)

    # Interpolate radius array across samples
    r_samp = []
    for k in range(n_pts):
        u = k / max(1, n_pts - 1)
        idx_f = u * (len(radii) - 1)
        i0 = min(int(idx_f), len(radii) - 1)
        i1 = min(i0 + 1, len(radii) - 1)
        f = idx_f - i0
        r_samp.append(radii[i0] * (1.0 - f) + radii[i1] * f)

    prof = []
    for j in range(segs):
        a = (j / segs) * math.tau
        ca, sa = math.cos(a), math.sin(a)
        if rect_bevel:
            # Soft beveled rectangular cross-section for chic eyewear frames!
            px = sq_pow(ca, 0.55) * 0.92
            py = sq_pow(sa, 0.55) * 1.15
            prof.append((px, py))
        else:
            prof.append((ca, sa))

    mesh = bpy.data.meshes.new(name + "_Mesh")
    obj = bpy.data.objects.new(name, mesh)
    link_to_collection(obj, col)
    bm = bmesh.new()

    rings = []
    prev_n = None
    for k in range(n_pts):
        p = pts[k]
        if k == 0:
            t = (pts[1] - pts[0]).normalized()
        elif k == n_pts - 1:
            t = (pts[-1] - pts[-2]).normalized()
        else:
            t = (pts[k + 1] - pts[k - 1]).normalized()
        if t.length < 1e-6:
            t = Vector((1, 0, 0))

        up_ref = Vector((0, -1, 0)) if abs(t.dot(Vector((0, -1, 0)))) < 0.9 else Vector((0, 0, 1))
        n = (up_ref - t * up_ref.dot(t)).normalized()
        if prev_n is not None:
            pn = prev_n - t * prev_n.dot(t)
            if pn.length > 1e-4:
                n = pn.normalized()
        prev_n = n
        b = t.cross(n).normalized()

        r = r_samp[k]
        ring = [bm.verts.new(p + b * (px * r) + n * (py * r)) for px, py in prof]
        rings.append(ring)

    for k in range(n_pts - 1):
        r0, r1 = rings[k], rings[k + 1]
        for j in range(segs):
            nj = (j + 1) % segs
            bm.faces.new((r0[j], r0[nj], r1[nj], r1[j]))

    # Rounded end caps
    t0 = (pts[0] - pts[1]).normalized()
    v0 = bm.verts.new(pts[0] + t0 * (r_samp[0] * 0.55))
    for j in range(segs):
        nj = (j + 1) % segs
        bm.faces.new((rings[0][nj], rings[0][j], v0))

    t1 = (pts[-1] - pts[-2]).normalized()
    v1 = bm.verts.new(pts[-1] + t1 * (r_samp[-1] * 0.55))
    for j in range(segs):
        nj = (j + 1) % segs
        bm.faces.new((rings[-1][j], rings[-1][nj], v1))

    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()

    for poly in mesh.polygons:
        poly.use_smooth = True
    mesh.materials.append(mat)
    return obj


def join_objs(objs, new_name, col):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.join()
    res = bpy.context.active_object
    res.name = new_name
    res.select_set(False)
    link_to_collection(res, col)
    return res


def build_stage1():
    clear_scene()

    col_head = ensure_collection("COL_Revva_Head")
    col_hair = ensure_collection("COL_Revva_Hair")
    col_acc = ensure_collection("COL_Revva_Accessories")

    # --- Materials (Soft Collectible Figure Aesthetic — Section 8!) ---
    mat_skin = make_mat("Revva_Skin", "#fcd6c2", roughness=0.62, specular=0.28, subsurface=0.06)
    mat_face = make_mat(
        "Revva_FaceSkin",
        "#ffffff",
        roughness=0.62,
        specular=0.28,
        subsurface=0.06,
        image_path=os.path.join(TEX_DIR, "hero_face_skin.png"),
    )
    mat_hair = make_mat(
        "Revva_Hair",
        "#ffffff",
        roughness=0.38,
        specular=0.58,
        image_path=os.path.join(TEX_DIR, "hero_hair_albedo.png"),
        normal_path=os.path.join(TEX_DIR, "hero_hair_normal.png"),
        roughness_path=os.path.join(TEX_DIR, "hero_hair_roughness.png"),
        normal_strength=0.38,
    )
    mat_lash = make_mat("Revva_LashDark", "#120b0d", roughness=0.36, specular=0.25)
    mat_mouth = make_mat("Revva_MouthRose", "#b8645e", roughness=0.46, specular=0.24)
    mat_glasses = make_mat("Revva_GlassesFrame", "#181315", roughness=0.20, metallic=0.14, specular=0.68)
    mat_lens = make_mat("Revva_GlassesLens", "#ffffff", roughness=0.04, metallic=0.0, specular=0.85, alpha=0.03)
    mat_sclera = make_mat("Revva_EyeSclera", "#fffbf7", roughness=0.25)
    mat_iris = make_mat("Revva_EyeIris", "#45261e", roughness=0.18)
    mat_iris_glow = make_mat("Revva_EyeIrisHoney", "#a86842", roughness=0.22)
    mat_pupil = make_mat("Revva_EyePupil", "#180e0e", roughness=0.12)
    mat_catch = make_mat("Revva_EyeCatchlight", "#ffffff", roughness=0.05)

    # =====================================================================
    #  1. OVERSIZED SCULPTED COLLECTIBLE HEAD (z = 1.62 .. 2.13, center 1.88)
    #     Soft rounded pillow cheeks, small rounded chin, smooth forehead,
    #     REAL 3D sculpted button nose & smiling cheek-puff eyelid mounds!
    # =====================================================================
    bpy.ops.mesh.primitive_uv_sphere_add(segments=44, ring_count=32, radius=1.0, location=(0, 0, 1.88))
    head = bpy.context.active_object
    head.name = "SM_Revva_Head"
    link_to_collection(head, col_head)

    for v in head.data.vertices:
        nx, ny, nz = v.co.x, v.co.y, v.co.z
        # Exact Image 1 collectible cushion-rounded chibi silhouette (plump soft lower cheeks + gentle chin!)
        px = sq_pow(nx, 0.56) * 0.312
        py = sq_pow(ny, 0.64) * 0.274
        pz = sq_pow(nz, 0.54) * 0.254

        # Subtle wider plush lower cheeks matching Image 1's iconic adorable chubby cheek curve
        cheek_band = math.exp(-(((pz + 0.085) / 0.11) ** 2))
        px *= 1.0 + 0.045 * cheek_band

        if py < -0.10:
            # 1) Soft sculpted 3D cheeks fullness beneath eyes
            for s in (-1, 1):
                dc = ((px - s * 0.145) / 0.095) ** 2 + ((pz + 0.068) / 0.068) ** 2
                py -= 0.015 * math.exp(-dc)
                # Smiling lower-eyelid cheek puff (aegyo-sal) directly under smiling closed eye!
                de = ((px - s * 0.115) / 0.072) ** 2 + ((pz + 0.012) / 0.026) ** 2
                py -= 0.008 * math.exp(-de)

            # 2) REAL 3D sculpted cute small button nose (distinct soft collectible nose!)
            dn = (px / 0.026) ** 2 + ((pz + 0.038) / 0.022) ** 2
            py -= 0.022 * math.exp(-dn)

            # 3) Subtle sculpted smile cushion & gentle chin softness
            dm = (px / 0.045) ** 2 + ((pz + 0.095) / 0.026) ** 2
            py -= 0.007 * math.exp(-dm)

        v.co.x, v.co.y, v.co.z = px, py, pz
    head.data.update()

    # Materials & clean planar Front-Face UV for rosy blush + warm skin
    head.data.materials.append(mat_skin)
    head.data.materials.append(mat_face)
    while len(head.data.uv_layers) > 0:
        head.data.uv_layers.remove(head.data.uv_layers[0])
    uvl = head.data.uv_layers.new(name="UVMap")
    uvl.active = True
    uvl.active_render = True
    for poly in head.data.polygons:
        poly.use_smooth = True
        c = poly.center
        if poly.normal.y < -0.35 and abs(c.x) < 0.305 and -0.245 < c.z < 0.240:
            poly.material_index = 1
        for li in poly.loop_indices:
            v = head.data.vertices[head.data.loops[li].vertex_index].co
            u = 0.5 + (v.x / 0.64)
            vv = 0.46 + ((v.z + 0.015) / 0.52)
            uvl.data[li].uv = (max(0.0, min(1.0, u)), max(0.0, min(1.0, vv)))

    # Sculpted rounded collectible ears tucked inside wavy hair
    ear_objs = []
    for side, suf in [(-1, "R"), (1, "L")]:
        bpy.ops.mesh.primitive_uv_sphere_add(segments=14, ring_count=10, radius=0.052, location=(side * 0.312, 0.015, 1.855))
        e = bpy.context.active_object
        e.name = f"SM_Revva_Ear_{suf}"
        e.scale = (0.46, 0.80, 1.05)
        bpy.ops.object.transform_apply(scale=True)
        for p in e.data.polygons:
            p.use_smooth = True
        e.data.materials.append(mat_skin)
        link_to_collection(e, col_head)
        ear_objs.append(e)

    def head_front_y(x, z_world):
        """Exact forward surface Y of the sculpted cushion head at (x, z_world) for snug 3D facial placement."""
        lx = max(-0.295, min(0.295, x)) / 0.312
        lz = max(-0.235, min(0.235, z_world - 1.88)) / 0.254
        rem = max(0.02, 1.0 - abs(lx) ** (2.0 / 0.56) - abs(lz) ** (2.0 / 0.54))
        ny = -math.sqrt(rem)
        py = sq_pow(ny, 0.64) * 0.274
        # Include cheek fullness offset
        for s in (-1, 1):
            dc = ((x - s * 0.145) / 0.095) ** 2 + (((z_world - 1.88) + 0.068) / 0.068) ** 2
            py -= 0.015 * math.exp(-dc)
            de = ((x - s * 0.115) / 0.072) ** 2 + (((z_world - 1.88) + 0.012) / 0.026) ** 2
            py -= 0.008 * math.exp(-de)
        return py

    # =====================================================================
    #  2. TRUE 3D SCULPTED FACIAL GEOMETRY (EXACT IMAGE 1 SMILING FACE!)
    #     - 3D curved closed smiling eyes + eyelids + outer lash wing flicks
    #     - 3D softly arched eyebrows floating cleanly above glasses bar
    #     - 3D delicate curved smiling mouth
    #     - PLUS toggleable 3D Open Eyes for interactive game expressions!
    # =====================================================================
    # 2A. 3D Closed Smiling Eyes (Exact Image 1 Hero Look: bold crisp happy arches + cute winged outer lashes!)
    closed_eye_parts = []
    for side, suf in [(-1, "R"), (1, "L")]:
        cx = side * 0.116
        cz = 1.872
        pts_eye = []
        rads_eye = []
        n_e = 11
        for k in range(n_e):
            t = k / (n_e - 1)  # 0 = inner corner, 1 = outer winged corner
            ang = math.pi * (0.10 + 0.80 * t)
            ex = cx + side * (-math.cos(ang) * 0.066)
            ez = cz + math.sin(ang) * 0.039 - 0.016
            if k == n_e - 1:
                ex += side * 0.014
                ez += 0.008
            ey = head_front_y(ex, ez) - 0.0055
            pts_eye.append((ex, ey, ez))
            rads_eye.append(0.0046 + 0.0068 * math.sin(t * math.pi))
        closed_eye_parts.append(
            sweep_tube(f"EyeClosedArch_{suf}", pts_eye, rads_eye, mat_lash, col_head, segs=10, n_samples=18)
        )
        # Cute small secondary outer wing tick matching Image 1's playful smiling lash!
        w0 = pts_eye[-2]
        w_pts = [
            (w0[0], w0[1], w0[2]),
            (w0[0] + side * 0.014, w0[1] + 0.001, w0[2] - 0.004),
            (w0[0] + side * 0.022, w0[1] + 0.003, w0[2] - 0.001),
        ]
        closed_eye_parts.append(
            sweep_tube(f"EyeClosedWing_{suf}", w_pts, [0.0052, 0.0042, 0.0020], mat_lash, col_head, segs=8, n_samples=8)
        )
        # Sculpted soft skin upper-eyelid ridge hugging right above the closed lash arc!
        pts_lid = []
        for ex, ey, ez in pts_eye[1:-1]:
            pts_lid.append((ex, ey + 0.004, ez + 0.012))
        closed_eye_parts.append(
            sweep_tube(f"EyeClosedLidRidge_{suf}", pts_lid, [0.003, 0.0055, 0.0062, 0.0065, 0.0065, 0.0062, 0.0055, 0.004, 0.003], mat_skin, col_head, segs=8, n_samples=12)
        )
    eyes_closed_3d = join_objs(closed_eye_parts, "SM_Revva_EyesClosed3D", col_head)

    # 2B. 3D Sculpted Eyebrows (clean smooth dark arches right above glasses top bar!)
    brow_parts = []
    for side, suf in [(-1, "R"), (1, "L")]:
        cx = side * 0.114
        cz = 1.946
        pts_b = []
        for k in range(7):
            t = k / 6.0
            bx = cx + side * (-0.052 + 0.106 * t)
            bz = cz + 0.012 * math.sin(t * math.pi) - 0.004 * t
            by = head_front_y(bx, bz) - 0.0035
            pts_b.append((bx, by, bz))
        brow_parts.append(
            sweep_tube(f"Brow_{suf}", pts_b, [0.0038, 0.0058, 0.0066, 0.0068, 0.0062, 0.0048, 0.0030], mat_lash, col_head, segs=8, n_samples=14)
        )
    brows_3d = join_objs(brow_parts, "SM_Revva_Brows3D", col_head)

    # 2C. 3D Sculpted Gentle Cute Smiling Mouth (centered cleanly below the 3D button nose!)
    pts_m = []
    for k in range(7):
        t = k / 6.0
        ang = math.pi * (0.14 + 0.72 * t)
        mx = -math.cos(ang) * 0.036
        mz = 1.796 - math.sin(ang) * 0.015
        my = head_front_y(mx, mz) - 0.0028
        pts_m.append((mx, my, mz))
    mouth_smile_3d = sweep_tube(
        "SM_Revva_MouthSmile3D",
        pts_m,
        [0.0024, 0.0040, 0.0048, 0.0050, 0.0048, 0.0040, 0.0024],
        mat_mouth,
        col_head,
        segs=8,
        n_samples=14,
    )

    # 2D. 3D Sculpted Open Eyes (Optional toggle for game expressions — hidden by default so Hero matches Image 1!)
    open_eye_parts = []
    for side, suf in [(-1, "R"), (1, "L")]:
        cx = side * 0.114
        cz = 1.872
        fy = head_front_y(cx, cz)
        # Sclera almond dome
        bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=12, radius=1.0, location=(cx, fy + 0.004, cz))
        sc = bpy.context.active_object
        sc.scale = (0.056, 0.016, 0.042)
        bpy.ops.object.transform_apply(scale=True)
        for p in sc.data.polygons:
            p.use_smooth = True
        sc.data.materials.append(mat_sclera)
        link_to_collection(sc, col_head)
        open_eye_parts.append(sc)

        # Iris disc
        bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=10, radius=1.0, location=(cx, fy - 0.008, cz))
        ir = bpy.context.active_object
        ir.scale = (0.040, 0.010, 0.036)
        bpy.ops.object.transform_apply(scale=True)
        for p in ir.data.polygons:
            p.use_smooth = True
        ir.data.materials.append(mat_iris)
        link_to_collection(ir, col_head)
        open_eye_parts.append(ir)

        # Warm honey lower iris crescent
        bpy.ops.mesh.primitive_uv_sphere_add(segments=14, ring_count=8, radius=1.0, location=(cx, fy - 0.013, cz - 0.012))
        ih = bpy.context.active_object
        ih.scale = (0.028, 0.006, 0.016)
        bpy.ops.object.transform_apply(scale=True)
        for p in ih.data.polygons:
            p.use_smooth = True
        ih.data.materials.append(mat_iris_glow)
        link_to_collection(ih, col_head)
        open_eye_parts.append(ih)

        # Deep pupil + bright catchlight gem
        bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=8, radius=1.0, location=(cx, fy - 0.015, cz + 0.001))
        pu = bpy.context.active_object
        pu.scale = (0.017, 0.005, 0.017)
        bpy.ops.object.transform_apply(scale=True)
        for p in pu.data.polygons:
            p.use_smooth = True
        pu.data.materials.append(mat_pupil)
        link_to_collection(pu, col_head)
        open_eye_parts.append(pu)

        bpy.ops.mesh.primitive_uv_sphere_add(segments=10, ring_count=8, radius=0.009, location=(cx - 0.014, fy - 0.018, cz + 0.013))
        cl = bpy.context.active_object
        cl.scale = (1.0, 0.5, 1.0)
        bpy.ops.object.transform_apply(scale=True)
        for p in cl.data.polygons:
            p.use_smooth = True
        cl.data.materials.append(mat_catch)
        link_to_collection(cl, col_head)
        open_eye_parts.append(cl)

        # Upper winged lash over open eye
        pts_ol = []
        for k in range(7):
            t = k / 6.0
            ang = math.pi * (0.08 + 0.84 * t)
            ex = cx + side * (-math.cos(ang) * 0.062)
            ez = cz + math.sin(ang) * 0.044 - 0.002
            if k == 6:
                ex += side * 0.015
                ez += 0.008
            pts_ol.append((ex, head_front_y(ex, ez) - 0.010, ez))
        open_eye_parts.append(
            sweep_tube(f"EyeOpenLash_{suf}", pts_ol, [0.004, 0.007, 0.009, 0.010, 0.009, 0.007, 0.004], mat_lash, col_head, segs=8, n_samples=14)
        )
    eyes_open_3d = join_objs(open_eye_parts, "SM_Revva_EyesOpen3D", col_head)
    eyes_open_3d.hide_viewport = True
    eyes_open_3d.hide_render = True

    # =====================================================================
    #  3. 3D BEVELED ROUNDED-RECTANGULAR BLACK EYEGLASSES (SM_Revva_Glasses)
    #     Follows facial curvature cleanly: beveled rims, bridge, hinges,
    #     contoured temple arms & subtle transparent reflective lenses!
    # =====================================================================
    glasses_parts = []
    for side, suf in [(-1, "R"), (1, "L")]:
        cx = side * 0.122
        cz = 1.868
        rx = 0.104
        ry = 0.066
        rim_pts = []
        n_r = 24
        for k in range(n_r + 1):
            ang = (k / n_r) * math.tau
            ca, sa = math.cos(ang), math.sin(ang)
            # Wayfarer rounded-rectangle following face curve!
            sx = sq_pow(ca, 0.54) * rx * (1.0 - 0.06 * max(0.0, -sa))
            sz = sq_pow(sa, 0.52) * ry
            px = cx + sx
            pz = cz + sz
            py = -0.300 + (px ** 2) * 0.34
            rim_pts.append((px, py, pz))
        glasses_parts.append(
            sweep_tube(f"Glasses_Rim_{suf}", rim_pts, [0.0105] * len(rim_pts), mat_glasses, col_acc, segs=10, rect_bevel=True, n_samples=32)
        )

        # Subtle thin contoured transparent glass lens inside each rim
        lmesh = bpy.data.meshes.new(f"Glasses_Lens_{suf}_Mesh")
        lobj = bpy.data.objects.new(f"Glasses_Lens_{suf}", lmesh)
        link_to_collection(lobj, col_acc)
        lbm = bmesh.new()
        lverts = []
        for k in range(18):
            ang = (k / 18) * math.tau
            ca, sa = math.cos(ang), math.sin(ang)
            sx = sq_pow(ca, 0.54) * (rx - 0.006) * (1.0 - 0.06 * max(0.0, -sa))
            sz = sq_pow(sa, 0.52) * (ry - 0.006)
            px = cx + sx
            pz = cz + sz
            py = -0.298 + (px ** 2) * 0.34
            lverts.append(lbm.verts.new((px, py, pz)))
        lbm.faces.new(lverts)
        lbm.normal_update()
        lbm.to_mesh(lmesh)
        lbm.free()
        lmesh.materials.append(mat_lens)
        glasses_parts.append(lobj)

        # Hinge lug + contoured temple arm tucking cleanly past ear
        tx = side * 0.226
        ty = -0.300 + (tx ** 2) * 0.34
        arm_pts = [
            (tx, ty, cz + 0.024),
            (side * 0.275, ty + 0.045, cz + 0.022),
            (side * 0.316, -0.095, cz + 0.016),
            (side * 0.318,  0.045, cz + 0.004),
            (side * 0.310,  0.095, cz - 0.025),
        ]
        glasses_parts.append(
            sweep_tube(f"Glasses_Temple_{suf}", arm_pts, [0.011, 0.0085, 0.0075, 0.0075, 0.0065], mat_glasses, col_acc, segs=8, rect_bevel=True, n_samples=16)
        )

    # Sculpted arched glasses nose bridge
    bridge_pts = [
        (-0.022, -0.298, 1.886),
        (-0.010, -0.303, 1.894),
        ( 0.000, -0.305, 1.896),
        ( 0.010, -0.303, 1.894),
        ( 0.022, -0.298, 1.886),
    ]
    glasses_parts.append(
        sweep_tube("Glasses_Bridge", bridge_pts, [0.009, 0.010, 0.0105, 0.010, 0.009], mat_glasses, col_acc, segs=8, rect_bevel=True, n_samples=12)
    )
    glasses = join_objs(glasses_parts, "SM_Revva_Glasses", col_acc)

    # =====================================================================
    #  4. VOLUMINOUS LAYERED WAVY HAIR (EXACT IMAGE 1 SILHOUETTE & CLUMPS!)
    #     - Slightly offset soft natural center parting (x ≈ -0.015)
    #     - High voluminous dome crown (multiple tangential overlapping sheets!)
    #     - Feathered layered temple wings (« ») framing glasses
    #     - Big sculpted front chest S-wave clumps with curled brush tips
    #     - Signature lush asymmetric billowing wavy hair behind left shoulder (+X)!
    #     - Full layered cascading S-wave rear hair mass (11 clumps!)
    # =====================================================================
    # 4A. Inner Scalp Shadow Liner (seals crown parting seamlessly — NEVER pokes across forehead or back!)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=20, radius=1.0, location=(0, 0.044, 1.988))
    scalp = bpy.context.active_object
    scalp.name = "SM_Hair_ScalpCore"
    link_to_collection(scalp, col_hair)
    for v in scalp.data.vertices:
        nx, ny, nz = v.co.x, v.co.y, v.co.z
        px = sq_pow(nx, 0.88) * 0.342
        py = sq_pow(ny, 0.90) * 0.296
        pz = sq_pow(nz, 0.90) * 0.305
        if py < -0.02 and pz < 0.220:
            z_norm = max(0.0, min(1.0, (pz + 0.06) / 0.280))
            arch_w = 0.245 * math.sqrt(max(0.0, 1.0 - (z_norm ** 2.2)))
            ow = max(0.0, min(1.0, (arch_w - abs(px)) / 0.055))
            oh = max(0.0, min(1.0, (0.220 - pz) / 0.055))
            tuck = ow * oh
            py = py * (1.0 - tuck) + 0.06 * tuck
        if pz < -0.14:
            py = max(py, -0.04 + min(1.0, (-0.14 - pz) / 0.18) * 0.14)
        v.co.x, v.co.y, v.co.z = px, py, pz
    scalp.data.update()
    while len(scalp.data.uv_layers) > 0:
        scalp.data.uv_layers.remove(scalp.data.uv_layers[0])
    suv = scalp.data.uv_layers.new(name="UVMap")
    for poly in scalp.data.polygons:
        poly.use_smooth = True
        for li in poly.loop_indices:
            v = scalp.data.vertices[scalp.data.loops[li].vertex_index].co
            ang = math.atan2(v.x, -v.y)
            suv.data[li].uv = ((0.5 + ang / math.tau) * 2.0, max(0.0, min(1.0, 0.35 + (v.z + 0.30) / 0.60 * 0.63)))
    scalp.data.materials.append(mat_hair)

    # 4B. Voluminous Parted Crown + Sweeping Curtain Bangs + Layered Feathered Side Wings
    # Every clump begins ON ITS OWN SIDE of the natural parting line & tucks softly DOWN into the part groove (ZERO braided X-crossing!)
    part_x = -0.014
    # Narrow recessed dark hair parting-line liner sealing the center-part groove from every close-up angle!
    part_seal = sweep_hair_clump(
        "Hair_PartGrooveSeal",
        [
            (part_x, -0.228, 2.135),
            (part_x, -0.175, 2.215),
            (part_x, -0.080, 2.272),
            (part_x,  0.045, 2.280),
        ],
        mat_hair,
        col_hair,
        width_mid=0.072,
        thick_mid=0.040,
        width_root=0.72,
        width_tip=0.72,
        groove_depth=0.06,
        n_samples=12,
        flute_ridges=2,
        ref_center=(0, 0.04, 1.92),
        z_radial_weight=1.0,
    )
    crown_parts = [scalp, part_seal]
    for side in (-1, 1):
        lift_z = 0.014 if side == 1 else 0.0
        wide_x = 0.022 if side == 1 else 0.0

        # 1. Innermost Forehead-Framing Curtain Bang (clean seamless center part -> blunt rounded arch -> winged flare!)
        crown_parts.append(
            sweep_hair_clump(
                f"Hair_BangInner_{side}",
                [
                    (part_x + side * 0.004, -0.212, 2.142 + lift_z * 0.4),
                    (part_x + side * 0.056, -0.260, 2.152 + lift_z * 0.5),
                    (part_x + side * 0.118, -0.280, 2.122 + lift_z * 0.4),
                    (part_x + side * 0.192, -0.276, 2.028),
                    (side * (0.292 + wide_x * 0.5), -0.242, 1.908),
                    (side * (0.398 + wide_x), -0.175, 1.805),
                    (side * (0.432 + wide_x), -0.132, 1.745),
                ],
                mat_hair,
                col_hair,
                width_mid=0.148,
                thick_mid=0.058,
                width_root=0.58,
                width_tip=0.05,
                groove_depth=0.14,
                tilt_deg=side * -6,
                twist_deg=side * 12,
                n_samples=22,
                ref_center=(0, 0.04, 1.92),
                z_radial_weight=1.0,
                root_tuck=0.014,
            )
        )
        # 2. Plush Upper-Forehead Volumetric Crown Sweep (seamless curved dome outward from center part!)
        crown_parts.append(
            sweep_hair_clump(
                f"Hair_BangMidCrown_{side}",
                [
                    (part_x + side * 0.008, -0.105, 2.228 + lift_z * 0.8),
                    (part_x + side * 0.072, -0.195, 2.244 + lift_z * 0.9),
                    (part_x + side * 0.168, -0.228, 2.192 + lift_z * 0.6),
                    (side * (0.278 + wide_x * 0.5), -0.208, 2.072),
                    (side * (0.376 + wide_x * 0.8), -0.152, 1.925),
                    (side * (0.436 + wide_x), -0.100, 1.792),
                    (side * (0.405 + wide_x * 0.5), -0.075, 1.678),
                ],
                mat_hair,
                col_hair,
                width_mid=0.178,
                thick_mid=0.058,
                width_root=0.62,
                width_tip=0.08,
                groove_depth=0.12,
                tilt_deg=side * -4,
                twist_deg=side * 10,
                n_samples=22,
                ref_center=(0, 0.04, 1.92),
                z_radial_weight=1.0,
                root_tuck=0.026,
            )
        )
        # 3. High Plush Single-Dome Crown Top Sweep (unbroken velvety dome curve — zero side steps!)
        crown_parts.append(
            sweep_hair_clump(
                f"Hair_CrownTop_{side}",
                [
                    (part_x + side * 0.008, -0.032, 2.278 + lift_z * 0.6),
                    (part_x + side * 0.088, -0.088, 2.304 + lift_z * 0.7),
                    (side * (0.195 + wide_x * 0.4), -0.122, 2.264 + lift_z * 0.4),
                    (side * (0.315 + wide_x * 0.6), -0.112, 2.132),
                    (side * (0.404 + wide_x * 0.8), -0.065, 1.950),
                    (side * (0.425 + wide_x * 0.6), -0.032, 1.772),
                    (side * (0.395 + wide_x * 0.4), -0.015, 1.635),
                ],
                mat_hair,
                col_hair,
                width_mid=0.204,
                thick_mid=0.056,
                width_root=0.68,
                width_tip=0.10,
                groove_depth=0.11,
                tilt_deg=side * -2,
                n_samples=20,
                ref_center=(0, 0.04, 1.92),
                z_radial_weight=1.0,
                root_tuck=0.024,
            )
        )
        # 4. Mid-Crown Dome Bridge (flows all the way smoothly into lower side hair — ZERO blocky step in Side View!)
        crown_parts.append(
            sweep_hair_clump(
                f"Hair_CrownBridge_{side}",
                [
                    (part_x + side * 0.008,  0.045, 2.282),
                    (side * 0.095,  0.024, 2.302),
                    (side * 0.220, -0.002, 2.254),
                    (side * 0.348,  0.002, 2.108),
                    (side * 0.415,  0.036, 1.912),
                    (side * 0.418,  0.062, 1.700),
                    (side * 0.388,  0.082, 1.480),
                    (side * 0.345,  0.092, 1.280),
                ],
                mat_hair,
                col_hair,
                width_mid=0.214,
                thick_mid=0.056,
                width_root=0.72,
                width_tip=0.06,
                groove_depth=0.10,
                n_samples=20,
                ref_center=(0, 0.04, 1.88),
                z_radial_weight=1.0,
                root_tuck=0.022,
            )
        )
        # 5. Secondary Layered Cheek Wing Accent (feathered temple wing hugging outer bangs!)
        crown_parts.append(
            sweep_hair_clump(
                f"Hair_TempleWingLayer_{side}",
                [
                    (side * 0.19, -0.235, 2.10),
                    (side * 0.315, -0.212, 1.98),
                    (side * (0.415 + wide_x), -0.150, 1.872),
                    (side * (0.448 + wide_x), -0.112, 1.812),
                    (side * (0.418 + wide_x), -0.092, 1.762),
                ],
                mat_hair,
                col_hair,
                width_mid=0.066,
                thick_mid=0.032,
                width_root=0.45,
                width_tip=0.04,
                groove_depth=0.13,
                n_samples=14,
                flute_ridges=2,
                ref_center=(0, 0.04, 1.92),
                z_radial_weight=0.95,
            )
        )
        # 6. Side-Rear Crown Bridge Clump (seals side-view transition cleanly between CrownBridge and HairBack!)
        crown_parts.append(
            sweep_hair_clump(
                f"Hair_SideRearFill_{side}",
                [
                    (side * 0.04, 0.085, 2.295),
                    (side * 0.21, 0.135, 2.230),
                    (side * 0.35, 0.158, 2.045),
                    (side * 0.39, 0.175, 1.810),
                    (side * 0.37, 0.185, 1.540),
                    (side * 0.33, 0.165, 1.280),
                ],
                mat_hair,
                col_hair,
                width_mid=0.190,
                thick_mid=0.056,
                width_root=0.62,
                width_tip=0.06,
                groove_depth=0.12,
                n_samples=20,
                ref_center=(0, 0.04, 1.88),
                z_radial_weight=0.95,
                root_tuck=0.012,
            )
        )

    hair_crown = join_objs(crown_parts, "SM_Hair_Crown", col_hair)

    # 4C. Large Sculpted Wavy Front Chest Clumps (Right -X & Left +X) + Image 1's Lush Asymmetric Flowing Left-Rear Waves!
    for side, suf in [(-1, "R"), (1, "L")]:
        front_parts = []
        if side == -1:
            # VIEWER'S LEFT (-X): Rich cascading S-wave chest cluster framing right jacket lapel & inner curve!
            front_parts.append(
                sweep_hair_clump(
                    "HairFrontR_MainSWave",
                    [
                        (-0.285, -0.100, 2.02),
                        (-0.348, -0.152, 1.82),
                        (-0.342, -0.198, 1.65),
                        (-0.265, -0.242, 1.50),
                        (-0.335, -0.266, 1.34),
                        (-0.268, -0.256, 1.20),
                        (-0.215, -0.240, 1.115),
                        (-0.165, -0.228, 1.148),
                    ],
                    mat_hair,
                    col_hair,
                    width_mid=0.195,
                    thick_mid=0.098,
                    width_root=0.55,
                    width_tip=0.04,
                    groove_depth=0.18,
                    flute_ridges=4,
                    twist_deg=-30.0,
                    tilt_deg=12.0,
                    n_samples=26,
                    ref_center=(0, 0.02, 1.50),
                    root_tuck=0.022,
                )
            )
            front_parts.append(
                sweep_hair_clump(
                    "HairFrontR_OuterCurl",
                    [
                        (-0.330, -0.085, 2.00),
                        (-0.392, -0.125, 1.79),
                        (-0.398, -0.175, 1.62),
                        (-0.332, -0.222, 1.46),
                        (-0.392, -0.242, 1.31),
                        (-0.342, -0.230, 1.18),
                        (-0.278, -0.216, 1.135),
                    ],
                    mat_hair,
                    col_hair,
                    width_mid=0.146,
                    thick_mid=0.076,
                    width_root=0.50,
                    width_tip=0.04,
                    groove_depth=0.17,
                    twist_deg=-36.0,
                    tilt_deg=6.0,
                    n_samples=24,
                    ref_center=(0, 0.02, 1.50),
                    root_tuck=0.022,
                )
            )
            front_parts.append(
                sweep_hair_clump(
                    "HairFrontR_InnerWisp",
                    [
                        (-0.258, -0.228, 1.55),
                        (-0.202, -0.268, 1.43),
                        (-0.184, -0.274, 1.32),
                        (-0.222, -0.262, 1.22),
                        (-0.192, -0.248, 1.165),
                    ],
                    mat_hair,
                    col_hair,
                    width_mid=0.062,
                    thick_mid=0.038,
                    width_root=0.50,
                    width_tip=0.04,
                    groove_depth=0.13,
                    twist_deg=-42.0,
                    n_samples=16,
                    flute_ridges=2,
                    ref_center=(0, 0.02, 1.40),
                )
            )
            front_parts.append(
                sweep_hair_clump(
                    "HairFrontR_OuterRinglet",
                    [
                        (-0.355, -0.210, 1.49),
                        (-0.415, -0.236, 1.36),
                        (-0.422, -0.230, 1.24),
                        (-0.370, -0.222, 1.165),
                        (-0.322, -0.216, 1.188),
                    ],
                    mat_hair,
                    col_hair,
                    width_mid=0.064,
                    thick_mid=0.040,
                    width_root=0.50,
                    width_tip=0.04,
                    groove_depth=0.13,
                    twist_deg=-38.0,
                    n_samples=16,
                    flute_ridges=2,
                    ref_center=(0, 0.02, 1.35),
                )
            )
            front_parts.append(
                sweep_hair_clump(
                    "HairFrontR_SideShoulderWave",
                    [
                        (-0.345, -0.025, 2.02),
                        (-0.412, -0.035, 1.82),
                        (-0.395, -0.042, 1.66),
                        (-0.435, -0.040, 1.50),
                        (-0.405, -0.042, 1.34),
                        (-0.355, -0.040, 1.21),
                    ],
                    mat_hair,
                    col_hair,
                    width_mid=0.152,
                    thick_mid=0.072,
                    width_root=0.54,
                    width_tip=0.05,
                    groove_depth=0.15,
                    twist_deg=-22.0,
                    n_samples=20,
                    ref_center=(0, 0.04, 1.64),
                    root_tuck=0.020,
                )
            )
            front_parts.append(
                sweep_hair_clump(
                    "HairFrontR_SideBackBridge",
                    [
                        (-0.355, 0.072, 2.05),
                        (-0.420, 0.088, 1.81),
                        (-0.402, 0.122, 1.59),
                        (-0.422, 0.112, 1.39),
                        (-0.378, 0.125, 1.22),
                        (-0.318, 0.110, 1.12),
                    ],
                    mat_hair,
                    col_hair,
                    width_mid=0.186,
                    thick_mid=0.084,
                    width_root=0.60,
                    width_tip=0.10,
                    groove_depth=0.14,
                    twist_deg=-18.0,
                    n_samples=18,
                    ref_center=(0, 0.06, 1.56),
                    root_tuck=0.020,
                )
            )
        else:
            # VIEWER'S RIGHT (+X): Big sculpted chest S-wave clump + iconic lush billowing wavy cascade behind left shoulder (exact Image 1!)
            front_parts.append(
                sweep_hair_clump(
                    "HairFrontL_MainSWave",
                    [
                        (0.290, -0.100, 2.03),
                        (0.352, -0.152, 1.83),
                        (0.342, -0.198, 1.66),
                        (0.262, -0.244, 1.51),
                        (0.336, -0.268, 1.35),
                        (0.272, -0.258, 1.20),
                        (0.214, -0.240, 1.115),
                        (0.160, -0.228, 1.150),
                    ],
                    mat_hair,
                    col_hair,
                    width_mid=0.198,
                    thick_mid=0.100,
                    width_root=0.55,
                    width_tip=0.04,
                    groove_depth=0.18,
                    flute_ridges=4,
                    twist_deg=30.0,
                    tilt_deg=-12.0,
                    n_samples=26,
                    ref_center=(0, 0.02, 1.50),
                    root_tuck=0.022,
                )
            )
            front_parts.append(
                sweep_hair_clump(
                    "HairFrontL_OuterCurl",
                    [
                        (0.335, -0.085, 2.01),
                        (0.398, -0.125, 1.80),
                        (0.402, -0.175, 1.63),
                        (0.334, -0.224, 1.47),
                        (0.398, -0.244, 1.32),
                        (0.348, -0.232, 1.19),
                        (0.285, -0.218, 1.140),
                    ],
                    mat_hair,
                    col_hair,
                    width_mid=0.148,
                    thick_mid=0.078,
                    width_root=0.50,
                    width_tip=0.04,
                    groove_depth=0.17,
                    twist_deg=36.0,
                    tilt_deg=-6.0,
                    n_samples=24,
                    ref_center=(0, 0.02, 1.50),
                    root_tuck=0.022,
                )
            )
            # Signature airy curling C-loop peeking over inner right chest lapel!
            front_parts.append(
                sweep_hair_clump(
                    "HairFrontL_InnerLapelCurl",
                    [
                        (0.258, -0.230, 1.56),
                        (0.196, -0.268, 1.45),
                        (0.166, -0.276, 1.35),
                        (0.192, -0.270, 1.27),
                        (0.244, -0.256, 1.248),
                    ],
                    mat_hair,
                    col_hair,
                    width_mid=0.064,
                    thick_mid=0.040,
                    width_root=0.52,
                    width_tip=0.04,
                    groove_depth=0.13,
                    twist_deg=40.0,
                    n_samples=16,
                    flute_ridges=2,
                    ref_center=(0, 0.02, 1.40),
                )
            )
            front_parts.append(
                sweep_hair_clump(
                    "HairFrontL_OuterRinglet",
                    [
                        (0.358, -0.212, 1.49),
                        (0.418, -0.238, 1.36),
                        (0.424, -0.232, 1.24),
                        (0.372, -0.224, 1.168),
                        (0.324, -0.218, 1.190),
                    ],
                    mat_hair,
                    col_hair,
                    width_mid=0.066,
                    thick_mid=0.042,
                    width_root=0.50,
                    width_tip=0.04,
                    groove_depth=0.13,
                    twist_deg=38.0,
                    n_samples=16,
                    flute_ridges=2,
                    ref_center=(0, 0.02, 1.35),
                )
            )
            # ICONIC IMAGE 1 FLOWING SIDE-SHOULDER BILLOWING WAVES behind Left Shoulder (+X)!
            front_parts.append(
                sweep_hair_clump(
                    "HairFrontL_FlowBillowTop",
                    [
                        (0.360,  0.005, 2.02),
                        (0.448,  0.025, 1.81),
                        (0.442,  0.055, 1.65),
                        (0.545,  0.085, 1.49),
                        (0.625,  0.110, 1.35),
                        (0.575,  0.115, 1.23),
                        (0.515,  0.105, 1.24),
                    ],
                    mat_hair,
                    col_hair,
                    width_mid=0.168,
                    thick_mid=0.084,
                    width_root=0.56,
                    width_tip=0.05,
                    groove_depth=0.17,
                    flute_ridges=3,
                    twist_deg=42.0,
                    n_samples=22,
                    ref_center=(0, 0.06, 1.58),
                    root_tuck=0.020,
                )
            )
            front_parts.append(
                sweep_hair_clump(
                    "HairFrontL_FlowBillowLower",
                    [
                        (0.352,  0.082, 2.05),
                        (0.432,  0.105, 1.82),
                        (0.435,  0.145, 1.60),
                        (0.512,  0.155, 1.40),
                        (0.548,  0.150, 1.23),
                        (0.470,  0.138, 1.12),
                        (0.405,  0.125, 1.135),
                    ],
                    mat_hair,
                    col_hair,
                    width_mid=0.186,
                    thick_mid=0.088,
                    width_root=0.60,
                    width_tip=0.06,
                    groove_depth=0.16,
                    flute_ridges=3,
                    twist_deg=32.0,
                    n_samples=22,
                    ref_center=(0, 0.08, 1.54),
                    root_tuck=0.020,
                )
            )
            front_parts.append(
                sweep_hair_clump(
                    "HairFrontL_FlowWispTip",
                    [
                        (0.485, 0.075, 1.54),
                        (0.585, 0.095, 1.42),
                        (0.665, 0.118, 1.32),
                        (0.625, 0.115, 1.27),
                    ],
                    mat_hair,
                    col_hair,
                    width_mid=0.056,
                    thick_mid=0.034,
                    width_root=0.48,
                    width_tip=0.04,
                    groove_depth=0.12,
                    n_samples=14,
                    flute_ridges=2,
                    ref_center=(0, 0.08, 1.42),
                )
            )
        join_objs(front_parts, f"SM_Hair_Front{suf}", col_hair)

    # 4D. Full Layered Cascading Wavy Back Hair Volume (Internal Backing + 11 Continuous S-Wave Clumps!)
    bmesh_core = bpy.data.meshes.new("Hair_BackCore_Mesh")
    bobj_core = bpy.data.objects.new("Hair_BackCore", bmesh_core)
    link_to_collection(bobj_core, col_hair)
    bm = bmesh.new()
    n_rings, n_segs = 22, 26
    rverts = []
    for ri in range(n_rings):
        t = ri / (n_rings - 1)
        zb = 1.09 + t * 1.15
        top_e = math.sin(min(1.0, (1.0 - t) / 0.32) * math.pi * 0.5)
        bot_e = math.sin(min(1.0, t / 0.24) * math.pi * 0.5)
        env = top_e * bot_e
        rx = 0.05 + 0.312 * env
        ry = 0.03 + 0.128 * env
        cy = 0.175 + 0.020 * math.sin((1.0 - t) * math.pi * 2.5) * env - (max(0.0, (t - 0.55) / 0.45) ** 1.6) * 0.12
        ring = []
        for si in range(n_segs):
            ang = (si / n_segs) * math.tau
            vx = math.sin(ang) * rx
            vy = cy - math.cos(ang) * ry
            if vy < 0.10 and t < 0.72:
                vy = 0.10 + (vy - 0.10) * 0.20
            vz = zb + ((1.0 - t) ** 2.2) * (0.12 * (abs(math.sin(ang)) ** 1.7))
            ring.append(bm.verts.new((vx, vy, vz)))
        rverts.append(ring)
    for ri in range(n_rings - 1):
        for si in range(n_segs):
            ns = (si + 1) % n_segs
            bm.faces.new((rverts[ri][si], rverts[ri][ns], rverts[ri + 1][ns], rverts[ri + 1][si]))
    bm.faces.new(list(reversed(rverts[0])))
    bm.faces.new(rverts[-1])
    bm.normal_update()
    bm.to_mesh(bmesh_core)
    bm.free()
    buvl = bmesh_core.uv_layers.new(name="UVMap")
    for poly in bmesh_core.polygons:
        poly.use_smooth = True
        for li in poly.loop_indices:
            v = bmesh_core.vertices[bmesh_core.loops[li].vertex_index].co
            buvl.data[li].uv = ((0.5 + math.atan2(v.x, -(v.y - 0.18)) / math.tau) * 3.0, max(0.0, min(1.0, (v.z - 1.09) / 1.15)))
    bmesh_core.materials.append(mat_hair)

    back_parts = [bobj_core]
    # 11 Seamless Crown-to-Hem Cascading Back Hair Clumps (start ON TOP OF CROWN APEX -> ZERO back sawtooth ledge!)
    back_xs = [-0.32, -0.256, -0.192, -0.128, -0.064, 0.0, 0.064, 0.128, 0.192, 0.256, 0.32]
    for idx, bx in enumerate(back_xs):
        sw = 1 if bx >= 0 else -1
        end_z = 1.04 + (abs(bx) / 0.34) ** 1.8 * 0.15
        y_arch = 1.0 - (abs(bx) / 0.44) ** 2 * 0.30
        back_parts.append(
            sweep_hair_clump(
                f"HairBackWave_{idx}",
                [
                    (bx * 0.08, 0.055 * y_arch, 2.305),  # Starts cleanly at top crown dome (ZERO scalp intersection!)
                    (bx * 0.38, 0.220 * y_arch, 2.240),  # Smooth round skull dome curve over upper rear head!
                    (bx * 0.72, 0.338 * y_arch, 2.055),  # Flows seamlessly past occipital curve
                    (bx * 0.90, 0.372 * y_arch, 1.790),  # Lush mid-back cascading flow
                    (bx * 0.94, 0.380 * y_arch, 1.490),  # Full billowing wavy lower back
                    (bx * 0.82, 0.318 * y_arch, end_z + 0.11),
                    (bx * 0.68 - sw * 0.020, 0.238 * y_arch, end_z),
                ],
                mat_hair,
                col_hair,
                width_mid=0.168,
                thick_mid=0.064,
                width_root=0.58,
                width_tip=0.07,
                groove_depth=0.14,
                twist_deg=sw * 24.0,
                n_samples=24,
                flute_ridges=3,
                ref_center=(0, 0.04, 1.88),
                curl_turns=1.45,
                curl_amp_x=sw * 0.044,
                curl_amp_y=0.036,
                curl_phase=abs(bx) * 2.4 + (0.55 if idx % 2 == 0 else 0.0),
                root_tuck=0.010,
                z_radial_weight=0.92,
                curl_start_u=0.34,
            )
        )
    join_objs(back_parts, "SM_Hair_Back", col_hair)


def render_checkpoint1():
    scene = bpy.context.scene
    scene.render.engine = 'BLENDER_EEVEE'
    scene.render.resolution_x = 640
    scene.render.resolution_y = 640

    world = bpy.data.worlds.new("CP1_World")
    scene.world = world
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = hex_to_rgba("#222428")
        bg.inputs["Strength"].default_value = 0.55

    # Clean 3-point Collectible Studio Lighting matching Image 1 dark studio backdrop!
    key_d = bpy.data.lights.new("CP1_Key", type='AREA')
    key_d.energy = 110
    key_d.size = 2.6
    key_d.color = (1.0, 0.97, 0.94)
    key = bpy.data.objects.new("CP1_Key", key_d)
    bpy.context.scene.collection.objects.link(key)
    key.location = Vector((-1.6, -2.4, 2.7))
    key.rotation_euler = (Vector((0, 0, 1.85)) - key.location).to_track_quat('-Z', 'Y').to_euler()

    fill_d = bpy.data.lights.new("CP1_Fill", type='AREA')
    fill_d.energy = 60
    fill_d.size = 3.2
    fill_d.color = (0.94, 0.94, 1.0)
    fill = bpy.data.objects.new("CP1_Fill", fill_d)
    bpy.context.scene.collection.objects.link(fill)
    fill.location = Vector((2.2, -2.0, 2.1))
    fill.rotation_euler = (Vector((0, 0, 1.85)) - fill.location).to_track_quat('-Z', 'Y').to_euler()

    rim_d = bpy.data.lights.new("CP1_Rim", type='AREA')
    rim_d.energy = 135
    rim_d.size = 2.4
    rim_d.color = (0.92, 0.90, 1.0)
    rim = bpy.data.objects.new("CP1_Rim", rim_d)
    bpy.context.scene.collection.objects.link(rim)
    rim.location = Vector((0.4, 2.4, 2.6))
    rim.rotation_euler = (Vector((0, 0, 1.85)) - rim.location).to_track_quat('-Z', 'Y').to_euler()

    cam_d = bpy.data.cameras.new("CP1_Cam")
    cam_d.lens = 58
    cam = bpy.data.objects.new("CP1_Cam", cam_d)
    bpy.context.scene.collection.objects.link(cam)
    scene.camera = cam

    views = [
        ("cp1_front.png", (0.0, -2.15, 1.78), (0.0, 0.0, 1.74)),
        ("cp1_3q.png", (-1.15, -1.85, 1.84), (0.0, 0.0, 1.74)),
        ("cp1_side.png", (-2.15, 0.0, 1.78), (0.0, 0.0, 1.74)),
        ("cp1_back.png", (0.0, 2.15, 1.78), (0.0, 0.0, 1.74)),
    ]
    for fname, loc, tgt in views:
        cam.location = Vector(loc)
        cam.rotation_euler = (Vector(tgt) - cam.location).to_track_quat('-Z', 'Y').to_euler()
        scene.render.filepath = os.path.join(OUT_DIR, fname)
        bpy.ops.render.render(write_still=True)

    # Clean up temporary studio cam/lights? Keep a nice camera & lights for user viewport!
    cam.location = Vector((0.0, -3.2, 1.55))
    cam.rotation_euler = (Vector((0, 0, 1.25)) - cam.location).to_track_quat('-Z', 'Y').to_euler()


if __name__ == "__main__":
    build_stage1()
    render_checkpoint1()
    print("STAGE 1 CHECKPOINT COMPLETE!")
