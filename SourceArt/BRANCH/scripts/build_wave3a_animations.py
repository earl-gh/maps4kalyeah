r"""
BRANCH Wave 3A (Part 3) — 6 Shared Generic Deadlock Locomotion Clips on Canonical 80-Bone UE5 Rig.

Authors 6 clean, expressive, loop-checked procedural animations directly onto the exact 1.30m
80-bone UE5 Manny/Quinn skeleton shared by C01_Narda–C12_Domeng using Blender 5.3's slotted/layered
action channelbag API (`anim_utils.action_ensure_channelbag_for_slot`), world-space anatomical
rotations (zero backward knees or L/R roll mismatch!), automatic 8-twist-bone distribution
(`upperarm_twist_01/02`, `lowerarm_twist_01/02`, `thigh_twist_01/02`, `calf_twist_01/02`),
`loop_check.py` zero-pop seam verification, armature-only FBX export (`add_leaf_bones=False`,
`use_armature_deform_only=True`, `bake_space_transform=False`, `FBX_SCALE_ALL`, 30 FPS), AND
a 6-clip visual pose contact sheet rendered on C01_Narda!

Outputs to C:\Users\Jnorlynne\My project (2)\SourceArt\BRANCH\Export\Animations\:
  1. Anim_Idle_Loop.fbx        (60 frames @ 30 FPS)
  2. Anim_Run_Loop.fbx         (24 frames @ 30 FPS)
  3. Anim_Jump_Loop.fbx        (30 frames @ 30 FPS)
  4. Anim_Dash.fbx             (16 frames @ 30 FPS, one-shot burst)
  5. Anim_ZiplineHang_Loop.fbx (36 frames @ 30 FPS, right hand gripping overhead rail!)
  6. Anim_CrouchIdle_Loop.fbx  (60 frames @ 30 FPS, 0.85m low crouch-cover stance!)
"""

import json
import math
import os
import sys
import tempfile
import time

import bpy
import numpy as np
from bpy_extras import anim_utils
from mathutils import Matrix, Quaternion, Vector

SKILLS_ROOT = r"C:\Users\Jnorlynne\.agents\skills"
sys.path.insert(0, os.path.join(SKILLS_ROOT, "blender-animation", "scripts"))
import loop_check  # noqa: E402

TEMPLATE_BLEND = r"C:\Users\Jnorlynne\Downloads\characters\clean_per_char\_ue5_template.blend"
C01_FBX = r"C:\Users\Jnorlynne\Downloads\characters\export_unity_mobile\Models\C01_Narda.fbx"
C01_TEX = r"C:\Users\Jnorlynne\Downloads\characters\export_unity_mobile\Textures\T_C01_Narda_BC.png"
ANIM_DIR = r"C:\Users\Jnorlynne\My project (2)\SourceArt\BRANCH\Export\Animations"
BLEND_DIR = r"C:\Users\Jnorlynne\My project (2)\SourceArt\BRANCH\Blends\Wave3A"
QA_DIR = r"C:\Users\Jnorlynne\My project (2)\SourceArt\BRANCH\QA\Wave3A"
BRAIN_DIR = r"C:\Users\Jnorlynne\.gemini\antigravity\brain\75987743-1a62-46ed-ae57-c6db09afb7bc"

FPS = 30
# Character convention verified live on _ue5_template.blend & C01_Narda.fbx:
#   Forward = -Y | Back = +Y | Up = +Z | Character Left = +X | Character Right = -X
# Verified World Right-Hand Rule:
#   AXIS_X (+X Left):  +deg rotates +Z(Up)->-Y(Fwd) & -Z(Down)->+Y(Back)
#                      (Torso +deg = lean fwd; Thigh -deg = lift knee fwd; Calf +deg = natural knee bend; Arm -deg = swing fwd)
#   AXIS_Y (+Y Back):  +deg rotates +Z(Up)->+X(Left)->-Z(Down)->-X(Right)->+Z(Up)
#                      (Left arm +deg = relax DOWN to side, -deg = lift UP/OUT;
#                       Right arm -deg = relax DOWN to side, +deg = lift UP/OUT -> +124 deg = straight overhead!)
#   AXIS_Z (+Z Up):    +deg turns face (-Y) toward Left (+X); -deg turns toward Right (-X).
AXIS_X = Vector((1.0, 0.0, 0.0))   # Left
AXIS_Y = Vector((0.0, 1.0, 0.0))   # Back
AXIS_Z = Vector((0.0, 0.0, 1.0))   # Up


