r"""
STAGE 2 (V2 QA-FIXED) — EXTREME REFERENCE MATCH BODY, 5-FINGER HANDS, CLOTHES, CHUNKY SNEAKERS & ACCESSORIES
Fixes every Checkpoint 2 finding cleanly:
  - Seamless cylindrical UV seam (segs+1 column -> ZERO back-of-jeans UV zigzag!)
  - Seamless high-waist denim pelvis blending organically into wide-leg flared trousers (ZERO flat apron ledge!)
  - Zero back belt-loop poke-through through cream jacket
  - Softly rounded oversized cream jacket shoulders + bold readable brushstroke front graphics
  - Plump cute collectible 5-finger articulated hands smoothly blended at wrist
  - True articulated silver wristwatch wrapped snugly on LEFT wrist with front-visible round watch face (ZERO orbiting links!)
  - Chunky tall white & pale blush-pink platform sneakers clearly visible beneath wide denim cuffs (exact Image 1!)
"""

import os
import math
import bpy
import bmesh
from mathutils import Vector, Euler

from hero_stage1_head_hair import (
    TEX_DIR,
    OUT_DIR,
    sq_pow,
    ensure_collection,
    link_to_collection,
    make_mat,
    join_objs,
    sweep_tube,
)


def make_lathed_super(name, rings, segs, mat, col, super_p=1.0, close_top=True, close_bot=True, uv_mode="cyl"):
    """
    Create clean quad-topology sculpted organic/beveled-box mesh from rings with seam-free UVs!
    Uses (segs + 1) columns with matching start/end positions when uv_mode == 'cyl' so U runs cleanly
    0.0 -> 1.0 around the mesh with ZERO UV back-seam wraparound stretch!
    """
    mesh = bpy.data.meshes.new(name + "_Mesh")
    obj = bpy.data.objects.new(name, mesh)
    link_to_collection(obj, col)

    bm = bmesh.new()
    ring_verts = []
    # Start angle at +pi (back center) so angle 0 (front -Y) maps right to u = 0.5 and seam is clean!
    for r_idx, r in enumerate(rings):
        cx, cy, z, rx, ry = r[0], r[1], r[2], r[3], r[4]
        fold_amp = r[5] if len(r) > 5 else 0.0
        t = r_idx / max(1, len(rings) - 1)
        rv = []
        for i in range(segs + 1):
            frac = i / segs
            a = -math.pi + frac * math.tau  # -pi (back) -> 0 (front) -> +pi (back)
            sa, ca = math.sin(a), math.cos(a)
            fx = sq_pow(sa, super_p) * rx
            fy = -sq_pow(ca, super_p) * ry
            if fold_amp > 0.0:
                drape = 1.0 + fold_amp * (
                    0.55 * math.sin(a * 4.0 + t * 2.4)
                    + 0.30 * math.cos(a * 7.0 - t * 3.1)
                )
                fx *= drape
                fy *= drape
            rv.append(bm.verts.new((cx + fx, cy + fy, z)))
        ring_verts.append(rv)

    for ri in range(len(ring_verts) - 1):
        r0, r1 = ring_verts[ri], ring_verts[ri + 1]
        for i in range(segs):
            bm.faces.new((r0[i], r0[i + 1], r1[i + 1], r1[i]))

    if close_bot and ring_verts:
        bm.faces.new(list(reversed(ring_verts[0][:-1])))
    if close_top and ring_verts:
        bm.faces.new(ring_verts[-1][:-1])

    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()

    # Exact grid UVs via vertex index order -> ZERO UV seam artifact!
    uvl = mesh.uv_layers.new(name="UVMap")
    uvl.active = True
    uvl.active_render = True
    n_rings = len(rings)
    cols = segs + 1
    zs = [v.co.z for v in mesh.vertices]
    xs = [v.co.x for v in mesh.vertices]
    zmin, zmax = min(zs), max(zs)
    xmin, xmax = min(xs), max(xs)

    for poly in mesh.polygons:
        poly.use_smooth = True
        for li in poly.loop_indices:
            vi = mesh.loops[li].vertex_index
            v = mesh.vertices[vi].co
            ri = vi // cols
            ci = vi % cols
            vv = (v.z - zmin) / max(1e-4, zmax - zmin)
            if uv_mode == "planar":
                u = (v.x - xmin) / max(1e-4, xmax - xmin)
            else:
                u = ci / segs
            uvl.data[li].uv = (max(0.0, min(1.0, u)), max(0.0, min(1.0, vv)))

    mesh.materials.append(mat)
    return obj


def make_beveled_box_local(name, loc, size_xyz, bevel_width, mat, col, segs=3, rot_deg=(0, 0, 0)):
    """Build a beveled box cleanly in BMesh at `loc` with local rotation (NEVER orbits world origin!)."""
    mesh = bpy.data.meshes.new(name + "_Mesh")
    obj = bpy.data.objects.new(name, mesh)
    link_to_collection(obj, col)

    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    sx, sy, sz = size_xyz
    for v in bm.verts:
        v.co.x *= sx
        v.co.y *= sy
        v.co.z *= sz
    bmesh.ops.bevel(
        bm,
        geom=list(bm.edges),
        offset=bevel_width,
        segments=segs,
        affect='EDGES',
        clamp_overlap=True,
    )
    rot_m = Euler(tuple(math.radians(a) for a in rot_deg), 'XYZ').to_matrix()
    loc_v = Vector(loc)
    for v in bm.verts:
        v.co = (rot_m @ v.co) + loc_v
    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()

    for p in mesh.polygons:
        p.use_smooth = True
    mesh.materials.append(mat)
    return obj


def _hand_frame(side, wrist_pos, elbow_pos):
    """Rest-pose hand frame: u = finger direction, p = palm normal (medial), t = thumb side (forward)."""
    u = (Vector(wrist_pos) - Vector(elbow_pos)).normalized()
    p0 = Vector((-side, 0.0, 0.0))
    p = (p0 - u * u.dot(p0)).normalized()
    t = u.cross(p) * (-side)
    return Vector(wrist_pos), u, p, t


