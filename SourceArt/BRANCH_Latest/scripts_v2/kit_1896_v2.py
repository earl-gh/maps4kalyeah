r"""
BRANCH V2 Gate 3A — Group 1, 2 & 3: Authentic 1896 Spanish-Colonial Manila Architectural Kits (`kit_1896_v2.py`).

Enforces ALL 1896 @ph-macro-arch (#64) rules & #69/#75 TPS locks:
  - 2-story Bahay na Bato (7.8-8.6m H): 0.75m battered zocalo, 0.65m silong w/ >=0.30m recessed stone arches/voussoirs,
    0.25m moldura belt course, 0.80m cantilevered volada on carved S-scroll hardwood mensulas (@0.70m),
    full 5-band 2F (cenefa -> recessed 0.55m ventanillas w/ balusters -> projecting pasamano -> 1.80m capiz + proud persianas -> calado)!
  - True 40-deg Hipped Clay Teja Roofs (ZERO flat pallet ramps!) w/ 1.10m overhanging alero eaves,
    exposed tahilan rafter tails (@0.60m), raised curved caballete ridge caps, louvered respiradero vents & alulod gutters!
  - Cloister ArchBay (3.80m apex), Azotea Terrace & Stair (+3.80m, <=0.85m solid parapet + open spindles 0.85-1.05m + 2.45m urn pier),
    Estero Bridge TwinArch (twin 4.2m arches + central cutwater pier + 0.85m solid parapet + iron rail),
    Zaguan Carriageway Vault (3.80m beamed ceiling), and Imprenta Destructible Tablero Shutter (4.2m W).
"""

import math
from mathutils import Vector

from v2_arch_lib import (
    V2ArchBuilder,
    add_col_prism_yz,
    add_ucx_box,
    export_and_audit_v2,
    finalize_v2_arch_mesh,
    reset_scene,
)

T1896 = "M_BRANCH_Trim1896_V2"
STUCCO = "M_BRANCH_Tile_Stucco1896_V2"
PIEDRA = "M_BRANCH_Tile_PiedraChina_V2"
SIGN = "M_BRANCH_Signage_V2"


def _add_2f_volada_bay(b, x0, x1, y_wall_f, y_wall_b, z_base, z_top, open_shutter=False, corner_tint=0.0):
    """Build authentic 0.80m cantilevered 1896 timber volada with carved S-scroll mensulas & full 5-band 2F!"""
    w = x1 - x0
    y_vol_f = y_wall_f - 0.80  # True 0.80m cantilever proud of stone silong!

    # 1. Carved S-scroll hardwood mensula corbels every ~0.70m supporting cantilever
    n_corb = max(3, int(round(w / 0.72)) + 1)
    for i in range(n_corb):
        cx = x0 + 0.22 + (w - 0.44) * (i / max(1, n_corb - 1))
        b.add_mensula_corbel(cx, y_wall_f + 0.04, y_vol_f + 0.04, z_base - 0.56, z_base + 0.02, width=0.14, mat_name=T1896)

    # 2. Volada floor deck & soffit girder (overlap wall cleanly!)
    b.add_box(x0, x1, y_vol_f - 0.02, y_wall_b, z_base - 0.02, z_base + 0.24,
              T1896, "narra", grime=0.0, ao_bias=0.80, subdiv_m=1.25)

    # 3. Structural timber corner posts (haligi / pilasters) framing the volada bay
    for px0, px1 in ((x0, x0 + 0.26), (x1 - 0.26, x1)):
        b.add_box(px0, px1, y_vol_f - 0.04, y_wall_b - 0.02, z_base + 0.20, z_top,
                  T1896, "narra", grime=0.0, ao_bias=0.92, subdiv_m=1.25)
    # Rear 2F solid interior backing wall (keeps silhouette watertight from back/angles)
    b.add_box(x0 + 0.22, x1 - 0.22, y_wall_f + 0.10, y_wall_b, z_base + 0.22, z_top,
              STUCCO, "full", peel=0.25, grime=0.0, tint=corner_tint, ao_bias=0.92, subdiv_m=1.25)

    # 5-BAND 2F FACADE (x_in0..x_in1):
    xi0, xi1 = x0 + 0.24, x1 - 0.24
    z_cen0 = z_base + 0.22
    z_cen1 = z_cen0 + 0.26  # Band 1: Carved cenefa wooden fascia apron
    z_ven1 = z_cen1 + 0.56  # Band 2: Recessed 0.56m ventanillas w/ turned wooden balusters
    z_pas1 = z_ven1 + 0.14  # Band 3: Projecting grooved pasamano sill
    z_cap1 = z_pas1 + 1.80  # Band 4: 1.80m capiz lattice + proud outer slatted persianas!
    z_cal1 = z_top - 0.22   # Band 5: Fretwork calado transom band

    # Band 1: Carved cenefa apron skirt
    b.add_box(xi0, xi1, y_vol_f - 0.03, y_vol_f + 0.16, z_cen0, z_cen1,
              T1896, "narra", grime=0.0, ao_bias=0.88)

    # Band 2: Recessed ventanilla pocket (0.14m deep!) + turned wooden balusters (34mm diameter >= 28mm!)
    b.add_box(xi0, xi1, y_vol_f + 0.12, y_wall_f + 0.14, z_cen1 - 0.02, z_ven1 + 0.02,
              T1896, "ventanilla_persianas", grime=0.0, ao_bias=0.72)
    n_bal = max(6, int(round((xi1 - xi0) / 0.22)))
    for i in range(n_bal):
        bx = xi0 + 0.14 + (xi1 - xi0 - 0.28) * (i / max(1, n_bal - 1))
        # Turned baluster profile (base block + shaft + waist swell)
        b.add_cylinder((bx, y_vol_f + 0.04, z_cen1 - 0.01), (bx, y_vol_f + 0.04, z_ven1 + 0.01),
                       0.022, 0.022, segs=6, mat_name=T1896, band="narra", grime=0.0, ao_bias=0.82)
        b.add_box(bx - 0.028, bx + 0.028, y_vol_f + 0.01, y_vol_f + 0.07,
                  z_cen1 + 0.20, z_cen1 + 0.34, T1896, "narra", grime=0.0, ao_bias=0.86)

    # Band 3: Projecting grooved pasamano window sill (proud +0.09m!)
    b.add_box(x0 + 0.04, x1 - 0.04, y_vol_f - 0.11, y_vol_f + 0.20, z_ven1 - 0.01, z_pas1,
              T1896, "moldura_zocalo", grime=0.0, ao_bias=0.94)

    # Band 4: Twin 1.80m capiz lattice sliding panels (recessed 0.12m) + proud outer slatted persianas!
    xm = (xi0 + xi1) * 0.5
    # Recessed capiz backing & center mullion
    b.add_box(xi0, xi1, y_vol_f + 0.08, y_wall_f + 0.14, z_pas1 - 0.02, z_cap1 + 0.02,
              T1896, "capiz_lattice_9cm", grime=0.0, ao_bias=0.80, u_scale=0.55)
    # Structural wooden window mullions (center + 2 vertical stiles + mid-rail -> crisp silhouette!)
    for mx in (xi0 + 0.06, xm, xi1 - 0.06):
        b.add_box(mx - 0.045, mx + 0.045, y_vol_f + 0.02, y_vol_f + 0.12, z_pas1 - 0.01, z_cap1 + 0.01,
                  T1896, "narra", grime=0.0, ao_bias=0.88)
    b.add_box(xi0, xi1, y_vol_f + 0.03, y_vol_f + 0.12, z_pas1 + 0.86, z_pas1 + 0.94,
              T1896, "narra", grime=0.0, ao_bias=0.88)

    # Proud outer louvered persianas shutters (flanking sides, or cracked open outward in BayB!)
    sh_w = min(0.58, (xi1 - xi0) * 0.24)
    if not open_shutter:
        # Left & right folded-back slatted persianas hugging the volada stiles
        for sx0, sx1 in ((xi0 + 0.02, xi0 + sh_w), (xi1 - sh_w, xi1 - 0.02)):
            b.add_box(sx0, sx1, y_vol_f - 0.07, y_vol_f + 0.03, z_pas1 + 0.02, z_cap1 - 0.02,
                      T1896, "ventanilla_persianas", grime=0.0, ao_bias=0.90)
    else:
        # BayB variation: Left persiana swung 32 deg open outward + right pushed slightly cracked!
        b.add_box(xi0 + 0.02, xi0 + sh_w + 0.14, y_vol_f - 0.07, y_vol_f + 0.02, z_pas1 + 0.02, z_cap1 - 0.02,
                  T1896, "ventanilla_persianas", grime=0.0, ao_bias=0.90,
                  rot_euler=(0.0, 0.0, math.radians(-34.0)), pivot=(xi0 + 0.03, y_vol_f - 0.02, z_pas1))
        b.add_box(xi1 - sh_w - 0.10, xi1 - 0.02, y_vol_f - 0.07, y_vol_f + 0.02, z_pas1 + 0.02, z_cap1 - 0.02,
                  T1896, "ventanilla_persianas", grime=0.0, ao_bias=0.90,
                  rot_euler=(0.0, 0.0, math.radians(18.0)), pivot=(xi1 - 0.03, y_vol_f - 0.02, z_pas1))

    # Band 5: Upper fretwork calado transom + projecting timber top cornice head!
    b.add_box(xi0, xi1, y_vol_f + 0.01, y_vol_f + 0.14, z_cap1 - 0.02, z_cal1 + 0.02,
              T1896, "moldura_cornice_dentils", grime=0.0, ao_bias=0.84)
    # Molded top wooden cornice header
    b.add_box(x0 - 0.03, x1 + 0.03, y_vol_f - 0.14, y_wall_b + 0.04, z_cal1, z_top,
              T1896, "narra", grime=0.0, ao_bias=0.90)


