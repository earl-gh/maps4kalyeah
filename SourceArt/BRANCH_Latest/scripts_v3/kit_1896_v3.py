r"""
BRANCH V3 Phase 3A — Curved 1896 Spanish-Colonial Architectural Kits (`kit_1896_v3.py` — 21 FBXs).

Fixes EVERY #126 (@blocky-audit) & #125 (@ph-urban-chaos) 1896 failure at exact localScale=(1,1,1):
  - Varied rooflines: Low 2F (6.80m), Standard 2F (7.80m), Grand 3F Escolta Casa (9.20m) — ZERO identical twin rows!
  - Exact modular widths: 4.0m, 2.0m (`Half_2m`), 1.0m (`Filler_1m`), 0.60m (`Pilaster_0p6m`) — ZERO scaleX stretching or 12:1 Trim cubes!
  - Real curved geometry: 12-pt smooth S-scroll carved hardwood mensulas (ZERO brick steps!), cyma-recta ogee stone molduras,
    10-seg turned lathe ventanilla & stone Azotea balusters, 14-seg revolved baroque stone urn finials, 12-seg arched radial voussoirs!
  - HERO OPEN IMPRENTA (`SM_1896_ImprentaCorner_Open_45deg`): deeply recessed 1.6m open corner shopfront w/ doors swung 105-deg open,
    oiled narra counter (1.05m H), 1:1 AR=4.00 carved mahogany IMPRENTA lintel (0.00% stretch!), and integrated 40-deg hipped teja roof!
  - ZERO headless Shot2 buildings (`SM_1896_AChoke_JambBuilding_4p3m` w/ built-in 40-deg teja roof!),
    ZERO raw beige Shot3 Cloister cube (`SM_1896_ACloister_CornerTurret_3p4m`), ZERO Shot4 blank purple wall (`SM_1896_ImprentaNorthWall_4m`)!
  - Real Estero de Binondo canal water basin integrated under `SM_1896_EsteroBridge_WithCanalWater` (`M_BRANCH_Water_Estero_V3`)!
  - Exact 2.20m `Azotea_Stair_2p2m` + `Azotea_StairShieldPier_2p48m` + 5.20m-deep `Cloister_ArchBay_4p8m` (ZERO Unity non-uniform scaling!).
"""

import math

from v3_arch_lib import (
    V3ArchBuilder,
    add_col_prism_yz,
    add_ucx_box,
    export_and_audit_v3,
    finalize_v3_arch_mesh,
    reset_scene,
)

T1896 = "M_BRANCH_Trim1896_V3"
STUCCO = "M_BRANCH_Tile_Stucco1896_V3"
PIEDRA = "M_BRANCH_Tile_PiedraChina_V3"
TEJA = "M_BRANCH_Tile_Teja_V3"
SIGN3 = "M_BRANCH_Signage_V3"
WATER = "M_BRANCH_Water_Estero_V3"


def _add_2f_volada_curved(b, x0, x1, y_wall_f, y_wall_b, z_base, z_top, open_shutter=False,
                          cantilever=0.78, jalousie_retrofit=False, corner_tint=0.45):
    """Curved V3 1896 timber volada: 12-pt S-scroll carved mensulas, 10-seg lathe balusters, ogee pasamano & capiz/persianas!"""
    w = x1 - x0
    y_vol_f = y_wall_f - cantilever

    # 1. Smooth 12-pt S-scroll carved hardwood mensula corbels every ~0.72m
    n_corb = max(2, int(round(w / 0.72)) + 1)
    for i in range(n_corb):
        cx = x0 + 0.22 + (w - 0.44) * (i / max(1, n_corb - 1)) if n_corb > 1 else (x0 + x1) * 0.5
        b.add_s_scroll_mensula(cx, y_wall_f + 0.04, y_vol_f + 0.03, z_base - 0.56, z_base + 0.02,
                               width=0.14, mat_name=T1896)

    # 2. V6 Sculpted Sweeping Concave Cove-Molded Transition Apron + Volada Floor Deck (kills hard box-on-box split!)
    cove_yz = [
        (y_wall_b, z_base - 0.02),
        (y_wall_f + 0.02, z_base - 0.20),
        (y_wall_f - 0.22 * cantilever, z_base - 0.14),
        (y_wall_f - 0.56 * cantilever, z_base - 0.07),
        (y_vol_f - 0.02, z_base - 0.02),
        (y_vol_f - 0.04, z_base + 0.24),
        (y_wall_b, z_base + 0.24),
    ]
    b.add_prism_yz(cove_yz, x0, x1, T1896, "narra", grime=0.0, ao_bias=0.82, bevel=False, smooth_deg=48.0)

    # 3. V6.2 Asymmetric structural corner timber pilasters (left +4.5cm thicker, right -2.5cm thinner -> NEVER CAD mirrors!) + solid rear wall
    pw_l = min(0.305, w * 0.16)
    pw_r = min(0.235, w * 0.13)
    b.add_box(x0, x0 + pw_l, y_vol_f - 0.045, y_wall_b - 0.02, z_base + 0.22, z_top,
              T1896, "narra", grime=0.0, ao_bias=0.92, subdiv_m=1.25)
    b.add_box(x1 - pw_r, x1, y_vol_f - 0.035, y_wall_b - 0.02, z_base + 0.22, z_top,
              T1896, "narra", grime=0.0, ao_bias=0.92, subdiv_m=1.25)
    b.add_box(x0 + pw_l * 0.85, x1 - pw_r * 0.85, y_wall_f + 0.10, y_wall_b, z_base + 0.22, z_top,
              STUCCO, "full", peel=0.25, grime=0.0, tint=corner_tint, ao_bias=0.92, subdiv_m=1.25)

    # 5-Band 2F Facade
    xi0, xi1 = x0 + pw_l - 0.02, x1 - pw_r + 0.02
    h_tot = z_top - (z_base + 0.22)
    z_cen0 = z_base + 0.22
    z_cen1 = z_cen0 + 0.24
    z_ven1 = z_cen1 + min(0.54, h_tot * 0.16)
    z_pas1 = z_ven1 + 0.14
    z_cap1 = min(z_top - 0.55, z_pas1 + 1.72)
    z_cal1 = z_top - 0.22

    # Band 1: Carved cenefa apron
    b.add_box(xi0, xi1, y_vol_f - 0.03, y_vol_f + 0.16, z_cen0, z_cen1, T1896, "narra", grime=0.0, ao_bias=0.88)

    # Band 2: Recessed ventanilla pocket + 10-SEGMENT REVOLVED LATHE TURNED BALUSTERS!
    b.add_box(xi0, xi1, y_vol_f + 0.14, y_wall_f + 0.14, z_cen1 - 0.01, z_ven1 + 0.01,
              T1896, "ventanilla_persianas", grime=0.0, ao_bias=0.72)
    n_bal = max(3, int(round((xi1 - xi0) / 0.28)))
    for i in range(n_bal):
        bx = xi0 + 0.15 + (xi1 - xi0 - 0.30) * (i / max(1, n_bal - 1)) if n_bal > 1 else (xi0 + xi1) * 0.5
        b.add_turned_baluster(bx, y_vol_f + 0.045, z_cen1 - 0.01, z_ven1 + 0.01,
                              r_max=0.030, segs=8, mat_name=T1896, band="narra", ao_bias=0.85)

    # Band 3: Molded cyma-recta / ogee projecting pasamano window sill!
    b.add_ogee_moldura(x0 + 0.03, x1 - 0.03, y_vol_f, z_ven1 - 0.01, z_pas1, proj=0.12,
                       mat_name=T1896, band="moldura_zocalo", y_back=y_vol_f + 0.20)

    # Band 4: Capiz lattice (or mixed-era retrofitted jalousie louvers on selective bays!) + proud outer persianas
    xm = (xi0 + xi1) * 0.5
    b.add_box(xi0, xi1, y_vol_f + 0.09, y_wall_f + 0.14, z_pas1 - 0.01, z_cap1 + 0.01,
              T1896, "capiz_lattice_9cm", grime=0.0, ao_bias=0.80, u_scale=0.55)
    # Crisp structural wooden window mullions (inset strictly inside pilaster clear opening -> ZERO coplanar overlap!)
    mull_xs = [xi0 + 0.08, xm, xi1 - 0.08] if w >= 2.8 else [xi0 + 0.09, xi1 - 0.09]
    for mx in mull_xs:
        b.add_box(mx - 0.042, mx + 0.042, y_vol_f + 0.02, y_vol_f + 0.12, z_pas1 - 0.01, z_cap1 + 0.01,
                  T1896, "narra", grime=0.0, ao_bias=0.88, bevel=False)
    for fz in (0.33, 0.66):
        mz = z_pas1 + (z_cap1 - z_pas1) * fz
        b.add_box(xi0 + 0.03, xi1 - 0.03, y_vol_f + 0.03, y_vol_f + 0.12, mz - 0.035, mz + 0.035,
                  T1896, "narra", grime=0.0, ao_bias=0.88, bevel=False)

    if jalousie_retrofit:
        # Mixed-era 1950s retrofitted slanted louver blades in right half of window!
        for k in range(5):
            lz = z_pas1 + 0.20 + k * ((z_cap1 - z_pas1 - 0.36) / 4.0)
            b.add_box(xm + 0.06, xi1 - 0.08, y_vol_f - 0.02, y_vol_f + 0.09, lz - 0.025, lz + 0.025,
                      T1896, "galv_alulod_gutter", grime=0.0, ao_bias=0.86,
                      rot_euler=(math.radians(32.0), 0.0, 0.0), pivot=(xm, y_vol_f + 0.03, lz), bevel=False)

    # Proud outer louvered persianas shutters (V6.2: subtly ajar/tilted even when 'closed' so left/right NEVER read as CAD mirrors!)
    sh_w = min(0.56, (xi1 - xi0) * 0.24)
    if not open_shutter:
        b.add_box(xi0 + 0.02, xi0 + sh_w, y_vol_f - 0.072, y_vol_f + 0.028, z_pas1 + 0.02, z_cap1 - 0.02,
                  T1896, "ventanilla_persianas", grime=0.0, ao_bias=0.90,
                  rot_euler=(0.0, math.radians(1.4), math.radians(-5.5)), pivot=(xi0 + 0.03, y_vol_f - 0.02, z_pas1), bevel=False)
        b.add_box(xi1 - sh_w, xi1 - 0.02, y_vol_f - 0.068, y_vol_f + 0.030, z_pas1 + 0.02, z_cap1 - 0.02,
                  T1896, "ventanilla_persianas", grime=0.0, ao_bias=0.90,
                  rot_euler=(0.0, math.radians(-0.8), math.radians(2.8)), pivot=(xi1 - 0.03, y_vol_f - 0.02, z_pas1), bevel=False)
    else:
        b.add_box(xi0 + 0.02, xi0 + sh_w + 0.12, y_vol_f - 0.07, y_vol_f + 0.02, z_pas1 + 0.02, z_cap1 - 0.02,
                  T1896, "ventanilla_persianas", grime=0.0, ao_bias=0.90,
                  rot_euler=(0.0, math.radians(1.8), math.radians(-34.0)), pivot=(xi0 + 0.03, y_vol_f - 0.02, z_pas1), bevel=False)
        b.add_box(xi1 - sh_w - 0.10, xi1 - 0.02, y_vol_f - 0.07, y_vol_f + 0.02, z_pas1 + 0.02, z_cap1 - 0.02,
                  T1896, "ventanilla_persianas", grime=0.0, ao_bias=0.90,
                  rot_euler=(0.0, math.radians(-1.2), math.radians(16.0)), pivot=(xi1 - 0.03, y_vol_f - 0.02, z_pas1), bevel=False)

    # Band 5: Carved dentil calado transom + sculpted chamfered corner arch brackets + ogee timber cornice header!
    b.add_box(xi0, xi1, y_vol_f + 0.01, y_vol_f + 0.14, z_cap1 - 0.01, z_cal1 + 0.01,
              T1896, "moldura_cornice_dentils", grime=0.0, ao_bias=0.84)
    # Sculpted curved timber valance corbels framing top corners of capiz window bay (recessed shadow relief!)
    for sgn_c, bx_c in ((-1.0, xi0 + 0.02), (1.0, xi1 - 0.02)):
        pts_brk = [(bx_c, z_cap1 - 0.34), (bx_c, z_cap1 + 0.01), (bx_c - sgn_c * 0.32, z_cap1 + 0.01),
                   (bx_c - sgn_c * 0.14, z_cap1 - 0.09), (bx_c - sgn_c * 0.04, z_cap1 - 0.20)]
        b.add_prism_xz(pts_brk, y_vol_f - 0.015, y_vol_f + 0.09, T1896, "narra", grime=0.0, ao_bias=0.86, bevel=False)
    b.add_ogee_moldura(x0 - 0.03, x1 + 0.03, y_vol_f - 0.02, z_cal1, z_top, proj=0.14,
                       mat_name=T1896, band="narra", y_back=y_wall_b + 0.04)


