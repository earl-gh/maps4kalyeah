r"""
BRANCH V4 Phase 3A — 360-Degree Creative VALORANT × Deadlock Map Boundary Variety Kits (`kit_boundaries_v4.py` — 9 FBXs).

Destroys the monotonous rectangular box-house perimeter prison (`#156` #3 & `#160` Part A) at +0.00 MB extra texture VRAM:
  1. `SM_1896_CanalBalustrade_4m_V4`         (N-2 Estero canal promenade & W-3 — opens Estero water + Binondo Church vista!)
  2. `SM_1896_CollapsedWall_BaleteArch_8m_V4` (W-2 Calle Escolta & N-1 NW bastion — broken adobe wall + collapsed arch + balete roots!)
  3. `SM_1896_RecessedRehasAlcove_4m_V4`      (W-1 Botica / W-4 A Cloister / N-3 Quay — 2.2m deep recessed lit interior behind rehas!)
  4. `SM_1896_SeaWallLoggia_ArchBay_4m_V4`    (W-3 Calle Escolta — open arched stone loggia revealing Manila Bay dusk water!)
  5. `SM_1896_AngledPlazaWall_ParkFence_6m_V4`(S-2 / S-3 Attacker Spawn South — battered heritage dwarf wall + wrought-iron park fence + pergola!)
  6. `SM_2026_DPWH_RoadworkHoarding_6m_V4`    (E-2 B Avenida East — galvanized hoarding + beveled Jersey barriers + bamboo scaffolding + trapal!)
  7. `SM_2026_BarangayOutpost_SariSari_6m_V4` (E-1 SE Spawn / S-4 — civic Barangay outpost + 1.6m recessed sari-sari grille + abang rebar!)
  8. `SM_2026_LRT_TransitFence_Catwalk_6m_V4` (N-5 LRT-1 Portal / E-4 Quiapo Underpass Terrace — transit security fence + elevated steel catwalk!)
  9. `SM_2026_ArtDeco_Corner45_6m_V4`         (S-5 / N-6 — 45-deg chamfered Avenida Art-Deco corner building + rooftop billboard lattice + tank!)

All 9 kits strictly enforce:
  - localScale == (1,1,1), +0.00 MB VRAM (100% synced V3 material names), 2-seg smooth MITER_ARC bevels,
    WEIGHTED_NORMAL(FACE_AREA_WITH_ANGLE, weight=82), linear V4 Col.RGBA + baked 3D smooth curvature,
    TPS sightline rules (0.85m solid knee / 1.05m open rail or >=2.45m solid), and 0 QA errors!
"""

import math

from v3_arch_lib import (
    V3ArchBuilder,
    add_ucx_box,
    export_and_audit_v3,
    finalize_v3_arch_mesh,
    reset_scene,
)

T1896 = "M_BRANCH_Trim1896_V3"
STUCCO = "M_BRANCH_Tile_Stucco1896_V3"
PIEDRA = "M_BRANCH_Tile_PiedraChina_V3"
TEJA = "M_BRANCH_Tile_Teja_V3"

T2026 = "M_BRANCH_Trim2026_V3"
CONC = "M_BRANCH_Tile_RawConcrete_V3"
CHB = "M_BRANCH_Tile_CHB_V3"
YERO = "M_BRANCH_Tile_Yero_V3"
LRT_BLUE = "M_BRANCH_LRT_BlueSteel_V3"

NEOPRENE_U = (0.02, 0.48)
STAINLESS_U = (0.52, 0.98)


# ===========================================================================
# 1. SM_1896_CanalBalustrade_4m_V4 (N-2 Estero de Binondo Open Promenade & Lantern Pier)
# ===========================================================================
def build_canal_balustrade_4m_v4():
    name = "SM_1896_CanalBalustrade_4m_V4"
    reset_scene()
    b = V3ArchBuilder([T1896, STUCCO, PIEDRA])
    # Exact 4.0m span (X=-2.0..+2.0), facing -Y toward playable arena, +Y opens straight out over Estero water & Binondo Church!
    # Ground-level battered granite quay apron (Z=-0.35..0.00) + V5 deep stone canal seawall footing (Z=-1.85..-0.33, #193 P-22!)
    b.add_box(-2.00, 2.00, -0.30, 0.56, -1.85, -0.33, T1896, "stone", grime=1.0, ao_bias=0.84, subdiv_m=1.2)
    b.add_box(-2.00, 2.00, -0.34, 0.44, -0.35, 0.0, PIEDRA, "full", peel=0.22, grime=0.8, tint=0.4, ao_bias=0.92, subdiv_m=0.65)
    b.add_seam_backing_flanges(-1.66, 2.00, -0.22, 0.24, 0.0, 0.62, STUCCO, "full", ext_x=0.018, base_tuck=0.032)
    # V5 #192 §A.3 + #191 P0-1: 0.64m solid battered stone knee + graceful open Colonial wrought-iron rejas (0.64..1.05m — kills 18cm squashed balusters!)
    b.add_battered_zocalo(-1.66, 2.00, -0.22, 0.24, 0.0, 0.40, proj=0.09, mat_name=T1896)
    b.add_box(-1.66, 2.00, -0.22, 0.24, 0.38, 0.60, STUCCO, "full", peel=0.65, grime=0.6, tint=0.45, ao_bias=0.94, subdiv_m=1.1)
    b.add_ogee_moldura(-1.68, 2.02, -0.22, 0.55, 0.64, proj=0.07, mat_name=T1896, band="moldura_zocalo", y_back=0.28)
    # Graceful open wrought-iron rejas rail (Z=0.64..1.05m opening Estero & Binondo Church vista!)
    b.add_cylinder((-1.68, 0.02, 1.04), (2.00, 0.02, 1.04), 0.026, 0.026, segs=8,
                   mat_name=T1896, band="wrought_iron_rejas", grime=0.0, ao_bias=0.92)
    b.add_cylinder((-1.68, 0.02, 0.72), (2.00, 0.02, 0.72), 0.017, 0.017, segs=6,
                   mat_name=T1896, band="wrought_iron_rejas", grime=0.0, ao_bias=0.88)
    for i in range(11):
        bx = -1.48 + i * 0.33
        b.add_cylinder((bx, 0.02, 0.63), (bx, 0.02, 1.04), 0.014, 0.014, segs=6,
                       mat_name=T1896, band="wrought_iron_rejas", grime=0.0, ao_bias=0.90)
    for cx in (-1.15, -0.49, 0.17, 0.83, 1.49):
        arc = [(cx + 0.15 * math.cos(math.pi * k / 6.0), 0.02, 0.88 + 0.13 * math.sin(math.pi * k / 6.0)) for k in range(7)]
        b.add_tube_path(arc, radius=0.013, segs=5, mat_name=T1896, band="wrought_iron_rejas", ao_bias=0.88)

    # Sculpted 1.92m Baroque Quay Lantern Pier at X=-1.84 + V6.2 chipped stone pier base & stucco break!
    b.add_chipped_corner_box(-2.18, -1.50, -0.32, 0.36, 0.0, 0.74, T1896, "stone",
                             chip_specs=[((1, -1, 1), 0.095), ((-1, -1, 1), 0.065)], grime=1.0, ao_bias=0.92)
    b.add_stucco_relief_patch(-0.65, 0.55, -0.22, 0.36, 0.58, STUCCO, depth=0.020, seed=21.1)
    b.add_chamfered_column(-1.84, 0.02, 0.28, 0.28, 0.06, 0.72, 1.48, STUCCO, "full", peel=0.55, grime=0.0, tint=0.45, ao_bias=0.95)
    b.add_chamfered_column(-1.84, 0.02, 0.36, 0.36, 0.07, 1.46, 1.60, T1896, "moldura_zocalo", grime=0.0, ao_bias=0.96)
    b.add_baroque_urn(-1.84, 0.02, 1.58, height=0.42, r_belly=0.20, segs=12, mat_name=T1896, band="stone")

    ob = b.to_object(name)
    finalize_v3_arch_mesh(ob, bevel_width=0.032, grime_max_z=0.70,
                          imperfect={"seed": 21, "sag_z": 0.018, "slant_deg": 0.65, "swell_y": 0.012, "top_slope_z": 0.018, "sag_z_min": 0.55, "x_seam_lock": 1.90})
    cols = [
        add_ucx_box(name, 1, -2.00, 2.00, -0.32, 0.32, 0.0, 1.05),
        add_ucx_box(name, 2, -2.18, -1.50, -0.34, 0.36, 0.0, 2.00),
    ]
    return export_and_audit_v3(name, ob, cols, tri_limit=2400, min_z_check=1.95)


