r"""
BRANCH V8 Phase 2 — Smooth Baroque Fountain, Meralco Pole Wrapped Flyers, Sculpted Manila LRT-1 2-Car Train
& 4 Brand-New VALORANT Prop FBXs Replacing Raw 12t Cubes (Defects #10 & #11, #297)!

Builds / upgrades 7 FBXs cleanly (+0.000 MB extra texture VRAM, exact `.meta` GUIDs preserved for overwritten assets!):
  1. Landmarks_V3/SM_Landmark_BaroqueFountain_A_V3.fbx      (RE-SCULPTED silky-smooth 32-seg limestone basin + CONTIGUOUS UV2 -> 0 checkerboard facets!)
  2. Props_V3/SM_Prop_MeralcoPole_10m_V3.fbx                (ADDED 3 overlapping curved Manila wheatpaste flyer bands at Z=1.56..2.22m on M_BRANCH_ManilaDecals_V3!)
  3. FoliageVista_V3/SM_Vista_2026_LRT1_Train_2Car_V3.fbx   (UPGRADED from boxy 268t -> ~1,750t sculpted LRT-1 aerodynamic cab noses, tinted windows, HVAC pods & bogies!)
  4. Props_V3/SM_Prop_1896_CargoCrateStack_0p85m_V8.fbx     (1.36 x 0.85 x 1.16m, replaces AHell_ColonialCargoCrate_Vis 12t cube!)
  5. Props_V3/SM_Prop_2026_SwitchgearBox_0p85m_V8.fbx       (1.16 x 0.85 x 1.16m, replaces BHell_ElectricalUtilityBox_Vis 12t cube!)
  6. Props_V3/SM_2026_LRT1_RailBufferStop_V8.fbx            (3.40 x 1.20 x 0.90m, replaces V6_LRT1_TempTrackBufferStop 12t cube!)
  7. Props_V3/SM_Prop_1896_GraniteBollard_V8.fbx            (0.32 x 0.88 x 0.32m, replaces V6_1896_GraniteStreetPost_EscoltaW 12t cube!)
"""

import json
import math
import os
import sys

import bmesh
import bpy
from mathutils import Euler, Vector

SCRIPTS_V3_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, SCRIPTS_V3_DIR)

from v3_hero_common import (  # noqa: E402
    FOLIAGE_VISTA_V3_DIR,
    HeroMeshBuilder,
    LANDMARKS_V3_DIR,
    PROPS_V3_DIR,
    add_ucx_box,
    add_ucx_cylinder,
    audit_buried_ao_and_geometry,
    band_rect,
    export_fbx_v3,
    finalize_v3_mesh,
    get_standard_v3_materials,
    load_v3_uv_contract,
    pad_rect,
    reset_scene,
)


def _tb1896(uvc):
    return {k: band_rect(v) for k, v in uvc["T_Trim_1896_Colonial_V3"]["v_bands"].items()}


def _tb2026(uvc):
    return {k: band_rect(v) for k, v in uvc["T_Trim_2026_Manila_V3"]["v_bands"].items()}


def _mr(uvc):
    return {k: pad_rect(v, 0.008) for k, v in uvc["T_BRANCH_MicroProps_V3"]["grid_4x4_uv_rects"].items()}


def _build_contiguous_fountain_uv2(ob):
    """
    V8 ROOT-CAUSE FIX FOR FACETED ORIGAMI TRIANGLE CHECKERBOARD ON BAROQUE FOUNTAIN (`V8Audit_F`!):
    `uv.lightmap_pack` on triangulated lathes isolates EVERY triangle into a 1-2px island -> severe checkered
    lightmap texel jumps! Instead, write 4 clean CONTIGUOUS cylindrical/planar UV2 charts with generous margins:
      - Chart A (V = 0.03..0.46, U = 0.03..0.97): Entire outer scalloped stone basin wall + rolled bullnose coping (1 unbroken chart!)
      - Chart B (V = 0.50..0.96, U = 0.03..0.58): Entire Baroque central pedestal, twin shell bowls & urn finial (1 unbroken chart!)
      - Chart C (V = 0.50..0.76, U = 0.62..0.96): Basin water discs (top-down planar)
      - Chart D (V = 0.79..0.97, U = 0.62..0.96): Bronze spouts & water ribbons (clean cylindrical/planar)
    """
    me = ob.data
    lm = me.uv_layers.get("UVMap_Lightmap") or me.uv_layers.new(name="UVMap_Lightmap")
    two_pi = 2.0 * math.pi

    for poly in me.polygons:
        mi = poly.material_index
        c = poly.center
        rc = math.hypot(c.x, c.y)
        # Compute continuous unwrapped angle around the face centroid to avoid wrapping seam jumps across +/-pi!
        base_ang = math.atan2(c.y, c.x)  # [-pi, pi]
        if base_ang < 0.0:
            base_ang += two_pi  # [0, 2pi)

        for li in poly.loop_indices:
            co = me.vertices[me.loops[li].vertex_index].co
            vx, vy, vz = float(co.x), float(co.y), float(co.z)
            rv = math.hypot(vx, vy)
            ang = math.atan2(vy, vx)
            if ang < 0.0:
                ang += two_pi
            # Keep every vertex of a face on the same side of the seam as the face center!
            da = ang - base_ang
            if da > math.pi:
                ang -= two_pi
            elif da < -math.pi:
                ang += two_pi
            u_ang = max(0.0, min(1.0, ang / two_pi))

            if mi == 0 and rc > 1.15 and vz <= 0.90:
                # Chart A: Outer scalloped basin wall + rolled coping + inner basin lip (`V` flows monotonically along profile!)
                # Parameterize profile distance: outer wall rises 0..0.85, inner lip drops 0.85..0.44
                if rv >= 1.90:
                    p_t = max(0.0, min(1.0, vz / 0.86)) * 0.72
                else:
                    p_t = 0.72 + max(0.0, min(1.0, (0.86 - vz) / 0.45)) * 0.28
                lm.data[li].uv = (0.03 + 0.94 * u_ang, 0.03 + 0.43 * p_t)
            elif mi == 0:
                # Chart B: Central fluted pedestal, twin shell bowls & finial spire (`Z = 0.40..2.60`)
                p_t = max(0.0, min(1.0, (vz - 0.38) / 2.24))
                lm.data[li].uv = (0.03 + 0.55 * u_ang, 0.50 + 0.46 * p_t)
            elif mi == 2:
                # Chart C: Water discs (planar projection)
                u_p = 0.62 + 0.34 * max(0.0, min(1.0, (vx + 2.0) / 4.0))
                v_p = 0.50 + 0.26 * max(0.0, min(1.0, (vy + 2.0) / 4.0))
                lm.data[li].uv = (u_p, v_p)
            else:
                # Chart D: Bronze spouts & water jets
                u_p = 0.62 + 0.34 * u_ang
                v_p = 0.79 + 0.18 * max(0.0, min(1.0, (vz - 0.65) / 1.45))
                lm.data[li].uv = (u_p, v_p)

    me.uv_layers.active = me.uv_layers["UVMap"]
    me.uv_layers["UVMap"].active_render = True


def _build_box_projected_uv2(ob):
    """Clean contiguous 6-direction triplanar/box lightmap UV2 packer (zero single-triangle fragmentation!)."""
    me = ob.data
    lm = me.uv_layers.get("UVMap_Lightmap") or me.uv_layers.new(name="UVMap_Lightmap")
    me.uv_layers.active = lm
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(58.0), island_margin=0.03, area_weight=0.0, scale_to_bounds=True)
    bpy.ops.object.mode_set(mode="OBJECT")
    me.uv_layers.active = me.uv_layers["UVMap"]
    me.uv_layers["UVMap"].active_render = True