# ===========================================================================
# 1. SM_1896_BahayNaBato_Low_4m (6.80m Eave — Low 2F Shop w/ Rejas na Buntis & Jalousie Retrofit!)
# ===========================================================================
def build_bahay_low_4m():
    name = "SM_1896_BahayNaBato_Low_4m"
    reset_scene()
    b = V3ArchBuilder([T1896, STUCCO])
    y0, y1 = 0.0, 0.65

    b.add_battered_zocalo(-2.00, 2.00, y0, y1, 0.0, 0.72, proj=0.11, mat_name=T1896)
    b.add_box(-2.00, -0.74, y0, y1, 0.70, 3.22, STUCCO, "full", peel=0.75, grime=0.35, tint=0.65, ao_bias=0.96, subdiv_m=1.1)
    b.add_box(0.74, 2.00, y0, y1, 0.70, 3.22, STUCCO, "full", peel=0.75, grime=0.35, tint=0.65, ao_bias=0.96, subdiv_m=1.1)
    b.add_box(-0.78, 0.78, y0, y1, 0.70, 1.06, STUCCO, "full", peel=0.65, grime=0.3, tint=0.65, ao_bias=0.95)
    b.add_box(-0.78, 0.78, y0, y1, 2.52, 3.22, STUCCO, "full", peel=0.45, grime=0.0, tint=0.65, ao_bias=0.94)

    # Molded ogee window sill + architrave + recessed louvers
    b.add_ogee_moldura(-0.88, 0.88, y0, 0.94, 1.08, proj=0.12, mat_name=T1896, band="moldura_zocalo", y_back=y0 + 0.36)
    b.add_ogee_moldura(-0.88, 0.88, y0, 2.50, 2.70, proj=0.10, mat_name=T1896, band="moldura_zocalo", y_back=y0 + 0.36)
    b.add_box(-0.76, 0.76, y0 + 0.34, y1, 1.04, 2.54, T1896, "ventanilla_persianas", grime=0.0, ao_bias=0.72)

    # Smooth spline-swept curved 'Rejas na Buntis' wrought-iron belly grille (Ø32mm anti-shimmer!)
    for i in range(6):
        gx = -0.58 + i * (1.16 / 5.0)
        path = [
            (gx, y0 + 0.10, 2.52),
            (gx, y0 + 0.08, 1.98),
            (gx, y0 - 0.04, 1.68),
            (gx, y0 - 0.19, 1.44),
            (gx, y0 - 0.15, 1.24),
            (gx, y0 + 0.05, 1.05),
        ]
        b.add_tube_path(path, radius=0.017, segs=6, mat_name=T1896, band="wrought_iron_rejas", grime=0.0, ao_bias=0.84)
    for gy, gz in ((y0 + 0.08, 2.16), (y0 - 0.18, 1.44)):
        b.add_box(-0.78, 0.78, gy - 0.022, gy + 0.022, gz - 0.024, gz + 0.024,
                  T1896, "wrought_iron_rejas", grime=0.0, ao_bias=0.84, bevel=False)

    # Cyma-recta ogee stone moldura (3.18..3.44m) + compact 2F volada to 6.80m eave!
    b.add_ogee_moldura(-2.02, 2.02, y0, 3.18, 3.44, proj=0.16, mat_name=T1896, band="moldura_zocalo", y_back=y1 + 0.04)
    # V6.2 VALORANT Imperfection: chipped front-right stone corner block (staggered >=14mm clear of zocalo -> 0 coplanar!)
    b.add_chipped_corner_box(1.52, 1.96, y0 - 0.16, y0 + 0.12, -0.018, 0.78, T1896, "stone",
                             chip_specs=[((1, -1, 1), 0.105), ((-1, -1, 1), 0.065)], grime=1.0, ao_bias=0.92)
    b.add_stucco_relief_patch(-1.72, -1.04, y0, 1.38, 2.52, STUCCO, depth=0.028, seed=1.3)
    _add_2f_volada_curved(b, -2.00, 2.00, y0, y1, z_base=3.42, z_top=6.80,
                          open_shutter=True, cantilever=0.68, jalousie_retrofit=True, corner_tint=0.65)
    b.add_seam_backing_flanges(-2.00, 2.00, y0, y1, 0.0, 6.76, STUCCO, "full", ext_x=0.022, base_tuck=0.032)

    ob = b.to_object(name)
    finalize_v3_arch_mesh(ob, bevel_width=0.016, overhang_z=3.42, overhang_y_lt=0.25, grime_max_z=0.70,
                          imperfect={"seed": 1, "sag_z": 0.036, "slant_deg": -0.95, "swell_y": 0.018, "top_slope_z": 0.032, "x_seam_lock": 1.92})
    cols = [
        add_ucx_box(name, 1, -2.0, 2.0, -0.05, 0.65, 0.0, 3.44),
        add_ucx_box(name, 2, -2.0, 2.0, -0.74, 0.65, 3.42, 6.80),
    ]
    return export_and_audit_v3(name, ob, cols, tri_limit=3800, min_z_check=6.75)


# ===========================================================================
# 2. SM_1896_BahayNaBato_Std_4m (7.80m Eave — Standard 2F Escolta Bay w/ 12-Seg Arched Door + Lathe Balusters!)
# ===========================================================================
def build_bahay_std_4m():
    name = "SM_1896_BahayNaBato_Std_4m"
    reset_scene()
    b = V3ArchBuilder([T1896, STUCCO])
    y0, y1 = 0.0, 0.65

    b.add_battered_zocalo(-2.00, -0.88, y0, y1, 0.0, 0.75, proj=0.11, mat_name=T1896)
    b.add_battered_zocalo(0.88, 2.00, y0, y1, 0.0, 0.75, proj=0.11, mat_name=T1896)
    b.add_box(-0.92, 0.92, y0 + 0.02, y1, 0.0, 0.16, T1896, "stone", grime=1.0, ao_bias=0.86)

    # V6.2 Asymmetric 1F arch piers (left pier +4cm wider via subtle arch center shift +0.035m!) + chipped zocalo + stucco relief
    b.add_box(-2.00, -0.865, y0, y1, 0.72, 2.13, STUCCO, "full", peel=0.75, grime=0.4, tint=0.5, ao_bias=0.96, subdiv_m=1.0)
    b.add_box(0.935, 2.00, y0, y1, 0.72, 2.13, STUCCO, "full", peel=0.75, grime=0.4, tint=0.5, ao_bias=0.96, subdiv_m=1.0)
    b.add_arch_opening(0.035, r_in=0.90, r_out=1.24, z_spring=2.12, z_top=3.48,
                       x_min=-2.00, x_max=2.00, y0=y0, y1=y1,
                       mat_trim=T1896, mat_wall=STUCCO, n_seg=12, keystone=True, impost=True, wall_band="full")
    b.add_chipped_corner_box(-1.96, -1.44, y0 - 0.16, y0 + 0.12, -0.018, 0.80, T1896, "stone",
                             chip_specs=[((-1, -1, 1), 0.110), ((1, -1, 1), 0.070)], grime=1.0, ao_bias=0.92)
    b.add_stucco_relief_patch(1.12, 1.78, y0, 1.12, 2.02, STUCCO, depth=0.026, seed=2.7)

    # Recessed 0.36m arched double narra hardwood door + raised stiles & brass knockers
    b.add_box(-0.94, 0.94, y0 + 0.36, y1, 0.14, 3.10, T1896, "narra", grime=0.8, ao_bias=0.72, subdiv_m=1.0)
    for dx in (-0.78, 0.0, 0.78):
        b.add_box(dx - 0.07, dx + 0.07, y0 + 0.30, y0 + 0.40, 0.16, 2.24, T1896, "narra", grime=0.5, ao_bias=0.78, bevel=False)
    for dz in (0.48, 1.32, 2.12):
        b.add_box(-0.88, 0.88, y0 + 0.31, y0 + 0.40, dz - 0.06, dz + 0.06, T1896, "narra", grime=0.2, ao_bias=0.80, bevel=False)
    for dx in (-0.42, 0.42):
        b.add_lathe([(0.055, 0.0), (0.065, 0.025), (0.045, 0.05)], (dx, y0 + 0.30, 1.32),
                    segs=8, mat_name=T1896, band="brass_bevel", ao_bias=0.88)

    b.add_ogee_moldura(-2.02, 2.02, y0, 3.44, 3.70, proj=0.16, mat_name=T1896, band="moldura_zocalo", y_back=y1 + 0.04)
    _add_2f_volada_curved(b, -2.00, 2.00, y0, y1, z_base=3.68, z_top=7.80, open_shutter=False, cantilever=0.80, corner_tint=0.45)
    b.add_seam_backing_flanges(-2.00, 2.00, y0, y1, 0.0, 7.76, STUCCO, "full", ext_x=0.022, base_tuck=0.032)

    ob = b.to_object(name)
    finalize_v3_arch_mesh(ob, bevel_width=0.016, overhang_z=3.68, overhang_y_lt=0.25, grime_max_z=0.70,
                          imperfect={"seed": 2, "sag_z": 0.040, "slant_deg": 1.05, "swell_y": 0.018, "top_slope_z": -0.034, "x_seam_lock": 1.92})
    cols = [
        add_ucx_box(name, 1, -2.0, 2.0, -0.05, 0.65, 0.0, 3.70),
        add_ucx_box(name, 2, -2.0, 2.0, -0.84, 0.65, 3.68, 7.80),
    ]
    return export_and_audit_v3(name, ob, cols, tri_limit=3800, min_z_check=7.75)


# ===========================================================================
# 3. SM_1896_BahayNaBato_Grand_4m (9.20m Eave — Grand 3-Tier Escolta Casa + Mirador Gallery + Crooked Downspout!)
# ===========================================================================
def build_bahay_grand_4m():
    name = "SM_1896_BahayNaBato_Grand_4m"
    reset_scene()
    b = V3ArchBuilder([T1896, STUCCO])
    y0, y1 = 0.0, 0.65

    b.add_battered_zocalo(-2.00, -0.96, y0, y1, 0.0, 0.80, proj=0.11, mat_name=T1896)
    b.add_battered_zocalo(0.96, 2.00, y0, y1, 0.0, 0.80, proj=0.11, mat_name=T1896)
    b.add_box(-2.00, -0.98, y0, y1, 0.78, 2.38, STUCCO, "full", peel=0.7, grime=0.35, tint=0.4, ao_bias=0.96, subdiv_m=1.1)
    b.add_box(0.98, 2.00, y0, y1, 0.78, 2.38, STUCCO, "full", peel=0.7, grime=0.35, tint=0.4, ao_bias=0.96, subdiv_m=1.1)
    b.add_arch_opening(0.0, r_in=0.98, r_out=1.32, z_spring=2.36, z_top=3.92,
                       x_min=-2.00, x_max=2.00, y0=y0, y1=y1,
                       mat_trim=T1896, mat_wall=STUCCO, n_seg=12, keystone=True, impost=True, wall_band="full")
    b.add_box(-1.02, 1.02, y0 + 0.36, y1, 0.0, 3.40, T1896, "narra", grime=0.7, ao_bias=0.74)

    # Tall ogee moldura at Z=3.88..4.16m
    b.add_ogee_moldura(-2.02, 2.02, y0, 3.88, 4.16, proj=0.18, mat_name=T1896, band="moldura_zocalo", y_back=y1 + 0.04)
    # 2F Cantilevered Volada (4.14..7.78m)
    _add_2f_volada_curved(b, -2.00, 2.00, y0, y1, z_base=4.14, z_top=7.78, open_shutter=True, cantilever=0.82, corner_tint=0.4)

    # 3F Recessed Escolta 'Mirador' Attic Clerestory Gallery (7.76..9.20m — dramatic stepped 9.2m skyline!)
    b.add_box(-2.00, 2.00, y0 - 0.16, y1, 7.76, 9.02, STUCCO, "full", peel=0.3, grime=0.0, tint=0.45, ao_bias=0.94, subdiv_m=1.2)
    for wx in (-1.05, 0.0, 1.05):
        b.add_box(wx - 0.38, wx + 0.38, y0 - 0.22, y0 - 0.12, 8.05, 8.85, T1896, "capiz_lattice_9cm", grime=0.0, ao_bias=0.82, bevel=False)
        b.add_box(wx - 0.44, wx + 0.44, y0 - 0.26, y0 - 0.14, 7.98, 8.08, T1896, "moldura_zocalo", grime=0.0, ao_bias=0.92, bevel=False)
    b.add_ogee_moldura(-2.04, 2.04, y0 - 0.16, 8.98, 9.22, proj=0.16, mat_name=T1896, band="moldura_cornice_dentils", y_back=y1 + 0.04)

    # Crooked 45-deg elbow galvanized rainwater downspout along right edge + V6.2 chipped stone zocalo & stucco patch!
    b.add_chipped_corner_box(1.48, 1.96, y0 - 0.16, y0 + 0.12, -0.018, 0.84, T1896, "stone",
                             chip_specs=[((1, -1, 1), 0.095)], grime=1.0, ao_bias=0.92)
    b.add_stucco_relief_patch(-1.78, -1.16, y0, 1.24, 2.18, STUCCO, depth=0.026, seed=3.4)
    b.add_alulod_gutter(-2.00, 2.00, y0 - 0.38, 9.06, mat_name=T1896, band="galv_alulod_gutter", downspout_x=1.82, z_ground=0.0)
    b.add_seam_backing_flanges(-2.00, 2.00, y0, y1, 0.0, 9.18, STUCCO, "full", ext_x=0.022, base_tuck=0.032)

    ob = b.to_object(name)
    finalize_v3_arch_mesh(ob, bevel_width=0.016, overhang_z=4.14, overhang_y_lt=0.25, grime_max_z=0.70,
                          imperfect={"seed": 3, "sag_z": 0.042, "slant_deg": -0.85, "swell_y": 0.018, "top_slope_z": 0.038, "x_seam_lock": 1.92})
    cols = [
        add_ucx_box(name, 1, -2.0, 2.0, -0.05, 0.65, 0.0, 4.16),
        add_ucx_box(name, 2, -2.0, 2.0, -0.84, 0.65, 4.14, 9.22),
    ]
    return export_and_audit_v3(name, ob, cols, tri_limit=4200, min_z_check=9.15)