def _lathe_local(name, frame, stations, mat, col, segs=20, super_p=0.56):
    """Closed rounded-box loft along the hand axis. stations: (lu, half_p, half_t, off_p, off_t)."""
    W, u, p, t = frame
    me = bpy.data.meshes.new(name + "_Mesh")
    ob = bpy.data.objects.new(name, me)
    link_to_collection(ob, col)
    bm = bmesh.new()
    rings = []
    for lu, hp, ht, op, ot in stations:
        c = W + u * lu + p * op + t * ot
        ring = []
        for j in range(segs):
            a = (j / segs) * math.tau
            ring.append(bm.verts.new(c + p * (sq_pow(math.cos(a), super_p) * hp) + t * (sq_pow(math.sin(a), super_p) * ht)))
        rings.append(ring)
    for k in range(len(rings) - 1):
        for j in range(segs):
            nj = (j + 1) % segs
            bm.faces.new((rings[k][j], rings[k][nj], rings[k + 1][nj], rings[k + 1][j]))
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    bm.normal_update()
    bm.to_mesh(me)
    bm.free()
    for poly in me.polygons:
        poly.use_smooth = True
    me.materials.append(mat)
    return ob


def _local_pts(frame, pts):
    W, u, p, t = frame
    return [tuple(W + u * a + p * b + t * c) for a, b, c in pts]


def build_mitten_hand(side, wrist_pos, elbow_pos, mat_skin, col):
    """
    V8 SIMPLE ROBLOX-STYLE HAND (all poses except the special gestures):
    one chunky rounded mitten block (fingers together, gently curled toward the palm)
    + a soft thumb nub. Palm faces the thigh at rest, thumb points forward —
    anatomically correct on BOTH sides (fixes the reversed palm of V7).
    """
    suf = "R" if side == -1 else "L"
    fr = _hand_frame(side, wrist_pos, elbow_pos)
    stations = [
        (-0.032, 0.080, 0.072, 0.000, 0.000),   # tucked inside the forearm cuff
        ( 0.000, 0.083, 0.078, 0.000, 0.000),   # wrist
        ( 0.040, 0.078, 0.088, 0.004, 0.000),   # palm
        ( 0.085, 0.070, 0.092, 0.010, 0.000),   # knuckles
        ( 0.122, 0.064, 0.089, 0.017, -0.002),  # fingers (curl toward palm)
        ( 0.148, 0.054, 0.077, 0.023, -0.004),
        ( 0.165, 0.038, 0.056, 0.026, -0.005),
        ( 0.174, 0.016, 0.024, 0.027, -0.005),  # rounded fingertip cap
    ]
    parts = [_lathe_local(f"HandMitten_{suf}", fr, stations, mat_skin, col)]
    thumb = sweep_tube(
        f"HandMittenThumb_{suf}",
        _local_pts(fr, [(0.018, 0.026, 0.060), (0.060, 0.046, 0.078), (0.098, 0.058, 0.080)]),
        [0.030, 0.027, 0.023],
        mat_skin, col, segs=12, n_samples=10,
    )
    parts.append(thumb)
    return join_objs(parts, f"SM_Revva_Hand_{suf}", col)


def build_gesture_hand(side, wrist_pos, elbow_pos, kind, mat_skin, col):
    """
    V8 GESTURE HANDS (shown only in their pose, toggled in-game like the eyes):
      peace -> index + middle up in a chunky V, ring + pinky folded, thumb across them (reference!)
      rock  -> index + pinky up, middle + ring folded, thumb across them
    Same rest frame as the mitten, so they bind rigidly to the Hand bone.
    """
    suf = "R" if side == -1 else "L"
    fr = _hand_frame(side, wrist_pos, elbow_pos)
    palm = [
        (-0.032, 0.080, 0.072, 0.000, 0.000),
        ( 0.000, 0.083, 0.078, 0.000, 0.000),
        ( 0.045, 0.076, 0.089, 0.002, 0.000),
        ( 0.090, 0.068, 0.091, 0.004, 0.000),
        ( 0.116, 0.058, 0.083, 0.006, 0.000),
        ( 0.130, 0.036, 0.058, 0.006, 0.000),
        ( 0.136, 0.012, 0.022, 0.006, 0.000),
    ]
    parts = [_lathe_local(f"HandGesturePalm_{kind}_{suf}", fr, palm, mat_skin, col)]

    # finger lanes across the knuckles (t axis: + = thumb side)
    lanes = {"Index": (0.050, 0.0265, 0.118, 9.0), "Middle": (0.004, 0.0270, 0.124, -7.0),
             "Ring": (-0.040, 0.0250, 0.112, -10.0), "Pinky": (-0.072, 0.0215, 0.094, -14.0)}
    extended = {"peace": ("Index", "Middle"), "rock": ("Index", "Pinky")}[kind]
    for fn, (lt, rad, flen, splay) in lanes.items():
        if fn in extended:
            sp = math.radians(splay)
            base = (0.100, -0.004, lt)
            mid = (0.100 + flen * 0.55 * math.cos(sp), -0.006, lt + flen * 0.55 * math.sin(sp))
            tip = (0.100 + flen * math.cos(sp), -0.004, lt + flen * math.sin(sp))
            parts.append(sweep_tube(f"HandGesture{fn}_{kind}_{suf}", _local_pts(fr, [base, mid, tip]),
                                    [rad, rad * 0.97, rad * 0.90], mat_skin, col, segs=12, n_samples=12))
        else:
            # folded finger: short hook curling onto the palm
            curl = [(0.104, 0.004, lt), (0.134, 0.036, lt), (0.124, 0.074, lt), (0.094, 0.084, lt * 0.95)]
            parts.append(sweep_tube(f"HandGesture{fn}_{kind}_{suf}", _local_pts(fr, curl),
                                    [rad * 0.98, rad, rad * 0.96, rad * 0.90], mat_skin, col, segs=12, n_samples=12))

    # thumb folded across the curled fingers on the palm side
    thumb = [(0.020, 0.030, 0.066), (0.058, 0.080, 0.050), (0.080, 0.098, 0.004), (0.088, 0.100, -0.040)]
    parts.append(sweep_tube(f"HandGestureThumb_{kind}_{suf}", _local_pts(fr, thumb),
                            [0.030, 0.028, 0.025, 0.022], mat_skin, col, segs=12, n_samples=14))
    obj = join_objs(parts, f"SM_Revva_Hand{kind.capitalize()}_{suf}", col)
    obj.hide_viewport = True
    obj.hide_render = True
    return obj