# =============================================================================
# 1. Landmarks_V3/SM_Landmark_BaroqueFountain_A_V3.fbx (RE-SCULPTED SILKY-SMOOTH!)
# =============================================================================
def build_baroque_fountain_a_v8(uvc):
    reset_scene()
    mats = get_standard_v3_materials()
    m_stucco = mats["tile_stucco"]
    m_trim1896 = mats["trim_1896"]
    m_water = mats["water_v3"]
    m_fountain_jet = mats["fountain_jet_v4"]
    tb = _tb1896(uvc)

    b = HeroMeshBuilder(tile_width=2.17)

    # Smooth 8-lobe Baroque architectural scallop (`4.40 m Ø` max -> `r_max = 2.20 m`)
    def scallop(a, r, h):
        return 0.972 + 0.028 * math.cos(8.0 * a)

    # 1. Silky 32-segment scalloped Baroque limestone basin (`Z = 0.00..0.850m` EXACT! Lean + zero faceted triangles!)
    basin_prof = [
        (0.0,   0.00),
        (2.16,  0.00),     # dressed volcanic stone base plinth
        (2.16,  0.11),
        (2.11,  0.15),
        (2.04,  0.195),    # smooth base torus fillet
        (1.98,  0.28),
        (1.955, 0.47),     # graceful concave Baroque stone belly
        (1.985, 0.64),
        (2.055, 0.72),     # upper S-cove flare
        (2.145, 0.765),    # overhanging bullnose coping soffit
        (2.200, 0.808),    # outer rolled bullnose apex (`R = 2.20m` -> `4.40m Ø`)
        (2.155, 0.842),
        (2.045, 0.850),    # EXACT `0.850m` crouch-rim crown!
        (1.930, 0.842),
        (1.865, 0.805),    # inner rolled coping lip
        (1.845, 0.735),
        (1.780, 0.44),     # submerged basin floor
        (0.0,   0.44),
    ]
    b.add_lathe(basin_prof, segs=32, center_xy=(0.0, 0.0), uv_rect=(0, 0, 1, 1),
                mat_idx=0, peel=0.14, grime=0.85, smooth=True, world_tile=True, tile_scale=2.17,
                radial_mod_fn=scallop)

    # 2. Silky 32-segment fluted Baroque tiered central pedestal, twin shell bowls & finial urn (`Z = 2.600m` EXACT!)
    def bowl_flute(a, r, h):
        if 1.32 <= h <= 1.54 or 1.85 <= h <= 2.02:
            return 0.985 + 0.015 * math.cos(8.0 * a)
        return 1.0

    spire_prof = [
        (0.0,   0.42),
        (0.68,  0.42),
        (0.65,  0.71),
        (0.56,  0.80),     # waterline pedestal collar
        (0.42,  0.96),
        (0.33,  1.16),     # slender fluted baluster waist
        (0.42,  1.32),
        (0.76,  1.41),     # LOWER BAROQUE BOWL flare
        (0.955, 1.49),
        (0.985, 1.530),
        (0.940, 1.552),
        (0.865, 1.546),
        (0.760, 1.475),
        (0.30,  1.48),
        (0.245, 1.67),     # upper pedestal baluster
        (0.32,  1.83),
        (0.54,  1.94),     # UPPER BAROQUE BOWL flare
        (0.625, 1.998),
        (0.595, 2.028),
        (0.525, 2.020),
        (0.40,  1.965),
        (0.16,  2.00),
        (0.225, 2.15),     # sculpted Baroque pineapple/urn finial
        (0.205, 2.29),
        (0.120, 2.43),
        (0.052, 2.53),
        (0.000, 2.600),    # EXACT `2.600m` spire tip!
    ]
    b.add_lathe(spire_prof, segs=32, center_xy=(0.0, 0.0), uv_rect=(0, 0, 1, 1),
                mat_idx=0, peel=0.10, grime=0.35, smooth=True, world_tile=True, tile_scale=2.17,
                radial_mod_fn=bowl_flute)

    # 3. 8 sculpted bronze rosette spouts (4 upper + 4 lower on `Trim1896::brass_bevel`)
    for i in range(4):
        a = 2.0 * math.pi * i / 4.0 + math.pi * 0.25
        ca, sa = math.cos(a), math.sin(a)
        b.add_tube([(ca * 0.54, sa * 0.54, 1.965), (ca * 0.67, sa * 0.67, 1.935)],
                   radius=0.044, segs=12, uv_rect=tb["brass_bevel"], mat_idx=1, grime=0.0,
                   radius_fn=lambda t: 0.052 * (1.0 - 0.32 * t))
        b.add_tube([(ca * 0.90, sa * 0.90, 1.525), (ca * 1.02, sa * 1.02, 1.505)],
                   radius=0.038, segs=12, uv_rect=tb["brass_bevel"], mat_idx=1, grime=0.0,
                   radius_fn=lambda t: 0.044 * (1.0 - 0.30 * t))

    # 4. Deep twilight-teal rippled basin water (`M_BRANCH_Water_V3`)
    b.add_water_disc((0.0, 0.0, 0.755), r_inner=0.56, r_outer=1.845, segs=32, rings=6,
                     mat_idx=2, radial_mod_fn=scallop, tile_m=1.4,
                     inner_foam=0.78, outer_foam=0.70, mid_foam=0.04)
    for v in b.bm.verts:
        if 0.74 <= v.co.z <= 0.77:
            rv = math.hypot(v.co.x, v.co.y)
            if 0.64 < rv < 1.76:
                v.co.z += 0.004 * math.sin((rv - 0.64) * 18.0)

    b.add_water_disc((0.0, 0.0, 1.515), r_inner=0.28, r_outer=0.86, segs=24, rings=3,
                     mat_idx=2, tile_m=1.0, inner_foam=0.65, outer_foam=0.68, mid_foam=0.06)

    # 5. Translucent scrolling fountain water ribbons (`M_BRANCH_FountainJet_V4`)
    for i in range(4):
        a = 2.0 * math.pi * i / 4.0 + math.pi * 0.25
        ca, sa = math.cos(a), math.sin(a)
        arc1 = [(ca * (0.65 + 0.17 * t), sa * (0.65 + 0.17 * t), 1.935 - 0.43 * (t ** 1.78))
                for t in [k / 8.0 for k in range(9)]]
        b.add_water_ribbon_arc(arc1, width_start=0.046, width_end=0.105, mat_idx=3)

        arc2 = [(ca * (1.00 + 0.36 * t), sa * (1.00 + 0.36 * t), 1.505 - 0.76 * (t ** 1.72))
                for t in [k / 10.0 for k in range(11)]]
        b.add_water_ribbon_arc(arc2, width_start=0.064, width_end=0.165, mat_idx=3)

        sx, sy = ca * 1.36, sa * 1.36
        b.add_water_disc((sx, sy, 0.764), r_inner=0.025, r_outer=0.23, segs=16, rings=2, mat_idx=2,
                         tile_m=0.7, inner_foam=0.92, outer_foam=0.08, mid_foam=0.48)

    ob = b.to_object("SM_Landmark_BaroqueFountain_A_V3", [m_stucco, m_trim1896, m_water, m_fountain_jet])
    # Weighted smooth normals (`sharp_angle_deg=56.0`) + ZERO `uv.lightmap_pack` per-triangle shredding!
    finalize_v3_mesh(ob, apply_bevel=False, tier="NONE", apply_weighted_normals=True,
                     generate_lightmap_uv=False, keep_sharp_for_thin_blades=True, sharp_angle_deg=56.0)
    _build_contiguous_fountain_uv2(ob)

    ucx1 = add_ucx_cylinder("SM_Landmark_BaroqueFountain_A_V3", 1, 0.0, 0.0, 0.0, 0.85, 2.16, segs=12)
    ucx2 = add_ucx_cylinder("SM_Landmark_BaroqueFountain_A_V3", 2, 0.0, 0.0, 0.80, 2.60, 0.78, segs=8)

    rep = audit_buried_ao_and_geometry(ob, allow_open_mesh=True)
    dx, dy, dz = rep["dims_xyz"]
    assert abs(dx - 4.40) <= 0.12 and abs(dz - 2.60) <= 0.03, f"Fountain V8 dims off: {rep['dims_xyz']}"
    fbx_path = os.path.join(LANDMARKS_V3_DIR, "SM_Landmark_BaroqueFountain_A_V3.fbx")
    rep["fbx_kb"] = export_fbx_v3([ob, ucx1, ucx2], fbx_path, save_blend_name="SM_Landmark_BaroqueFountain_A_V3.blend")
    rep["fbx_path"] = fbx_path
    return rep