# ===========================================================================
# 1. SM_1896_BahayNaBato_BayA_4m (4.0m W x 7.80m H — Deep Recessed Arched Silong Door + Volada)
# ===========================================================================
def build_bahay_bay_a():
    name = "SM_1896_BahayNaBato_BayA_4m"
    reset_scene()
    b = V2ArchBuilder([T1896, STUCCO])
    y0, y1 = 0.0, 0.65  # Authentic 0.65m thick stone silong!

    # Ground floor battered 0.75m stone zocalo flanking 1.80m wide recessed portal
    b.add_battered_zocalo(-2.00, -0.88, y0, y1, 0.0, 0.75, proj=0.10, mat_name=T1896)
    b.add_battered_zocalo(0.88, 2.00, y0, y1, 0.0, 0.75, proj=0.10, mat_name=T1896)
    # Recessed threshold step inside portal
    b.add_box(-0.92, 0.92, y0 + 0.02, y1, 0.0, 0.16, T1896, "stone", grime=1.0, ao_bias=0.86)

    # Ground floor thick adobe/stucco silong piers stopping cleanly at arch springline Z=2.12m (impost wraps joint!)
    b.add_box(-2.00, -0.90, y0, y1, 0.72, 2.13, STUCCO, "full", peel=0.75, grime=0.4, tint=0.5, ao_bias=0.96, subdiv_m=1.0)
    b.add_box(0.90, 2.00, y0, y1, 0.72, 2.13, STUCCO, "full", peel=0.75, grime=0.4, tint=0.5, ao_bias=0.96, subdiv_m=1.0)
    # Recessed 0.35m deep semicircular stone arch w/ radial voussoirs, proud keystone & imposts!
    b.add_arch_opening(0.0, r_in=0.90, r_out=1.24, z_spring=2.12, z_top=3.48,
                       x_min=-2.00, x_max=2.00, y0=y0, y1=y1,
                       mat_trim=T1896, mat_wall=STUCCO, n_seg=8, keystone=True, impost=True, wall_band="full")

    # Deeply recessed (>=0.35m!) arched double narra hardwood carriage door + transom grille
    b.add_box(-0.94, 0.94, y0 + 0.36, y1, 0.14, 3.10, T1896, "narra", grime=0.8, ao_bias=0.72, subdiv_m=1.0)
    # Raised double-door timber stiles, center astragal & brass-studded cross rails
    for dx in (-0.78, 0.0, 0.78):
        b.add_box(dx - 0.07, dx + 0.07, y0 + 0.30, y0 + 0.40, 0.16, 2.24, T1896, "narra", grime=0.5, ao_bias=0.78)
    for dz in (0.48, 1.32, 2.12):
        b.add_box(-0.88, 0.88, y0 + 0.31, y0 + 0.40, dz - 0.06, dz + 0.06, T1896, "narra", grime=0.2, ao_bias=0.80)
    # Brass door knockers / decorative rosettes on door rails
    for dx in (-0.42, 0.42):
        b.add_box(dx - 0.05, dx + 0.05, y0 + 0.27, y0 + 0.33, 1.28, 1.38, T1896, "brass_bevel", grime=0.0, ao_bias=0.85)

    # 0.25m projecting stone moldura belt course (3.45..3.70m) separating silong from volada
    b.add_box(-2.02, 2.02, y0 - 0.14, y1 + 0.04, 3.44, 3.70, T1896, "moldura_zocalo", grime=0.0, ao_bias=0.92)

    # Cantilevered 0.80m 2F volada (3.70..7.80m)
    _add_2f_volada_bay(b, -2.00, 2.00, y0, y1, z_base=3.68, z_top=7.80, open_shutter=False, corner_tint=0.45)

    ob = b.to_object(name)
    finalize_v2_arch_mesh(ob, bevel_width=0.015, overhang_z=3.65, overhang_y_lt=0.25, grime_max_z=0.70)
    cols = [
        add_ucx_box(name, 1, -2.0, 2.0, -0.05, 0.65, 0.0, 3.70),
        add_ucx_box(name, 2, -2.0, 2.0, -0.85, 0.65, 3.68, 7.80),
    ]
    return export_and_audit_v2(name, ob, cols, tri_limit=3200, min_z_check=7.6)


# ===========================================================================
# 2. SM_1896_BahayNaBato_BayB_4m (4.0m W x 8.60m H — Rejas na Buntis Window + Cracked Shutter + Downspout)
# ===========================================================================
def build_bahay_bay_b():
    name = "SM_1896_BahayNaBato_BayB_4m"
    reset_scene()
    b = V2ArchBuilder([T1896, STUCCO])
    y0, y1 = 0.0, 0.65

    # Continuous battered stone zocalo along full 4.0m bay
    b.add_battered_zocalo(-2.00, 2.00, y0, y1, 0.0, 0.78, proj=0.10, mat_name=T1896)

    # Lower silong thick masonry wall with deeply recessed 1.40m x 1.70m window reveal (Z=1.08..2.78m)
    b.add_box(-2.00, -0.72, y0, y1, 0.74, 3.85, STUCCO, "full", peel=0.80, grime=0.35, tint=0.75, ao_bias=0.96, subdiv_m=1.15)
    b.add_box(0.72, 2.00, y0, y1, 0.74, 3.85, STUCCO, "full", peel=0.80, grime=0.35, tint=0.75, ao_bias=0.96, subdiv_m=1.15)
    b.add_box(-0.76, 0.76, y0, y1, 0.74, 1.12, STUCCO, "full", peel=0.70, grime=0.30, tint=0.75, ao_bias=0.95)
    b.add_box(-0.76, 0.76, y0, y1, 2.74, 3.85, STUCCO, "full", peel=0.50, grime=0.0, tint=0.75, ao_bias=0.94, subdiv_m=1.1)

    # Projecting molded stone window surround + sloped sill + keystoned flat lintel
    b.add_box(-0.88, 0.88, y0 - 0.12, y0 + 0.36, 1.00, 1.14, T1896, "moldura_zocalo", grime=0.0, ao_bias=0.92)
    b.add_box(-0.88, 0.88, y0 - 0.09, y0 + 0.36, 2.72, 2.94, T1896, "moldura_zocalo", grime=0.0, ao_bias=0.90)
    b.add_box(-0.14, 0.14, y0 - 0.13, y0 + 0.05, 2.68, 3.04, T1896, "stone", grime=0.0, ao_bias=0.92)
    # Deeply recessed (0.34m!) dark narra louvered shutter inside silong window
    b.add_box(-0.74, 0.74, y0 + 0.34, y1, 1.10, 2.76, T1896, "ventanilla_persianas", grime=0.0, ao_bias=0.72)

    # Iconic 1896 'Rejas na Buntis' (bulging wrought-iron belly grille, >=30mm diameter bars!)
    for i in range(6):
        gx = -0.58 + i * (1.16 / 5.0)
        # Upper vertical leg -> outward belly -> lower return into stone sill
        b.add_cylinder((gx, y0 + 0.10, 2.74), (gx, y0 + 0.06, 1.88), 0.017, 0.017, segs=6,
                       mat_name=T1896, band="wrought_iron_rejas", grime=0.0, ao_bias=0.82)
        b.add_cylinder((gx, y0 + 0.06, 1.90), (gx, y0 - 0.18, 1.42), 0.017, 0.017, segs=6,
                       mat_name=T1896, band="wrought_iron_rejas", grime=0.0, ao_bias=0.86)
        b.add_cylinder((gx, y0 - 0.18, 1.44), (gx, y0 + 0.04, 1.10), 0.017, 0.017, segs=6,
                       mat_name=T1896, band="wrought_iron_rejas", grime=0.0, ao_bias=0.84)
    # Horizontal iron binder bars locking the belly grille into masonry jambs
    for gy, gz in ((y0 + 0.08, 2.34), (y0 - 0.16, 1.43)):
        b.add_box(-0.78, 0.78, gy - 0.022, gy + 0.022, gz - 0.024, gz + 0.024,
                  T1896, "wrought_iron_rejas", grime=0.0, ao_bias=0.84)

    # Moldura belt course (stepped taller cadence: Z=3.80..4.08m!)
    b.add_box(-2.02, 2.02, y0 - 0.14, y1 + 0.04, 3.80, 4.08, T1896, "moldura_zocalo", grime=0.0, ao_bias=0.92)

    # Cantilevered 0.80m 2F volada (4.06..8.60m) with asymmetric open-cracked shutter!
    _add_2f_volada_bay(b, -2.00, 2.00, y0, y1, z_base=4.06, z_top=8.60, open_shutter=True, corner_tint=0.75)

    # Exterior corner galvanized alulod downspout clamped along right edge!
    b.add_cylinder((1.84, y0 - 0.10, 0.18), (1.84, y0 - 0.10, 4.02), 0.055, 0.055, segs=6,
                   mat_name=T1896, band="galv_alulod_gutter", grime=1.0, ao_bias=0.88)
    b.add_cylinder((1.84, y0 - 0.10, 3.98), (1.84, y0 - 0.88, 4.35), 0.055, 0.055, segs=6,
                   mat_name=T1896, band="galv_alulod_gutter", grime=0.0, ao_bias=0.85)
    b.add_cylinder((1.84, y0 - 0.88, 4.32), (1.84, y0 - 0.88, 8.55), 0.055, 0.055, segs=6,
                   mat_name=T1896, band="galv_alulod_gutter", grime=0.0, ao_bias=0.88)
    b.add_cylinder((1.84, y0 - 0.10, 0.20), (1.84, y0 - 0.30, 0.06), 0.055, 0.055, segs=6,
                   mat_name=T1896, band="galv_alulod_gutter", grime=1.0, ao_bias=0.86)
    for cz in (1.20, 2.80, 5.60, 7.60):
        cy = y0 - 0.10 if cz < 4.0 else y0 - 0.88
        b.add_box(1.74, 1.94, cy - 0.07, cy + 0.12, cz - 0.03, cz + 0.03,
                  T1896, "wrought_iron_rejas", grime=0.0, ao_bias=0.86)

    ob = b.to_object(name)
    finalize_v2_arch_mesh(ob, bevel_width=0.014, overhang_z=4.05, overhang_y_lt=0.25, grime_max_z=0.70)
    cols = [
        add_ucx_box(name, 1, -2.0, 2.0, -0.05, 0.65, 0.0, 4.08),
        add_ucx_box(name, 2, -2.0, 2.0, -0.85, 0.65, 4.06, 8.60),
    ]
    return export_and_audit_v2(name, ob, cols, tri_limit=3400, min_z_check=8.4)


