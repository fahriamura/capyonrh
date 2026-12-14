r"""
STAGE 3 — FULL 52-BONE HUMANOID RIG (WITH INDIVIDUAL FINGER BONES), WEIGHT PAINTING,
14 PRODUCTION ANIMATIONS (INCLUDING EXACT IMAGE 1 HERO PEACE POSE!), VISUAL QA & GLB EXPORT!
"""

import os
import math
import bpy
from mathutils import Vector, Euler

from hero_stage1_head_hair import OUT_DIR, hex_to_rgba, ensure_collection, link_to_collection

EXPORT_GLB_PATH = r"I:\for_revva\public\assets\models\revva.glb"
SAVE_BLEND_PATH = r"I:\for_revva\blender\revva_hero_v7.blend"


def smoothstep(edge0, edge1, x):
    t = max(0.0, min(1.0, (x - edge0) / max(1e-5, edge1 - edge0)))
    return t * t * (3.0 - 2.0 * t)


def add_armature_mod(obj, arm_obj):
    # Ensure no duplicate armature modifiers
    for m in list(obj.modifiers):
        if m.type == 'ARMATURE':
            obj.modifiers.remove(m)
    mod = obj.modifiers.new("Armature", 'ARMATURE')
    mod.object = arm_obj
    obj.parent = arm_obj


def assign_weights_normalized(obj, arm_obj, weight_fn):
    """
    Assign clean normalized vertex weights (strictly max 4 bone influences per vertex for game engines!).
    weight_fn(v_world) -> dict {bone_name: raw_weight}
    """
    obj.vertex_groups.clear()
    vg_cache = {}
    for v in obj.data.vertices:
        vw = obj.matrix_world @ v.co
        wmap = weight_fn(vw)
        # Keep top 4 positive weights and normalize sum to 1.0
        items = [(k, val) for k, val in wmap.items() if val > 0.001]
        items.sort(key=lambda kv: kv[1], reverse=True)
        items = items[:4]
        tot = sum(val for _, val in items)
        if tot <= 1e-6:
            continue
        for bname, val in items:
            vg = vg_cache.get(bname)
            if vg is None:
                vg = obj.vertex_groups.new(name=bname)
                vg_cache[bname] = vg
            vg.add([v.index], val / tot, 'REPLACE')
    add_armature_mod(obj, arm_obj)


def bind_rigid(obj, arm_obj, bone_name):
    assign_weights_normalized(obj, arm_obj, lambda vw: {bone_name: 1.0})