def make_rounded_slab(name, cx, cy, z0, z1, rx, ry, mat, col, super_p=0.44, top_scale=1.0, bot_scale=1.0, segs=24):
    """Build a 100% glitch-free, silky-smooth quad rounded-box collectible slab (ZERO BMesh bevel spikes!)."""
    h = z1 - z0
    b = min(h * 0.24, 0.016)
    rings = [
        (cx, cy, z0,          rx * bot_scale * 0.92, ry * bot_scale * 0.92),
        (cx, cy, z0 + b * 0.4, rx * bot_scale * 0.985, ry * bot_scale * 0.985),
        (cx, cy, z0 + b,       rx * bot_scale,        ry * bot_scale),
        (cx, cy, z1 - b,       rx * top_scale,        ry * top_scale),
        (cx, cy, z1 - b * 0.4, rx * top_scale * 0.985, ry * top_scale * 0.985),
        (cx, cy, z1,           rx * top_scale * 0.92, ry * top_scale * 0.92),
    ]
    return make_lathed_super(name, rings, segs=segs, mat=mat, col=col, super_p=super_p, close_top=True, close_bot=True)


def build_chunky_sneaker(side, foot_x, mat_white, mat_pink, mat_sole, col):
    """
    EXACT IMAGE 1 White & Pale Blush-Pink Chunky Collectible Platform Sneakers!
    100% clean quad-lofted geometry (ZERO bevel spikes or crinkles!):
    - Thick crisp white rounded-rectangle platform sole (z = 0.00 .. 0.090) w/ subtle midsole seam
    - Smooth plump white sneaker upper & rounded-box toe box projecting forward beneath wide jeans
    - Clean pale blush-pink sculpted outer/inner side overlay panels, padded pink tongue,
      crisp diagonal criss-cross pink shoelaces on vamp, & pink heel counter!
    """
    suf = "R" if side == -1 else "L"
    parts = []

    # 1. Thick Chunky White Platform Sole (lower tread + crisp beveled midsole platform, z = 0.00 .. 0.090!)
    parts.append(
        make_rounded_slab(
            f"Shoe_SoleLower_{suf}",
            foot_x, -0.068, 0.000, 0.036, 0.152, 0.222,
            mat_sole, col, super_p=0.40, top_scale=1.02, bot_scale=0.98, segs=28,
        )
    )
    parts.append(
        make_rounded_slab(
            f"Shoe_SoleUpper_{suf}",
            foot_x, -0.068, 0.034, 0.088, 0.156, 0.226,
            mat_sole, col, super_p=0.40, top_scale=0.99, bot_scale=1.01, segs=28,
        )
    )
    # Subtle soft pale-pink welt pinstripe separating sole & white leather upper
    parts.append(
        make_rounded_slab(
            f"Shoe_WeltRim_{suf}",
            foot_x, -0.066, 0.084, 0.096, 0.148, 0.216,
            mat_pink, col, super_p=0.44, segs=26,
        )
    )

    # 2. Smooth Plump White Leather Sneaker Upper + Rounded Toe Box (100% clean lofted dome!)
    upper_rings = [
        (foot_x, -0.066, 0.092, 0.145, 0.210),  # Snug onto chunky platform sole
        (foot_x, -0.064, 0.116, 0.144, 0.206),  # Full vertical toe wall
        (foot_x, -0.056, 0.144, 0.138, 0.194),  # Soft rounded toe-box crest
        (foot_x, -0.036, 0.172, 0.130, 0.172),  # Sloping vamp up toward tongue
        (foot_x, -0.012, 0.198, 0.124, 0.148),  # Padded collar rim
        (foot_x,  0.005, 0.222, 0.112, 0.128),  # Tucks cleanly inside wide jeans cuff!
    ]
    parts.append(make_lathed_super(f"Shoe_Upper_{suf}", upper_rings, segs=28, mat=mat_white, col=col, super_p=0.48))

    # Crisp White Mudguard Toe Cap Overlay hugging front toe cleanly
    mudguard_rings = [
        (foot_x, -0.172, 0.090, 0.138, 0.106),
        (foot_x, -0.174, 0.114, 0.136, 0.104),
        (foot_x, -0.168, 0.136, 0.126, 0.094),
        (foot_x, -0.156, 0.150, 0.106, 0.076),
    ]
    parts.append(make_lathed_super(f"Shoe_ToeOverlay_{suf}", mudguard_rings, segs=22, mat=mat_white, col=col, super_p=0.48))

    # 3. Pale Blush-Pink Collectible Side Accent Panels & Heel Counter (exact Image 1!)
    for s_side in (-1, 1):
        # Smooth rounded pale-pink side wing accent curving neatly along outer/inner sneaker wall!
        side_pts = [
            (foot_x + s_side * 0.142, -0.148, 0.114),
            (foot_x + s_side * 0.145, -0.075, 0.126),
            (foot_x + s_side * 0.144,  0.015, 0.142),
            (foot_x + s_side * 0.136,  0.098, 0.152),
        ]
        parts.append(
            sweep_tube(
                f"Shoe_PinkSideBand_{suf}_{s_side}",
                side_pts,
                [0.014, 0.024, 0.026, 0.020],
                mat_pink,
                col,
                segs=10,
                rect_bevel=True,
                n_samples=14,
            )
        )

    # Pale Blush-Pink Heel Tab wrapping back of sneaker
    heel_pts = [
        (foot_x - 0.092, 0.118, 0.135),
        (foot_x - 0.048, 0.138, 0.145),
        (foot_x,         0.144, 0.150),
        (foot_x + 0.048, 0.138, 0.145),
        (foot_x + 0.092, 0.118, 0.135),
    ]
    parts.append(sweep_tube(f"Shoe_PinkHeel_{suf}", heel_pts, [0.022, 0.028, 0.030, 0.028, 0.022], mat_pink, col, segs=10, rect_bevel=True, n_samples=14))

    # 4. Smooth Padded Pale-Pink Tongue & Crisp Criss-Cross Pink Shoelaces ON EXTERIOR VAMP (100% visible below jeans cuff!)
    tongue_rings = [
        (foot_x, -0.215, 0.142, 0.072, 0.030),
        (foot_x, -0.185, 0.165, 0.076, 0.032),
        (foot_x, -0.148, 0.186, 0.074, 0.030),
        (foot_x, -0.118, 0.204, 0.064, 0.022),
    ]
    parts.append(make_lathed_super(f"Shoe_PinkTongue_{suf}", tongue_rings, segs=18, mat=mat_pink, col=col, super_p=0.58))

    # 3 Crisp Criss-Cross Pale-Pink Shoelace Straps sitting cleanly ON TOP of the white upper & pink tongue!
    lace_rows = [(-0.228, 0.154), (-0.194, 0.170), (-0.160, 0.186)]
    for li, (ly, lz) in enumerate(lace_rows):
        for diag in (-1, 1):
            lpts = [
                (foot_x - 0.070, ly - diag * 0.015, lz - 0.004),
                (foot_x,         ly - 0.016,        lz + 0.010),
                (foot_x + 0.070, ly + diag * 0.015, lz - 0.004),
            ]
            parts.append(
                sweep_tube(f"Shoe_Lace_{suf}_{li}_{diag}", lpts, [0.009, 0.010, 0.009], mat_pink, col, segs=8, n_samples=10)
            )

    return join_objs(parts, f"SM_Revva_Shoe_{suf}", col)