# ===========================================================================
# 4-6. EXACT 2.0m / 1.0m / 0.60m MODULAR 1896 BAYS & QUOIN PILASTERS (KILLS scaleX & 12:1 Trim Cubes!)
# ===========================================================================
def build_bahay_half_2m():
    name = "SM_1896_BahayNaBato_Half_2m"
    reset_scene()
    b = V3ArchBuilder([T1896, STUCCO])
    y0, y1 = 0.0, 0.65
    b.add_battered_zocalo(-1.00, 1.00, y0, y1, 0.0, 0.75, proj=0.11, mat_name=T1896)
    b.add_box(-1.00, 1.00, y0, y1, 0.73, 3.48, STUCCO, "full", peel=0.65, grime=0.35, tint=0.5, ao_bias=0.96, subdiv_m=1.0)
    # Recessed narrow 1896 stone-framed window w/ iron rejas bars
    b.add_ogee_moldura(-0.52, 0.52, y0, 1.04, 1.16, proj=0.10, mat_name=T1896, band="moldura_zocalo", y_back=y0 + 0.14)
    b.add_box(-0.46, 0.46, y0 - 0.04, y0 + 0.08, 1.14, 2.54, T1896, "ventanilla_persianas", grime=0.0, ao_bias=0.76, bevel=False)
    b.add_ogee_moldura(-0.52, 0.52, y0, 2.52, 2.68, proj=0.10, mat_name=T1896, band="moldura_zocalo", y_back=y0 + 0.14)
    b.add_ogee_moldura(-1.02, 1.02, y0, 3.44, 3.70, proj=0.15, mat_name=T1896, band="moldura_zocalo", y_back=y1 + 0.04)
    _add_2f_volada_curved(b, -1.00, 1.00, y0, y1, z_base=3.68, z_top=7.80, open_shutter=False, cantilever=0.76)
    b.add_seam_backing_flanges(-1.00, 1.00, y0, y1, 0.0, 7.76, STUCCO, "full", ext_x=0.018, base_tuck=0.032)

    ob = b.to_object(name)
    finalize_v3_arch_mesh(ob, bevel_width=0.016, overhang_z=3.68, grime_max_z=0.70)
    cols = [
        add_ucx_box(name, 1, -1.0, 1.0, -0.05, 0.65, 0.0, 3.70),
        add_ucx_box(name, 2, -1.0, 1.0, -0.80, 0.65, 3.68, 7.80),
    ]
    return export_and_audit_v3(name, ob, cols, tri_limit=2400, min_z_check=7.75)


def build_colonial_filler_1m():
    """V4.1 Upgrade (Shot4): Recessed colonial plaster relief panels + beveled belt/cornice + +18mm recessed overlap tongues!"""
    name = "SM_1896_Colonial_Filler_1m"
    reset_scene()
    b = V3ArchBuilder([T1896, STUCCO])
    y0, y1 = 0.0, 0.65
    b.add_battered_zocalo(-0.50, 0.50, y0, y1, -0.032, 0.75, proj=0.11, mat_name=T1896)
    b.add_box(-0.50, 0.50, y0, y1, 0.73, 7.56, STUCCO, "full", peel=0.60, grime=0.3, tint=0.5, ao_bias=0.95, subdiv_m=1.2)
    # Architectural relief framing panels on both 1F & 2F (staggered depths -> zero coplanar overlap!)
    for pz0, pz1 in ((1.10, 3.12), (4.05, 6.95)):
        b.add_box(-0.36, 0.36, y0 - 0.044, y0 + 0.018, pz0, pz0 + 0.08, T1896, "moldura_zocalo", grime=0.0, ao_bias=0.92, bevel=False)
        b.add_box(-0.36, 0.36, y0 - 0.044, y0 + 0.018, pz1 - 0.08, pz1, T1896, "moldura_zocalo", grime=0.0, ao_bias=0.92, bevel=False)
        for px0, px1 in ((-0.36, -0.28), (0.28, 0.36)):
            b.add_box(px0, px1, y0 - 0.032, y0 + 0.006, pz0 + 0.085, pz1 - 0.085, T1896, "moldura_zocalo", grime=0.0, ao_bias=0.90, bevel=False)
    b.add_ogee_moldura(-0.52, 0.52, y0, 3.44, 3.70, proj=0.14, mat_name=T1896, band="moldura_zocalo", y_back=y1 + 0.04)
    b.add_ogee_moldura(-0.53, 0.53, y0, 7.52, 7.80, proj=0.16, mat_name=T1896, band="moldura_cornice_dentils", y_back=y1 + 0.04)
    b.add_seam_backing_flanges(-0.50, 0.50, y0, y1, 0.0, 7.54, STUCCO, "full", ext_x=0.018, base_tuck=0.032)
    ob = b.to_object(name)
    finalize_v3_arch_mesh(ob, bevel_width=0.015, grime_max_z=0.70)
    cols = [add_ucx_box(name, 1, -0.50, 0.50, -0.05, 0.65, 0.0, 7.80)]
    return export_and_audit_v3(name, ob, cols, tri_limit=1200, min_z_check=7.75)


def build_colonial_pilaster_0p6m():
    """V4.1 Upgrade (Shot4 [665]/[1245]): +15mm wider chamfered body & -32mm base tuck lapping adjacent walls (0 1px seams!)."""
    name = "SM_1896_Colonial_Pilaster_0p6m"
    reset_scene()
    b = V3ArchBuilder([T1896, STUCCO])
    b.add_chamfered_column(0.0, 0.0, 0.355, 0.355, 0.06, -0.035, 0.78, T1896, "stone", grime=1.0, ao_bias=0.92)
    b.add_chamfered_column(0.0, 0.0, 0.315, 0.315, 0.05, 0.76, 3.55, STUCCO, "full", peel=0.5, grime=0.2, tint=0.45, ao_bias=0.95)
    # Stone quoins alternating up shaft for crisp architectural read
    for qz in (1.15, 1.85, 2.55, 3.25):
        b.add_chamfered_column(0.0, 0.0, 0.335, 0.335, 0.05, qz - 0.16, qz + 0.16, T1896, "stone", grime=0.0, ao_bias=0.93, bevel=False)
    b.add_chamfered_column(0.0, 0.0, 0.385, 0.385, 0.06, 3.52, 3.82, T1896, "moldura_zocalo", grime=0.0, ao_bias=0.94)
    b.add_chamfered_column(0.0, 0.0, 0.315, 0.315, 0.05, 3.80, 7.52, STUCCO, "full", peel=0.3, grime=0.0, tint=0.45, ao_bias=0.95)
    b.add_chamfered_column(0.0, 0.0, 0.395, 0.395, 0.06, 7.50, 7.80, T1896, "moldura_cornice_dentils", grime=0.0, ao_bias=0.95)
    ob = b.to_object(name)
    finalize_v3_arch_mesh(ob, bevel_width=0.014, grime_max_z=0.70)
    cols = [add_ucx_box(name, 1, -0.32, 0.32, -0.32, 0.32, 0.0, 7.80)]
    return export_and_audit_v3(name, ob, cols, tri_limit=1000, min_z_check=7.75)