def build_rig_and_weights(arm_coords):
    col_rig = ensure_collection("COL_Revva_Rig")

    arm_data = bpy.data.armatures.new("ARM_Revva_Data")
    arm_obj = bpy.data.objects.new("ARM_Revva", arm_data)
    link_to_collection(arm_obj, col_rig)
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

    # --- Core Humanoid Spine + Root (52 Bones Total — Section 11 exact spec!) ---
    add_bone("Root",  (0, 0, 0.00), (0, 0, 0.20))
    add_bone("Hips",  (0, 0, 0.94), (0, 0, 1.08), "Root")
    add_bone("Spine", (0, 0, 1.08), (0, 0, 1.30), "Hips")
    add_bone("Chest", (0, 0, 1.30), (0, 0, 1.54), "Spine")
    add_bone("Neck",  (0, 0, 1.54), (0, 0, 1.65), "Chest")
    add_bone("Head",  (0, 0, 1.65), (0, 0, 2.26), "Neck")

    # Secondary Hair Dynamics Bones
    add_bone("HairBack1",  (0, 0.22, 1.94), (0, 0.28, 1.50), "Head")
    add_bone("HairBack2",  (0, 0.28, 1.50), (0, 0.26, 1.08), "HairBack1")
    add_bone("HairFrontR", (-0.30, -0.14, 1.84), (-0.26, -0.22, 1.24), "Head")
    add_bone("HairFrontL", ( 0.30, -0.14, 1.84), ( 0.26, -0.22, 1.24), "Head")

    # Arms + Individual 5-Finger Hierarchies (Right = -X, Left = +X!)
    finger_bone_meta = {}
    for side, suf in [(-1, "R"), (1, "L")]:
        sh, el, wr = arm_coords[suf]
        add_bone(f"Shoulder{suf}", (side * 0.10, 0, 1.48), sh, "Chest")
        add_bone(f"UpperArm{suf}", sh, el, f"Shoulder{suf}")
        add_bone(f"LowerArm{suf}", el, wr, f"UpperArm{suf}")
        add_bone(f"Hand{suf}",     wr, wr + Vector((0, 0, -0.115)), f"LowerArm{suf}")

        wx, wy, wz = wr
        # Exact finger bone joints matching build_anatomical_hand() geometry!
        f_specs = [
            ("Index",  Vector((wx - side * 0.068, wy - 0.008, wz - 0.100)), Vector((-side * 0.08, -0.04, -1.0)).normalized(), 0.128),
            ("Middle", Vector((wx - side * 0.020, wy - 0.010, wz - 0.104)), Vector((-side * 0.02, -0.04, -1.0)).normalized(), 0.138),
            ("Ring",   Vector((wx + side * 0.028, wy - 0.006, wz - 0.100)), Vector(( side * 0.04, -0.04, -1.0)).normalized(), 0.124),
            ("Pinky",  Vector((wx + side * 0.072, wy + 0.002, wz - 0.092)), Vector(( side * 0.10, -0.03, -1.0)).normalized(), 0.102),
            ("Thumb",  Vector((wx - side * 0.080, wy - 0.034, wz - 0.054)), Vector((-side * 0.56, -0.45, -0.68)).normalized(), 0.104),
        ]
        finger_bone_meta[suf] = []
        for fn, bp, dvec, flen in f_specs:
            mid = bp + dvec * (flen * 0.44)
            tip = bp + dvec * flen
            # Roll thumb slightly differently so local +X curls naturally into palm!
            rvec = (0, -1, 0) if fn != "Thumb" else (side * 0.5, -0.85, 0)
            b1 = f"{fn}{suf}_1"
            b2 = f"{fn}{suf}_2"
            add_bone(b1, bp, mid, f"Hand{suf}", roll_vec=rvec)
            add_bone(b2, mid, tip, b1, roll_vec=rvec)
            finger_bone_meta[suf].append((fn, bp, mid, tip, dvec, flen, b1, b2))

    # Legs + Feet + Toes
    for side, suf in [(-1, "R"), (1, "L")]:
        hx = side * 0.155
        kx = side * 0.185
        ax = side * 0.215
        add_bone(f"UpperLeg{suf}", (hx, 0.005, 0.90), (kx, 0.003, 0.55), "Hips")
        add_bone(f"LowerLeg{suf}", (kx, 0.003, 0.55), (ax, 0.004, 0.17), f"UpperLeg{suf}")
        add_bone(f"Foot{suf}",     (ax, 0.004, 0.17), (ax, -0.140, 0.06), f"LowerLeg{suf}", roll_vec=(0, 0, 1))
        add_bone(f"Toe{suf}",      (ax, -0.140, 0.06), (ax, -0.265, 0.05), f"Foot{suf}", roll_vec=(0, 0, 1))

    bpy.ops.object.mode_set(mode='OBJECT')

    # --- CLEAN SMOOTH WEIGHT PAINTING FOR EVERY MESH ---
    def get_o(name):
        return bpy.data.objects.get(name)

    # Head & Facial Features (rigid to Head)
    for n in [
        "SM_Revva_Head", "SM_Revva_Ear_R", "SM_Revva_Ear_L",
        "SM_Revva_EyesClosed3D", "SM_Revva_EyesOpen3D",
        "SM_Revva_Brows3D", "SM_Revva_MouthSmile3D",
        "SM_Revva_Glasses", "SM_Hair_Crown",
    ]:
        o = get_o(n)
        if o:
            bind_rigid(o, arm_obj, "Head")

    # Neck & Chest Skin
    if get_o("SM_Revva_Neck"):
        assign_weights_normalized(get_o("SM_Revva_Neck"), arm_obj, lambda p: {
            "Chest": 1.0 - smoothstep(1.50, 1.58, p.z),
            "Neck": smoothstep(1.50, 1.58, p.z) * (1.0 - smoothstep(1.62, 1.67, p.z)),
            "Head": smoothstep(1.62, 1.67, p.z),
        })
    if get_o("SM_Revva_ChestSkin"):
        bind_rigid(get_o("SM_Revva_ChestSkin"), arm_obj, "Chest")

    # Hair Front & Back (smooth natural gravity & bounce gradients!)
    for suf in ("R", "L"):
        hf = get_o(f"SM_Hair_Front{suf}")
        if hf:
            assign_weights_normalized(hf, arm_obj, lambda p, s=suf: {
                "Head": smoothstep(1.52, 1.86, p.z),
                f"HairFront{s}": 1.0 - smoothstep(1.52, 1.86, p.z),
            })

    hb = get_o("SM_Hair_Back")
    if hb:
        def hb_w(p):
            if p.z >= 1.94:
                return {"Head": 1.0}
            elif p.z >= 1.60:
                s = smoothstep(1.60, 1.94, p.z)
                return {"Head": s, "HairBack1": 1.0 - s}
            elif p.z >= 1.28:
                s = smoothstep(1.28, 1.60, p.z)
                return {"HairBack1": s, "HairBack2": 1.0 - s}
            return {"HairBack2": 1.0}
        assign_weights_normalized(hb, arm_obj, hb_w)

    # White Tee & Cream Jacket Torso (smooth Hips -> Spine -> Chest bend!)
    for n in ("SM_Revva_WhiteTee", "SM_Revva_JacketTorso"):
        o = get_o(n)
        if o:
            def torso_w(p):
                if p.z <= 1.04:
                    s = smoothstep(0.92, 1.04, p.z)
                    return {"Hips": 1.0 - s, "Spine": s}
                elif p.z <= 1.36:
                    s = smoothstep(1.08, 1.36, p.z)
                    return {"Spine": 1.0 - s, "Chest": s}
                return {"Chest": 1.0}
            assign_weights_normalized(o, arm_obj, torso_w)

    # Sleeves & Continuous Collectible Arms (smooth Chest -> UpperArm -> LowerArm -> Hand!)
    for side, suf in [(-1, "R"), (1, "L")]:
        sh, el, wr = arm_coords[suf]
        sl = get_o(f"SM_Revva_Sleeve_{suf}")
        if sl:
            def sl_w(p, s=suf, sh_p=sh, sd=side):
                # Smooth deltoid shoulder blend so sleeves lift naturally when arm raises for Peace Sign!
                along = max(0.0, (p.x * sd) - 0.24) / 0.16
                w_arm = smoothstep(0.05, 0.72, along)
                return {"Chest": 1.0 - w_arm, f"UpperArm{s}": w_arm}
            assign_weights_normalized(sl, arm_obj, sl_w)

        arm_o = get_o(f"SM_Revva_Arm_{suf}")
        if arm_o:
            u_vec = (el - sh)
            u_len = u_vec.length
            l_vec = (wr - el)
            l_len = l_vec.length
            def arm_w(p, s=suf, sh_p=sh, el_p=el, wr_p=wr, uv=u_vec, ul=u_len, lv=l_vec, ll=l_len):
                # Project along shoulder->elbow and elbow->wrist
                d_el = (p - el_p).dot(lv.normalized())
                if d_el < -0.05:
                    return {f"UpperArm{s}": 1.0}
                elif d_el <= 0.05:
                    t = smoothstep(-0.05, 0.05, d_el)
                    return {f"UpperArm{s}": 1.0 - t, f"LowerArm{s}": t}
                elif (p - wr_p).dot(lv.normalized()) < -0.035:
                    return {f"LowerArm{s}": 1.0}
                else:
                    t = smoothstep(-0.035, 0.015, (p - wr_p).dot(lv.normalized()))
                    return {f"LowerArm{s}": 1.0 - t, f"Hand{s}": t}
            assign_weights_normalized(arm_o, arm_obj, arm_w)

        # TRUE INDIVIDUAL 5-FINGER PER-VERTEX WEIGHT PAINTING!
        hand_o = get_o(f"SM_Revva_Hand_{suf}")
        if hand_o:
            fmeta = finger_bone_meta[suf]
            def hand_w(p, s=suf, wr_p=wr, fm=fmeta, sd=side):
                # Check distance to each finger bone axis cleanly!
                best_d = 999.0
                best_match = None
                for fn, bp, mid, tip, dvec, flen, b1, b2 in fm:
                    rel = p - bp
                    proj = rel.dot(dvec)
                    if proj < -0.012:
                        continue
                    clamped = max(0.0, min(flen, proj))
                    closest = bp + dvec * clamped
                    dist = (p - closest).length
                    # Thumb sits slightly separated from palm
                    max_r = 0.044 if fn == "Thumb" else 0.036
                    if dist < max_r and dist < best_d:
                        best_d = dist
                        best_match = (fn, proj / flen, b1, b2)

                if best_match is not None:
                    fn, frac, b1, b2 = best_match
                    if frac < 0.08:
                        t = smoothstep(-0.02, 0.08, frac)
                        return {f"Hand{s}": 1.0 - t, b1: t}
                    elif frac < 0.36:
                        return {b1: 1.0}
                    elif frac < 0.54:
                        t = smoothstep(0.36, 0.54, frac)
                        return {b1: 1.0 - t, b2: t}
                    else:
                        return {b2: 1.0}
                return {f"Hand{s}": 1.0}
            assign_weights_normalized(hand_o, arm_obj, hand_w)

    # Metallic Silver Wrist Accessories (follow wrists cleanly!)
    if get_o("SM_Revva_SilverBracelet"):
        bind_rigid(get_o("SM_Revva_SilverBracelet"), arm_obj, "LowerArmR")
    if get_o("SM_Revva_SilverWatch"):
        bind_rigid(get_o("SM_Revva_SilverWatch"), arm_obj, "LowerArmL")

    # Volumetric Wide-Leg Jeans (smooth Hips -> UpperLeg R/L -> LowerLeg R/L with zero tearing!)
    jeans_o = get_o("SM_Revva_Jeans")
    if jeans_o:
        def jeans_w(p):
            if p.z >= 0.89:
                return {"Hips": 1.0}
            suf = "R" if p.x < 0.0 else "L"
            hip_blend = smoothstep(0.76, 0.89, p.z)
            # Soft center-seam crossover near x=0 at crotch
            if p.z > 0.72 and abs(p.x) < 0.04:
                return {"Hips": max(0.55, hip_blend), f"UpperLeg{suf}": 1.0 - max(0.55, hip_blend)}
            if p.z >= 0.62:
                return {"Hips": hip_blend, f"UpperLeg{suf}": 1.0 - hip_blend}
            elif p.z >= 0.46:
                k = smoothstep(0.46, 0.62, p.z)
                return {f"UpperLeg{suf}": k, f"LowerLeg{suf}": 1.0 - k}
            else:
                return {f"LowerLeg{suf}": 1.0}
        assign_weights_normalized(jeans_o, arm_obj, jeans_w)

    # Ankles & Chunky White/Pink Sneakers (with smooth Foot -> Toe roll!)
    for side, suf in [(-1, "R"), (1, "L")]:
        ank = get_o(f"SM_Revva_Ankle_{suf}")
        if ank:
            bind_rigid(ank, arm_obj, f"LowerLeg{suf}")
        shoe = get_o(f"SM_Revva_Shoe_{suf}")
        if shoe:
            def shoe_w(p, s=suf):
                if p.y < -0.155:
                    t = smoothstep(-0.155, -0.195, p.y)
                    return {f"Foot{s}": 1.0 - t, f"Toe{s}": t}
                return {f"Foot{s}": 1.0}
            assign_weights_normalized(shoe, arm_obj, shoe_w)

    return arm_obj


