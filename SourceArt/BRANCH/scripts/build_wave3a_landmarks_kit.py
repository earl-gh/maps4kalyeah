r"""
BRANCH Wave 3A (Part 1) — 5 Hero Manila Landmarks + 10 Full-World Modular Kit & Props.

Reuses our proven Wave 1B Blender 5.3.1 Contract A pipeline (clamp-safe 1-seg BEVEL +
Blender 5.3 Geometry Nodes NG_BRANCH_VColor + WEIGHTED_NORMAL + TRIANGULATE + UV0/UV1 +
1.2m Cycles OptiX AO packed into Col.A + <=32v UCX_*/smooth *_COL colliders + FBX LINEAR).

Outputs:
  Export/Landmarks/ (5):
    1. SM_Landmark_BaroqueChurch_Tower.fbx   (<3.5k tris)
    2. SM_Landmark_LRT1_CarriedoStation.fbx  (<3.2k tris, Royal Blue & Safety Yellow canopy)
    3. SM_Landmark_LRT1_PassbyTrain.fbx      (<=960 tris 3-car train for +9.5m track!)
    4. SM_Landmark_MidBoss_Oculus.fbx        (<2.5k tris, 8x8m octagonal cistern skylight rim)
    5. SM_Landmark_PatronCore.fbx            (<2.5k tris, Base Patron astrolabe shrine core)
  Export/Kit/ (10):
    6. SM_1896_RoofTerracotta_4m.fbx
    7. SM_2026_RoofGI_4m.fbx
    8. SM_Shutter_Rolap_3p5m.fbx             (3.5 x 0.5 x 2.8m destructible shutter!)
    9. SM_Cloister_Pier_2p4m.fbx             (2.4 x 2.4 x 4.5m 1896 twin of LRT Pier!)
   10. SM_Stair_Modular_4m.fbx               (4m W x 4m run x 2m rise + smooth *_COL ramp!)
   11. SM_Shop_SariSariBooth.fbx
   12. SM_Teleporter_TurnstileBooth.fbx
   13. SM_Prop_SodaCrateStack.fbx            (1.6 x 1.2 x 1.15m chest cover/breakable)
   14. SM_Prop_PalayokBreakable.fbx          (terracotta clay pot parkour breakable)
   15. SM_Zipline_Pylon.fbx                  (7.4m tall Manila catenary mast)
"""

import json
import math
import os
import sys
import time

import bmesh
import bpy
import numpy as np
from mathutils import Euler, Matrix, Vector

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, SCRIPT_DIR)
import build_vertical_slice_kit as klib  # noqa: E402

LANDMARKS_DIR = r"C:\Users\Jnorlynne\My project (2)\SourceArt\BRANCH\Export\Landmarks"
KIT_DIR = r"C:\Users\Jnorlynne\My project (2)\SourceArt\BRANCH\Export\Kit"
BLEND_DIR = r"C:\Users\Jnorlynne\My project (2)\SourceArt\BRANCH\Blends\Wave3A"
QA_DIR = r"C:\Users\Jnorlynne\My project (2)\SourceArt\BRANCH\QA\Wave3A"
BRAIN_DIR = r"C:\Users\Jnorlynne\.gemini\antigravity\brain\75987743-1a62-46ed-ae57-c6db09afb7bc"