# ===========================================================================
# 2. SM_1896_CollapsedWall_BaleteArch_8m_V4 (W-2 Calle Escolta & N-1 NW Bastion)
# ===========================================================================
def build_collapsed_wall_balete_arch_8m_v4():
    name = "SM_1896_CollapsedWall_BaleteArch_8m_V4"
    reset_scene()
    b = V3ArchBuilder([T1896, STUCCO, PIEDRA])
    # Exact 8.0m span (X=-4.0..+4.0): stepped eroding 3.0..5.0m colonial garden wall + collapsed arch + gnarled balete roots!
    y0, y1 = 0.0, 0.72
    b.add_battered_zocalo(-4.00, -1.45, y0, y1, 0.0, 0.80, proj=0.12, mat_name=T1896)
    b.add_battered_zocalo(1.45, 4.00, y0, y1, 0.0, 0.80, proj=0.12, mat_name=T1896)
    # Stepped irregular eroded limewash/adobe left & right bastion wings (heavy Col.R peel -> AdobeBrickPeel!)
    b.add_box(-4.00, -2.40, y0, y1, 0.78, 4.75, STUCCO, "full", peel=0.90, grime=0.4, tint=0.5, ao_bias=0.94, subdiv_m=1.1)
    b.add_box(-2.42, -1.42, y0, y1, 0.78, 3.65, STUCCO, "full", peel=0.95, grime=0.4, tint=0.5, ao_bias=0.94, subdiv_m=1.0)
    b.add_box(1.42, 2.55, y0, y1, 0.78, 3.90, STUCCO, "full", peel=0.95, grime=0.4, tint=0.5, ao_bias=0.94, subdiv_m=1.0)
    b.add_box(2.53, 4.00, y0, y1, 0.78, 3.05, STUCCO, "full", peel=0.90, grime=0.4, tint=0.5, ao_bias=0.94, subdiv_m=1.0)
    # Broken stepped stone coping crowns + corner bastion pier at X=-3.75
    b.add_chamfered_column(-3.75, 0.34, 0.36, 0.42, 0.07, 0.0, 5.05, T1896, "stone", grime=0.8, ao_bias=0.92)
    b.add_ogee_moldura(-4.04, -2.38, y0, 4.66, 4.92, proj=0.14, mat_name=T1896, band="moldura_zocalo", y_back=y1 + 0.04)
    b.add_ogee_moldura(2.50, 4.02, y0, 2.98, 3.20, proj=0.12, mat_name=T1896, band="moldura_zocalo", y_back=y1 + 0.04)

    # Collapsed 10-segment colonial stone archway (center X=0.0, r_in=1.42m, z_spring=1.95m — crown partially broken open to dusk sky!)
    for px in (-1.52, 1.52):
        b.add_chamfered_column(px, 0.36, 0.26, 0.42, 0.06, 0.0, 2.02, T1896, "stone", grime=0.9, ao_bias=0.92)
        b.add_ogee_moldura(px - 0.30, px + 0.30, y0, 1.84, 2.04, proj=0.10, mat_name=T1896, band="moldura_zocalo", y_back=y1 + 0.05)
    # Build 9 surviving voussoirs (leaving a dramatic collapsed jagged notch at top-right i=2!)
    r_in, r_out, z_sp = 1.42, 1.78, 1.98
    for i in range(10):
        if i == 2:
            continue  # Authentic collapsed Spanish colonial archway notch!
        a0 = math.pi * (i / 10.0)
        a1 = math.pi * ((i + 1) / 10.0)
        rv = r_out + (0.05 if i % 2 == 0 else 0.0)
        pts = [
            (r_in * math.cos(a0), z_sp + r_in * math.sin(a0)),
            (rv * math.cos(a0), z_sp + rv * math.sin(a0)),
            (rv * math.cos(a1), z_sp + rv * math.sin(a1)),
            (r_in * math.cos(a1), z_sp + r_in * math.sin(a1)),
        ]
        b.add_prism_xz(pts, y0 - 0.04, y1 + 0.04, T1896, "stone", grime=0.0, ao_bias=0.88, bevel=True)

    # Ornate wrought-iron scrollwork security gate sealing the open collapsed arch (allows vista through!)
    b.add_box(-1.44, 1.44, 0.24, 0.44, 0.0, 0.72, T1896, "stone", grime=1.0, ao_bias=0.90)
    for k in range(9):
        gx = -1.20 + k * 0.30
        top_z = min(3.32, z_sp + math.sqrt(max(0.05, r_in * r_in - gx * gx)) - 0.06)
        b.add_cylinder((gx, 0.34, 0.70), (gx, 0.34, top_z), 0.017, 0.017, segs=6,
                       mat_name=T1896, band="wrought_iron_rejas", grime=0.0, ao_bias=0.84)
    for gz in (1.35, 2.02):
        b.add_box(-1.42, 1.42, 0.31, 0.37, gz - 0.022, gz + 0.022, T1896, "wrought_iron_rejas", grime=0.0, ao_bias=0.84, bevel=False)

    # V4.1 SCULPTED INTRAMUROS GNARLED BALETE / BANYAN ROOT CROWN & BUTTRESS NETWORK (Kills thin diagonal sticks!)
    # Thick organic gnarled banyan root knot cascading OVER the ruined bastion wall crest & branching sinuously across the stone!
    root_specs = [
        # Primary gnarled trunk-root cascading over broken wall top, winding S-curve across plaster & flaring into wide buttress foot
        (
            [(-2.95, 0.58, 4.78), (-2.88, 0.14, 4.55), (-2.68, -0.02, 3.60), (-2.18, -0.03, 2.50), (-2.42, -0.04, 1.38), (-2.28, -0.08, 0.55), (-2.55, -0.18, -0.02)],
            [0.145, 0.130, 0.105, 0.085, 0.095, 0.118, 0.165], 0.0,
        ),
        # Thick upper horizontal-draping root arm clasping the stepped adobe notch & twisting down into the left pier
        (
            [(-2.90, 0.18, 4.50), (-2.45, 0.06, 3.78), (-1.98, 0.00, 3.35), (-1.78, -0.02, 2.45), (-1.92, -0.03, 1.40), (-1.76, -0.10, 0.45), (-1.96, -0.17, -0.02)],
            [0.115, 0.095, 0.078, 0.068, 0.074, 0.094, 0.130], 1.4,
        ),
        # Intertwined outer bastion root coiling organically around the left stone corner down onto the battered zocalo
        (
            [(-3.12, 0.42, 4.72), (-3.22, 0.04, 3.92), (-2.96, -0.03, 2.88), (-3.24, -0.03, 1.82), (-3.02, -0.06, 0.78), (-3.18, -0.16, -0.02)],
            [0.120, 0.096, 0.076, 0.072, 0.088, 0.135], 2.9,
        ),
        # Secondary sinuous root fork splitting off the primary trunk at mid-height and gripping the zocalo ledge
        (
            [(-2.22, -0.02, 2.48), (-2.56, -0.025, 1.95), (-2.78, -0.035, 1.18), (-2.68, -0.11, 0.40), (-2.84, -0.18, -0.02)],
            [0.064, 0.056, 0.058, 0.076, 0.108], 4.1,
        ),
        # Right-wing creeping banyan root draping across the broken stone coping down to the right zocalo
        (
            [(1.76, 0.50, 3.96), (1.82, 0.08, 3.68), (2.18, -0.02, 2.75), (1.96, -0.03, 1.72), (2.26, -0.05, 0.78), (2.10, -0.15, -0.02)],
            [0.125, 0.102, 0.082, 0.074, 0.092, 0.132], 5.2,
        ),
    ]
    for cpts, r_ctrl, ph in root_specs:
        b.add_tapered_root_sweep(cpts, r_ctrl, segs=10, subdiv_per_seg=3, mat_name=T1896, band="narra",
                                 grime=0.35, ao_bias=0.92, gnarl_amp=0.16, phase=ph)

    # Raised terraced heritage garden soil/stone planter bed directly behind the ruined wall (Y=+0.70..+2.05m, V5 peel=0.95 -> 92% dark soil!)
    b.add_box(-3.80, 3.80, 0.70, 2.05, -0.03, 1.25, PIEDRA, "full", peel=0.95, grime=0.8, tint=0.45, ao_bias=0.88, subdiv_m=0.90)
    # V5 ZERO-FLOAT QUAY RETAINING WALL (#193 P-03): seals NW Shot9 water leak completely down to Z=-1.85m below Estero water!
    # Staggered Z=-0.015 (>=15mm clear of Z=0.00 & Z=-0.03) and wider X/Y -> 0 coplanar faces!
    b.add_box(-4.06, 4.06, -0.24, 2.12, -1.85, -0.015, T1896, "stone", grime=1.0, ao_bias=0.84, subdiv_m=1.6, bevel=False)
    b.add_seam_backing_flanges(-4.00, 4.00, y0, y1, 0.0, 3.00, STUCCO, "full", ext_x=0.018, base_tuck=0.032)

    ob = b.to_object(name)
    finalize_v3_arch_mesh(ob, bevel_width=0.032, grime_max_z=0.70)
    cols = [add_ucx_box(name, 1, -4.00, 4.00, -0.08, 0.85, 0.0, 5.05)]
    return export_and_audit_v3(name, ob, cols, tri_limit=5200, min_z_check=4.80)