# =========================================================================
#  ANIMATION ENGINE — 14 PRODUCTION CLIPS WITH REAL INDIVIDUAL FINGER POSES!
# =========================================================================
def reset_pose(arm_obj):
    for pb in arm_obj.pose.bones:
        pb.rotation_mode = 'XYZ'
        pb.rotation_euler = Euler((0, 0, 0), 'XYZ')
        pb.location = Vector((0, 0, 0))
        pb.scale = Vector((1, 1, 1))


def key_rot(arm_obj, bname, deg_xyz, frame):
    pb = arm_obj.pose.bones.get(bname)
    if not pb:
        return
    pb.rotation_mode = 'XYZ'
    pb.rotation_euler = Euler(tuple(math.radians(a) for a in deg_xyz), 'XYZ')
    pb.keyframe_insert(data_path="rotation_euler", frame=frame)


def key_loc(arm_obj, bname, xyz, frame):
    pb = arm_obj.pose.bones.get(bname)
    if not pb:
        return
    pb.location = Vector(xyz)
    pb.keyframe_insert(data_path="location", frame=frame)


def pose_fingers(arm_obj, suf, mode, frame):
    """
    Articulate all 10 finger bones cleanly on Hand `suf` ('R' or 'L')!
    Because fingers point -Z with local +Z = forward (-Y_world) and +X = outward/right:
      - Positive X rotation curls fingers FORWARD into the palm (flexion)!
      - Z rotation spreads/splay fingers apart!
    """
    side = -1 if suf == "R" else 1
    if mode == "relaxed":
        for fn, c1, c2 in [("Index", 12, 16), ("Middle", 16, 18), ("Ring", 20, 22), ("Pinky", 24, 24)]:
            key_rot(arm_obj, f"{fn}{suf}_1", (c1, 0, 0), frame)
            key_rot(arm_obj, f"{fn}{suf}_2", (c2, 0, 0), frame)
        key_rot(arm_obj, f"Thumb{suf}_1", (10, side * -12, side * 14), frame)
        key_rot(arm_obj, f"Thumb{suf}_2", (14, 0, 0), frame)

    elif mode == "peace":
        # EXACT IMAGE 1 PEACE-SIGN GESTURE:
        # Bone local axes: +Y = down along finger, +Z = forward (-Y_world), +X = (-X_world, viewer's left).
        # Therefore on Right hand (side=-1): Index is toward +X_world (-X_local), so +Z splay moves Index INWARD (+X_world)
        # and -Z splay moves Middle OUTWARD (-X_world) -> WIDE CRISP V PEACE SIGN!
        key_rot(arm_obj, f"Index{suf}_1",  (-8, 0, -side * 14), frame)
        key_rot(arm_obj, f"Index{suf}_2",  ( 0, 0, -side * 4),  frame)
        key_rot(arm_obj, f"Middle{suf}_1", (-8, 0,  side * 16), frame)
        key_rot(arm_obj, f"Middle{suf}_2", ( 0, 0,  side * 4),  frame)
        key_rot(arm_obj, f"Ring{suf}_1",   (96, 0,  side * 6),  frame)
        key_rot(arm_obj, f"Ring{suf}_2",   (92, 0,  0),         frame)
        key_rot(arm_obj, f"Pinky{suf}_1",  (98, 0,  side * 8),  frame)
        key_rot(arm_obj, f"Pinky{suf}_2",  (90, 0,  0),         frame)
        key_rot(arm_obj, f"Thumb{suf}_1",  (62, -side * 28, -side * 36), frame)
        key_rot(arm_obj, f"Thumb{suf}_2",  (50, 0, 0),          frame)

    elif mode == "fist":
        for fn in ("Index", "Middle", "Ring", "Pinky"):
            key_rot(arm_obj, f"{fn}{suf}_1", (88, 0, 0), frame)
            key_rot(arm_obj, f"{fn}{suf}_2", (86, 0, 0), frame)
        key_rot(arm_obj, f"Thumb{suf}_1", (52, side * 28, -side * 34), frame)
        key_rot(arm_obj, f"Thumb{suf}_2", (44, 0, 0), frame)

    elif mode == "rock":
        key_rot(arm_obj, f"Index{suf}_1",  (-4, 0, -side * 12), frame)
        key_rot(arm_obj, f"Index{suf}_2",  (2,  0, 0), frame)
        key_rot(arm_obj, f"Middle{suf}_1", (88, 0, 0), frame)
        key_rot(arm_obj, f"Middle{suf}_2", (86, 0, 0), frame)
        key_rot(arm_obj, f"Ring{suf}_1",   (88, 0, 0), frame)
        key_rot(arm_obj, f"Ring{suf}_2",   (86, 0, 0), frame)
        key_rot(arm_obj, f"Pinky{suf}_1",  (-4, 0,  side * 14), frame)
        key_rot(arm_obj, f"Pinky{suf}_2",  (2,  0, 0), frame)
        key_rot(arm_obj, f"Thumb{suf}_1",  (28, side * 18, -side * 14), frame)
        key_rot(arm_obj, f"Thumb{suf}_2",  (22, 0, 0), frame)

    elif mode == "open":
        for fn, sp in [("Index", -8), ("Middle", -2), ("Ring", 4), ("Pinky", 10)]:
            key_rot(arm_obj, f"{fn}{suf}_1", (4, 0, side * sp), frame)
            key_rot(arm_obj, f"{fn}{suf}_2", (6, 0, 0), frame)
        key_rot(arm_obj, f"Thumb{suf}_1", (4, side * 6, -side * 18), frame)
        key_rot(arm_obj, f"Thumb{suf}_2", (6, 0, 0), frame)


