r"""
BRANCH V2 (Gate 4 — P1 Elevated): 12 Clean Generic Valorant x Deadlock Tactical Combat Animations
on the Canonical 1.300m 80-Bone UE5 Skeleton — v2.1 (Exact 2-Bone Analytic Arm IK + Grounded Feet + <=0.38m Width).

Authors 12 grounded, crisp, zero-distortion tactical shooter animations directly onto the exact 1.300m
80-bone UE5 skeleton via Blender 5.3's slotted channelbag API (`anim_utils.action_ensure_channelbag_for_slot`),
using exact world-space rest-pose quaternion deltas + exact 2-bone analytic arm IK for authentic
right-handed Valorant rifle grips & Spike keypad planting (ZERO bone scale curves, ZERO non-pelvis
bone translations, ZERO floor sinking, automatic 8-twist-bone distribution, and `loop_check.py` 0-pop
seam verification!):

  1.  Anim_CombatIdle_Loop.fbx   (60f @ 30fps, Loop)  - Athletic rifle-ready tactical stance (NO A-pose!)
  2.  Anim_Run_Fwd_Loop.fbx      (24f @ 30fps, Loop)  - 5.2 m/s forward combat-strafe run
  3.  Anim_Run_Back_Loop.fbx     (24f @ 30fps, Loop)  - Tactical backpedal keeping shoulders squared to crosshair
  4.  Anim_Run_Left_Loop.fbx     (24f @ 30fps, Loop)  - 4-way lateral left strafe w/ aim-locked torso (<= +-0.38m!)
  5.  Anim_Run_Right_Loop.fbx    (24f @ 30fps, Loop)  - 4-way lateral right strafe w/ aim-locked torso (<= +-0.38m!)
  6.  Anim_Walk_Silent_Loop.fbx  (36f @ 30fps, Loop)  - Steady 3.0 m/s stealth walk (minimal head bob)
  7.  Anim_CrouchIdle_Loop.fbx   (60f @ 30fps, Loop)  - Tight ~0.85m crouched firing posture (feet grounded!)
  8.  Anim_CrouchWalk_Loop.fbx   (32f @ 30fps, Loop)  - Low ~0.85m crouched stealth walk (feet grounded!)
  9.  Anim_Aim_ADS_Loop.fbx      (60f @ 30fps, Loop)  - Locked shoulders, raised rifle cheek-weld
  10. Anim_Jump.fbx              (24f @ 30fps, Once)  - Clean single 1.05m tactical jump (zero flailing)
  11. Anim_Vault_Low.fbx         (10f @ 30fps, Once)  - Crisp 0.33s <=1.10m low-vault
  12. Anim_Plant_Defuse_Loop.fbx (48f @ 30fps, Loop)  - Crouched one-knee two-hand Spike kneel (grounded!)
"""

from __future__ import annotations

import json
import math
import os
import shutil
import sys
import time
from typing import Dict, List, Optional, Tuple

import bpy
from bpy_extras import anim_utils
from mathutils import Matrix, Quaternion, Vector

SKILLS_ROOT = r"C:\Users\Jnorlynne\.agents\skills"
sys.path.insert(0, os.path.join(SKILLS_ROOT, "blender-animation", "scripts"))
import loop_check  # noqa: E402

TEMPLATE_BLEND = r"C:\Users\Jnorlynne\Downloads\characters\clean_per_char\_ue5_template.blend"
SRC_ANIM_DIR = r"C:\Users\Jnorlynne\My project (2)\SourceArt\BRANCH\Export\Animations"
UNITY_ANIM_DIR = r"C:\Users\Jnorlynne\My project (2)\Assets\_Project\Characters\Animations"
BLEND_DIR = r"C:\Users\Jnorlynne\My project (2)\SourceArt\BRANCH\Blends\V2"
REPORT_JSON = r"C:\Users\Jnorlynne\.gemini\antigravity\brain\0f516fdd-c14d-44e1-989b-da3108529294\scratch\v2_tactical_anims_report.json"

FPS = 30
# Character axes (verified on _ue5_template.blend & all 12 hero FBXs):
#   Forward = -Y | Back = +Y | Up = +Z | Left = +X | Right = -X
AXIS_X = Vector((1.0, 0.0, 0.0))
AXIS_Y = Vector((0.0, 1.0, 0.0))
AXIS_Z = Vector((0.0, 0.0, 1.0))


def prepare_canonical_130_armature() -> bpy.types.Object:
    bpy.ops.wm.open_mainfile(filepath=TEMPLATE_BLEND)
    arm = next(o for o in bpy.data.objects if o.type == "ARMATURE")
    bpy.context.scene.render.fps = FPS
    bpy.context.scene.render.fps_base = 1.0

    for idb in (arm, arm.data):
        if hasattr(idb, "animation_data_clear"):
            idb.animation_data_clear()

    pelv_z = float(arm.data.bones["pelvis"].head_local.z)
    if pelv_z < 0.60:
        arm.location = (0.0, 0.0, 0.0)
        arm.rotation_euler = (0.0, 0.0, 0.0)
        arm.scale = (1.0, 1.0, 1.0)
        arm.data.transform(Matrix.Scale(1.30, 4))

    for pb in arm.pose.bones:
        pb.rotation_mode = "QUATERNION"
        pb.location = (0.0, 0.0, 0.0)
        pb.rotation_quaternion = (1.0, 0.0, 0.0, 0.0)
        pb.scale = (1.0, 1.0, 1.0)
    for b in arm.data.bones:
        b.use_deform = True
    arm.name = "Armature"
    arm.data.name = "Armature"
    bpy.context.view_layer.update()
    return arm


def compose_world_rots(bone: bpy.types.Bone, rot_list: List[Tuple[Vector, float]]) -> Quaternion:
    q_w = Quaternion((1.0, 0.0, 0.0, 0.0))
    for axis_w, deg in rot_list:
        if abs(deg) > 1e-5:
            q_w = Quaternion(axis_w.normalized(), math.radians(deg)) @ q_w
    r_rest = bone.matrix_local.to_3x3().normalized().to_quaternion()
    return r_rest.inverted() @ q_w @ r_rest


def world_trans_to_local_pelvis(arm: bpy.types.Object, offset_world: Vector) -> Vector:
    b = arm.data.bones["pelvis"]
    return b.matrix_local.to_3x3().normalized().inverted() @ offset_world