# ===========================================================================
# 3. SM_1896_RecessedRehasAlcove_4m_V4 (W-1 Botica / W-4 A Cloister / N-3 Quay — 2.2m Deep Real Interior!)
# ===========================================================================
def build_recessed_rehas_alcove_4m_v4():
    name = "SM_1896_RecessedRehasAlcove_4m_V4"
    reset_scene()
    b = V3ArchBuilder([T1896, STUCCO, PIEDRA, TEJA])
    # Exact 4.0m W (-2..+2) x 2.20m DEEP recessed interior (Y=0..+2.20) behind bulging wrought-iron rehas!
    y_front, y_back = 0.0, 2.20
    # Front stone piers + 12-seg arched opening framing the deep lit colonial shop/shrine diorama
    b.add_battered_zocalo(-2.00, -1.26, y_front, 0.56, 0.0, 0.76, proj=0.11, mat_name=T1896)
    b.add_battered_zocalo(1.26, 2.00, y_front, 0.56, 0.0, 0.76, proj=0.11, mat_name=T1896)
    b.add_box(-2.00, -1.28, y_front, 0.56, 0.74, 2.22, STUCCO, "full", peel=0.75, grime=0.35, tint=0.5, ao_bias=0.95, subdiv_m=1.1)
    b.add_box(1.28, 2.00, y_front, 0.56, 0.74, 2.22, STUCCO, "full", peel=0.75, grime=0.35, tint=0.5, ao_bias=0.95, subdiv_m=1.1)
    b.add_arch_opening(0.0, r_in=1.28, r_out=1.60, z_spring=2.20, z_top=3.75,
                       x_min=-2.00, x_max=2.00, y0=y_front, y1=0.56,
                       mat_trim=T1896, mat_wall=STUCCO, n_seg=12, keystone=True, impost=True, wall_band="full")

    # REAL 2.2m DEEP INTERIOR ALCOVE: floor, side walls, back wall, oiled narra apothecary counter + V9 Colonial Shuttered Capiz Window!
    b.add_box(-2.00, 2.00, y_front, y_back, -0.14, 0.04, PIEDRA, "full", peel=0.42, grime=0.8, ao_bias=0.82, subdiv_m=0.80, bevel=False)
    # V5 Perimeter Foundation Retaining Skirt (#193 P-22): solid stone quay base to Z=-1.65m!
    b.add_box(-2.02, 2.02, -0.08, y_back + 0.04, -1.65, -0.12, T1896, "stone", grime=1.0, ao_bias=0.84, subdiv_m=1.6)
    b.add_seam_backing_flanges(-2.00, 2.00, y_front, 0.56, 0.0, 7.20, STUCCO, "full", ext_x=0.018, base_tuck=0.032)
    for sx0, sx1 in ((-2.00, -1.68), (1.68, 2.00)):
        b.add_box(sx0, sx1, 0.54, y_back, 0.0, 3.74, STUCCO, "full", peel=0.4, grime=0.6, ao_bias=0.80)
    b.add_box(-1.74, 1.74, y_back - 0.24, y_back, 0.0, 3.74, STUCCO, "full", peel=0.5, grime=0.5, ao_bias=0.72)
    b.add_box(-2.00, 2.00, 0.54, y_back, 3.48, 3.80, T1896, "narra", grime=0.0, ao_bias=0.72, bevel=False)

    # V9 Defect #2: Authentic recessed 1896 Spanish-Filipino colonial window reveal + dark matte Narra timber frame +
    # recessed capiz lattice panes + open/ajar louvered persiana shutters behind the wrought-iron rejas!
    # 1. Molded stone sill & inner matte Narra window jamb casings lining the arched opening (Y=0.34..0.60)
    b.add_box(-1.32, 1.32, 0.02, 0.62, 0.78, 0.88, T1896, "moldura_zocalo", grime=0.4, ao_bias=0.88, bevel=False)
    for jx0, jx1 in ((-1.30, -1.16), (1.16, 1.30)):
        b.add_box(jx0, jx1, 0.34, 0.60, 0.86, 2.26, T1896, "narra", grime=0.2, ao_bias=0.76, bevel=False)

    # 2. Interior oiled matte Narra counter (Y=0.84..1.36, Z=0.02..1.04) seated cleanly below the recessed rear window
    b.add_box(-1.35, 1.35, 0.84, 1.36, 0.02, 1.00, T1896, "narra", grime=0.4, ao_bias=0.78)
    b.add_box(-1.40, 1.40, 0.80, 1.40, 0.98, 1.06, T1896, "narra", grime=0.0, ao_bias=0.84)

    # 3. Recessed rear-wall colonial framed Capiz & louvered Persiana window (Y=1.74..1.96, Z=1.08..3.32) — ZERO blank wall behind rejas!
    # Molded stone window sill & carved dentil cornice header
    b.add_box(-1.32, 1.32, 1.72, 1.96, 1.08, 1.20, T1896, "moldura_zocalo", grime=0.0, ao_bias=0.82, bevel=False)
    b.add_box(-1.36, 1.36, 1.72, 1.96, 3.18, 3.36, T1896, "moldura_cornice_dentils", grime=0.0, ao_bias=0.80, bevel=False)
    # Recessed dark-shadowed Capiz shell-grid window backing (Y=1.88..1.96, Z=1.18..3.20)
    b.add_box(-1.18, 1.18, 1.88, 1.96, 1.18, 3.20, T1896, "capiz_lattice_9cm", grime=0.0, ao_bias=0.64, u_scale=0.55, bevel=False)
    # Matte Narra outer window casing stiles, top/bottom rails, center mullion & cross muntins (Y=1.80..1.90)
    for mx in (-1.20, 0.0, 1.20):
        b.add_box(mx - 0.065, mx + 0.065, 1.80, 1.90, 1.18, 3.20, T1896, "narra", grime=0.0, ao_bias=0.74, bevel=False)
    for mz in (1.22, 1.86, 2.52, 3.16):
        b.add_box(-1.20, 1.20, 1.80, 1.90, mz - 0.045, mz + 0.045, T1896, "narra", grime=0.0, ao_bias=0.74, bevel=False)
    # Twin matte Narra louvered persiana interior shutters swung slightly ajar framing the dark capiz panes!
    b.add_box(-1.18, -0.70, 1.70, 1.80, 1.22, 3.14, T1896, "ventanilla_persianas", grime=0.0, ao_bias=0.76,
              rot_euler=(0.0, 0.0, math.radians(-22.0)), pivot=(-1.16, 1.78, 2.18), bevel=False)
    b.add_box(0.70, 1.18, 1.70, 1.80, 1.22, 3.14, T1896, "ventanilla_persianas", grime=0.0, ao_bias=0.76,
              rot_euler=(0.0, 0.0, math.radians(16.0)), pivot=(1.16, 1.78, 2.18), bevel=False)
    # Lower apothecary display shelf beneath window sill on side bays
    b.add_box(-1.54, 1.54, 1.56, 1.88, 1.06, 1.12, T1896, "narra", grime=0.0, ao_bias=0.74, bevel=False)

    # Bulging curved 'Rejas na Buntis' wrought-iron belly grille sealing front arch (Ø32mm AA-safe!)
    b.add_box(-1.30, 1.30, 0.06, 0.32, 0.02, 0.80, T1896, "stone", grime=0.9, ao_bias=0.88)
    for i in range(9):
        gx = -1.04 + i * 0.26
        top_z = min(3.42, 2.20 + math.sqrt(max(0.05, 1.28 * 1.28 - gx * gx)) - 0.04)
        path = [(gx, 0.14, top_z), (gx, 0.12, 1.88), (gx, -0.06, 1.42), (gx, -0.14, 1.12), (gx, 0.12, 0.78)]
        b.add_tube_path(path, radius=0.017, segs=6, mat_name=T1896, band="wrought_iron_rejas", ao_bias=0.84)
    for gy, gz in ((0.12, 2.15), (-0.08, 1.36)):
        b.add_box(-1.30, 1.30, gy - 0.02, gy + 0.02, gz - 0.022, gz + 0.022, T1896, "wrought_iron_rejas", grime=0.0, ao_bias=0.84, bevel=False)

    # Upper 2F stucco wall + capiz gallery + scalloped 3D terracotta teja roof skirt (Z=3.75..8.45m)!
    b.add_ogee_moldura(-2.02, 2.02, y_front, 3.68, 3.96, proj=0.16, mat_name=T1896, band="moldura_zocalo", y_back=y_back)
    b.add_box(-2.00, 2.00, y_front, 1.10, 3.94, 7.25, STUCCO, "full", peel=0.45, grime=0.0, tint=0.5, ao_bias=0.94, subdiv_m=1.2)
    b.add_ogee_moldura(-1.45, 1.45, y_front, 4.70, 4.86, proj=0.12, mat_name=T1896, band="moldura_zocalo", y_back=0.18)
    b.add_box(-1.34, 1.34, y_front - 0.04, 0.12, 4.84, 6.45, T1896, "capiz_lattice_9cm", grime=0.0, ao_bias=0.82, bevel=False)
    eave_yz = [(-0.92, 7.18), (1.15, 8.55), (1.15, 8.32), (-0.92, 7.02)]
    b.add_prism_yz(eave_yz, -2.02, 2.02, TEJA, "full", grime=0.0, ao_bias=0.94, bevel=False)
    b.add_scalloped_teja_eave(-1.90, 1.90, -0.92, 7.19, slope_dy=0.24, slope_dz=0.18, step_m=0.22, mat_name=T1896, axis="X")
    b.add_alulod_gutter(-2.00, 2.00, -1.02, 7.08, mat_name=T1896)
    # V6.2 Chipped right zocalo stone corner + layered stucco break patch + subtle roof eave sag!
    b.add_chipped_corner_box(1.36, 1.96, y_front - 0.16, 0.14, -0.018, 0.80, T1896, "stone",
                             chip_specs=[((1, -1, 1), 0.100)], grime=1.0, ao_bias=0.92)
    b.add_stucco_relief_patch(-1.76, -1.32, y_front, 1.15, 2.15, STUCCO, depth=0.026, seed=23.2)

    ob = b.to_object(name)
    finalize_v3_arch_mesh(ob, bevel_width=0.032, overhang_z=3.68, grime_max_z=0.70, planar_uv2=True,
                          imperfect={"seed": 23, "sag_z": 0.036, "slant_deg": -0.85, "swell_y": 0.015, "top_slope_z": 0.030, "x_seam_lock": 1.92})
    cols = [add_ucx_box(name, 1, -2.00, 2.00, -0.08, y_back, 0.0, 8.55)]
    return export_and_audit_v3(name, ob, cols, tri_limit=3600, min_z_check=8.40)