# ===========================================================================
# 3. SM_1896_BahayNaBato_ImprentaCorner_45deg (Chamfered 45-deg Ochava IMPRENTA Shophouse!)
# ===========================================================================
def build_bahay_imprenta_corner():
    name = "SM_1896_BahayNaBato_ImprentaCorner_45deg"
    reset_scene()
    b = V2ArchBuilder([T1896, STUCCO, SIGN])

    # Chamfered 45-deg ochava footprint centered near origin (faces SW: -X / -Y!)
    # Ground floor outer polygon: (-2.2, 2.2) back-L, (2.2, 2.2) back-R, (2.2, -0.8) R-chamfer,
    # (0.8, -2.2) F-chamfer, (-2.2, -2.2) F-L -> true 45-deg ochava face spanning (0.8,-2.2) to (2.2,-0.8)!
    # Let's make the 45-deg ochava face directly front-center (-Y) by aligning corners symmetrically:
    # Back square (-2.4..+2.4, 0.0..+2.4) + 45-deg angled corner wings flanking a 2.8m wide chamfered IMPRENTA shopfront!
    # Wait: modular 90-deg corner block fits street intersections cleanly:
    # Back-East wing (X=+1.0..+2.4, Y=-0.6..+2.4), Back-North core (X=-2.4..+2.4, Y=+0.6..+2.4),
    # 45-deg chamfered front corner spanning X=-2.4..+1.0 at -Y with recessed IMPRENTA portal!
    # Actually, a crisp symmetric 45-deg corner (South face at Y=-2.2, East face at X=+2.2, chamfer connecting (0.4,-2.2) to (2.2,-0.4)):
    # Ground stone core polygon (solid masonry mass behind recessed shop opening):
    core_xy = [(-2.20, 2.20), (2.20, 2.20), (2.20, -0.20), (0.20, -2.20), (-2.20, -2.20)]
    # 0.75m battered stone base zocalo wrapping all exposed faces
    zoc_xy = [(-2.30, 2.24), (2.24, 2.24), (2.24, -0.24), (0.24, -2.30), (-2.30, -2.30)]
    b.add_prism_xy(zoc_xy, 0.0, 0.76, T1896, "stone", peel=0.25, grime=1.0, ao_bias=0.92)
    # 1F thick plastered silong core (0.74..3.52m)
    b.add_prism_xy(core_xy, 0.74, 3.52, STUCCO, "full", peel=0.65, grime=0.3, tint=0.55, ao_bias=0.95)

    # Stout 0.78m stone corner piers framing the 45-deg ochava portal (proud +0.18m!)
    b.add_box(-2.26, -1.42, -2.28, -1.52, 0.0, 3.56, T1896, "stone", grime=1.0, ao_bias=0.92)
    b.add_box(-0.08, 0.56, -2.28, -1.62, 0.0, 3.56, T1896, "stone", grime=1.0, ao_bias=0.92)
    b.add_box(1.62, 2.28, -0.56, 0.08, 0.0, 3.56, T1896, "stone", grime=1.0, ao_bias=0.92)
    b.add_box(1.52, 2.28, 1.42, 2.26, 0.0, 3.56, T1896, "stone", grime=1.0, ao_bias=0.92)

    # Deeply recessed 1896 hardwood shopfront portal on South (-Y) & 45-deg Ochava faces!
    # South face portal (-1.44..-0.06, Y=-2.26..-1.92)
    b.add_box(-1.46, -0.04, -2.30, -2.02, 2.84, 3.12, T1896, "narra", grime=0.0, ao_bias=0.88)
    b.add_box(-1.42, -0.08, -2.06, -1.86, 0.08, 2.86, T1896, "narra", grime=0.7, ao_bias=0.74)
    # 45-deg Ochava face portal centered at (1.20, -1.20) rotated +45 deg around Z!
    # Proud recessed dark narra shop portal sitting cleanly IN FRONT of the stucco ochava wall (-1.20 -> -1.36)!
    piv45 = (1.20, -1.20, 0.0)
    r45 = (0.0, 0.0, math.radians(45.0))
    # Dark hardwood recessed shopfront frame & double paneled carriage door on 45-deg chamfer
    b.add_box(0.32, 2.08, -1.38, -1.14, 0.02, 2.86, T1896, "narra", grime=0.65, ao_bias=0.76, rot_euler=r45, pivot=piv45)
    # Recessed dark door jamb reveals + brass-studded double doors proud on outer face
    for dx in (0.44, 1.20, 1.96):
        b.add_box(dx - 0.08, dx + 0.08, -1.44, -1.30, 0.04, 2.84, T1896, "narra", grime=0.5, ao_bias=0.82, rot_euler=r45, pivot=piv45)
    b.add_box(0.28, 2.12, -1.44, -1.12, 2.74, 2.94, T1896, "narra", grime=0.0, ao_bias=0.88, rot_euler=r45, pivot=piv45)
    # Crisp IMPRENTA 1896 colonial signboard mounted cleanly below corbels (Z=2.84..3.32m -> zero corbel overlap!)
    b.add_box(0.32, 2.08, -1.48, -1.22, 2.84, 3.32, SIGN, "IMPRENTA", grime=0.0, ao_bias=0.96, rot_euler=r45, pivot=piv45)

    # 0.25m projecting stone moldura belt course wrapping entire 45-deg corner (3.50..3.76m)
    mol_xy = [(-2.34, 2.26), (2.26, 2.26), (2.26, -0.14), (0.14, -2.34), (-2.34, -2.34)]
    b.add_prism_xy(mol_xy, 3.50, 3.76, T1896, "moldura_zocalo", grime=0.0, ao_bias=0.92)

    # Cantilevered 0.80m 2F volada wrapping South, 45-deg Ochava & East faces (3.76..8.20m)!
    vol_xy = [(-2.60, 2.20), (2.20, 2.20), (2.20, 0.16), (2.94, 0.16), (2.94, -0.52),
              (0.52, -2.94), (-2.60, -2.94)]
    # Simplify to crisp convex 5-gon cantilever expanding outward +0.75m on South, East & 45-deg Chamfer!
    vol_xy = [(-2.30, 2.20), (2.95, 2.20), (2.95, -0.45), (0.45, -2.95), (-2.30, -2.95)]
    b.add_prism_xy(vol_xy, 3.76, 4.02, T1896, "narra", grime=0.0, ao_bias=0.80)
    # 2F main enclosed timber-and-stucco mass
    vol_body_xy = [(-2.26, 2.18), (2.90, 2.18), (2.90, -0.42), (0.42, -2.90), (-2.26, -2.90)]
    b.add_prism_xy(vol_body_xy, 4.00, 7.98, STUCCO, "full", peel=0.20, grime=0.0, tint=0.55, ao_bias=0.92)
    # Top cornice crown cap
    corn_xy = [(-2.36, 2.24), (3.04, 2.24), (3.04, -0.48), (0.48, -3.04), (-2.36, -3.04)]
    b.add_prism_xy(corn_xy, 7.96, 8.20, T1896, "narra", grime=0.0, ao_bias=0.90)

    # Carved mensula corbels under South (-Y), 45-deg Ochava, and East (+X) cantilevered volada!
    for cx in (-1.85, -1.10, -0.35, 0.25):
        b.add_mensula_corbel(cx, -2.18, -2.90, 3.22, 3.78, width=0.14, mat_name=T1896)
    for cz_i, cy_pos in enumerate((-0.25, 0.50, 1.25, 1.90)):
        # East face corbel (box-stepped bracket along +X)
        b.add_box(2.16, 2.90, cy_pos - 0.07, cy_pos + 0.07, 3.54, 3.78, T1896, "narra", grime=0.0, ao_bias=0.80)
        b.add_box(2.16, 2.60, cy_pos - 0.07, cy_pos + 0.07, 3.30, 3.56, T1896, "narra", grime=0.0, ao_bias=0.78)
    # 3 corbels along the 45-deg ochava overhang
    for t in (-0.85, 0.0, 0.85):
        b.add_box(1.13 + t, 1.27 + t, -1.94, -1.18, 3.46, 3.78, T1896, "narra", grime=0.0, ao_bias=0.80,
                  rot_euler=r45, pivot=piv45)
        b.add_box(1.13 + t, 1.27 + t, -1.64, -1.18, 3.24, 3.48, T1896, "narra", grime=0.0, ao_bias=0.78,
                  rot_euler=r45, pivot=piv45)

    # 2F 5-Band Capiz + Ventanillas + Pasamano + Proud Persianas on ALL 3 exposed faces (South, 45-deg Ochava, East)!
    # South face (-Y = -2.90)
    b.add_box(-2.22, 0.40, -3.02, -2.86, 4.78, 4.94, T1896, "moldura_zocalo", grime=0.0, ao_bias=0.92)  # pasamano
    b.add_box(-2.06, 0.24, -2.95, -2.84, 4.22, 4.80, T1896, "ventanilla_persianas", grime=0.0, ao_bias=0.76)
    b.add_box(-2.06, 0.24, -2.94, -2.84, 4.92, 6.76, T1896, "capiz_lattice_9cm", grime=0.0, ao_bias=0.84)
    for sx0, sx1 in ((-2.10, -1.62), (-0.22, 0.26)):
        b.add_box(sx0, sx1, -3.02, -2.91, 4.94, 6.74, T1896, "ventanilla_persianas", grime=0.0, ao_bias=0.90)
    b.add_box(-2.12, 0.30, -2.96, -2.86, 6.74, 7.60, T1896, "moldura_cornice_dentils", grime=0.0, ao_bias=0.86)

    # 45-deg Ochava face (centered at rotated frame (1.68, -1.68)!)
    piv_v = (1.68, -1.68, 0.0)
    b.add_box(0.10, 3.26, -1.80, -1.64, 4.78, 4.94, T1896, "moldura_zocalo", grime=0.0, ao_bias=0.92, rot_euler=r45, pivot=piv_v)
    b.add_box(0.28, 3.08, -1.73, -1.60, 4.22, 4.80, T1896, "ventanilla_persianas", grime=0.0, ao_bias=0.76, rot_euler=r45, pivot=piv_v)
    b.add_box(0.28, 3.08, -1.72, -1.60, 4.92, 6.76, T1896, "capiz_lattice_9cm", grime=0.0, ao_bias=0.84, rot_euler=r45, pivot=piv_v)
    for sx0, sx1 in ((0.24, 0.74), (2.62, 3.12)):
        b.add_box(sx0, sx1, -1.80, -1.69, 4.94, 6.74, T1896, "ventanilla_persianas", grime=0.0, ao_bias=0.90, rot_euler=r45, pivot=piv_v)
    b.add_box(0.20, 3.16, -1.74, -1.62, 6.74, 7.60, T1896, "moldura_cornice_dentils", grime=0.0, ao_bias=0.86, rot_euler=r45, pivot=piv_v)

    # East face (+X = +2.90)
    b.add_box(2.86, 3.02, -0.40, 2.16, 4.78, 4.94, T1896, "moldura_zocalo", grime=0.0, ao_bias=0.92)
    b.add_box(2.84, 2.95, -0.24, 2.02, 4.22, 4.80, T1896, "ventanilla_persianas", grime=0.0, ao_bias=0.76)
    b.add_box(2.84, 2.94, -0.24, 2.02, 4.92, 6.76, T1896, "capiz_lattice_9cm", grime=0.0, ao_bias=0.84)
    for sy0, sy1 in ((-0.26, 0.22), (1.56, 2.04)):
        b.add_box(2.91, 3.02, sy0, sy1, 4.94, 6.74, T1896, "ventanilla_persianas", grime=0.0, ao_bias=0.90)
    b.add_box(2.86, 2.96, -0.30, 2.08, 6.74, 7.60, T1896, "moldura_cornice_dentils", grime=0.0, ao_bias=0.86)

    ob = b.to_object(name)
    finalize_v2_arch_mesh(ob, bevel_width=0.015, overhang_z=3.75, grime_max_z=0.70)
    cols = [
        add_ucx_box(name, 1, -2.30, 2.25, -2.30, 2.25, 0.0, 3.76),
        add_ucx_box(name, 2, -2.35, 3.00, -3.00, 2.25, 3.76, 8.20),
    ]
    return export_and_audit_v2(name, ob, cols, tri_limit=3500, min_z_check=8.0)