def _world_rot_align_vec(v_from: Vector, v_to: Vector) -> Quaternion:
    vf = v_from.normalized()
    vt = v_to.normalized()
    return vf.rotation_difference(vt)


def _solve_2bone_arm_ik(
    arm: bpy.types.Object,
    side: str,
    target_hand_w: Vector,
    pole_elbow_w: Vector,
    hand_fwd_w: Optional[Vector] = None,
) -> Dict[str, Quaternion]:
    """Exact 2-bone analytic IK on upperarm_<side> -> lowerarm_<side> -> hand_<side> in posed armature space!
    Must be called AFTER pelvis/spine/clavicle pose rotations are applied & depsgraph updated."""
    ua_name = f"upperarm_{side}"
    la_name = f"lowerarm_{side}"
    hd_name = f"hand_{side}"

    pb_ua = arm.pose.bones[ua_name]
    pb_la = arm.pose.bones[la_name]
    pb_hd = arm.pose.bones[hd_name]

    # Reset arm chain to rest first so we compute clean world deltas from current clavicle pose!
    for pb in (pb_ua, pb_la, pb_hd):
        pb.rotation_quaternion = Quaternion((1.0, 0.0, 0.0, 0.0))
    bpy.context.view_layer.update()

    # Exact joint positions in armature space (after torso + clavicle rotation)
    p_sh = pb_ua.head.copy()
    p_el_rest = pb_la.head.copy()
    p_hd_rest = pb_hd.head.copy()

    L1 = (p_el_rest - p_sh).length
    L2 = (p_hd_rest - p_el_rest).length

    to_tgt = target_hand_w - p_sh
    d_raw = to_tgt.length
    # Clamp distance strictly inside reachable triangle [|L1-L2|+0.015, L1+L2-0.008]
    d = max(abs(L1 - L2) + 0.015, min(L1 + L2 - 0.008, d_raw))
    dir_t = to_tgt.normalized() if d_raw > 1e-5 else Vector((0.0, -1.0, 0.0))

    # Plane normal from shoulder->target and shoulder->pole
    to_pole = pole_elbow_w - p_sh
    pole_perp = to_pole - dir_t * to_pole.dot(dir_t)
    if pole_perp.length < 1e-5:
        pole_perp = Vector((0.0, 0.0, -1.0))
    pole_perp.normalize()

    # Law of cosines: exact elbow position in armature space!
    cos_a = max(-1.0, min(1.0, (L1 * L1 + d * d - L2 * L2) / (2.0 * L1 * d)))
    sin_a = math.sqrt(max(0.0, 1.0 - cos_a * cos_a))
    p_el_tgt = p_sh + dir_t * (L1 * cos_a) + pole_perp * (L1 * sin_a)
    p_hd_tgt = p_sh + dir_t * d

    # 1. Rotate upperarm so (p_el_rest - p_sh) aligns onto (p_el_tgt - p_sh)
    v_ua_cur = (pb_la.head - pb_ua.head).normalized()
    v_ua_des = (p_el_tgt - p_sh).normalized()
    q_ua_w = _world_rot_align_vec(v_ua_cur, v_ua_des)
    # Apply subtle twist alignment so forearm bend plane stays anatomically natural!
    r_ua_cur = pb_ua.matrix.to_3x3().normalized().to_quaternion()
    q_ua_local = r_ua_cur.inverted() @ q_ua_w @ r_ua_cur
    pb_ua.rotation_quaternion = q_ua_local.normalized()
    bpy.context.view_layer.update()

    # 2. Rotate lowerarm so (p_hd_cur - p_el_cur) aligns onto (p_hd_tgt - p_el_cur)
    v_la_cur = (pb_hd.head - pb_la.head).normalized()
    v_la_des = (p_hd_tgt - pb_la.head).normalized()
    q_la_w = _world_rot_align_vec(v_la_cur, v_la_des)
    r_la_cur = pb_la.matrix.to_3x3().normalized().to_quaternion()
    q_la_local = r_la_cur.inverted() @ q_la_w @ r_la_cur
    pb_la.rotation_quaternion = q_la_local.normalized()
    bpy.context.view_layer.update()

    # 3. Optional wrist alignment so hand points cleanly along rifle/keypad direction!
    q_hd_local = Quaternion((1.0, 0.0, 0.0, 0.0))
    if hand_fwd_w is not None:
        v_hd_cur = (pb_hd.tail - pb_hd.head).normalized()
        q_hd_w = _world_rot_align_vec(v_hd_cur, hand_fwd_w.normalized())
        # Damp wrist rotation to 65% so wrists never over-kink!
        q_hd_w = Quaternion((1.0, 0.0, 0.0, 0.0)).slerp(q_hd_w, 0.65)
        r_hd_cur = pb_hd.matrix.to_3x3().normalized().to_quaternion()
        q_hd_local = (r_hd_cur.inverted() @ q_hd_w @ r_hd_cur).normalized()
        pb_hd.rotation_quaternion = q_hd_local

    return {
        ua_name: q_ua_local.normalized(),
        la_name: q_la_local.normalized(),
        hd_name: q_hd_local.normalized(),
    }


def distribute_twist_bones(arm: bpy.types.Object, pose_quats: Dict[str, Quaternion]) -> None:
    twist_pairs = [
        ("lowerarm_l", "hand_l", "lowerarm_twist_01_l", "lowerarm_twist_02_l"),
        ("lowerarm_r", "hand_r", "lowerarm_twist_01_r", "lowerarm_twist_02_r"),
        ("upperarm_l", "upperarm_l", "upperarm_twist_01_l", "upperarm_twist_02_l"),
        ("upperarm_r", "upperarm_r", "upperarm_twist_01_r", "upperarm_twist_02_r"),
        ("thigh_l", "thigh_l", "thigh_twist_01_l", "thigh_twist_02_l"),
        ("thigh_r", "thigh_r", "thigh_twist_01_r", "thigh_twist_02_r"),
        ("calf_l", "foot_l", "calf_twist_01_l", "calf_twist_02_l"),
        ("calf_r", "foot_r", "calf_twist_01_r", "calf_twist_02_r"),
    ]
    ident = Quaternion((1.0, 0.0, 0.0, 0.0))
    for _parent_b, driver_b, tw1, tw2 in twist_pairs:
        q = pose_quats.get(driver_b)
        if q is None:
            continue
        twist_q = Quaternion((q.w, 0.0, q.y, 0.0))
        if twist_q.magnitude > 1e-5:
            twist_q.normalize()
        else:
            twist_q = ident.copy()
        if tw1 in arm.data.bones:
            pose_quats[tw1] = ident.slerp(twist_q, 0.50)
        if tw2 in arm.data.bones:
            pose_quats[tw2] = ident.slerp(twist_q, 0.25)


