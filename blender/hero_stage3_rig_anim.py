r"""
STAGE 3 (V8) — SIMPLE ROBUST HUMANOID RIG, CLEAN WEIGHTS, IK-SOLVED POSES & GLB EXPORT

V8 fixes (vs V7):
  - Simple Roblox-style mitten hands (no finger bones) + dedicated Peace / Rock gesture hand meshes
    that the game toggles per pose (like the eyes). Hand bone now follows the real hand axis.
  - Hair below the shoulders follows the CHEST (HairFront / HairBack bones are children of Chest),
    so head tilts never swing long hair through the body; hair sway only moves AWAY from the body.
  - Sleeves are fully carried by the upper arm (Roblox-like) and their cuffs soften toward the
    forearm, elbows have a wider blend -> clothes stay outside the body and flex with the arm.
  - Every pose is solved with a 2-bone IK (wrist target + elbow pole + palm direction), so hands land
    exactly where they should (peace sign beside the cheek, palm to camera, like the reference).
  - Each clip keys EVERY bone, so cross-fades in Three.js never leave a stale bone behind.
"""

import os
import math
import bpy
from mathutils import Vector, Euler, Matrix
import numpy as np

from hero_stage1_head_hair import OUT_DIR, hex_to_rgba, ensure_collection, link_to_collection
from hero_stage1_head_hair import TORSO_Z, TORSO_RX, TORSO_RY

EXPORT_GLB_PATH = r"I:\for_revva\public\assets\models\revva.glb"
SAVE_BLEND_PATH = r"I:\for_revva\blender\revva_hero_v8.blend"

# Meshes the game toggles (hidden by default except the default ones)
EXPRESSION_MESHES = [
    "SM_Revva_EyesOpen3D", "SM_Revva_EyesClosed3D", "SM_Revva_EyesWink3D",
    "SM_Revva_EyesSurprised3D", "SM_Revva_EyesPout3D",
    "SM_Revva_Brows3D", "SM_Revva_BrowsSurprised3D", "SM_Revva_BrowsPout3D",
    "SM_Revva_MouthSmile3D", "SM_Revva_MouthO3D", "SM_Revva_MouthPout3D",
]
TOGGLE_MESHES = EXPRESSION_MESHES + [
    "SM_Revva_Hand_R", "SM_Revva_Hand_L",
    "SM_Revva_HandPeace_R", "SM_Revva_HandRock_R", "SM_Revva_HandRock_L",
]
DEFAULT_VISIBLE = {
    "SM_Revva_EyesOpen3D", "SM_Revva_Brows3D", "SM_Revva_MouthSmile3D",
    "SM_Revva_Hand_R", "SM_Revva_Hand_L",
}

# Face parts shown for each expression (the game uses the same table in characters.js)
EXPRESSIONS = {
    "normal": ("SM_Revva_EyesOpen3D", "SM_Revva_Brows3D", "SM_Revva_MouthSmile3D"),
    "happy": ("SM_Revva_EyesClosed3D", "SM_Revva_Brows3D", "SM_Revva_MouthSmile3D"),
    "wink": ("SM_Revva_EyesWink3D", "SM_Revva_Brows3D", "SM_Revva_MouthSmile3D"),
    "surprised": ("SM_Revva_EyesSurprised3D", "SM_Revva_BrowsSurprised3D", "SM_Revva_MouthO3D"),
    "pout": ("SM_Revva_EyesPout3D", "SM_Revva_BrowsPout3D", "SM_Revva_MouthPout3D"),
}

# Which gesture hand each pose shows (side -> mesh); everything else uses the mitten
POSE_HANDS = {
    "Pose_Peace": {"R": "SM_Revva_HandPeace_R"},
    "Pose_Rock": {"R": "SM_Revva_HandRock_R", "L": "SM_Revva_HandRock_L"},
}


def smoothstep(edge0, edge1, x):
    t = max(0.0, min(1.0, (x - edge0) / (edge1 - edge0 if abs(edge1 - edge0) > 1e-9 else 1e-9)))
    return t * t * (3.0 - 2.0 * t)


def add_armature_mod(obj, arm_obj):
    for m in list(obj.modifiers):
        if m.type == 'ARMATURE':
            obj.modifiers.remove(m)
    mod = obj.modifiers.new("Armature", 'ARMATURE')
    mod.object = arm_obj
    obj.parent = arm_obj


def assign_weights_normalized(obj, arm_obj, weight_fn):
    """Clean normalized weights, max 4 influences per vertex (game-engine safe)."""
    obj.vertex_groups.clear()
    vg_cache = {}
    for v in obj.data.vertices:
        vw = obj.matrix_world @ v.co
        wmap = weight_fn(vw)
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