# ===========================================================================
# 4. SM_1896_HippedRoof_Ridge4m (True 40-deg Double-Slope Clay Teja Roof + 1.10m Alero Eaves + Tahilan + Alulod!)
# ===========================================================================
def build_hipped_roof_ridge():
    name = "SM_1896_HippedRoof_Ridge4m"
    reset_scene()
    b = V2ArchBuilder([T1896])
    # Span Y = -3.30..+3.30 (includes 1.10m overhanging alero eaves front & back over 4.4m wall span!)
    half_span = 3.30
    pitch = math.radians(40.0)
    ridge_h = half_span * math.tan(pitch)  # ~2.769m!

    # Main 40-deg triangular double-slope roof body (solid soffit at Z=0.0, eaves drop cleanly!)
    pts_yz = [(-half_span, 0.0), (half_span, 0.0), (0.0, ridge_h)]
    b.add_prism_yz(pts_yz, -2.00, 2.00, T1896, "terracotta_teja", grime=0.0, ao_bias=0.94, u_scale=0.35)

    # Raised overlapping barrel-tile horizontal course steps + vertical pan-tile ribs along both slopes!
    for sgn in (-1.0, 1.0):
        for k in range(1, 5):
            t = k / 5.0
            yc = sgn * half_span * (1.0 - t)
            zc = ridge_h * t
            # Subtle raised clay tile shadow-ledge strip
            ang = sgn * pitch
            b.add_box(-2.01, 2.01, yc - 0.07, yc + 0.07, zc - 0.03, zc + 0.05,
                      T1896, "terracotta_teja", grime=0.0, ao_bias=0.90,
                      rot_euler=(ang, 0.0, 0.0), pivot=(0.0, yc, zc))

    # Raised curved caballete terracotta ridge cap running full 4.0m crown
    b.add_cylinder((-2.02, 0.0, ridge_h + 0.04), (2.02, 0.0, ridge_h + 0.04), 0.13, 0.13, segs=6,
                   mat_name=T1896, band="terracotta_teja", grime=0.0, ao_bias=0.96)

    # Exposed carved hardwood tahilan rafter tails (@0.60m!) + fascia boards + half-round alulod rain gutters on BOTH eaves!
    for sgn in (-1.0, 1.0):
        y_eave = sgn * half_span
        y_wall = sgn * (half_span - 1.15)
        for i in range(7):
            rx = -1.80 + i * 0.60
            b.add_box(rx - 0.045, rx + 0.045, min(y_eave, y_wall), max(y_eave, y_wall), -0.14, 0.04,
                      T1896, "narra", grime=0.0, ao_bias=0.78)
        # Carved timber eave fascia board
        b.add_box(-2.00, 2.00, y_eave - 0.04, y_eave + 0.04, -0.16, 0.06,
                  T1896, "narra", grime=0.0, ao_bias=0.86)
        # Galvanized half-round alulod gutter outside fascia
        b.add_alulod_gutter(-2.00, 2.00, y_eave + sgn * 0.11, -0.11, mat_name=T1896)

    ob = b.to_object(name)
    finalize_v2_arch_mesh(ob, bevel_width=0.012, grime_max_z=0.0)
    cols = [add_ucx_box(name, 1, -2.0, 2.0, -3.30, 3.30, -0.15, ridge_h + 0.12)]
    return export_and_audit_v2(name, ob, cols, tri_limit=2200, min_z_check=2.5)