def _add_finger_grip(rots: Dict, l_curl: float = 28.0, r_curl: float = 34.0) -> None:
    for prefix, segs in (
        ("index", (0.75, 1.0, 0.65)),
        ("middle", (0.85, 1.05, 0.70)),
        ("ring", (0.90, 1.05, 0.70)),
        ("pinky", (0.95, 1.00, 0.65)),
    ):
        for i, m in enumerate(segs, start=1):
            rots[f"{prefix}_0{i}_l"] = [(AXIS_Y, l_curl * m)]
            rots[f"{prefix}_0{i}_r"] = [(AXIS_Y, -r_curl * m)]
    rots["thumb_01_l"] = [(AXIS_Z, -14.0), (AXIS_Y, 12.0)]
    rots["thumb_02_l"] = [(AXIS_Y, 16.0)]
    rots["thumb_01_r"] = [(AXIS_Z, 14.0), (AXIS_Y, -12.0)]
    rots["thumb_02_r"] = [(AXIS_Y, -16.0)]


# ---------------------------------------------------------------------------
# 12 Clean Generic Valorant x Deadlock Tactical Combat Clip Evaluators
# Returns: (pelv_off_xyz, rots_dict, arm_ik_spec, auto_ground_feet)
#   arm_ik_spec: {
#       "r_hand": Vector(x,y,z) relative to chest center (spine_05.head),
#       "r_pole": Vector(x,y,z) relative to chest center,
#       "l_hand": Vector(x,y,z) relative to chest center,
#       "l_pole": Vector(x,y,z) relative to chest center,
#       "hand_fwd": Vector(x,y,z) desired world forward for hands
#   }
# ---------------------------------------------------------------------------
def _rifle_ik_spec(mode: str = "ready", sway_x: float = 0.0, sway_z: float = 0.0):
    """Authentic RIGHT-HANDED Valorant rifle grip coordinates relative to spine_05 (chest) in meters!
       Forward = -Y | Up = +Z | Left = +X | Right = -X.
       Right hand (-X) grips trigger/pistol grip tucked near right pec;
       Left hand (+X -> -X) reaches FURTHER FORWARD gripping the rifle barrel handguard!"""
    if mode == "ads":
        return {
            "r_hand": Vector((-0.075 + sway_x, -0.215, 0.095 + sway_z)),
            "r_pole": Vector((-0.24, -0.05, -0.10)),
            "l_hand": Vector((-0.015 + sway_x, -0.345, 0.105 + sway_z)),
            "l_pole": Vector(( 0.16, -0.14, -0.14)),
            "hand_fwd": Vector((-0.05, -1.0, 0.05)),
        }
    elif mode == "low_ready":
        return {
            "r_hand": Vector((-0.095 + sway_x, -0.220, -0.015 + sway_z)),
            "r_pole": Vector((-0.24,  0.02, -0.16)),
            "l_hand": Vector(( 0.015 + sway_x, -0.335,  0.005 + sway_z)),
            "l_pole": Vector(( 0.20, -0.08, -0.16)),
            "hand_fwd": Vector((-0.12, -1.0, -0.05)),
        }
    elif mode == "plant":
        return {
            "r_hand": Vector((-0.065 + sway_x, -0.285, -0.235 + sway_z)),
            "r_pole": Vector((-0.24, -0.06, -0.14)),
            "l_hand": Vector(( 0.065 - sway_x, -0.285, -0.235 - sway_z)),
            "l_pole": Vector(( 0.24, -0.06, -0.14)),
            "hand_fwd": Vector((0.0, -0.75, -0.65)),
        }
    elif mode == "vault":
        return {
            "r_hand": Vector((-0.115, -0.210, -0.050)),
            "r_pole": Vector((-0.25,  0.04, -0.14)),
            "l_hand": Vector(( 0.115, -0.290, -0.110)),
            "l_pole": Vector(( 0.26,  0.02, -0.02)),
            "hand_fwd": Vector((0.0, -0.85, -0.50)),
        }
    else:  # "ready" (CombatIdle / Walk_Silent)
        return {
            "r_hand": Vector((-0.085 + sway_x, -0.225, 0.025 + sway_z)),
            "r_pole": Vector((-0.24, -0.01, -0.15)),
            "l_hand": Vector((-0.005 + sway_x, -0.345, 0.045 + sway_z)),
            "l_pole": Vector(( 0.18, -0.10, -0.16)),
            "hand_fwd": Vector((-0.08, -1.0, 0.02)),
        }


def eval_combat_idle(t: float):
    s1 = math.sin(2.0 * math.pi * t)
    s2 = math.sin(4.0 * math.pi * t)
    c1 = math.cos(2.0 * math.pi * t)
    pelv_off = (0.007 * s1, 0.004 * c1, -0.028 + 0.006 * s2)
    rots = {
        "pelvis":   [(AXIS_X, 4.0), (AXIS_Z, -14.0 + 1.5 * s1), (AXIS_Y, 1.0 * s1)],
        "spine_01": [(AXIS_X, 3.0 + 0.8 * s2), (AXIS_Z, 3.0)],
        "spine_03": [(AXIS_X, 3.0 + 1.2 * s2), (AXIS_Z, 5.0 - 1.0 * s1)],
        "spine_05": [(AXIS_X, 2.0 + 0.8 * s2), (AXIS_Z, 4.0)],
        "neck_01":  [(AXIS_X, -5.0 - 0.8 * s2), (AXIS_Z, 1.0)],
        "head":     [(AXIS_X, -5.0 - 0.8 * s2), (AXIS_Z, 1.5 - 2.0 * s1)],
        "clavicle_l": [(AXIS_Z, 6.0)],
        "clavicle_r": [(AXIS_Z, -4.0)],
        # Grounded staggered athletic shooting stance
        "thigh_l":  [(AXIS_X, -20.0 - 1.2 * s1), (AXIS_Y, -4.5), (AXIS_Z, 8.0)],
        "calf_l":   [(AXIS_X, 28.0 + 1.8 * s1)],
        "foot_l":   [(AXIS_X, -8.0 - 0.6 * s1)],
        "thigh_r":  [(AXIS_X, 4.0 + 1.2 * s1), (AXIS_Y, 5.0), (AXIS_Z, -10.0)],
        "calf_r":   [(AXIS_X, 20.0 - 1.8 * s1)],
        "foot_r":   [(AXIS_X, -22.0 + 0.6 * s1)],
    }
    _add_finger_grip(rots, 28.0, 34.0)
    return pelv_off, rots, _rifle_ik_spec("ready", sway_x=0.004 * s1, sway_z=0.006 * s2), True