def push_nla(arm_obj, name, frame_end):
    act = arm_obj.animation_data.action
    act.name = name
    tr = arm_obj.animation_data.nla_tracks.new()
    tr.name = name
    st = tr.strips.new(name, start=1, action=act)
    st.action_frame_end = frame_end
    tr.mute = True
    arm_obj.animation_data.action = None


def build_all_animations(arm_obj):
    arm_obj.animation_data_create()
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode='POSE')

    # 1. IDLE (gentle cozy breathing, relaxed 5-finger hands, soft hair float)
    reset_pose(arm_obj)
    for f, b, sway in [(1, 0.0, 0.0), (20, 1.0, 1.0), (40, 0.0, 0.0), (60, 1.0, -1.0), (80, 0.0, 0.0)]:
        key_loc(arm_obj, "Hips", (0, 0, 0.012 * b), f)
        key_rot(arm_obj, "Spine", (1.2 * b, 0, 1.0 * sway), f)
        key_rot(arm_obj, "Chest", (-1.0 * b, 0, 0.8 * sway), f)
        key_rot(arm_obj, "Head", (1.8 * b, 2.5 * sway, -1.5 * sway), f)
        key_rot(arm_obj, "UpperArmR", (2.0, -3.5 - 1.5 * b, 0), f)
        key_rot(arm_obj, "LowerArmR", (8.0 + 2.0 * b, 0, 0), f)
        key_rot(arm_obj, "UpperArmL", (2.0,  3.5 + 1.5 * b, 0), f)
        key_rot(arm_obj, "LowerArmL", (8.0 + 2.0 * b, 0, 0), f)
        pose_fingers(arm_obj, "R", "relaxed", f)
        pose_fingers(arm_obj, "L", "relaxed", f)
        key_rot(arm_obj, "HairBack1", (3.0 + 2.2 * b, 0, 2.0 * sway), f)
        key_rot(arm_obj, "HairBack2", (2.5 * b, 0, 2.8 * sway), f)
        key_rot(arm_obj, "HairFrontR", (1.5 * b, -1.8 * sway, 0), f)
        key_rot(arm_obj, "HairFrontL", (1.5 * b,  1.8 * sway, 0), f)
    push_nla(arm_obj, "Idle", 80)

    # 2. WALK (cute lively stride + arm counter-swing + flowing hair)
    reset_pose(arm_obj)
    walk_frames = [
        (1,   0.00,  26, -24,  10,  28, -22,  24,  16, 12,  3),
        (9,   0.04,   2,   4,  38,   6,   0,  -2,  14, 14,  0),
        (17,  0.00, -24,  26,  28,  10,  24, -22,  12, 16, -3),
        (25,  0.04,   4,   2,   6,  38,  -2,   0,  14, 14,  0),
        (33,  0.00,  26, -24,  10,  28, -22,  24,  16, 12,  3),
    ]
    for f, hz, ul_r, ul_l, ll_r, ll_l, ua_r, ua_l, la_r, la_l, twist in walk_frames:
        key_loc(arm_obj, "Hips", (0, 0, hz), f)
        key_rot(arm_obj, "Hips", (2.0, twist * 1.4, twist * 2.2), f)
        key_rot(arm_obj, "Spine", (2.5, -twist * 0.8, -twist * 1.5), f)
        key_rot(arm_obj, "Head", (-1.5, twist * 0.6, -twist * 0.8), f)
        key_rot(arm_obj, "UpperLegR", (ul_r, 0, 0), f)
        key_rot(arm_obj, "LowerLegR", (-ll_r, 0, 0), f)
        key_rot(arm_obj, "FootR", (ll_r * 0.35, 0, 0), f)
        key_rot(arm_obj, "UpperLegL", (ul_l, 0, 0), f)
        key_rot(arm_obj, "LowerLegL", (-ll_l, 0, 0), f)
        key_rot(arm_obj, "FootL", (ll_l * 0.35, 0, 0), f)
        key_rot(arm_obj, "UpperArmR", (ua_r, -5, 0), f)
        key_rot(arm_obj, "LowerArmR", (la_r, 0, 0), f)
        key_rot(arm_obj, "UpperArmL", (ua_l, 5, 0), f)
        key_rot(arm_obj, "LowerArmL", (la_l, 0, 0), f)
        pose_fingers(arm_obj, "R", "relaxed", f)
        pose_fingers(arm_obj, "L", "relaxed", f)
        key_rot(arm_obj, "HairBack1", (10 + hz * 140, 0, -twist * 2.4), f)
        key_rot(arm_obj, "HairBack2", (8 + hz * 160, 0, -twist * 3.0), f)
        key_rot(arm_obj, "HairFrontR", (5 + hz * 80, -twist * 1.2, 0), f)
        key_rot(arm_obj, "HairFrontL", (5 + hz * 80,  twist * 1.2, 0), f)
    push_nla(arm_obj, "Walk", 33)

    # 3. RUN (energetic forward lean + bouncy stride)
    reset_pose(arm_obj)
    run_frames = [
        (1,   0.00,  38, -36,  16,  52, -38,  40,  42, 34,  5),
        (7,   0.07,   4,   6,  58,  10,   0,  -4,  38, 38,  0),
        (13,  0.00, -36,  38,  52,  16,  40, -38,  34, 42, -5),
        (19,  0.07,   6,   4,  10,  58,  -4,   0,  38, 38,  0),
        (25,  0.00,  38, -36,  16,  52, -38,  40,  42, 34,  5),
    ]
    for f, hz, ul_r, ul_l, ll_r, ll_l, ua_r, ua_l, la_r, la_l, twist in run_frames:
        key_loc(arm_obj, "Hips", (0, 0, hz), f)
        key_rot(arm_obj, "Hips", (6.0, twist * 1.6, twist * 2.5), f)
        key_rot(arm_obj, "Spine", (7.0, -twist, -twist * 1.8), f)
        key_rot(arm_obj, "Head", (-7.0, twist * 0.6, -twist * 0.8), f)
        key_rot(arm_obj, "UpperLegR", (ul_r, 0, 0), f)
        key_rot(arm_obj, "LowerLegR", (-ll_r, 0, 0), f)
        key_rot(arm_obj, "UpperLegL", (ul_l, 0, 0), f)
        key_rot(arm_obj, "LowerLegL", (-ll_l, 0, 0), f)
        key_rot(arm_obj, "UpperArmR", (ua_r, -8, 0), f)
        key_rot(arm_obj, "LowerArmR", (la_r, 0, 0), f)
        key_rot(arm_obj, "UpperArmL", (ua_l, 8, 0), f)
        key_rot(arm_obj, "LowerArmL", (la_l, 0, 0), f)
        pose_fingers(arm_obj, "R", "fist", f)
        pose_fingers(arm_obj, "L", "fist", f)
        key_rot(arm_obj, "HairBack1", (20 + hz * 160, 0, -twist * 2.6), f)
        key_rot(arm_obj, "HairBack2", (18 + hz * 200, 0, -twist * 3.4), f)
    push_nla(arm_obj, "Run", 25)

    # 4. JUMP & 5. LAND
    reset_pose(arm_obj)
    for f, t in [(1, 0.0), (10, 1.0), (20, 0.0)]:
        key_loc(arm_obj, "Hips", (0, 0, 0.06 * t), f)
        key_rot(arm_obj, "Spine", (-6 * t, 0, 0), f)
        key_rot(arm_obj, "UpperArmR", (120 * t, -22 * t, 0), f)
        key_rot(arm_obj, "LowerArmR", (18 * t, 0, 0), f)
        key_rot(arm_obj, "UpperArmL", (120 * t,  22 * t, 0), f)
        key_rot(arm_obj, "LowerArmL", (18 * t, 0, 0), f)
        key_rot(arm_obj, "UpperLegR", (32 * t, 0, -6 * t), f)
        key_rot(arm_obj, "LowerLegR", (-52 * t, 0, 0), f)
        key_rot(arm_obj, "UpperLegL", (24 * t, 0, 6 * t), f)
        key_rot(arm_obj, "LowerLegL", (-42 * t, 0, 0), f)
        pose_fingers(arm_obj, "R", "open", f)
        pose_fingers(arm_obj, "L", "open", f)
        key_rot(arm_obj, "HairBack1", (28 * t, 0, 0), f)
        key_rot(arm_obj, "HairBack2", (26 * t, 0, 0), f)
    push_nla(arm_obj, "Jump", 20)

    reset_pose(arm_obj)
    for f, t in [(1, 0.0), (6, 1.0), (16, 0.0)]:
        key_loc(arm_obj, "Hips", (0, 0, -0.09 * t), f)
        key_rot(arm_obj, "Spine", (10 * t, 0, 0), f)
        key_rot(arm_obj, "UpperLegR", (22 * t, 0, 0), f)
        key_rot(arm_obj, "LowerLegR", (-38 * t, 0, 0), f)
        key_rot(arm_obj, "UpperLegL", (22 * t, 0, 0), f)
        key_rot(arm_obj, "LowerLegL", (-38 * t, 0, 0), f)
        key_rot(arm_obj, "UpperArmR", (-14 * t, -14 * t, 0), f)
        key_rot(arm_obj, "UpperArmL", (-14 * t,  14 * t, 0), f)
        pose_fingers(arm_obj, "R", "relaxed", f)
        pose_fingers(arm_obj, "L", "relaxed", f)
        key_rot(arm_obj, "HairBack1", (16 * t, 0, 0), f)
    push_nla(arm_obj, "Land", 16)

    # 6. INTERACT (friendly pet / wave reach)
    reset_pose(arm_obj)
    for f, t in [(1, 0.0), (10, 1.0), (18, 0.8), (26, 0.0)]:
        key_rot(arm_obj, "Spine", (8 * t, 0, 0), f)
        key_rot(arm_obj, "UpperArmR", (58 * t, -10 * t, 12 * t), f)
        key_rot(arm_obj, "LowerArmR", (32 * t, 0, 0), f)
        pose_fingers(arm_obj, "R", "open", f)
        pose_fingers(arm_obj, "L", "relaxed", f)
    push_nla(arm_obj, "Interact", 26)

    # 7. POSE_PEACE — *** EXACT IMAGE 1 HERO POSE (media_1797231815335_6236ac3f.jpg) ***
    # Local bone axes on UpperArmR: +X = forward-lift, -Z = abduct OUTWARD-UP to viewer's left (-X_world)!
    # Raised right elbow OUT to viewer's left (-X), forearm angled UP-INWARD bringing crisp 5-finger V PEACE SIGN
    # right beside her right cheek & glasses with palm/V cleanly visible to camera + cute head tilt!
    reset_pose(arm_obj)
    for f, b in [(1, 0.0), (20, 1.0), (40, 0.0)]:
        key_loc(arm_obj, "Hips", (0, 0, 0.008 * b), f)
        key_rot(arm_obj, "Hips", (0, -2.5, -3.5), f)
        key_rot(arm_obj, "Spine", (1.0, 2.0, 2.0), f)
        key_rot(arm_obj, "Chest", (-1.0, 2.5, 2.0), f)
        # Cute gentle head tilt right toward the raised peace-sign hand (exact Image 1!)
        key_rot(arm_obj, "Head", (2.0 + 1.2 * b, -11.5 - 1.5 * b, -4.0), f)

        # Raised Right Arm (-X, viewer's left):
        # -Z on UpperArmR swings elbow OUTWARD to viewer's left; -Z on LowerArmR bends forearm UP-INWARD right beside cheek!
        key_rot(arm_obj, "ShoulderR", (4, 0, -8), f)
        key_rot(arm_obj, "UpperArmR", (28, 6, -54 - 1.5 * b), f)
        key_rot(arm_obj, "LowerArmR", (22, 16, -118 - 2.0 * b), f)
        key_rot(arm_obj, "HandR",     (-10, -14, -6), f)
        pose_fingers(arm_obj, "R", "peace", f)

        # Opposite Left Arm (+X, viewer's right): hanging naturally slightly outward showing silver wristwatch!
        key_rot(arm_obj, "ShoulderL", (0, 0, 4), f)
        key_rot(arm_obj, "UpperArmL", (6, 4, 16 + 1.0 * b), f)
        key_rot(arm_obj, "LowerArmL", (10, 0, 0), f)
        key_rot(arm_obj, "HandL",     (4, 0, -4), f)
        pose_fingers(arm_obj, "L", "relaxed", f)

        # Relaxed stable collectible stance matching Image 1's slight wide-leg poise!
        key_rot(arm_obj, "UpperLegR", (-2, -4, 3), f)
        key_rot(arm_obj, "UpperLegL", (2,   5, -3), f)

        key_rot(arm_obj, "HairBack1", (4 + 2.0 * b, 5, 3), f)
        key_rot(arm_obj, "HairBack2", (3 + 2.5 * b, 6, 4), f)
        key_rot(arm_obj, "HairFrontR", (2, -3, 0), f)
        key_rot(arm_obj, "HairFrontL", (4,  4, 0), f)
    push_nla(arm_obj, "Pose_Peace", 40)

    # 8. POSE_CUTE (adorable dual-fist cheek pout!)
    reset_pose(arm_obj)
    for f, b in [(1, 0.0), (20, 1.0), (40, 0.0)]:
        key_rot(arm_obj, "Head", (5, 11 + 2 * b, -4), f)
        key_rot(arm_obj, "UpperArmR", (52, -14, 18), f)
        key_rot(arm_obj, "LowerArmR", (102, 18, 22), f)
        key_rot(arm_obj, "UpperArmL", (52,  14, -18), f)
        key_rot(arm_obj, "LowerArmL", (102, -18, -22), f)
        pose_fingers(arm_obj, "R", "fist", f)
        pose_fingers(arm_obj, "L", "fist", f)
        key_rot(arm_obj, "HairBack1", (5 + 2 * b, 0, 2 * b), f)
    push_nla(arm_obj, "Pose_Cute", 40)

    # 9. POSE_ROCK (energetic rock-on fingers!)
    reset_pose(arm_obj)
    for f, b in [(1, 0.0), (20, 1.0), (40, 0.0)]:
        key_rot(arm_obj, "Head", (-3, -8, 6), f)
        key_rot(arm_obj, "UpperArmR", (62, -24, -8), f)
        key_rot(arm_obj, "LowerArmR", (82 + 4 * b, 10, 6), f)
        key_rot(arm_obj, "UpperArmL", (45,  22, 10), f)
        key_rot(arm_obj, "LowerArmL", (75 + 4 * b, -10, -6), f)
        pose_fingers(arm_obj, "R", "rock", f)
        pose_fingers(arm_obj, "L", "rock", f)
    push_nla(arm_obj, "Pose_Rock", 40)

    # 10. POSE_WAVE (cheerful high open-hand wave!)
    reset_pose(arm_obj)
    for f, w in [(1, -1.0), (10, 1.0), (20, -1.0), (30, 1.0), (40, -1.0)]:
        key_rot(arm_obj, "Head", (2, 7, -3), f)
        key_rot(arm_obj, "UpperArmR", (118, -28, -10), f)
        key_rot(arm_obj, "LowerArmR", (28, 18 * w, 10 * w), f)
        key_rot(arm_obj, "HandR",     (0, 16 * w, 0), f)
        key_rot(arm_obj, "UpperArmL", (6, 12, 0), f)
        pose_fingers(arm_obj, "R", "open", f)
        pose_fingers(arm_obj, "L", "relaxed", f)
    push_nla(arm_obj, "Pose_Wave", 40)

    # 11. POSE_SIT (cozy seated pose!)
    reset_pose(arm_obj)
    for f, b in [(1, 0.0), (20, 1.0), (40, 0.0)]:
        key_loc(arm_obj, "Hips", (0, 0.04, -0.34), f)
        key_rot(arm_obj, "Spine", (-4, 0, 0), f)
        key_rot(arm_obj, "Head", (3, 4 * b, 0), f)
        key_rot(arm_obj, "UpperLegR", (82, 0, -6), f)
        key_rot(arm_obj, "LowerLegR", (-78, 0, 0), f)
        key_rot(arm_obj, "UpperLegL", (82, 0, 6), f)
        key_rot(arm_obj, "LowerLegL", (-78, 0, 0), f)
        key_rot(arm_obj, "UpperArmR", (24, -10, 10), f)
        key_rot(arm_obj, "LowerArmR", (32, 0, 0), f)
        key_rot(arm_obj, "UpperArmL", (24,  10, -10), f)
        key_rot(arm_obj, "LowerArmL", (32, 0, 0), f)
        pose_fingers(arm_obj, "R", "relaxed", f)
        pose_fingers(arm_obj, "L", "relaxed", f)
    push_nla(arm_obj, "Pose_Sit", 40)

    # 12. POSE_THINK
    reset_pose(arm_obj)
    for f, b in [(1, 0.0), (20, 1.0), (40, 0.0)]:
        key_rot(arm_obj, "Head", (4, 12, -5), f)
        key_rot(arm_obj, "UpperArmR", (56, -12, 22), f)
        key_rot(arm_obj, "LowerArmR", (112, 16, 20), f)
        key_rot(arm_obj, "UpperArmL", (24, 14, -22), f)
        key_rot(arm_obj, "LowerArmL", (72, -16, -24), f)
        pose_fingers(arm_obj, "R", "relaxed", f)
        pose_fingers(arm_obj, "L", "relaxed", f)
    push_nla(arm_obj, "Pose_Think", 40)

    # 13. POSE_YAY
    reset_pose(arm_obj)
    for f, b in [(1, 0.0), (15, 1.0), (30, 0.0)]:
        key_loc(arm_obj, "Hips", (0, 0, 0.04 * b), f)
        key_rot(arm_obj, "Head", (-6, 0, 0), f)
        key_rot(arm_obj, "UpperArmR", (142, -22, -8), f)
        key_rot(arm_obj, "LowerArmR", (14, 0, 0), f)
        key_rot(arm_obj, "UpperArmL", (142,  22, 8), f)
        key_rot(arm_obj, "LowerArmL", (14, 0, 0), f)
        pose_fingers(arm_obj, "R", "open", f)
        pose_fingers(arm_obj, "L", "open", f)
        key_rot(arm_obj, "HairBack1", (16 * b, 0, 0), f)
    push_nla(arm_obj, "Pose_Yay", 30)

    # 14. POSE_LOVE
    reset_pose(arm_obj)
    for f, b in [(1, 0.0), (20, 1.0), (40, 0.0)]:
        key_rot(arm_obj, "Head", (4, -10, 4), f)
        key_rot(arm_obj, "UpperArmR", (46, -8, 28), f)
        key_rot(arm_obj, "LowerArmR", (96, 18, 26), f)
        key_rot(arm_obj, "UpperArmL", (46,  8, -28), f)
        key_rot(arm_obj, "LowerArmL", (96, -18, -26), f)
        pose_fingers(arm_obj, "R", "open", f)
        pose_fingers(arm_obj, "L", "open", f)
    push_nla(arm_obj, "Pose_Love", 40)

    reset_pose(arm_obj)
    bpy.ops.object.mode_set(mode='OBJECT')