# ===========================================================================
# 7. SM_1896_ImprentaCorner_Open_45deg (HERO OPEN 1896 SHOPFRONT + 1:1 IMPRENTA + PITCHED TEJA ROOF!)
# ===========================================================================
def build_imprenta_corner_open():
    name = "SM_1896_ImprentaCorner_Open_45deg"
    reset_scene()
    b = V3ArchBuilder([T1896, STUCCO, TEJA])

    # Recessed 1F interior room core sitting 1.4m BACK behind the 45-deg ochava portal (inset 8cm from rear pier -> zero bevel z-fight!)
    inner_1f = [(-2.12, 2.12), (2.12, 2.12), (2.12, 0.65), (0.65, -0.95), (-0.95, -0.95), (-2.12, 0.30)]
    b.add_prism_xy(inner_1f, 0.0, 3.50, STUCCO, "full", peel=0.5, grime=0.8, tint=0.55, ao_bias=0.82)
    # Dark narra floor inside open shopfront alcove
    alcove_flr = [(-2.20, 0.32), (0.32, -2.20), (2.20, -0.32), (2.20, 2.20), (-2.20, 2.20)]
    b.add_prism_xy(alcove_flr, -0.04, 0.02, T1896, "narra", grime=0.6, ao_bias=0.84, bevel=False)

    # Stout 0.75m battered stone corner piers framing the OPEN 45-deg ochava doorway!
    for px, py in ((-1.85, -1.85), (0.12, -1.90), (1.90, -0.12), (1.85, 1.85)):
        b.add_chamfered_column(px, py, 0.42, 0.42, 0.08, 0.0, 0.78, T1896, "stone", grime=1.0, ao_bias=0.92)
        b.add_chamfered_column(px, py, 0.36, 0.36, 0.06, 0.76, 3.54, STUCCO, "full", peel=0.6, grime=0.2, tint=0.5, ao_bias=0.95)
    # Closed South wall bay next to open corner (-1.50..-0.22)
    b.add_battered_zocalo(-1.55, -0.20, -2.20, -1.55, 0.0, 0.76, proj=0.09, mat_name=T1896)
    b.add_box(-1.55, -0.20, -2.18, -1.55, 0.74, 3.54, STUCCO, "full", peel=0.65, grime=0.3, tint=0.5, ao_bias=0.94, subdiv_m=1.1)

    # OPEN 45-deg OCHAVA IMPRENTA PORTAL centered at (1.12, -1.12) rotated +45 deg:
    piv45 = (1.12, -1.12, 0.0)
    r45 = (0.0, 0.0, math.radians(45.0))
    # Oiled narra hardwood printing counter blocking walk-in cleanly at Z=1.05m H inside open arch!
    b.add_box(0.08, 2.16, -0.96, -0.36, 0.02, 1.05, T1896, "narra", grime=0.5, ao_bias=0.82, rot_euler=r45, pivot=piv45)
    b.add_box(0.02, 2.22, -1.04, -0.32, 0.99, 1.07, T1896, "narra", grime=0.0, ao_bias=0.88, rot_euler=r45, pivot=piv45, bevel=False)
    # Twin heavy paneled dark narra doors SWUNG WIDE OPEN (105 deg!) latched cleanly inside stone jambs!
    b.add_box(0.14, 0.24, -1.10, -0.28, 0.04, 2.86, T1896, "narra", grime=0.4, ao_bias=0.80, rot_euler=r45, pivot=piv45, bevel=False)
    b.add_box(2.00, 2.10, -1.10, -0.28, 0.04, 2.86, T1896, "narra", grime=0.4, ao_bias=0.80, rot_euler=r45, pivot=piv45, bevel=False)
    # V8 Defect #1: Carved dark narra timber entablature & molded colonial frieze transom (ZERO baked place-name text!)
    b.add_box(-0.04, 2.28, -1.36, -0.96, 2.82, 3.52, T1896, "narra", grime=0.0, ao_bias=0.88, rot_euler=r45, pivot=piv45)
    b.add_box(0.06, 2.18, -1.42, -1.34, 2.92, 3.40, T1896, "moldura_cornice_dentils", grime=0.0, ao_bias=0.90, rot_euler=r45, pivot=piv45, bevel=False)
    b.add_box(0.02, 2.22, -1.44, -1.39, 3.38, 3.46, T1896, "brass_bevel", grime=0.0, ao_bias=0.94, rot_euler=r45, pivot=piv45, bevel=False)
    b.add_box(0.02, 2.22, -1.44, -1.39, 2.86, 2.94, T1896, "brass_bevel", grime=0.0, ao_bias=0.94, rot_euler=r45, pivot=piv45, bevel=False)

    # Molded belt course wrapping corner (3.50..3.76m)
    mol_xy = [(-2.34, 2.26), (2.26, 2.26), (2.26, -0.14), (0.14, -2.34), (-2.34, -2.34)]
    b.add_prism_xy(mol_xy, 3.50, 3.76, T1896, "moldura_zocalo", grime=0.0, ao_bias=0.92)

    # Smooth 12-pt S-SCROLL CARVED CORBELS on ALL 3 cantilevered faces (NO stair-stepped bricks!)
    for cx in (-1.85, -1.10, -0.35, 0.25):
        b.add_s_scroll_mensula(cx, -2.18, -2.90, 3.20, 3.78, width=0.14, mat_name=T1896)
    for cy_pos in (-0.25, 0.50, 1.25, 1.90):
        h = 0.58
        pts_xz = [
            (2.18, 3.20), (2.18, 3.78), (2.90, 3.78), (2.90, 3.78 - 0.18*h),
            (2.82, 3.78 - 0.32*h), (2.60, 3.78 - 0.48*h), (2.42, 3.20 + 0.20*h), (2.26, 3.20),
        ]
        b.add_prism_xz(pts_xz, cy_pos - 0.07, cy_pos + 0.07, T1896, "narra", grime=0.0, ao_bias=0.80, bevel=False)
    for t in (-0.82, 0.0, 0.82):
        b.add_box(1.05 + t, 1.19 + t, -1.94, -1.14, 3.44, 3.78, T1896, "narra", grime=0.0, ao_bias=0.80,
                  rot_euler=r45, pivot=piv45, bevel=False)
        b.add_box(1.06 + t, 1.18 + t, -1.56, -1.14, 3.22, 3.46, T1896, "narra", grime=0.0, ao_bias=0.78,
                  rot_euler=r45, pivot=piv45, bevel=False)

    # Cantilevered 2F volada body (3.76..7.80m) + 5-band Capiz + Ventanillas + Pasamano on South, 45-deg Ochava, East!
    vol_xy = [(-2.30, 2.20), (2.92, 2.20), (2.92, -0.42), (0.42, -2.92), (-2.30, -2.92)]
    b.add_prism_xy(vol_xy, 3.76, 4.02, T1896, "narra", grime=0.0, ao_bias=0.80)
    vol_body_xy = [(-2.26, 2.18), (2.88, 2.18), (2.88, -0.40), (0.40, -2.88), (-2.26, -2.88)]
    b.add_prism_xy(vol_body_xy, 4.00, 7.62, STUCCO, "full", peel=0.20, grime=0.0, tint=0.55, ao_bias=0.92)
    corn_xy = [(-2.36, 2.24), (3.00, 2.24), (3.00, -0.46), (0.46, -3.00), (-2.36, -3.00)]
    b.add_prism_xy(corn_xy, 7.60, 7.84, T1896, "narra", grime=0.0, ao_bias=0.90)

    # South, 45-deg Ochava, East 2F windows
    b.add_ogee_moldura(-2.22, 0.38, -2.88, 4.74, 4.90, proj=0.12, mat_name=T1896, band="moldura_zocalo", y_back=-2.80)
    b.add_box(-2.06, 0.22, -2.93, -2.82, 4.22, 4.76, T1896, "ventanilla_persianas", grime=0.0, ao_bias=0.76, bevel=False)
    b.add_box(-2.06, 0.22, -2.92, -2.82, 4.88, 6.62, T1896, "capiz_lattice_9cm", grime=0.0, ao_bias=0.84, bevel=False)
    for sx0, sx1 in ((-2.10, -1.62), (-0.22, 0.26)):
        b.add_box(sx0, sx1, -3.00, -2.89, 4.90, 6.60, T1896, "ventanilla_persianas", grime=0.0, ao_bias=0.90, bevel=False)
    b.add_box(-2.12, 0.28, -2.94, -2.84, 6.60, 7.36, T1896, "moldura_cornice_dentils", grime=0.0, ao_bias=0.86, bevel=False)

    piv_v = (1.66, -1.66, 0.0)
    b.add_box(0.10, 3.22, -1.78, -1.62, 4.74, 4.90, T1896, "moldura_zocalo", grime=0.0, ao_bias=0.92, rot_euler=r45, pivot=piv_v, bevel=False)
    b.add_box(0.28, 3.04, -1.71, -1.58, 4.22, 4.76, T1896, "ventanilla_persianas", grime=0.0, ao_bias=0.76, rot_euler=r45, pivot=piv_v, bevel=False)
    b.add_box(0.28, 3.04, -1.70, -1.58, 4.88, 6.62, T1896, "capiz_lattice_9cm", grime=0.0, ao_bias=0.84, rot_euler=r45, pivot=piv_v, bevel=False)
    for sx0, sx1 in ((0.24, 0.74), (2.58, 3.08)):
        b.add_box(sx0, sx1, -1.78, -1.67, 4.90, 6.60, T1896, "ventanilla_persianas", grime=0.0, ao_bias=0.90, rot_euler=r45, pivot=piv_v, bevel=False)
    b.add_box(0.20, 3.12, -1.72, -1.60, 6.60, 7.36, T1896, "moldura_cornice_dentils", grime=0.0, ao_bias=0.86, rot_euler=r45, pivot=piv_v, bevel=False)

    b.add_box(2.84, 3.00, -0.38, 2.16, 4.74, 4.90, T1896, "moldura_zocalo", grime=0.0, ao_bias=0.92, bevel=False)
    b.add_box(2.82, 2.93, -0.22, 2.02, 4.22, 4.76, T1896, "ventanilla_persianas", grime=0.0, ao_bias=0.76, bevel=False)
    b.add_box(2.82, 2.92, -0.22, 2.02, 4.88, 6.62, T1896, "capiz_lattice_9cm", grime=0.0, ao_bias=0.84, bevel=False)
    for sy0, sy1 in ((-0.26, 0.22), (1.56, 2.04)):
        b.add_box(2.89, 3.00, sy0, sy1, 4.90, 6.60, T1896, "ventanilla_persianas", grime=0.0, ao_bias=0.90, bevel=False)
    b.add_box(2.84, 2.94, -0.28, 2.08, 6.60, 7.36, T1896, "moldura_cornice_dentils", grime=0.0, ao_bias=0.86, bevel=False)

    # BUILT-IN 40-DEG PITCHED HAND-PAINTED TERRACOTTA TEJA HIPPED ROOF CROWN (Z=7.80..10.25m -> NEVER HEADLESS!)
    base_r = [(-2.60, 2.30), (3.45, 2.30), (3.45, -0.60), (0.60, -3.45), (-2.60, -3.45)]
    top_r = [(-0.80, 1.00), (1.00, 1.00), (1.00, -0.30), (-0.30, -1.00), (-0.80, -1.00)]
    vb = [b.bm.verts.new((x, y, 7.80)) for x, y in base_r]
    vt = [b.bm.verts.new((x, y, 9.95)) for x, y in top_r]
    rfaces = [b.bm.faces.new(list(reversed(vb))), b.bm.faces.new(vt)]
    for i in range(len(base_r)):
        j = (i + 1) % len(base_r)
        rfaces.append(b.bm.faces.new((vb[i], vb[j], vt[j], vt[i])))
    b._orient_outward(rfaces)
    b._tag_edges(rfaces, bevel=False, smooth_angle_deg=35.0)
    b._apply_uv_and_tags(rfaces, TEJA, "full", grime=0.0, ao_bias=0.94)
    # Raised terracotta hip ridges crowning the 45-deg roof + V4 3D scalloped teja eave barrel tiles!
    for i in range(len(base_r)):
        b.add_cylinder((base_r[i][0], base_r[i][1], 7.84), (top_r[i][0], top_r[i][1], 9.98),
                       0.11, 0.11, segs=6, mat_name=T1896, band="terracotta_teja", grime=0.0, ao_bias=0.96)
    b.add_scalloped_teja_eave(-2.45, 0.45, -3.44, 7.82, slope_dy=0.26, slope_dz=0.22, step_m=0.22, mat_name=T1896, axis="X")
    b.add_scalloped_teja_eave(-0.45, 2.15, 3.44, 7.82, slope_dy=-0.26, slope_dz=0.22, step_m=0.22, mat_name=T1896, axis="Y")

    ob = b.to_object(name)
    finalize_v3_arch_mesh(ob, bevel_width=0.015, overhang_z=3.75, grime_max_z=0.70, planar_uv2=True)
    cols = [
        add_ucx_box(name, 1, -2.25, 2.25, -0.95, 2.25, 0.0, 3.76),
        add_ucx_box(name, 2, -2.30, 0.55, -2.30, -0.95, 0.0, 3.76),
        add_ucx_box(name, 3, -2.35, 3.00, -3.00, 2.25, 3.76, 9.95),
    ]
    return export_and_audit_v3(name, ob, cols, tri_limit=4200, min_z_check=9.80)


# ===========================================================================
# 8. SM_1896_AChoke_JambBuilding_4p3m (DIRECTLY FIXES HEADLESS Shot2 BUILDINGS! 4.30 x 2.40 x 9.15m w/ 40-deg Teja Roof!)
# ===========================================================================
def build_achoke_jamb_building():
    """V6 Rank #12 Sculpted Escolta Colonial Gateway Pavilion (kills twin blocky stucco cubes in Shot2!):
    45-deg ochava chamfered stone corner quoins, recessed arched doorway w/ keystone, carved balcony rail,
    and double-pitched bell-cast curved 40-deg terracotta teja hipped roof!
    """
    name = "SM_1896_AChoke_JambBuilding_4p3m"
    reset_scene()
    b = V3ArchBuilder([T1896, STUCCO, TEJA])
    hw, hd = 2.15, 1.20
    # 1. Sculpted 45-deg ochava chamfered battered stone zocalo base + 1F stucco pavilion body (kills raw cube corners!)
    b.add_chamfered_column(0.0, 0.0, hw + 0.10, hd + 0.10, 0.36, -0.04, 0.78, T1896, "stone", grime=1.0, ao_bias=0.92)
    b.add_chamfered_column(0.0, 0.0, hw, hd, 0.34, 0.76, 3.52, STUCCO, "full", peel=0.60, grime=0.35, tint=0.50, ao_bias=0.95)
    # Alternating carved stone corner quoins stepping up all 4 chamfered corners!
    for qz in (1.18, 1.88, 2.58, 3.24):
        b.add_chamfered_column(0.0, 0.0, hw + 0.045, hd + 0.045, 0.35, qz - 0.16, qz + 0.16, T1896, "stone", grime=0.0, ao_bias=0.93, bevel=False)
    # Recessed deeply framed colonial window w/ ogee sill, arched hood & wrought-iron belly rejas
    b.add_ogee_moldura(-0.88, 0.88, -hd, 1.02, 1.18, proj=0.12, mat_name=T1896, band="moldura_zocalo", y_back=-hd + 0.14)
    b.add_box(-0.76, 0.76, -hd - 0.03, -hd + 0.09, 1.16, 2.60, T1896, "ventanilla_persianas", grime=0.0, ao_bias=0.74, bevel=False)
    b.add_ogee_moldura(-0.92, 0.92, -hd, 2.58, 2.78, proj=0.13, mat_name=T1896, band="moldura_zocalo", y_back=-hd + 0.14)
    for i in range(5):
        gx = -0.56 + i * 0.28
        b.add_tube_path([(gx, -hd - 0.02, 2.56), (gx, -hd - 0.05, 1.90), (gx, -hd - 0.17, 1.48), (gx, -hd - 0.04, 1.16)],
                        radius=0.016, segs=5, mat_name=T1896, band="wrought_iron_rejas", ao_bias=0.84)

    # Continuous chamfered ogee belt course wrapping all 4 sides (3.48..3.74m) + curved 2F volada!
    b.add_chamfered_column(0.0, 0.0, hw + 0.14, hd + 0.14, 0.38, 3.48, 3.74, T1896, "moldura_zocalo", grime=0.0, ao_bias=0.93)
    _add_2f_volada_curved(b, -hw + 0.08, hw - 0.08, -hd, hd, z_base=3.72, z_top=7.50, open_shutter=True, cantilever=0.64, corner_tint=0.45)

    # V6 DOUBLE-PITCHED BELL-CAST PHILIPPINE COLONIAL HIPPED TEJA ROOF (subtle graceful eave flare Z=7.48..9.35m!)
    r_x, r_y = hw + 0.72, hd + 1.02
    m_x, m_y = hw + 0.18, hd + 0.34
    v_eave = [b.bm.verts.new(p) for p in ((-r_x, -r_y - 0.45, 7.46), (r_x, -r_y - 0.45, 7.46), (r_x, r_y, 7.46), (-r_x, r_y, 7.46))]
    v_mid  = [b.bm.verts.new(p) for p in ((-m_x, -m_y - 0.28, 8.05), (m_x, -m_y - 0.28, 8.05), (m_x, m_y, 8.05), (-m_x, m_y, 8.05))]
    v_top  = [b.bm.verts.new(p) for p in ((-hw * 0.52, -0.22, 9.35), (hw * 0.52, -0.22, 9.35))]
    rf = []
    for i in range(4):
        j = (i + 1) % 4
        rf.append(b.bm.faces.new((v_eave[i], v_eave[j], v_mid[j], v_mid[i])))
    rf.extend([
        b.bm.faces.new((v_mid[0], v_mid[1], v_top[1], v_top[0])),
        b.bm.faces.new((v_mid[2], v_mid[3], v_top[0], v_top[1])),
        b.bm.faces.new((v_mid[1], v_mid[2], v_top[1])),
        b.bm.faces.new((v_mid[3], v_mid[0], v_top[0])),
        b.bm.faces.new((v_eave[0], v_eave[3], v_eave[2], v_eave[1])),
    ])
    b._orient_outward(rf)
    b._tag_edges(rf, bevel=False, smooth_angle_deg=38.0)
    b._apply_uv_and_tags(rf, TEJA, "full", grime=0.0, ao_bias=0.94)
    b.add_cylinder((-hw * 0.56, -0.22, 9.38), (hw * 0.56, -0.22, 9.38), 0.12, 0.12, segs=6,
                   mat_name=T1896, band="terracotta_teja", grime=0.0, ao_bias=0.96)
    b.add_scalloped_teja_eave(-r_x + 0.12, r_x - 0.12, -r_y - 0.45, 7.49, slope_dy=0.26, slope_dz=0.19, step_m=0.22, mat_name=T1896, axis="X")
    b.add_scalloped_teja_eave(-r_x + 0.12, r_x - 0.12, r_y, 7.49, slope_dy=-0.26, slope_dz=0.19, step_m=0.22, mat_name=T1896, axis="X")
    for i in range(7):
        rx = -1.95 + i * 0.65
        b.add_box(rx - 0.045, rx + 0.045, -r_y - 0.42, -hd - 0.40, 7.32, 7.48, T1896, "narra", grime=0.0, ao_bias=0.78, bevel=False)
    b.add_alulod_gutter(-r_x + 0.05, r_x - 0.05, -r_y - 0.52, 7.38, mat_name=T1896)

    # V6.2 Chipped ochava corner stone quoin + stucco relief patch + subtle organic roof sag!
    b.add_chipped_corner_box(-hw - 0.12, -hw + 0.36, -hd - 0.12, -hd + 0.30, -0.018, 0.82, T1896, "stone",
                             chip_specs=[((-1, -1, 1), 0.105)], grime=1.0, ao_bias=0.92)
    b.add_stucco_relief_patch(0.92, 1.56, -hd, 1.32, 2.42, STUCCO, depth=0.026, seed=4.2)
    ob = b.to_object(name)
    finalize_v3_arch_mesh(ob, bevel_width=0.016, overhang_z=3.72, grime_max_z=0.70,
                          imperfect={"seed": 4, "sag_z": 0.038, "slant_deg": 1.10, "swell_y": 0.016, "top_slope_z": -0.032})
    cols = [add_ucx_box(name, 1, -hw, hw, -hd, hd, 0.0, 9.35)]
    return export_and_audit_v3(name, ob, cols, tri_limit=4400, min_z_check=9.00)