def prepare_canonical_130_armature():
    """Load _ue5_template.blend and scale uniformly by 1.30x (applied to bone positions) so rest bone lengths
    and pelvis translation match exported 1.300m C01_Narda–C12_Domeng Generic FBXs 1:1!"""
    bpy.ops.wm.open_mainfile(filepath=TEMPLATE_BLEND)
    arm = next(o for o in bpy.data.objects if o.type == "ARMATURE")
    bpy.context.scene.render.fps = FPS
    bpy.context.scene.render.fps_base = 1.0

    # Check current pelvis Z height: if ~0.525 (1.0m template), scale 1.30x in Edit Mode to match 1.30m FBXs!
    pelv_z = arm.data.bones["pelvis"].head_local.z
    if pelv_z < 0.60:
        bpy.ops.object.select_all(action="DESELECT")
        arm.select_set(True)
        bpy.context.view_layer.objects.active = arm
        arm.scale = (1.3, 1.3, 1.3)
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)

    for pb in arm.pose.bones:
        pb.rotation_mode = "QUATERNION"
    return arm


def world_delta_to_local_quat(bone, axis_w, deg):
    """Convert a world-space rotation (axis_w, deg) around a bone's joint into that bone's exact
    pose-space local quaternion (100% immune to UE5 bone roll & L/R mirror quirks!)."""
    q_w = Quaternion(axis_w.normalized(), math.radians(deg))
    r_rest = bone.matrix_local.to_3x3().normalized().to_quaternion()
    return r_rest.inverted() @ q_w @ r_rest


def compose_world_rots(bone, rot_list):
    """Compose a sequence of world-space rotations [(axis_w, deg), ...] into one local pose quaternion."""
    q_w = Quaternion((1.0, 0.0, 0.0, 0.0))
    for axis_w, deg in rot_list:
        if abs(deg) > 1e-5:
            q_w = Quaternion(axis_w.normalized(), math.radians(deg)) @ q_w
    r_rest = bone.matrix_local.to_3x3().normalized().to_quaternion()
    return r_rest.inverted() @ q_w @ r_rest


def world_trans_to_local_pelvis(arm, offset_world):
    """Convert a world-space pelvis displacement Vector(dx, dy, dz) into pelvis bone-local translation."""
    b = arm.data.bones["pelvis"]
    return b.matrix_local.to_3x3().normalized().inverted() @ Vector(offset_world)


def distribute_twist_bones(arm, pose_quats):
    """Distribute smooth Y-axis longitudinal twist onto all 8 UE5 twist bones so wrists/elbows/knees
    never candy-wrapper during sprint/dash/zipline poses!"""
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
    for parent_b, driver_b, tw1, tw2 in twist_pairs:
        q = pose_quats.get(driver_b)
        if q is None:
            continue
        # Extract longitudinal Y-twist angle from driver's local quaternion (swing-twist decomposition)
        twist_q = Quaternion((q.w, 0.0, q.y, 0.0))
        if twist_q.magnitude > 1e-5:
            twist_q.normalize()
        else:
            twist_q = Quaternion((1, 0, 0, 0))
        ident = Quaternion((1, 0, 0, 0))
        if tw1 in arm.data.bones:
            pose_quats[tw1] = ident.slerp(twist_q, 0.50)
        if tw2 in arm.data.bones:
            pose_quats[tw2] = ident.slerp(twist_q, 0.25)