# =============================================================================
# 2. Props_V3/SM_Prop_MeralcoPole_10m_V3.fbx (Defect #10 — Wrapped Street Flyers!)
# =============================================================================
def _add_wrapped_pole_flyer(b: HeroMeshBuilder, z0, z1, ang_center_deg, arc_deg, r_offset=0.009, tilt_deg=0.0,
                            uv_rect=(0.51, 0.01, 0.99, 0.49), mat_idx=2, segs=6):
    """
    Wrap a curved torn-paper Manila street flyer sheet tightly around the tapered 8-sided Meralco concrete shaft
    (`R(z) = 0.21 - 0.008 * z`, proud `+r_offset` m so ZERO z-fighting & ZERO flat floating quad!).
    """
    u0, v0, u1, v1 = uv_rect
    n_z = 3
    rows = []
    for iz in range(n_z + 1):
        tz = iz / float(n_z)
        z_base = z0 + (z1 - z0) * tz
        row = []
        for ia in range(segs + 1):
            ta = ia / float(segs)
            a_deg = ang_center_deg + (ta - 0.5) * arc_deg
            # Subtle authentic crooked placement tilt along arc + tiny bottom-corner curl!
            z_cur = z_base + math.tan(math.radians(tilt_deg)) * ((ta - 0.5) * 0.26)
            r_shaft = 0.21 - 0.008 * z_cur
            # Match 8-sided shaft circumradius cleanly + snug wheatpaste offset + tiny 3mm bottom-corner curl
            curl = 0.003 if (iz == 0 and (ia == 0 or ia == segs)) else 0.0
            r_cur = r_shaft + r_offset + curl
            rad = math.radians(a_deg)
            row.append(b.bm.verts.new((r_cur * math.cos(rad), r_cur * math.sin(rad), z_cur)))
        rows.append(row)

    faces = []
    for iz in range(n_z):
        va = v0 + (iz / float(n_z)) * (v1 - v0)
        vb = v0 + ((iz + 1) / float(n_z)) * (v1 - v0)
        for ia in range(segs):
            ua = u0 + (ia / float(segs)) * (u1 - u0)
            ub = u0 + ((ia + 1) / float(segs)) * (u1 - u0)
            v_bl, v_br, v_tr, v_tl = rows[iz][ia], rows[iz][ia + 1], rows[iz + 1][ia + 1], rows[iz + 1][ia]
            f = b.bm.faces.new((v_bl, v_br, v_tr, v_tl))
            f.normal_update()
            # Ensure outward radial normal pointing AWAY from pole axis (0,0,z)
            c = f.calc_center_median()
            if f.normal.x * c.x + f.normal.y * c.y < 0.0:
                f.normal_flip()
            uv_by_v = {v_bl: (ua, va), v_br: (ub, va), v_tr: (ub, vb), v_tl: (ua, vb)}
            for l in f.loops:
                l[b.uv_layer].uv = uv_by_v[l.vert]
            faces.append(f)

    b._tag_faces(faces, mat_idx=mat_idx, grime=0.15, smooth=True)
    b._tag_bevel_edges(faces, weight=0.0)
    return faces


def build_meralco_pole_10m_v8(uvc):
    reset_scene()
    mats = get_standard_v3_materials()
    mr = _mr(uvc)
    tb2026 = _tb2026(uvc)
    b = HeroMeshBuilder()

    # 1. Chipped poured-concrete sidewalk protection collar (`Z = 0.0..0.34m`) + 8-sided tapered pole (`Z = 0.02..10m` -> 0 Z=0 coplanar!)
    b.add_chipped_masonry_box(-0.26, 0.25, -0.25, 0.26, 0.00, 0.34, ch=0.06, corner_chips={0: (0.06, "top")},
                              uv_rect=mr["meralco_concrete"], mat_idx=0, grime=1.0, bevel_w=0.35)
    b.add_lathe([(0.0, 0.02), (0.21, 0.02), (0.13, 10.0), (0.0, 10.0)], segs=8, center_xy=(0.0, 0.0),
                uv_rect=mr["meralco_concrete"], mat_idx=0, grime=1.0, smooth=False, bevel_w=0.60)
    # 2. Compact 0.62m Manila yellow-black hazard bumper wrap (`Z = 0.90..1.52m`, cleanly proud +6mm off shaft!)
    b.add_lathe([(0.209, 0.90), (0.214, 0.90), (0.209, 1.52), (0.204, 1.52)], segs=8, center_xy=(0.0, 0.0),
                uv_rect=tb2026["curb_yb"], mat_idx=1, smooth=False, bevel_w=0.0)

    # 3. V8.1 DEFECT #10 — 3 SNUG WRAPPED MANILA WHEATPASTE STREET FLYERS (`Z = 1.56..2.21m`, +5/7/9mm proud!)
    # Mapped cleanly to `uvPosters` `(0.50, 0.00, 1.00, 0.50)` on `M_BRANCH_ManilaDecals_V3` (+0.000 MB VRAM!)
    # Staggered snug radii (+5mm / +7mm / +9mm) -> hugs 8-sided concrete pole cleanly w/ ZERO z-fighting!
    _add_wrapped_pole_flyer(b, z0=1.57, z1=2.09, ang_center_deg=-40.0, arc_deg=155.0,
                            r_offset=0.005, tilt_deg=2.8, uv_rect=(0.51, 0.01, 0.99, 0.49), mat_idx=2, segs=6)
    _add_wrapped_pole_flyer(b, z0=1.68, z1=2.21, ang_center_deg=95.0,  arc_deg=150.0,
                            r_offset=0.007, tilt_deg=-3.4, uv_rect=(0.51, 0.01, 0.99, 0.49), mat_idx=2, segs=6)
    _add_wrapped_pole_flyer(b, z0=1.55, z1=2.04, ang_center_deg=210.0, arc_deg=140.0,
                            r_offset=0.009, tilt_deg=2.1, uv_rect=(0.51, 0.01, 0.99, 0.49), mat_idx=2, segs=6)

    # 4. Twin galvanized cross-arms w/ authentic Manila 1.6-1.9 deg sag + V-braces + porcelain insulators
    for ai, (cz, roll_d, yaw_d, l_span, r_span) in enumerate(((8.35, 1.9, 2.4, -1.24, 1.14), (9.25, -1.6, -1.8, -1.14, 1.22))):
        arm_rot = Euler((0.0, math.radians(roll_d), math.radians(yaw_d)), "XYZ")
        piv_a = (0.0, 0.0, cz + 0.065)
        b.add_box(l_span, r_span, -0.07, 0.07, cz, cz + 0.13, mr["galvanized_steel"], mat_idx=0,
                  rot_euler=arm_rot, pivot=piv_a, bevel_w=0.50)
        rm_a = arm_rot.to_matrix()
        for bx_s in (-0.68, 0.68):
            p_arm = Vector(piv_a) + rm_a @ Vector((bx_s, 0.0, -0.04))
            b.add_tube([(0.0, 0.0, cz - 0.56), tuple(p_arm)], radius=0.018, segs=6, uv_rect=mr["galvanized_steel"], mat_idx=0)
        for ii, ix in enumerate((-1.02, -0.48, 0.54, 1.04)):
            p_ins = Vector(piv_a) + rm_a @ Vector((ix, 0.0, 0.06))
            inf = b.add_lathe([(0.0, p_ins.z), (0.055, p_ins.z + 0.03), (0.045, p_ins.z + 0.16), (0.0, p_ins.z + 0.18)],
                              segs=12, center_xy=(p_ins.x, p_ins.y), uv_rect=mr["porcelain_transformer"], mat_idx=0)
            if ai == 0 and ii == 3:
                rm_i = Euler((math.radians(3.5), math.radians(-2.8), 0.0), "XYZ").to_matrix()
                for v in {v for f in inf for v in f.verts}:
                    v.co = p_ins + rm_i @ (v.co - p_ins)

    # 5. Canted transformer drum + bracket + diagonal strut + fiber cable coil at Z=4.35m
    tf_rot = Euler((math.radians(2.1), math.radians(-0.8), 0.0), "XYZ")
    tf_piv = (0.0, -0.18, 7.45)
    tf_f = b.add_lathe([(0.0, 6.95), (0.29, 6.95), (0.29, 7.92), (0.0, 7.92)], segs=16, center_xy=(0.0, -0.44),
                       uv_rect=mr["porcelain_transformer"], mat_idx=0)
    rm_tf = tf_rot.to_matrix()
    for v in {v for f in tf_f for v in f.verts}:
        v.co = Vector(tf_piv) + rm_tf @ (v.co - Vector(tf_piv))
    b.add_box(-0.10, 0.10, -0.32, -0.12, 7.06, 7.82, mr["galvanized_steel"], mat_idx=0, rot_euler=tf_rot, pivot=tf_piv, bevel_w=0.0)
    b.add_tube([(0.0, -0.15, 6.52), (0.0, -0.42, 6.96)], radius=0.022, segs=6, uv_rect=mr["galvanized_steel"], mat_idx=0)

    coil_rot = Euler((0.0, math.radians(2.1), 0.0), "XYZ")
    coil_piv = (0.0, -0.17, 4.35)
    coil = [tuple(Vector(coil_piv) + coil_rot.to_matrix() @ Vector((0.11 * math.cos(2 * math.pi * k / 14), -0.025, 0.12 * math.sin(2 * math.pi * k / 14))))
            for k in range(14)]
    b.add_tube(coil, radius=0.019, segs=8, uv_rect=mr["cast_iron_tire_rubber"], mat_idx=0, closed_loop=True)
    b.add_box(-0.14, 0.14, -0.20, -0.13, 4.20, 4.50, mr["galvanized_steel"], mat_idx=0, rot_euler=coil_rot, pivot=coil_piv, bevel_w=0.0)
    for clamp_z in (4.24, 4.46):
        b.add_lathe([(0.165, clamp_z - 0.022), (0.192, clamp_z - 0.022), (0.192, clamp_z + 0.022), (0.165, clamp_z + 0.022)],
                    segs=8, center_xy=(0.0, 0.0), uv_rect=mr["galvanized_steel"], mat_idx=0, smooth=False)

    ob = b.to_object("SM_Prop_MeralcoPole_10m_V3", [mats["microprops"], mats["trim_2026"], mats["manila_decals_v3"]])
    finalize_v3_mesh(ob, apply_bevel=True, tier="TRIM", apply_weighted_normals=True, generate_lightmap_uv=False,
                     keep_sharp_for_thin_blades=True, sharp_angle_deg=44.0)
    # V8.1 P1 FIX (#309/#310): SH_Env_MeshDecal.shader:162 multiplies `tex.rgb * _BaseColor.rgb * input.color.rgb`!
    # Overwrite vertex color `Col` to PURE WHITE `(1.0, 1.0, 1.0, 1.0)` on 100% of `M_BRANCH_ManilaDecals_V3` flyer faces
    # so warm cream/red/teal Manila flyers render true-color instead of dark purple-indigo!
    me = ob.data
    col_attr = me.color_attributes.get("Col")
    assert col_attr is not None, "Missing Col vertex color attribute on MeralcoPole!"
    flyer_slots = {idx for idx, m in enumerate(me.materials) if m and "ManilaDecals" in m.name}
    assert flyer_slots, "Missing M_BRANCH_ManilaDecals_V3 slot on MeralcoPole!"
    n_loops = len(me.loops)
    raw_col = [0.0] * (n_loops * 4)
    col_attr.data.foreach_get("color", raw_col)
    flyer_loops = 0
    for poly in me.polygons:
        if poly.material_index in flyer_slots:
            for li in poly.loop_indices:
                base = li * 4
                raw_col[base + 0] = 1.0
                raw_col[base + 1] = 1.0
                raw_col[base + 2] = 1.0
                raw_col[base + 3] = 1.0
                flyer_loops += 1
    assert flyer_loops > 0, "Zero flyer loops found on MeralcoPole!"
    col_attr.data.foreach_set("color", raw_col)
    # Verify round-trip readback == exact (1, 1, 1, 1) on 100% of flyer loops!
    chk_col = [0.0] * (n_loops * 4)
    col_attr.data.foreach_get("color", chk_col)
    for poly in me.polygons:
        if poly.material_index in flyer_slots:
            for li in poly.loop_indices:
                b4 = chk_col[li * 4:li * 4 + 4]
                assert all(abs(c - 1.0) < 1e-4 for c in b4), f"Non-white flyer vertex color: {b4}"
    me.update()
    _build_box_projected_uv2(ob)

    ucx = add_ucx_box("SM_Prop_MeralcoPole_10m_V3", 1, -0.22, 0.22, -0.22, 0.22, 0.0, 10.0)
    rep = audit_buried_ao_and_geometry(ob, allow_open_mesh=True)
    rep["flyer_white_loops_verified"] = flyer_loops
    fbx_path = os.path.join(PROPS_V3_DIR, "SM_Prop_MeralcoPole_10m_V3.fbx")
    rep["fbx_kb"] = export_fbx_v3([ob, ucx], fbx_path, save_blend_name="SM_Prop_MeralcoPole_10m_V3.blend")
    rep["fbx_path"] = fbx_path
    return rep