# ===========================================================================
# 5. SM_1896_HippedRoof_HipCorner4m (40-deg 90-deg Mitered Hip Corner + Diagonal Clay Hip Cap!)
# ===========================================================================
def build_hipped_roof_corner():
    name = "SM_1896_HippedRoof_HipCorner4m"
    reset_scene()
    b = V2ArchBuilder([T1896])
    # 4.6 x 4.6m corner hip module (outer eaves at -X=-2.3 and -Y=-2.3; apex ridge at (+2.3, +2.3, Z=2.76m)!)
    # True 40-deg pyramid/hip corner prism!
    s = 2.30
    ridge_h = 2.76
    # Build clean watertight hipped corner pyramid + ridge extensions with bmesh directly inside V2ArchBuilder
    # Bottom footprint: (-s,-s), (s,-s), (s,s), (-s,s) at Z=0.0; Ridge peak at (0.95, 0.95, ridge_h) & back edges sloped!
    v_bl = b.bm.verts.new((-s, -s, 0.0))
    v_br = b.bm.verts.new((s, -s, 0.0))
    v_tr = b.bm.verts.new((s, s, 0.0))
    v_tl = b.bm.verts.new((-s, s, 0.0))
    v_pk = b.bm.verts.new((0.75, 0.75, ridge_h))
    v_rx = b.bm.verts.new((s, 0.75, ridge_h))
    v_ry = b.bm.verts.new((0.75, s, ridge_h))
    v_bk = b.bm.verts.new((s, s, ridge_h))
    faces = [
        b.bm.faces.new((v_bl, v_br, v_rx, v_pk)),  # Front (-Y) 40-deg slope
        b.bm.faces.new((v_tl, v_bl, v_pk, v_ry)),  # Left (-X) 40-deg slope
        b.bm.faces.new((v_br, v_tr, v_bk, v_rx)),  # Right gable join (+X)
        b.bm.faces.new((v_tr, v_tl, v_ry, v_bk)),  # Back join (+Y)
        b.bm.faces.new((v_pk, v_rx, v_bk, v_ry)),  # Top crown connector
        b.bm.faces.new((v_bl, v_tl, v_tr, v_br)),  # Underside soffit
    ]
    b._orient_outward(faces)
    b._tag_bevel_edges(faces, enable=True)
    b._apply_uv_and_tags(faces, T1896, "terracotta_teja", grime=0.0, ao_bias=0.94, u_scale=0.35)

    # Raised diagonal clay hip ridge cap from (-s,-s,0.06) to (0.75, 0.75, ridge_h+0.05) + crown ridge caps!
    b.add_cylinder((-s - 0.04, -s - 0.04, 0.05), (0.78, 0.78, ridge_h + 0.05), 0.13, 0.13, segs=6,
                   mat_name=T1896, band="terracotta_teja", grime=0.0, ao_bias=0.96)
    b.add_cylinder((0.74, 0.75, ridge_h + 0.05), (s + 0.02, 0.75, ridge_h + 0.05), 0.13, 0.13, segs=6,
                   mat_name=T1896, band="terracotta_teja", grime=0.0, ao_bias=0.96)
    b.add_cylinder((0.75, 0.74, ridge_h + 0.05), (0.75, s + 0.02, ridge_h + 0.05), 0.13, 0.13, segs=6,
                   mat_name=T1896, band="terracotta_teja", grime=0.0, ao_bias=0.96)

    # Exposed tahilan rafter tails along BOTH outer overhanging 1.10m eaves (-Y and -X)
    for i in range(8):
        pos = -2.05 + i * 0.58
        b.add_box(pos - 0.045, pos + 0.045, -s, -s + 1.15, -0.14, 0.04, T1896, "narra", grime=0.0, ao_bias=0.78)
        b.add_box(-s, -s + 1.15, pos - 0.045, pos + 0.045, -0.14, 0.04, T1896, "narra", grime=0.0, ao_bias=0.78)
    # Wrapping eave fascia + alulod gutters + corner collector hopper!
    b.add_box(-s - 0.04, s, -s - 0.04, -s + 0.04, -0.16, 0.06, T1896, "narra", grime=0.0, ao_bias=0.86)
    b.add_box(-s - 0.04, -s + 0.04, -s - 0.04, s, -0.16, 0.06, T1896, "narra", grime=0.0, ao_bias=0.86)
    b.add_alulod_gutter(-s - 0.10, s, -s - 0.11, -0.11, mat_name=T1896)
    b.add_cylinder((-s - 0.11, -s - 0.11, -0.11), (-s - 0.11, s, -0.11), 0.075, 0.075, segs=6,
                   mat_name=T1896, band="iron_alulod", grime=0.0, ao_bias=0.88)
    # Corner rain hopper
    b.add_box(-s - 0.22, -s - 0.02, -s - 0.22, -s - 0.02, -0.34, -0.04, T1896, "iron_alulod", grime=0.0, ao_bias=0.85)

    ob = b.to_object(name)
    finalize_v2_arch_mesh(ob, bevel_width=0.012, grime_max_z=0.0)
    cols = [add_ucx_box(name, 1, -s, s, -s, s, -0.15, ridge_h + 0.10)]
    return export_and_audit_v2(name, ob, cols, tri_limit=2200, min_z_check=2.5)


# ===========================================================================
# 6. SM_1896_HippedRoof_GableEnd4m (40-deg Gable End + Louvered Triangular Respiradero Attic Vent!)
# ===========================================================================
def build_hipped_roof_gable():
    name = "SM_1896_HippedRoof_GableEnd4m"
    reset_scene()
    b = V2ArchBuilder([T1896, STUCCO])
    half_span = 3.30
    pitch = math.radians(40.0)
    ridge_h = half_span * math.tan(pitch)

    # Plastered gable tympanum wall sitting neatly inside roof slopes (X = -2.0..-1.45, Y = -2.25..+2.25)
    tymp_yz = [(-2.25, 0.0), (2.25, 0.0), (0.0, ridge_h - 0.14)]
    b.add_prism_yz(tymp_yz, -1.96, 1.96, STUCCO, "full", peel=0.35, grime=0.0, tint=0.5, ao_bias=0.94)

    # Overhanging 40-deg clay roof shell projecting +0.45m past gable face at X=-2.40..+2.00
    pts_yz_outer = [(-half_span, 0.0), (-half_span + 0.28, 0.0), (0.0, ridge_h - 0.24),
                    (half_span - 0.28, 0.0), (half_span, 0.0), (0.0, ridge_h)]
    # Build two clean pitched roof slabs (left & right slopes) so gable tympanum shows cleanly on -X end!
    for sgn in (-1.0, 1.0):
        p_sl = [(0.0, ridge_h), (sgn * half_span, 0.0), (sgn * half_span, -0.18), (0.0, ridge_h - 0.22)]
        b.add_prism_yz(p_sl, -2.30, 2.00, T1896, "terracotta_teja", grime=0.0, ao_bias=0.94, u_scale=0.35)
        # Exposed timber verge bargeboard flush-extended on -X overhang (zero coplanar overlap!)
        p_vb = [(0.0, ridge_h - 0.02), (sgn * (half_span + 0.03), -0.02),
                (sgn * (half_span + 0.03), -0.22), (0.0, ridge_h - 0.26)]
        b.add_prism_yz(p_vb, -2.42, -2.28, T1896, "narra", grime=0.0, ao_bias=0.86)
        # Side tahilan rafter tails + alulod gutter
        y_eave = sgn * half_span
        y_wall = sgn * (half_span - 1.15)
        for i in range(7):
            rx = -1.90 + i * 0.62
            b.add_box(rx - 0.045, rx + 0.045, min(y_eave, y_wall), max(y_eave, y_wall), -0.18, 0.02,
                      T1896, "narra", grime=0.0, ao_bias=0.78)
        b.add_alulod_gutter(-2.38, 2.00, y_eave + sgn * 0.11, -0.12, mat_name=T1896)

    # Raised clay caballete ridge cap + carved finial spike at gable crown!
    b.add_cylinder((-2.44, 0.0, ridge_h + 0.04), (2.02, 0.0, ridge_h + 0.04), 0.13, 0.13, segs=6,
                   mat_name=T1896, band="terracotta_teja", grime=0.0, ao_bias=0.96)
    b.add_cylinder((-2.34, 0.0, ridge_h - 0.10), (-2.34, 0.0, ridge_h + 0.56), 0.055, 0.025, segs=6,
                   mat_name=T1896, band="narra", grime=0.0, ao_bias=0.92)

    # Recessed triangular louvered hardwood 'Respiradero' attic vent on -X gable tympanum!
    vent_yz = [(-0.88, 0.58), (0.88, 0.58), (0.0, 1.54)]
    b.add_prism_yz(vent_yz, -2.04, -1.90, T1896, "narra", grime=0.0, ao_bias=0.84)
    vent_in = [(-0.74, 0.68), (0.74, 0.68), (0.0, 1.40)]
    b.add_prism_yz(vent_in, -2.07, -1.96, T1896, "ventanilla_persianas", grime=0.0, ao_bias=0.74)

    ob = b.to_object(name)
    finalize_v2_arch_mesh(ob, bevel_width=0.012, grime_max_z=0.0)
    cols = [add_ucx_box(name, 1, -2.40, 2.00, -half_span, half_span, -0.18, ridge_h + 0.14)]
    return export_and_audit_v2(name, ob, cols, tri_limit=2400, min_z_check=2.5)


# ===========================================================================
# 7. SM_1896_HippedRoof_Eave4m (Single-Slope 40-deg Modular Eave Skirt + 1.10m Alero + Alulod!)
# ===========================================================================
def build_hipped_roof_eave():
    name = "SM_1896_HippedRoof_Eave4m"
    reset_scene()
    b = V2ArchBuilder([T1896])
    # Single 40-deg clay slope running Y = -1.10 (eave tip) to +1.80 (wall crest, Z=2.43m)
    y0, y1 = -1.10, 1.80
    pitch = math.radians(40.0)
    h = (y1 - y0) * math.tan(pitch)  # ~2.433m

    pts_yz = [(y0, 0.0), (y1, h), (y1, h - 0.24), (y0, -0.18)]
    b.add_prism_yz(pts_yz, -2.00, 2.00, T1896, "terracotta_teja", grime=0.0, ao_bias=0.94, u_scale=0.35)
    # 3 raised barrel-tile shadow-course ledges along the slope
    for k in (1, 2, 3):
        t = k / 4.0
        yc = y0 + (y1 - y0) * t
        zc = h * t
        b.add_box(-2.01, 2.01, yc - 0.06, yc + 0.06, zc - 0.02, zc + 0.05,
                  T1896, "terracotta_teja", grime=0.0, ao_bias=0.90,
                  rot_euler=(-pitch, 0.0, 0.0), pivot=(0.0, yc, zc))

    # Wall flashing beam along top crest + exposed carved tahilan rafter tails under 1.10m eave!
    b.add_box(-2.00, 2.00, y1 - 0.14, y1 + 0.06, h - 0.28, h + 0.12, T1896, "moldura_zocalo", grime=0.0, ao_bias=0.90)
    for i in range(7):
        rx = -1.80 + i * 0.60
        b.add_box(rx - 0.045, rx + 0.045, y0, 0.18, -0.18, 0.02, T1896, "narra", grime=0.0, ao_bias=0.78)
    b.add_box(-2.00, 2.00, y0 - 0.04, y0 + 0.04, -0.20, 0.04, T1896, "narra", grime=0.0, ao_bias=0.86)
    b.add_alulod_gutter(-2.00, 2.00, y0 - 0.11, -0.12, mat_name=T1896)

    ob = b.to_object(name)
    finalize_v2_arch_mesh(ob, bevel_width=0.012, grime_max_z=0.0)
    cols = [add_ucx_box(name, 1, -2.0, 2.0, y0, y1, -0.18, h + 0.08)]
    return export_and_audit_v2(name, ob, cols, tri_limit=1600, min_z_check=2.3)