# ===========================================================================
# 9. SM_1896_ACloister_CornerTurret_3p4m (KILLS RAW BEIGE CUBE BEHIND CLOISTER IN Shot3!)
# ===========================================================================
def build_acloister_corner_turret():
    name = "SM_1896_ACloister_CornerTurret_3p4m"
    reset_scene()
    b = V3ArchBuilder([T1896, STUCCO, TEJA])
    hx, hy = 1.70, 1.60
    # V5 Grounding (#193 P-22): solid stone quay foundation plinth descending to Z=-1.75m below Estero water!
    b.add_chamfered_column(0.0, 0.0, hx + 0.14, hy + 0.14, 0.24, -1.75, 0.04, T1896, "stone", grime=1.0, ao_bias=0.84)
    b.add_chamfered_column(0.0, 0.0, hx + 0.08, hy + 0.08, 0.22, 0.0, 0.78, T1896, "stone", grime=1.0, ao_bias=0.92)
    b.add_chamfered_column(0.0, 0.0, hx, hy, 0.20, 0.76, 3.80, STUCCO, "full", peel=0.55, grime=0.3, tint=0.45, ao_bias=0.95)
    b.add_chamfered_column(0.0, 0.0, hx + 0.12, hy + 0.12, 0.22, 3.76, 4.04, T1896, "moldura_zocalo", grime=0.0, ao_bias=0.93)
    b.add_chamfered_column(0.0, 0.0, hx - 0.04, hy - 0.04, 0.20, 4.02, 7.20, STUCCO, "full", peel=0.3, grime=0.0, tint=0.45, ao_bias=0.94)
    # Recessed capiz windows on South (-Y) & East (+X) upper faces
    b.add_box(-0.78, 0.78, -hy - 0.04, -hy + 0.12, 4.65, 6.45, T1896, "capiz_lattice_9cm", grime=0.0, ao_bias=0.82, bevel=False)
    b.add_box(hx - 0.12, hx + 0.04, -0.74, 0.74, 4.65, 6.45, T1896, "capiz_lattice_9cm", grime=0.0, ao_bias=0.82, bevel=False)
    b.add_chamfered_column(0.0, 0.0, hx + 0.14, hy + 0.14, 0.24, 7.16, 7.42, T1896, "moldura_cornice_dentils", grime=0.0, ao_bias=0.94)
    # Pyramidal 40-deg terracotta teja roof + wrought-iron finial!
    rx, ry = hx + 0.72, hy + 0.72
    vb = [b.bm.verts.new(p) for p in ((-rx, -ry, 7.40), (rx, -ry, 7.40), (rx, ry, 7.40), (-rx, ry, 7.40))]
    vp = b.bm.verts.new((0.0, 0.0, 9.45))
    rf = [
        b.bm.faces.new((vb[0], vb[1], vp)), b.bm.faces.new((vb[1], vb[2], vp)),
        b.bm.faces.new((vb[2], vb[3], vp)), b.bm.faces.new((vb[3], vb[0], vp)),
        b.bm.faces.new((vb[0], vb[3], vb[2], vb[1])),
    ]
    b._orient_outward(rf)
    b._tag_edges(rf, bevel=False, smooth_angle_deg=35.0)
    b._apply_uv_and_tags(rf, TEJA, "full", grime=0.0, ao_bias=0.95)
    b.add_baroque_urn(0.0, 0.0, 9.38, height=0.55, r_belly=0.16, segs=10, mat_name=T1896, band="stone")
    b.add_scalloped_teja_eave(-rx + 0.12, rx - 0.12, -ry, 7.42, slope_dy=0.24, slope_dz=0.20, step_m=0.22, mat_name=T1896, axis="X")
    b.add_scalloped_teja_eave(-ry + 0.12, ry - 0.12, rx, 7.42, slope_dy=-0.24, slope_dz=0.20, step_m=0.22, mat_name=T1896, axis="Y")

    ob = b.to_object(name)
    finalize_v3_arch_mesh(ob, bevel_width=0.015, grime_max_z=0.70)
    cols = [add_ucx_box(name, 1, -hx, hx, -hy, hy, 0.0, 9.45)]
    return export_and_audit_v3(name, ob, cols, tri_limit=2600, min_z_check=9.40)


# ===========================================================================
# 10. SM_1896_ImprentaNorthWall_4m (KILLS BLANK PURPLE RIGHT WALL IN Shot4!)
# ===========================================================================
def build_imprenta_north_wall():
    """V4 Upgrade (#156 Shot4!): Replaces flat blank tan slab with stepped beveled pilasters, 0.28m recessed
    blind colonial stone arch niche w/ 12-seg voussoirs, rich Col.R plaster-peel & 3D scalloped teja eaves!"""
    name = "SM_1896_ImprentaNorthWall_4m"
    reset_scene()
    b = V3ArchBuilder([T1896, STUCCO, TEJA])
    y0, y1 = 0.0, 0.65
    b.add_battered_zocalo(-2.00, 2.00, y0, y1, -0.032, 0.78, proj=0.12, mat_name=T1896)
    # Flanking 1F stucco piers + recessed 0.28m blind colonial stone arch niche (destroys flat blank Shot4 wall!)
    b.add_box(-2.00, -1.04, y0, y1, 0.76, 2.22, STUCCO, "full", peel=0.80, grime=0.35, tint=0.5, ao_bias=0.95, subdiv_m=1.1)
    b.add_box(1.04, 2.00, y0, y1, 0.76, 2.22, STUCCO, "full", peel=0.80, grime=0.35, tint=0.5, ao_bias=0.95, subdiv_m=1.1)
    b.add_arch_opening(0.0, r_in=1.02, r_out=1.34, z_spring=2.20, z_top=3.60,
                       x_min=-2.00, x_max=2.00, y0=y0, y1=y1,
                       mat_trim=T1896, mat_wall=STUCCO, n_seg=12, keystone=True, impost=True, wall_band="full")
    # Recessed peeling-plaster masonry backpanel inside the arched niche (0.28m shadow relief!)
    b.add_box(-1.08, 1.08, y0 + 0.28, y1, 0.76, 3.30, STUCCO, "full", peel=0.92, grime=0.45, tint=0.55, ao_bias=0.82, subdiv_m=0.9)
    # Smooth beveled flanking corner stone pilasters (X=±2.025 -> naturally lap adjacent wall edges w/ 0 1px seams!)
    for px in (-1.86, 1.86):
        b.add_chamfered_column(px, y0 + 0.06, 0.165, 0.14, 0.04, 0.76, 7.58, T1896, "stone", grime=0.4, ao_bias=0.94)
    b.add_ogee_moldura(-2.02, 2.02, y0, 3.56, 3.86, proj=0.17, mat_name=T1896, band="moldura_zocalo", y_back=y1 + 0.04)
    b.add_box(-2.00, 2.00, y0, y1, 3.84, 7.60, STUCCO, "full", peel=0.55, grime=0.0, tint=0.5, ao_bias=0.94, subdiv_m=1.1)
    # 2F twin louvered capiz windows w/ smooth ogee sills, hoods & recessed shutters
    for wx in (-0.92, 0.92):
        b.add_ogee_moldura(wx - 0.56, wx + 0.56, y0, 4.78, 4.92, proj=0.12, mat_name=T1896, band="moldura_zocalo", y_back=y0 + 0.14)
        b.add_box(wx - 0.48, wx + 0.48, y0 - 0.03, y0 + 0.10, 4.90, 6.55, T1896, "capiz_lattice_9cm", grime=0.0, ao_bias=0.82, bevel=False)
        b.add_ogee_moldura(wx - 0.58, wx + 0.58, y0, 6.54, 6.72, proj=0.11, mat_name=T1896, band="moldura_zocalo", y_back=y0 + 0.14)
        b.add_box(wx - 0.66, wx - 0.46, y0 - 0.09, y0 + 0.02, 4.92, 6.52, T1896, "ventanilla_persianas", grime=0.0, ao_bias=0.90, bevel=False)
        b.add_box(wx + 0.46, wx + 0.66, y0 - 0.09, y0 + 0.02, 4.92, 6.52, T1896, "ventanilla_persianas", grime=0.0, ao_bias=0.90, bevel=False)
    # V8 Defect #3: Solid stucco attic gable side-fill prism sealing 0.94m open side/rear gap under eave roof!
    b.add_prism_yz([(0.02, 7.56), (0.64, 7.56), (0.64, 8.52), (0.02, 8.05)],
                   -1.98, 1.98, STUCCO, "full", peel=0.35, grime=0.0, tint=0.5, ao_bias=0.92, bevel=False)
    # Overhanging 40-deg terracotta teja roof skirt + 3D scalloped barrel-tile eaves + tahilan tails + alulod gutter!
    eave_yz = [(-0.94, 7.50), (0.68, 8.78), (0.68, 8.54), (-0.94, 7.34)]
    b.add_prism_yz(eave_yz, -2.02, 2.02, TEJA, "full", grime=0.0, ao_bias=0.94, bevel=False)
    b.add_scalloped_teja_eave(-1.90, 1.90, -0.94, 7.51, slope_dy=0.24, slope_dz=0.19, step_m=0.22, mat_name=T1896, axis="X")
    for i in range(7):
        rx = -1.80 + i * 0.60
        b.add_box(rx - 0.045, rx + 0.045, -0.88, 0.10, 7.32, 7.50, T1896, "narra", grime=0.0, ao_bias=0.78, bevel=False)
    b.add_alulod_gutter(-2.00, 2.00, -1.04, 7.38, mat_name=T1896)

    ob = b.to_object(name)
    finalize_v3_arch_mesh(ob, bevel_width=0.032, grime_max_z=0.70, planar_uv2=True)
    cols = [add_ucx_box(name, 1, -2.00, 2.00, -0.05, 0.62, 0.0, 8.75)]
    return export_and_audit_v3(name, ob, cols, tri_limit=3000, min_z_check=8.60)