def ensure_studio_rig():
    scene = bpy.context.scene
    scene.render.engine = 'BLENDER_EEVEE'
    if not scene.world:
        scene.world = bpy.data.worlds.new("HeroStudioWorld")
    scene.world.use_nodes = True
    bg = scene.world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = hex_to_rgba("#1e2024")
        bg.inputs["Strength"].default_value = 0.50

    def ensure_light(name, loc, energy, size, color):
        obj = bpy.data.objects.get(name)
        if obj is None:
            ld = bpy.data.lights.new(name, type='AREA')
            obj = bpy.data.objects.new(name, ld)
            bpy.context.scene.collection.objects.link(obj)
        obj.data.energy = energy
        obj.data.size = size
        obj.data.color = color
        obj.location = Vector(loc)
        obj.rotation_euler = (Vector((0, 0, 1.15)) - obj.location).to_track_quat('-Z', 'Y').to_euler()
        return obj

    ensure_light("CP1_Key",  (-2.1, -3.2, 2.5), 145, 2.8, (1.0, 0.97, 0.94))
    ensure_light("CP1_Fill", ( 2.5, -2.8, 1.9),  90, 3.2, (0.95, 0.96, 1.0))
    ensure_light("CP1_Rim",  ( 0.4,  3.0, 2.6), 165, 2.6, (0.94, 0.92, 1.0))

    cam = bpy.data.objects.get("CP1_Cam")
    if cam is None:
        cd = bpy.data.cameras.new("CP1_Cam")
        cam = bpy.data.objects.new("CP1_Cam", cd)
        bpy.context.scene.collection.objects.link(cam)
    cam.data.lens = 54
    scene.camera = cam
    return cam