def build_stage2():
    col_body = ensure_collection("COL_Revva_Body")
    col_cloth = ensure_collection("COL_Revva_Clothing")
    col_acc = ensure_collection("COL_Revva_Accessories")

    mat_skin = bpy.data.materials.get("Revva_Skin") or make_mat("Revva_Skin", "#fcd6c2", roughness=0.62, specular=0.28, subsurface=0.06)
    mat_tee = make_mat("Revva_WhiteTee", "#fcf9f5", roughness=0.84, specular=0.18)
    mat_jacket = make_mat(
        "Revva_CreamJacket",
        "#ffffff",
        roughness=0.82,
        specular=0.18,
        image_path=os.path.join(TEX_DIR, "hero_jacket_cream.png"),
    )
    mat_jacket_plain = make_mat("Revva_CreamJacketPlain", "#f2e0b8", roughness=0.82, specular=0.18)
    mat_jeans = make_mat(
        "Revva_DenimJeans",
        "#ffffff",
        roughness=0.88,
        specular=0.16,
        image_path=os.path.join(TEX_DIR, "hero_jeans_denim.png"),
        normal_path=os.path.join(TEX_DIR, "hero_jeans_normal.png"),
        normal_strength=0.34,
    )
    mat_jeans_waist = make_mat("Revva_DenimWaist", "#6f93be", roughness=0.88, specular=0.16)
    mat_shoe_white = make_mat("Revva_ShoeWhite", "#faf6f5", roughness=0.64, specular=0.26)
    mat_shoe_sole = make_mat("Revva_ShoeSole", "#f4efef", roughness=0.70, specular=0.22)
    mat_shoe_pink = make_mat("Revva_ShoePalePink", "#f3cad6", roughness=0.66, specular=0.24)
    mat_silver = make_mat("Revva_SilverMetal", "#cfd6e0", roughness=0.18, metallic=0.88, specular=0.78)
    mat_silver_dark = make_mat("Revva_SilverDark", "#7a8290", roughness=0.26, metallic=0.84, specular=0.65)
    mat_watch_face = make_mat("Revva_WatchFace", "#f6f8fc", roughness=0.14, metallic=0.08, specular=0.85)

    # =====================================================================
    #  1. NECK & NATURAL FEMININE STYLIZED TORSO + WHITE FITTED INNER TEE
    # =====================================================================
    make_lathed_super(
        "SM_Revva_Neck",
        [
            (0, 0.00, 1.48, 0.135, 0.120),
            (0, 0.00, 1.56, 0.104, 0.096),
            (0, 0.00, 1.66, 0.106, 0.098),
        ],
        segs=18,
        mat=mat_skin,
        col=col_body,
    )

    make_lathed_super(
        "SM_Revva_ChestSkin",
        [
            (0, -0.005, 1.42, 0.210, 0.145),
            (0, -0.004, 1.49, 0.225, 0.140),
            (0,  0.000, 1.54, 0.180, 0.125),
        ],
        segs=20,
        mat=mat_skin,
        col=col_body,
    )

    white_tee = make_lathed_super(
        "SM_Revva_WhiteTee",
        [
            (0,  0.008, 0.96, 0.262, 0.174, 0.00),
            (0,  0.006, 1.04, 0.246, 0.166, 0.025),
            (0,  0.002, 1.12, 0.242, 0.164, 0.028),
            (0, -0.004, 1.20, 0.250, 0.172, 0.020),
            (0, -0.018, 1.30, 0.268, 0.194, 0.010),  # Natural stylized feminine chest volume!
            (0, -0.014, 1.39, 0.264, 0.184, 0.008),
            (0, -0.004, 1.46, 0.242, 0.158, 0.00),
        ],
        segs=28,
        mat=mat_tee,
        col=col_cloth,
        super_p=0.86,
    )
    collar_pts = []
    for k in range(21):
        ang = -math.pi * 0.85 + (k / 20.0) * math.pi * 1.70
        cx = math.sin(ang) * 0.148
        cy = -math.cos(ang) * 0.135 - 0.022
        cz = 1.458 - max(0.0, math.cos(ang)) * 0.042
        collar_pts.append((cx, cy, cz))
    tee_collar = sweep_tube("Tee_ScoopCollar", collar_pts, [0.012] * len(collar_pts), mat_tee, col_cloth, segs=8, n_samples=22)
    join_objs([white_tee, tee_collar], "SM_Revva_WhiteTee", col_cloth)

    # =====================================================================
    #  2. OVERSIZED CREAM/BEIGE SHORT-SLEEVE JACKET (REAL 3D THICKNESS + FOLDS + LAPELS!)
    # =====================================================================
    def build_thick_jacket_panel(name, ang_start_deg, ang_end_deg, mat_use, u_range=(0.0, 1.0), thickness=0.018):
        mesh = bpy.data.meshes.new(name + "_Mesh")
        obj = bpy.data.objects.new(name, mesh)
        link_to_collection(obj, col_cloth)
        bm = bmesh.new()

        profile = [
            (0.895, 0.358, 0.254, 0.026),  # Relaxed flared open bottom hem right below jeans waistband!
            (1.000, 0.334, 0.234, 0.022),
            (1.145, 0.310, 0.220, 0.018),
            (1.300, 0.316, 0.232, 0.015),
            (1.435, 0.314, 0.214, 0.012),
            (1.525, 0.292, 0.180, 0.008),
            (1.558, 0.188, 0.138, 0.000),
        ]
        n_a = 18
        rows = []
        for r_i, (z, rx, ry, fold_a) in enumerate(profile):
            t_z = r_i / (len(profile) - 1)
            row = []
            for a_i in range(n_a):
                f = a_i / (n_a - 1)
                ang = math.radians(ang_start_deg + (ang_end_deg - ang_start_deg) * f)
                sa, ca = math.sin(ang), math.cos(ang)
                fold = 1.0 + fold_a * (math.sin(f * math.pi * 3.0 + t_z * 2.0) * 0.65 + math.cos(f * math.pi * 5.0) * 0.35)
                row.append(bm.verts.new((sa * rx * fold, -ca * ry * fold, z)))
            rows.append(row)

        for ri in range(len(rows) - 1):
            for ai in range(n_a - 1):
                bm.faces.new((rows[ri][ai], rows[ri][ai + 1], rows[ri + 1][ai + 1], rows[ri + 1][ai]))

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
                ang = math.degrees(math.atan2(v.x, -v.y))
                fu = max(0.0, min(1.0, (ang - ang_start_deg) / max(1e-4, ang_end_deg - ang_start_deg)))
                u = u_range[0] + (u_range[1] - u_range[0]) * fu
                vv = max(0.0, min(1.0, (v.z - 0.895) / (1.558 - 0.895)))
                uvl.data[li].uv = (u, vv)

        mesh.materials.append(mat_use)
        sol = obj.modifiers.new("FabricThickness", 'SOLIDIFY')
        sol.thickness = thickness
        sol.offset = -0.35
        sol.use_rim = True
        bpy.context.view_layer.objects.active = obj
        bpy.ops.object.modifier_apply(modifier=sol.name)
        for p in obj.data.polygons:
            p.use_smooth = True
        return obj

    jacket_parts = [
        build_thick_jacket_panel("Jacket_FlapR", -96.0, -24.0, mat_jacket, u_range=(0.04, 0.48), thickness=0.018),
        build_thick_jacket_panel("Jacket_FlapL", 24.0, 96.0, mat_jacket, u_range=(0.52, 0.96), thickness=0.018),
        build_thick_jacket_panel("Jacket_Back", 88.0, 272.0, mat_jacket_plain, u_range=(0.0, 1.0), thickness=0.018),
    ]

    for side, suf in [(-1, "R"), (1, "L")]:
        lapel_pts = [
            (side * 0.145, -0.234, 0.908),
            (side * 0.140, -0.228, 1.080),
            (side * 0.142, -0.234, 1.270),
            (side * 0.146, -0.212, 1.435),
            (side * 0.170, -0.155, 1.528),
            (side * 0.142, -0.020, 1.568),
            (side * 0.045,  0.115, 1.565),
        ]
        jacket_parts.append(
            sweep_tube(
                f"Jacket_Lapel_{suf}",
                lapel_pts,
                [0.017, 0.019, 0.021, 0.026, 0.034, 0.036, 0.030],
                mat_jacket_plain,
                col_cloth,
                segs=10,
                rect_bevel=True,
                n_samples=22,
            )
        )
    join_objs(jacket_parts, "SM_Revva_JacketTorso", col_cloth)

    # =====================================================================
    #  3. SOFT-SHOULDERED SHORT SLEEVES + PLUSH COLLECTIBLE ARMS + 5-FINGER HANDS
    # =====================================================================
    ARM_COORDS = {}
    for side, suf in [(-1, "R"), (1, "L")]:
        sh = Vector((side * 0.348, 0.00, 1.455))
        el = Vector((side * 0.425, 0.00, 1.165))
        wr = Vector((side * 0.482, 0.00, 0.905))
        ARM_COORDS[suf] = (sh, el, wr)

        # Soft rounded-shoulder oversized short sleeve (NO sharp tent peak — smooth cozy rounded shoulder dome!)
        sl_dir = (el - sh).normalized()
        sl_n = Vector((0, -1, 0))
        sl_b = sl_dir.cross(sl_n).normalized()
        sl_mesh = bpy.data.meshes.new(f"SM_Revva_Sleeve_{suf}_Mesh")
        sl_obj = bpy.data.objects.new(f"SM_Revva_Sleeve_{suf}", sl_mesh)
        link_to_collection(sl_obj, col_cloth)
        bm = bmesh.new()
        sl_stations = [
            (-0.070, 0.068, 0.088, 0.00,  0.032),  # Rounded upper shoulder seam tucked into torso
            (-0.035, 0.118, 0.132, 0.00,  0.022),  # Smooth soft shoulder curve
            ( 0.025, 0.146, 0.148, 0.014, 0.008),  # Soft rounded outer shoulder cap
            ( 0.105, 0.152, 0.150, 0.020, 0.000),  # Relaxed sleeve body
            ( 0.185, 0.157, 0.152, 0.024, 0.000),  # Soft sleeve drape crease
            ( 0.255, 0.162, 0.154, 0.018, 0.000),  # V8: cuff ends just above the elbow (no forearm clipping when bent)
        ]
        segs_s = 20
        s_rings = []
        for dist, rx, ry, fa, z_lift in sl_stations:
            center = sh + sl_dir * dist + Vector((-side * 0.012 * max(0.0, 1.0 - dist / 0.10), 0, z_lift))
            ring = []
            for j in range(segs_s):
                a = (j / segs_s) * math.tau
                sa, ca = math.sin(a), math.cos(a)
                f = 1.0 + fa * math.sin(a * 4.0 + dist * 10.0)
                px = sq_pow(sa, 0.68) * rx * f
                py = -sq_pow(ca, 0.68) * ry * f
                ring.append(bm.verts.new(center + sl_b * px + sl_n * py))
            s_rings.append(ring)
        for ri in range(len(s_rings) - 1):
            for j in range(segs_s):
                nj = (j + 1) % segs_s
                bm.faces.new((s_rings[ri][j], s_rings[ri][nj], s_rings[ri + 1][nj], s_rings[ri + 1][j]))
        bm.faces.new(list(reversed(s_rings[0])))
        bm.normal_update()
        bm.to_mesh(sl_mesh)
        bm.free()
        sl_mesh.materials.append(mat_jacket_plain)
        sol = sl_obj.modifiers.new("SleeveThick", 'SOLIDIFY')
        sol.thickness = 0.018
        sol.offset = -0.25
        sol.use_rim = True
        bpy.context.view_layer.objects.active = sl_obj
        bpy.ops.object.modifier_apply(modifier=sol.name)
        for p in sl_obj.data.polygons:
            p.use_smooth = True

        # Chunky Plush Collectible Arm (UpperArm + Elbow + Forearm, smoothly meeting plump palm!)
        arm_mesh = bpy.data.meshes.new(f"SM_Revva_Arm_{suf}_Mesh")
        arm_obj = bpy.data.objects.new(f"SM_Revva_Arm_{suf}", arm_mesh)
        link_to_collection(arm_obj, col_body)
        bm = bmesh.new()
        arm_stations = [
            (sh + Vector((-side * 0.04, 0, 0.01)), 0.092, 0.088),
            (sh.lerp(el, 0.25), 0.106, 0.100),
            (sh.lerp(el, 0.65), 0.108, 0.102),
            (sh.lerp(el, 0.90), 0.104, 0.098),
            (el,                0.102, 0.096),
            (el.lerp(wr, 0.12), 0.102, 0.096),
            (el.lerp(wr, 0.45), 0.104, 0.096),
            (el.lerp(wr, 0.80), 0.098, 0.088),
            (wr,                0.090, 0.078),  # Seamless transition into palm top!
        ]
        segs_a = 20
        a_rings = []
        for idx_s, (pt, rx, ry) in enumerate(arm_stations):
            if idx_s == 0:
                t_dir = (arm_stations[1][0] - pt).normalized()
            elif idx_s == len(arm_stations) - 1:
                t_dir = (pt - arm_stations[-2][0]).normalized()
            else:
                t_dir = (arm_stations[idx_s + 1][0] - arm_stations[idx_s - 1][0]).normalized()
            an = Vector((0, -1, 0))
            ab = t_dir.cross(an).normalized()
            ring = []
            for j in range(segs_a):
                a = (j / segs_a) * math.tau
                px = sq_pow(math.sin(a), 0.64) * rx
                py = -sq_pow(math.cos(a), 0.64) * ry
                ring.append(bm.verts.new(pt + ab * px + an * py))
            a_rings.append(ring)
        for ri in range(len(a_rings) - 1):
            for j in range(segs_a):
                nj = (j + 1) % segs_a
                bm.faces.new((a_rings[ri][j], a_rings[ri][nj], a_rings[ri + 1][nj], a_rings[ri + 1][j]))
        bm.faces.new(list(reversed(a_rings[0])))
        bm.faces.new(a_rings[-1])
        bm.normal_update()
        bm.to_mesh(arm_mesh)
        bm.free()
        for p in arm_mesh.polygons:
            p.use_smooth = True
        arm_mesh.materials.append(mat_skin)

        build_mitten_hand(side, wr, el, mat_skin, col_body)
        build_gesture_hand(side, wr, el, "rock", mat_skin, col_body)
        if side == -1:
            build_gesture_hand(side, wr, el, "peace", mat_skin, col_body)

    # =====================================================================
    #  4. METALLIC SILVER WRIST ACCESSORIES (ZERO ORBITING BUGS — EXACT IMAGE 1!)
    #     - Right Wrist (-X, Peace Hand): Silver Beaded Chain Bracelet
    #     - Left Wrist (+X, Hanging Hand): Articulated Metallic Silver Wristwatch w/ FRONT-FACING Round Dial!
    # =====================================================================
    # 4A. Right Wrist Silver Beaded Bracelet
    r_sh, r_el, r_wr = ARM_COORDS["R"]
    r_dir = (r_wr - r_el).normalized()
    r_n = Vector((0, -1, 0))
    r_b = r_dir.cross(r_n).normalized()
    br_center = r_el.lerp(r_wr, 0.85)
    br_parts = []
    n_beads = 16
    for k in range(n_beads):
        ang = (k / n_beads) * math.tau
        bx = sq_pow(math.sin(ang), 0.66) * 0.106
        by = -sq_pow(math.cos(ang), 0.66) * 0.094
        bpos = br_center + r_b * bx + r_n * by
        bpy.ops.mesh.primitive_uv_sphere_add(segments=10, ring_count=8, radius=0.019, location=bpos)
        bead = bpy.context.active_object
        for p in bead.data.polygons:
            p.use_smooth = True
        bead.data.materials.append(mat_silver if k % 2 == 0 else mat_silver_dark)
        link_to_collection(bead, col_acc)
        br_parts.append(bead)
    band_pts = []
    for k in range(19):
        ang = (k / 18.0) * math.tau
        bx = sq_pow(math.sin(ang), 0.66) * 0.100
        by = -sq_pow(math.cos(ang), 0.66) * 0.088
        band_pts.append(br_center + r_b * bx + r_n * by)
    br_parts.append(sweep_tube("Bracelet_Cord", band_pts, [0.009] * len(band_pts), mat_silver_dark, col_acc, segs=8, n_samples=20))
    join_objs(br_parts, "SM_Revva_SilverBracelet", col_acc)

    # 4B. Left Wrist Chunky Articulated Metallic Silver Wristwatch (ALL links built locally around w_center!)
    l_sh, l_el, l_wr = ARM_COORDS["L"]
    l_dir = (l_wr - l_el).normalized()
    l_n = Vector((0, -1, 0))  # Front (-Y)
    l_b = l_dir.cross(l_n).normalized()  # Outward (+X when arm points down-right!)
    # Ensure l_b points +X (outward on Left wrist!)
    if l_b.x < 0:
        l_b = -l_b
    w_center = l_el.lerp(l_wr, 0.84)
    w_parts = []

    # Continuous solid silver strap base hugging left wrist snugly
    w_strap_pts = []
    for k in range(21):
        ang = (k / 20.0) * math.tau
        lx = sq_pow(math.sin(ang), 0.64) * 0.103
        ly = sq_pow(math.cos(ang), 0.64) * 0.092  # +l_n is FRONT (-Y)!
        w_strap_pts.append(w_center + l_b * lx + l_n * ly)
    w_parts.append(sweep_tube("Watch_StrapBase", w_strap_pts, [0.020] * len(w_strap_pts), mat_silver, col_acc, segs=10, rect_bevel=True, n_samples=28))

    # 14 Articulated Embossed Metallic Link Segments placed EXACTLY around w_center!
    n_links = 14
    for k in range(n_links):
        ang = (k / n_links) * math.tau
        lx = sq_pow(math.sin(ang), 0.64) * 0.107
        ly = sq_pow(math.cos(ang), 0.64) * 0.096
        lpos = w_center + l_b * lx + l_n * ly
        # Tangent normal pointing radially out from wrist center
        rad_dir = (l_b * math.sin(ang) + l_n * math.cos(ang)).normalized()
        tang_dir = l_dir.cross(rad_dir).normalized()
        # Build link directly in BMesh along (tang_dir, rad_dir, l_dir) -> ZERO world-origin rotation bugs!
        lm = bpy.data.meshes.new(f"WatchLink_{k}_Mesh")
        lo = bpy.data.objects.new(f"WatchLink_{k}", lm)
        link_to_collection(lo, col_acc)
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0)
        for v in bm.verts:
            p_local = tang_dir * (v.co.x * 0.030) + rad_dir * (v.co.y * 0.016) + l_dir * (v.co.z * 0.046)
            v.co = lpos + p_local
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.004, segments=2, affect='EDGES', clamp_overlap=True)
        bm.normal_update()
        bm.to_mesh(lm)
        bm.free()
        for p in lm.polygons:
            p.use_smooth = True
        lm.materials.append(mat_silver if k % 2 == 0 else mat_silver_dark)
        w_parts.append(lo)

    # Prominent Round Metallic Silver Watch Case, Bezel & Pale Pearl Dial on FRONT-OUTER Left Wrist (exact Image 1!)
    dial_ang = math.radians(26)  # +26° from front (-Y) toward outer (+X) -> 100% visible in Front & 3/4!
    dial_rad = (l_b * math.sin(dial_ang) + l_n * math.cos(dial_ang)).normalized()
    dial_pos = w_center + l_b * (sq_pow(math.sin(dial_ang), 0.64) * 0.110) + l_n * (sq_pow(math.cos(dial_ang), 0.64) * 0.099)
    dial_rot = dial_rad.to_track_quat('Z', 'Y').to_euler()

    bpy.ops.mesh.primitive_cylinder_add(vertices=22, radius=0.048, depth=0.024, location=dial_pos, rotation=dial_rot)
    bezel = bpy.context.active_object
    for p in bezel.data.polygons:
        p.use_smooth = True
    bezel.data.materials.append(mat_silver)
    link_to_collection(bezel, col_acc)
    w_parts.append(bezel)

    bpy.ops.mesh.primitive_cylinder_add(vertices=22, radius=0.036, depth=0.027, location=dial_pos + dial_rad * 0.002, rotation=dial_rot)
    wface = bpy.context.active_object
    for p in wface.data.polygons:
        p.use_smooth = True
    wface.data.materials.append(mat_watch_face)
    link_to_collection(wface, col_acc)
    w_parts.append(wface)

    join_objs(w_parts, "SM_Revva_SilverWatch", col_acc)

    # =====================================================================
    #  5. VOLUMETRIC HIGH-WAIST WIDE-LEG BLUE DENIM JEANS (ZERO APRON LEDGE, ZERO UV ZIGZAG!)
    # =====================================================================
    jeans_parts = []

    # 5A. Seamless High-Waist Denim Pelvis tapering smoothly into both wide thigh tops!
    pelvis = make_lathed_super(
        "Jeans_Pelvis",
        [
            (0, 0.005, 0.785, 0.258, 0.168, 0.006),  # Tucks cleanly inside upper thigh merge (ZERO front apron ledge!)
            (0, 0.005, 0.855, 0.296, 0.194, 0.010),  # Soft rounded hips matching thigh front!
            (0, 0.005, 0.945, 0.284, 0.190, 0.005),  # High-waist upper hip
            (0, 0.005, 0.968, 0.290, 0.196, 0.000),  # Waistband seam lip
            (0, 0.005, 1.032, 0.288, 0.194, 0.000),  # Structured high waistband top!
        ],
        segs=28,
        mat=mat_jeans_waist,
        col=col_cloth,
        super_p=0.72,
    )
    jeans_parts.append(pelvis)

    # Front Visible Belt Loops (only front exposed zone so nothing EVER pokes through the back of the jacket!)
    for b_deg in (-22, 22):
        ba = math.radians(b_deg)
        bx = sq_pow(math.sin(ba), 0.72) * 0.293
        by = 0.005 - sq_pow(math.cos(ba), 0.72) * 0.199
        jeans_parts.append(
            make_beveled_box_local(
                f"Jeans_BeltLoop_{b_deg}",
                (bx, by, 1.000),
                (0.020, 0.016, 0.062),
                0.004,
                mat_jeans_waist,
                col_cloth,
                segs=2,
                rot_deg=(0, 0, b_deg),
            )
        )

    # Subtle flat tailored Front Fly Seam Ridge & Metallic Silver Waist Button!
    jeans_parts.append(
        sweep_tube(
            "Jeans_FlySeam",
            [(0.014, -0.193, 0.968), (0.014, -0.194, 0.892), (0.002, -0.188, 0.848)],
            [0.0055, 0.0060, 0.0045],
            mat_jeans_waist,
            col_cloth,
            segs=8,
            n_samples=10,
        )
    )
    bpy.ops.mesh.primitive_cylinder_add(
        vertices=16, radius=0.017, depth=0.014,
        location=(0.0, -0.199, 1.000),
        rotation=Euler((math.radians(90), 0, 0), 'XYZ')
    )
    jbtn = bpy.context.active_object
    for p in jbtn.data.polygons:
        p.use_smooth = True
    jbtn.data.materials.append(mat_silver)
    link_to_collection(jbtn, col_cloth)
    jeans_parts.append(jbtn)

    # 5B. Bold Wide-Leg Flared Volumetric Denim Legs (cuff at z = 0.165 so chunky white/pink sneakers shine below!)
    for side, suf in [(-1, "R"), (1, "L")]:
        cx_top = side * 0.150
        cx_bot = side * 0.215
        leg_rings = [
            (cx_bot,          0.004, 0.182, 0.214, 0.194, 0.024),  # Wide folded bottom hem exposing pink sneaker laces!
            (cx_bot,          0.004, 0.228, 0.218, 0.198, 0.020),  # Thick folded cuff ridge!
            (cx_bot * 0.96,   0.004, 0.285, 0.208, 0.188, 0.026),  # Soft ankle drape creases
            (cx_bot * 0.90,   0.003, 0.425, 0.198, 0.182, 0.024),  # Wide shin flow
            (cx_bot * 0.84,   0.002, 0.565, 0.190, 0.178, 0.026),  # Knee bend zone w/ soft denim wrinkle
            (cx_bot * 0.78,   0.003, 0.715, 0.184, 0.180, 0.018),  # Relaxed upper thigh
            (cx_top,          0.005, 0.870, 0.174, 0.188, 0.008),  # Seamless hip blend matching pelvis front/back!
        ]
        leg = make_lathed_super(
            f"Jeans_Leg_{suf}",
            leg_rings,
            segs=28,
            mat=mat_jeans,
            col=col_cloth,
            super_p=0.66,
            close_bot=False,
        )
        sol = leg.modifiers.new("DenimHemThick", 'SOLIDIFY')
        sol.thickness = 0.018
        sol.offset = -1.0
        sol.use_rim = True
        bpy.context.view_layer.objects.active = leg
        bpy.ops.object.modifier_apply(modifier=sol.name)
        for p in leg.data.polygons:
            p.use_smooth = True
        jeans_parts.append(leg)

        make_lathed_super(
            f"SM_Revva_Ankle_{suf}",
            [
                (cx_bot, 0.012, 0.16, 0.088, 0.088),
                (cx_bot, 0.012, 0.34, 0.092, 0.092),
            ],
            segs=14,
            mat=mat_skin,
            col=col_body,
        )

    join_objs(jeans_parts, "SM_Revva_Jeans", col_cloth)

    # =====================================================================
    #  6. WHITE & PALE-PINK CHUNKY PLATFORM SNEAKERS (EXACT IMAGE 1!)
    # =====================================================================
    build_chunky_sneaker(-1, -0.215, mat_shoe_white, mat_shoe_pink, mat_shoe_sole, col_cloth)
    build_chunky_sneaker( 1,  0.215, mat_shoe_white, mat_shoe_pink, mat_shoe_sole, col_cloth)

    return ARM_COORDS