def hair_weights(p, allow_side=True):
    """
    Hair on the head follows the Head; hair below the shoulders rests on the body and follows
    the CHEST through its own sway bones (front: HairFrontR/L, back: HairBack1/2,
    over/beside the shoulders: HairSideR/L, centre: Chest).
    """
    s_head = smoothstep(1.60, 1.84, p.z)
    below = 1.0 - s_head
    w = {"Head": s_head}
    if below <= 1e-4:
        return w
    wb = smoothstep(0.02, 0.16, p.y)      # behind the body
    wf = smoothstep(-0.02, -0.14, p.y)    # in front of the body
    wc = max(0.0, 1.0 - wb - wf)          # beside the neck / shoulders
    ks = smoothstep(0.30, 0.40, abs(p.x)) if allow_side else 0.0
    sb = "HairSideR" if p.x < 0 else "HairSideL"
    if ks > 0:
        w[sb] = below * (wb + wc) * ks
    if wb > 0:
        k = smoothstep(1.30, 1.52, p.z)
        wbb = wb * (1.0 - ks)
        w["HairBack1"] = w.get("HairBack1", 0.0) + below * wbb * k
        w["HairBack2"] = w.get("HairBack2", 0.0) + below * wbb * (1.0 - k)
    if wf > 0:
        fb = "HairFrontR" if p.x < 0 else "HairFrontL"
        w[fb] = w.get(fb, 0.0) + below * wf
    if wc > 0:
        w["Chest"] = w.get("Chest", 0.0) + below * wc * (1.0 - ks)
    return w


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

    add_bone("Root",  (0, 0, 0.00), (0, 0, 0.20))
    add_bone("Hips",  (0, 0, 0.94), (0, 0, 1.08), "Root")
    add_bone("Spine", (0, 0, 1.08), (0, 0, 1.30), "Hips")
    add_bone("Chest", (0, 0, 1.30), (0, 0, 1.54), "Spine")
    add_bone("Neck",  (0, 0, 1.54), (0, 0, 1.65), "Chest")
    add_bone("Head",  (0, 0, 1.65), (0, 0, 2.26), "Neck")

    # Hair sway bones live on the CHEST (long hair rests on the body, not on the head)
    add_bone("HairBack1",  (0, 0.33, 1.74), (0, 0.34, 1.38), "Chest")
    add_bone("HairBack2",  (0, 0.34, 1.38), (0, 0.35, 1.00), "HairBack1")
    add_bone("HairFrontR", (-0.33, -0.16, 1.66), (-0.30, -0.25, 1.16), "Chest")
    add_bone("HairFrontL", ( 0.33, -0.16, 1.66), ( 0.30, -0.25, 1.16), "Chest")
    add_bone("HairSideR",  (-0.36, 0.03, 1.76), (-0.43, 0.06, 1.22), "Chest")
    add_bone("HairSideL",  ( 0.36, 0.03, 1.76), ( 0.43, 0.06, 1.22), "Chest")

    for side, suf in [(-1, "R"), (1, "L")]:
        sh, el, wr = arm_coords[suf]
        hand_dir = (wr - el).normalized()
        add_bone(f"Shoulder{suf}", (side * 0.10, 0, 1.48), sh, "Chest")
        add_bone(f"UpperArm{suf}", sh, el, f"Shoulder{suf}")
        add_bone(f"LowerArm{suf}", el, wr, f"UpperArm{suf}")
        add_bone(f"Hand{suf}",     wr, wr + hand_dir * 0.115, f"LowerArm{suf}")

    for side, suf in [(-1, "R"), (1, "L")]:
        hx = side * 0.155
        kx = side * 0.185
        ax = side * 0.215
        add_bone(f"UpperLeg{suf}", (hx, 0.005, 0.90), (kx, 0.003, 0.55), "Hips")
        add_bone(f"LowerLeg{suf}", (kx, 0.003, 0.55), (ax, 0.004, 0.17), f"UpperLeg{suf}")
        add_bone(f"Foot{suf}",     (ax, 0.004, 0.17), (ax, -0.140, 0.06), f"LowerLeg{suf}", roll_vec=(0, 0, 1))
        add_bone(f"Toe{suf}",      (ax, -0.140, 0.06), (ax, -0.265, 0.05), f"Foot{suf}", roll_vec=(0, 0, 1))

    bpy.ops.object.mode_set(mode='OBJECT')

    def get_o(name):
        return bpy.data.objects.get(name)

    # Head & face (rigid)
    for n in ["SM_Revva_Head", "SM_Revva_Ear_R", "SM_Revva_Ear_L", "SM_Revva_Glasses"] + EXPRESSION_MESHES:
        o = get_o(n)
        if o:
            bind_rigid(o, arm_obj, "Head")

    if get_o("SM_Revva_Neck"):
        assign_weights_normalized(get_o("SM_Revva_Neck"), arm_obj, lambda p: {
            "Chest": 1.0 - smoothstep(1.50, 1.58, p.z),
            "Neck": smoothstep(1.50, 1.58, p.z) * (1.0 - smoothstep(1.62, 1.67, p.z)),
            "Head": smoothstep(1.62, 1.67, p.z),
        })
    if get_o("SM_Revva_ChestSkin"):
        bind_rigid(get_o("SM_Revva_ChestSkin"), arm_obj, "Chest")

    # ALL hair: head on top, body-resting sway bones below
    for n in ("SM_Hair_Crown", "SM_Hair_FrontR", "SM_Hair_FrontL"):
        o = get_o(n)
        if o:
            assign_weights_normalized(o, arm_obj, hair_weights)
    if get_o("SM_Hair_Back"):
        assign_weights_normalized(get_o("SM_Hair_Back"), arm_obj, lambda p: hair_weights(p, allow_side=False))

    # Tee & jacket torso (smooth Hips -> Spine -> Chest)
    def torso_w(p):
        if p.z <= 1.04:
            s = smoothstep(0.92, 1.04, p.z)
            return {"Hips": 1.0 - s, "Spine": s}
        elif p.z <= 1.36:
            s = smoothstep(1.08, 1.36, p.z)
            return {"Spine": 1.0 - s, "Chest": s}
        return {"Chest": 1.0}
    for n in ("SM_Revva_WhiteTee", "SM_Revva_JacketTorso"):
        o = get_o(n)
        if o:
            assign_weights_normalized(o, arm_obj, torso_w)

    for side, suf in [(-1, "R"), (1, "L")]:
        sh, el, wr = arm_coords[suf]
        u_dir = (el - sh).normalized()
        l_dir = (wr - el).normalized()

        # Sleeve: carried by the upper arm (only the part hidden inside the torso stays on the chest),
        # cuff softly follows the forearm so a bent elbow never pokes through the fabric.
        sl = get_o(f"SM_Revva_Sleeve_{suf}")
        if sl:
            def sl_w(p, s=suf, sd=side, sh_p=sh, ud=u_dir):
                w_arm = smoothstep(0.24, 0.31, p.x * sd)
                d_ax = (p - sh_p).dot(ud)
                w_low = 0.32 * smoothstep(0.15, 0.255, d_ax)
                return {
                    "Chest": 1.0 - w_arm,
                    f"UpperArm{s}": w_arm * (1.0 - w_low),
                    f"LowerArm{s}": w_arm * w_low,
                }
            assign_weights_normalized(sl, arm_obj, sl_w)

        arm_o = get_o(f"SM_Revva_Arm_{suf}")
        if arm_o:
            def arm_w(p, s=suf, el_p=el, wr_p=wr, lv=l_dir):
                d_el = (p - el_p).dot(lv)
                if d_el < -0.07:
                    return {f"UpperArm{s}": 1.0}
                elif d_el <= 0.07:
                    t = smoothstep(-0.07, 0.07, d_el)
                    return {f"UpperArm{s}": 1.0 - t, f"LowerArm{s}": t}
                d_wr = (p - wr_p).dot(lv)
                if d_wr < -0.035:
                    return {f"LowerArm{s}": 1.0}
                t = smoothstep(-0.035, 0.015, d_wr)
                return {f"LowerArm{s}": 1.0 - t, f"Hand{s}": t}
            assign_weights_normalized(arm_o, arm_obj, arm_w)

        for hn in (f"SM_Revva_Hand_{suf}", f"SM_Revva_HandPeace_{suf}", f"SM_Revva_HandRock_{suf}"):
            ho = get_o(hn)
            if ho:
                bind_rigid(ho, arm_obj, f"Hand{suf}")

    if get_o("SM_Revva_SilverBracelet"):
        bind_rigid(get_o("SM_Revva_SilverBracelet"), arm_obj, "LowerArmR")
    if get_o("SM_Revva_SilverWatch"):
        bind_rigid(get_o("SM_Revva_SilverWatch"), arm_obj, "LowerArmL")

    jeans_o = get_o("SM_Revva_Jeans")
    if jeans_o:
        def jeans_w(p):
            if p.z >= 0.89:
                return {"Hips": 1.0}
            suf = "R" if p.x < 0.0 else "L"
            hip_blend = smoothstep(0.76, 0.89, p.z)
            if p.z > 0.72 and abs(p.x) < 0.04:
                return {"Hips": max(0.55, hip_blend), f"UpperLeg{suf}": 1.0 - max(0.55, hip_blend)}
            if p.z >= 0.62:
                return {"Hips": hip_blend, f"UpperLeg{suf}": 1.0 - hip_blend}
            elif p.z >= 0.46:
                k = smoothstep(0.46, 0.62, p.z)
                return {f"UpperLeg{suf}": k, f"LowerLeg{suf}": 1.0 - k}
            return {f"LowerLeg{suf}": 1.0}
        assign_weights_normalized(jeans_o, arm_obj, jeans_w)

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
#  POSING TOOLKIT
# =========================================================================
def reset_pose(arm_obj):
    for pb in arm_obj.pose.bones:
        pb.rotation_mode = 'XYZ'
        pb.rotation_euler = Euler((0, 0, 0), 'XYZ')
        pb.location = Vector((0, 0, 0))
        pb.scale = Vector((1, 1, 1))