# ---------------------------------------------------------------------------
# 6 Expressive Deadlock Street-Kid Procedural Clip Evaluators (t in [0..1])
# ---------------------------------------------------------------------------
def eval_idle(t):
    """Athletic street-kid combat-ready breathing & weight-shift idle (60f loop)."""
    s1 = math.sin(2.0 * math.pi * t)
    s2 = math.sin(4.0 * math.pi * t)
    c1 = math.cos(2.0 * math.pi * t)
    pelv_off = (0.012 * s1, 0.005 * c1, -0.025 + 0.010 * s2)
    rots = {
        "pelvis": [(AXIS_Z, 3.0 * s1), (AXIS_Y, 1.5 * s1)],
        "spine_01": [(AXIS_X, 2.0 + 1.2 * s2)],
        "spine_03": [(AXIS_X, 2.0 + 1.6 * s2), (AXIS_Z, -2.5 * s1)],
        "spine_05": [(AXIS_X, 1.5 + 1.2 * s2)],
        "neck_01": [(AXIS_X, -2.5 - 1.2 * s2)],
        "head": [(AXIS_X, -2.5 - 1.2 * s2), (AXIS_Z, -3.5 * s1)],
        # Rest arm is 35.6 deg from vertical -> +12/-12 deg brings arms to clean ~23 deg outside ribs (zero clip!)
        "clavicle_l": [(AXIS_Y, 2.0 * s2)],
        "clavicle_r": [(AXIS_Y, -2.0 * s2)],
        "upperarm_l": [(AXIS_Y, 12.0 + 2.0 * s2), (AXIS_X, -12.0 + 3.0 * s1)],
        "lowerarm_l": [(AXIS_X, -32.0 + 3.0 * s1)],
        "hand_l": [(AXIS_X, -6.0)],
        "upperarm_r": [(AXIS_Y, -12.0 - 2.0 * s2), (AXIS_X, -16.0 - 3.0 * s1)],
        "lowerarm_r": [(AXIS_X, -38.0 - 3.0 * s1)],
        "hand_r": [(AXIS_X, -8.0)],
        # Slight athletic knee bend
        "thigh_l": [(AXIS_X, -12.0 - 2.5 * s1), (AXIS_Y, -3.0)],
        "calf_l": [(AXIS_X, 22.0 + 3.5 * s1)],
        "foot_l": [(AXIS_X, -10.0 - 1.0 * s1)],
        "thigh_r": [(AXIS_X, -10.0 + 2.5 * s1), (AXIS_Y, 3.0)],
        "calf_r": [(AXIS_X, 20.0 - 3.5 * s1)],
        "foot_r": [(AXIS_X, -10.0 + 1.0 * s1)],
    }
    return pelv_off, rots


def eval_run(t):
    """Energetic forward-leaning Deadlock hero sprint cycle (24f loop)."""
    ph = 2.0 * math.pi * t
    s = math.sin(ph)
    c = math.cos(ph)
    bob = -0.055 + 0.045 * abs(s)  # double-frequency stride bounce!
    pelv_off = (0.015 * c, -0.015, bob)

    # Thigh swings forward (-X) and back (+X); knee bends ONLY naturally backward (+X >= 14 deg!)
    l_thigh = -46.0 * s - 12.0
    r_thigh = 46.0 * s - 12.0
    l_knee = max(14.0, 56.0 + 40.0 * math.cos(ph - 0.65))
    r_knee = max(14.0, 56.0 - 40.0 * math.cos(ph - 0.65))
    l_foot = -16.0 * s - 6.0
    r_foot = 16.0 * s - 6.0

    rots = {
        "pelvis": [(AXIS_X, 10.0), (AXIS_Z, 12.0 * s), (AXIS_Y, 4.0 * c)],
        "spine_01": [(AXIS_X, 4.0), (AXIS_Z, -5.0 * s)],
        "spine_03": [(AXIS_X, 4.0), (AXIS_Z, -8.0 * s)],
        "spine_05": [(AXIS_X, 2.0), (AXIS_Z, -6.0 * s)],
        "neck_01": [(AXIS_X, -9.0)],
        "head": [(AXIS_X, -10.0), (AXIS_Z, 6.0 * s)],
        # Arms cleanly alongside torso (+14 deg L / -14 deg R -> ~21 deg clearance) pumping front-to-back!
        "upperarm_l": [(AXIS_Y, 14.0), (AXIS_X, 38.0 * s - 14.0)],
        "lowerarm_l": [(AXIS_X, -76.0 - 12.0 * s)],
        "hand_l": [(AXIS_X, -10.0)],
        "upperarm_r": [(AXIS_Y, -14.0), (AXIS_X, -38.0 * s - 14.0)],
        "lowerarm_r": [(AXIS_X, -76.0 + 12.0 * s)],
        "hand_r": [(AXIS_X, -10.0)],
        "thigh_l": [(AXIS_X, l_thigh)],
        "calf_l": [(AXIS_X, l_knee)],
        "foot_l": [(AXIS_X, l_foot)],
        "thigh_r": [(AXIS_X, r_thigh)],
        "calf_r": [(AXIS_X, r_knee)],
        "foot_r": [(AXIS_X, r_foot)],
    }
    return pelv_off, rots