# ===========================================================================
# 4. SM_1896_SeaWallLoggia_ArchBay_4m_V4 (W-3 Open Arched Manila Bay Sea-Wall Terrace!)
# ===========================================================================
def build_seawall_loggia_archbay_4m_v4():
    name = "SM_1896_SeaWallLoggia_ArchBay_4m_V4"
    reset_scene()
    b = V3ArchBuilder([T1896, STUCCO, PIEDRA, TEJA])
    # Exact 4.0m W (-2..+2) x 2.50m D: 100% OPEN arched sea-wall terrace overlooking Manila Bay dusk water!
    b.add_box(-2.00, 2.00, -0.15, 2.50, -0.35, 0.0, PIEDRA, "full", peel=0.55, grime=0.6, tint=0.4, ao_bias=0.92, subdiv_m=0.70)
    # V5 Deep Manila Bay Seawall Retaining Footing (Z=-1.75..-0.33, #193 P-22!)
    b.add_box(-2.02, 2.02, -0.12, 2.54, -1.75, -0.33, T1896, "stone", grime=1.0, ao_bias=0.84, subdiv_m=1.6)
    b.add_seam_backing_flanges(-2.00, 2.00, 0.06, 0.70, 2.56, 4.52, STUCCO, "full", ext_x=0.018, base_tuck=0.0)
    # Two stout V6.2 ASYMMETRIC stone arcade piers (left thicker 0.37m vs right 0.31m!) + chipped left plinth!
    for px, pw_s in ((-1.72, 0.37), (1.72, 0.31)):
        b.add_chamfered_column(px, 0.38, pw_s, 0.38, 0.07, 0.0, 0.80, T1896, "stone", grime=1.0, ao_bias=0.92)
        b.add_chamfered_column(px, 0.38, pw_s - 0.06, 0.32, 0.06, 0.78, 2.58, STUCCO, "full", peel=0.55, grime=0.2, tint=0.45, ao_bias=0.95)
    b.add_chipped_corner_box(-2.12, -1.34, -0.02, 0.78, -0.018, 0.82, T1896, "stone",
                             chip_specs=[((1, -1, 1), 0.110)], grime=1.0, ao_bias=0.92)
    b.add_arch_opening(0.0, r_in=1.44, r_out=1.78, z_spring=2.56, z_top=4.55,
                       x_min=-2.00, x_max=2.00, y0=0.06, y1=0.70,
                       mat_trim=T1896, mat_wall=STUCCO, n_seg=12, keystone=True, impost=True, wall_band="full")
    # V5 #192 §A.3: 0.64m solid stone sea-wall knee + graceful open wrought-iron rejas (0.64..1.05m — kills 18cm squashed balusters!)
    b.add_battered_zocalo(-2.00, 2.00, 1.98, 2.42, 0.0, 0.40, proj=0.08, mat_name=T1896)
    b.add_box(-2.00, 2.00, 1.98, 2.42, 0.38, 0.60, STUCCO, "full", peel=0.60, grime=0.4, tint=0.45, ao_bias=0.94, subdiv_m=1.2)
    b.add_ogee_moldura(-2.02, 2.02, 1.98, 0.55, 0.64, proj=0.07, mat_name=T1896, band="moldura_zocalo", y_back=2.46)
    b.add_cylinder((-1.98, 2.20, 1.04), (1.98, 2.20, 1.04), 0.025, 0.025, segs=8, mat_name=T1896, band="wrought_iron_rejas", ao_bias=0.92)
    b.add_cylinder((-1.98, 2.20, 0.72), (1.98, 2.20, 0.72), 0.017, 0.017, segs=6, mat_name=T1896, band="wrought_iron_rejas", ao_bias=0.88)
    for i in range(12):
        bx = -1.82 + i * 0.33
        b.add_cylinder((bx, 2.20, 0.63), (bx, 2.20, 1.04), 0.014, 0.014, segs=6, mat_name=T1896, band="wrought_iron_rejas", ao_bias=0.90)

    # Molded cornice + timber ceiling rafters + V8 horizontal Narra ceiling soffit + recessed stucco gable V-fill (seals 1.42m hollow roof!)
    b.add_ogee_moldura(-2.02, 2.02, 0.06, 4.48, 4.78, proj=0.16, mat_name=T1896, band="moldura_cornice_dentils", y_back=2.45)
    for rx in (-1.58, -0.52, 0.52, 1.58):
        b.add_box(rx - 0.08, rx + 0.08, 0.72, 2.38, 4.30, 4.54, T1896, "narra", grime=0.0, ao_bias=0.78)
    b.add_box(-1.98, 1.98, 0.08, 2.40, 4.48, 4.62, T1896, "narra", grime=0.0, ao_bias=0.76, bevel=False)
    b.add_prism_yz([(0.08, 4.58), (2.40, 4.58), (2.40, 4.84), (1.15, 5.84), (0.08, 5.06)],
                   -1.96, 1.96, STUCCO, "full", peel=0.35, grime=0.0, tint=0.48, ao_bias=0.90, bevel=False)
    roof_yz = [(-0.78, 4.66), (1.15, 6.08), (2.92, 4.66), (2.92, 4.46), (1.15, 5.84), (-0.78, 4.46)]
    b.add_prism_yz(roof_yz, -2.02, 2.02, TEJA, "full", grime=0.0, ao_bias=0.94, bevel=False)
    b.add_cylinder((-2.04, 1.15, 6.12), (2.04, 1.15, 6.12), 0.12, 0.12, segs=8, mat_name=T1896, band="terracotta_teja", ao_bias=0.96)
    b.add_scalloped_teja_eave(-1.90, 1.90, -0.78, 4.67, slope_dy=0.25, slope_dz=0.19, step_m=0.22, mat_name=T1896, axis="X")
    b.add_scalloped_teja_eave(-1.90, 1.90, 2.92, 4.67, slope_dy=-0.25, slope_dz=0.19, step_m=0.22, mat_name=T1896, axis="X")
    b.add_alulod_gutter(-2.00, 2.00, -0.88, 4.56, mat_name=T1896)

    ob = b.to_object(name)
    finalize_v3_arch_mesh(ob, bevel_width=0.032, overhang_z=4.35, grime_max_z=0.70, planar_uv2=True,
                          imperfect={"seed": 24, "sag_z": 0.038, "slant_deg": 0.80, "swell_y": 0.015, "top_slope_z": -0.028, "x_seam_lock": 1.92})
    cols = [
        add_ucx_box(name, 1, -2.00, -1.42, 0.0, 0.72, 0.0, 4.78),
        add_ucx_box(name, 2, 1.42, 2.00, 0.0, 0.72, 0.0, 4.78),
        add_ucx_box(name, 3, -2.00, 2.00, 1.96, 2.46, 0.0, 1.05),
    ]
    return export_and_audit_v3(name, ob, cols, tri_limit=3400, min_z_check=6.00)