# =============================================================================
# 3. FoliageVista_V3/SM_Vista_2026_LRT1_Train_2Car_V3.fbx (Sculpted LRT-1 Train!)
# =============================================================================
def build_vista_2026_lrt1_train_v8():
    """
    Upgrade boxy 268t LRT-1 blockout -> sculpted ~1,750t Manila LRT-1 Generation-4 2-car train
    (24.0 m L x 2.65 m W x 3.60 m H + scissor pantograph to 4.25m, 1 material M_BRANCH_Vista_DualEra_V3 -> 0 extra SetPass!).
    """
    reset_scene()
    mats = get_standard_v3_materials()
    mat = mats["vista_dual_era_v3"]

    # Verified sub-rects on T_Vista_DualEra_Manila_V3_BC.png (clean livery stripes ONLY — ZERO mirrored text on roof/sides!)
    UV_LRT_STRIPE = pad_rect((0.74, 0.515, 0.98, 0.625), 0.005)  # clean blue/yellow/red Manila LRT-1 lower livery band
    UV_LRT_UPPER  = pad_rect((0.74, 0.565, 0.98, 0.625), 0.005)  # crisp royal transit blue upper carbody shell
    UV_DARK_GLASS = pad_rect((0.03, 0.79, 0.22, 0.97), 0.006)    # deep reflective tinted glass
    UV_ROOF_GREY  = pad_rect((0.04, 0.53, 0.64, 0.72), 0.010)    # clean matte transit grey roof shell
    UV_STEEL_DARK = pad_rect((0.78, 0.02, 0.98, 0.11), 0.005)    # steel bogies, skirts, pantograph
    UV_CAB_ACCENT = pad_rect((0.78, 0.14, 0.98, 0.22), 0.005)    # warm red Manila LRT-1 nose accent
    UV_HEADLIGHT  = pad_rect((0.78, 0.78, 0.96, 0.96), 0.010)    # bright LED headlight pods

    b = HeroMeshBuilder()

    for car_idx, y_off in enumerate((-6.18, 6.18)):
        cab_dir = -1.0 if car_idx == 0 else 1.0
        y_len = 5.78

        # 1. Sculpted 9-station rounded aerodynamic carbody profile (sleek raked cab nose + smooth rounded roof crown!)
        stations = [
            (-y_len,        0.84, 0.52, 2.74, 0.14 if cab_dir < 0 else 0.0),
            (-y_len + 0.34, 0.94, 0.48, 3.06, 0.06 if cab_dir < 0 else 0.0),
            (-y_len + 0.85, 0.99, 0.45, 3.28, 0.0),
            (-y_len + 1.55, 1.00, 0.45, 3.34, 0.0),
            (0.0,           1.00, 0.45, 3.34, 0.0),
            ( y_len - 1.55, 1.00, 0.45, 3.34, 0.0),
            ( y_len - 0.85, 0.99, 0.45, 3.28, 0.0),
            ( y_len - 0.34, 0.94, 0.48, 3.06, 0.06 if cab_dir > 0 else 0.0),
            ( y_len,        0.84, 0.52, 2.74, 0.14 if cab_dir > 0 else 0.0),
        ]
        rings = []
        for (dy, w_mul, z_bot, z_top, nose_lift) in stations:
            w = 1.325 * w_mul
            zb = z_bot + nose_lift
            rings.append([
                (-w * 0.88, y_off + dy, zb),
                (-w,        y_off + dy, zb + 0.32),
                (-w,        y_off + dy, z_top - 0.34),
                (-w * 0.90, y_off + dy, z_top - 0.10),
                (-w * 0.64, y_off + dy, z_top),
                ( w * 0.64, y_off + dy, z_top),
                ( w * 0.90, y_off + dy, z_top - 0.10),
                ( w,        y_off + dy, z_top - 0.34),
                ( w,        y_off + dy, zb + 0.32),
                ( w * 0.88, y_off + dy, zb),
            ])
        cf = b.add_loft(rings, UV_ROOF_GREY, grime=0.0, smooth=True, uv_mode="planar", bevel_w=0.0)
        # Clean directional UV assignment: side livery stripes on sides, matte grey on roof, clean blue on cab noses!
        b._map_faces_fit_bounds([f for f in cf if abs(f.normal.x) > 0.78], UV_LRT_STRIPE, axis_u="y", axis_v="z")
        b._map_faces_fit_bounds([f for f in cf if abs(f.normal.y) > 0.55 and f.normal.z < 0.45], UV_LRT_UPPER, axis_u="x", axis_v="z")

        # 2. Recessed dark-tinted passenger window ribbon + 3 vertical double-door frames per side (0 coplanar overlap!)
        for sx in (-1.0, 1.0):
            # Straddle outer wall cleanly (`1.285..1.346`, strictly non-coplanar w/ carbody `1.325`!)
            xa, xb = (min(sx * 1.285, sx * 1.346), max(sx * 1.285, sx * 1.346))
            fxa, fxb = (min(sx * 1.348, sx * 1.368), max(sx * 1.348, sx * 1.368))
            for wy0, wy1 in ((-4.65, -3.55), (-1.95, -0.75), (0.75, 1.95), (3.55, 4.65)):
                b.add_box(xa, xb, y_off + wy0, y_off + wy1, 1.62, 2.66, UV_DARK_GLASS, grime=0.0, bevel_w=0.0)
                # Window sill frame bar strictly below glass (`Z=1.55..1.612`) and proud (`1.348..1.368`)!
                b.add_box(fxa, fxb, y_off + wy0 - 0.04, y_off + wy1 + 0.04, 1.55, 1.612, UV_STEEL_DARK, grime=0.0, bevel_w=0.0)
            for dy_c in (-2.75, 0.0, 2.75):
                # Sliding double-door glazing + proud center parting seam (`1.348..1.366`, 0 shared planes!)
                b.add_box(xa, xb, y_off + dy_c - 0.56, y_off + dy_c + 0.56, 0.94, 2.68, UV_DARK_GLASS, grime=0.0, bevel_w=0.0)
                b.add_box(fxa, fxb, y_off + dy_c - 0.024, y_off + dy_c + 0.024, 0.90, 2.72, UV_STEEL_DARK, grime=0.0, bevel_w=0.0)
            # Lower longitudinal stainless rubbing rail (`Z=0.81..0.89`, clear of doors `0.94`!)
            b.add_box(min(sx * 1.29, sx * 1.358), max(sx * 1.29, sx * 1.358),
                      y_off - 4.88, y_off + 4.88, 0.81, 0.89, UV_STEEL_DARK, grime=0.0, bevel_w=0.0)

        # 3. Sculpted Aerodynamic Cab Nose (staggered Y offsets -> ZERO coplanar faces!)
        y_nose = y_off + cab_dir * y_len
        # Wraparound raked dark cab windshield visor (`Z = 1.72..2.64`)
        y_w0, y_w1 = sorted((y_nose - cab_dir * 0.56, y_nose + cab_dir * 0.04))
        b.add_box(-1.00, 1.00, y_w0, y_w1, 1.72, 2.64, UV_DARK_GLASS, grime=0.0, bevel_w=0.0)
        # Upper LED destination brow bar (`Z = 2.68..2.90`, `4cm` clear of windshield!)
        y_b0, y_b1 = sorted((y_nose - cab_dir * 0.52, y_nose + cab_dir * 0.06))
        b.add_box(-0.76, 0.76, y_b0, y_b1, 2.68, 2.90, UV_STEEL_DARK, grime=0.0, bevel_w=0.0)
        # Twin glowing LED headlight pods (`Z = 1.18..1.40`) + red lower accent strip (`Z = 0.96..1.12`)
        y_h0, y_h1 = sorted((y_nose - cab_dir * 0.18, y_nose + cab_dir * 0.07))
        for hx_l in (-0.72, 0.72):
            b.add_box(hx_l - 0.16, hx_l + 0.16, y_h0, y_h1, 1.18, 1.40, UV_HEADLIGHT, grime=0.0, bevel_w=0.0)
        y_a0, y_a1 = sorted((y_nose - cab_dir * 0.16, y_nose + cab_dir * 0.08))
        b.add_box(-0.92, 0.92, y_a0, y_a1, 0.96, 1.12, UV_CAB_ACCENT, grime=0.0, bevel_w=0.0)
        # Under-nose tapered steel cowcatcher bumper skirt (`Z = 0.34..0.72`) + front Scharfenberg coupler box
        y_s0, y_s1 = sorted((y_nose - cab_dir * 0.26, y_nose + cab_dir * 0.09))
        b.add_box(-0.98, 0.98, y_s0, y_s1, 0.34, 0.72, UV_STEEL_DARK, grime=0.0, bevel_w=0.0)
        y_c0, y_c1 = sorted((y_nose + cab_dir * 0.04, y_nose + cab_dir * 0.26))
        b.add_box(-0.22, 0.22, y_c0, y_c1, 0.56, 0.80, UV_STEEL_DARK, grime=0.0, bevel_w=0.0)

        # 4. Sculpted Dual Roof HVAC Pods + Longitudinal Roof Fairing Shrouds (`Z = 3.24..3.63m`, 0 coplanar Z!)
        for hy_c in (-2.55, 2.55):
            b.add_box(-0.78, 0.78, y_off + hy_c - 1.38, y_off + hy_c + 1.38, 3.26, 3.57, UV_ROOF_GREY, grime=0.0, bevel_w=0.0)
            b.add_box(-0.62, 0.62, y_off + hy_c - 1.12, y_off + hy_c + 1.12, 3.54, 3.63, UV_STEEL_DARK, grime=0.0, bevel_w=0.0)
        for sx in (-0.89, 0.89):
            b.add_box(sx - 0.05, sx + 0.05, y_off - 4.45, y_off + 4.45, 3.22, 3.44, UV_ROOF_GREY, grime=0.0, bevel_w=0.0)

        # 5. Sculpted Wheelset Bogies (2 per car) + Axle Boxes + Under-Car Inverter Equipment Cabinets!
        for by_c in (-3.65, 3.65):
            b.add_box(-1.00, 1.00, y_off + by_c - 1.24, y_off + by_c + 1.24, 0.24, 0.54, UV_STEEL_DARK, grime=0.0, bevel_w=0.0)
            for wy_b in (-0.84, 0.84):
                for sx in (-0.86, 0.86):
                    b.add_lathe([(0.0, sx - 0.08), (0.34, sx - 0.08), (0.34, sx + 0.08), (0.0, sx + 0.08)],
                                segs=10, center_xy=(y_off + by_c + wy_b, 0.34), uv_rect=UV_STEEL_DARK,
                                grime=0.0, smooth=False, axis="X")
                    b.add_box(min(sx * 1.12, sx * 1.24), max(sx * 1.12, sx * 1.24),
                              y_off + by_c + wy_b - 0.16, y_off + by_c + wy_b + 0.16, 0.22, 0.46, UV_ROOF_GREY, grime=0.0, bevel_w=0.0)
        b.add_box(-0.94, 0.94, y_off - 1.85, y_off + 1.85, 0.26, 0.52, UV_STEEL_DARK, grime=0.0, bevel_w=0.0)

    # 6. Solid Articulated Pleated Accordion Gangway Bellows Connecting Car 1 & Car 2 (0 floating ribs!)
    b.add_box(-0.94, 0.94, -0.58, 0.58, 0.64, 3.04, UV_STEEL_DARK, grime=0.0, bevel_w=0.0)
    for ri in range(5):
        gy0 = -0.46 + ri * 0.20
        gy1 = gy0 + 0.12
        w_b = 1.10 if (ri % 2 == 0) else 1.02
        h_b = 3.16 if (ri % 2 == 0) else 3.10
        b.add_box(-w_b, w_b, gy0, gy1, 0.60, h_b, UV_STEEL_DARK, grime=0.0, bevel_w=0.0)

    # 7. Fully Connected Diamond Scissor Pantograph + Roof Insulator Frame (`Z = 3.28..4.28m`, 0 floating parts, 0 coplanar!)
    b.add_box(-0.66, 0.66, -1.65, -0.35, 3.26, 3.43, UV_STEEL_DARK, grime=0.0, bevel_w=0.0)
    for px_i in (-0.52, 0.52):
        for py_i in (-1.50, -0.50):
            b.add_lathe([(0.0, 3.41), (0.06, 3.41), (0.05, 3.59), (0.0, 3.59)], segs=6,
                        center_xy=(px_i, py_i), uv_rect=UV_ROOF_GREY, grime=0.0)
    # Crossbar connecting insulators to scissor arms (`Z = 3.49..3.56` -> strictly inside `3.41..3.59`, 0 coplanar!)
    b.add_box(-0.56, 0.56, -0.74, -0.62, 3.49, 3.56, UV_STEEL_DARK, grime=0.0, bevel_w=0.0)
    # Twin articulated scissor pantograph arms reaching solidly INTO collector head (`Z=4.25`)!
    for sx in (-0.36, 0.36):
        b.add_tube([(sx, -0.68, 3.53), (sx * 0.74, -1.68, 3.92), (sx * 0.52, -0.82, 4.25)],
                   radius=0.027, segs=6, uv_rect=UV_STEEL_DARK)
        # Rigid link bridging front & rear collector bow bars (`r=0.017, Z=4.255` -> 0 coplanar faces!)
        b.add_tube([(sx * 0.52, -0.80, 4.255), (sx * 0.52, -0.98, 4.255)], radius=0.017, segs=6, uv_rect=UV_STEEL_DARK)
    b.add_tube([(-0.82, -0.82, 4.235), (-0.64, -0.82, 4.285), (0.64, -0.82, 4.285), (0.82, -0.82, 4.235)],
               radius=0.032, segs=6, uv_rect=UV_STEEL_DARK)
    b.add_tube([(-0.64, -0.96, 4.262), (0.64, -0.96, 4.262)], radius=0.024, segs=6, uv_rect=UV_STEEL_DARK)

    ob = b.to_object("SM_Vista_2026_LRT1_Train_2Car_V3", [mat])
    finalize_v3_mesh(ob, apply_bevel=False, tier="NONE", apply_weighted_normals=True,
                     generate_lightmap_uv=False, keep_sharp_for_thin_blades=True, sharp_angle_deg=44.0)
    _build_box_projected_uv2(ob)

    rep = audit_buried_ao_and_geometry(ob, allow_open_mesh=True)
    fbx_path = os.path.join(FOLIAGE_VISTA_V3_DIR, "SM_Vista_2026_LRT1_Train_2Car_V3.fbx")
    rep["fbx_kb"] = export_fbx_v3([ob], fbx_path, save_blend_name="SM_Vista_2026_LRT1_Train_2Car_V3.blend")
    rep["fbx_path"] = fbx_path
    return rep