def rot(arm_obj, bname, deg_xyz):
    pb = arm_obj.pose.bones.get(bname)
    if pb:
        pb.rotation_euler = Euler(tuple(math.radians(a) for a in deg_xyz), 'XYZ')


def loc_world(arm_obj, bname, vec):
    """Offset a pose bone by a world-space vector (expressed in its rest frame)."""
    pb = arm_obj.pose.bones.get(bname)
    if pb:
        pb.location = pb.bone.matrix_local.to_3x3().inverted() @ Vector(vec)


def _set_bone_frame(pb, X, Y, Z, T):
    m = Matrix((X, Y, Z)).transposed().to_4x4()
    m.translation = T
    pb.matrix = m


def _update():
    bpy.context.view_layer.update()


def solve_arm(arm_obj, suf, wrist, pole, finger_dir, palm_dir, twist_share=0.65):
    """
    2-bone IK: put the wrist at `wrist`, bend the elbow toward `pole`, point the hand along
    `finger_dir` with its palm facing `palm_dir` (all in armature/world space).
    """
    pbs = arm_obj.pose.bones
    pu, pl, ph = pbs[f"UpperArm{suf}"], pbs[f"LowerArm{suf}"], pbs[f"Hand{suf}"]
    L1 = arm_obj.data.bones[f"UpperArm{suf}"].length
    L2 = arm_obj.data.bones[f"LowerArm{suf}"].length
    _update()
    S = pu.head.copy()
    W = Vector(wrist)
    D = W - S
    dirSW = D.normalized()
    d = max(abs(L1 - L2) + 1e-3, min(L1 + L2 - 1e-3, D.length))
    W = S + dirSW * d
    a = (L1 * L1 - L2 * L2 + d * d) / (2.0 * d)
    h = math.sqrt(max(0.0, L1 * L1 - a * a))
    pv = Vector(pole).normalized()
    pp = pv - dirSW * pv.dot(dirSW)
    if pp.length < 1e-5:
        pp = Vector((0, 1, 0)) - dirSW * dirSW.y
    pp.normalize()
    E = S + dirSW * a + pp * h

    Yu = (E - S).normalized()
    fore = (W - E).normalized()
    Zu = fore - Yu * fore.dot(Yu)
    if Zu.length < 1e-4:
        Zu = Vector((0, -1, 0)) - Yu * (-Yu.y)
    Zu.normalize()
    Xu = Yu.cross(Zu)
    _set_bone_frame(pu, Xu, Yu, Zu, S)
    _update()

    Yh = Vector(finger_dir).normalized()
    Xh = Vector(palm_dir).normalized() * (-1.0 if suf == "R" else 1.0)
    Xh = (Xh - Yh * Xh.dot(Yh)).normalized()
    Zh = Xh.cross(Yh)

    Yl = fore
    Xl = (Xu - Yl * Xu.dot(Yl)).normalized()
    Zl = Xl.cross(Yl)
    zp = Zh - Yl * Zh.dot(Yl)
    if zp.length > 1e-4:
        zp.normalize()
        ang = math.atan2(Zl.cross(zp).dot(Yl), Zl.dot(zp))
        R = Matrix.Rotation(ang * twist_share, 3, Yl)
        Xl = R @ Xl
        Zl = R @ Zl
    _set_bone_frame(pl, Xl, Yl, Zl, pu.tail.copy())
    _update()
    _set_bone_frame(ph, Xh, Yh, Zh, pl.tail.copy())
    _update()


def relaxed_arm(arm_obj, suf, b=0.0, out=0.0):
    """Natural hanging arm: palm to the thigh, elbow slightly soft and pointing back."""
    s = -1 if suf == "R" else 1
    solve_arm(
        arm_obj, suf,
        wrist=(s * (0.500 + out), -0.030 - 0.004 * b, 0.925 + 0.006 * b),
        pole=(s * 0.25, 1.0, -0.15),
        finger_dir=(s * (0.22 + out * 0.8), -0.06, -1.0),
        palm_dir=(-s, 0.12, 0.0),
    )