# ===========================================================================
# 5. SM_1896_AngledPlazaWall_ParkFence_6m_V4 (S-2 / S-3 Attacker Spawn South Open Park Vista & Pergola!)
# ===========================================================================
def build_angled_plaza_wall_park_fence_6m_v4():
    name = "SM_1896_AngledPlazaWall_ParkFence_6m_V4"
    reset_scene()
    b = V3ArchBuilder([T1896, STUCCO, PIEDRA])
    # Exact 6.0m W (-3.0..+3.0): battered stone dwarf wall (0.85m) + ornate wrought-iron park fence (2.50m) + twin gate piers + timber pergola!
    # V5 Perimeter Foundation Retaining Skirt (Z=-1.65..0.02, #193 P-22!)
    b.add_box(-3.04, 3.04, -0.34, 0.34, -1.65, 0.02, T1896, "stone", grime=1.0, ao_bias=0.84, subdiv_m=1.6)
    b.add_battered_zocalo(-2.55, 2.55, -0.24, 0.26, 0.0, 0.50, proj=0.10, mat_name=T1896)
    b.add_box(-2.55, 2.55, -0.22, 0.24, 0.48, 0.80, STUCCO, "full", peel=0.65, grime=0.6, tint=0.45, ao_bias=0.94, subdiv_m=1.2)
    b.add_ogee_moldura(-2.58, 2.58, -0.22, 0.74, 0.86, proj=0.08, mat_name=T1896, band="moldura_zocalo", y_back=0.30)

    # Ornate wrought-iron Manila park spear fence (Z=0.85..2.50m, Ø28mm AA-safe bars + upper scroll ring finials!)
    for gz in (1.02, 2.26):
        b.add_box(-2.60, 2.60, -0.028, 0.028, gz - 0.024, gz + 0.024, T1896, "wrought_iron_rejas", grime=0.0, ao_bias=0.86, bevel=False)
    for i in range(19):
        fx = -2.34 + i * 0.26
        tip_h = 2.52 if i % 2 == 0 else 2.40
        b.add_cylinder((fx, 0.0, 0.84), (fx, 0.0, tip_h), 0.015, 0.015, segs=6,
                       mat_name=T1896, band="wrought_iron_rejas", grime=0.0, ao_bias=0.86)
        # Sculpted spearhead finial cone at top
        b.add_cylinder((fx, 0.0, tip_h - 0.02), (fx, 0.0, tip_h + 0.09), 0.024, 0.004, segs=6,
                       mat_name=T1896, band="brass_bevel", grime=0.0, ao_bias=0.92)
    for cx in (-1.82, -0.78, 0.26, 1.30):
        arc = [(cx + 0.24 * math.cos(math.pi * k / 6.0), 0.0, 2.02 + 0.18 * math.sin(math.pi * k / 6.0)) for k in range(7)]
        b.add_tube_path(arc, radius=0.014, segs=5, mat_name=T1896, band="wrought_iron_rejas", ao_bias=0.86)

    # Twin V6.2 ASYMMETRIC Heritage Time-Fork Gate Piers (left 2.48m vs right 2.38m + chipped left base!) + pergola sag!
    for px, ph_t in ((-2.76, 2.48), (2.76, 2.38)):
        b.add_chamfered_column(px, 0.0, 0.36, 0.36, 0.08, 0.0, 0.80, T1896, "stone", grime=1.0, ao_bias=0.92)
        b.add_chamfered_column(px, 0.0, 0.30, 0.30, 0.06, 0.78, ph_t, STUCCO, "full", peel=0.55, grime=0.0, tint=0.45, ao_bias=0.95)
        b.add_chamfered_column(px, 0.0, 0.38, 0.38, 0.08, ph_t - 0.02, ph_t + 0.14, T1896, "moldura_zocalo", grime=0.0, ao_bias=0.96)
        b.add_baroque_urn(px, 0.0, ph_t + 0.12, height=0.44, r_belly=0.20, segs=12, mat_name=T1896, band="stone")
    b.add_chipped_corner_box(-3.16, -2.38, -0.39, 0.39, -0.018, 0.82, T1896, "stone",
                             chip_specs=[((1, -1, 1), 0.105)], grime=1.0, ao_bias=0.92)
    # Overhead weathered hardwood bougainvillea pergola header & cross-rafters framing the South sky!
    for py in (-0.28, 0.28):
        b.add_box(-3.00, 3.00, py - 0.075, py + 0.075, 2.68, 2.86, T1896, "narra", grime=0.0, ao_bias=0.86)
    for k in range(7):
        rx = -2.40 + k * 0.80
        b.add_box(rx - 0.055, rx + 0.055, -0.78, 0.78, 2.84, 2.98, T1896, "narra", grime=0.0, ao_bias=0.88)

    ob = b.to_object(name)
    finalize_v3_arch_mesh(ob, bevel_width=0.030, grime_max_z=0.70,
                          imperfect={"seed": 25, "sag_z": 0.036, "slant_deg": 0.70, "swell_y": 0.014, "top_slope_z": 0.025, "sag_z_min": 2.10, "x_seam_lock": 2.90})
    cols = [add_ucx_box(name, 1, -3.00, 3.00, -0.36, 0.36, 0.0, 2.98)]
    return export_and_audit_v3(name, ob, cols, tri_limit=3400, min_z_check=2.90)