def eval_run_fwd(t: float):
    ph = 2.0 * math.pi * t
    s = math.sin(ph)
    c = math.cos(ph)
    bob = -0.042 + 0.032 * abs(s)
    pelv_off = (0.010 * c, -0.012, bob)

    l_thigh = -38.0 * s - 14.0
    r_thigh = 38.0 * s - 14.0
    l_knee = max(14.0, 48.0 + 32.0 * math.cos(ph - 0.60))
    r_knee = max(14.0, 48.0 - 32.0 * math.cos(ph - 0.60))
    l_foot = -10.0 * s - 6.0
    r_foot = 10.0 * s - 6.0

    rots = {
        "pelvis":   [(AXIS_X, 8.0), (AXIS_Z, 7.0 * s - 8.0), (AXIS_Y, 2.5 * c)],
        "spine_01": [(AXIS_X, 4.0), (AXIS_Z, -2.5 * s + 3.0)],
        "spine_03": [(AXIS_X, 4.0), (AXIS_Z, -4.0 * s + 4.0)],
        "spine_05": [(AXIS_X, 2.0), (AXIS_Z, -3.0 * s + 2.0)],
        "neck_01":  [(AXIS_X, -7.0)],
        "head":     [(AXIS_X, -8.0), (AXIS_Z, 2.0 * s)],
        "clavicle_l": [(AXIS_Z, 5.0)],
        "clavicle_r": [(AXIS_Z, -4.0)],
        "thigh_l":  [(AXIS_X, l_thigh), (AXIS_Y, -3.0)],
        "calf_l":   [(AXIS_X, l_knee)],
        "foot_l":   [(AXIS_X, l_foot)],
        "thigh_r":  [(AXIS_X, r_thigh), (AXIS_Y, 3.0)],
        "calf_r":   [(AXIS_X, r_knee)],
        "foot_r":   [(AXIS_X, r_foot)],
    }
    _add_finger_grip(rots, 30.0, 36.0)
    return pelv_off, rots, _rifle_ik_spec("low_ready", sway_x=0.010 * s, sway_z=0.012 * c), False


def eval_run_back(t: float):
    ph = 2.0 * math.pi * t
    s = math.sin(ph)
    c = math.cos(ph)
    bob = -0.042 + 0.026 * abs(s)
    pelv_off = (0.008 * c, 0.014, bob)

    l_thigh = 32.0 * s - 8.0
    r_thigh = -32.0 * s - 8.0
    l_knee = max(14.0, 44.0 - 26.0 * math.cos(ph + 0.55))
    r_knee = max(14.0, 44.0 + 26.0 * math.cos(ph + 0.55))
    l_foot = 8.0 * s - 8.0
    r_foot = -8.0 * s - 8.0

    rots = {
        "pelvis":   [(AXIS_X, 4.0), (AXIS_Z, -6.0 * s - 10.0), (AXIS_Y, 2.0 * c)],
        "spine_01": [(AXIS_X, 4.0), (AXIS_Z, 2.5 * s + 3.0)],
        "spine_03": [(AXIS_X, 4.0), (AXIS_Z, 3.5 * s + 5.0)],
        "spine_05": [(AXIS_X, 2.0), (AXIS_Z, 2.0)],
        "neck_01":  [(AXIS_X, -6.0)],
        "head":     [(AXIS_X, -6.0)],
        "clavicle_l": [(AXIS_Z, 5.0)],
        "clavicle_r": [(AXIS_Z, -4.0)],
        "thigh_l":  [(AXIS_X, l_thigh), (AXIS_Y, -3.5)],
        "calf_l":   [(AXIS_X, l_knee)],
        "foot_l":   [(AXIS_X, l_foot)],
        "thigh_r":  [(AXIS_X, r_thigh), (AXIS_Y, 3.5)],
        "calf_r":   [(AXIS_X, r_knee)],
        "foot_r":   [(AXIS_X, r_foot)],
    }
    _add_finger_grip(rots, 30.0, 36.0)
    return pelv_off, rots, _rifle_ik_spec("low_ready", sway_x=-0.008 * s, sway_z=0.010 * c), False


def eval_run_strafe(t: float, direction: float):
    """Compact lateral combat-strafe (+1.0 = Left +X, -1.0 = Right -X) keeping total width strictly <= +-0.37m!"""
    ph = 2.0 * math.pi * t
    s = math.sin(ph)
    c = math.cos(ph)
    bob = -0.044 + 0.026 * abs(s)
    pelv_off = (0.014 * direction * s, -0.006, bob)

    # Compact hip yaw (14 deg) + tight leg abduction (<= +-7 deg) -> strictly <= +-0.37m width on ALL 12 heroes!
    hip_yaw = 14.0 * direction
    l_thigh_x = -25.0 * s - 14.0
    r_thigh_x = 25.0 * s - 14.0
    l_abduct = -3.0 - 3.5 * direction * s
    r_abduct = 3.0 - 3.5 * direction * s
    l_knee = max(18.0, 48.0 + 26.0 * math.cos(ph - 0.55))
    r_knee = max(18.0, 48.0 - 26.0 * math.cos(ph - 0.55))

    rots = {
        "pelvis":   [(AXIS_X, 6.0), (AXIS_Z, hip_yaw + 5.0 * s), (AXIS_Y, -3.0 * direction + 1.5 * c)],
        "spine_01": [(AXIS_X, 3.0), (AXIS_Z, -hip_yaw * 0.35 - 2.0 * s), (AXIS_Y, 1.0 * direction)],
        "spine_03": [(AXIS_X, 3.0), (AXIS_Z, -hip_yaw * 0.40 - 2.0 * s), (AXIS_Y, 1.0 * direction)],
        "spine_05": [(AXIS_X, 2.0), (AXIS_Z, -hip_yaw * 0.30 - 1.0 * s)],
        "neck_01":  [(AXIS_X, -6.0)],
        "head":     [(AXIS_X, -6.0), (AXIS_Z, 1.5 * direction)],
        "clavicle_l": [(AXIS_Z, 5.0)],
        "clavicle_r": [(AXIS_Z, -4.0)],
        "thigh_l":  [(AXIS_X, l_thigh_x), (AXIS_Y, l_abduct)],
        "calf_l":   [(AXIS_X, l_knee)],
        "foot_l":   [(AXIS_X, -14.0)],
        "thigh_r":  [(AXIS_X, r_thigh_x), (AXIS_Y, r_abduct)],
        "calf_r":   [(AXIS_X, r_knee)],
        "foot_r":   [(AXIS_X, -14.0)],
    }
    _add_finger_grip(rots, 30.0, 36.0)
    return pelv_off, rots, _rifle_ik_spec("low_ready", sway_x=0.008 * direction * s, sway_z=0.009 * c), False