# =============================================================================
# 4. Props_V3/SM_Prop_1896_CargoCrateStack_0p85m_V8.fbx (Replaces AHell 12t Cube!)
#    EXACT bounds: 1.36m W x 1.16m D x 0.85m H, bottom-center pivot (0,0,0)!
# =============================================================================
def build_1896_cargo_crate_stack_v8(uvc):
    reset_scene()
    mats = get_standard_v3_materials()
    tb = _tb1896(uvc)
    mr = _mr(uvc)
    b = HeroMeshBuilder()

    # Primary 1896 Escolta colonial timber shipping crate (`X=-0.68..+0.26` = 0.94m, `Y=-0.56..+0.24` = 0.80m, `Z=0.00..0.82m`)
    cx0, cx1, cy0, cy1, cz1 = -0.68, 0.24, -0.56, 0.24, 0.81
    # Recessed inner wooden plank core
    b.add_box(cx0 + 0.035, cx1 - 0.035, cy0 + 0.035, cy1 - 0.035, 0.03, cz1 - 0.03,
              tb["narra"], mat_idx=0, grime=0.95, bevel_w=0.0)
    # 4 vertical corner frame posts + inset horizontal perimeter wooden rails (0 coplanar corner overlap!)
    fw = 0.09
    for px in (cx0, cx1 - fw):
        for py in (cy0, cy1 - fw):
            b.add_box(px, px + fw, py, py + fw, 0.00, cz1, mr["crate_wood_1896"], mat_idx=1, grime=0.9, bevel_w=0.45)
    for pz0, pz1 in ((0.006, 0.084), (cz1 - 0.084, cz1 - 0.006)):
        b.add_box(cx0 + fw + 0.002, cx1 - fw - 0.002, cy0 + 0.005, cy0 + 0.062, pz0, pz1, mr["crate_wood_1896"], mat_idx=1, grime=0.8, bevel_w=0.30)
        b.add_box(cx0 + fw + 0.002, cx1 - fw - 0.002, cy1 - 0.062, cy1 - 0.005, pz0, pz1, mr["crate_wood_1896"], mat_idx=1, grime=0.8, bevel_w=0.30)
        b.add_box(cx0 + 0.005, cx0 + 0.062, cy0 + fw + 0.002, cy1 - fw - 0.002, pz0, pz1, mr["crate_wood_1896"], mat_idx=1, grime=0.8, bevel_w=0.30)
        b.add_box(cx1 - 0.062, cx1 - 0.005, cy0 + fw + 0.002, cy1 - fw - 0.002, pz0, pz1, mr["crate_wood_1896"], mat_idx=1, grime=0.8, bevel_w=0.30)
    # Top slatted lid planks + diagonal side timber brace + forged iron corner straps!
    for li in range(4):
        ly0 = cy0 + 0.05 + li * 0.175
        b.add_box(cx0 + 0.02, cx1 - 0.02, ly0, ly0 + 0.155, cz1 - 0.012, cz1 + 0.032, tb["narra"], mat_idx=0, grime=0.4, bevel_w=0.30)
    b.add_box(cx0 + 0.09, cx1 - 0.09, cy0 - 0.016, cy0 + 0.022, 0.36, 0.44, mr["crate_wood_1896"], mat_idx=1,
              rot_euler=Euler((0.0, math.radians(34.0), 0.0), "XYZ"), pivot=(0.5 * (cx0 + cx1), cy0 + 0.003, 0.40), bevel_w=0.0)
    # Forged dark wrought-iron binding corner straps
    for pz in (0.095, cz1 - 0.115):
        b.add_box(cx0 - 0.010, cx1 + 0.010, cy0 - 0.010, cy1 + 0.010, pz, pz + 0.032, mr["cast_iron_tire_rubber"], mat_idx=1, grime=0.5, bevel_w=0.0)

    # Secondary slightly canted merchant crate tucked cleanly East of primary crate (`X=+0.26..+0.68` -> 0 Z=0 overlap!)
    c2_rot = Euler((0.0, 0.0, math.radians(-5.0)), "XYZ")
    c2_piv = (0.47, 0.24, 0.27)
    b.add_box(0.26, 0.67, -0.02, 0.52, 0.00, 0.54, mr["crate_wood_1896"], mat_idx=1, grime=0.95, rot_euler=c2_rot, pivot=c2_piv, bevel_w=0.45)
    b.add_box(0.25, 0.68, -0.03, 0.53, 0.44, 0.475, mr["cast_iron_tire_rubber"], mat_idx=1, grime=0.4, rot_euler=c2_rot, pivot=c2_piv, bevel_w=0.0)

    # Plump sculpted tied burlap abaca/rice sack resting across secondary crate + small coopered supply keg tucked in front!
    sack_prof = [
        (0.0,  -0.30), (0.08, -0.28), (0.14, -0.22), (0.17, -0.10),
        (0.18,  0.00), (0.17,  0.12), (0.13,  0.22), (0.06,  0.27), (0.0, 0.29),
    ]
    sf1 = b.add_lathe(sack_prof, segs=12, center_xy=(0.24, 0.66), uv_rect=tb["stucco_peel"], mat_idx=0, grime=0.4, smooth=True, axis="X")
    # Squash slightly into authentic resting sack silhouette (`Z_max <= 0.848m`!)
    for v in {v for f in sf1 for v in f.verts}:
        v.co.x += 0.36
        v.co.z = 0.54 + (v.co.z - 0.54) * 0.72
        if v.co.z > 0.848:
            v.co.z = 0.848
    # Small coopered timber keg tucked at SE corner (`X=+0.44, Y=-0.34, Z=0..0.52m`)
    keg_prof = [(0.0, 0.0), (0.19, 0.0), (0.22, 0.16), (0.225, 0.26), (0.22, 0.36), (0.19, 0.52), (0.0, 0.52)]
    b.add_lathe(keg_prof, segs=14, center_xy=(0.45, -0.34), uv_rect=mr["oak_barrel_staves"], mat_idx=1, grime=0.9, smooth=True)
    for hz_k in (0.10, 0.42):
        b.add_lathe([(0.205, hz_k - 0.015), (0.228, hz_k - 0.015), (0.228, hz_k + 0.015), (0.205, hz_k + 0.015)],
                    segs=14, center_xy=(0.45, -0.34), uv_rect=mr["cast_iron_tire_rubber"], mat_idx=1, grime=0.5, smooth=False)

    ob = b.to_object("SM_Prop_1896_CargoCrateStack_0p85m_V8", [mats["trim_1896"], mats["microprops"]])
    finalize_v3_mesh(ob, apply_bevel=True, tier="TRIM", apply_weighted_normals=True, generate_lightmap_uv=False,
                     keep_sharp_for_thin_blades=True, sharp_angle_deg=44.0)
    _build_box_projected_uv2(ob)

    ucx = add_ucx_box("SM_Prop_1896_CargoCrateStack_0p85m_V8", 1, -0.68, 0.68, -0.58, 0.58, 0.0, 0.85)
    rep = audit_buried_ao_and_geometry(ob, allow_open_mesh=True)
    assert rep["z_min_max"][1] <= 0.855, f"CargoCrateStack too tall: {rep['z_min_max']}"
    fbx_path = os.path.join(PROPS_V3_DIR, "SM_Prop_1896_CargoCrateStack_0p85m_V8.fbx")
    rep["fbx_kb"] = export_fbx_v3([ob, ucx], fbx_path, save_blend_name="SM_Prop_1896_CargoCrateStack_0p85m_V8.blend")
    rep["fbx_path"] = fbx_path
    return rep