def render_checkpoint2():
    scene = bpy.context.scene
    scene.render.engine = 'BLENDER_EEVEE'
    scene.render.resolution_x = 640
    scene.render.resolution_y = 840

    cam = bpy.data.objects.get("CP1_Cam")
    if cam is None:
        cam_d = bpy.data.cameras.new("CP1_Cam")
        cam = bpy.data.objects.new("CP1_Cam", cam_d)
        bpy.context.scene.collection.objects.link(cam)
        scene.camera = cam
    cam.data.lens = 52

    for lname, loc, energy in [
        ("CP1_Key", (-2.2, -3.2, 2.5), 145),
        ("CP1_Fill", (2.6, -2.8, 1.8), 85),
        ("CP1_Rim", (0.4, 3.0, 2.5), 160),
    ]:
        l = bpy.data.objects.get(lname)
        if l:
            l.location = Vector(loc)
            l.data.energy = energy
            l.rotation_euler = (Vector((0, 0, 1.15)) - l.location).to_track_quat('-Z', 'Y').to_euler()

    views = [
        ("cp2_front.png", (0.0, -3.85, 1.16), (0.0, 0.0, 1.13)),
        ("cp2_3q.png", (-1.95, -3.25, 1.24), (0.0, 0.0, 1.13)),
        ("cp2_side.png", (-3.85, 0.0, 1.16), (0.0, 0.0, 1.13)),
        ("cp2_back.png", (0.0, 3.85, 1.16), (0.0, 0.0, 1.13)),
        ("cp2_hand_shoe_close.png", (0.28, -2.15, 0.55), (0.14, -0.05, 0.45)),
    ]
    for fname, loc, tgt in views:
        cam.location = Vector(loc)
        cam.rotation_euler = (Vector(tgt) - cam.location).to_track_quat('-Z', 'Y').to_euler()
        scene.render.filepath = os.path.join(OUT_DIR, fname)
        bpy.ops.render.render(write_still=True)

    cam.location = Vector((0.0, -3.85, 1.16))
    cam.rotation_euler = (Vector((0, 0, 1.13)) - cam.location).to_track_quat('-Z', 'Y').to_euler()


if __name__ == "__main__":
    build_stage2()
    render_checkpoint2()
    print("STAGE 2 V2 CHECKPOINT COMPLETE!")