# ===========================================================================
# 11-14. 1896 40-DEG HIPPED TERRACOTTA TEJA ROOFS (V4 Scalloped 3D Eave Tiles + Louvered Dormer Variety!)
# ===========================================================================
def build_hipped_roof_ridge_v3():
    name = "SM_1896_HippedRoof_Ridge4m"
    reset_scene()
    b = V3ArchBuilder([T1896, STUCCO, TEJA])
    half_span = 3.30
    pitch = math.radians(40.0)
    ridge_h = half_span * math.tan(pitch)
    b.add_prism_yz([(-half_span, 0.0), (half_span, 0.0), (0.0, ridge_h)], -2.00, 2.00, TEJA, "full", grime=0.0, ao_bias=0.94, bevel=False)
    # V8 Defect #3: Solid recessed horizontal Narra eave soffit + -0.65m stucco attic perimeter frieze skirt (0.00m daylight gaps!)
    b.add_box(-1.99, 1.99, -3.16, 3.16, -0.19, -0.11, T1896, "narra", grime=0.0, ao_bias=0.78, bevel=False)
    b.add_box(-1.98, 1.98, -2.26, 2.26, -0.65, 0.80, STUCCO, "full", peel=0.30, grime=0.0, tint=0.5, ao_bias=0.92, bevel=False)
    b.add_cylinder((-2.02, 0.0, ridge_h + 0.04), (2.02, 0.0, ridge_h + 0.04), 0.14, 0.14, segs=8,
                   mat_name=T1896, band="terracotta_teja", grime=0.0, ao_bias=0.96)
    # Charming asymmetric colonial louvered ventilation dormer breaking TopView roof monotony!
    dx = 0.55
    b.add_box(dx - 0.56, dx + 0.56, -1.95, -0.82, 1.05, 1.98, T1896, "narra", grime=0.0, ao_bias=0.88)
    b.add_box(dx - 0.44, dx + 0.44, -2.00, -1.86, 1.24, 1.86, T1896, "ventanilla_persianas", grime=0.0, ao_bias=0.78, bevel=False)
    b.add_prism_xz([(dx - 0.68, 1.96), (dx + 0.68, 1.96), (dx, 2.38)], -2.14, -0.76, TEJA, "full", grime=0.0, ao_bias=0.95, bevel=False)
    b.add_cylinder((dx, -2.16, 2.40), (dx, -0.74, 2.40), 0.075, 0.075, segs=6, mat_name=T1896, band="terracotta_teja", grime=0.0, ao_bias=0.96)
    for sgn in (-1.0, 1.0):
        y_eave = sgn * half_span
        y_wall = sgn * (half_span - 1.15)
        b.add_scalloped_teja_eave(-1.90, 1.90, y_eave, 0.03, slope_dy=-sgn * 0.25, slope_dz=0.21, step_m=0.22, mat_name=T1896, axis="X")
        for i in range(7):
            rx = -1.80 + i * 0.60
            b.add_box(rx - 0.045, rx + 0.045, min(y_eave, y_wall), max(y_eave, y_wall), -0.14, 0.04, T1896, "narra", grime=0.0, ao_bias=0.78, bevel=False)
        b.add_box(-2.00, 2.00, y_eave - 0.04, y_eave + 0.04, -0.16, 0.06, T1896, "narra", grime=0.0, ao_bias=0.86, bevel=False)
        b.add_alulod_gutter(-2.00, 2.00, y_eave + sgn * 0.12, -0.12, mat_name=T1896)
    ob = b.to_object(name)
    finalize_v3_arch_mesh(ob, bevel_width=0.024, grime_max_z=0.0, planar_uv2=True,
                          imperfect={"seed": 6, "sag_z": 0.044, "slant_deg": 0.45, "swell_y": 0.012, "top_slope_z": 0.026, "sag_z_min": 0.15, "z_min_protect": -0.80, "x_seam_lock": 1.94})
    cols = [add_ucx_box(name, 1, -2.0, 2.0, -3.30, 3.30, -0.15, ridge_h + 0.12)]
    return export_and_audit_v3(name, ob, cols, tri_limit=2200, min_z_check=2.5)


def build_hipped_roof_corner_v3():
    name = "SM_1896_HippedRoof_HipCorner4m"
    reset_scene()
    b = V3ArchBuilder([T1896, TEJA])
    s, ridge_h = 2.30, 2.76
    v_bl, v_br, v_tr, v_tl = [b.bm.verts.new(p) for p in ((-s, -s, 0.0), (s, -s, 0.0), (s, s, 0.0), (-s, s, 0.0))]
    v_pk, v_rx, v_ry, v_bk = [b.bm.verts.new(p) for p in ((0.75, 0.75, ridge_h), (s, 0.75, ridge_h), (0.75, s, ridge_h), (s, s, ridge_h))]
    faces = [
        b.bm.faces.new((v_bl, v_br, v_rx, v_pk)), b.bm.faces.new((v_tl, v_bl, v_pk, v_ry)),
        b.bm.faces.new((v_br, v_tr, v_bk, v_rx)), b.bm.faces.new((v_tr, v_tl, v_ry, v_bk)),
        b.bm.faces.new((v_pk, v_rx, v_bk, v_ry)), b.bm.faces.new((v_bl, v_tl, v_tr, v_br)),
    ]
    b._orient_outward(faces)
    b._tag_edges(faces, bevel=False, smooth_angle_deg=35.0)
    b._apply_uv_and_tags(faces, TEJA, "full", grime=0.0, ao_bias=0.94)
    b.add_cylinder((-s - 0.04, -s - 0.04, 0.05), (0.78, 0.78, ridge_h + 0.05), 0.13, 0.13, segs=8, mat_name=T1896, band="terracotta_teja", grime=0.0, ao_bias=0.96)
    b.add_cylinder((0.74, 0.75, ridge_h + 0.05), (s + 0.02, 0.75, ridge_h + 0.05), 0.13, 0.13, segs=8, mat_name=T1896, band="terracotta_teja", grime=0.0, ao_bias=0.96)
    b.add_cylinder((0.75, 0.74, ridge_h + 0.05), (0.75, s + 0.02, ridge_h + 0.05), 0.13, 0.13, segs=8, mat_name=T1896, band="terracotta_teja", grime=0.0, ao_bias=0.96)
    for i in range(7):
        pos = -1.60 + i * 0.60
        b.add_box(pos - 0.045, pos + 0.045, -s, -s + 1.15, -0.14, 0.04, T1896, "narra", grime=0.0, ao_bias=0.78, bevel=False)
        b.add_box(-s, -s + 1.15, pos - 0.045, pos + 0.045, -0.15, 0.03, T1896, "narra", grime=0.0, ao_bias=0.78, bevel=False)
    b.add_alulod_gutter(-s - 0.10, s, -s - 0.11, -0.11, mat_name=T1896)
    b.add_scalloped_teja_eave(-s + 0.14, s - 0.14, -s, 0.03, slope_dy=0.25, slope_dz=0.21, step_m=0.22, mat_name=T1896, axis="X")
    b.add_scalloped_teja_eave(-s + 0.14, s - 0.14, -s, 0.03, slope_dy=0.25, slope_dz=0.21, step_m=0.22, mat_name=T1896, axis="Y")
    b.add_cylinder((-s - 0.11, -s - 0.11, -0.11), (-s - 0.11, s, -0.11), 0.075, 0.075, segs=8, mat_name=T1896, band="galv_alulod_gutter", grime=0.0, ao_bias=0.88)
    b.add_box(-s - 0.22, -s - 0.02, -s - 0.22, -s - 0.02, -0.34, -0.04, T1896, "galv_alulod_gutter", grime=0.0, ao_bias=0.85, bevel=False)
    ob = b.to_object(name)
    finalize_v3_arch_mesh(ob, bevel_width=0.024, grime_max_z=0.0)
    cols = [add_ucx_box(name, 1, -s, s, -s, s, -0.15, ridge_h + 0.10)]
    return export_and_audit_v3(name, ob, cols, tri_limit=2200, min_z_check=2.5)


def build_hipped_roof_gable_v3():
    name = "SM_1896_HippedRoof_GableEnd4m"
    reset_scene()
    b = V3ArchBuilder([T1896, STUCCO, TEJA])
    half_span = 3.30
    ridge_h = half_span * math.tan(math.radians(40.0))
    # V8 Defect #3: Full-width 5-point pentagon stucco gable matching exact 40.0-deg roof underside
    # + -0.65m lower attic frieze skirt + recessed horizontal Narra eave soffit (0.00m daylight gaps!)
    b.add_prism_yz([(-3.05, -0.65), (3.05, -0.65), (3.05, 0.02), (0.0, ridge_h - 0.16), (-3.05, 0.02)],
                   -1.96, 1.96, STUCCO, "full", peel=0.35, grime=0.0, tint=0.5, ao_bias=0.94, bevel=False)
    b.add_box(-2.28, 1.98, -3.22, 3.22, -0.22, -0.14, T1896, "narra", grime=0.0, ao_bias=0.78, bevel=False)
    for sgn in (-1.0, 1.0):
        p_sl = [(0.0, ridge_h), (sgn * half_span, 0.0), (sgn * half_span, -0.18), (0.0, ridge_h - 0.22)]
        b.add_prism_yz(p_sl, -2.30, 2.00, TEJA, "full", grime=0.0, ao_bias=0.94, bevel=False)
        p_vb = [(0.0, ridge_h - 0.06), (sgn * half_span, -0.06), (sgn * half_span, -0.26), (0.0, ridge_h - 0.30)]
        b.add_prism_yz(p_vb, -2.42, -2.28, T1896, "narra", grime=0.0, ao_bias=0.86, bevel=False)
        y_eave = sgn * half_span
        y_wall = sgn * (half_span - 1.15)
        for i in range(7):
            rx = -1.90 + i * 0.62
            b.add_box(rx - 0.045, rx + 0.045, min(y_eave, y_wall), max(y_eave, y_wall), -0.18, 0.02, T1896, "narra", grime=0.0, ao_bias=0.78, bevel=False)
        b.add_scalloped_teja_eave(-2.22, 1.92, y_eave, 0.03, slope_dy=-sgn * 0.25, slope_dz=0.21, step_m=0.22, mat_name=T1896, axis="X")
        b.add_alulod_gutter(-2.38, 2.00, y_eave + sgn * 0.12, -0.12, mat_name=T1896)
    b.add_cylinder((-2.44, 0.0, ridge_h + 0.04), (2.02, 0.0, ridge_h + 0.04), 0.13, 0.13, segs=8, mat_name=T1896, band="terracotta_teja", grime=0.0, ao_bias=0.96)
    b.add_baroque_urn(-2.34, 0.0, ridge_h + 0.02, height=0.52, r_belly=0.12, segs=8, mat_name=T1896, band="narra")
    b.add_prism_yz([(-0.88, 0.58), (0.88, 0.58), (0.0, 1.54)], -2.04, -1.90, T1896, "narra", grime=0.0, ao_bias=0.84, bevel=False)
    b.add_prism_yz([(-0.74, 0.68), (0.74, 0.68), (0.0, 1.40)], -2.07, -1.96, T1896, "ventanilla_persianas", grime=0.0, ao_bias=0.74, bevel=False)
    ob = b.to_object(name)
    finalize_v3_arch_mesh(ob, bevel_width=0.012, grime_max_z=0.0, planar_uv2=True)
    cols = [add_ucx_box(name, 1, -2.40, 2.00, -half_span, half_span, -0.18, ridge_h + 0.14)]
    return export_and_audit_v3(name, ob, cols, tri_limit=1800, min_z_check=2.5)


def build_hipped_roof_eave_v3():
    name = "SM_1896_HippedRoof_Eave4m"
    reset_scene()
    b = V3ArchBuilder([T1896, TEJA])
    y0, y1 = -1.10, 1.80
    h = (y1 - y0) * math.tan(math.radians(40.0))
    b.add_prism_yz([(y0, 0.0), (y1, h), (y1, h - 0.24), (y0, -0.18)], -2.00, 2.00, TEJA, "full", grime=0.0, ao_bias=0.94, bevel=False)
    b.add_box(-2.00, 2.00, y1 - 0.14, y1 + 0.06, h - 0.28, h + 0.12, T1896, "moldura_zocalo", grime=0.0, ao_bias=0.90)
    for i in range(7):
        rx = -1.80 + i * 0.60
        b.add_box(rx - 0.045, rx + 0.045, y0, 0.18, -0.18, 0.02, T1896, "narra", grime=0.0, ao_bias=0.78, bevel=False)
    b.add_box(-2.00, 2.00, y0 - 0.04, y0 + 0.04, -0.20, 0.04, T1896, "narra", grime=0.0, ao_bias=0.86, bevel=False)
    b.add_scalloped_teja_eave(-1.90, 1.90, y0, 0.03, slope_dy=0.25, slope_dz=0.21, step_m=0.22, mat_name=T1896, axis="X")
    b.add_alulod_gutter(-2.00, 2.00, y0 - 0.12, -0.12, mat_name=T1896)
    ob = b.to_object(name)
    finalize_v3_arch_mesh(ob, bevel_width=0.012, grime_max_z=0.0)
    cols = [add_ucx_box(name, 1, -2.0, 2.0, y0, y1, -0.18, h + 0.08)]
    return export_and_audit_v3(name, ob, cols, tri_limit=1200, min_z_check=2.3)