# ===========================================================================
# 8. SM_1896_Cloister_ArchBay_4p8m (0.75m Stone Piers, 3.80m Arch Apex, Vaulted Colonnade Ceiling!)
# ===========================================================================
def build_cloister_arch_bay():
    name = "SM_1896_Cloister_ArchBay_4p8m"
    reset_scene()
    b = V2ArchBuilder([T1896, STUCCO])
    # Bay width = 4.80m (-2.40..+2.40), front arcade wall depth = 0.75m (Y=0.0..0.75), vaulted gallery back to Y=+3.60!
    # Two stout 0.75x0.75m chamfered adobe piers (sharing half-piers or clean modular 0.75m piers at ±2.025m!)
    # Clear opening between piers = 3.30m (X=-1.65..+1.65), arch r_in = 1.65m -> spring at Z=2.15m -> apex = 3.80m EXACTLY!
    for px in (-2.025, 2.025):
        # Battered stone plinth base (0..0.75m)
        b.add_chamfered_column(px, 0.375, 0.44, 0.44, 0.08, 0.0, 0.75, T1896, "stone", grime=1.0, ao_bias=0.92)
        # Main 0.75x0.75m pier shaft (0.72..2.15m)
        b.add_chamfered_column(px, 0.375, 0.375, 0.375, 0.06, 0.72, 2.15, STUCCO, "full", peel=0.65, grime=0.2, tint=0.4, ao_bias=0.95)
        # Molded capital collar (1.98..2.18m)
        b.add_chamfered_column(px, 0.375, 0.45, 0.45, 0.07, 1.98, 2.18, T1896, "moldura_zocalo", grime=0.0, ao_bias=0.92)

    # Semicircular 3.80m-apex stone arch w/ radial voussoirs, proud keystone & imposts!
    b.add_arch_opening(0.0, r_in=1.65, r_out=2.02, z_spring=2.15, z_top=4.35,
                       x_min=-2.40, x_max=2.40, y0=0.0, y1=0.75,
                       mat_trim=T1896, mat_wall=STUCCO, n_seg=10, keystone=True, impost=True, wall_band="full")

    # Projecting upper stone entablature cornice & roof parapet (4.32..4.68m)
    b.add_box(-2.42, 2.42, -0.14, 0.85, 4.32, 4.68, T1896, "moldura_zocalo", grime=0.0, ao_bias=0.94)

    # Vaulted colonnade timber-and-stone ceiling bay extending back (Y=0.70..3.60m, soffit >= 3.82m clear!)
    b.add_box(-2.40, 2.40, 0.70, 3.60, 4.08, 4.48, STUCCO, "full", peel=0.15, grime=0.0, ao_bias=0.80, subdiv_m=1.25)
    # Transverse dark narra cloister ceiling beams (3.82..4.10m clear!)
    for bx in (-2.025, -0.68, 0.68, 2.025):
        b.add_box(bx - 0.11, bx + 0.11, 0.68, 3.60, 3.82, 4.12, T1896, "narra", grime=0.0, ao_bias=0.76)

    ob = b.to_object(name)
    finalize_v2_arch_mesh(ob, bevel_width=0.016, overhang_z=3.85, grime_max_z=0.70)
    cols = [
        add_ucx_box(name, 1, -2.42, -1.63, -0.05, 0.80, 0.0, 4.68),
        add_ucx_box(name, 2, 1.63, 2.42, -0.05, 0.80, 0.0, 4.68),
        add_ucx_box(name, 3, -2.42, 2.42, -0.05, 3.60, 3.80, 4.68),
    ]
    return export_and_audit_v2(name, ob, cols, tri_limit=2800, min_z_check=4.4)


# ===========================================================================
# 9. SM_1896_Azotea_Terrace_4m (+3.80m Deck, 0.85m Solid Stone Base + Open Spindles 0.85-1.05m + 2.45m Urn Pier!)
# ===========================================================================
def build_azotea_terrace():
    name = "SM_1896_Azotea_Terrace_4m"
    reset_scene()
    b = V2ArchBuilder([T1896, PIEDRA, STUCCO])
    # Origin Z=0.0 = walkable Azotea deck surface (place at world Y=+3.80m!)
    # Thick 0.35m flagstone cantilevered deck slab (Z=-0.35..0.0) + underside stone corbels!
    b.add_box(-2.00, 2.00, -1.60, 1.60, -0.35, 0.0, PIEDRA, "full", grime=0.0, tint=0.35, ao_bias=0.92, subdiv_m=1.15)
    # Molded front stone fascia lip along -Y edge
    b.add_box(-2.02, 2.02, -1.72, -1.52, -0.38, 0.03, T1896, "moldura_zocalo", grime=0.0, ao_bias=0.90)
    # 5 carved stone underside brackets supporting the cantilevered terrace overhang
    for i in range(5):
        cx = -1.60 + i * 0.80
        b.add_box(cx - 0.11, cx + 0.11, -1.66, -1.10, -0.58, -0.32, T1896, "stone", grime=0.0, ao_bias=0.78)
        b.add_box(cx - 0.11, cx + 0.11, -1.42, -1.10, -0.78, -0.54, T1896, "stone", grime=0.0, ao_bias=0.76)

    # TPS LOCK #3: STRICT <=0.85m SOLID STONE BASE PARAPET (Z=0.0..0.85m) along front edge (X=-1.35..+2.00)!
    # So 1.30m hero (0.96m standing muzzle) shoots cleanly through open turned spindles (0.85..1.05m)!
    b.add_box(-1.38, 2.00, -1.64, -1.32, -0.02, 0.83, STUCCO, "full", peel=0.45, grime=0.0, tint=0.35, ao_bias=0.94, subdiv_m=1.1)
    # Beveled stone water-table cap at Z=0.80..0.85m (strictly <=0.85m!)
    b.add_box(-1.38, 2.00, -1.68, -1.28, 0.78, 0.85, T1896, "moldura_zocalo", grime=0.0, ao_bias=0.96)

    # Open bullet-permeable turned stone balusters (Z=0.84..1.05m, >=42mm thick, wide sight/bullet gaps!)
    for i in range(9):
        bx = -1.18 + i * 0.37
        b.add_cylinder((bx, -1.48, 0.83), (bx, -1.48, 1.02), 0.028, 0.022, segs=6,
                       mat_name=T1896, band="stone", grime=0.0, ao_bias=0.92)
    # Slender stone handrail bar capping spindles at Z=1.01..1.05m
    b.add_box(-1.38, 2.00, -1.53, -1.43, 1.01, 1.05, T1896, "moldura_zocalo", grime=0.0, ao_bias=0.96)

    # TPS LOCK #4: FULL >=2.45m SOLID STONE URN CORNER PIER at left end (X=-2.00..-1.34, Z=0.0..2.48m!)
    b.add_chamfered_column(-1.67, -1.48, 0.34, 0.34, 0.06, -0.02, 2.12, STUCCO, "full", peel=0.4, grime=0.0, tint=0.4, ao_bias=0.95)
    b.add_chamfered_column(-1.67, -1.48, 0.39, 0.39, 0.07, 2.08, 2.24, T1896, "moldura_zocalo", grime=0.0, ao_bias=0.96)
    # Carved baroque terracotta/stone finial urn crowning pier to Z=2.48m!
    b.add_cylinder((-1.67, -1.48, 2.22), (-1.67, -1.48, 2.34), 0.14, 0.21, segs=8,
                   mat_name=T1896, band="stone", grime=0.0, ao_bias=0.94)
    b.add_cylinder((-1.67, -1.48, 2.32), (-1.67, -1.48, 2.48), 0.21, 0.08, segs=8,
                   mat_name=T1896, band="stone", grime=0.0, ao_bias=0.96)

    ob = b.to_object(name)
    finalize_v2_arch_mesh(ob, bevel_width=0.014, grime_max_z=0.0, is_floor=True)
    cols = [
        add_ucx_box(name, 1, -2.00, 2.00, -1.62, 1.60, -0.35, 0.0),
        add_ucx_box(name, 2, -1.35, 2.00, -1.66, -1.30, 0.0, 0.85),  # Solid bullet cover stops at 0.85m!
        add_ucx_box(name, 3, -2.02, -1.32, -1.82, -1.14, 0.0, 2.48),
    ]
    return export_and_audit_v2(name, ob, cols, tri_limit=2200, min_z_check=2.45)