# =========================================================================
#  AUTO HAIR CLEARANCE — per keyframe, swing the side / front hair bones the least amount
#  needed so raised arms, hands and sleeves never cut through the long hair (and the hair
#  never sinks into the torso while doing so). Pure numpy, ~ms per key.
# =========================================================================
HAIR_CLEAR_BONES = ("HairSideR", "HairSideL", "HairFrontR", "HairFrontL")
HAIR_CLEAR_LAMBDA = 1.0
HAIR_CLEAR_LOG = []
_HAIR_SAMPLE_CACHE = {}
_SIDE_GRID = [(ax, lat, lift) for ax in range(-16, 41, 4) for lat in range(-12, 25, 4)
              for lift in (0.0, 0.02, 0.04, 0.06, 0.08)]
_FRONT_GRID = [(ax, lat, 0.0) for ax in range(-40, 13, 4) for lat in range(-28, 21, 4)]


def _hair_samples(arm_obj):
    if arm_obj.name in _HAIR_SAMPLE_CACHE:
        return _HAIR_SAMPLE_CACHE[arm_obj.name]
    bone_names = [b.name for b in arm_obj.data.bones]
    bidx = {n: i for i, n in enumerate(bone_names)}
    per = {b: ([], []) for b in HAIR_CLEAR_BONES}
    for n in ("SM_Hair_Crown", "SM_Hair_FrontR", "SM_Hair_FrontL"):
        o = bpy.data.objects.get(n)
        if o is None:
            continue
        gname = {vg.index: vg.name for vg in o.vertex_groups}
        mw = o.matrix_world
        for v in list(o.data.vertices)[::4]:
            row = np.zeros(len(bone_names))
            for g in v.groups:
                nm = gname.get(g.group)
                if nm in bidx:
                    row[bidx[nm]] = g.weight
            sw = row.sum()
            if sw <= 0.0:
                continue
            row /= sw
            for b in HAIR_CLEAR_BONES:
                if row[bidx[b]] >= 0.30:
                    per[b][0].append(tuple(mw @ v.co))
                    per[b][1].append(row)
    rng = np.random.default_rng(7)
    out = {}
    for b, (P, W) in per.items():
        if not P:
            continue
        P = np.array(P)
        W = np.array(W)
        if len(P) > 420:
            sel = rng.choice(len(P), 420, replace=False)
            P, W = P[sel], W[sel]
        out[b] = (P, W)
    res = (bone_names, bidx, out)
    _HAIR_SAMPLE_CACHE[arm_obj.name] = res
    return res


def _skin_mats(arm_obj, bone_names):
    M = np.zeros((len(bone_names), 4, 4))
    for i, n in enumerate(bone_names):
        pb = arm_obj.pose.bones[n]
        M[i] = np.array(pb.matrix @ pb.bone.matrix_local.inverted())
    return M


def _seg_pen(Q, a, b, r):
    ab = b - a
    L2 = max(float(ab @ ab), 1e-9)
    t = np.clip(((Q - a) @ ab) / L2, 0.0, 1.0)
    d = np.linalg.norm(Q - (a + t[..., None] * ab), axis=-1)
    return np.maximum(0.0, r - d)


def _arm_capsules(arm_obj):
    caps = []
    pbs = arm_obj.pose.bones
    for suf in ("R", "L"):
        pu, pl, ph = pbs[f"UpperArm{suf}"], pbs[f"LowerArm{suf}"], pbs[f"Hand{suf}"]
        sh, el, wr = np.array(pu.head), np.array(pu.tail), np.array(pl.tail)
        u = (el - sh) / max(1e-6, np.linalg.norm(el - sh))
        hd = np.array(ph.tail) - np.array(ph.head)
        hd = hd / max(1e-6, np.linalg.norm(hd))
        caps.append((sh - 0.02 * u, sh + 0.29 * u, 0.185))   # puffy short sleeve (+margin)
        caps.append((sh + 0.20 * u, el, 0.100))              # bare upper arm
        caps.append((el, wr, 0.098))                         # forearm
        caps.append((wr, wr + 0.17 * hd, 0.095))             # hand
    return caps


def _body_pen(Q, Sinv):
    Qr = Q @ Sinv[:3, :3].T + Sinv[:3, 3]
    z = Qr[..., 2]
    rx = np.interp(z, TORSO_Z, TORSO_RX) + 0.012
    ry = np.interp(z, TORSO_Z, TORSO_RY) + np.where(Qr[..., 1] < 0.0, 0.034, 0.016)   # lapels in front
    r = np.sqrt((Qr[..., 0] / rx) ** 2 + (Qr[..., 1] / ry) ** 2)
    torso = np.where((z > TORSO_Z[0]) & (z < TORSO_Z[-1]), np.maximum(0.0, 1.0 - r) * np.minimum(rx, ry), 0.0)
    neck = _seg_pen(Qr, np.array((0.0, 0.0, 1.47)), np.array((0.0, 0.0, 1.70)), 0.105)
    return torso + neck