# ===========================================================================
# 6. SM_2026_DPWH_RoadworkHoarding_6m_V4 (E-2 East Avenida Roadwork Hoarding + Jersey Barriers + Scaffolding + Trapal!)
# ===========================================================================
def build_dpwh_roadwork_hoarding_6m_v4():
    name = "SM_2026_DPWH_RoadworkHoarding_6m_V4"
    reset_scene()
    b = V3ArchBuilder([T2026, CONC, YERO, LRT_BLUE])
    # Exact 6.0m W (-3.0..+3.0): corrugated galvanized hoarding (2.48m H) + 2 beveled concrete Jersey barriers + bamboo/GI scaffolding + blue trapal!
    # Main corrugated galvanized roadwork hoarding panels + V5 deep concrete footing skirt (Z=-1.65..-0.018, 0 coplanar!)
    b.add_box(-3.06, 3.06, -0.90, 1.56, -1.65, -0.018, CONC, "full", grime=1.0, ao_bias=0.82, subdiv_m=2.0, bevel=False)
    b.add_box(-2.98, 2.98, 0.02, 0.14, 0.10, 2.46, YERO, "full", peel=0.45, grime=0.9, ao_bias=0.90, subdiv_m=1.5)
    b.add_box(-3.00, 3.00, -0.02, 0.18, 0.0, 0.36, T2026, "curb_yb", grime=1.0, ao_bias=0.92)
    b.add_box(-3.00, 3.00, -0.01, 0.16, 2.38, 2.50, T2026, "truss_steel", grime=0.0, ao_bias=0.90)
    for px in (-2.86, -1.43, 0.0, 1.43, 2.86):
        b.add_box(px - 0.06, px + 0.06, -0.04, 0.22, 0.0, 2.56, T2026, "truss_steel", grime=0.8, ao_bias=0.86)

    # Two chunky smooth-beveled DPWH concrete Jersey barriers angled subtly in front of hoarding (0.85m H at Y=-0.56!)
    jb_yz_f = [(y - 0.56, z) for y, z in [(-0.26, 0.0), (0.26, 0.0), (0.26, 0.18), (0.14, 0.34), (0.10, 0.85), (-0.10, 0.85), (-0.14, 0.34), (-0.26, 0.18)]]
    for jx0, jx1 in ((-2.65, -0.55), (0.45, 2.55)):
        b.add_prism_yz(jb_yz_f, jx0, jx1, CONC, "full", peel=0.35, grime=1.0, ao_bias=0.92)
        b.add_box(jx0 + 0.06, jx1 - 0.06, -0.68, -0.44, 0.66, 0.80, T2026, "curb_rw", grime=0.0, ao_bias=0.96, bevel=False)

    # Asymmetric Manila GI-pipe / bamboo scaffolding tower rising behind hoarding to 7.45m + draped royal-blue trapal!
    for sx in (-2.60, -0.90, 0.85, 2.55):
        h_top = 7.45 if sx < 1.5 else 5.85
        b.add_cylinder((sx, 0.42, 0.0), (sx + 0.04, 0.42, h_top), 0.040, 0.036, segs=6, mat_name=T2026, band="truss_steel", grime=0.6, ao_bias=0.88)
        b.add_cylinder((sx, 1.42, 0.0), (sx + 0.04, 1.42, h_top - 0.15), 0.040, 0.036, segs=6, mat_name=T2026, band="truss_steel", grime=0.6, ao_bias=0.86)
        for hz in (2.55, 4.45, 6.25):
            if hz < h_top - 0.15:
                b.add_cylinder((sx, 0.36, hz), (sx, 1.46, hz), 0.032, 0.032, segs=6, mat_name=T2026, band="truss_steel", ao_bias=0.86)
    for hz, x_end in ((2.55, 2.65), (4.45, 2.65), (6.25, 0.95)):
        b.add_cylinder((-2.65, 0.42, hz), (x_end, 0.42, hz), 0.034, 0.034, segs=6, mat_name=T2026, band="truss_steel", ao_bias=0.88)
        b.add_cylinder((-2.65, 1.42, hz), (x_end, 1.42, hz), 0.034, 0.034, segs=6, mat_name=T2026, band="truss_steel", ao_bias=0.86)
    # Cross-brace diagonal scaffolding poles + catwalk planks + draped royal-blue trapal tarpaulin!
    b.add_cylinder((-2.60, 0.42, 2.55), (-0.90, 0.42, 4.45), 0.028, 0.028, segs=6, mat_name=T2026, band="truss_steel", ao_bias=0.86)
    b.add_cylinder((-0.90, 0.42, 4.45), (0.85, 0.42, 6.25), 0.028, 0.028, segs=6, mat_name=T2026, band="truss_steel", ao_bias=0.86)
    # V6 Rank #14 Sculpted DPWH Roadwork Hoarding: sculpted doubly-curved wind-draped blue trapal (kills flat 6cm slab!)
    b.add_box(-2.60, 2.55, 0.46, 1.36, 4.46, 4.54, T2026, "concrete_rc", grime=0.0, ao_bias=0.88, bevel=False)
    b.add_sculpted_draped_tarp(-2.58, 0.84, 0.34, 2.58, 6.20, mat_name=LRT_BLUE, nx=6, nz=7, billow_y=0.11, seed=2.4)
    # V6.2 Proud slightly crooked replacement GI hoarding sheet + chipped concrete curb on left Jersey barrier!
    b.add_box(-1.35, -0.05, -0.015, 0.12, 0.26, 2.48, YERO, "full", peel=0.55, grime=0.85, ao_bias=0.94,
              rot_euler=(0.0, math.radians(1.6), 0.0), pivot=(-0.70, 0.05, 1.37), bevel=False)
    b.add_chipped_corner_box(-2.68, -2.04, -0.84, -0.28, -0.016, 0.86, CONC, "full",
                             chip_specs=[((-1, -1, 1), 0.105)], grime=1.0, ao_bias=0.92)
    b.add_seam_backing_flanges(-3.00, 3.00, 0.02, 0.16, 0.0, 2.44, YERO, "full", ext_x=0.022, base_tuck=0.032)

    ob = b.to_object(name)
    finalize_v3_arch_mesh(ob, bevel_width=0.032, grime_max_z=0.70,
                          imperfect={"seed": 26, "sag_z": 0.026, "slant_deg": -0.95, "swell_y": 0.016, "top_slope_z": 0.028, "x_seam_lock": 2.90})
    cols = [
        add_ucx_box(name, 1, -3.00, 3.00, -0.84, 0.30, 0.0, 2.56),
        add_ucx_box(name, 2, -2.75, 2.75, 0.30, 1.50, 0.0, 7.45),
    ]
    return export_and_audit_v3(name, ob, cols, tri_limit=3400, min_z_check=7.20)


# ===========================================================================
# 7. SM_2026_BarangayOutpost_SariSari_6m_V4 (E-1 SE Spawn & S-4 Civic Outpost + 1.6m Recessed Sari-Sari!)
# ===========================================================================
def build_barangay_outpost_sarisari_6m_v4():
    name = "SM_2026_BarangayOutpost_SariSari_6m_V4"
    reset_scene()
    b = V3ArchBuilder([T2026, CONC, CHB, YERO, LRT_BLUE])
    # Exact 6.0m W (-3.0..+3.0) x 2.50m D (Y=0..+2.50) x 4.50m H (+ abang rebar up to 5.45m!)
    # Left half (-3.0..0.0): Shaded civic Barangay Tanod outpost porch w/ chamfered RC columns & concrete bench!
    for cx in (-2.74, -0.18, 2.74):
        b.add_chamfered_column(cx, 0.18, 0.18, 0.18, 0.04, 0.0, 3.25, CONC, "full", grime=1.0, ao_bias=0.92)
        b.add_chamfered_column(cx, 0.18, 0.20, 0.20, 0.04, 0.0, 0.78, T2026, "curb_yb", grime=1.0, ao_bias=0.94, bevel=False)
    # Recessed back wall (Y=1.75..2.45) + side end walls + floor slab + V5 deep concrete foundation skirt (Z=-1.65..-0.12)!
    b.add_box(-3.02, 3.02, -0.04, 2.48, -1.65, -0.12, CONC, "full", grime=1.0, ao_bias=0.82, subdiv_m=2.0)
    b.add_box(-3.00, 3.00, 0.0, 2.45, -0.14, 0.04, CONC, "full", grime=0.9, ao_bias=0.86, bevel=False)
    b.add_box(-2.72, 2.72, 1.80, 2.45, 0.02, 3.26, CONC, "full", peel=0.50, grime=0.8, ao_bias=0.82, subdiv_m=1.4)
    for sx0, sx1 in ((-3.00, -2.65), (2.65, 3.00)):
        b.add_box(sx0, sx1, 0.38, 2.45, 0.02, 3.26, CHB, "full", peel=0.45, grime=0.8, ao_bias=0.86)
    # Barangay concrete waiting bench on left porch + bulletin board frame on back wall
    b.add_box(-2.50, -0.55, 0.95, 1.55, 0.02, 0.48, CONC, "full", grime=0.9, ao_bias=0.90)
    b.add_box(-2.35, -0.65, 1.72, 1.82, 1.25, 2.35, LRT_BLUE, "full", grime=0.0, ao_bias=0.88)

    # Right half (0.0..+2.80): Recessed Sari-Sari counter (0..1.05m) + steel rehas window grille + interior shelves!
    b.add_box(-0.08, 2.68, 0.12, 0.85, 0.02, 1.04, CHB, "full", peel=0.4, grime=1.0, ao_bias=0.90)
    b.add_box(-0.14, 2.74, 0.0, 0.90, 1.00, 1.10, T2026, "concrete_rc", grime=0.0, ao_bias=0.95)
    for k in range(8):
        gx = 0.18 + k * 0.34
        b.add_cylinder((gx, 0.20, 1.08), (gx, 0.20, 2.52), 0.017, 0.017, segs=6, mat_name=T2026, band="truss_steel", ao_bias=0.84)
    for gz in (1.56, 2.04):
        b.add_box(-0.06, 2.66, 0.18, 0.22, gz - 0.018, gz + 0.018, T2026, "truss_steel", grime=0.0, ao_bias=0.84, bevel=False)
    for sz in (1.35, 1.95):
        b.add_box(0.10, 2.55, 1.48, 1.82, sz - 0.03, sz + 0.03, T2026, "concrete_rc", grime=0.0, ao_bias=0.78, bevel=False)

    # V6.2 Sculpted Barangay Outpost: asymmetric capitals, uneven sagging corrugated yero canopy, excess concrete pour lip & stepped CHB!
    for cx, cw in ((-2.74, 0.27), (-0.18, 0.23), (2.74, 0.25)):
        b.add_chamfered_column(cx, 0.18, cw, cw, 0.05, 3.04, 3.22, T2026, "concrete_rc", grime=0.0, ao_bias=0.92)
    b.add_box(-3.00, 3.00, -0.02, 2.45, 3.16, 3.52, CONC, "full", grime=0.0, ao_bias=0.90, subdiv_m=1.5)
    b.add_box(-3.04, 3.04, -0.10, 0.04, 3.12, 3.44, LRT_BLUE, "full", grime=0.0, ao_bias=0.94)
    b.add_box(-3.04, 3.04, -0.12, 0.04, 3.02, 3.14, T2026, "lrt_yellow_v", grime=0.0, ao_bias=0.96, bevel=False)
    b.add_excess_pour_lip(-2.86, 2.86, -0.10, 3.50, T2026, band="concrete_rc", seed=27.3, max_proj=0.058, max_drop=0.068)
    # Uneven overlapping corrugated yero awning (4 sheets w/ sag, slant & jutting edge!)
    b.add_uneven_yero_canopy(-2.98, 2.98, -1.12, 0.04, 2.56, 3.12, mat_name=YERO, sag_z=0.045, slant_z=-0.055, sheet_jut=0.072, n_sheets=4, seed=2.7)
    for sx in (-2.75, -0.18, 2.75):
        b.add_cylinder((sx, 0.16, 2.15), (sx, -1.00, 2.60), 0.028, 0.028, segs=6, mat_name=T2026, band="truss_steel", ao_bias=0.88)
    # Unfinished CHB 2F starter parapet (3.50..4.52m) + V6.2 jagged stepped CHB extension + 2 exposed rusted abang rebar cages!
    b.add_box(-2.96, 2.96, 0.04, 2.42, 3.50, 4.46, CHB, "full", peel=0.55, grime=0.0, ao_bias=0.94, subdiv_m=1.5)
    b.add_unfinished_chb_stepped_course(0.06, 0.42, 4.44, [(-2.60, -0.85, 0.48), (-2.60, -1.70, 0.84)], mat_name=CHB)
    b.add_seam_backing_flanges(-3.00, 3.00, 1.80, 2.45, 0.0, 3.24, CONC, "full", ext_x=0.022, base_tuck=0.032)
    for rx in (-2.78, 2.78):
        b.add_box(rx - 0.18, rx + 0.18, 0.0, 0.36, 3.50, 4.58, CONC, "full", grime=0.0, ao_bias=0.94)
        b.add_abang_rebar_cage(rx, 0.18, 4.56, height=0.88, mat_name=T2026, seed_idx=0 if rx < 0 else 2)

    ob = b.to_object(name)
    finalize_v3_arch_mesh(ob, bevel_width=0.030, overhang_z=3.15, grime_max_z=0.70,
                          imperfect={"seed": 27, "sag_z": 0.032, "slant_deg": 0.90, "swell_y": 0.016, "top_slope_z": -0.034, "x_seam_lock": 2.90})
    cols = [add_ucx_box(name, 1, -3.00, 3.00, -0.05, 2.45, 0.0, 4.58)]
    return export_and_audit_v3(name, ob, cols, tri_limit=3400, min_z_check=5.20)