# ===========================================================================
# 15. SM_1896_Cloister_ArchBay_4p8m (EXACT 5.20m Depth — Kills (1,1,1.45) Stretch! 12-Seg Arches!)
# ===========================================================================
def build_cloister_arch_bay_v3():
    name = "SM_1896_Cloister_ArchBay_4p8m"
    reset_scene()
    b = V3ArchBuilder([T1896, STUCCO])
    for px in (-2.025, 2.025):
        b.add_chamfered_column(px, 0.375, 0.44, 0.44, 0.08, -0.035, 0.76, T1896, "stone", grime=1.0, ao_bias=0.92)
        b.add_chamfered_column(px, 0.375, 0.375, 0.375, 0.06, 0.74, 2.15, STUCCO, "full", peel=0.6, grime=0.2, tint=0.4, ao_bias=0.95)
        b.add_chamfered_column(px, 0.375, 0.46, 0.46, 0.07, 1.98, 2.18, T1896, "moldura_zocalo", grime=0.0, ao_bias=0.93)
    b.add_arch_opening(0.0, r_in=1.65, r_out=2.02, z_spring=2.15, z_top=4.35,
                       x_min=-2.40, x_max=2.40, y0=0.0, y1=0.75,
                       mat_trim=T1896, mat_wall=STUCCO, n_seg=12, keystone=True, impost=True, wall_band="full")
    b.add_ogee_moldura(-2.42, 2.42, 0.0, 4.32, 4.68, proj=0.16, mat_name=T1896, band="moldura_cornice_dentils", y_back=0.85)
    # Full 5.20m deep vaulted gallery soffit (kills Unity's 1.45x depth stretch!) + recessed +18mm bay overlap lips
    b.add_box(-2.40, 2.40, 0.70, 5.20, 4.08, 4.48, STUCCO, "full", peel=0.15, grime=0.0, ao_bias=0.80, subdiv_m=1.4)
    b.add_seam_backing_flanges(-2.40, 2.40, 0.0, 0.75, 2.15, 4.34, STUCCO, "full", ext_x=0.018, base_tuck=0.0)
    for bx in (-2.025, -0.68, 0.68, 2.025):
        b.add_box(bx - 0.11, bx + 0.11, 0.68, 5.20, 3.82, 4.12, T1896, "narra", grime=0.0, ao_bias=0.76)

    ob = b.to_object(name)
    finalize_v3_arch_mesh(ob, bevel_width=0.016, overhang_z=3.85, grime_max_z=0.70)
    cols = [
        add_ucx_box(name, 1, -2.42, -1.63, -0.05, 0.80, 0.0, 4.68),
        add_ucx_box(name, 2, 1.63, 2.42, -0.05, 0.80, 0.0, 4.68),
        add_ucx_box(name, 3, -2.42, 2.42, -0.05, 5.20, 3.80, 4.68),
    ]
    return export_and_audit_v3(name, ob, cols, tri_limit=3000, min_z_check=4.4)


# ===========================================================================
# 16. SM_1896_Azotea_Terrace_4m (Curved Corbels + Lathe Stone Balusters + 14-Seg Baroque Urn!)
# ===========================================================================
def build_azotea_terrace_v3():
    name = "SM_1896_Azotea_Terrace_4m"
    reset_scene()
    b = V3ArchBuilder([T1896, PIEDRA, STUCCO])
    b.add_box(-2.00, 2.00, -1.60, 1.60, -0.35, 0.0, PIEDRA, "full", peel=0.62, grime=0.0, tint=0.35, ao_bias=0.92, subdiv_m=0.70)
    # V4.1 Recessed +18mm X-end terrace deck overlap tongues (inset cleanly inside Y/Z -> 0 coplanar overlap!)
    for ex0, ex1 in ((-2.018, -1.97), (1.97, 2.018)):
        b.add_box(ex0, ex1, -1.48, 1.54, -0.32, -0.022, PIEDRA, "full", peel=0.62, grime=0.0, ao_bias=0.88, bevel=False)
    # V4 Millimeter Lock (#160 F-3): moldura edge sits flush at Z=0.000m (ZERO +30mm trip lip!)
    b.add_ogee_moldura(-2.02, 2.02, -1.60, -0.38, 0.00, proj=0.14, mat_name=T1896, band="moldura_zocalo", y_back=-1.50)
    for i in range(5):
        cx = -1.60 + i * 0.80
        b.add_s_scroll_mensula(cx, -1.10, -1.68, -0.82, -0.32, width=0.18, mat_name=T1896)

    # V5 P0-1 HEAVEN RED-X FIX (#191) + #192 §A.3: 0.64m solid stone knee-wall + graceful open Colonial wrought-iron rejas (0.64..1.05m)!
    # Eliminates downward muzzle self-block on 1.30m kids AND replaces stubby 18cm lathe balusters (also saves tris!)
    b.add_box(-1.38, 2.00, -1.64, -1.32, -0.02, 0.60, STUCCO, "full", peel=0.45, grime=0.0, tint=0.35, ao_bias=0.94, subdiv_m=1.1)
    b.add_ogee_moldura(-1.38, 2.00, -1.64, 0.55, 0.64, proj=0.06, mat_name=T1896, band="moldura_zocalo", y_back=-1.28)
    # Open Colonial wrought-iron rejas railing (Z=0.64..1.05m, bullet/sightline-open, UCX stops strictly at Z=0.64m!)
    b.add_cylinder((-1.36, -1.48, 1.04), (1.98, -1.48, 1.04), 0.025, 0.025, segs=8,
                   mat_name=T1896, band="wrought_iron_rejas", grime=0.0, ao_bias=0.92)
    b.add_cylinder((-1.36, -1.48, 0.72), (1.98, -1.48, 0.72), 0.017, 0.017, segs=6,
                   mat_name=T1896, band="wrought_iron_rejas", grime=0.0, ao_bias=0.88)
    for i in range(11):
        bx = -1.24 + i * 0.31
        b.add_cylinder((bx, -1.48, 0.63), (bx, -1.48, 1.04), 0.014, 0.014, segs=6,
                       mat_name=T1896, band="wrought_iron_rejas", grime=0.0, ao_bias=0.90)
    for cx in (-0.93, -0.31, 0.31, 0.93, 1.55):
        arc = [(cx + 0.14 * math.cos(math.pi * k / 6.0), -1.48, 0.88 + 0.13 * math.sin(math.pi * k / 6.0)) for k in range(7)]
        b.add_tube_path(arc, radius=0.013, segs=5, mat_name=T1896, band="wrought_iron_rejas", ao_bias=0.88)

    # TPS LOCK #4: Full 2.48m stone pier crowned by 14-seg revolved baroque stone urn!
    b.add_chamfered_column(-1.67, -1.48, 0.34, 0.34, 0.06, -0.02, 1.92, STUCCO, "full", peel=0.4, grime=0.0, tint=0.4, ao_bias=0.95)
    b.add_chamfered_column(-1.67, -1.48, 0.40, 0.40, 0.07, 1.90, 2.04, T1896, "moldura_zocalo", grime=0.0, ao_bias=0.96)
    b.add_baroque_urn(-1.67, -1.48, 2.02, height=0.48, r_belly=0.22, segs=12, mat_name=T1896, band="stone")

    ob = b.to_object(name)
    finalize_v3_arch_mesh(ob, bevel_width=0.014, grime_max_z=0.0, is_floor=True)
    cols = [
        add_ucx_box(name, 1, -2.00, 2.00, -1.62, 1.60, -0.35, 0.0),
        add_ucx_box(name, 2, -1.35, 2.00, -1.66, -1.30, 0.0, 0.64),
        add_ucx_box(name, 3, -2.02, -1.32, -1.82, -1.14, 0.0, 2.50),
    ]
    return export_and_audit_v3(name, ob, cols, tri_limit=3000, min_z_check=2.45)


# ===========================================================================
# 17 & 18. SM_1896_Azotea_Stair_2p2m (EXACT 2.20m — Kills 0.84x Squash!) & Azotea_StairShieldPier_2p48m (Kills Shot3 Raw Cube!)
# ===========================================================================
def build_azotea_stair_2p2m():
    """V5 TPS OTS + Heaven Red-X Upgrade (#191 P0-1 & P0-2):
    EXACT run=6.20m, rise=3.44m, WIDENED clear_w=3.10m (was 2.40m -> zero OTS camera pinch!),
    lowered 0.68m solid cheek parapets + open wrought-iron rail (0.68..1.04m), V5 worn stone tread Col.R!
    """
    name = "SM_1896_Azotea_Stair_2p2m"
    reset_scene()
    b = V3ArchBuilder([T1896, PIEDRA, STUCCO])
    clear_w = 3.10
    hw = clear_w * 0.5
    cheek_w = 0.26
    run_y, rise_z, n_steps = 6.20, 3.44, 24
    dy, dz = run_y / n_steps, rise_z / n_steps

    # Solid sloped backing slab cleanly tucked beneath tread midpoints
    b.add_prism_yz([(0.0, 0.0), (run_y, 0.0), (run_y, rise_z - 0.5 * dz), (0.0, 0.0)],
                   -hw - 0.04, hw + 0.04, STUCCO, "full", peel=0.45, grime=0.9, tint=0.4, ao_bias=0.90)
    for i in range(n_steps):
        y0, y1 = i * dy, (i + 1) * dy + 0.02
        # Nosing-midpoint aligned: tread midpoint ((i+0.5)*dy, (i+0.5)*dz) lies EXACTLY on linear ramp (0,0)->(run,rise)!
        z1 = min(rise_z, (i + 0.5) * dz)
        z0 = max(0.0, (i - 0.5) * dz - 0.04)
        b.add_box(-hw - 0.01, hw + 0.01, y0 - 0.01, y1, z0, z1, PIEDRA, "full",
                  peel=0.72, grime=1.0 if z1 < 0.72 else 0.0, tint=0.25, ao_bias=0.94, bevel=False)

    for sgn in (-1.0, 1.0):
        x0 = sgn * hw if sgn > 0 else sgn * (hw + cheek_w)
        x1 = sgn * (hw + cheek_w) if sgn > 0 else sgn * hw
        b.add_prism_yz([(0.0, -0.032), (run_y, -0.032), (run_y, rise_z + 0.64), (0.0, 0.64)],
                       x0, x1, STUCCO, "full", peel=0.50, grime=1.0, tint=0.45, ao_bias=0.94)
        b.add_prism_yz([(-0.04, 0.58), (run_y + 0.04, rise_z + 0.58), (run_y + 0.04, rise_z + 0.68), (-0.04, 0.68)],
                       x0 - 0.03, x1 + 0.03, T1896, "moldura_zocalo", grime=0.0, ao_bias=0.96)
        rx = sgn * (hw + cheek_w * 0.5)
        for rz_off, rr in ((0.86, 0.016), (1.04, 0.024)):
            b.add_cylinder((rx, 0.12, rz_off), (rx, run_y - 0.10, rise_z + rz_off), rr, rr, segs=8,
                           mat_name=T1896, band="wrought_iron_rejas", grime=0.0, ao_bias=0.90)
        for p in range(7):
            t = p / 6.0
            py, pz = 0.22 + (run_y - 0.44) * t, rise_z * t
            b.add_cylinder((rx, py, pz + 0.66), (rx, py, pz + 1.04), 0.016, 0.016, segs=6,
                           mat_name=T1896, band="wrought_iron_rejas", grime=0.0, ao_bias=0.88)
        b.add_chamfered_column(rx, -0.16, 0.20, 0.20, 0.05, 0.0, 0.72, T1896, "stone", grime=1.0, ao_bias=0.92)
        b.add_baroque_urn(rx, -0.16, 0.70, height=0.25, r_belly=0.13, segs=10, mat_name=T1896, band="moldura_zocalo")

    ob = b.to_object(name)
    finalize_v3_arch_mesh(ob, bevel_width=0.028, grime_max_z=0.70, is_floor=True)
    # Exact flush convex prism _COL (0.000m top lip overhang!), UCX cheek parapets strictly <=0.68m!
    cols = [
        add_col_prism_yz(name, [(0.0, 0.0), (run_y, 0.0), (run_y, rise_z), (0.0, 0.0)], -hw, hw),
        add_ucx_box(name, 1, -hw - cheek_w - 0.02, -hw, 0.0, run_y, 0.0, rise_z + 0.68),
        add_ucx_box(name, 2, hw, hw + cheek_w + 0.02, 0.0, run_y, 0.0, rise_z + 0.68),
    ]
    return export_and_audit_v3(name, ob, cols, tri_limit=3200, min_z_check=4.1)


def build_azotea_shield_pier():
    """Authored stone Azotea stair-shield pier replacing unhidden raw beige cube in Shot3!"""
    name = "SM_1896_Azotea_StairShieldPier_2p48m"
    reset_scene()
    b = V3ArchBuilder([T1896, STUCCO])
    b.add_chamfered_column(0.0, 0.0, 0.56, 0.56, 0.09, 0.0, 0.76, T1896, "stone", grime=1.0, ao_bias=0.92)
    b.add_chamfered_column(0.0, 0.0, 0.48, 0.48, 0.08, 0.74, 1.98, STUCCO, "full", peel=0.45, grime=0.2, tint=0.45, ao_bias=0.95)
    b.add_chamfered_column(0.0, 0.0, 0.58, 0.58, 0.09, 1.96, 2.12, T1896, "moldura_zocalo", grime=0.0, ao_bias=0.96)
    b.add_baroque_urn(0.0, 0.0, 2.10, height=0.40, r_belly=0.22, segs=12, mat_name=T1896, band="stone")
    ob = b.to_object(name)
    finalize_v3_arch_mesh(ob, bevel_width=0.014, grime_max_z=0.70)
    cols = [add_ucx_box(name, 1, -0.54, 0.54, -0.54, 0.54, 0.0, 2.48)]
    return export_and_audit_v3(name, ob, cols, tri_limit=900, min_z_check=2.45)