def auto_hair_clear(arm_obj, tag=""):
    bone_names, bidx, samples = _hair_samples(arm_obj)
    if not samples:
        return
    caps = _arm_capsules(arm_obj)
    for bname in HAIR_CLEAR_BONES:
        if bname not in samples:
            continue
        grid = _SIDE_GRID if bname.startswith("HairSide") else _FRONT_GRID
        _update()
        M = _skin_mats(arm_obj, bone_names)
        Sinv = np.linalg.inv(M[bidx["Chest"]])
        P, W = samples[bname]
        Ph = np.c_[P, np.ones(len(P))]
        X = np.einsum('bij,nj->bni', M[:, :3, :], Ph)
        posed = np.einsum('nb,bni->ni', W, X)
        k = bidx[bname]
        wk = W[:, k][:, None]
        term = X[k]
        base = posed - wk * term
        pb = arm_obj.pose.bones[bname]
        h = np.array(pb.head)
        sgn = 1.0 if bname.endswith("R") else -1.0     # +lat = swing outward
        lift_dir = np.array((-sgn * 0.35, 0.0, 1.0))
        lift_dir /= np.linalg.norm(lift_dir)            # raised shoulders push the hair up & out
        Rs, ang, Ts = [], [], []
        for ax_deg, lat_deg, lift in grid:
            rx = math.radians(ax_deg)
            ry = math.radians(lat_deg) * sgn
            Rs.append(np.array(Matrix.Rotation(ry, 3, 'Y') @ Matrix.Rotation(rx, 3, 'X')))
            Ts.append(lift_dir * lift)
            ang.append(rx * rx + ry * ry + 0.40 * (lift / 0.05) ** 2)
        Rs = np.array(Rs)
        Ts = np.array(Ts)
        cand = base[None] + wk[None] * (h + Ts[:, None, :] + np.einsum('kij,nj->kni', Rs, term - h))
        pen = np.zeros(cand.shape[:2])
        for a, b, r in caps:
            pen += _seg_pen(cand, a, b, r)
        pen += _body_pen(cand, Sinv)
        E = pen.sum(axis=1) * 100.0 / len(P) + HAIR_CLEAR_LAMBDA * np.array(ang)
        best = int(np.argmin(E))
        i0 = grid.index((0, 0, 0.0))
        HAIR_CLEAR_LOG.append((tag, bname, grid[best], round(float(E[i0]), 3), round(float(E[best]), 3)))
        if best == i0:
            continue
        Rw = Matrix([list(row) for row in Rs[best]]).to_4x4()
        T = Matrix.Translation(Vector(h))
        pb.matrix = Matrix.Translation(Vector(Ts[best])) @ T @ Rw @ T.inverted() @ pb.matrix
    _update()


def capture_clip(arm_obj, name, frames, pose_fn, frame_end=None):
    """Pose the rig on a clean (action-less) skeleton for every key frame, then key ALL bones."""
    ad = arm_obj.animation_data_create()
    ad.action = None
    snaps = []
    for f in frames:
        reset_pose(arm_obj)
        _update()
        pose_fn(f)
        _update()
        auto_hair_clear(arm_obj, f"{name}@{f}")
        snaps.append((f, {pb.name: (pb.location.copy(), pb.rotation_euler.copy()) for pb in arm_obj.pose.bones}))
    reset_pose(arm_obj)
    prev = {}
    for f, snap in snaps:
        for bname, (lc, rt) in snap.items():
            pb = arm_obj.pose.bones[bname]
            if bname in prev:
                rt.make_compatible(prev[bname])
            prev[bname] = rt.copy()
            pb.location = lc
            pb.rotation_euler = rt
            pb.keyframe_insert(data_path="location", frame=f)
            pb.keyframe_insert(data_path="rotation_euler", frame=f)
    act = ad.action
    act.name = name
    tr = ad.nla_tracks.new()
    tr.name = name
    st = tr.strips.new(name, start=1, action=act)
    st.action_frame_end = frame_end or frames[-1]
    tr.mute = True
    ad.action = None
    reset_pose(arm_obj)
    return act