# ===========================================================================
# 8. SM_2026_LRT_TransitFence_Catwalk_6m_V4 (N-5 LRT-1 Portal & E-4 Quiapo Underpass East Retaining Terrace!)
# ===========================================================================
def build_lrt_transit_fence_catwalk_6m_v4():
    name = "SM_2026_LRT_TransitFence_Catwalk_6m_V4"
    reset_scene()
    b = V3ArchBuilder([T2026, CONC, LRT_BLUE])
    # Exact 6.0m W (-3.0..+3.0): stepped concrete waterfront parapet (1.05m) + 2.60m LRT security fence + elevated steel catwalk (Z=4.65m)!
    # Beveled raw-concrete waterfront/retaining parapet (0.0..1.05m) + V5 deep retaining seawall skirt (Z=-1.65..-0.018, 0 coplanar!)
    b.add_box(-3.06, 3.06, -0.34, 1.38, -1.65, -0.018, CONC, "full", grime=1.0, ao_bias=0.82, subdiv_m=2.0, bevel=False)
    b.add_box(-3.00, 3.00, -0.24, 0.34, 0.0, 1.00, CONC, "full", peel=0.35, grime=1.0, ao_bias=0.92, subdiv_m=1.5)
    b.add_seam_backing_flanges(-3.00, 3.00, -0.24, 0.34, 0.0, 0.96, CONC, "full", ext_x=0.018, base_tuck=0.0)
    b.add_box(-3.02, 3.02, -0.28, 0.38, 0.96, 1.08, T2026, "concrete_rc", grime=0.0, ao_bias=0.96)
    b.add_box(-2.996, 2.996, -0.26, -0.18, 0.0, 0.42, T2026, "curb_yb", grime=1.0, ao_bias=0.94, bevel=False)

    # Galvanized LRT-1 security fence (Z=1.06..3.60m) w/ cranked top security arm & crisp slatted bars (AA-safe Ø26mm!)
    for px in (-2.92, -1.46, 0.0, 1.46, 2.92):
        b.add_chamfered_column(px, 0.06, 0.075, 0.075, 0.02, 1.04, 3.45, T2026, "truss_steel", grime=0.0, ao_bias=0.90)
        # Cranked 45-deg security top extension arm facing outward (+Y)
        b.add_cylinder((px, 0.06, 3.40), (px, 0.42, 3.74), 0.036, 0.032, segs=6, mat_name=T2026, band="truss_steel", ao_bias=0.90)
    # Horizontal steel transom rails + cranked security wire rails
    for hz in (1.28, 2.34, 3.36):
        b.add_box(-2.96, 2.96, 0.02, 0.10, hz - 0.03, hz + 0.03, LRT_BLUE, "full", grime=0.0, ao_bias=0.92, bevel=False)
    for cy, cz in ((0.22, 3.55), (0.38, 3.70)):
        b.add_cylinder((-2.96, cy, cz), (2.96, cy, cz), 0.015, 0.015, segs=6, mat_name=T2026, band="neoprene_dark", u_range=STAINLESS_U, ao_bias=0.90)
    # Vertical galvanized security slats (21 bars across 6m, clean open visibility of LRT train & twilight sky!)
    for i in range(21):
        fx = -2.75 + i * 0.275
        if min(abs(fx - p) for p in (-2.92, -1.46, 0.0, 1.46, 2.92)) < 0.09:
            continue
        b.add_cylinder((fx, 0.06, 1.06), (fx, 0.06, 3.36), 0.014, 0.014, segs=5, mat_name=T2026, band="truss_steel", ao_bias=0.88)

    # Elevated LRT-1 Steel Maintenance Service Catwalk at Z=4.65m supported by rear steel portal columns & brackets!
    for px in (-2.80, 0.0, 2.80):
        b.add_chamfered_column(px, 1.15, 0.14, 0.14, 0.03, 0.0, 5.80, T2026, "truss_steel", grime=0.6, ao_bias=0.88)
        b.add_cylinder((px, 1.15, 3.75), (px, -0.22, 4.62), 0.055, 0.055, segs=6, mat_name=T2026, band="truss_steel", ao_bias=0.86)
        b.add_box(px - 0.08, px + 0.08, -0.26, 1.24, 4.54, 4.72, T2026, "truss_steel", grime=0.0, ao_bias=0.86)
    # Catwalk deck grating + brushed-steel safety handrails (Z=4.70..5.70m) + V6 CATWALK-01 end return guardrails & caged vertical access ladder!
    b.add_box(-3.00, 3.00, -0.26, 1.22, 4.66, 4.78, T2026, "truss_steel", grime=0.0, ao_bias=0.90, subdiv_m=1.5)
    b.add_box(-3.02, 3.02, -0.30, -0.22, 4.66, 4.92, T2026, "lrt_yellow_v", grime=0.0, ao_bias=0.96, bevel=False)
    for ry in (-0.24, 1.18):
        for rz in (5.26, 5.70):
            b.add_cylinder((-2.98, ry, rz), (2.98, ry, rz), 0.028, 0.028, segs=8, mat_name=T2026, band="neoprene_dark", u_range=STAINLESS_U, ao_bias=0.94)
        for rx in (-2.95, -1.48, 0.0, 1.48, 2.95):
            b.add_cylinder((rx, ry, 4.76), (rx, ry, 5.76), 0.018, 0.018, segs=6, mat_name=T2026, band="truss_steel", ao_bias=0.90)
    # V6 CATWALK-01: Caged galvanized vertical steel maintenance ladder (Z=0.00..4.78m) at rear column X=+2.22, Y=1.24!
    lx_l, lx_r, ly_lad = 1.98, 2.46, 1.28
    for sx_l in (lx_l, lx_r):
        b.add_cylinder((sx_l, ly_lad, 0.00), (sx_l, ly_lad, 5.65), 0.024, 0.024, segs=6, mat_name=T2026, band="truss_steel", grime=0.6, ao_bias=0.90)
    for k in range(14):
        rz_rung = 0.34 + k * 0.34
        b.add_cylinder((lx_l, ly_lad, rz_rung), (lx_r, ly_lad, rz_rung), 0.014, 0.014, segs=5, mat_name=T2026, band="neoprene_dark", u_range=STAINLESS_U, ao_bias=0.92)
    # Curved safety hoop cage encircling upper ladder (Z=2.38..4.76m), welded cleanly into BOTH vertical stiles + 3 spine straps!
    for hz in (2.38, 3.18, 3.98, 4.76):
        hoop = [(lx_r, ly_lad, hz)]
        for a in (15, 45, 75, 105, 135, 165):
            ar = math.radians(a)
            hoop.append((2.22 + 0.32 * math.cos(ar), ly_lad + 0.06 + 0.30 * math.sin(ar), hz))
        hoop.append((lx_l, ly_lad, hz))
        b.add_tube_path(hoop, radius=0.015, segs=5, mat_name=T2026, band="truss_steel", ao_bias=0.88)
    for a_sp in (45, 90, 135):
        ar = math.radians(a_sp)
        sx_sp = 2.22 + 0.32 * math.cos(ar)
        sy_sp = ly_lad + 0.06 + 0.30 * math.sin(ar)
        b.add_cylinder((sx_sp, sy_sp, 2.36), (sx_sp, sy_sp, 4.78), 0.014, 0.014, segs=5,
                       mat_name=T2026, band="truss_steel", ao_bias=0.88)

    ob = b.to_object(name)
    finalize_v3_arch_mesh(ob, bevel_width=0.028, grime_max_z=0.70)
    cols = [
        add_ucx_box(name, 1, -3.00, 3.00, -0.28, 0.38, 0.0, 3.74),
        add_ucx_box(name, 2, -3.00, 3.00, -0.30, 1.26, 4.54, 5.72),
    ]
    return export_and_audit_v3(name, ob, cols, tri_limit=4400, min_z_check=5.60)