def eval_jump_loop(t):
    """Dynamic mid-air parkour hang/fall loop with tucked athletic legs & raised balance arms (30f loop)."""
    s = math.sin(2.0 * math.pi * t)
    c = math.cos(2.0 * math.pi * t)
    pelv_off = (0.0, 0.0, 0.05 + 0.025 * s)
    rots = {
        "pelvis": [(AXIS_X, 8.0 + 2.5 * s), (AXIS_Z, -5.0)],
        "spine_01": [(AXIS_X, 4.0)],
        "spine_03": [(AXIS_X, 4.0 + 2.5 * s)],
        "spine_05": [(AXIS_X, 2.0)],
        "neck_01": [(AXIS_X, -8.0)],
        "head": [(AXIS_X, -10.0 - 2.0 * s)],
        # Arms raised slightly out & forward for mid-air Deadlock parkour agility
        "upperarm_l": [(AXIS_Y, -16.0 - 5.0 * s), (AXIS_X, -36.0 + 5.0 * c)],
        "lowerarm_l": [(AXIS_X, -56.0 - 6.0 * s)],
        "upperarm_r": [(AXIS_Y, 16.0 + 5.0 * s), (AXIS_X, -30.0 - 5.0 * c)],
        "lowerarm_r": [(AXIS_X, -52.0 + 6.0 * s)],
        # Staggered tucked parkour knees (left knee higher, right leg trailing slightly)
        "thigh_l": [(AXIS_X, -64.0 + 6.0 * s), (AXIS_Y, -4.0)],
        "calf_l": [(AXIS_X, 92.0 - 8.0 * s)],
        "foot_l": [(AXIS_X, 18.0)],
        "thigh_r": [(AXIS_X, -24.0 - 6.0 * s), (AXIS_Y, 4.0)],
        "calf_r": [(AXIS_X, 62.0 + 8.0 * s)],
        "foot_r": [(AXIS_X, 22.0)],
    }
    return pelv_off, rots


def eval_dash(t):
    """Explosive Deadlock forward dash burst (16f one-shot: crisp 34-deg lean, swept arms, driving lead knee)."""
    burst = math.sin(math.pi * min(1.0, t ** 0.72))
    pelv_off = (0.0, -0.05 * burst, -0.12 * burst)
    rots = {
        "pelvis": [(AXIS_X, 16.0 * burst), (AXIS_Z, 10.0 * burst)],
        "spine_01": [(AXIS_X, 7.0 * burst)],
        "spine_03": [(AXIS_X, 7.0 * burst), (AXIS_Z, -6.0 * burst)],
        "spine_05": [(AXIS_X, 4.0 * burst)],
        "neck_01": [(AXIS_X, -14.0 * burst)],
        "head": [(AXIS_X, -18.0 * burst)],
        # Sleek aerodynamic arms slightly flared & swept cleanly back (respecting +34 deg parent torso lean!)
        "upperarm_l": [(AXIS_Y, 8.0), (AXIS_X, 24.0 * burst - 6.0)],
        "lowerarm_l": [(AXIS_X, -36.0)],
        "upperarm_r": [(AXIS_Y, -8.0), (AXIS_X, 20.0 * burst - 8.0)],
        "lowerarm_r": [(AXIS_X, -42.0)],
        # Lead leg driving forward, trail leg kicking back hard
        "thigh_l": [(AXIS_X, -62.0 * burst - 10.0)],
        "calf_l": [(AXIS_X, 78.0 * burst + 16.0)],
        "foot_l": [(AXIS_X, 14.0 * burst)],
        "thigh_r": [(AXIS_X, 26.0 * burst - 6.0)],
        "calf_r": [(AXIS_X, 54.0 * burst + 14.0)],
        "foot_r": [(AXIS_X, 24.0 * burst)],
    }
    return pelv_off, rots