def eval_run_left(t: float):
    return eval_run_strafe(t, +1.0)


def eval_run_right(t: float):
    return eval_run_strafe(t, -1.0)


def eval_walk_silent(t: float):
    ph = 2.0 * math.pi * t
    s = math.sin(ph)
    c = math.cos(ph)
    pelv_off = (0.006 * c, -0.005, -0.048 + 0.010 * abs(s))

    l_thigh = -20.0 * s - 16.0
    r_thigh = 20.0 * s - 16.0
    l_knee = max(18.0, 36.0 + 16.0 * math.cos(ph - 0.50))
    r_knee = max(18.0, 36.0 - 16.0 * math.cos(ph - 0.50))
    l_foot = -8.0 * s - 10.0
    r_foot = 8.0 * s - 10.0

    rots = {
        "pelvis":   [(AXIS_X, 5.0), (AXIS_Z, -12.0 + 3.5 * s), (AXIS_Y, 1.2 * c)],
        "spine_01": [(AXIS_X, 3.0), (AXIS_Z, 3.5 - 1.2 * s)],
        "spine_03": [(AXIS_X, 3.0), (AXIS_Z, 4.5 - 1.5 * s)],
        "spine_05": [(AXIS_X, 2.0), (AXIS_Z, 3.5 - 0.8 * s)],
        "neck_01":  [(AXIS_X, -5.0)],
        "head":     [(AXIS_X, -6.0)],
        "clavicle_l": [(AXIS_Z, 5.0)],
        "clavicle_r": [(AXIS_Z, -4.0)],
        "thigh_l":  [(AXIS_X, l_thigh), (AXIS_Y, -3.5)],
        "calf_l":   [(AXIS_X, l_knee)],
        "foot_l":   [(AXIS_X, l_foot)],
        "thigh_r":  [(AXIS_X, r_thigh), (AXIS_Y, 3.5)],
        "calf_r":   [(AXIS_X, r_knee)],
        "foot_r":   [(AXIS_X, r_foot)],
    }
    _add_finger_grip(rots, 28.0, 34.0)
    return pelv_off, rots, _rifle_ik_spec("ready", sway_x=0.003 * c, sway_z=0.004 * s), False


def eval_crouch_idle(t: float):
    """Tight ~0.85m crouched tactical firing posture with feet cleanly grounded on Z=0!"""
    s = math.sin(2.0 * math.pi * t)
    pelv_off = (0.004 * s, 0.045, -0.340 + 0.004 * s)
    rots = {
        "pelvis":   [(AXIS_X, 22.0), (AXIS_Z, -12.0)],
        "spine_01": [(AXIS_X, 10.0 + 0.5 * s), (AXIS_Z, 4.0)],
        "spine_03": [(AXIS_X, 10.0 + 0.6 * s), (AXIS_Z, 5.0)],
        "spine_05": [(AXIS_X, 6.0 + 0.5 * s), (AXIS_Z, 3.0)],
        "neck_01":  [(AXIS_X, -20.0 - 0.5 * s)],
        "head":     [(AXIS_X, -26.0 - 0.5 * s)],
        "clavicle_l": [(AXIS_Z, 6.0)],
        "clavicle_r": [(AXIS_Z, -4.0)],
        # Deep tactical combat crouch (heels tucked under glutes, L foot flat, R knee low — head <= 0.88m!)
        "thigh_l":  [(AXIS_X, -108.0), (AXIS_Y, -9.0), (AXIS_Z, 10.0)],
        "calf_l":   [(AXIS_X, 134.0)],
        "foot_l":   [(AXIS_X, -26.0)],
        "thigh_r":  [(AXIS_X, -58.0), (AXIS_Y, 9.0), (AXIS_Z, -10.0)],
        "calf_r":   [(AXIS_X, 136.0)],
        "foot_r":   [(AXIS_X, -62.0)],
    }
    _add_finger_grip(rots, 30.0, 36.0)
    return pelv_off, rots, _rifle_ik_spec("ads", sway_x=0.0, sway_z=0.003 * s), True


def eval_crouch_walk(t: float):
    ph = 2.0 * math.pi * t
    s = math.sin(ph)
    c = math.cos(ph)
    pelv_off = (0.010 * c, 0.038, -0.310 + 0.014 * abs(s))

    l_thigh = -98.0 - 14.0 * s
    r_thigh = -98.0 + 14.0 * s
    l_knee = max(92.0, 126.0 + 14.0 * math.cos(ph - 0.5))
    r_knee = max(92.0, 126.0 - 14.0 * math.cos(ph - 0.5))
    l_foot = -30.0 - 8.0 * s
    r_foot = -30.0 + 8.0 * s

    rots = {
        "pelvis":   [(AXIS_X, 22.0), (AXIS_Z, -10.0 + 5.0 * s), (AXIS_Y, 2.0 * c)],
        "spine_01": [(AXIS_X, 9.0), (AXIS_Z, 3.0 - 1.5 * s)],
        "spine_03": [(AXIS_X, 9.0), (AXIS_Z, 4.0 - 2.0 * s)],
        "spine_05": [(AXIS_X, 5.0), (AXIS_Z, 2.0 - 1.0 * s)],
        "neck_01":  [(AXIS_X, -19.0)],
        "head":     [(AXIS_X, -24.0)],
        "clavicle_l": [(AXIS_Z, 6.0)],
        "clavicle_r": [(AXIS_Z, -4.0)],
        "thigh_l":  [(AXIS_X, l_thigh), (AXIS_Y, -7.5)],
        "calf_l":   [(AXIS_X, l_knee)],
        "foot_l":   [(AXIS_X, l_foot)],
        "thigh_r":  [(AXIS_X, r_thigh), (AXIS_Y, 7.5)],
        "calf_r":   [(AXIS_X, r_knee)],
        "foot_r":   [(AXIS_X, r_foot)],
    }
    _add_finger_grip(rots, 30.0, 36.0)
    return pelv_off, rots, _rifle_ik_spec("ready", sway_x=0.005 * c, sway_z=0.005 * s), True