# =============================================================================
# 5. Props_V3/SM_Prop_2026_SwitchgearBox_0p85m_V8.fbx (Replaces BHell 12t Cube!)
#    EXACT bounds: 1.16m W x 1.16m D x 0.85m H, bottom-center pivot (0,0,0)!
# =============================================================================
def build_2026_switchgear_box_v8(uvc):
    reset_scene()
    mats = get_standard_v3_materials()
    tb2026 = _tb2026(uvc)
    mr = _mr(uvc)
    b = HeroMeshBuilder()

    # 1. Chamfered poured-concrete utility equipment pad (`1.16 x 1.16 x 0.11m`)
    b.add_box(-0.58, 0.58, -0.58, 0.58, 0.00, 0.11, (0, 0, 1, 1), mat_idx=0, grime=1.0, world_tile=True, tile_scale=1.6, bevel_w=0.50)
    # Manila yellow-black base hazard trim skirt (`Z = 0.11..0.18m`)
    b.add_box(-0.52, 0.52, -0.50, 0.50, 0.11, 0.18, tb2026["curb_yb"], mat_idx=1, grime=0.7, bevel_w=0.0)

    # 2. Main Meralco/LRT galvanized industrial steel switchgear cabinet (`X=-0.50..+0.50`, `Y=-0.46..+0.46`, `Z=0.18..0.81m`)
    b.add_box(-0.50, 0.50, -0.46, 0.46, 0.18, 0.80, mr["galvanized_steel"], mat_idx=2, grime=0.5, bevel_w=0.55)
    # Overhanging sloped steel rain-hood canopy (`Z = 0.80..0.850m` EXACT!)
    hood_r0 = [(-0.54, -0.51, 0.795), (0.54, -0.51, 0.795), (0.54, 0.51, 0.815), (-0.54, 0.51, 0.815)]
    hood_r1 = [(-0.53, -0.49, 0.830), (0.53, -0.49, 0.830), (0.53, 0.49, 0.850), (-0.53, 0.49, 0.850)]
    b.add_loft([hood_r0, hood_r1], tb2026["truss_steel"], mat_idx=1, grime=0.2, cap_start=True, cap_end=True, smooth=False, bevel_w=0.0)

    # 3. Twin recessed access cabinet doors + latch handles + hinges on BOTH front (-Y) and back (+Y)
    for sy in (-1.0, 1.0):
        ya = sy * 0.46
        yb = sy * 0.482
        y0, y1 = min(ya, yb), max(ya, yb)
        for sx in (-1.0, 1.0):
            dx0, dx1 = (0.03, 0.44) if sx > 0 else (-0.44, -0.03)
            b.add_box(dx0, dx1, y0, y1, 0.22, 0.76, mr["brushed_stainless"], mat_idx=2, grime=0.3, bevel_w=0.25)
            # Chrome T-latch handle near center seam
            hx_l = sx * 0.08
            b.add_box(hx_l - 0.025, hx_l + 0.025, min(sy * 0.48, sy * 0.505), max(sy * 0.48, sy * 0.505),
                      0.46, 0.56, mr["cast_iron_tire_rubber"], mat_idx=2, grime=0.2, bevel_w=0.0)
            # 4 recessed cooling louver ribs per door
            for lz in (0.28, 0.33, 0.38, 0.66):
                b.add_box(dx0 + 0.06, dx1 - 0.06, min(sy * 0.48, sy * 0.495), max(sy * 0.48, sy * 0.495),
                          lz, lz + 0.022, mr["cast_iron_tire_rubber"], mat_idx=2, grime=0.3, bevel_w=0.0)

    # 4. Side steel electrical conduit riser pipes + junction box curving into concrete plinth!
    b.add_box(0.49, 0.55, -0.22, 0.22, 0.44, 0.64, mr["window_ac_housing"], mat_idx=2, grime=0.3, bevel_w=0.25)
    for cy_p in (-0.12, 0.12):
        b.add_tube([(0.52, cy_p, 0.46), (0.555, cy_p, 0.42), (0.555, cy_p, 0.10)],
                   radius=0.022, segs=8, uv_rect=mr["cast_iron_tire_rubber"], mat_idx=2)
    # Opposite side voltage warning plate + ventilation grille
    b.add_box(-0.52, -0.49, -0.28, 0.28, 0.32, 0.68, mr["window_ac_housing"], mat_idx=2, grime=0.4, bevel_w=0.0)
    b.add_box(-0.528, -0.515, -0.14, 0.14, 0.54, 0.64, mr["plastic_golden_yellow"], mat_idx=2, grime=0.1, bevel_w=0.0)

    ob = b.to_object("SM_Prop_2026_SwitchgearBox_0p85m_V8", [mats["tile_raw_concrete"], mats["trim_2026"], mats["microprops"]])
    finalize_v3_mesh(ob, apply_bevel=True, tier="TRIM", apply_weighted_normals=True, generate_lightmap_uv=False,
                     keep_sharp_for_thin_blades=True, sharp_angle_deg=44.0)
    _build_box_projected_uv2(ob)

    ucx = add_ucx_box("SM_Prop_2026_SwitchgearBox_0p85m_V8", 1, -0.58, 0.58, -0.58, 0.58, 0.0, 0.85)
    rep = audit_buried_ao_and_geometry(ob, allow_open_mesh=True)
    assert rep["z_min_max"][1] <= 0.855, f"SwitchgearBox too tall: {rep['z_min_max']}"
    fbx_path = os.path.join(PROPS_V3_DIR, "SM_Prop_2026_SwitchgearBox_0p85m_V8.fbx")
    rep["fbx_kb"] = export_fbx_v3([ob, ucx], fbx_path, save_blend_name="SM_Prop_2026_SwitchgearBox_0p85m_V8.blend")
    rep["fbx_path"] = fbx_path
    return rep