# =========================================================================
#  CLIPS
# =========================================================================
def build_all_animations(arm_obj):
    _HAIR_SAMPLE_CACHE.clear()
    del HAIR_CLEAR_LOG[:]
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode='POSE')
    A = arm_obj

    # ---------------- 1. IDLE ----------------
    def idle(f):
        b = {1: 0.0, 21: 1.0, 41: 0.0, 61: 1.0, 81: 0.0}[f]
        sway = {1: 0.0, 21: 1.0, 41: 0.0, 61: -1.0, 81: 0.0}[f]
        A.pose.bones["Hips"].location = Vector((0, 0, 0.010 * b))
        rot(A, "Spine", (1.0 * b, 0, 0.8 * sway))
        rot(A, "Chest", (-0.8 * b, 0, 0.6 * sway))
        rot(A, "Head", (1.5 * b, 2.0 * sway, -1.2 * sway))
        relaxed_arm(A, "R", b)
        relaxed_arm(A, "L", b)
        rot(A, "HairBack1", (-1.5 - 1.0 * b, 0, 1.2 * sway))
        rot(A, "HairBack2", (-1.0 * b, 0, 1.6 * sway))
        rot(A, "HairFrontR", (1.0 + 0.8 * b, 0, 0))
        rot(A, "HairFrontL", (1.0 + 0.8 * b, 0, 0))
    capture_clip(A, "Idle", [1, 21, 41, 61, 81], idle, 81)

    # ---------------- 2. WALK ----------------
    # (frame, hipZ, ulR, ulL, llR, llL, uaR, uaL, laR, laL, twist)
    walk_frames = [
        (1,  0.00,  26, -24, 10, 28, -12,  22, 14, 12,  3),
        (9,  0.04,   2,   4, 38,  6,   2,   2, 14, 14,  0),
        (17, 0.00, -24,  26, 28, 10,  22, -12, 12, 14, -3),
        (25, 0.04,   4,   2,  6, 38,   2,   2, 14, 14,  0),
        (33, 0.00,  26, -24, 10, 28, -12,  22, 14, 12,  3),
    ]
    wmap = {w[0]: w for w in walk_frames}

    def walk(f):
        _, hz, ul_r, ul_l, ll_r, ll_l, ua_r, ua_l, la_r, la_l, twist = wmap[f]
        A.pose.bones["Hips"].location = Vector((0, 0, hz))
        rot(A, "Hips", (2.0, twist * 1.4, twist * 2.0))
        rot(A, "Spine", (2.5, -twist * 0.8, -twist * 1.4))
        rot(A, "Head", (-1.5, twist * 0.6, -twist * 0.8))
        rot(A, "UpperLegR", (ul_r, 0, 0))
        rot(A, "LowerLegR", (-ll_r, 0, 0))
        rot(A, "FootR", (ll_r * 0.35, 0, 0))
        rot(A, "UpperLegL", (ul_l, 0, 0))
        rot(A, "LowerLegL", (-ll_l, 0, 0))
        rot(A, "FootL", (ll_l * 0.35, 0, 0))
        rot(A, "UpperArmR", (ua_r, 0, -4))
        rot(A, "LowerArmR", (la_r, 0, 0))
        rot(A, "UpperArmL", (ua_l, 0, 4))
        rot(A, "LowerArmL", (la_l, 0, 0))
        # front hair rides forward with the forward-swinging arm (never back into the chest)
        rot(A, "HairFrontR", (2.0 + max(0.0, ua_r) * 0.60, 0, 0))
        rot(A, "HairFrontL", (2.0 + max(0.0, ua_l) * 0.60, 0, 0))
        rot(A, "HairBack1", (-3.0 - hz * 60, 0, -twist * 1.6))
        rot(A, "HairBack2", (-2.0 - hz * 80, 0, -twist * 2.2))
    capture_clip(A, "Walk", [w[0] for w in walk_frames], walk, 33)

    # ---------------- 3. RUN ----------------
    run_frames = [
        (1,  0.00,  38, -36, 16, 52, -16,  34, 42, 34,  5),
        (7,  0.07,   4,   6, 58, 10,   4,   2, 40, 40,  0),
        (13, 0.00, -36,  38, 52, 16,  34, -16, 34, 42, -5),
        (19, 0.07,   6,   4, 10, 58,   2,   4, 40, 40,  0),
        (25, 0.00,  38, -36, 16, 52, -16,  34, 42, 34,  5),
    ]
    rmap = {w[0]: w for w in run_frames}

    def run(f):
        _, hz, ul_r, ul_l, ll_r, ll_l, ua_r, ua_l, la_r, la_l, twist = rmap[f]
        A.pose.bones["Hips"].location = Vector((0, 0, hz))
        rot(A, "Hips", (6.0, twist * 1.5, twist * 2.2))
        rot(A, "Spine", (6.0, -twist, -twist * 1.6))
        rot(A, "Head", (-6.0, twist * 0.6, -twist * 0.8))
        rot(A, "UpperLegR", (ul_r, 0, 0))
        rot(A, "LowerLegR", (-ll_r, 0, 0))
        rot(A, "FootR", (ll_r * 0.3, 0, 0))
        rot(A, "UpperLegL", (ul_l, 0, 0))
        rot(A, "LowerLegL", (-ll_l, 0, 0))
        rot(A, "FootL", (ll_l * 0.3, 0, 0))
        rot(A, "UpperArmR", (ua_r, 0, -7))
        rot(A, "LowerArmR", (la_r, 0, 0))
        rot(A, "UpperArmL", (ua_l, 0, 7))
        rot(A, "LowerArmL", (la_l, 0, 0))
        rot(A, "HairFrontR", (3.0 + max(0.0, ua_r) * 0.65, 0, 0))
        rot(A, "HairFrontL", (3.0 + max(0.0, ua_l) * 0.65, 0, 0))
        rot(A, "HairBack1", (-8.0 - hz * 60, 0, -twist * 1.8))
        rot(A, "HairBack2", (-6.0 - hz * 80, 0, -twist * 2.4))
    capture_clip(A, "Run", [w[0] for w in run_frames], run, 25)

    # ---------------- 4. JUMP ----------------
    def jump(f):
        t = {1: 0.0, 10: 1.0, 20: 0.0}[f]
        A.pose.bones["Hips"].location = Vector((0, 0, 0.05 * t))
        rot(A, "Spine", (-4 * t, 0, 0))
        rot(A, "UpperLegR", (30 * t, 0, -4 * t))
        rot(A, "LowerLegR", (-50 * t, 0, 0))
        rot(A, "UpperLegL", (22 * t, 0, 4 * t))
        rot(A, "LowerLegL", (-40 * t, 0, 0))
        for suf, s in (("R", -1), ("L", 1)):
            solve_arm(A, suf,
                      wrist=(s * (0.50 + 0.14 * t), -0.03 - 0.05 * t, 0.925 + 0.42 * t),
                      pole=(s * 0.4, 1.0, -0.2),
                      finger_dir=(s * (0.22 + 0.5 * t), -0.06, -1.0 + 1.6 * t),
                      palm_dir=(-s * (1.0 - t), 0.1, 0.0) if t < 0.5 else (0, -1.0, 0.1))
        rot(A, "HairBack1", (-14 * t, 0, 0))
        rot(A, "HairBack2", (-12 * t, 0, 0))
        rot(A, "HairFrontR", (6 * t, 0, 0))
        rot(A, "HairFrontL", (6 * t, 0, 0))
    capture_clip(A, "Jump", [1, 10, 20], jump, 20)

    # ---------------- 5. LAND ----------------
    def land(f):
        t = {1: 0.0, 6: 1.0, 16: 0.0}[f]
        A.pose.bones["Hips"].location = Vector((0, 0, -0.08 * t))
        rot(A, "Spine", (8 * t, 0, 0))
        rot(A, "UpperLegR", (22 * t, 0, 0))
        rot(A, "LowerLegR", (-38 * t, 0, 0))
        rot(A, "UpperLegL", (22 * t, 0, 0))
        rot(A, "LowerLegL", (-38 * t, 0, 0))
        relaxed_arm(A, "R", 0.0, 0.06 * t)
        relaxed_arm(A, "L", 0.0, 0.06 * t)
        rot(A, "HairBack1", (-6 * t, 0, 0))
        rot(A, "HairFrontR", (4 * t, 0, 0))
        rot(A, "HairFrontL", (4 * t, 0, 0))
    capture_clip(A, "Land", [1, 6, 16], land, 16)

    # ---------------- 6. INTERACT (friendly reach / pet) ----------------
    def interact(f):
        t = {1: 0.0, 10: 1.0, 18: 0.85, 26: 0.0}[f]
        rot(A, "Spine", (9 * t, 0, 0))
        rot(A, "Chest", (3 * t, 0, 0))
        rot(A, "Head", (6 * t, 0, 0))
        solve_arm(A, "R",
                  wrist=(-0.50 - 0.02 * t, -0.03 - 0.40 * t, 0.925 + 0.24 * t),
                  pole=(-0.6, 0.8, -0.3),
                  finger_dir=(-0.22 * (1 - t), -0.06 - 0.9 * t, -1.0 + 0.6 * t),
                  palm_dir=(1.0 - t, 0.1, -1.0 * t))
        relaxed_arm(A, "L")
        rot(A, "HairFrontR", (2 + 10 * t, 0, -6 * t))
    capture_clip(A, "Interact", [1, 10, 18, 26], interact, 26)

    # ---------------- 7..14 POSES (IK) ----------------
    def body_breath(b, lean=0.0):
        A.pose.bones["Hips"].location = Vector((0, 0, 0.006 * b))
        rot(A, "Spine", (0.8 * b + lean, 0, 0))
        rot(A, "Chest", (-0.6 * b, 0, 0))

    def pose_clip(name, setter, frames=(1, 20, 40)):
        bmap = {frames[0]: 0.0, frames[1]: 1.0, frames[2]: 0.0}
        capture_clip(A, name, list(frames), lambda f: setter(bmap[f]), frames[-1])

    # 7. PEACE — reference hero pose: right hand raised beside the cheek, V fingers up,
    #    palm (curled fingers + thumb) facing the camera, cute head tilt toward the hand.
    def peace(b):
        body_breath(b)
        rot(A, "Hips", (0, -2.0, -2.5))
        rot(A, "Chest", (-0.6 * b, 2.0, 1.5))
        rot(A, "Head", (3.0 + 0.8 * b, -4.0, 7.0))
        solve_arm(A, "R",
                  wrist=(-0.45, -0.37, 1.60 + 0.004 * b),
                  pole=(-1.0, 0.15, -0.55),
                  finger_dir=(-0.10, -0.04, 1.0),
                  palm_dir=(0.10, -1.0, 0.0))
        relaxed_arm(A, "L", b, 0.03)
        rot(A, "UpperLegR", (-2, -4, 3))
        rot(A, "UpperLegL", (2, 5, -3))
        loc_world(A, "HairFrontR", (0.05, -0.015, 0.0))
        rot(A, "HairFrontR", (3.0, 0, 6.0))
        rot(A, "HairBack1", (-2.0 - b, 0, 2.0))
    pose_clip("Pose_Peace", peace)

    # 8. CUTE — fists by the cheeks, elbows out, head tilt (pout face in game)
    def cute(b):
        body_breath(b)
        rot(A, "Head", (5.0, 0.0, -6.0 - b))
        for suf, s in (("R", -1), ("L", 1)):
            solve_arm(A, suf,
                      wrist=(s * 0.52, -0.25, 1.56 + 0.005 * b),
                      pole=(s * 1.0, 0.35, -0.6),
                      finger_dir=(-s * 0.15, -0.10, 1.0),
                      palm_dir=(-s * 0.55, 0.85, 0.0))
        rot(A, "HairBack1", (-2.0 - b, 0, 0))
    pose_clip("Pose_Cute", cute)

    # 9. ROCK — both rock-on hands raised, elbows out
    def rock(b):
        body_breath(b)
        rot(A, "Head", (-3.0, 0.0, 4.0 + b))
        for suf, s in (("R", -1), ("L", 1)):
            solve_arm(A, suf,
                      wrist=(s * 0.64, -0.20, 1.70 + 0.01 * b),
                      pole=(s * 1.0, 0.45, -0.75),
                      finger_dir=(s * 0.18, -0.10, 1.0),
                      palm_dir=(0.0, -1.0, 0.0))
        rot(A, "HairBack1", (-3.0 - b, 0, 0))
    pose_clip("Pose_Rock", rock)

    # 10. WAVE — right hand up beside the head, open palm to camera, waving
    def wave_set(w):
        body_breath(0.5)
        rot(A, "Head", (2.0, 4.0, -4.0))
        ang = math.radians(16.0 * w)
        solve_arm(A, "R",
                  wrist=(-0.62, -0.16, 1.72),
                  pole=(-1.0, 0.35, -0.7),
                  finger_dir=(-math.sin(ang) - 0.06, -0.05, math.cos(ang)),
                  palm_dir=(0.0, -1.0, 0.0))
        relaxed_arm(A, "L", 0.5)
    wmap2 = {1: -1.0, 10: 1.0, 20: -1.0, 30: 1.0, 40: -1.0}
    capture_clip(A, "Pose_Wave", [1, 10, 20, 30, 40], lambda f: wave_set(wmap2[f]), 40)

    # 11. SIT — seated, hands resting on the thighs
    def sit(b):
        A.pose.bones["Hips"].location = Vector((0, 0.04, -0.34))
        rot(A, "Spine", (-4, 0, 0))
        rot(A, "Head", (3, 3 * b, 0))
        rot(A, "UpperLegR", (82, 0, -5))
        rot(A, "LowerLegR", (-80, 0, 0))
        rot(A, "FootR", (-2, 0, 0))
        rot(A, "UpperLegL", (82, 0, 5))
        rot(A, "LowerLegL", (-80, 0, 0))
        rot(A, "FootL", (-2, 0, 0))
        _update()
        for suf, s in (("R", -1), ("L", 1)):
            solve_arm(A, suf,
                      wrist=(s * 0.31, -0.30, 0.74 + 0.004 * b),
                      pole=(s * 0.9, 0.5, -0.2),
                      finger_dir=(-s * 0.15, -1.0, -0.35),
                      palm_dir=(0.0, 0.0, -1.0))
        rot(A, "HairBack1", (-2.0, 0, 0))
    pose_clip("Pose_Sit", sit)

    # 12. THINK — fist under the chin, other arm folded across the waist
    def think(b):
        body_breath(b)
        rot(A, "Head", (5.0, -6.0, 5.0 + b))
        loc_world(A, "HairFrontR", (-0.04, -0.03, 0.02))
        rot(A, "HairFrontR", (6.0, 0, -6.0))
        loc_world(A, "HairFrontL", (0.03, -0.04, 0.0))
        rot(A, "HairFrontL", (8.0, 0, 0))
        solve_arm(A, "R",
                  wrist=(-0.12, -0.42, 1.43 + 0.004 * b),
                  pole=(-0.5, -0.4, -1.0),
                  finger_dir=(0.10, 0.15, 1.0),
                  palm_dir=(0.25, 1.0, 0.0))
        solve_arm(A, "L",
                  wrist=(0.02, -0.42, 1.12),
                  pole=(1.0, -0.35, -0.7),
                  finger_dir=(-1.0, -0.15, 0.10),
                  palm_dir=(0.0, 0.25, 1.0))
    pose_clip("Pose_Think", think)

    # 13. YAY — both arms up in a happy V, open palms forward
    def yay(f):
        b = {1: 0.0, 15: 1.0, 30: 0.0}[f]
        A.pose.bones["Hips"].location = Vector((0, 0, 0.035 * b))
        rot(A, "Head", (-5.0, 0, 0))
        for suf, s in (("R", -1), ("L", 1)):
            solve_arm(A, suf,
                      wrist=(s * (0.78 + 0.02 * b), -0.10, 1.78 + 0.02 * b),
                      pole=(s * 1.0, 0.3, -0.8),
                      finger_dir=(s * 0.55, -0.05, 1.0),
                      palm_dir=(0.0, -1.0, 0.0))
        rot(A, "HairBack1", (-6 * b - 2, 0, 0))
        rot(A, "HairBack2", (-5 * b, 0, 0))
    capture_clip(A, "Pose_Yay", [1, 15, 30], yay, 30)

    # 14. LOVE — both open hands cupping the cheeks (aww!)
    def love(b):
        body_breath(b)
        rot(A, "Head", (4.0, 0, 3.0 * b))
        loc_world(A, "HairFrontR", (0.05, -0.03, 0.02))
        loc_world(A, "HairFrontL", (-0.05, -0.03, 0.02))
        rot(A, "HairFrontR", (6.0, 0, 6.0))
        rot(A, "HairFrontL", (6.0, 0, -6.0))
        for suf, s in (("R", -1), ("L", 1)):
            solve_arm(A, suf,
                      wrist=(s * 0.40, -0.40, 1.56 + 0.004 * b),
                      pole=(s * 1.0, 0.0, -0.8),
                      finger_dir=(-s * 0.25, 0.05, 1.0),
                      palm_dir=(-s * 0.55, 0.85, 0.0))
    pose_clip("Pose_Love", love)

    reset_pose(arm_obj)
    bpy.ops.object.mode_set(mode='OBJECT')