def add_col_prism_yz(base_name, pts_yz, x0, x1):
    """Create a smooth non-convex *_COL ramp collider (e.g., PlayerClip smooth stair ramp!)."""
    cname = f"{base_name}_COL"
    me = bpy.data.meshes.new(cname)
    bm = bmesh.new()
    lv = [bm.verts.new((x0, y, z)) for y, z in pts_yz]
    rv = [bm.verts.new((x1, y, z)) for y, z in pts_yz]
    bm.faces.new(list(reversed(lv)))
    bm.faces.new(rv)
    n = len(pts_yz)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((lv[i], lv[j], rv[j], rv[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(cname, me)
    bpy.context.scene.collection.objects.link(ob)
    ob.display_type = "WIRE"
    ob.hide_render = True
    return ob


def add_oct_ring(b, r_in, r_out, z0, z1, band, tint=0.0, segs=8):
    """Add an octagonal segmented hollow ring (e.g., Mid-Boss Oculus, Patron Core halo)."""
    for i in range(segs):
        a0 = (2.0 * math.pi * i) / segs + math.pi / segs
        a1 = (2.0 * math.pi * (i + 1)) / segs + math.pi / segs
        p00 = (r_in * math.cos(a0), r_in * math.sin(a0))
        p01 = (r_out * math.cos(a0), r_out * math.sin(a0))
        p11 = (r_out * math.cos(a1), r_out * math.sin(a1))
        p10 = (r_in * math.cos(a1), r_in * math.sin(a1))
        # Build clean quad prism vertically from z0 to z1
        bot = [b.bm.verts.new((x, y, z0)) for x, y in (p00, p01, p11, p10)]
        top = [b.bm.verts.new((x, y, z1)) for x, y in (p00, p01, p11, p10)]
        faces = [
            b.bm.faces.new(list(reversed(bot))),
            b.bm.faces.new(top),
        ]
        for k in range(4):
            kn = (k + 1) % 4
            faces.append(b.bm.faces.new((bot[k], bot[kn], top[kn], top[k])))
        b._orient_outward(faces)
        b._apply_trim_uvs(faces, band, tint_zone=tint)


def add_lathe_solid(b, profile_rz, segs, band, tint=0.0, u_range=None, v_sub=(0.0, 1.0)):
    """Revolve a radial profile [(r, z), ...] around Z axis into a clean closed solid (domes, palayok, bells)."""
    rings = []
    for r, z in profile_rz:
        if r <= 1e-4:
            rings.append([b.bm.verts.new((0.0, 0.0, z))])
        else:
            ring = []
            for i in range(segs):
                a = 2.0 * math.pi * i / segs
                ring.append(b.bm.verts.new((r * math.cos(a), r * math.sin(a), z)))
            rings.append(ring)

    faces = []
    for ri in range(len(rings) - 1):
        r0, r1 = rings[ri], rings[ri + 1]
        if len(r0) == 1 and len(r1) > 1:
            for i in range(segs):
                faces.append(b.bm.faces.new((r0[0], r1[(i + 1) % segs], r1[i])))
        elif len(r0) > 1 and len(r1) == 1:
            for i in range(segs):
                faces.append(b.bm.faces.new((r0[i], r0[(i + 1) % segs], r1[0])))
        elif len(r0) > 1 and len(r1) > 1:
            for i in range(segs):
                j = (i + 1) % segs
                faces.append(b.bm.faces.new((r0[i], r0[j], r1[j], r1[i])))

    # Cap bottom/top if open
    if len(rings[0]) > 1:
        faces.append(b.bm.faces.new(list(reversed(rings[0]))))
    if len(rings[-1]) > 1:
        faces.append(b.bm.faces.new(rings[-1]))

    b._orient_outward(faces)
    b._apply_trim_uvs(faces, band, tint_zone=tint, u_range=u_range, v_sub=v_sub)
    return faces


# ===========================================================================
# GROUP 1 — 5 HERO LANDMARKS
# ===========================================================================
def build_landmark_baroque_church_tower():
    """1. SM_Landmark_BaroqueChurch_Tower (<3.5k tris, 1896 Intramuros Baroque bell tower skyline anchor)."""
    mat = klib.get_trim_material("M_BRANCH_Trim1896", "T_Trim_1896_Colonial_BC.png", "T_Trim_1896_Colonial_N.png")
    b = klib.KitMeshBuilder(klib.TRIM_1896)

    # Tier 1: Heavy tapered stone fortress plinth (6.4 x 6.4m base, Z 0.0..5.0m)
    b.add_box(-3.20, 3.20, -3.20, 3.20, 0.00, 1.40, "stone", tint=0.0)
    b.add_box(-2.95, 2.95, -2.95, 2.95, 1.40, 4.70, "stucco", tint=1.0)
    # 4 corner Baroque masonry buttresses (seated solidly inside shaft, inset 2cm vertically to avoid coplanar Z!)
    for sx in (-1, 1):
        for sy in (-1, 1):
            x0, x1 = (sx * 2.55, sx * 3.12) if sx > 0 else (sx * 3.12, sx * 2.55)
            y0, y1 = (sy * 2.55, sy * 3.12) if sy > 0 else (sy * 3.12, sy * 2.55)
            b.add_box(x0, x1, y0, y1, 1.42, 4.68, "stone", tint=0.0)
    # Molded Tier 1 Baroque cornice (Z 4.70..5.15)
    b.add_box(-3.28, 3.28, -3.28, 3.28, 4.70, 5.15, "cornice", tint=0.0)

    # Tier 2: Mid stone tower chamber w/ recessed Capiz rose-window accents (Z 5.15..9.20)
    b.add_box(-2.50, 2.50, -2.50, 2.50, 5.15, 8.85, "stucco", tint=1.0)
    for sx in (-1, 1):
        for sy in (-1, 1):
            x0, x1 = (sx * 2.15, sx * 2.68) if sx > 0 else (sx * 2.68, sx * 2.15)
            y0, y1 = (sy * 2.15, sy * 2.68) if sy > 0 else (sy * 2.68, sy * 2.15)
            b.add_box(x0, x1, y0, y1, 5.17, 8.83, "stone", tint=0.0)
    # Recessed capiz windows on all 4 facades (protruding cleanly 8cm from 2.50 wall)
    b.add_box(-0.75, 0.75, -2.58, -2.48, 6.20, 7.90, "capiz", tint=0.0)
    b.add_box(-0.75, 0.75, 2.48, 2.58, 6.20, 7.90, "capiz", tint=0.0)
    b.add_box(-2.58, -2.48, -0.75, 0.75, 6.20, 7.90, "capiz", tint=0.0)
    b.add_box(2.48, 2.58, -0.75, 0.75, 6.20, 7.90, "capiz", tint=0.0)
    b.add_box(-2.85, 2.85, -2.85, 2.85, 8.85, 9.25, "cornice", tint=0.0)

    # Tier 3: Open Octagonal Belfry Drum (8 stone pillars framing open bell chamber, Z 9.25..12.60)
    b.add_box(-2.15, 2.15, -2.15, 2.15, 9.25, 9.85, "stone", tint=0.0)  # belfry balustrade base
    for i in range(8):
        a = 2.0 * math.pi * i / 8.0 + math.pi / 8.0
        px, py = 1.85 * math.cos(a), 1.85 * math.sin(a)
        b.add_box(px - 0.28, px + 0.28, py - 0.28, py + 0.28, 9.85, 12.40, "stone", tint=0.0)
    # Hanging bronze bell suspended cleanly from upper arch beam inside belfry!
    b.add_box(-1.95, 1.95, -0.14, 0.14, 12.10, 12.38, "narra", tint=0.0)
    b.add_cylinder((0.0, 0.0, 11.45), (0.0, 0.0, 12.15), 0.10, 8, "iron", tint=0.0)
    add_lathe_solid(b, [(0.56, 10.65), (0.48, 10.95), (0.34, 11.40), (0.18, 11.65), (0.0, 11.72)],
                    segs=10, band="iron", tint=0.0)
    # Belfry cornice ring
    add_oct_ring(b, 1.45, 2.35, 12.40, 12.82, "cornice", tint=0.0, segs=8)

    # Tier 4: Iconic Terracotta Ribbed Baroque Dome + Lantern + Iron Cross (Z 12.82..17.60m!)
    add_lathe_solid(b, [
        (2.10, 12.80), (2.05, 13.45), (1.72, 14.25), (1.15, 14.95), (0.55, 15.35), (0.48, 15.85), (0.0, 16.05)
    ], segs=10, band="terracotta", tint=0.0)
    # Wrought-iron Baroque summit cross seated into dome apex
    b.add_box(-0.08, 0.08, -0.08, 0.08, 15.90, 17.55, "iron", tint=0.0)
    b.add_box(-0.56, 0.56, -0.07, 0.07, 16.78, 16.96, "iron", tint=0.0)

    ob = b.to_object("SM_Landmark_BaroqueChurch_Tower", mat)
    ucx = [
        klib.add_ucx_box("SM_Landmark_BaroqueChurch_Tower", 1, -3.20, 3.20, -3.20, 3.20, 0.0, 5.15),
        klib.add_ucx_box("SM_Landmark_BaroqueChurch_Tower", 2, -2.65, 2.65, -2.65, 2.65, 5.15, 12.80),
    ]
    klib.finalize_render_mesh(ob, bevel_width=0.032, ao_dist=1.4)
    return ob, ucx


def build_landmark_lrt1_carriedo_station():
    """2. SM_Landmark_LRT1_CarriedoStation (<3.2k tris, iconic 2026 Royal Blue & Safety Yellow LRT-1 canopy)."""
    mat = klib.get_trim_material("M_BRANCH_Trim2026", "T_Trim_2026_Manila_BC.png", "T_Trim_2026_Manila_N.png")
    b = klib.KitMeshBuilder(klib.TRIM_2026)

    # 4 heavy chamfered station support columns along Z (-6.5, +6.5) and X (-3.6, +3.6), height Z 0..4.85m
    # (Sits cleanly on +4.5m East Concourse or street; clears Z=4.5m canopy underside!)
    for sx in (-3.60, 3.60):
        for sy in (-6.20, 0.00, 6.20):
            b.add_box(sx - 0.34, sx + 0.34, sy - 0.34, sy + 0.34, 0.00, 0.55, "curb", tint=0.0)
            b.add_box(sx - 0.26, sx + 0.26, sy - 0.26, sy + 0.26, 0.55, 3.65, "concrete", tint=1.0)
            # Steel V-brace arms flaring upward to support cantilevered station canopy (Z 3.55..4.60)
            b.add_cylinder((sx, sy, 3.30), (sx * 0.72, sy, 4.48), 0.085, 8, "steel", tint=0.0)
            b.add_cylinder((sx, sy, 3.30), (sx * 1.18, sy, 4.48), 0.085, 8, "steel", tint=0.0)

    # Longitudinal steel canopy truss beams (Y: -7.6..+7.6)
    for sx in (-3.60, 3.60):
        b.add_box(sx - 0.16, sx + 0.16, -7.60, 7.60, 3.65, 4.10, "steel", tint=0.0)

    # Transverse steel roof rafters (6 frames overlapping solidly into truss beams below & roof above!)
    for sy in (-7.20, -4.32, -1.44, 1.44, 4.32, 7.20):
        b.add_box(-4.60, 4.60, sy - 0.10, sy + 0.10, 4.02, 4.50, "steel", tint=0.0)

    # Iconic pitched double-wing corrugated GI station canopy roof (Z 4.40..5.25m!)
    roof_xz = [(-4.85, 4.42), (-4.85, 4.56), (0.00, 5.26), (4.85, 4.56), (4.85, 4.42), (0.00, 5.10)]
    b.add_prism_xz(roof_xz, -7.80, 7.80, "gitin", tint=1.0)

    # Iconic Band 2 Royal Blue & Safety Yellow LRT-1 CARRIEDO wraparound fascia valances!
    for sx0, sx1 in ((-4.95, -4.68), (4.68, 4.95)):
        b.add_box(sx0, sx1, -7.82, 7.82, 3.88, 4.68, "lrtband", tint=0.0)
    for sy0, sy1 in ((-7.94, -7.68), (7.68, 7.94)):
        b.add_box(-4.88, 4.88, sy0, sy1, 3.92, 4.68, "lrtband", tint=0.0)

    ob = b.to_object("SM_Landmark_LRT1_CarriedoStation", mat)
    ucx = [
        klib.add_ucx_box("SM_Landmark_LRT1_CarriedoStation", 1, -4.0, -3.2, -6.6, 6.6, 0.0, 4.10),
        klib.add_ucx_box("SM_Landmark_LRT1_CarriedoStation", 2, 3.2, 4.0, -6.6, 6.6, 0.0, 4.10),
        klib.add_ucx_box("SM_Landmark_LRT1_CarriedoStation", 3, -4.95, 4.95, -7.9, 7.9, 3.90, 5.25),
    ]
    klib.finalize_render_mesh(ob, bevel_width=0.025, ao_dist=1.2)
    return ob, ucx


def build_landmark_lrt1_passby_train():
    """3. SM_Landmark_LRT1_PassbyTrain (<=960 tris! 3-car coupled Manila LRT-1 silhouette for X=+78m, Y=+9.5m)."""
    mat = klib.get_trim_material("M_BRANCH_Trim2026", "T_Trim_2026_Manila_BC.png", "T_Trim_2026_Manila_N.png")
    b = klib.KitMeshBuilder(klib.TRIM_2026)

    # 3 streamlined Manila LRT-1 Generation-3 coaches along Y (each 11.4m long, 0.6m gangway coupler = 35.4m total!)
    car_len = 11.40
    gap = 0.60
    centers = [-(car_len + gap), 0.0, (car_len + gap)]
    for ci, cy in enumerate(centers):
        y0, y1 = cy - car_len * 0.5, cy + car_len * 0.5
        # Bogie undercarriage skirt (Z: 0.0..0.52)
        b.add_box(-1.12, 1.12, y0 + 0.50, y1 - 0.50, 0.00, 0.52, "steel", tint=0.0)
        # Main lower coach body with LRT-1 Royal Blue & Safety Yellow transit stripe (Z: 0.52..1.62)
        b.add_box(-1.32, 1.32, y0, y1, 0.52, 1.62, "lrtband", tint=0.0)
        # Dark recessed panoramic window band (Z: 1.62..2.52)
        b.add_box(-1.26, 1.26, y0 + 0.12, y1 - 0.12, 1.62, 2.52, "steel", tint=0.0)
        # Sleek upper concrete-white fascia & curved roof AC shroud (Z: 2.52..3.10)
        b.add_box(-1.30, 1.30, y0 + 0.04, y1 - 0.04, 2.52, 2.94, "concrete", tint=1.0)
        b.add_box(-0.92, 0.92, y0 + 1.40, y1 - 1.40, 2.94, 3.16, "cap", tint=0.0)
        # Tapered aerodynamic cab nose on front/rear end cars
        if ci == 0:
            b.add_prism_yz([(y0 - 0.72, 0.56), (y0, 0.52), (y0, 2.94), (y0 - 0.36, 2.86)], -1.28, 1.28, "lrtband", tint=0.0)
        elif ci == 2:
            b.add_prism_yz([(y1, 0.52), (y1 + 0.72, 0.56), (y1 + 0.36, 2.86), (y1, 2.94)], -1.28, 1.28, "lrtband", tint=0.0)

    # 2 articulated accordion gangway couplers joining the 3 coaches solidly!
    for gy in (-(car_len + gap) * 0.5, (car_len + gap) * 0.5):
        b.add_box(-1.05, 1.05, gy - 0.34, gy + 0.34, 0.58, 2.74, "steel", tint=0.0)

    ob = b.to_object("SM_Landmark_LRT1_PassbyTrain", mat)
    ucx = [klib.add_ucx_box("SM_Landmark_LRT1_PassbyTrain", 1, -1.32, 1.32, -18.4, 18.4, 0.0, 3.16)]
    # Lean 0-bevel or super-clean weighted normals so 3-car train stays STRICTLY <= 960 tris!
    # Wait: let's check tri count! Without bevel, 19 boxes/prisms = ~240 tris! With selective chamfer bevel (width=0.04) = ~680 tris!
    klib.finalize_render_mesh(ob, bevel_width=0.035, ao_dist=1.0)
    return ob, ucx


def build_landmark_midboss_oculus():
    """4. SM_Landmark_MidBoss_Oculus (<2.5k tris, 8x8m octagonal Mid-Boss Cistern overhead skylight ring)."""
    mat = klib.get_trim_material("M_BRANCH_Trim2026", "T_Trim_2026_Manila_BC.png", "T_Trim_2026_Manila_N.png")
    b = klib.KitMeshBuilder(klib.TRIM_2026)

    # Outer architectural concrete coffer ring (R_in=4.0m -> exact 8x8m open drop-in hole!, R_out=5.25m, Z 0.0..0.95m)
    add_oct_ring(b, 4.00, 5.25, 0.00, 0.65, "concrete", tint=1.0, segs=8)
    # Stepped inner safety curb & hazard rim (R_in=3.88, R_out=4.35, Z 0.65..1.10 -> clean waist lip above street!)
    add_oct_ring(b, 3.92, 4.35, 0.65, 1.08, "curb", tint=0.0, segs=8)
    # Industrial steel inner compression ring & 8 angled structural rib brackets (Z 0.05..0.60)
    add_oct_ring(b, 3.84, 4.04, 0.05, 0.62, "steel", tint=0.0, segs=8)
    # 4 symmetrical steel light-rig arches framing the Rejuvenator drop zone (leaves central 6m hole 100% open!)
    for i in range(4):
        a = math.pi * 0.25 + i * math.pi * 0.5
        ca, sa = math.cos(a), math.sin(a)
        p_base = (4.15 * ca, 4.15 * sa, 1.05)
        p_top = (3.45 * ca, 3.45 * sa, 2.35)
        b.add_cylinder(p_base, p_top, 0.11, 8, "steel", tint=0.0)
        # Angled floodlight housing hood pointing down into Mid-Boss Cistern
        b.add_box(3.45 * ca - 0.24, 3.45 * ca + 0.24, 3.45 * sa - 0.24, 3.45 * sa + 0.24,
                  2.20, 2.48, "lrtband", tint=0.0)

    ob = b.to_object("SM_Landmark_MidBoss_Oculus", mat)
    # 4 convex side segments preserving the 8x8m central drop-in hole open!
    ucx = [
        klib.add_ucx_box("SM_Landmark_MidBoss_Oculus", 1, -5.2, 5.2, 3.9, 5.2, 0.0, 1.08),
        klib.add_ucx_box("SM_Landmark_MidBoss_Oculus", 2, -5.2, 5.2, -5.2, -3.9, 0.0, 1.08),
        klib.add_ucx_box("SM_Landmark_MidBoss_Oculus", 3, -5.2, -3.9, -3.9, 3.9, 0.0, 1.08),
        klib.add_ucx_box("SM_Landmark_MidBoss_Oculus", 4, 3.9, 5.2, -3.9, 3.9, 0.0, 1.08),
    ]
    klib.finalize_render_mesh(ob, bevel_width=0.025, ao_dist=1.0)
    return ob, ucx


def build_landmark_patron_core():
    """5. SM_Landmark_PatronCore (<2.5k tris, Philippine Sun-Astrolabe Base Patron monument)."""
    mat = klib.get_trim_material("M_BRANCH_Trim1896", "T_Trim_1896_Colonial_BC.png", "T_Trim_1896_Colonial_N.png")
    b = klib.KitMeshBuilder(klib.TRIM_1896)

    # Stepped octagonal colonial stone pedestal (R=2.6m -> 1.8m, Z 0.0..1.35m)
    add_lathe_solid(b, [(2.60, 0.0), (2.60, 0.42), (2.15, 0.42), (2.15, 0.90), (1.75, 0.90), (1.75, 1.35)],
                    segs=8, band="stone", tint=0.0)
    # 4 corner obelisk pylons cradling the suspended energy core (Z 1.35..4.60)
    for i in range(4):
        a = i * math.pi * 0.5 + math.pi * 0.25
        px, py = 1.48 * math.cos(a), 1.48 * math.sin(a)
        b.add_box(px - 0.22, px + 0.22, py - 0.22, py + 0.22, 1.32, 3.95, "cornice", tint=0.0)
        b.add_cylinder((px, py, 3.90), (0.55 * math.cos(a), 0.55 * math.sin(a), 5.10), 0.11, 8, "iron", tint=0.0)
    # Central bronze/brass conduit stem supporting the Patron astrolabe crystal core
    b.add_cylinder((0.0, 0.0, 1.30), (0.0, 0.0, 5.15), 0.22, 8, "iron", tint=0.0)
    # Central faceted Patron Core crystal (tint=1.0 so RSUV team Amber/Sapphire + EventPulse lights it up!)
    add_lathe_solid(b, [(0.0, 2.05), (0.95, 3.35), (0.72, 4.40), (0.0, 5.25)], segs=8, band="bevel", tint=1.0)
    # Horizontal gilded Philippine 8-ray sun-ring halo around core (Z 3.22..3.48)
    add_oct_ring(b, 1.12, 1.45, 3.22, 3.48, "iron", tint=0.0, segs=8)
    # 4 radial spokes joining ring solidly to core
    for i in range(4):
        a = i * math.pi * 0.5
        b.add_cylinder((0.75 * math.cos(a), 0.75 * math.sin(a), 3.35),
                       (1.22 * math.cos(a), 1.22 * math.sin(a), 3.35), 0.065, 8, "iron", tint=0.0)

    ob = b.to_object("SM_Landmark_PatronCore", mat)
    ucx = [
        klib.add_ucx_box("SM_Landmark_PatronCore", 1, -2.5, 2.5, -2.5, 2.5, 0.0, 1.35),
        klib.add_ucx_box("SM_Landmark_PatronCore", 2, -1.65, 1.65, -1.65, 1.65, 1.35, 5.25),
    ]
    klib.finalize_render_mesh(ob, bevel_width=0.022, ao_dist=1.1)
    return ob, ucx


# ===========================================================================
# GROUP 2 — 10 REMAINING MODULAR KIT & PROPS
# ===========================================================================
def build_1896_roof_terracotta_4m():
    """6. SM_1896_RoofTerracotta_4m: 4.0 x 4.0m pitched Spanish-colonial terracotta roof deck."""
    mat = klib.get_trim_material("M_BRANCH_Trim1896", "T_Trim_1896_Colonial_BC.png", "T_Trim_1896_Colonial_N.png")
    b = klib.KitMeshBuilder(klib.TRIM_1896)

    # Walkable low-pitch terracotta slab (4.0m x 4.0m, rises gently 0.14->0.72m so players run smoothly!)
    b.add_prism_yz([(-2.00, 0.00), (2.00, 0.00), (2.00, 0.72), (-2.00, 0.18)], -2.00, 2.00, "terracotta", tint=0.0)
    # Front narra timber fascia & eave lip (Y: -2.14..-2.00)
    b.add_box(-2.00, 2.00, -2.14, -2.00, 0.00, 0.18, "narra", tint=0.0)
    # Molded terracotta ridge cap along top crest (Y: 1.82..2.00, Z: 0.72..0.88)
    b.add_box(-2.00, 2.00, 1.82, 2.00, 0.72, 0.88, "terracotta", tint=0.0)
    # 5 subtle raised barrel tile rib strips for crisp sunlight shadow lines
    for rx in (-1.60, -0.80, 0.00, 0.80, 1.60):
        b.add_prism_yz([(-1.98, 0.18), (1.82, 0.70), (1.82, 0.77), (-1.98, 0.25)], rx - 0.07, rx + 0.07, "terracotta", tint=0.0)

    ob = b.to_object("SM_1896_RoofTerracotta_4m", mat)
    ucx = [klib.add_ucx_box("SM_1896_RoofTerracotta_4m", 1, -2.0, 2.0, -2.0, 2.0, 0.0, 0.72)]
    klib.finalize_render_mesh(ob, bevel_width=0.018, ao_dist=1.0)
    return ob, ucx


def build_2026_roof_gi_4m():
    """7. SM_2026_RoofGI_4m: 4.0 x 4.0m walkable 2026 Manila corrugated GI tin roof deck."""
    mat = klib.get_trim_material("M_BRANCH_Trim2026", "T_Trim_2026_Manila_BC.png", "T_Trim_2026_Manila_N.png")
    b = klib.KitMeshBuilder(klib.TRIM_2026)

    # Structural roof slab + corrugated GI walking deck (4.0 x 4.0m, Z 0.0..0.24m)
    b.add_box(-2.00, 2.00, -2.00, 2.00, 0.00, 0.24, "gitin", tint=1.0)
    # Raised sheet seam battens across deck (stop cleanly before rear parapet, embedded 2cm into slab!)
    for rx in (-1.33, 0.00, 1.33):
        b.add_box(rx - 0.04, rx + 0.04, -1.96, 1.72, 0.21, 0.28, "steel", tint=0.0)
    # Low concrete side parapet curb along back edge (inset 1cm on X/Y edges to avoid coplanar slab faces!)
    b.add_box(-1.99, 1.99, 1.76, 1.99, 0.22, 0.52, "cap", tint=0.0)
    # Compact galvanized rooftop exhaust duct hood on rear corner (embedded 2cm into slab)
    b.add_box(1.15, 1.75, 1.15, 1.65, 0.22, 0.68, "steel", tint=0.0)

    ob = b.to_object("SM_2026_RoofGI_4m", mat)
    ucx = [klib.add_ucx_box("SM_2026_RoofGI_4m", 1, -2.0, 2.0, -2.0, 2.0, 0.0, 0.28)]
    klib.finalize_render_mesh(ob, bevel_width=0.018, ao_dist=1.0)
    return ob, ucx


def build_shutter_rolap_3p5m():
    """8. SM_Shutter_Rolap_3p5m: EXACT 3.5m x 0.5m x 2.8m destructible Imprenta/Karinderya roll-up shutter!"""
    mat = klib.get_trim_material("M_BRANCH_Trim2026", "T_Trim_2026_Manila_BC.png", "T_Trim_2026_Manila_N.png")
    b = klib.KitMeshBuilder(klib.TRIM_2026)

    # Left & right vertical steel guide channels (X: -1.75..-1.61 and +1.61..+1.75, Y: -0.25..+0.25, Z: 0.0..2.80)
    b.add_box(-1.75, -1.61, -0.25, 0.25, 0.00, 2.80, "steel", tint=0.0)
    b.add_box(1.61, 1.75, -0.25, 0.25, 0.00, 2.80, "steel", tint=0.0)
    # Overhead steel roller drum box (X: -1.61..+1.61, Y: -0.25..+0.25, Z: 2.40..2.80)
    b.add_box(-1.61, 1.61, -0.25, 0.25, 2.40, 2.80, "steel", tint=0.0)
    # Main roll-up galvanized shutter curtain (embedded cleanly into bottom rail & top drum, zero coplanar Z!)
    b.add_box(-1.63, 1.63, -0.11, 0.11, 0.12, 2.44, "rolap", tint=1.0)
    # Heavy horizontal T-bar bottom rail & yellow hazard warning strip across center (signals destructibility!)
    b.add_box(-1.60, 1.60, -0.17, 0.17, 0.00, 0.16, "steel", tint=0.0)
    b.add_box(-1.58, 1.58, -0.14, 0.14, 1.12, 1.34, "curb", tint=0.0)
    # Twin central padlock hasps (embedded cleanly into curtain & rail)
    for lx in (-0.35, 0.35):
        b.add_box(lx - 0.08, lx + 0.08, -0.20, -0.09, 0.14, 0.38, "steel", tint=0.0)

    ob = b.to_object("SM_Shutter_Rolap_3p5m", mat)
    ucx = [klib.add_ucx_box("SM_Shutter_Rolap_3p5m", 1, -1.75, 1.75, -0.25, 0.25, 0.0, 2.80)]
    klib.finalize_render_mesh(ob, bevel_width=0.018, ao_dist=1.0)
    return ob, ucx


def build_cloister_pier_2p4m():
    """9. SM_Cloister_Pier_2p4m: EXACT 2.4m x 2.4m x 4.5m 1896 Spanish-Colonial twin of SM_2026_LRT_Pier!"""
    mat = klib.get_trim_material("M_BRANCH_Trim1896", "T_Trim_1896_Colonial_BC.png", "T_Trim_1896_Colonial_N.png")
    b = klib.KitMeshBuilder(klib.TRIM_1896)

    # Heavy stepped piedra china colonial plinth (2.4 x 2.4 x 0.72m)
    b.add_box(-1.20, 1.20, -1.20, 1.20, 0.00, 0.56, "stone", tint=0.0)
    b.add_box(-1.10, 1.10, -1.10, 1.10, 0.56, 0.76, "cornice", tint=0.0)
    # Central colonial lime-stucco shaft (1.80 x 1.80m, Z: 0.76..3.42, tint=1.0!)
    b.add_box(-0.90, 0.90, -0.90, 0.90, 0.76, 3.42, "stucco", tint=1.0)
    # 4 corner stone pilasters seated solidly into 0.90m shaft (0.84..1.04)
    for sx in (-1, 1):
        for sy in (-1, 1):
            x0, x1 = (-1.04, -0.84) if sx < 0 else (0.84, 1.04)
            y0, y1 = (-1.04, -0.84) if sy < 0 else (0.84, 1.04)
            b.add_box(x0, x1, y0, y1, 0.76, 3.42, "stone", tint=0.0)
    # Molded colonial mid-collar band (Z: 1.98..2.12)
    b.add_box(-1.08, 1.08, -1.08, 1.08, 1.98, 2.12, "cornice", tint=0.0)
    # Stepped Baroque capital + carved narra beam corbel head (Z: 3.42..4.50, expanding back to 2.4 x 2.4m!)
    b.add_prism_xz([(-0.90, 3.42), (0.90, 3.42), (1.16, 3.92), (-1.16, 3.92)], -1.12, 1.12, "stone", tint=0.0)
    b.add_box(-1.20, 1.20, -1.20, 1.20, 3.92, 4.24, "cornice", tint=0.0)
    b.add_box(-1.18, 1.18, -1.18, 1.18, 4.24, 4.50, "narra", tint=0.0)

    ob = b.to_object("SM_Cloister_Pier_2p4m", mat)
    # EXACT 1:1 Twin-Silhouette Collision Parity with SM_2026_LRT_Pier!
    ucx = [klib.add_ucx_box("SM_Cloister_Pier_2p4m", 1, -1.20, 1.20, -1.20, 1.20, 0.0, 4.50)]
    klib.finalize_render_mesh(ob, bevel_width=0.032, ao_dist=1.2)
    return ob, ucx


def build_stair_modular_4m():
    """10. SM_Stair_Modular_4m: 4.0m W x 4.0m run x 2.0m rise staircase + smooth *_COL PlayerClip ramp!"""
    mat = klib.get_trim_material("M_BRANCH_Trim2026", "T_Trim_2026_Manila_BC.png", "T_Trim_2026_Manila_N.png")
    b = klib.KitMeshBuilder(klib.TRIM_2026)

    # Solid concrete stair spine (8 crisp 0.25m risers x 0.50m treads = 2.0m rise over 4.0m run, X: -1.80..1.80)
    n_steps = 8
    run_step = 4.0 / n_steps
    rise_step = 2.0 / n_steps
    pts_yz = [(-2.00, 0.00), (2.00, 0.00), (2.00, 2.00)]
    for i in range(n_steps - 1, -1, -1):
        y_front = -2.00 + i * run_step
        z_top = (i + 1) * rise_step
        z_bot = i * rise_step
        pts_yz.append((y_front, z_top))
        if i > 0:
            pts_yz.append((y_front, z_bot))
    b.add_prism_yz(pts_yz, -1.80, 1.80, "concrete", tint=1.0)

    # Left & right sloped concrete cheek stringer walls (X: -2.0..-1.80 and +1.80..+2.0)
    cheek_yz = [(-2.00, 0.00), (2.00, 0.00), (2.00, 2.24), (-2.00, 0.24)]
    b.add_prism_yz(cheek_yz, -2.00, -1.80, "curb", tint=0.0)
    b.add_prism_yz(cheek_yz, 1.80, 2.00, "curb", tint=0.0)

    # Twin tubular galvanized steel handrails mounted cleanly onto cheek tops
    for sx in (-1.90, 1.90):
        b.add_cylinder((sx, -1.88, 0.26), (sx, -1.88, 1.12), 0.032, 8, "steel", tint=0.0)
        b.add_cylinder((sx, 0.00, 1.22), (sx, 0.00, 2.06), 0.032, 8, "steel", tint=0.0)
        b.add_cylinder((sx, 1.88, 2.16), (sx, 1.88, 3.00), 0.032, 8, "steel", tint=0.0)
        b.add_cylinder((sx, -1.92, 1.10), (sx, 1.92, 2.98), 0.034, 8, "steel", tint=0.0)

    ob = b.to_object("SM_Stair_Modular_4m", mat)
    # Smooth PlayerClip ramp collider (*_COL) -> zero footstep bounce/snag at 60 FPS!
    col = [add_col_prism_yz("SM_Stair_Modular_4m", [(-2.00, 0.00), (2.00, 0.00), (2.00, 2.00), (-2.00, 0.0001)], -2.0, 2.0)]
    klib.finalize_render_mesh(ob, bevel_width=0.016, ao_dist=1.0)
    return ob, col


def build_shop_sarisari_booth():
    """11. SM_Shop_SariSariBooth: 3.2m x 2.4m x 2.8m iconic Filipino Sari-Sari / Curiosity Lane Shop."""
    mat = klib.get_trim_material("M_BRANCH_Trim2026", "T_Trim_2026_Manila_BC.png", "T_Trim_2026_Manila_N.png")
    b = klib.KitMeshBuilder(klib.TRIM_2026)

    # Base concrete kiosk lower counter body (3.0 x 2.2 x 1.05m)
    b.add_box(-1.50, 1.50, -1.10, 1.10, 0.00, 0.30, "curb", tint=0.0)
    b.add_box(-1.50, 1.50, -1.10, 1.10, 0.30, 1.05, "concrete", tint=1.0)
    # Front wooden/concrete serving counter ledge (Y: -1.36..-1.10, Z: 0.96..1.08)
    b.add_box(-1.54, 1.54, -1.36, -1.10, 0.96, 1.08, "cap", tint=0.0)
    # Side & rear kiosk walls (Z: 1.05..2.45, leaving front window open for shopkeeper/counter!)
    b.add_box(-1.50, -1.24, -1.10, 1.10, 1.05, 2.45, "concrete", tint=1.0)
    b.add_box(1.24, 1.50, -1.10, 1.10, 1.05, 2.45, "concrete", tint=1.0)
    b.add_box(-1.24, 1.24, 0.84, 1.10, 1.05, 2.45, "concrete", tint=1.0)
    # Recessed interior counter header & chunky steel rehas grille bars across front window
    b.add_box(-1.26, 1.26, -1.06, -0.96, 2.15, 2.45, "lrtband", tint=0.0)
    for gx in (-0.84, -0.28, 0.28, 0.84):
        b.add_box(gx - 0.025, gx + 0.025, -1.06, -1.01, 1.03, 2.18, "steel", tint=0.0)
    b.add_box(-1.26, 1.26, -1.07, -1.02, 1.59, 1.65, "steel", tint=0.0)
    # Sloped corrugated GI tin kiosk roof w/ generous front customer overhang (Y: -1.70..1.24, Z: 2.34..2.80)
    b.add_prism_yz([(-1.70, 2.34), (1.24, 2.66), (1.24, 2.80), (-1.70, 2.46)], -1.62, 1.62, "gitin", tint=1.0)
    # Two awning corner struts seated solidly
    for sx in (-1.36, 1.36):
        b.add_cylinder((sx, -1.10, 1.90), (sx, -1.62, 2.38), 0.036, 8, "steel", tint=0.0)

    ob = b.to_object("SM_Shop_SariSariBooth", mat)
    ucx = [klib.add_ucx_box("SM_Shop_SariSariBooth", 1, -1.54, 1.54, -1.36, 1.15, 0.0, 2.80)]
    klib.finalize_render_mesh(ob, bevel_width=0.015, ao_dist=1.0)
    return ob, ucx


def build_teleporter_turnstile_booth():
    """12. SM_Teleporter_TurnstileBooth: 3.2m x 2.8m x 3.0m LRT-1 Turnstile Outer Teleporter portal."""
    mat = klib.get_trim_material("M_BRANCH_Trim2026", "T_Trim_2026_Manila_BC.png", "T_Trim_2026_Manila_N.png")
    b = klib.KitMeshBuilder(klib.TRIM_2026)

    # Raised transit pad platform (3.2 x 2.8 x 0.16m)
    b.add_box(-1.60, 1.60, -1.40, 1.40, 0.00, 0.16, "curb", tint=0.0)
    # Twin side steel/concrete portal piers (clear 2.2m walkthrough portal X: -1.10..+1.10!)
    for x0, x1 in ((-1.56, -1.10), (1.10, 1.56)):
        b.add_box(x0, x1, -1.15, 1.15, 0.16, 2.52, "concrete", tint=1.0)
    # Rear portal back wall housing teleporter energy pad (Y: 0.90..1.30, Z: 0.16..2.52)
    b.add_box(-1.10, 1.10, 0.90, 1.30, 0.16, 2.52, "steel", tint=0.0)
    # Overhead transit header canopy with Royal Blue/Yellow LRT band (Z: 2.52..3.00)
    b.add_box(-1.64, 1.64, -1.36, 1.36, 2.52, 2.88, "lrtband", tint=0.0)
    b.add_box(-1.60, 1.60, -1.32, 1.32, 2.88, 3.00, "cap", tint=0.0)
    # Twin iconic LRT-1 stainless fare turnstile bollards flanking entrance (Y: -0.95..-0.25, Z: 0.16..1.05)
    for tx0, tx1 in ((-1.08, -0.78), (0.78, 1.08)):
        b.add_box(tx0, tx1, -0.95, -0.25, 0.16, 1.05, "steel", tint=0.0)

    ob = b.to_object("SM_Teleporter_TurnstileBooth", mat)
    ucx = [
        klib.add_ucx_box("SM_Teleporter_TurnstileBooth", 1, -1.60, -1.08, -1.35, 1.35, 0.0, 2.52),
        klib.add_ucx_box("SM_Teleporter_TurnstileBooth", 2, 1.08, 1.60, -1.35, 1.35, 0.0, 2.52),
        klib.add_ucx_box("SM_Teleporter_TurnstileBooth", 3, -1.60, 1.60, 0.90, 1.35, 0.0, 2.52),
        klib.add_ucx_box("SM_Teleporter_TurnstileBooth", 4, -1.64, 1.64, -1.36, 1.36, 2.52, 3.00),
    ]
    klib.finalize_render_mesh(ob, bevel_width=0.022, ao_dist=1.0)
    return ob, ucx


def build_prop_soda_crate_stack():
    """13. SM_Prop_SodaCrateStack: 1.6m x 1.2m x 1.15m stacked Manila soda/printing crates (chest cover)."""
    mat = klib.get_trim_material("M_BRANCH_TrimProps", "T_Trim_StreetProps_BC.png", None)
    b = klib.KitMeshBuilder(klib.TRIM_PROPS)

    # Bottom wooden shipping pallet (Z: 0.0..0.14)
    b.add_box(-0.80, 0.80, -0.60, 0.60, 0.00, 0.14, "crate", tint=0.0)
    # 3 staggered wooden/soda crates on lower tier (Z: 0.14..0.66)
    b.add_box(-0.78, -0.04, -0.56, 0.56, 0.14, 0.66, "crate", tint=1.0)
    b.add_box(0.02, 0.78, -0.54, 0.54, 0.14, 0.64, "crate", tint=1.0)
    # Top tier slightly rotated/offset crate capping at Z = 1.15m!
    b.add_box(-0.52, 0.44, -0.44, 0.44, 0.66, 1.15, "crate", tint=1.0,
              rot_euler=(0.0, 0.0, math.radians(7.0)), pivot=(-0.04, 0.0, 0.90))
    # Small bottle-case accent box beside top crate (Z: 0.64..0.98)
    b.add_box(0.42, 0.76, -0.42, 0.18, 0.64, 0.98, "jeepney", tint=0.0, v_sub=(0.24, 0.78))

    ob = b.to_object("SM_Prop_SodaCrateStack", mat)
    ucx = [klib.add_ucx_box("SM_Prop_SodaCrateStack", 1, -0.80, 0.80, -0.60, 0.60, 0.0, 1.15)]
    klib.finalize_render_mesh(ob, bevel_width=0.018, ao_dist=0.9)
    return ob, ucx


def build_prop_palayok_breakable():
    """14. SM_Prop_PalayokBreakable: Stylized Filipino terracotta palayok clay jar parkour breakable (<350 tris)."""
    mat = klib.get_trim_material("M_BRANCH_Trim1896", "T_Trim_1896_Colonial_BC.png", "T_Trim_1896_Colonial_N.png")
    b = klib.KitMeshBuilder(klib.TRIM_1896)

    # Classic round-bellied Philippine clay palayok jar w/ flared lip + domed lid (Z: 0.0..0.72m, 10-sided lean!)
    add_lathe_solid(b, [
        (0.18, 0.02), (0.29, 0.14), (0.33, 0.30), (0.28, 0.46),
        (0.20, 0.56), (0.25, 0.62), (0.21, 0.65), (0.14, 0.70), (0.0, 0.72)
    ], segs=10, band="terracotta", tint=1.0)
    # Single clean lathe rattan base collar ring (Z: 0.0..0.09, ~60 tris vs 360 tris for oct_ring!)
    add_lathe_solid(b, [
        (0.24, 0.00), (0.25, 0.07), (0.20, 0.09)
    ], segs=10, band="narra", tint=0.0)

    ob = b.to_object("SM_Prop_PalayokBreakable", mat)
    ucx = [klib.add_ucx_box("SM_Prop_PalayokBreakable", 1, -0.33, 0.33, -0.33, 0.33, 0.0, 0.72)]
    klib.finalize_render_mesh(ob, bevel_width=0.012, ao_dist=0.6)
    return ob, ucx


def build_zipline_pylon():
    """15. SM_Zipline_Pylon: 7.4m tall Manila steel utility & catenary mast supporting +7.0m Ziplines."""
    mat = klib.get_trim_material("M_BRANCH_Trim2026", "T_Trim_2026_Manila_BC.png", "T_Trim_2026_Manila_N.png")
    b = klib.KitMeshBuilder(klib.TRIM_2026)

    # Chamfered concrete bumper base with yellow/black Manila hazard curb (0.9 x 0.9 x 0.95m)
    b.add_box(-0.45, 0.45, -0.45, 0.45, 0.00, 0.78, "curb", tint=0.0)
    b.add_box(-0.36, 0.36, -0.36, 0.36, 0.78, 0.96, "cap", tint=0.0)
    # Tapered 8-sided galvanized steel utility mast rising to Z = 7.40m
    b.add_cylinder((0.0, 0.0, 0.94), (0.0, 0.0, 4.40), 0.16, 8, "steel", tint=0.0)
    b.add_cylinder((0.0, 0.0, 4.36), (0.0, 0.0, 7.40), 0.12, 8, "steel", tint=0.0)
    # Classic Manila pole-mounted transformer cylinder at Band 2 (Z 4.6..5.45)
    b.add_cylinder((0.0, -0.34, 4.65), (0.0, -0.34, 5.45), 0.22, 10, "cap", tint=0.0)
    b.add_box(-0.12, 0.12, -0.22, 0.04, 4.82, 5.26, "steel", tint=0.0)
    # Cantilevered Zipline catenary cross-arm at exact Z = 7.00m + diagonal support strut + twin insulators
    b.add_box(-1.10, 1.10, -0.09, 0.09, 6.96, 7.12, "steel", tint=0.0)
    b.add_cylinder((0.0, 0.0, 6.20), (-0.82, 0.0, 6.98), 0.042, 8, "steel", tint=0.0)
    b.add_cylinder((0.0, 0.0, 6.20), (0.82, 0.0, 6.98), 0.042, 8, "steel", tint=0.0)
    for ix in (-0.95, 0.95):
        b.add_cylinder((ix, 0.0, 6.80), (ix, 0.0, 7.02), 0.065, 8, "lrtband", tint=0.0)

    ob = b.to_object("SM_Zipline_Pylon", mat)
    ucx = [klib.add_ucx_box("SM_Zipline_Pylon", 1, -0.45, 0.45, -0.45, 0.45, 0.0, 7.40)]
    klib.finalize_render_mesh(ob, bevel_width=0.018, ao_dist=1.0)
    return ob, ucx


# ===========================================================================
# Custom Export & QA Runner for Wave 3A Landmarks + Kit
# ===========================================================================
def export_and_verify_w3a(asset_name, ob, col_list, out_dir, tri_limit=3000):
    os.makedirs(out_dir, exist_ok=True)
    os.makedirs(BLEND_DIR, exist_ok=True)
    os.makedirs(QA_DIR, exist_ok=True)

    qa_res = klib.qa_check.run(objects=[ob.name], profile="game", eps=0.003, tol=0.02)
    stat_res = klib.mesh_stats.run(objects=[ob.name] + [u.name for u in col_list], budget="mobile")

    blend_path = os.path.join(BLEND_DIR, f"{asset_name}.blend")
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)

    solid_sheet = os.path.join(QA_DIR, f"{asset_name}_solid.png")
    mat_sheet = os.path.join(QA_DIR, f"{asset_name}_material.png")
    klib.review_shots.run(objects=[ob.name], out=solid_sheet,
                          views=["front", "right", "top", "three_quarter"], mode="solid", res=320)
    klib.review_shots.run(objects=[ob.name], out=mat_sheet,
                          views=["front", "right", "top", "three_quarter"], mode="material", res=320)

    fbx_path = os.path.join(out_dir, f"{asset_name}.fbx")
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    for u in col_list:
        u.select_set(True)
    bpy.context.view_layer.objects.active = ob
    r = bpy.ops.export_scene.fbx(
        filepath=fbx_path,
        use_selection=True,
        object_types={"MESH", "EMPTY"},
        use_mesh_modifiers=True,
        apply_scale_options="FBX_SCALE_ALL",
        bake_space_transform=True,
        axis_forward="-Z",
        axis_up="Y",
        mesh_smooth_type="FACE",
        use_triangles=True,
        use_tspace=True,
        colors_type="LINEAR",
        prioritize_active_color=True,
        bake_anim=False,
    )
    if r != {"FINISHED"} or not os.path.exists(fbx_path):
        raise RuntimeError(f"FBX export failed: {asset_name}")

    # Re-import FBX and verify Contract A!
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=fbx_path)
    imp_meshes = [o for o in bpy.data.objects if o.type == "MESH"]
    render_imp = next((o for o in imp_meshes if not (o.name.startswith("UCX_") or o.name.endswith("_COL"))), None)
    col_imp = [o for o in imp_meshes if o.name.startswith("UCX_") or o.name.endswith("_COL")]

    me = render_imp.data
    uv_names = [u.name for u in me.uv_layers]
    has_uv0 = "UVMap" in uv_names
    has_uv1 = "UVMap_Lightmap" in uv_names
    has_col = len(me.color_attributes) >= 1
    has_cn = me.has_custom_normals

    ca = me.color_attributes[0]
    raw = np.empty(len(ca.data) * 4, dtype=np.float32)
    ca.data.foreach_get("color_srgb", raw)
    raw = raw.reshape(-1, 4)

    bpy.context.view_layer.update()
    mw = render_imp.matrix_world
    loop_z = np.array([(mw @ me.vertices[l.vertex_index].co).z for l in me.loops], dtype=np.float32)
    high_mask = loop_z >= 0.72
    r_above_72 = float(raw[high_mask, 0].max()) if np.any(high_mask) else 0.0

    vc_stats = {
        "r_min_max": [round(float(raw[:, 0].min()), 3), round(float(raw[:, 0].max()), 3)],
        "r_max_above_0p72m": round(r_above_72, 3),
        "g_min_max": [round(float(raw[:, 1].min()), 3), round(float(raw[:, 1].max()), 3)],
        "b_min_max": [round(float(raw[:, 2].min()), 3), round(float(raw[:, 2].max()), 3)],
        "a_mean": round(float(raw[:, 3].mean()), 3),
    }

    col_max_verts = max((len(u.data.vertices) for u in col_imp), default=0)
    pts = [mw @ Vector(c) for c in render_imp.bound_box]
    dims = [round(max(p[i] for p in pts) - min(p[i] for p in pts), 3) for i in range(3)]
    cpts = [u.matrix_world @ Vector(c) for u in col_imp for c in u.bound_box]
    cdims = [round(max(p[i] for p in cpts) - min(p[i] for p in cpts), 3) for i in range(3)] if cpts else [0, 0, 0]

    tris = stat_res["total_tris"]
    ok = (
        qa_res["pass"]
        and tris <= tri_limit
        and stat_res["unique_materials"] <= 2
        and has_uv0 and has_uv1 and has_col and has_cn
        and len(col_imp) >= 1 and col_max_verts <= 32
        and vc_stats["r_max_above_0p72m"] <= 0.02
    )

    return {
        "asset": asset_name,
        "fbx_kb": round(os.path.getsize(fbx_path) / 1024.0, 1),
        "tris": tris,
        "tri_limit": tri_limit,
        "materials": stat_res["unique_materials"],
        "qa_pass": qa_res["pass"],
        "qa_errors": qa_res["errors"],
        "uv_layers": uv_names,
        "has_custom_normals": has_cn,
        "vc_linear_stats": vc_stats,
        "col_count": len(col_imp),
        "col_max_verts": col_max_verts,
        "render_dims_xyz": dims,
        "col_dims_xyz": cdims,
        "contract_ok": ok,
        "solid_sheet": solid_sheet,
        "material_sheet": mat_sheet,
    }


def make_grid_collage(asset_reports, key, cols, rows, out_path):
    tile = 320
    canvas = np.full((rows * tile, cols * tile, 4), 0.16, dtype=np.float32)
    canvas[..., 3] = 1.0
    for idx, r in enumerate(asset_reports[:cols * rows]):
        base = os.path.splitext(r[key])[0]
        p = base + "_three_quarter.png"
        if not os.path.exists(p):
            p = r[key]
        im = bpy.data.images.load(p, check_existing=False)
        w, h = im.size
        buf = np.empty(w * h * 4, dtype=np.float32)
        im.pixels.foreach_get(buf)
        arr = buf.reshape(h, w, 4)
        ys = np.linspace(0, h - 1, tile).astype(int)
        xs = np.linspace(0, w - 1, tile).astype(int)
        thumb = arr[np.ix_(ys, xs)]
        rr = rows - 1 - (idx // cols)
        cc = idx % cols
        canvas[rr * tile:(rr + 1) * tile, cc * tile:(cc + 1) * tile, :] = thumb
        bpy.data.images.remove(im)

    out_im = bpy.data.images.new("__GridSheet", cols * tile, rows * tile, alpha=False)
    out_im.colorspace_settings.name = "sRGB"
    out_im.pixels.foreach_set(canvas.ravel())
    out_im.filepath_raw = out_path
    out_im.file_format = "PNG"
    out_im.save()
    bpy.data.images.remove(out_im)


def main():
    t0 = time.perf_counter()
    jobs = [
        # 5 Hero Landmarks
        ("SM_Landmark_BaroqueChurch_Tower", build_landmark_baroque_church_tower, LANDMARKS_DIR, 3500),
        ("SM_Landmark_LRT1_CarriedoStation", build_landmark_lrt1_carriedo_station, LANDMARKS_DIR, 3200),
        ("SM_Landmark_LRT1_PassbyTrain", build_landmark_lrt1_passby_train, LANDMARKS_DIR, 960),
        ("SM_Landmark_MidBoss_Oculus", build_landmark_midboss_oculus, LANDMARKS_DIR, 2500),
        ("SM_Landmark_PatronCore", build_landmark_patron_core, LANDMARKS_DIR, 2500),
        # 10 Modular Kit & Props
        ("SM_1896_RoofTerracotta_4m", build_1896_roof_terracotta_4m, KIT_DIR, 2000),
        ("SM_2026_RoofGI_4m", build_2026_roof_gi_4m, KIT_DIR, 2000),
        ("SM_Shutter_Rolap_3p5m", build_shutter_rolap_3p5m, KIT_DIR, 2000),
        ("SM_Cloister_Pier_2p4m", build_cloister_pier_2p4m, KIT_DIR, 2000),
        ("SM_Stair_Modular_4m", build_stair_modular_4m, KIT_DIR, 2500),
        ("SM_Shop_SariSariBooth", build_shop_sarisari_booth, KIT_DIR, 2500),
        ("SM_Teleporter_TurnstileBooth", build_teleporter_turnstile_booth, KIT_DIR, 2500),
        ("SM_Prop_SodaCrateStack", build_prop_soda_crate_stack, KIT_DIR, 1500),
        ("SM_Prop_PalayokBreakable", build_prop_palayok_breakable, KIT_DIR, 600),
        ("SM_Zipline_Pylon", build_zipline_pylon, KIT_DIR, 2000),
    ]

    reports = []
    for name, fn, out_dir, lim in jobs:
        klib.reset_scene()
        ob, cols = fn()
        rep = export_and_verify_w3a(name, ob, cols, out_dir, tri_limit=lim)
        reports.append(rep)

    klib.reset_scene()
    os.makedirs(BRAIN_DIR, exist_ok=True)
    sheet_mat = os.path.join(BRAIN_DIR, "branch_wave3a_landmarks_kit_material_qa.png")
    sheet_sol = os.path.join(BRAIN_DIR, "branch_wave3a_landmarks_kit_solid_qa.png")
    make_grid_collage(reports, "material_sheet", 5, 3, sheet_mat)
    make_grid_collage(reports, "solid_sheet", 5, 3, sheet_sol)

    summary = {
        "ok": all(r["contract_ok"] for r in reports),
        "all_qa_pass": all(r["qa_pass"] for r in reports),
        "count": len(reports),
        "elapsed_sec": round(time.perf_counter() - t0, 2),
        "sheets": {"material": sheet_mat, "solid": sheet_sol},
        "assets": reports,
    }
    print("@@WAVE3A_PART1_REPORT@@" + json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