# =============================================================================
# 6. Props_V3/SM_2026_LRT1_RailBufferStop_V8.fbx (Replaces LRT Buffer 12t Cube!)
#    EXACT bounds: 3.40m W x 0.90m D x 1.20m H, bottom-center pivot (0,0,0)!
# =============================================================================
def build_2026_lrt1_rail_buffer_stop_v8(uvc):
    reset_scene()
    mats = get_standard_v3_materials()
    tb2026 = _tb2026(uvc)
    mr = _mr(uvc)
    b = HeroMeshBuilder()

    # 1. Heavy steel tie-plate rail clamp sleepers (`Z = 0.00..0.10m`) at standard rail spacing (`X = +-0.82m`)
    for sx in (-1.0, 1.0):
        rx = sx * 0.82
        b.add_box(rx - 0.16, rx + 0.16, -0.45, 0.45, 0.00, 0.10, mr["cast_iron_tire_rubber"], mat_idx=1, grime=0.8, bevel_w=0.35)
        # Angled heavy welded steel A-frame I-beam struts bracing the impact crossbeam!
        b.add_tube([(rx, -0.38, 0.08), (rx, -0.04, 0.94)], radius=0.075, segs=6, uv_rect=tb2026["truss_steel"], mat_idx=0)
        b.add_tube([(rx,  0.38, 0.08), (rx,  0.04, 0.94)], radius=0.075, segs=6, uv_rect=tb2026["truss_steel"], mat_idx=0)
        # Mid horizontal cross-brace + bolted gusset plates
        b.add_box(rx - 0.09, rx + 0.09, -0.26, 0.26, 0.42, 0.52, tb2026["truss_steel"], mat_idx=0, grime=0.5, bevel_w=0.0)
    # Full-width lower steel tie girder connecting both rail shoes (`X = -1.55..+1.55`)
    b.add_box(-1.56, 1.56, -0.14, 0.14, 0.04, 0.18, tb2026["truss_steel"], mat_idx=0, grime=0.7, bevel_w=0.35)
    # Outer diagonal wing braces supporting full 3.40m beam width
    for sx in (-1.0, 1.0):
        b.add_tube([(sx * 1.48, 0.0, 0.14), (sx * 1.32, 0.0, 0.88)], radius=0.055, segs=6, uv_rect=tb2026["truss_steel"], mat_idx=0)

    # 2. Massive horizontal Manila yellow-black hazard impact cross-beam (`3.40m W x 0.34m D x 0.38m H`, `Z = 0.72..1.10m`)
    b.add_box(-1.70, 1.70, -0.17, 0.17, 0.72, 1.10, tb2026["curb_yb"], mat_idx=0, grime=0.3, bevel_w=0.45)
    # Top & bottom steel flange caps on crossbeam
    for zf in (0.70, 1.09):
        b.add_box(-1.72, 1.72, -0.20, 0.20, zf, zf + 0.035, mr["cast_iron_tire_rubber"], mat_idx=1, grime=0.4, bevel_w=0.0)

    # 3. Twin heavy circular spring-loaded hydraulic railway shock buffer heads (`X = +-0.82m`, projecting both -Y/+Y)
    for sx in (-1.0, 1.0):
        rx = sx * 0.82
        for sy in (-1.0, 1.0):
            y_base = sy * 0.18
            y_tip = sy * 0.44
            prof = [
                (0.0,  y_base),
                (0.11, y_base),
                (0.10, y_base + sy * 0.14),
                (0.18, y_base + sy * 0.18),
                (0.19, y_tip),
                (0.0,  y_tip),
            ]
            if sy < 0:
                prof = list(reversed(prof))
            b.add_lathe(prof, segs=14, center_xy=(rx, 0.91), uv_rect=mr["cast_iron_tire_rubber"], mat_idx=1, grime=0.3, smooth=True, axis="Y")

    # 4. Central red railway end-of-track stop beacon lamp box (`Z = 1.12..1.20m` EXACT!)
    b.add_box(-0.18, 0.18, -0.10, 0.10, 1.12, 1.20, mr["plastic_crimson"], mat_idx=1, grime=0.1, bevel_w=0.25)

    ob = b.to_object("SM_2026_LRT1_RailBufferStop_V8", [mats["trim_2026"], mats["microprops"]])
    finalize_v3_mesh(ob, apply_bevel=True, tier="TRIM", apply_weighted_normals=True, generate_lightmap_uv=False,
                     keep_sharp_for_thin_blades=True, sharp_angle_deg=44.0)
    _build_box_projected_uv2(ob)

    ucx = add_ucx_box("SM_2026_LRT1_RailBufferStop_V8", 1, -1.70, 1.70, -0.45, 0.45, 0.0, 1.20)
    rep = audit_buried_ao_and_geometry(ob, allow_open_mesh=True)
    fbx_path = os.path.join(PROPS_V3_DIR, "SM_2026_LRT1_RailBufferStop_V8.fbx")
    rep["fbx_kb"] = export_fbx_v3([ob, ucx], fbx_path, save_blend_name="SM_2026_LRT1_RailBufferStop_V8.blend")
    rep["fbx_path"] = fbx_path
    return rep