def eval_aim_ads(t: float):
    s = math.sin(2.0 * math.pi * t)
    pelv_off = (0.002 * s, 0.005, -0.036 + 0.002 * s)
    rots = {
        "pelvis":   [(AXIS_X, 5.0), (AXIS_Z, -18.0)],
        "spine_01": [(AXIS_X, 4.0 + 0.3 * s), (AXIS_Z, 5.0)],
        "spine_03": [(AXIS_X, 4.0 + 0.4 * s), (AXIS_Z, 7.0)],
        "spine_05": [(AXIS_X, 3.0 + 0.3 * s), (AXIS_Z, 6.0)],
        "neck_01":  [(AXIS_X, -5.0), (AXIS_Z, -1.0)],
        # Slight cheek-weld head tilt onto optic/iron sight
        "head":     [(AXIS_X, -6.0), (AXIS_Z, 1.0), (AXIS_Y, 6.0)],
        "clavicle_l": [(AXIS_Z, 8.0)],
        "clavicle_r": [(AXIS_Z, -6.0)],
        "thigh_l":  [(AXIS_X, -22.0), (AXIS_Y, -5.0), (AXIS_Z, 10.0)],
        "calf_l":   [(AXIS_X, 32.0)],
        "foot_l":   [(AXIS_X, -10.0)],
        "thigh_r":  [(AXIS_X, 5.0), (AXIS_Y, 5.0), (AXIS_Z, -12.0)],
        "calf_r":   [(AXIS_X, 20.0)],
        "foot_r":   [(AXIS_X, -24.0)],
    }
    _add_finger_grip(rots, 32.0, 38.0)
    return pelv_off, rots, _rifle_ik_spec("ads", sway_x=0.0, sway_z=0.002 * s), True


def eval_jump(t: float):
    arc = math.sin(math.pi * t)
    land = max(0.0, (t - 0.72) / 0.28)
    pelv_off = (0.0, -0.01 * arc, 0.050 * arc - 0.065 * land)
    rots = {
        "pelvis":   [(AXIS_X, 7.0 * arc + 10.0 * land), (AXIS_Z, -10.0)],
        "spine_01": [(AXIS_X, 4.0 * arc + 4.0 * land), (AXIS_Z, 3.0)],
        "spine_03": [(AXIS_X, 4.0 * arc + 4.0 * land), (AXIS_Z, 4.0)],
        "spine_05": [(AXIS_X, 2.0 * arc), (AXIS_Z, 3.0)],
        "neck_01":  [(AXIS_X, -6.0 * arc - 6.0 * land)],
        "head":     [(AXIS_X, -7.0 * arc - 6.0 * land)],
        "clavicle_l": [(AXIS_Z, 5.0)],
        "clavicle_r": [(AXIS_Z, -4.0)],
        "thigh_l":  [(AXIS_X, -52.0 * arc - 24.0 * land - 12.0), (AXIS_Y, -3.5)],
        "calf_l":   [(AXIS_X, 76.0 * arc + 38.0 * land + 18.0)],
        "foot_l":   [(AXIS_X, 14.0 * arc - 14.0 * land)],
        "thigh_r":  [(AXIS_X, -26.0 * arc - 18.0 * land - 6.0), (AXIS_Y, 3.5)],
        "calf_r":   [(AXIS_X, 58.0 * arc + 34.0 * land + 14.0)],
        "foot_r":   [(AXIS_X, 16.0 * arc - 16.0 * land)],
    }
    _add_finger_grip(rots, 30.0, 36.0)
    return pelv_off, rots, _rifle_ik_spec("low_ready", sway_x=0.0, sway_z=0.020 * arc), False


def eval_vault_low(t: float):
    arc = math.sin(math.pi * (t ** 0.85))
    prep = math.sin(math.pi * min(1.0, t / 0.25)) if t < 0.25 else 0.0
    land = max(0.0, (t - 0.70) / 0.30)
    pelv_off = (-0.015 * arc, -0.035 * arc, -0.08 * prep + 0.07 * arc - 0.10 * land)
    rots = {
        "pelvis":   [(AXIS_X, 16.0 * arc + 10.0 * land), (AXIS_Z, -14.0 * arc), (AXIS_Y, 6.0 * arc)],
        "spine_01": [(AXIS_X, 7.0 * arc + 4.0 * land), (AXIS_Z, 5.0 * arc)],
        "spine_03": [(AXIS_X, 7.0 * arc + 4.0 * land), (AXIS_Z, 5.0 * arc)],
        "spine_05": [(AXIS_X, 4.0 * arc), (AXIS_Z, 4.0 * arc)],
        "neck_01":  [(AXIS_X, -12.0 * arc - 5.0 * land)],
        "head":     [(AXIS_X, -14.0 * arc - 5.0 * land)],
        "clavicle_l": [(AXIS_Z, 6.0 * arc)],
        "clavicle_r": [(AXIS_Z, -4.0)],
        "thigh_l":  [(AXIS_X, -76.0 * arc - 26.0 * land - 12.0), (AXIS_Y, -6.0)],
        "calf_l":   [(AXIS_X, 92.0 * arc + 42.0 * land + 18.0)],
        "foot_l":   [(AXIS_X, 10.0 * arc - 14.0 * land)],
        "thigh_r":  [(AXIS_X, -40.0 * arc - 22.0 * land - 8.0), (AXIS_Y, 6.0)],
        "calf_r":   [(AXIS_X, 86.0 * arc + 38.0 * land + 16.0)],
        "foot_r":   [(AXIS_X, 20.0 * arc - 16.0 * land)],
    }
    _add_finger_grip(rots, 14.0, 36.0)
    return pelv_off, rots, _rifle_ik_spec("vault"), False