# ===========================================================================
# 9. SM_2026_ArtDeco_Corner45_6m_V4 (S-5 / N-6 — Sculpted 45-Deg Avenida Art-Deco Corner + Billboard Lattice!)
# ===========================================================================
def build_artdeco_corner45_6m_v4():
    name = "SM_2026_ArtDeco_Corner45_6m_V4"
    reset_scene()
    b = V3ArchBuilder([T2026, CONC, LRT_BLUE])
    # 6.0x6.0m corner footprint with a dramatic 45-deg chamfered front corner breaking 0/90-deg box monotony in TopView!
    # Ground floor recessed portico + 4 chamfered RC columns
    for cx, cy in ((-2.40, -2.40), (0.55, -2.40), (2.40, -0.55), (2.40, 2.40)):
        b.add_chamfered_column(cx, cy, 0.26, 0.26, 0.06, 0.0, 3.60, CONC, "full", grime=1.0, ao_bias=0.92)
    core_1f = [(-2.60, 2.60), (2.60, 2.60), (2.60, 0.40), (0.40, -1.60), (-2.60, -1.60)]
    b.add_prism_xy(core_1f, 0.0, 3.60, CONC, "full", peel=0.45, grime=0.9, tint=0.4, ao_bias=0.84)

    # Rounded/chamfered cantilevered 2F Art-Deco wraparound awning canopy (Z=3.48..3.82m)
    awn_xy = [(-2.90, 2.75), (2.75, 2.75), (2.75, -0.82), (0.82, -2.90), (-2.90, -2.90)]
    b.add_prism_xy(awn_xy, 3.48, 3.82, T2026, "concrete_rc", grime=0.0, ao_bias=0.92)
    b.add_prism_xy([(-2.96, 2.78), (2.78, 2.78), (2.78, -0.85), (0.85, -2.96), (-2.96, -2.96)],
                   3.56, 3.74, LRT_BLUE, "full", grime=0.0, ao_bias=0.94, bevel=False)

    # Main 2F-3F stepped 45-deg chamfered Art Deco tower body (3.80..9.60m)
    body_xy = [(-2.65, 2.65), (2.65, 2.65), (2.65, -0.55), (0.55, -2.65), (-2.65, -2.65)]
    b.add_prism_xy(body_xy, 3.80, 9.55, CONC, "full", peel=0.35, grime=0.0, tint=0.45, ao_bias=0.94)
    # Horizontal sculpted Art Deco sun-breaker brise-soleil speed-lines wrapping the 45-deg corner!
    for bz in (6.45, 9.28):
        bs_xy = [(-2.82, 2.72), (2.72, 2.72), (2.72, -0.68), (0.68, -2.82), (-2.82, -2.82)]
        b.add_prism_xy(bs_xy, bz, bz + 0.24, T2026, "concrete_rc", grime=0.0, ao_bias=0.94)
    # Fluted chamfered vertical Art Deco corner pylons rising into stepped crown fins (Z=3.82..10.35m)!
    for fx, fy, fh in ((-2.62, -2.62, 9.95), (0.52, -2.64, 10.35), (1.60, -1.60, 10.65), (2.64, -0.52, 10.35), (2.62, 2.55, 9.95)):
        b.add_chamfered_column(fx, fy, 0.20, 0.20, 0.06, 3.82, fh, T2026, "concrete_rc", grime=0.0, ao_bias=0.95)
    # Recessed louvered Art Deco corner window ribbons on South, 45-deg chamfer & East faces!
    piv45 = (1.60, -1.60, 0.0)
    r45 = (0.0, 0.0, math.radians(45.0))
    for wz0, wz1 in ((4.55, 6.18), (7.10, 8.85)):
        b.add_box(-2.15, 0.15, -2.72, -2.58, wz0, wz1, T2026, "rolap_steel", grime=0.0, ao_bias=0.78, bevel=False)
        b.add_box(0.50, 2.70, -1.68, -1.52, wz0, wz1, T2026, "rolap_steel", grime=0.0, ao_bias=0.78, rot_euler=r45, pivot=piv45, bevel=False)
        b.add_box(2.58, 2.72, -0.15, 2.15, wz0, wz1, T2026, "rolap_steel", grime=0.0, ao_bias=0.78, bevel=False)

    # Iconic Manila open rooftop steel billboard lattice frame (Z=9.55..12.60m) + 12-seg stainless lathe water tank!
    for bx in (-2.00, 0.0, 2.00):
        b.add_cylinder((bx, 1.45, 9.52), (bx, 1.45, 12.55), 0.050, 0.045, segs=6, mat_name=T2026, band="truss_steel", ao_bias=0.90)
        b.add_cylinder((bx, 2.35, 9.52), (bx, 1.45, 11.85), 0.038, 0.038, segs=6, mat_name=T2026, band="truss_steel", ao_bias=0.88)
    for bz in (10.35, 11.45, 12.48):
        b.add_cylinder((-2.08, 1.45, bz), (2.08, 1.45, bz), 0.036, 0.036, segs=6, mat_name=T2026, band="truss_steel", ao_bias=0.90)
    b.add_cylinder((-2.00, 1.45, 10.35), (0.0, 1.45, 12.48), 0.028, 0.028, segs=6, mat_name=T2026, band="truss_steel", ao_bias=0.88)
    b.add_cylinder((0.0, 1.45, 12.48), (2.00, 1.45, 10.35), 0.028, 0.028, segs=6, mat_name=T2026, band="truss_steel", ao_bias=0.88)
    # Domed stainless lathe rooftop water tank at (-1.10, -0.60)
    for a_deg in (45.0, 135.0, 225.0, 315.0):
        ar = math.radians(a_deg)
        b.add_cylinder((-1.10 + 0.48 * math.cos(ar), -0.60 + 0.48 * math.sin(ar), 9.52),
                       (-1.10 + 0.38 * math.cos(ar), -0.60 + 0.38 * math.sin(ar), 10.24),
                       0.036, 0.036, segs=6, mat_name=T2026, band="truss_steel", ao_bias=0.86)
    tank_prof = [(0.44, 0.0), (0.46, 0.12), (0.46, 0.92), (0.36, 1.06), (0.16, 1.15), (0.10, 1.22)]
    b.add_lathe(tank_prof, (-1.10, -0.60, 10.22), segs=12, mat_name=T2026, band="neoprene_dark", u_range=STAINLESS_U, ao_bias=0.96)

    ob = b.to_object(name)
    finalize_v3_arch_mesh(ob, bevel_width=0.034, overhang_z=3.50, grime_max_z=0.70)
    cols = [
        add_ucx_box(name, 1, -2.75, 2.75, -2.75, 2.75, 0.0, 10.65),
    ]
    return export_and_audit_v3(name, ob, cols, tri_limit=3600, min_z_check=12.40)


BUILDERS_BOUNDARIES_V4 = [
    build_canal_balustrade_4m_v4,
    build_collapsed_wall_balete_arch_8m_v4,
    build_recessed_rehas_alcove_4m_v4,
    build_seawall_loggia_archbay_4m_v4,
    build_angled_plaza_wall_park_fence_6m_v4,
    build_dpwh_roadwork_hoarding_6m_v4,
    build_barangay_outpost_sarisari_6m_v4,
    build_lrt_transit_fence_catwalk_6m_v4,
    build_artdeco_corner45_6m_v4,
]