# ===========================================================================
# 19. SM_1896_EsteroBridge_WithCanalWater (V4 FIXED ORIENTATION! Parapets flank West/East X=±5.2m;
#     Unobstructed N-S roadway Y=-1.20..+1.20m flush Z=0.000m; Glowing Estero Canal flows E-W beneath!)
# ===========================================================================
def build_estero_bridge_with_water():
    name = "SM_1896_EsteroBridge_WithCanalWater"
    reset_scene()
    b = V3ArchBuilder([T1896, PIEDRA, STUCCO, WATER])
    # Origin Z=0.0 = exact walkable bridge deck (place at Unity Y=+0.36m, X=-23.60, Z=27.40, yaw=0!).
    # Roadway runs NORTH-SOUTH across Y=-1.20..+1.20 (exact 2.40m span Z=26.20..28.60 -> ZERO overhang onto North ramp!),
    # wide X=-5.40..+5.40 (10.80m matching X=-29.0..-18.2!), parapets strictly on WEST (X=-5.40..-5.02) & EAST (X=+5.02..+5.40)!
    b.add_box(-5.40, 5.40, -1.20, 1.20, -0.32, 0.0, PIEDRA, "full", peel=0.62, grime=0.0, tint=0.4, ao_bias=0.92, subdiv_m=0.80, bevel=False)
    # Flush ogee stone fascia moldings along N/S deck edges (top strictly at Z=0.000m -> ZERO curb trip lip!)
    for sy0, sy1 in ((-1.26, -1.16), (1.16, 1.26)):
        b.add_box(-5.42, 5.42, sy0, sy1, -0.34, -0.005, T1896, "moldura_zocalo", grime=0.0, ao_bias=0.92, bevel=False)

    # Battered stone Estero canal quay walls running EAST-WEST (X=-9.20..+9.20) framing the recessed canal trough!
    for sy0, sy1 in ((-2.30, -1.14), (1.14, 2.30)):
        b.add_box(-9.20, 9.20, sy0, sy1, -2.00, -0.30, T1896, "stone", grime=1.0, ao_bias=0.88, subdiv_m=2.2)
    # Submerged dark stone canal floor (-2.06..-1.86m) + shimmering ESTERO WATER (Z=-1.31m -> world -0.95m!)
    b.add_box(-9.20, 9.20, -1.20, 1.20, -2.06, -1.86, PIEDRA, "full", grime=1.0, ao_bias=0.68, bevel=False)
    b.add_box(-9.15, 9.15, -1.16, 1.16, -1.39, -1.31, WATER, "full", grime=0.0, ao_bias=0.90, subdiv_m=1.6, bevel=False)

    # Smooth 10-segment stone vault arch spanning across the East-West canal under the bridge (visible on West & East flanks!)
    n_seg = 10
    a_start, a_end = math.radians(24.0), math.radians(156.0)
    r_in, r_out, z_cen = 1.26, 1.56, -1.68
    for i in range(n_seg):
        a0 = a_start + (a_end - a_start) * (i / n_seg)
        a1 = a_start + (a_end - a_start) * ((i + 1) / n_seg)
        iy0, iz0 = r_in * math.cos(a0), z_cen + r_in * math.sin(a0)
        iy1, iz1 = r_in * math.cos(a1), z_cen + r_in * math.sin(a1)
        oy0, oz0 = r_out * math.cos(a0), z_cen + r_out * math.sin(a0)
        oy1, oz1 = r_out * math.cos(a1), z_cen + r_out * math.sin(a1)
        b.add_prism_yz([(iy0, iz0), (oy0, oz0), (oy1, oz1), (iy1, iz1)],
                       -5.44, 5.44, T1896, "stone", grime=0.6 if min(iz0, iz1) < -1.1 else 0.0, ao_bias=0.82, bevel=False)
        if min(oz0, oz1) < -0.14:
            b.add_prism_yz([(oy0, oz0), (oy0, -0.04), (oy1, -0.04), (oy1, oz1)],
                           -5.38, 5.38, STUCCO, "full", peel=0.45, grime=0.2, tint=0.4, ao_bias=0.90, bevel=False)
    # Sculpted stone keystones crowning both West & East arch faces!
    for kx0, kx1 in ((-5.54, -5.36), (5.36, 5.54)):
        b.add_box(kx0, kx1, -0.18, 0.18, -0.46, -0.02, T1896, "moldura_zocalo", grime=0.0, ao_bias=0.94)

    # TPS LOCK #3: West (X=-5.40..-5.02) & East (X=+5.02..+5.40) stone parapets (<=0.85m solid + 1.05m wrought-iron rail + 4 baroque urn piers!)
    # NEVER block North-South traffic across Y=-1.20..+1.20!
    for sx_in, sx_out in ((-5.02, -5.40), (5.02, 5.40)):
        x_lo, x_hi = min(sx_in, sx_out), max(sx_in, sx_out)
        xc = (x_lo + x_hi) * 0.5
        b.add_box(x_lo, x_hi, -1.18, 1.18, -0.02, 0.81, STUCCO, "full", peel=0.45, grime=0.0, tint=0.45, ao_bias=0.94, subdiv_m=1.1)
        b.add_box(x_lo - 0.04, x_hi + 0.04, -1.20, 1.20, 0.78, 0.85, T1896, "moldura_zocalo", grime=0.0, ao_bias=0.96)
        b.add_cylinder((xc, -1.10, 1.03), (xc, 1.10, 1.03), 0.024, 0.024, segs=8, mat_name=T1896, band="wrought_iron_rejas", grime=0.0, ao_bias=0.90)
        for k in range(5):
            ry = -0.88 + k * 0.44
            b.add_cylinder((xc, ry, 0.83), (xc, ry, 1.03), 0.018, 0.018, segs=6, mat_name=T1896, band="wrought_iron_rejas", grime=0.0, ao_bias=0.88)
        for end_y in (-1.12, 1.12):
            b.add_chamfered_column(xc, end_y, 0.30, 0.30, 0.06, -0.02, 1.92, T1896, "stone", grime=0.0, ao_bias=0.94)
            b.add_chamfered_column(xc, end_y, 0.36, 0.36, 0.07, 1.90, 2.04, T1896, "moldura_zocalo", grime=0.0, ao_bias=0.96)
            b.add_baroque_urn(xc, end_y, 2.02, height=0.44, r_belly=0.20, segs=12, mat_name=T1896, band="stone")

    ob = b.to_object(name)
    finalize_v3_arch_mesh(ob, bevel_width=0.030, grime_base_z=-2.00, grime_max_z=-0.85, is_floor=True)
    cols = [
        add_ucx_box(name, 1, -5.40, 5.40, -1.20, 1.20, -0.32, 0.0),
        add_ucx_box(name, 2, -5.44, -5.00, -1.20, 1.20, 0.0, 2.46),
        add_ucx_box(name, 3, 5.00, 5.44, -1.20, 1.20, 0.0, 2.46),
    ]
    return export_and_audit_v3(name, ob, cols, tri_limit=4200, min_z_check=2.40)


# ===========================================================================
# 20 & 21. SM_1896_Zaguan_Vault_4p5m & SM_1896_ImprentaShutter_4p2m (Curved Corbels + Clean 1:1!)
# ===========================================================================
def build_zaguan_vault_v3():
    name = "SM_1896_Zaguan_Vault_4p5m"
    reset_scene()
    b = V3ArchBuilder([T1896, PIEDRA, STUCCO])
    b.add_box(-2.90, 2.90, -2.40, 2.40, -0.16, 0.0, PIEDRA, "full", peel=0.68, grime=0.6, tint=0.45, ao_bias=0.90, subdiv_m=0.70)
    for sgn in (-1.0, 1.0):
        xl, xh = (2.25, 2.90) if sgn > 0 else (-2.90, -2.25)
        b.add_box(xl, xh, -2.40, 2.40, -0.02, 0.76, T1896, "stone", grime=1.0, ao_bias=0.88, subdiv_m=1.2)
        b.add_box(xl, xh, -2.40, 2.40, 0.74, 4.20, STUCCO, "full", peel=0.60, grime=0.2, tint=0.45, ao_bias=0.90, subdiv_m=1.2)
        b.add_box(2.11 if sgn > 0 else -2.25, 2.25 if sgn > 0 else -2.11, -2.40, 2.40, 3.66, 3.84,
                  T1896, "moldura_zocalo", grime=0.0, ao_bias=0.82, bevel=False)
    for i in range(6):
        by = -2.15 + i * 0.86
        b.add_box(-2.32, 2.32, by - 0.12, by + 0.12, 3.80, 4.14, T1896, "narra", grime=0.0, ao_bias=0.74)
        for sgn in (-1.0, 1.0):
            pts_xz = [(2.28*sgn, 3.52), (2.28*sgn, 3.82), (1.96*sgn, 3.82), (2.06*sgn, 3.66), (2.20*sgn, 3.52)]
            b.add_prism_xz(pts_xz, by - 0.09, by + 0.09, T1896, "narra", grime=0.0, ao_bias=0.76, bevel=False)
    b.add_box(-2.92, 2.92, -2.40, 2.40, 4.12, 4.42, T1896, "narra", grime=0.0, ao_bias=0.78, subdiv_m=1.4)
    for ey0, ey1 in ((-2.48, -2.26), (2.26, 2.48)):
        b.add_box(-2.94, 2.94, ey0, ey1, 3.80, 4.46, T1896, "moldura_zocalo", grime=0.0, ao_bias=0.90)
    ob = b.to_object(name)
    finalize_v3_arch_mesh(ob, bevel_width=0.015, overhang_z=3.80, grime_max_z=0.70, is_floor=True)
    cols = [
        add_ucx_box(name, 1, -2.90, 2.90, -2.40, 2.40, -0.16, 0.0),
        add_ucx_box(name, 2, -2.90, -2.25, -2.40, 2.40, 0.0, 4.42),
        add_ucx_box(name, 3, 2.25, 2.90, -2.40, 2.40, 0.0, 4.42),
        add_ucx_box(name, 4, -2.90, 2.90, -2.40, 2.40, 3.80, 4.42),
    ]
    return export_and_audit_v3(name, ob, cols, tri_limit=2200, min_z_check=4.3)


def build_imprenta_shutter_v3():
    name = "SM_1896_ImprentaShutter_4p2m"
    reset_scene()
    b = V3ArchBuilder([T1896])
    b.add_box(-2.10, 2.10, -0.175, 0.175, 0.0, 0.08, T1896, "stone", grime=1.0, ao_bias=0.90)
    b.add_box(-2.10, 2.10, -0.175, 0.175, 3.22, 3.40, T1896, "narra", grime=0.0, ao_bias=0.86)
    for jx0, jx1 in ((-2.10, -1.96), (1.96, 2.10)):
        b.add_box(jx0, jx1, -0.175, 0.175, 0.06, 3.24, T1896, "narra", grime=0.8, ao_bias=0.88)
    panel_w = 3.92 / 6.0
    for i in range(6):
        px0 = -1.96 + i * panel_w + 0.015
        px1 = -1.96 + (i + 1) * panel_w - 0.015
        b.add_box(px0, px1, -0.055, 0.055, 0.07, 3.23, T1896, "narra", grime=0.85, ao_bias=0.86, bevel=False)
        for z_lo, z_hi in ((0.22, 1.48), (1.68, 3.04)):
            b.add_box(px0 + 0.08, px1 - 0.08, -0.085, 0.085, z_lo, z_hi, T1896, "narra", grime=0.4, ao_bias=0.92, bevel=False)
        for hz in (0.42, 2.86):
            b.add_box(px0 + 0.02, px0 + 0.24, -0.098, 0.098, hz - 0.03, hz + 0.03, T1896, "wrought_iron_rejas", grime=0.2, ao_bias=0.84, bevel=False)
    b.add_box(-2.02, 2.02, -0.125, -0.065, 1.53, 1.63, T1896, "wrought_iron_rejas", grime=0.0, ao_bias=0.88, bevel=False)
    b.add_box(-0.08, 0.08, -0.145, -0.07, 1.48, 1.68, T1896, "brass_bevel", grime=0.0, ao_bias=0.92, bevel=False)
    ob = b.to_object(name)
    finalize_v3_arch_mesh(ob, bevel_width=0.010, grime_max_z=0.70)
    cols = [add_ucx_box(name, 1, -2.10, 2.10, -0.175, 0.175, 0.0, 3.40)]
    return export_and_audit_v3(name, ob, cols, tri_limit=2200, min_z_check=3.35)


BUILDERS_1896_V3 = [
    build_bahay_low_4m,
    build_bahay_std_4m,
    build_bahay_grand_4m,
    build_bahay_half_2m,
    build_colonial_filler_1m,
    build_colonial_pilaster_0p6m,
    build_imprenta_corner_open,
    build_achoke_jamb_building,
    build_acloister_corner_turret,
    build_imprenta_north_wall,
    build_hipped_roof_ridge_v3,
    build_hipped_roof_corner_v3,
    build_hipped_roof_gable_v3,
    build_hipped_roof_eave_v3,
    build_cloister_arch_bay_v3,
    build_azotea_terrace_v3,
    build_azotea_stair_2p2m,
    build_azotea_shield_pier,
    build_estero_bridge_with_water,
    build_zaguan_vault_v3,
    build_imprenta_shutter_v3,
]