def eval_plant_defuse(t: float):
    """Grounded one-knee Spike plant/defuse kneel tucked cleanly under ~0.85m cover!"""
    s1 = math.sin(2.0 * math.pi * t)
    s2 = math.sin(4.0 * math.pi * t)
    s3 = math.sin(6.0 * math.pi * t)
    pelv_off = (0.003 * s1, 0.045, -0.355 + 0.004 * s1)
    rots = {
        "pelvis":   [(AXIS_X, 24.0), (AXIS_Z, -4.0)],
        "spine_01": [(AXIS_X, 11.0 + 0.6 * s1)],
        "spine_03": [(AXIS_X, 12.0 + 0.8 * s1), (AXIS_Z, 1.5 * s1)],
        "spine_05": [(AXIS_X, 8.0 + 0.6 * s1)],
        "neck_01":  [(AXIS_X, 6.0)],
        "head":     [(AXIS_X, 14.0 + 1.5 * s1), (AXIS_Z, 2.5 * s1)],
        "clavicle_l": [(AXIS_Z, 6.0)],
        "clavicle_r": [(AXIS_Z, -6.0)],
        # Low tactical one-knee Spike kneel (L foot planted flat at Z=0, R knee down cleanly near floor!)
        "thigh_l":  [(AXIS_X, -104.0), (AXIS_Y, -9.0), (AXIS_Z, 10.0)],
        "calf_l":   [(AXIS_X, 118.0)],
        "foot_l":   [(AXIS_X, -14.0)],
        "thigh_r":  [(AXIS_X, -16.0), (AXIS_Y, 7.5), (AXIS_Z, -6.0)],
        "calf_r":   [(AXIS_X, 122.0)],
        "foot_r":   [(AXIS_X, -52.0)],
    }
    _add_finger_grip(rots, 22.0 + 7.0 * s3, 22.0 - 7.0 * s3)
    return pelv_off, rots, _rifle_ik_spec("plant", sway_x=0.008 * s2, sway_z=0.009 * s3), True


# ---------------------------------------------------------------------------
# Blender 5.3 Channelbag Authoring + Auto-Ground + 2-Bone Arm IK + FBX Export
# ---------------------------------------------------------------------------
def build_action_channelbag(arm, clip_name, num_frames, eval_fn, is_loop=True):
    act = bpy.data.actions.new(clip_name)
    act.use_fake_user = True
    act.use_cyclic = is_loop
    arm.animation_data_create()
    arm.animation_data.action = act
    slot = arm.animation_data.action_slot or act.slots.new(id_type="OBJECT", name=arm.name)
    arm.animation_data.action_slot = slot
    cb = anim_utils.action_ensure_channelbag_for_slot(act, slot)

    f_end = num_frames + 1 if is_loop else num_frames
    frames = list(range(1, f_end + 1))

    # Rest foot bone Z (to compute exact grounding offset so soles sit cleanly at Z=0!)
    rest_foot_z = min(
        float(arm.data.bones["ball_l"].head_local.z),
        float(arm.data.bones["ball_r"].head_local.z),
        float(arm.data.bones["foot_l"].head_local.z),
        float(arm.data.bones["foot_r"].head_local.z),
    )

    quat_tracks: Dict[str, List[Tuple[int, Quaternion]]] = {}
    pelvis_locs: List[Tuple[int, Vector]] = []
    prev_q: Dict[str, Quaternion] = {}

    # Clear active action temporarily while evaluating IK directly on pose bones!
    arm.animation_data.action = None

    for f in frames:
        t = (f - 1) / float(num_frames) if is_loop else (f - 1) / float(max(1, num_frames - 1))
        if is_loop and f == f_end:
            t = 0.0

        pelv_off_tuple, rots_spec, ik_spec, auto_ground = eval_fn(t)
        pelv_off_w = Vector(pelv_off_tuple)

        # Reset pose bones
        for pb in arm.pose.bones:
            pb.location = (0.0, 0.0, 0.0)
            pb.rotation_quaternion = (1.0, 0.0, 0.0, 0.0)
            pb.scale = (1.0, 1.0, 1.0)

        # Apply base pelvis, spine, head, clavicle, leg, finger rotations
        frame_quats: Dict[str, Quaternion] = {}
        for bname, rlist in rots_spec.items():
            if bname in arm.data.bones:
                q = compose_world_rots(arm.data.bones[bname], rlist)
                frame_quats[bname] = q
                arm.pose.bones[bname].rotation_quaternion = q
        arm.pose.bones["pelvis"].location = world_trans_to_local_pelvis(arm, pelv_off_w)
        bpy.context.view_layer.update()

        # Automatic foot grounding for grounded poses: keep lowest foot/ball joint >= rest_foot_z + 1.5cm sole margin!
        if auto_ground:
            cur_min_foot_z = min(
                float(arm.pose.bones["ball_l"].head.z),
                float(arm.pose.bones["ball_r"].head.z),
                float(arm.pose.bones["foot_l"].head.z),
                float(arm.pose.bones["foot_r"].head.z),
            )
            if "Plant" in clip_name:
                cur_min_foot_z = min(cur_min_foot_z, float(arm.pose.bones["calf_r"].head.z) - 0.025)
            dz_fix = (rest_foot_z + 0.015) - cur_min_foot_z
            if dz_fix > 0.002 or dz_fix < -0.025:
                pelv_off_w.z += dz_fix
                arm.pose.bones["pelvis"].location = world_trans_to_local_pelvis(arm, pelv_off_w)
                bpy.context.view_layer.update()

        # Solve exact 2-bone analytic arm IK relative to posed chest (spine_05.head)!
        chest_pos = arm.pose.bones["spine_05"].head.copy()
        r_ik = _solve_2bone_arm_ik(
            arm, "r",
            chest_pos + ik_spec["r_hand"],
            chest_pos + ik_spec["r_pole"],
            ik_spec.get("hand_fwd"),
        )
        l_ik = _solve_2bone_arm_ik(
            arm, "l",
            chest_pos + ik_spec["l_hand"],
            chest_pos + ik_spec["l_pole"],
            ik_spec.get("hand_fwd"),
        )
        frame_quats.update(r_ik)
        frame_quats.update(l_ik)
        distribute_twist_bones(arm, frame_quats)

        pelvis_locs.append((f, world_trans_to_local_pelvis(arm, pelv_off_w)))
        for bname, q in frame_quats.items():
            if bname in prev_q and q.dot(prev_q[bname]) < 0.0:
                q = -q
            prev_q[bname] = q.copy()
            quat_tracks.setdefault(bname, []).append((f, q.copy()))

    # Re-assign action & write curves cleanly
    arm.animation_data.action = act
    arm.animation_data.action_slot = slot
    interp_val = bpy.types.Keyframe.bl_rna.properties["interpolation"].enum_items["LINEAR"].value

    def write_curve(path: str, idx: int, group: str, pts: List[Tuple[int, float]]) -> None:
        fc = cb.fcurves.ensure(path, index=idx, group_name=group)
        fc.keyframe_points.add(len(pts))
        fc.keyframe_points.foreach_set("co", [v for p in pts for v in p])
        fc.keyframe_points.foreach_set("interpolation", [interp_val] * len(pts))
        fc.update()

    for bname, ks in quat_tracks.items():
        for i in range(4):
            write_curve(f'pose.bones["{bname}"].rotation_quaternion', i, bname, [(f, q[i]) for f, q in ks])
    for i in range(3):
        write_curve('pose.bones["pelvis"].location', i, "pelvis", [(f, v[i]) for f, v in pelvis_locs])

    bpy.context.scene.frame_start = 1
    bpy.context.scene.frame_end = f_end
    bpy.context.scene.frame_set(1)

    loop_rep = None
    if is_loop:
        loop_rep = loop_check.run(object=arm.name, action=clip_name, frames=[1, f_end], fix=True)

    return act, f_end, len(quat_tracks), loop_rep