# ===========================================================================
# 10. SM_1896_Azotea_Stair_2p6m (2.60m Clear Grand Stone Stair, +3.44m Rise, <=0.85m Cheek Parapets + Smooth *_COL!)
# ===========================================================================
def build_azotea_stair():
    name = "SM_1896_Azotea_Stair_2p6m"
    reset_scene()
    b = V2ArchBuilder([T1896, PIEDRA, STUCCO])
    # Origin Z=0.0 at bottom step (+0.36m A Site), ascending along +Y (Y=0.0..6.00m) to Z=+3.44m (+3.80m Azotea)!
    clear_w = 2.60
    hw = clear_w * 0.5  # 1.30m
    run_y = 6.00
    rise_z = 3.44
    n_steps = 18
    dy = run_y / n_steps
    dz = rise_z / n_steps

    # Solid sloped masonry stair body underneath treads
    stair_base_yz = [(0.0, 0.0), (run_y, 0.0), (run_y, rise_z - dz), (0.0, 0.02)]
    b.add_prism_yz(stair_base_yz, -hw - 0.04, hw + 0.04, STUCCO, "full", peel=0.45, grime=0.9, tint=0.4, ao_bias=0.90)

    # 18 carved piedra china stone treads w/ crisp overhanging bullnose nosings!
    for i in range(n_steps):
        y0 = i * dy
        y1 = (i + 1) * dy + 0.03
        z1 = (i + 1) * dz
        z0 = max(0.0, i * dz - 0.04)
        b.add_box(-hw - 0.02, hw + 0.02, y0 - 0.02, y1, z0, z1, PIEDRA, "full",
                  grime=1.0 if z1 < 0.72 else 0.0, tint=0.25, ao_bias=0.94)

    # Twin sloped stone cheek parapets (X = ±1.30..±1.68m) capped strictly <=0.85m above tread slope!
    for sgn in (-1.0, 1.0):
        x0 = sgn * hw if sgn > 0 else sgn * (hw + 0.38)
        x1 = sgn * (hw + 0.38) if sgn > 0 else sgn * hw
        cheek_yz = [(0.0, 0.0), (run_y, 0.0), (run_y, rise_z + 0.83), (0.0, 0.83)]
        b.add_prism_yz(cheek_yz, x0, x1, STUCCO, "full", peel=0.50, grime=1.0, tint=0.45, ao_bias=0.94)
        # Molded stone sloped coping cap (0.78..0.85m above slope)
        cap_yz = [(-0.04, 0.78), (run_y + 0.04, rise_z + 0.78), (run_y + 0.04, rise_z + 0.85), (-0.04, 0.85)]
        b.add_prism_yz(cap_yz, x0 - 0.03, x1 + 0.03, T1896, "moldura_zocalo", grime=0.0, ao_bias=0.96)
        # Open wrought-iron handrail running from 0.85m to 1.05m above tread slope (Ø36mm anti-shimmer!)
        rx = sgn * (hw + 0.19)
        b.add_cylinder((rx, 0.12, 1.04), (rx, run_y - 0.10, rise_z + 1.04), 0.022, 0.022, segs=6,
                       mat_name=T1896, band="wrought_iron_rejas", grime=0.0, ao_bias=0.90)
        for p in range(6):
            t = p / 5.0
            py = 0.25 + (run_y - 0.50) * t
            pz = rise_z * t
            b.add_cylinder((rx, py, pz + 0.83), (rx, py, pz + 1.04), 0.018, 0.018, segs=6,
                           mat_name=T1896, band="wrought_iron_rejas", grime=0.0, ao_bias=0.88)
        # Grounded baroque stone bottom newel pier + carved stone ball finial (capped <=1.05m!)
        b.add_chamfered_column(rx, -0.16, 0.24, 0.24, 0.04, 0.0, 0.85, T1896, "stone", grime=1.0, ao_bias=0.92)
        b.add_cylinder((rx, -0.16, 0.84), (rx, -0.16, 1.04), 0.13, 0.06, segs=8,
                       mat_name=T1896, band="moldura_zocalo", grime=0.0, ao_bias=0.96)

    ob = b.to_object(name)
    finalize_v2_arch_mesh(ob, bevel_width=0.012, grime_max_z=0.70, is_floor=True)
    # Smooth PlayerClip *_COL ramp collider (zero footstep jitter!) + cheek boxes
    cols = [
        add_col_prism_yz(name, [(0.0, 0.0), (run_y, 0.0), (run_y, rise_z), (0.0, 0.04)], -hw, hw),
        add_ucx_box(name, 1, -hw - 0.40, -hw, 0.0, run_y, 0.0, rise_z + 0.85),
        add_ucx_box(name, 2, hw, hw + 0.40, 0.0, run_y, 0.0, rise_z + 0.85),
    ]
    return export_and_audit_v2(name, ob, cols, tri_limit=2600, min_z_check=4.2)


# ===========================================================================
# 11. SM_1896_EsteroBridge_TwinArch (Twin 4.2m Stone Arches, Central Cutwater Pier, <=0.85m Solid Parapet + Iron Rail!)
# ===========================================================================
def build_estero_bridge_twin_arch():
    name = "SM_1896_EsteroBridge_TwinArch"
    reset_scene()
    b = V2ArchBuilder([T1896, PIEDRA, STUCCO])
    # Span X = -5.40..+5.40 (10.8m total), clear deck Y = -2.25..+2.25 (4.50m!), outer Y = -2.65..+2.65!
    # Origin Z=0.0 = walkable flagstone bridge deck! Water-line battered muelle stone drops to Z=-2.00m!
    # Walkable piedra china deck slab (Z=-0.32..0.0)
    b.add_box(-5.40, 5.40, -2.65, 2.65, -0.32, 0.0, PIEDRA, "full", grime=0.0, tint=0.4, ao_bias=0.92, subdiv_m=1.35)
    # Projecting molded granite cornice belt along both outer bridge flanks (Z=-0.36..0.04)
    for sy in (-2.65, 2.65):
        sgn = -1.0 if sy < 0 else 1.0
        b.add_box(-5.44, 5.44, sy - 0.10, sy + 0.10, -0.34, 0.04, T1896, "moldura_zocalo", grime=0.0, ao_bias=0.92)

    # Battered 1:6 muelle stone abutment piers at X = -5.40..-4.55 and +4.55..+5.40
    for sx0, sx1 in ((-5.40, -4.55), (4.55, 5.40)):
        b.add_box(sx0, sx1, -2.72, 2.72, -2.00, -0.28, T1896, "stone", grime=1.0, ao_bias=0.88, subdiv_m=1.2)
    # Central pointed cutwater stone vestibule pier (X = -0.60..+0.60, projecting triangular prows at Y=±3.15!)
    cut_xy = [(-0.62, -2.62), (0.0, -3.22), (0.62, -2.62), (0.62, 2.62), (0.0, 3.22), (-0.62, 2.62)]
    b.add_prism_xy(cut_xy, -2.00, -0.26, T1896, "stone", grime=1.0, ao_bias=0.88)

    # Twin 4.0m segmental stone masonry arches spanning (-4.60..-0.58) and (+0.58..+4.60) w/ radial voussoirs & keystones!
    for acx in (-2.59, 2.59):
        # Segmental arch radius 2.25m, spring at Z=-1.65m -> crown at Z=-0.34m
        n_seg = 6
        a_start, a_end = math.radians(26.0), math.radians(154.0)
        r_in, r_out = 2.15, 2.48
        z_cen = -2.52
        for i in range(n_seg):
            a0 = a_start + (a_end - a_start) * (i / n_seg)
            a1 = a_start + (a_end - a_start) * ((i + 1) / n_seg)
            ix0, iz0 = acx + r_in * math.cos(a0), z_cen + r_in * math.sin(a0)
            ix1, iz1 = acx + r_in * math.cos(a1), z_cen + r_in * math.sin(a1)
            ox0, oz0 = acx + r_out * math.cos(a0), z_cen + r_out * math.sin(a0)
            ox1, oz1 = acx + r_out * math.cos(a1), z_cen + r_out * math.sin(a1)
            # Full-width stone arch vault ring (bevel=False on individual voussoirs keeps tris super lean!)
            b.add_prism_xz([(ix0, iz0), (ox0, oz0), (ox1, oz1), (ix1, iz1)],
                           -2.68, 2.68, T1896, "stone", grime=0.6 if min(iz0, iz1) < -1.1 else 0.0, ao_bias=0.82, bevel=False)
            # Spandrel masonry wall between arch ring and deck soffit Z=-0.28
            if min(oz0, oz1) < -0.32:
                b.add_prism_xz([(ox0, oz0), (ox0, -0.28), (ox1, -0.28), (ox1, oz1)],
                               -2.62, 2.62, STUCCO, "full", peel=0.45, grime=0.2, tint=0.4, ao_bias=0.90, bevel=False)
        # Proud stone keystone on both front & back arch faces!
        b.add_box(acx - 0.16, acx + 0.16, -2.75, -2.56, -0.44, -0.02, T1896, "moldura_zocalo", grime=0.0, ao_bias=0.92)
        b.add_box(acx - 0.16, acx + 0.16, 2.56, 2.75, -0.44, -0.02, T1896, "moldura_zocalo", grime=0.0, ao_bias=0.92)

    # TPS LOCK #3: Twin side stone parapets strictly <=0.85m solid + open wrought-iron rail (0.85..1.05m)!
    for sy_in, sy_out in ((-2.25, -2.62), (2.25, 2.62)):
        y_lo, y_hi = min(sy_in, sy_out), max(sy_in, sy_out)
        yc = (y_lo + y_hi) * 0.5
        b.add_box(-4.80, 4.80, y_lo, y_hi, -0.02, 0.81, STUCCO, "full", peel=0.45, grime=0.0, tint=0.45, ao_bias=0.94, subdiv_m=1.35)
        b.add_box(-4.84, 4.84, y_lo - 0.04, y_hi + 0.04, 0.78, 0.85, T1896, "moldura_zocalo", grime=0.0, ao_bias=0.96)
        # Bullet-permeable open wrought-iron top rail (0.85..1.05m, Ø32mm anti-shimmer!)
        b.add_cylinder((-4.75, yc, 1.03), (4.75, yc, 1.03), 0.022, 0.022, segs=6,
                       mat_name=T1896, band="wrought_iron_rejas", grime=0.0, ao_bias=0.90)
        for k in range(13):
            rx = -4.50 + k * 0.75
            b.add_cylinder((rx, yc, 0.83), (rx, yc, 1.03), 0.018, 0.018, segs=6,
                           mat_name=T1896, band="wrought_iron_rejas", grime=0.0, ao_bias=0.88)
        # Central pier pedestal & 4 corner bridge abutment stone pylons (2.40m H for framing/silhouette!)
        b.add_chamfered_column(0.0, yc, 0.36, 0.28, 0.05, -0.02, 1.12, T1896, "stone", grime=0.0, ao_bias=0.94)
        for end_x in (-5.08, 5.08):
            b.add_chamfered_column(end_x, yc, 0.36, 0.34, 0.06, -0.02, 2.18, T1896, "stone", grime=0.0, ao_bias=0.94)
            b.add_chamfered_column(end_x, yc, 0.42, 0.40, 0.07, 2.14, 2.30, T1896, "moldura_zocalo", grime=0.0, ao_bias=0.96)
            b.add_cylinder((end_x, yc, 2.28), (end_x, yc, 2.46), 0.16, 0.08, segs=8,
                           mat_name=T1896, band="stone", grime=0.0, ao_bias=0.96)

    ob = b.to_object(name)
    # Waterline lumot algae sits strictly on the submerged/base quay walls (-2.00..-1.00m -> 0.0 above -0.98m!)
    finalize_v2_arch_mesh(ob, bevel_width=0.016, grime_base_z=-2.00, grime_max_z=-1.00, is_floor=True)
    cols = [
        add_ucx_box(name, 1, -5.40, 5.40, -2.65, 2.65, -0.35, 0.0),
        add_ucx_box(name, 2, -4.80, 4.80, -2.66, -2.24, 0.0, 0.85),
        add_ucx_box(name, 3, -4.80, 4.80, 2.24, 2.66, 0.0, 0.85),
        add_ucx_box(name, 4, -5.45, -4.70, -2.68, -2.18, 0.0, 2.46),
        add_ucx_box(name, 5, 4.70, 5.45, -2.68, -2.18, 0.0, 2.46),
        add_ucx_box(name, 6, -5.45, -4.70, 2.18, 2.68, 0.0, 2.46),
        add_ucx_box(name, 7, 4.70, 5.45, 2.18, 2.68, 0.0, 2.46),
    ]
    return export_and_audit_v2(name, ob, cols, tri_limit=3400, min_z_check=2.40)