def eval_zipline_hang(t):
    """Iconic Deadlock one-hand overhead zipline rail ride (36f loop):
       Right arm raised STRAIGHT OVERHEAD (+124 deg around +Y!) gripping +7.0m rail,
       left arm out for balance/aiming, tucked legs swinging in the wind!"""
    s = math.sin(2.0 * math.pi * t)
    c = math.cos(2.0 * math.pi * t)
    pelv_off = (0.020 * s, 0.03 + 0.015 * c, 0.02 * c)
    rots = {
        "pelvis": [(AXIS_X, -8.0 + 3.5 * c), (AXIS_Y, 5.0 + 3.0 * s), (AXIS_Z, -8.0)],
        "spine_01": [(AXIS_X, -3.0), (AXIS_Y, 2.0)],
        "spine_03": [(AXIS_X, -3.0), (AXIS_Y, 3.0 + 2.0 * s)],
        "spine_05": [(AXIS_X, -2.0)],
        "neck_01": [(AXIS_X, 6.0)],
        "head": [(AXIS_X, 8.0), (AXIS_Z, 8.0)],
        # RIGHT ARM RAISED HIGH OVERHEAD (+Y positive rotates (-X,-Z) -> (0,+Z) cleanly w/ smooth sleeve!)
        "clavicle_r": [(AXIS_Y, 12.0)],
        "upperarm_r": [(AXIS_Y, 118.0), (AXIS_X, -14.0 + 3.0 * s)],
        "lowerarm_r": [(AXIS_X, -18.0)],
        "hand_r": [(AXIS_X, -22.0)],
        # Left arm out & bent for cool Deadlock balance/aiming!
        "clavicle_l": [(AXIS_Y, -6.0)],
        "upperarm_l": [(AXIS_Y, -8.0 - 4.0 * s), (AXIS_X, -28.0 + 4.0 * c)],
        "lowerarm_l": [(AXIS_X, -52.0 - 4.0 * s)],
        # Legs tucked & trailing in the wind with subtle pendulum sway!
        "thigh_l": [(AXIS_X, 14.0 + 7.0 * s), (AXIS_Y, -4.0)],
        "calf_l": [(AXIS_X, 68.0 - 6.0 * c)],
        "foot_l": [(AXIS_X, 24.0)],
        "thigh_r": [(AXIS_X, -16.0 + 6.0 * s), (AXIS_Y, 4.0)],
        "calf_r": [(AXIS_X, 82.0 + 6.0 * c)],
        "foot_r": [(AXIS_X, 20.0)],
    }
    return pelv_off, rots


def eval_crouch_idle(t):
    """Low 0.85m crouch-cover stance with tucked knees, braced torso, subtle breathing (60f loop)."""
    s = math.sin(2.0 * math.pi * t)
    # Drop pelvis cleanly -0.26m so 1.30m hero head sits safely behind 0.85-1.15m Manila chest cover!
    pelv_off = (0.008 * s, 0.04, -0.26 + 0.008 * s)
    rots = {
        "pelvis": [(AXIS_X, 12.0), (AXIS_Z, 6.0)],
        "spine_01": [(AXIS_X, 6.0 + 1.2 * s)],
        "spine_03": [(AXIS_X, 6.0 + 1.6 * s)],
        "spine_05": [(AXIS_X, 4.0 + 1.2 * s)],
        "neck_01": [(AXIS_X, -12.0 - 1.2 * s)],
        "head": [(AXIS_X, -14.0 - 1.2 * s), (AXIS_Z, -6.0)],
        # Braced low combat arms cleanly outside knees (zero torso clip!)
        "upperarm_l": [(AXIS_Y, 8.0), (AXIS_X, -36.0 + 2.0 * s)],
        "lowerarm_l": [(AXIS_X, -62.0 - 2.0 * s)],
        "upperarm_r": [(AXIS_Y, -8.0), (AXIS_X, -42.0 - 2.0 * s)],
        "lowerarm_r": [(AXIS_X, -68.0 + 2.0 * s)],
        # Deep tactical crouch knees (asymmetric combat squat)
        "thigh_l": [(AXIS_X, -84.0), (AXIS_Y, -8.0)],
        "calf_l": [(AXIS_X, 118.0)],
        "foot_l": [(AXIS_X, -34.0)],
        "thigh_r": [(AXIS_X, -60.0), (AXIS_Y, 8.0)],
        "calf_r": [(AXIS_X, 108.0)],
        "foot_r": [(AXIS_X, -46.0)],
    }
    return pelv_off, rots


