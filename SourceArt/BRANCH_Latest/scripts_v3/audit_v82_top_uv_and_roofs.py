r"""
BRANCH V8.2 Forensic Auditor — Full-Atlas/Trim-Sheet UV Audit (ALL 6 FBX Folders) + Internal Roof-Piercing Mesh Check.
Read-only headless Blender 5.3.1 audit: imports every FBX in:
  - ModularKit_V3
  - V8_ArchCleanup
  - Foundations_V5
  - Props_V3
  - Landmarks_V3
  - FoliageVista_V3
Checks:
  1. Trim1896 / Trim2026 UV V-band spills, V outside [0,1] (repeating full trim sheet!), multi-band crossings,
     and suspicious top-cap (normal.z > 0.45) trim bands.
  2. MicroProps / Signage / Vista_DualEra / ManilaDecals UV spills (outside [0,1] or spanning multiple atlas cells / full [0..1]!).
  3. Any non-roof wall/column/CHB/concrete/stucco vertex poking UP above its own FBX's upper Teja/Yero roof surface!
  4. Exact Z bounds of all modular walls, piers, columns, quoins, and roofs.

Outputs JSON report to:
  C:\Users\Jnorlynne\.gemini\antigravity\brain\961b35e5-dbb6-41bc-8dfd-0050e695f93e\scratch\v8_build\v82_fbx_forensic_audit.json
"""

import json
import os
import sys

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

UNITY_BRANCH_ROOT = r"C:\Users\Jnorlynne\My project (2)\Assets\_Project\Maps\BRANCH"
FOLDERS = [
    "ModularKit_V3",
    "V8_ArchCleanup",
    "Foundations_V5",
    "Props_V3",
    "Landmarks_V3",
    "FoliageVista_V3",
]
OUT_JSON = r"C:\Users\Jnorlynne\.gemini\antigravity\brain\961b35e5-dbb6-41bc-8dfd-0050e695f93e\scratch\v8_build\v82_fbx_forensic_audit.json"

TRIM1896_BANDS = [
    ("stone", 0.000, 0.160),
    ("stucco_peel", 0.160, 0.320),
    ("moldura", 0.320, 0.440),
    ("narra", 0.440, 0.580),
    ("capiz_vent", 0.580, 0.740),
    ("teja", 0.740, 0.880),
    ("iron_alulod", 0.880, 0.960),
    ("brass", 0.960, 1.000),
]

TRIM2026_BANDS = [
    ("curb_yb", 0.000, 0.090),
    ("curb_rw", 0.090, 0.160),
    ("concrete_rc", 0.160, 0.340),
    ("chb_raw", 0.340, 0.460),
    ("rolap_steel", 0.460, 0.600),
    ("yero_3sheet", 0.600, 0.740),
    ("lrt_fascia", 0.740, 0.850),
    ("truss_steel", 0.850, 0.940),
    ("neoprene_stainless", 0.940, 1.000),
]

ATLAS_MAT_RULES = {
    "M_BRANCH_Trim1896_V3": ("trim", TRIM1896_BANDS),
    "M_BRANCH_Trim2026_V3": ("trim", TRIM2026_BANDS),
    "M_BRANCH_MicroProps_V3": ("grid4x4", 0.28),
    "M_BRANCH_Signage_V3": ("rect_atlas", (0.55, 0.35)),
    "M_BRANCH_Vista_DualEra_V3": ("rect_atlas", (0.55, 0.55)),
    "M_BRANCH_ManilaDecals_V3": ("rect_atlas", (0.55, 0.55)),
}


def canonical_mat(name):
    if not name:
        return ""
    base = name.split(".")[0]
    for suf in ("_LMQueue0", "_LMQueue1", "_LMQueue2", "_APVQueue2002", "_APVQueue2000"):
        if base.endswith(suf):
            base = base[:-len(suf)]
    return base


def find_trim_band(v_mid, bands):
    for bname, v0, v1 in bands:
        if v0 <= v_mid <= v1:
            return bname, v0, v1
    return "OOB", 0.0, 0.0