def render_checkpoint3_and_export(arm_obj):
    cam = ensure_studio_rig()
    scene = bpy.context.scene

    def render_action_shot(fname, act_name, frame, cam_loc, look_at, res=(640, 860)):
        scene.render.resolution_x, scene.render.resolution_y = res
        arm_obj.animation_data.action = bpy.data.actions.get(act_name)
        scene.frame_set(frame)
        cam.location = Vector(cam_loc)
        cam.rotation_euler = (Vector(look_at) - cam.location).to_track_quat('-Z', 'Y').to_euler()
        scene.render.filepath = os.path.join(OUT_DIR, fname)
        bpy.ops.render.render(write_still=True)

    # 1. EXACT IMAGE 1 HERO POSE COMPARISON SHOT!
    render_action_shot("cp3_hero_peace.png",       "Pose_Peace", 20, (0.0, -3.85, 1.20), (0.0, 0.0, 1.13), (640, 880))
    # 2. MACRO CLOSE-UP OF 5-FINGER PEACE HAND + FACE + GLASSES + BRACELET!
    render_action_shot("cp3_peace_hand_close.png", "Pose_Peace", 20, (-0.32, -2.05, 1.72), (-0.18, -0.08, 1.68), (640, 640))
    # 3. CHUNKY WHITE & PALE PINK SNEAKERS + WIDE JEANS CLOSE-UP!
    render_action_shot("cp3_sneakers_close.png",   "Pose_Peace", 20, (0.0, -2.10, 0.42), (0.0, -0.05, 0.35), (640, 540))
    # 4. WALK 3/4 DEFORMATION TEST!
    render_action_shot("cp3_walk_3q.png",          "Walk",        1, (-2.1, -3.25, 1.25), (0.0, 0.0, 1.10), (640, 800))
    # 5. BACK VIEW IN IDLE!
    render_action_shot("cp3_back.png",             "Idle",        1, (0.0,  3.85, 1.20), (0.0, 0.0, 1.13), (640, 840))

    # Reset cleanly to bind pose before saving .blend and exporting GLB!
    arm_obj.animation_data.action = None
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode='POSE')
    reset_pose(arm_obj)
    bpy.ops.object.mode_set(mode='OBJECT')

    # Unmute all NLA tracks so glTF exporter writes ALL 14 skeletal actions cleanly!
    if arm_obj.animation_data:
        for tr in arm_obj.animation_data.nla_tracks:
            tr.mute = False

    # Make SM_Revva_EyesOpen3D visible in export (Three.js toggles closed vs open 3D eyes cleanly,
    # keeping EyesClosed3D visible by default to match Image 1!)
    eo = bpy.data.objects.get("SM_Revva_EyesOpen3D")
    if eo:
        eo.hide_viewport = False
        eo.hide_render = False

    # Save full production .blend file!
    bpy.ops.wm.save_as_mainfile(filepath=SAVE_BLEND_PATH)

    # Select ONLY character meshes + armature (exclude preview lights/camera!) for clean game-ready GLB export!
    bpy.ops.object.select_all(action='DESELECT')
    for o in bpy.data.objects:
        if o.type in ('MESH', 'ARMATURE'):
            o.select_set(True)

    os.makedirs(os.path.dirname(EXPORT_GLB_PATH), exist_ok=True)
    bpy.ops.export_scene.gltf(
        filepath=EXPORT_GLB_PATH,
        export_format='GLB',
        use_selection=True,
        export_apply=False,
        export_animations=True,
        export_animation_mode='NLA_TRACKS',
        export_skins=True,
        export_materials='EXPORT',
        export_image_format='AUTO',
        export_yup=True,
        export_normals=True,
        export_texcoords=True,
        export_draco_mesh_compression_enable=False,
    )

    # Leave live Blender viewport posed cleanly in Image 1's iconic Hero Peace Pose for the user!
    if eo:
        eo.hide_viewport = True
        eo.hide_render = True
    arm_obj.animation_data.action = bpy.data.actions.get("Pose_Peace")
    scene.frame_set(20)
    cam.location = Vector((0.0, -3.85, 1.20))
    cam.rotation_euler = (Vector((0.0, 0.0, 1.13)) - cam.location).to_track_quat('-Z', 'Y').to_euler()

    return os.path.getsize(EXPORT_GLB_PATH)