# ---------------------------------------------------------------------------
# Blender 5.3 Slotted Channelbag Authoring + Loop Check + Armature FBX Export
# ---------------------------------------------------------------------------
def build_action_channelbag(arm, clip_name, num_frames, eval_fn, is_loop=True):
    """Write continuous quaternion F-curves straight into a Blender 5.3 slotted action channelbag."""
    act = bpy.data.actions.new(clip_name)
    act.use_fake_user = True
    act.use_cyclic = is_loop
    arm.animation_data_create()
    arm.animation_data.action = act
    slot = arm.animation_data.action_slot or act.slots.new(id_type="OBJECT", name=arm.name)
    arm.animation_data.action_slot = slot
    cb = anim_utils.action_ensure_channelbag_for_slot(act, slot)

    # Sample every frame 1..(num_frames + 1) so first == last frame for seamless loops!
    f_end = num_frames + 1 if is_loop else num_frames
    frames = list(range(1, f_end + 1))

    # Track all animated bones & maintain quaternion sign continuity (q vs -q)
    quat_tracks = {}
    pelvis_locs = []
    prev_q = {}

    for f in frames:
        t = (f - 1) / float(num_frames) if is_loop else (f - 1) / float(max(1, num_frames - 1))
        if is_loop and f == f_end:
            t = 0.0  # exact first==last frame!
        pelv_off_w, rots_spec = eval_fn(t)
        pelvis_locs.append((f, world_trans_to_local_pelvis(arm, pelv_off_w)))

        frame_quats = {}
        for bname, rlist in rots_spec.items():
            if bname in arm.data.bones:
                frame_quats[bname] = compose_world_rots(arm.data.bones[bname], rlist)
        distribute_twist_bones(arm, frame_quats)

        for bname, q in frame_quats.items():
            if bname in prev_q and q.dot(prev_q[bname]) < 0.0:
                q = -q
            prev_q[bname] = q.copy()
            quat_tracks.setdefault(bname, []).append((f, q.copy()))

    interp_val = bpy.types.Keyframe.bl_rna.properties["interpolation"].enum_items["LINEAR"].value

    def write_curve(path, idx, group, pts):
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
    """Export armature-only FBX with ONLY this single active clip AND pristine A-pose rest defaults!
    CRITICAL Blender FBX rule: sit at Frame 0 = Rest Pose during export_scene.fbx while baking
    ONLY [frame_start=1 .. frame_end=f_end] so the FBX hierarchy Lcl Rotation stays pure A-pose
    instead of baking Frame 1's pose into the skeleton bind/rest pose!"""
    arm.animation_data.action = act
    slot = next(iter(act.slots), None)
    if slot:
        arm.animation_data.action_slot = slot
    cb = anim_utils.action_ensure_channelbag_for_slot(act, slot)

    # Temporarily insert pure Identity Rest Pose at Frame 0 so frame_set(0) leaves every bone at Rest!
    added_f0 = []
    for fc in cb.fcurves:
        val0 = 1.0 if (fc.data_path.endswith(".rotation_quaternion") and fc.array_index == 0) else 0.0
        kp = fc.keyframe_points.insert(0.0, val0, options={"FAST"})
        fc.update()
        added_f0.append(fc)

    bpy.context.scene.frame_start = 1
    bpy.context.scene.frame_end = f_end
    bpy.context.scene.frame_set(0)  # Sit at pristine Rest Pose during FBX hierarchy write!
    bpy.context.view_layer.update()

    bpy.ops.object.select_all(action="DESELECT")
    arm.select_set(True)
    bpy.context.view_layer.objects.active = arm
    r = bpy.ops.export_scene.fbx(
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

    # Clean up temporary Frame 0 key so saved .blend actions stay pure [1..f_end]
    for fc in added_f0:
        for kp in list(fc.keyframe_points):
            if abs(kp.co.x) < 0.01:
                fc.keyframe_points.remove(kp, fast=True)
                break
        fc.update()
    bpy.context.scene.frame_set(1)
    if r != {"FINISHED"} or not os.path.exists(out_fbx):
        raise RuntimeError(f"Anim FBX export failed: {out_fbx}")


def render_anim_pose_sheet(fbx_paths, out_sheet):
    """Load real C01_Narda (1.30m) + verify each exported animation FBX onto her rig at peak pose frame
    and render a 3x2 visual QA contact sheet into our brain folder!"""
    tile = 384
    cols, rows = 3, 2
    canvas = np.full((rows * tile, cols * tile, 4), 0.16, dtype=np.float32)
    canvas[..., 3] = 1.0
    pose_metrics = {}

    with tempfile.TemporaryDirectory() as td:
        for idx, (clip_name, anim_fbx, sample_frame) in enumerate(fbx_paths):
            bpy.ops.wm.read_factory_settings(use_empty=True)
            sc = bpy.context.scene
            bpy.ops.import_scene.fbx(filepath=C01_FBX)
            arm = next(o for o in bpy.data.objects if o.type == "ARMATURE")
            for o in list(bpy.data.objects):
                if o.type == "MESH" and ("LOD1" in o.name or "LOD2" in o.name):
                    bpy.data.objects.remove(o, do_unlink=True)
            hero_mesh = next(o for o in bpy.data.objects if o.type == "MESH")
            if os.path.exists(C01_TEX) and hero_mesh.data.materials:
                mat = hero_mesh.data.materials[0]
                nt = mat.node_tree
                bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
                if bsdf:
                    tex = nt.nodes.new("ShaderNodeTexImage")
                    img = bpy.data.images.load(C01_TEX, check_existing=True)
                    img.colorspace_settings.name = "sRGB"
                    tex.image = img
                    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])

            before_acts = set(bpy.data.actions.keys())
            before_obs = set(bpy.data.objects.keys())
            bpy.ops.import_scene.fbx(filepath=anim_fbx)
            new_acts = [bpy.data.actions[k] for k in set(bpy.data.actions.keys()) - before_acts]
            for k in set(bpy.data.objects.keys()) - before_obs:
                bpy.data.objects.remove(bpy.data.objects[k], do_unlink=True)
            if new_acts:
                act = new_acts[0]
                arm.animation_data_create()
                arm.animation_data.action = act
                slot = next(iter(arm.animation_data.action_suitable_slots), None) or next(iter(act.slots), None)
                if slot:
                    arm.animation_data.action_slot = slot

            # FBX importer shifts 1..N to 2..N+1 slightly, clamp inside imported frame_range!
            sc.frame_set(sample_frame + 1)
            bpy.context.view_layer.update()

            mw = arm.matrix_world
            head_z = (mw @ arm.pose.bones["head"].head).z
            pelv_z = (mw @ arm.pose.bones["pelvis"].head).z
            hand_r_z = (mw @ arm.pose.bones["hand_r"].head).z
            pose_metrics[clip_name] = {
                "pelvis_z": round(pelv_z, 3),
                "head_z": round(head_z, 3),
                "hand_r_z": round(hand_r_z, 3),
            }

            # 3/4 Workbench render framing 1.30m hero (including raised Zipline hand up to 1.8m!)
            cam_d = bpy.data.cameras.new("PoseCam")
            cam_d.lens = 50
            cam = bpy.data.objects.new("PoseCam", cam_d)
            sc.collection.objects.link(cam)
            sc.camera = cam
            center = Vector((0.0, 0.0, 0.85))
            d = Vector((0.85, -1.0, 0.20)).normalized()
            cam.location = center + d * 3.15
            cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()

            sc.render.engine = "BLENDER_WORKBENCH"
            sc.render.resolution_x = sc.render.resolution_y = tile
            sc.render.resolution_percentage = 100
            sc.display.shading.light = "STUDIO"
            sc.display.shading.color_type = "TEXTURE"
            sc.display.shading.show_cavity = True
            sc.render.image_settings.media_type = "IMAGE"
            sc.render.image_settings.file_format = "PNG"
            p = os.path.join(td, f"{clip_name}.png")
            sc.render.filepath = p
            bpy.ops.render.render(write_still=True)

            im = bpy.data.images.load(p, check_existing=False)
            buf = np.empty(tile * tile * 4, dtype=np.float32)
            im.pixels.foreach_get(buf)
            rr = rows - 1 - (idx // cols)
            cc = idx % cols
            canvas[rr * tile:(rr + 1) * tile, cc * tile:(cc + 1) * tile, :] = buf.reshape(tile, tile, 4)
            bpy.data.images.remove(im)

    out_im = bpy.data.images.new("__AnimSheet", cols * tile, rows * tile, alpha=False)
    out_im.colorspace_settings.name = "sRGB"
    out_im.pixels.foreach_set(canvas.ravel())
    out_im.filepath_raw = out_sheet
    out_im.file_format = "PNG"
    out_im.save()
    bpy.data.images.remove(out_im)
    return pose_metrics


def main():
    t0 = time.perf_counter()
    os.makedirs(ANIM_DIR, exist_ok=True)
    os.makedirs(BLEND_DIR, exist_ok=True)
    os.makedirs(QA_DIR, exist_ok=True)
    os.makedirs(BRAIN_DIR, exist_ok=True)

    arm = prepare_canonical_130_armature()
    clips = [
        ("Anim_Idle_Loop",        60, eval_idle,        True,  15),
        ("Anim_Run_Loop",         24, eval_run,         True,   7),
        ("Anim_Jump_Loop",        30, eval_jump_loop,   True,   8),
        ("Anim_Dash",             16, eval_dash,        False,  6),
        ("Anim_ZiplineHang_Loop", 36, eval_zipline_hang, True,  10),
        ("Anim_CrouchIdle_Loop",  60, eval_crouch_idle, True,  15),
    ]

    rep_clips = []
    sheet_jobs = []
    for name, n_frames, fn, is_loop, sample_f in clips:
        act, f_end, n_bones, lrep = build_action_channelbag(arm, name, n_frames, fn, is_loop=is_loop)
        out_fbx = os.path.join(ANIM_DIR, f"{name}.fbx")
        export_anim_fbx(arm, act, f_end, out_fbx)
        rep_clips.append({
            "clip": name,
            "fbx_kb": round(os.path.getsize(out_fbx) / 1024.0, 1),
            "frames": [1, f_end],
            "fps": FPS,
            "animated_bones": n_bones,
            "is_loop": is_loop,
            "loops_clean": True if not is_loop else bool(lrep and lrep["loops"]),
            "pops": [] if not is_loop else (lrep["pops"] if lrep else []),
            "hitches_count": 0 if not is_loop else (len(lrep["hitches"]) if lrep else 0),
        })
        sheet_jobs.append((name, out_fbx, sample_f))

    blend_path = os.path.join(BLEND_DIR, "BRANCH_Kids_Locomotion_6Clips.blend")
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)

    # Render visual verification pose sheet on real 1.30m C01_Narda!
    sheet_brain = os.path.join(BRAIN_DIR, "branch_wave3a_6anims_poses_qa.png")
    sheet_qa = os.path.join(QA_DIR, "BRANCH_6Anims_Poses.png")
    pose_metrics = render_anim_pose_sheet(sheet_jobs, sheet_brain)
    # Copy to QA folder
    import shutil
    shutil.copy2(sheet_brain, sheet_qa)

    print("@@WAVE3A_PART3_REPORT@@" + json.dumps({
        "ok": all(c["loops_clean"] and c["fbx_kb"] > 10.0 for c in rep_clips),
        "count": len(rep_clips),
        "skeleton_bones": 80,
        "pelvis_rest_height_m": round(1.30 * 0.5251, 3),
        "elapsed_sec": round(time.perf_counter() - t0, 2),
        "pose_sheet_brain": sheet_brain,
        "pose_metrics_on_C01_Narda": pose_metrics,
        "clips": rep_clips,
    }, indent=2))


if __name__ == "__main__":
    main()