# =========================================================================
#  VISIBILITY HELPERS / STUDIO / RENDER / EXPORT
# =========================================================================
def set_visible(name, vis):
    o = bpy.data.objects.get(name)
    if o:
        o.hide_viewport = not vis
        o.hide_render = not vis


def apply_expression(expr):
    show = set(EXPRESSIONS.get(expr, EXPRESSIONS["normal"]))
    for n in EXPRESSION_MESHES:
        set_visible(n, n in show)


def apply_default_visibility():
    for n in TOGGLE_MESHES:
        set_visible(n, n in DEFAULT_VISIBLE)


def apply_pose_hands(pose_name):
    apply_default_visibility()
    for suf, mesh in POSE_HANDS.get(pose_name, {}).items():
        set_visible(f"SM_Revva_Hand_{suf}", False)
        set_visible(mesh, True)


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


def show_action(arm_obj, act_name, frame):
    ad = arm_obj.animation_data
    for tr in ad.nla_tracks:
        tr.mute = True
    ad.action = bpy.data.actions.get(act_name) if act_name else None
    apply_pose_hands(act_name or "")
    bpy.context.scene.frame_set(frame)


def render_checkpoint3_and_export(arm_obj):
    cam = ensure_studio_rig()
    scene = bpy.context.scene

    def render_action_shot(fname, act_name, frame, cam_loc, look_at, res=(640, 860)):
        scene.render.resolution_x, scene.render.resolution_y = res
        show_action(arm_obj, act_name, frame)
        cam.location = Vector(cam_loc)
        cam.rotation_euler = (Vector(look_at) - cam.location).to_track_quat('-Z', 'Y').to_euler()
        scene.render.filepath = os.path.join(OUT_DIR, fname)
        bpy.ops.render.render(write_still=True)

    render_action_shot("cp8_hero_peace.png",       "Pose_Peace", 20, (0.0, -3.85, 1.20), (0.0, 0.0, 1.13), (640, 880))
    render_action_shot("cp8_peace_hand_close.png", "Pose_Peace", 20, (-0.32, -2.05, 1.72), (-0.22, -0.08, 1.66), (640, 640))
    render_action_shot("cp8_idle_front.png",       "Idle",        1, (0.0, -3.85, 1.20), (0.0, 0.0, 1.13), (640, 860))
    render_action_shot("cp8_walk_3q.png",          "Walk",        1, (-2.1, -3.25, 1.25), (0.0, 0.0, 1.10), (640, 800))
    render_action_shot("cp8_back.png",             "Idle",        1, (0.0,  3.85, 1.20), (0.0, 0.0, 1.13), (640, 840))

    # Back to bind pose, all NLA tracks live for the exporter
    ad = arm_obj.animation_data
    ad.action = None
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode='POSE')
    reset_pose(arm_obj)
    bpy.ops.object.mode_set(mode='OBJECT')
    for tr in ad.nla_tracks:
        tr.mute = False

    # Default look for the saved .blend (Normal eyes + mitten hands)
    apply_default_visibility()
    bpy.ops.wm.save_as_mainfile(filepath=SAVE_BLEND_PATH)

    # Export: every toggle mesh must be visible/selectable so the game can switch them
    for n in TOGGLE_MESHES:
        set_visible(n, True)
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

    # Leave the live viewport in the hero peace pose
    show_action(arm_obj, "Pose_Peace", 20)
    cam.location = Vector((0.0, -3.85, 1.20))
    cam.rotation_euler = (Vector((0.0, 0.0, 1.13)) - cam.location).to_track_quat('-Z', 'Y').to_euler()
    return os.path.getsize(EXPORT_GLB_PATH)


def build_all():
    """Full V8 rebuild: head/hair -> body/clothes -> rig/weights -> clips -> renders -> GLB."""
    import importlib
    import hero_stage1_head_hair as s1
    import hero_stage2_body_clothes as s2
    s1.build_stage1()
    arm_coords = s2.build_stage2()
    arm = build_rig_and_weights(arm_coords)
    build_all_animations(arm)
    return arm