# ===========================================================================
# 12. SM_1896_Zaguan_Vault_4p5m (4.50m Clear Carriageway Vault, 3.80m Beamed Ceiling + Piedra China Floor!)
# ===========================================================================
def build_zaguan_vault():
    name = "SM_1896_Zaguan_Vault_4p5m"
    reset_scene()
    b = V2ArchBuilder([T1896, PIEDRA, STUCCO])
    # Clear width X = -2.25..+2.25 (4.50m), outer walls ±2.90 (0.65m thick stone silong walls!), length Y = -2.40..+2.40 (4.80m)!
    # Walkable piedra china flagstone floor slab (Z=-0.16..0.0)
    b.add_box(-2.90, 2.90, -2.40, 2.40, -0.16, 0.0, PIEDRA, "full", grime=0.6, tint=0.45, ao_bias=0.90, subdiv_m=1.2)

    # Twin 0.65m thick stone carriageway walls w/ battered interior zocalo & pilasters!
    for sgn in (-1.0, 1.0):
        x_in = sgn * 2.25
        x_out = sgn * 2.90
        xl, xh = min(x_in, x_out), max(x_in, x_out)
        # Battered interior stone dado/zocalo (0..0.75m)
        b.add_box(xl, xh, -2.40, 2.40, -0.02, 0.76, T1896, "stone", grime=1.0, ao_bias=0.88, subdiv_m=1.2)
        # Plastered silong upper walls (0.74..4.20m)
        b.add_box(xl, xh, -2.40, 2.40, 0.74, 4.20, STUCCO, "full", peel=0.60, grime=0.2, tint=0.45, ao_bias=0.90, subdiv_m=1.2)
        # Molded ceiling cornice ledger along wall top
        b.add_box(x_in - sgn * 0.14 if sgn > 0 else x_in, x_in if sgn > 0 else x_in - sgn * 0.14,
                  -2.40, 2.40, 3.66, 3.84, T1896, "moldura_zocalo", grime=0.0, ao_bias=0.82)

    # Heavy dark narra transverse sulera ceiling beams (bottom at Z=3.80m EXACTLY -> 3.80m clear headroom!)
    for i in range(6):
        by = -2.15 + i * 0.86
        b.add_box(-2.32, 2.32, by - 0.12, by + 0.12, 3.80, 4.14, T1896, "narra", grime=0.0, ao_bias=0.74)
        # Carved wooden wall corbels under every beam end!
        for sgn in (-1.0, 1.0):
            cx0 = 2.02 if sgn > 0 else -2.30
            cx1 = 2.30 if sgn > 0 else -2.02
            b.add_box(cx0, cx1, by - 0.10, by + 0.10, 3.58, 3.82, T1896, "narra", grime=0.0, ao_bias=0.76)

    # Upper timber floor deck soffit & cap above beams (Z=4.12..4.42m)
    b.add_box(-2.92, 2.92, -2.40, 2.40, 4.12, 4.42, T1896, "narra", grime=0.0, ao_bias=0.78, subdiv_m=1.4)

    # Framed stone carriage archway lintel headers on both ends (Y=-2.40 and +2.40) for crisp silhouette!
    for ey0, ey1 in ((-2.48, -2.26), (2.26, 2.48)):
        b.add_box(-2.94, 2.94, ey0, ey1, 3.80, 4.46, T1896, "moldura_zocalo", grime=0.0, ao_bias=0.90)

    ob = b.to_object(name)
    finalize_v2_arch_mesh(ob, bevel_width=0.015, overhang_z=3.80, grime_max_z=0.70, is_floor=True)
    cols = [
        add_ucx_box(name, 1, -2.90, 2.90, -2.40, 2.40, -0.16, 0.0),
        add_ucx_box(name, 2, -2.90, -2.25, -2.40, 2.40, 0.0, 4.42),
        add_ucx_box(name, 3, 2.25, 2.90, -2.40, 2.40, 0.0, 4.42),
        add_ucx_box(name, 4, -2.90, 2.90, -2.40, 2.40, 3.80, 4.42),
    ]
    return export_and_audit_v2(name, ob, cols, tri_limit=2200, min_z_check=4.3)


# ===========================================================================
# 13. SM_1896_ImprentaShutter_4p2m (4.20m W x 0.35m D x 3.40m H Destructible Removable Tablero Panels!)
# ===========================================================================
def build_imprenta_shutter():
    name = "SM_1896_ImprentaShutter_4p2m"
    reset_scene()
    b = V2ArchBuilder([T1896])
    # 4.20m W (-2.10..+2.10), 0.35m D (-0.175..+0.175), 3.40m H (0.0..3.40m)
    # Grooved granite floor threshold track + dark hardwood head guide & side jamb slots
    b.add_box(-2.10, 2.10, -0.175, 0.175, 0.0, 0.08, T1896, "stone", grime=1.0, ao_bias=0.90)
    b.add_box(-2.10, 2.10, -0.175, 0.175, 3.22, 3.40, T1896, "narra", grime=0.0, ao_bias=0.86)
    for jx0, jx1 in ((-2.10, -1.96), (1.96, 2.10)):
        b.add_box(jx0, jx1, -0.175, 0.175, 0.06, 3.24, T1896, "narra", grime=0.8, ao_bias=0.88)

    # 6 removable colonial 'tablero' solid hardwood folding panels (each 0.65m wide, deeply recessed!)
    panel_w = (3.92) / 6.0
    for i in range(6):
        px0 = -1.96 + i * panel_w + 0.015
        px1 = -1.96 + (i + 1) * panel_w - 0.015
        # Panel core
        b.add_box(px0, px1, -0.055, 0.055, 0.07, 3.23, T1896, "narra", grime=0.85, ao_bias=0.86)
        # Raised upper & lower bevel-framed coffers on BOTH front & back faces (zero flat slab!)
        for z_lo, z_hi in ((0.22, 1.48), (1.68, 3.04)):
            b.add_box(px0 + 0.08, px1 - 0.08, -0.085, 0.085, z_lo, z_hi, T1896, "narra", grime=0.4, ao_bias=0.92)
        # Wrought-iron strap hinge plates at top & bottom of every panel!
        for hz in (0.42, 2.86):
            b.add_box(px0 + 0.02, px0 + 0.24, -0.098, 0.098, hz - 0.03, hz + 0.03,
                      T1896, "wrought_iron_rejas", grime=0.2, ao_bias=0.84)

    # Heavy horizontal iron-strapped locking cross-bar across Band 2 (Z=1.52..1.64m) + brass padlock hasp!
    b.add_box(-2.02, 2.02, -0.125, -0.065, 1.53, 1.63, T1896, "wrought_iron_rejas", grime=0.0, ao_bias=0.88)
    b.add_box(-0.08, 0.08, -0.145, -0.07, 1.48, 1.68, T1896, "brass_bevel", grime=0.0, ao_bias=0.92)

    ob = b.to_object(name)
    finalize_v2_arch_mesh(ob, bevel_width=0.010, grime_max_z=0.70)
    cols = [add_ucx_box(name, 1, -2.10, 2.10, -0.175, 0.175, 0.0, 3.40)]
    return export_and_audit_v2(name, ob, cols, tri_limit=2200, min_z_check=3.35)


BUILDERS_1896 = [
    build_bahay_bay_a,
    build_bahay_bay_b,
    build_bahay_imprenta_corner,
    build_hipped_roof_ridge,
    build_hipped_roof_corner,
    build_hipped_roof_gable,
    build_hipped_roof_eave,
    build_cloister_arch_bay,
    build_azotea_terrace,
    build_azotea_stair,
    build_estero_bridge_twin_arch,
    build_zaguan_vault,
    build_imprenta_shutter,
]