def audit_fbx(folder, fbx_path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    try:
        bpy.ops.import_scene.fbx(filepath=fbx_path)
    except Exception as ex:
        return {"folder": folder, "file": os.path.basename(fbx_path), "error": str(ex)}

    mesh_objs = [
        o for o in bpy.data.objects
        if o.type == "MESH"
        and not o.name.startswith("UCX_")
        and not o.name.endswith("_COL")
        and "_LOD1" not in o.name
        and "_LOD2" not in o.name
    ]

    uv_issues = []
    top_trim_summary = {}
    roof_verts = []
    roof_polys = []
    non_roof_wall_verts = []

    z_min, z_max = 1e9, -1e9
    total_faces = 0

    for ob in mesh_objs:
        me = ob.data
        mat_world = ob.matrix_world
        rot_world = mat_world.to_3x3()
        mats = [canonical_mat(m.name if m else "") for m in me.materials]
        uv_layer = me.uv_layers.active.data if me.uv_layers.active else None

        # Track Z bounds
        for v in me.vertices:
            wp = mat_world @ v.co
            if wp.z < z_min:
                z_min = wp.z
            if wp.z > z_max:
                z_max = wp.z

        # Per-face UV audit + roof vs wall classification
        mat_issue_counts = {}
        for p in me.polygons:
            total_faces += 1
            mname = mats[p.material_index] if p.material_index < len(mats) else ""
            wn = (rot_world @ p.normal).normalized() if p.normal.length > 1e-6 else Vector((0, 0, 1))
            is_top = wn.z > 0.45
            is_bot = wn.z < -0.45
            ori = "TOP" if is_top else ("BOT" if is_bot else "SIDE")

            # Classify upper roof vs non-roof structural faces
            fc_w = mat_world @ p.center
            if mname in ("M_BRANCH_Tile_Teja_V3", "M_BRANCH_Tile_Yero_V3") and wn.z > 0.12 and fc_w.z > 3.60:
                v_base = len(roof_verts)
                for vi in p.vertices:
                    roof_verts.append(mat_world @ me.vertices[vi].co)
                if len(p.vertices) == 3:
                    roof_polys.append((v_base, v_base + 1, v_base + 2))
                elif len(p.vertices) >= 4:
                    for k in range(1, len(p.vertices) - 1):
                        roof_polys.append((v_base, v_base + k, v_base + k + 1))
            elif mname in (
                "M_BRANCH_Tile_RawConcrete_V3",
                "M_BRANCH_Tile_CHB_V3",
                "M_BRANCH_Tile_Stucco1896_V3",
                "M_BRANCH_Trim2026_V3",
                "M_BRANCH_Trim1896_V3",
            ) and fc_w.z > 3.80:
                for vi in p.vertices:
                    wp = mat_world @ me.vertices[vi].co
                    non_roof_wall_verts.append((wp, mname))

            if uv_layer is None or mname not in ATLAS_MAT_RULES:
                continue

            us = [uv_layer[li].uv.x for li in p.loop_indices]
            vs = [uv_layer[li].uv.y for li in p.loop_indices]
            u0, u1 = min(us), max(us)
            v0, v1 = min(vs), max(vs)
            du, dv = u1 - u0, v1 - v0

            rule_kind, rule_param = ATLAS_MAT_RULES[mname]
            reason = None

            if rule_kind == "trim":
                # Check V outside [0, 1] (repeating full trim sheet!) or crossing trim bands!
                if v0 < -0.015 or v1 > 1.015:
                    reason = "V_WRAP_OUTSIDE_0_1"
                else:
                    v_mid = 0.5 * (v0 + v1)
                    bname, bv0, bv1 = find_trim_band(v_mid, rule_param)
                    if v0 < bv0 - 0.012 or v1 > bv1 + 0.012:
                        reason = f"CROSS_BAND(dv={dv:.3f})"
                    elif is_top:
                        key = f"{mname}:{bname}"
                        top_trim_summary[key] = top_trim_summary.get(key, 0) + 1
            elif rule_kind == "grid4x4":
                # MicroProps 4x4 atlas
                if u0 < -0.02 or u1 > 1.02 or v0 < -0.02 or v1 > 1.02:
                    reason = "ATLAS_WRAP_OUTSIDE_0_1"
                elif du > rule_param or dv > rule_param:
                    reason = f"MULTI_CELL(du={du:.2f},dv={dv:.2f})"
            elif rule_kind == "rect_atlas":
                max_du, max_dv = rule_param
                if u0 < -0.02 or u1 > 1.02 or v0 < -0.02 or v1 > 1.02:
                    reason = "ATLAS_WRAP_OUTSIDE_0_1"
                elif du > max_du and dv > max_dv:
                    reason = f"FULL_ATLAS(du={du:.2f},dv={dv:.2f})"

            if reason:
                key = (mname, ori, reason.split("(")[0])
                rec = mat_issue_counts.get(key)
                if rec is None:
                    mat_issue_counts[key] = {
                        "mat": mname,
                        "ori": ori,
                        "kind": reason.split("(")[0],
                        "faces": 1,
                        "sample_uv": [round(u0, 3), round(u1, 3), round(v0, 3), round(v1, 3)],
                        "max_du": round(du, 3),
                        "max_dv": round(dv, 3),
                        "sample_z": round(fc_w.z, 2),
                    }
                else:
                    rec["faces"] += 1
                    rec["max_du"] = max(rec["max_du"], round(du, 3))
                    rec["max_dv"] = max(rec["max_dv"], round(dv, 3))

        uv_issues.extend(mat_issue_counts.values())

    # Internal roof-piercing check (non-roof wall/column verts sticking ABOVE the FBX's own upper roof!)
    roof_piercers = []
    if roof_polys and non_roof_wall_verts:
        bvh = BVHTree.FromPolygons(roof_verts, roof_polys)
        rx0 = min(v.x for v in roof_verts)
        rx1 = max(v.x for v in roof_verts)
        ry0 = min(v.y for v in roof_verts)
        ry1 = max(v.y for v in roof_verts)
        by_mat = {}
        for wp, mname in non_roof_wall_verts:
            if wp.x < rx0 + 0.04 or wp.x > rx1 - 0.04 or wp.y < ry0 + 0.04 or wp.y > ry1 - 0.04:
                continue
            hit, norm, idx, dist = bvh.ray_cast(Vector((wp.x, wp.y, wp.z + 20.0)), Vector((0.0, 0.0, -1.0)), 40.0)
            if hit is not None and wp.z > hit.z + 0.03:
                excess = wp.z - hit.z
                rec = by_mat.get(mname)
                if rec is None or excess > rec["max_excess"]:
                    by_mat[mname] = {
                        "mat": mname,
                        "max_excess": round(excess, 3),
                        "vert_z": round(wp.z, 3),
                        "roof_z": round(hit.z, 3),
                        "xy": [round(wp.x, 2), round(wp.y, 2)],
                        "count": (rec["count"] + 1) if rec else 1,
                    }
                else:
                    rec["count"] += 1
        roof_piercers = list(by_mat.values())

    return {
        "folder": folder,
        "file": os.path.basename(fbx_path),
        "faces": total_faces,
        "z_range": [round(z_min, 3), round(z_max, 3)] if z_min < 1e8 else [0.0, 0.0],
        "uv_issues": uv_issues,
        "top_trim_summary": top_trim_summary,
        "roof_piercers": roof_piercers,
    }


def main():
    results = []
    uv_offenders = []
    roof_offenders = []

    for folder in FOLDERS:
        d = os.path.join(UNITY_BRANCH_ROOT, folder)
        if not os.path.isdir(d):
            continue
        fbxs = sorted(f for f in os.listdir(d) if f.lower().endswith(".fbx"))
        for fname in fbxs:
            fpath = os.path.join(d, fname)
            r = audit_fbx(folder, fpath)
            results.append(r)
            if r.get("uv_issues"):
                uv_offenders.append(r)
            if r.get("roof_piercers"):
                roof_offenders.append(r)

    os.makedirs(os.path.dirname(OUT_JSON), exist_ok=True)
    summary = {
        "total_fbx_scanned": len(results),
        "uv_offender_count": len(uv_offenders),
        "roof_piercer_count": len(roof_offenders),
        "uv_offenders": uv_offenders,
        "roof_piercers": roof_offenders,
        "all_results": results,
    }
    with open(OUT_JSON, "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)

    print(f"\n=== V8.2 FORENSIC AUDIT COMPLETE: scanned={len(results)} FBXs ===", flush=True)
    print(f"UV ATLAS/TRIM OFFENDERS ({len(uv_offenders)}):", flush=True)
    for r in uv_offenders:
        print(f"  [UV] {r['folder']}/{r['file']}: {r['uv_issues']}", flush=True)
    print(f"\nINTERNAL ROOF-PIERCER CANDIDATES ({len(roof_offenders)}):", flush=True)
    for r in roof_offenders:
        print(f"  [ROOF] {r['folder']}/{r['file']}: {r['roof_piercers']}", flush=True)


if __name__ == "__main__":
    main()