# =============================================================================
# 7. Props_V3/SM_Prop_1896_GraniteBollard_V8.fbx (Replaces Escolta Post 12t Cube!)
#    EXACT bounds: 0.32m Ø x 0.88m H, bottom-center pivot (0,0,0)!
# =============================================================================
def build_1896_granite_bollard_v8(uvc):
    reset_scene()
    mats = get_standard_v3_materials()
    tb = _tb1896(uvc)
    mr = _mr(uvc)
    b = HeroMeshBuilder()

    # 1. Chamfered octagonal granite base plinth (`Z = 0.00..0.22m`, `R = 0.16m` -> `0.32m Ø`)
    plinth_prof = [(0.0, 0.0), (0.160, 0.0), (0.160, 0.155), (0.145, 0.195), (0.128, 0.220), (0.0, 0.220)]
    b.add_lathe(plinth_prof, segs=8, center_xy=(0.0, 0.0), uv_rect=(0, 0, 1, 1),
                mat_idx=0, grime=1.0, smooth=False, world_tile=True, tile_scale=1.2)

    # 2. Smooth 16-segment gently tapering carved granite shaft + twin collar rings + domed cap (`Z = 0.20..0.880m` EXACT!)
    shaft_prof = [
        (0.0,   0.20),
        (0.124, 0.20),
        (0.118, 0.42),
        (0.112, 0.64),
        (0.124, 0.665),    # carved stone collar ring
        (0.124, 0.695),
        (0.106, 0.720),    # recessed neck groove
        (0.118, 0.745),    # dome shoulder fillet
        (0.114, 0.790),
        (0.095, 0.835),
        (0.058, 0.866),
        (0.000, 0.880),    # EXACT `0.880m` domed finial crown!
    ]
    b.add_lathe(shaft_prof, segs=16, center_xy=(0.0, 0.0), uv_rect=tb["stone"], mat_idx=1, grime=0.6, smooth=True)

    # 3. Forged dark wrought-iron chain-hitching collar band (`Z = 0.56..0.62m`) + twin side hanging iron rings!
    b.add_lathe([(0.115, 0.56), (0.128, 0.56), (0.128, 0.615), (0.115, 0.615)], segs=16, center_xy=(0.0, 0.0),
                uv_rect=mr["cast_iron_tire_rubber"], mat_idx=2, grime=0.4, smooth=False)
    for sx in (-1.0, 1.0):
        # Forged eye-bolt lug + hanging iron ring
        b.add_box(min(sx * 0.11, sx * 0.155), max(sx * 0.11, sx * 0.155), -0.022, 0.022, 0.57, 0.605,
                  mr["cast_iron_tire_rubber"], mat_idx=2, grime=0.3, bevel_w=0.0)
        ring_pts = [(sx * 0.152, 0.046 * math.cos(2 * math.pi * k / 10), 0.545 + 0.046 * math.sin(2 * math.pi * k / 10))
                    for k in range(10)]
        b.add_tube(ring_pts, radius=0.011, segs=6, uv_rect=mr["cast_iron_tire_rubber"], mat_idx=2, closed_loop=True)

    ob = b.to_object("SM_Prop_1896_GraniteBollard_V8", [mats["tile_piedra"], mats["trim_1896"], mats["microprops"]])
    finalize_v3_mesh(ob, apply_bevel=False, tier="NONE", apply_weighted_normals=True, generate_lightmap_uv=False,
                     keep_sharp_for_thin_blades=True, sharp_angle_deg=50.0)
    _build_box_projected_uv2(ob)

    ucx = add_ucx_cylinder("SM_Prop_1896_GraniteBollard_V8", 1, 0.0, 0.0, 0.0, 0.88, 0.16, segs=8)
    rep = audit_buried_ao_and_geometry(ob, allow_open_mesh=True)
    assert abs(rep["z_min_max"][1] - 0.88) <= 0.015, f"GraniteBollard height off: {rep['z_min_max']}"
    fbx_path = os.path.join(PROPS_V3_DIR, "SM_Prop_1896_GraniteBollard_V8.fbx")
    rep["fbx_kb"] = export_fbx_v3([ob, ucx], fbx_path, save_blend_name="SM_Prop_1896_GraniteBollard_V8.blend")
    rep["fbx_path"] = fbx_path
    return rep


def main():
    uvc = load_v3_uv_contract()
    results = [
        build_baroque_fountain_a_v8(uvc),
        build_meralco_pole_10m_v8(uvc),
        build_vista_2026_lrt1_train_v8(),
        build_1896_cargo_crate_stack_v8(uvc),
        build_2026_switchgear_box_v8(uvc),
        build_2026_lrt1_rail_buffer_stop_v8(uvc),
        build_1896_granite_bollard_v8(uvc),
    ]
    out_json = os.path.join(SCRIPTS_V3_DIR, "report_v8_hero_props_and_fountain.json")
    with open(out_json, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2)
    print(f"V8_HERO_PROPS_COMPLETE: {len(results)} FBXs -> {out_json}")
    for r in results:
        print(f"  {r['name']:42s} | {r['tris']:5d} tris | {r['fbx_kb']:6.1f} KB | dims={r['dims_xyz']} | errs={len(r['qa_errors'])}")


if __name__ == "__main__":
    main()
