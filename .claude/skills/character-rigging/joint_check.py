"""Measures the edge loops and the skin weights at every joint of a character, bent the way the game bends it.

    blender -b --python .claude/skills/character-rigging/joint_check.py -- model.fbx [more.fbx]

Skins the vertices itself, as Unity does: plain linear blending with the four strongest bones. Blender's own tools (Preserve Volume,
Corrective Smooth) would hide faults that players see. It finds where to look. The pictures of the poses decide.
"""
import math
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector

# joint, the bone that turns, the bone before it, degrees, axis: bend = like a hinge, twist = around the bone
TESTS = [("elbow", "lowerarm", "upperarm", 100, "bend"), ("knee", "calf", "thigh", 110, "bend"), ("wrist", "hand", "lowerarm", 80, "twist"),
         ("shoulder", "upperarm", "clavicle", 70, "raise"), ("hip", "thigh", "pelvis", 90, "bend")]
ROWS = 3          # rows of edges over a bending joint: one on the crease and one on each side
THIN = 0.60       # a clean test arm keeps about 0.75 of its thickness in a deep bend, so less than this is a fault and not just skinning
STIFF, WIDE = 0.05, 3.0   # share of blended vertices; length of the blend in limb radii (a clean arm has about 1.2)


def load(path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    if path.endswith(".blend"):
        bpy.ops.wm.open_mainfile(filepath=path)
    elif path.endswith((".glb", ".gltf")):
        bpy.ops.import_scene.gltf(filepath=path)
    else:
        bpy.ops.import_scene.fbx(filepath=path)
    rig = next(o for o in bpy.data.objects if o.type == "ARMATURE")
    skins = [o for o in bpy.data.objects if o.type == "MESH" and any(m.type == "ARMATURE" for m in o.modifiers)]
    assert skins, "no skinned mesh in " + path
    return rig, skins


def gather(rig, skins):
    """All vertices in world space with their weights, every edge, and the faults of the weights as they are in the file."""
    names = [b.name for b in rig.data.bones]
    at = {n: i for i, n in enumerate(names)}
    P, W, E, faults, start = [], [], [], {"no weight": 0, "over four bones": 0, "sum not 1": 0}, 0
    for o in skins:
        w = np.zeros((len(o.data.vertices), len(names)))
        group = {g.index: at.get(g.name) for g in o.vertex_groups}
        for v in o.data.vertices:
            for g in v.groups:
                if group.get(g.group) is not None:
                    w[v.index, group[g.group]] += g.weight
        faults["no weight"] += int((w.sum(1) < 1e-6).sum())
        faults["over four bones"] += int(((w > 1e-4).sum(1) > 4).sum())
        faults["sum not 1"] += int((abs(w.sum(1) - 1) > 0.02).sum())
        P.append(np.array([o.matrix_world @ v.co for v in o.data.vertices]))
        W.append(w)
        E.append(np.array([e.vertices[:] for e in o.data.edges]) + start)
        start += len(w)
    W = np.concatenate(W)
    keep = np.argsort(-W, 1)[:, :4]
    four = np.zeros_like(W)
    np.put_along_axis(four, keep, np.take_along_axis(W, keep, 1), 1)
    return np.concatenate(P), four / np.maximum(four.sum(1, keepdims=True), 1e-9), np.concatenate(E), at, faults


def below(rig, name):
    return [name] + [b.name for b in rig.data.bones[name].children_recursive]


def section(P, a, along):
    """Middle distance of the vertices to the line of the limb."""
    d = P - a
    return np.linalg.norm(d - np.outer(d @ along, along), axis=1)


def check(path):
    rig, skins = load(path)
    P, W, E, at, faults = gather(rig, skins)
    head = lambda n: np.array(rig.matrix_world @ rig.data.bones[n].head_local)
    tall = P[:, 2].max() - P[:, 2].min()
    print(f"\nJOINTS {path.split('/')[-1]}: {len(P)} vertices, {tall:.2f} m tall;", ", ".join(f"{k} {v}" for k, v in faults.items()))
    bad = sum(faults.values()) - faults["sum not 1"]
    side = {s: np.sign(head("thigh_" + s)[0]) for s in "lr"}
    for s in "lr":   # the inside of the legs and the armpits is where automatic weights leak across
        other = [i for n, i in at.items() if n.endswith(("_l", "_r")) and not n.endswith("_" + s)]
        leak = int(((P[:, 0] * side[s] > 0.03 * tall) & (W[:, other].sum(1) > 0.05)).sum())
        bad += leak
        if leak:
            print(f"  {leak} vertices on side {s} follow bones of the other side")
    for name, bone, before, degrees, how in TESTS:
        for s in "lr":
            b, a = f"{bone}_{s}", before if before == "pelvis" else f"{before}_{s}"
            if b not in at or a not in at:
                print(f"  {name} {s}: no bone {b}")
                continue
            pivot, child = head(b), next((c.name for c in rig.data.bones[b].children if c.name.endswith("_" + s)), None)
            root = head(a) if name not in ("hip", "shoulder") else None
            tip = head(child) if child else pivot + (pivot - head(a))
            along = (tip - pivot) / np.linalg.norm(tip - pivot) if name != "wrist" else (pivot - root) / np.linalg.norm(pivot - root)
            tree = [at[n] for n in below(rig, b)]
            moves = W[:, tree].sum(1)
            arm = W[:, tree + [at[a]] + [i for n, i in at.items() if n.startswith(before) and n.endswith("_" + s)]].sum(1) > 0.5
            t = (P - pivot) @ along
            far = np.linalg.norm(P - pivot, axis=1)
            limb = arm & (far < 0.12 * tall)
            near = limb & (abs(t) < 0.015 * tall)
            if near.sum() < 3:
                print(f"  {name} {s}: no vertices at the joint")
                bad += 1
                continue
            r = float(np.median(section(P[near], pivot, along)))
            band = limb & (abs(t) < r)
            e = E[band[E].any(1)]
            step = abs(t[e[:, 0]] - t[e[:, 1]])
            step = step[step > 0.08 * r]   # edges that go round the limb do not count
            rows = 2 * r / float(np.median(step)) if len(step) else 0
            mixed = float(((moves[band] > 0.1) & (moves[band] < 0.9)).mean())
            soft = t[limb & (moves > 0.1) & (moves < 0.9)]
            reach = float(np.percentile(soft, 95) - np.percentile(soft, 5)) / r if len(soft) > 4 else 0
            if how == "twist":
                axis = along
            elif how == "raise" or name == "elbow":
                axis = np.cross(along, (0, 0, 1.0) if how == "raise" else (0, -1.0, 0))
            else:
                axis = np.array((1.0, 0, 0))
            axis = Vector(axis).normalized()
            turn = np.array(Matrix.Rotation(math.radians(degrees if name != "knee" else -degrees), 3, axis))
            if name == "hip" and (turn @ along)[1] > 0:   # the character looks towards -Y, and the knee goes up in front
                turn = turn.T
            if name == "knee" and (turn @ along)[1] < 0:
                turn = turn.T
            Q = P + moves[:, None] * ((P - pivot) @ turn.T + pivot - P)
            out = turn @ along
            slack = []
            for lo in np.linspace(-r, r, 7)[:-1]:   # slices along the limb: does any of them get thin?
                cut = limb & (t >= lo) & (t < lo + r / 3)
                if cut.sum() < 4:
                    continue
                was = section(P[cut], pivot, along)
                now = np.minimum(section(Q[cut], pivot, along), section(Q[cut], pivot, out))
                if how == "twist":
                    now = section(Q[cut], pivot, along)
                slack.append(float(np.median(now) / max(np.median(was), 1e-6)))
            thin = min(slack) if slack else 0
            length = lambda X: np.linalg.norm(X[e[:, 0]] - X[e[:, 1]], axis=1)
            pull = float(np.percentile(length(Q) / np.maximum(length(P), 1e-6), 98))
            notes = []
            if how == "bend" and rows < ROWS:
                notes.append(f"needs {ROWS} rows of edges")
            if thin < THIN:
                notes.append("gets thin: spread the turn over a twist bone" if how == "twist" else "loses volume")
            if mixed < STIFF:
                notes.append("breaks like a doll: no blend between the bones")
            if how == "bend" and name != "hip" and reach > WIDE:
                notes.append("bends like rubber: the blend is too long")
            bad += len(notes)
            print(f"  {name:8} {s} {degrees:4} deg: rows {rows:4.1f}, blended {mixed * 100:3.0f}% over {reach:3.1f} radii, thickness kept {thin * 100:3.0f}%, longest stretch {pull:4.1f}x  {'; '.join(notes) or 'ok'}")
    print("JOINTS", "passed" if not bad else f"look at {bad} things")


for model in sys.argv[sys.argv.index("--") + 1:]:
    check(model)