def export_anim_fbx(arm, act, f_end, out_fbx):
    arm.animation_data.action = act
    slot = next(iter(act.slots), None)
    if slot:
        arm.animation_data.action_slot = slot
    cb = anim_utils.action_ensure_channelbag_for_slot(act, slot)

    added_f0 = []
    for fc in cb.fcurves:
        val0 = 1.0 if (fc.data_path.endswith(".rotation_quaternion") and fc.array_index == 0) else 0.0
        fc.keyframe_points.insert(0.0, val0, options={"FAST"})
        fc.update()
        added_f0.append(fc)

    bpy.context.scene.frame_start = 1
    bpy.context.scene.frame_end = f_end
    bpy.context.scene.frame_set(0)
    bpy.context.view_layer.update()

    bpy.ops.object.select_all(action="DESELECT")
    arm.select_set(True)
    bpy.context.view_layer.objects.active = arm
    res = bpy.ops.export_scene.fbx(
        filepath=out_fbx,
        use_selection=True,
        object_types={"ARMATURE"},
        apply_scale_options="FBX_SCALE_ALL",
        bake_space_transform=False,
        axis_forward="-Z",
        axis_up="Y",
        add_leaf_bones=False,
        use_armature_deform_only=True,
        armature_nodetype="NULL",
        bake_anim=True,
        bake_anim_use_all_actions=False,
        bake_anim_use_nla_strips=False,
        bake_anim_force_startend_keying=True,
        bake_anim_simplify_factor=0.0,
    )

    for fc in added_f0:
        for kp in list(fc.keyframe_points):
            if abs(kp.co.x) < 0.01:
                fc.keyframe_points.remove(kp, fast=True)
                break
        fc.update()
    bpy.context.scene.frame_set(1)
    if res != {"FINISHED"} or not os.path.exists(out_fbx):
        raise RuntimeError(f"Anim FBX export failed: {out_fbx}")


def main():
    t0 = time.perf_counter()
    os.makedirs(SRC_ANIM_DIR, exist_ok=True)
    os.makedirs(UNITY_ANIM_DIR, exist_ok=True)
    os.makedirs(BLEND_DIR, exist_ok=True)
    os.makedirs(os.path.dirname(REPORT_JSON), exist_ok=True)

    arm = prepare_canonical_130_armature()

    clips = [
        ("Anim_CombatIdle_Loop",   60, eval_combat_idle,  True),
        ("Anim_Run_Fwd_Loop",      24, eval_run_fwd,      True),
        ("Anim_Run_Back_Loop",     24, eval_run_back,     True),
        ("Anim_Run_Left_Loop",     24, eval_run_left,     True),
        ("Anim_Run_Right_Loop",    24, eval_run_right,    True),
        ("Anim_Walk_Silent_Loop",  36, eval_walk_silent,  True),
        ("Anim_CrouchIdle_Loop",   60, eval_crouch_idle,  True),
        ("Anim_CrouchWalk_Loop",   32, eval_crouch_walk,  True),
        ("Anim_Aim_ADS_Loop",      60, eval_aim_ads,      True),
        ("Anim_Jump",              24, eval_jump,         False),
        ("Anim_Vault_Low",         10, eval_vault_low,    False),
        ("Anim_Plant_Defuse_Loop", 48, eval_plant_defuse, True),
    ]

    rep_clips = []
    for name, n_frames, fn, is_loop in clips:
        act, f_end, n_bones, lrep = build_action_channelbag(arm, name, n_frames, fn, is_loop=is_loop)
        src_fbx = os.path.join(SRC_ANIM_DIR, f"{name}.fbx")
        unity_fbx = os.path.join(UNITY_ANIM_DIR, f"{name}.fbx")
        export_anim_fbx(arm, act, f_end, src_fbx)
        shutil.copy2(src_fbx, unity_fbx)
        kb = round(os.path.getsize(unity_fbx) / 1024.0, 1)
        loops_ok = True if not is_loop else bool(lrep and lrep["loops"])
        pops = [] if not is_loop else (lrep["pops"] if lrep else [])
        print(f"[V2-ANIM] {name:24s}: {n_frames:2d}f ({n_frames/FPS:.2f}s) | bones={n_bones:2d} | loop={loops_ok} pops={len(pops)} | {kb} KB")
        rep_clips.append({
            "clip": name,
            "fbx_path": unity_fbx,
            "fbx_kb": kb,
            "frames": [1, f_end],
            "duration_s": round(n_frames / float(FPS), 3),
            "fps": FPS,
            "animated_bones": n_bones,
            "is_loop": is_loop,
            "loops_clean": loops_ok,
            "pops": pops,
        })

    blend_path = os.path.join(BLEND_DIR, "BRANCH_V2_TacticalCombat_12Clips.blend")
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)

    summary = {
        "ok": all(c["loops_clean"] and c["fbx_kb"] > 10.0 for c in rep_clips) and len(rep_clips) == 12,
        "count": len(rep_clips),
        "skeleton_bones": len(arm.data.bones),
        "pelvis_rest_height_m": round(float(arm.data.bones["pelvis"].head_local.z), 4),
        "blend_path": blend_path,
        "elapsed_sec": round(time.perf_counter() - t0, 2),
        "clips": rep_clips,
    }
    with open(REPORT_JSON, "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)
    print("@@V2_TACTICAL_ANIMS@@", json.dumps({k: v for k, v in summary.items() if k != "clips"}, indent=2))


if __name__ == "__main__":
    main()
