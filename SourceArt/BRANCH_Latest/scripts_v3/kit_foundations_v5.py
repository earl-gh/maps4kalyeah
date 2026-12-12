r"""
BRANCH V5 Phase 3 — Zero-Float Seawalls, Foundations, Soil-Dominant 1896 Floor Grids,
VALORANT×Deadlock Tactical Covers & Deep LRT-1 Vista Pier (`kit_foundations_v5.py` — 12 FBXs).

Exports strictly to `Assets/_Project/Maps/BRANCH/Foundations_V5/` (auto-processed by `ModelImportRules.cs`,
ZERO changes to the 67 preserved `ModularKit_V3/` GUIDs, +0.00 MB extra texture VRAM!).

Verified Blender -> Unity Axis Convention (yaw = 0 deg under `v3_arch_lib.py` + `ModelImportRules.cs`):
    Unity_X = +Blender_X   (West = -X, East = +X)
    Unity_Y = +Blender_Z   (Up   = +Z, Down = -Z)
    Unity_Z = +Blender_Y   (South = -Y, North = +Y)

V5 Inverted 1896 `PiedraChina` Vertex Color `Col.R` Polarity (`#192` §B.5 + `#195` `@aa-shader-specialist`):
    Col.R = 0.05..0.22 -> Heavy compacted tropical Manila soil (80–92% dirt at wall bases, corners, tree/crate skirts)
    Col.R = 0.30       -> Balanced 1896 Manila street (~70% soil / ~30% worn peeking granite flagstones)
    Col.R = 0.55..0.82 -> Worn travel paths, fountain ring, doorway/arch thresholds, stair approaches (50–65% flagstones)
    Col.B = 0.50       -> Strictly neutral everywhere (prevents unpaintedWhite fallback!)
"""

import math

from v3_arch_lib import (
    EXPORT_V5_FOUND_DIR,
    V3ArchBuilder,
    add_ucx_box,
    export_and_audit_v3,
    finalize_v3_arch_mesh,
    reset_scene,
)

T1896 = "M_BRANCH_Trim1896_V3"
STUCCO = "M_BRANCH_Tile_Stucco1896_V3"
PIEDRA = "M_BRANCH_Tile_PiedraChina_V3"

T2026 = "M_BRANCH_Trim2026_V3"
CONC = "M_BRANCH_Tile_RawConcrete_V3"
LRT_BLUE = "M_BRANCH_LRT_BlueSteel_V3"

NEOPRENE_U = (0.02, 0.48)
STAINLESS_U = (0.52, 0.98)


def _smoothstep(edge0, edge1, x):
    t = max(0.0, min(1.0, (x - edge0) / max(edge1 - edge0, 1e-6)))
    return t * t * (3.0 - 2.0 * t)


def _dist_seg_2d(px, py, ax, ay, bx, by):
    vx, vy = bx - ax, by - ay
    wx, wy = px - ax, py - ay
    c1 = vx * wx + vy * wy
    if c1 <= 0.0:
        return math.hypot(px - ax, py - ay)
    c2 = vx * vx + vy * vy
    if c2 <= c1:
        return math.hypot(px - bx, py - by)
    t = c1 / c2
    return math.hypot(px - (ax + t * vx), py - (ay + t * vy))


def _organic_noise_2d(wx, wz):
    """Low-frequency multi-harmonic organic street dirt variation in [-1..+1]."""
    n1 = math.sin(wx * 0.47 + wz * 0.39 + math.cos(wx * 0.23 - wz * 0.31) * 1.4)
    n2 = math.cos(wx * 0.89 - wz * 0.76 + math.sin(wz * 0.53) * 0.9)
    n3 = math.sin(wx * 1.55 + wz * 1.32)
    return 0.55 * n1 + 0.30 * n2 + 0.15 * n3


def _add_v5_soil_floor_slab(b, x0, x1, y0, y1, z_bot, z_top, nx, ny, wear_fn_world, world_ox, world_oz):
    """Build a 100% closed watertight manifold 1896 floor slab with an `nx x ny` subdivided top surface
    (~1.0m grid), lean side walls, and single bottom cap (triangulated cleanly -> saves ~50% tris vs grid bottom!).
    Stamps exact per-vertex V5 inverted `v5_wear` (`Col.R`) from `wear_fn_world(world_x, world_z)`!
    """
    xs = [x0 + (x1 - x0) * (i / float(nx)) for i in range(nx + 1)]
    ys = [y0 + (y1 - y0) * (j / float(ny)) for j in range(ny + 1)]

    top_v = {}
    wear_samples = []
    for j in range(ny + 1):
        for i in range(nx + 1):
            v = b.bm.verts.new((xs[i], ys[j], z_top))
            wx = world_ox + xs[i]
            wz = world_oz + ys[j]
            w_val = float(max(0.05, min(0.86, wear_fn_world(wx, wz))))
            v[b.v_wear] = w_val
            wear_samples.append(w_val)
            top_v[(i, j)] = v

    # Ordered CCW perimeter indices around outer boundary of top grid:
    # Bottom edge (j=0, i=0..nx), Right edge (i=nx, j=1..ny), Top edge (j=ny, i=nx-1..0), Left edge (i=0, j=ny-1..1)
    perim_coords = []
    for i in range(nx + 1):
        perim_coords.append((i, 0))
    for j in range(1, ny + 1):
        perim_coords.append((nx, j))
    for i in range(nx - 1, -1, -1):
        perim_coords.append((i, ny))
    for j in range(ny - 1, 0, -1):
        perim_coords.append((0, j))

    bot_ring = []
    for i, j in perim_coords:
        vb = b.bm.verts.new((xs[i], ys[j], z_bot))
        vb[b.v_wear] = top_v[(i, j)][b.v_wear]
        bot_ring.append(vb)

    faces = []
    # Top subdivided grid faces (normal = +Z)
    for j in range(ny):
        for i in range(nx):
            faces.append(b.bm.faces.new((
                top_v[(i, j)], top_v[(i + 1, j)], top_v[(i + 1, j + 1)], top_v[(i, j + 1)]
            )))
    # Side skirt faces connecting perimeter top -> bottom ring
    n_p = len(perim_coords)
    for k in range(n_p):
        kn = (k + 1) % n_p
        t0 = top_v[perim_coords[k]]
        t1 = top_v[perim_coords[kn]]
        b0 = bot_ring[k]
        b1 = bot_ring[kn]
        faces.append(b.bm.faces.new((b0, b1, t1, t0)))
    # Single watertight bottom cap (normal = -Z, beauty-triangulated cleanly during finalize!)
    faces.append(b.bm.faces.new(list(reversed(bot_ring))))

    b._orient_outward(faces)
    b._tag_edges(faces, bevel=False, smooth_angle_deg=30.0)
    b._apply_uv_and_tags(faces, PIEDRA, "full", peel=0.30, grime=0.0, tint=0.50, ao_bias=0.95)
    mean_wear = sum(wear_samples) / max(1, len(wear_samples))
    return faces, mean_wear


def _add_elastomeric_bearing_assembly(b, z_cap_top, xs_ped, y_half_ped=0.58):
    """Exact 0.35m LRT-1 viaduct elastomeric bearing pedestals matching SM_2026_LRT1_HammerheadPier!"""
    z0 = z_cap_top
    z_ped1, z_pad1, z_top = z0 + 0.14, z0 + 0.30, z0 + 0.35
    for px in xs_ped:
        for sy in (-y_half_ped, y_half_ped):
            b.add_box(px - 0.34, px + 0.34, sy - 0.32, sy + 0.32, z0 - 0.02, z_ped1, T2026, "concrete_rc", grime=0.0, ao_bias=0.76)
            b.add_box(px - 0.28, px + 0.28, sy - 0.26, sy + 0.26, z_ped1 - 0.01, z_ped1 + 0.08, T2026, "neoprene_dark", u_range=NEOPRENE_U, grime=0.0, ao_bias=0.68, bevel=False)
            b.add_box(px - 0.25, px + 0.25, sy - 0.23, sy + 0.23, z_ped1 + 0.07, z_pad1, T2026, "neoprene_dark", u_range=NEOPRENE_U, grime=0.0, ao_bias=0.68, bevel=False)
            b.add_box(px - 0.30, px + 0.30, sy - 0.28, sy + 0.28, z_pad1 - 0.01, z_top, T2026, "truss_steel", grime=0.0, ao_bias=0.78, bevel=False)
    b.add_chamfered_column(0.0, 0.0, 0.44, 0.44, 0.08, z0 - 0.02, z0 + 0.28, T2026, "concrete_rc", grime=0.0, ao_bias=0.74)


# ===========================================================================
# 1. SM_1896_BinondoChurch_Embankment_V5 (#193 P-01 — Zero-Float Church & Bell Tower Island!)
#    Unity Placement: pos=(-24.75, 0.00, 52.70), yaw=0 -> X=[-42.00..-7.50], Z=[43.40..62.00], Y=[-2.20..+0.45]
# ===========================================================================
def build_binondo_church_embankment_v5():
    name = "SM_1896_BinondoChurch_Embankment_V5"
    reset_scene()
    b = V3ArchBuilder([T1896, STUCCO, PIEDRA])
    # Full embankment footprint: X=-17.25..+17.25 (34.50m), Y=-9.30..+9.30 (18.60m), Z=-2.20..+0.45 (2.65m)!
    # Main battered ashlar stone seawall prism (South water face batters outward 0.55m at submerged base Z=-2.20!)
    emb_yz = [
        (-9.30, -2.20),
        ( 9.30, -2.20),
        ( 9.30,  0.40),
        (-6.65,  0.40),
        (-6.65,  0.14),
        (-8.78,  0.14),
    ]
    b.add_prism_yz(emb_yz, -17.25, 17.25, T1896, "stone", grime=1.0, ao_bias=0.88, bevel=False)

    # 7 monumental battered stone seawall buttress pilasters along South Estero face (Z=-2.20..+0.20m)
    for bx in (-15.2, -10.2, -5.8, 0.0, 5.8, 10.2, 15.2):
        pil_yz = [(-9.56, -2.20), (-8.72, -2.20), (-8.72, 0.16), (-9.06, 0.16)]
        b.add_prism_yz(pil_yz, bx - 0.42, bx + 0.42, T1896, "stone", grime=1.0, ao_bias=0.86, bevel=False)

    # Molded granite coping lip crowning the South Estero waterfront promenade (Z=0.06..0.19m)
    b.add_box(-17.30, 17.30, -9.08, -8.56, 0.06, 0.19, T1896, "moldura_zocalo", grime=0.8, ao_bias=0.94, subdiv_m=4.5)
    # Side East/West granite coping rims wrapping Church island flanks cleanly
    for sx0, sx1 in ((-17.32, -16.86), (16.86, 17.32)):
        b.add_box(sx0, sx1, -8.98, 9.32, 0.34, 0.47, T1896, "moldura_zocalo", grime=0.5, ao_bias=0.94, subdiv_m=4.5)

    # 6 cast-iron Spanish-colonial waterfront mooring bollards along South Estero quay edge
    for mx in (-14.0, -9.2, -6.2, 6.2, 9.2, 14.0):
        b.add_cylinder((mx, -8.80, 0.18), (mx, -8.80, 0.52), 0.11, 0.095, segs=8,
                       mat_name=T1896, band="wrought_iron_rejas", grime=0.6, ao_bias=0.86)
        b.add_cylinder((mx, -8.80, 0.50), (mx, -8.80, 0.58), 0.135, 0.125, segs=8,
                       mat_name=T1896, band="wrought_iron_rejas", grime=0.0, ao_bias=0.90)

    # 3 monumental granite *atrio* forecourt steps stepping up from waterfront landing (+0.15m) to Church plaza (+0.45m)!
    # Spans local Y=-7.65..-6.65 (= Unity Z=45.05..46.05, right in front of Church doors at Z=47.2!)
    for s_idx in range(3):
        sy0 = -7.65 + s_idx * 0.34
        sz1 = 0.25 + s_idx * 0.10
        b.add_box(-6.20, 6.20, sy0, -6.62, 0.12, sz1, T1896, "stone", grime=0.4 if s_idx == 0 else 0.0, ao_bias=0.94, bevel=False)

    # Lower quay terrace step apron (-17.2..+17.2, Y=-8.60..-7.60, Z=0.14..0.16)
    b.add_box(-17.10, 17.10, -8.60, -7.62, 0.10, 0.16, PIEDRA, "full", peel=0.35, grime=0.6, ao_bias=0.92, subdiv_m=3.0, bevel=False)

    # Elevated flat +0.45m Church & Bell Tower *Atrio* Plaza Deck (Y=-6.64..+9.28 -> Unity Z=46.06..61.98!)
    # Both Binondo Church (-24.6, 0.45, 47.2) & Bell Tower (-13.8, 0.45, 47.4) sit 100% solidly on this flat +0.45m stone courtyard!
    def church_wear(wx, wz):
        # Worn flagstone courtyard fan directly in front of Church doors (-24.6, 47.2) & Bell Tower (-13.8, 47.4)
        d_ch = math.hypot((wx + 24.6) * 0.72, (wz - 46.8))
        d_bt = math.hypot((wx + 13.8) * 0.85, (wz - 47.0))
        w = 0.22 + 0.07 * _organic_noise_2d(wx, wz)
        w = max(w, 0.68 * (1.0 - _smoothstep(2.5, 8.5, d_ch)))
        w = max(w, 0.56 * (1.0 - _smoothstep(1.8, 5.5, d_bt)))
        return w

    _add_v5_soil_floor_slab(
        b, -17.16, 17.16, -6.64, 9.26, 0.36, 0.450, nx=14, ny=8,
        wear_fn_world=church_wear, world_ox=-24.75, world_oz=52.70,
    )

    # Flanking low heritage quay balustrade parapets + 4 baroque stone urn piers framing the Church *atrio* vista!
    for x_a, x_b in ((-16.90, -6.40), (6.40, 16.90)):
        b.add_box(x_a, x_b, -6.82, -6.44, 0.14, 0.88, STUCCO, "full", peel=0.55, grime=0.5, tint=0.45, ao_bias=0.94, subdiv_m=3.5)
        b.add_box(x_a - 0.05, x_b + 0.05, -6.88, -6.38, 0.84, 0.94, T1896, "moldura_zocalo", grime=0.0, ao_bias=0.96, bevel=False)
        b.add_cylinder((x_a + 0.10, -6.63, 1.24), (x_b - 0.10, -6.63, 1.24), 0.028, 0.028, segs=6,
                       mat_name=T1896, band="wrought_iron_rejas", grime=0.0, ao_bias=0.92)
        n_p = 7
        for k in range(n_p):
            px = x_a + 0.65 + (x_b - x_a - 1.30) * (k / float(n_p - 1))
            b.add_cylinder((px, -6.63, 0.92), (px, -6.63, 1.24), 0.018, 0.018, segs=5,
                           mat_name=T1896, band="wrought_iron_rejas", grime=0.0, ao_bias=0.90)
    for ux in (-16.85, -6.35, 6.35, 16.85):
        b.add_chamfered_column(ux, -6.63, 0.36, 0.36, 0.07, 0.14, 1.38, T1896, "stone", grime=0.6, ao_bias=0.94)
        b.add_baroque_urn(ux, -6.63, 1.36, height=0.48, r_belly=0.22, segs=10, mat_name=T1896, band="stone")

    ob = b.to_object(name)
    finalize_v3_arch_mesh(ob, bevel_width=0.0, grime_base_z=-2.20, grime_max_z=0.35, is_floor=True, planar_uv2=True)
    cols = [
        add_ucx_box(name, 1, -17.25, 17.25, -9.20, 9.30, -2.20, 0.45),
    ]
    return export_and_audit_v3(name, ob, cols, tri_limit=3000, min_z_check=1.60, out_dir=EXPORT_V5_FOUND_DIR)


# ===========================================================================
# 2. SM_1896_NW_EsteroQuay_RetainingWall_V5 (#193 P-03 — Seals Shot9 Far-Left NW Water Leak!)
#    Unity Placement: pos=(-33.15, 0.00, 32.80), yaw=0 -> X=[-38.50..-27.80], Z=[27.60..38.00], Y=[-1.95..0.00]
# ===========================================================================
def build_nw_estero_quay_retaining_v5():
    name = "SM_1896_NW_EsteroQuay_RetainingWall_V5"
    reset_scene()
    b = V3ArchBuilder([T1896, PIEDRA])
    hx, hy = 5.35, 5.20
    # Solid battered ashlar stone retaining bastion down to Z=-1.95m (seals Estero canal bed cleanly!)
    b.add_box(-hx, hx, -hy, hy, -1.95, -0.04, T1896, "stone", grime=1.0, ao_bias=0.86, subdiv_m=3.0)
    # 3 battered stone buttress ribs on East (+X, water-facing) & 3 on South (-Y, bridge-facing)
    for ry in (-3.4, 0.0, 3.4):
        b.add_prism_xz([(hx - 0.08, -1.95), (hx + 0.44, -1.95), (hx + 0.14, -0.08), (hx - 0.08, -0.08)],
                       ry - 0.34, ry + 0.34, T1896, "stone", grime=1.0, ao_bias=0.86, bevel=False)
    for rx in (-3.4, 0.0, 3.4):
        b.add_prism_yz([(-hy - 0.44, -1.95), (-hy + 0.08, -1.95), (-hy + 0.08, -0.08), (-hy - 0.14, -0.08)],
                       rx - 0.34, rx + 0.34, T1896, "stone", grime=1.0, ao_bias=0.86, bevel=False)
    # Molded granite coping rim along East & South water edges (Z=-0.12..0.00)
    b.add_box(hx - 0.38, hx + 0.12, -hy - 0.10, hy + 0.04, -0.12, 0.00, T1896, "moldura_zocalo", grime=0.7, ao_bias=0.94, subdiv_m=3.5)
    b.add_box(-hx - 0.04, hx + 0.10, -hy - 0.12, -hy + 0.38, -0.12, 0.00, T1896, "moldura_zocalo", grime=0.7, ao_bias=0.94, subdiv_m=3.5)
    # Top dark Manila soil/garden ground surface at exact Z=0.000m (supports lowered NW Balete Arch ruins!)
    _add_v5_soil_floor_slab(
        b, -hx + 0.04, hx - 0.34, -hy + 0.34, hy - 0.04, -0.06, 0.000, nx=5, ny=5,
        wear_fn_world=lambda wx, wz: 0.14 + 0.05 * _organic_noise_2d(wx, wz),
        world_ox=-33.15, world_oz=32.80,
    )

    ob = b.to_object(name)
    finalize_v3_arch_mesh(ob, bevel_width=0.0, grime_base_z=-1.95, grime_max_z=0.05, is_floor=True, planar_uv2=True)
    cols = [add_ucx_box(name, 1, -hx, hx, -hy, hy, -1.95, 0.00)]
    return export_and_audit_v3(name, ob, cols, tri_limit=1400, min_z_check=-0.05, out_dir=EXPORT_V5_FOUND_DIR)


# ===========================================================================
# 3. SM_1896_PerimeterQuay_RetainingSkirt_8m_V5 (#193 P-22 — Reusable 8m Retaining Foundation Wall!)
#    Dimensions: 8.0m W (-4..+4) x 1.60m D (-0.35..+1.25) x 1.75m H (-1.75..0.00)
# ===========================================================================
def build_perimeter_quay_retaining_skirt_8m_v5():
    name = "SM_1896_PerimeterQuay_RetainingSkirt_8m_V5"
    reset_scene()
    b = V3ArchBuilder([T1896])
    # Battered ashlar retaining wall body (front -Y face slopes outward 0.32m at underwater footing!)
    skirt_yz = [(-0.67, -1.75), (1.25, -1.75), (1.25, 0.00), (-0.35, 0.00)]
    b.add_prism_yz(skirt_yz, -4.00, 4.00, T1896, "stone", grime=1.0, ao_bias=0.86, bevel=False)
    for bx in (-3.20, 0.0, 3.20):
        rib_yz = [(-0.84, -1.75), (-0.30, -1.75), (-0.30, -0.08), (-0.52, -0.08)]
        b.add_prism_yz(rib_yz, bx - 0.28, bx + 0.28, T1896, "stone", grime=1.0, ao_bias=0.86, bevel=False)
    b.add_box(-4.04, 4.04, -0.44, 1.28, -0.14, 0.00, T1896, "moldura_zocalo", grime=0.6, ao_bias=0.94, subdiv_m=2.7)

    ob = b.to_object(name)
    finalize_v3_arch_mesh(ob, bevel_width=0.0, grime_base_z=-1.75, grime_max_z=0.05, is_floor=True)
    cols = [add_ucx_box(name, 1, -4.00, 4.00, -0.65, 1.25, -1.75, 0.00)]
    return export_and_audit_v3(name, ob, cols, tri_limit=900, min_z_check=-0.05, out_dir=EXPORT_V5_FOUND_DIR)


# ===========================================================================
# 4-7. THE 4 SOIL-DOMINANT 1896 1.0m x 1.0m SUBDIVIDED FLOOR GRIDS (#192 §B.5 + #195!)
#      Exact world-space Col.R painting: ~70% compacted soil / ~30% worn peeking granite flagstones!
# ===========================================================================
def build_floor_1896_sangangdaan_west_v5():
    """EXACT #192 §B.5 Zone 1: Unity pos=(-15.90, 0.00, -20.25), yaw=0 -> X=[-31.80..0.00], Z=[-26.00..-14.50], Y=[-0.14..0.00]"""
    name = "SM_Floor_1896_SangangDaan_West_V5"
    reset_scene()
    b = V3ArchBuilder([PIEDRA])
    ox, oz = -15.90, -20.25
    hx, hy = 15.90, 5.75  # 31.80m x 11.50m EXACT #192 §B.5!

    def wear_fn(wx, wz):
        w = 0.14 + 0.05 * _organic_noise_2d(wx, wz)
        # Hero curved spawn-to-Escolta travel trail: (-2,-23) -> (-18,-19) -> (-25,-14.5)
        d1 = _dist_seg_2d(wx, wz, -2.0, -23.0, -18.0, -19.0)
        d2 = _dist_seg_2d(wx, wz, -18.0, -19.0, -25.0, -14.5)
        d_trail = min(d1, d2)
        w += 0.58 * math.exp(-((d_trail / 2.2) ** 2))
        # Granite Era-Seam curb threshold (X=-1.8..-0.25)
        w += 0.38 * math.exp(-(((wx + 0.6) / 1.1) ** 2))
        # Building wall edge skirts (Z < -23.5, Z > -16.5, X < -29.8) & planter skirt (-1.5, -20.0)
        wall_prox = max(
            1.0 - _smoothstep(0.0, 2.2, wz - (-26.00)),
            1.0 - _smoothstep(0.0, 2.0, -14.50 - wz) if wx > -21.5 else 0.0,
            1.0 - _smoothstep(0.0, 2.0, wx - (-31.80)),
        )
        w -= 0.14 * wall_prox
        return max(0.06, min(0.84, w))

    _, mean_w = _add_v5_soil_floor_slab(b, -hx, hx, -hy, hy, -0.14, 0.000, nx=32, ny=12,
                                        wear_fn_world=wear_fn, world_ox=ox, world_oz=oz)
    print(f"      [V5 SoilGrid] {name}: mean_ColR={mean_w:.3f} (~{(1.0-mean_w)*100:.0f}% soil / ~{mean_w*100:.0f}% worn stone)", flush=True)
    ob = b.to_object(name)
    finalize_v3_arch_mesh(ob, bevel_width=0.0, grime_max_z=0.0, is_floor=True, planar_uv2=True)
    cols = [add_ucx_box(name, 1, -hx, hx, -hy, hy, -0.14, 0.000)]
    return export_and_audit_v3(name, ob, cols, tri_limit=1400, min_z_check=-0.05, out_dir=EXPORT_V5_FOUND_DIR)


def build_floor_1896_calle_escolta_v5():
    """EXACT #192 §B.5 Zone 2: Unity pos=(-25.10, 0.00, -4.15), yaw=0 -> X=[-31.80..-18.40], Z=[-14.50..+6.20], Y=[-0.14..0.00]"""
    name = "SM_Floor_1896_CalleEscolta_V5"
    reset_scene()
    b = V3ArchBuilder([PIEDRA])
    ox, oz = -25.10, -4.15
    hx, hy = 6.70, 10.35  # 13.40m x 20.70m EXACT #192 §B.5!

    def wear_fn(wx, wz):
        w = 0.18 + 0.05 * _organic_noise_2d(wx, wz)
        # Central pedestrian wheel-track lane (X=-22.0) + Cape-gauge Tranvia rail crown (X=-25.1)
        w += 0.52 * math.exp(-(((wx + 22.0) / 1.8) ** 2))
        w += 0.40 * math.exp(-(((wx + 25.1) / 1.3) ** 2))
        # Tranvia boarding pad (Z=-6..+1) + Botica/Sastreria/Zaguan doorway fans (r=1.8m)
        if -6.0 <= wz <= 1.0:
            w += 0.12 * math.exp(-(((wx + 23.6) / 2.2) ** 2))
        for dx, dz in ((-30.2, -10.5), (-30.2, -2.5), (-18.6, -2.4)):
            w += 0.42 * math.exp(-((math.hypot(wx - dx, wz - dz) / 1.8) ** 2))
        # Loose soil drifts banked along West Balete/ruin curb (X<-29.0) & East divider gutter (X>-20.5)
        edge_soil = max(
            1.0 - _smoothstep(0.0, 2.4, wx - (-31.80)),
            (1.0 - _smoothstep(0.0, 2.1, -18.40 - wx)) if abs(wz - (-2.4)) > 2.5 else 0.0,
        )
        w -= 0.18 * edge_soil
        return max(0.06, min(0.84, w))

    _, mean_w = _add_v5_soil_floor_slab(b, -hx, hx, -hy, hy, -0.14, 0.000, nx=14, ny=21,
                                        wear_fn_world=wear_fn, world_ox=ox, world_oz=oz)
    print(f"      [V5 SoilGrid] {name}: mean_ColR={mean_w:.3f} (~{(1.0-mean_w)*100:.0f}% soil / ~{mean_w*100:.0f}% worn stone)", flush=True)
    ob = b.to_object(name)
    finalize_v3_arch_mesh(ob, bevel_width=0.0, grime_max_z=0.0, is_floor=True, planar_uv2=True)
    cols = [add_ucx_box(name, 1, -hx, hx, -hy, hy, -0.14, 0.000)]
    return export_and_audit_v3(name, ob, cols, tri_limit=1200, min_z_check=-0.05, out_dir=EXPORT_V5_FOUND_DIR)


def build_floor_1896_asite_plaza_v5():
    """EXACT #192 §B.5 Zone 3: Unity pos=(-22.10, 0.36, 15.80), yaw=0 -> X=[-31.80..-12.40], Z=[5.40..26.20], Y=[0.22..0.36]"""
    name = "SM_Floor_1896_ASite_Plaza_V5"
    reset_scene()
    b = V3ArchBuilder([PIEDRA])
    ox, oz = -22.10, 15.80
    hx, hy = 9.70, 10.40  # 19.40m x 20.80m EXACT #192 §B.5!

    def wear_fn(wx, wz):
        w = 0.14 + 0.05 * _organic_noise_2d(wx, wz)
        # 1. Ring promenade circling central Baroque Fountain (-23.6, 15.6, r=2.4..3.8m)
        r_fnt = math.hypot(wx - (-23.60), wz - 15.60)
        w += 0.58 * math.exp(-(((r_fnt - 3.0) / 1.2) ** 2))
        # 2. A-Choke entry funnel (South) & Estero Bridge approach (North)
        if wz < 13.5 or wz > 18.0:
            w += 0.44 * math.exp(-(((wx + 23.60) / 2.2) ** 2))
        # 3. Azotea stair landing (-15.05, 8.60) & Imprenta/Cloister entry fans
        w += 0.50 * math.exp(-((math.hypot(wx - (-15.05), wz - 8.60) / 2.2) ** 2))
        for cz in (10.8, 15.6, 20.4):
            w += 0.36 * math.exp(-((math.hypot(wx - (-31.2), wz - cz) / 2.0) ** 2))
        # 4. Prop/tree/crate/kiosk heavy soil skirts (-28.5, 22.0), (-18.5, 19.5), fountain inner lip
        for px, pz in ((-28.5, 22.0), (-18.5, 19.5), (-23.6, 15.6)):
            w -= 0.16 * (1.0 - _smoothstep(0.8, 2.2, math.hypot(wx - px, wz - pz)))
        return max(0.06, min(0.84, w))

    _, mean_w = _add_v5_soil_floor_slab(b, -hx, hx, -hy, hy, -0.14, 0.000, nx=20, ny=21,
                                        wear_fn_world=wear_fn, world_ox=ox, world_oz=oz)
    print(f"      [V5 SoilGrid] {name}: mean_ColR={mean_w:.3f} (~{(1.0-mean_w)*100:.0f}% soil / ~{mean_w*100:.0f}% worn stone)", flush=True)
    ob = b.to_object(name)
    finalize_v3_arch_mesh(ob, bevel_width=0.0, grime_max_z=0.0, is_floor=True, planar_uv2=True)
    cols = [add_ucx_box(name, 1, -hx, hx, -hy, hy, -0.14, 0.000)]
    return export_and_audit_v3(name, ob, cols, tri_limit=1400, min_z_check=-0.05, out_dir=EXPORT_V5_FOUND_DIR)


def build_floor_1896_acloister_v5():
    """EXACT #192 §B.5 Zone 4: Unity pos=(-34.95, 0.36, 18.20), yaw=0 -> X=[-38.10..-31.80], Z=[8.80..27.60], Y=[0.22..0.36]"""
    name = "SM_Floor_1896_ACloister_V5"
    reset_scene()
    b = V3ArchBuilder([PIEDRA])
    ox, oz = -34.95, 18.20
    hx, hy = 3.15, 9.40  # 6.30m x 18.80m EXACT #192 §B.5!

    def wear_fn(wx, wz):
        w = 0.16 + 0.05 * _organic_noise_2d(wx, wz)
        # Central shaded cloister walking spine (X=-34.9) + arch entries
        w += 0.55 * math.exp(-(((wx + 34.9) / 1.3) ** 2))
        for cz in (10.8, 15.6, 20.4):
            w += 0.36 * math.exp(-((math.hypot(wx - (-32.0), wz - cz) / 1.8) ** 2))
        # Inner back wall dust (X<-36.8) & colonnade pier bases (X>-32.4)
        wall_soil = max(1.0 - _smoothstep(0.0, 1.3, wx - (-38.10)),
                        1.0 - _smoothstep(0.0, 1.2, wz - 8.80),
                        1.0 - _smoothstep(0.0, 1.2, 27.60 - wz))
        w -= 0.14 * wall_soil
        return max(0.06, min(0.84, w))

    _, mean_w = _add_v5_soil_floor_slab(b, -hx, hx, -hy, hy, -0.14, 0.000, nx=7, ny=19,
                                        wear_fn_world=wear_fn, world_ox=ox, world_oz=oz)
    print(f"      [V5 SoilGrid] {name}: mean_ColR={mean_w:.3f} (~{(1.0-mean_w)*100:.0f}% soil / ~{mean_w*100:.0f}% worn stone)", flush=True)
    ob = b.to_object(name)
    finalize_v3_arch_mesh(ob, bevel_width=0.0, grime_max_z=0.0, is_floor=True, planar_uv2=True)
    cols = [add_ucx_box(name, 1, -hx, hx, -hy, hy, -0.14, 0.000)]
    return export_and_audit_v3(name, ob, cols, tri_limit=800, min_z_check=-0.05, out_dir=EXPORT_V5_FOUND_DIR)


# ===========================================================================
# 8. SM_Cover_A_ColonialCisternAnchor_2p45m_V5 (#191 P0-3 — Site A Safe Plant Pocket Full Cover!)
#    Dimensions: 2.30m W x 1.15m D x 2.45m H | Suggested Unity pos=(-26.80, 0.36, 17.80), yaw=18
# ===========================================================================
def build_cover_a_colonial_cistern_v5():
    name = "SM_Cover_A_ColonialCisternAnchor_2p45m_V5"
    reset_scene()
    b = V3ArchBuilder([T1896, STUCCO])
    # Battered stone zocalo base (2.30 x 1.15m, Z=0..0.68m)
    b.add_battered_zocalo(-1.14, 1.14, -0.56, 0.56, -0.02, 0.68, proj=0.06, mat_name=T1896)
    # Main warm peeling colonial stucco cistern monolith (0.66..2.02m)
    b.add_box(-1.08, 1.08, -0.52, 0.52, 0.66, 2.02, STUCCO, "full", peel=0.72, grime=0.35, tint=0.50, ao_bias=0.95, subdiv_m=0.85)
    # 4 chamfered dressed-stone corner quoin pilasters
    for cx in (-1.04, 1.04):
        for cy in (-0.48, 0.48):
            b.add_chamfered_column(cx, cy, 0.14, 0.14, 0.035, 0.66, 2.02, T1896, "stone", grime=0.2, ao_bias=0.94)
    # Front-face (-Y) heritage cast-iron fountain spout niche & stone catch trough (distinctive silhouette!)
    b.add_box(-0.56, 0.56, -0.66, -0.46, 0.0, 0.64, T1896, "stone", grime=1.0, ao_bias=0.88)
    b.add_box(-0.62, 0.62, -0.70, -0.46, 0.60, 0.70, T1896, "moldura_zocalo", grime=0.4, ao_bias=0.94, bevel=False)
    b.add_box(-0.46, 0.46, -0.57, -0.49, 0.88, 1.76, T1896, "stone", grime=0.2, ao_bias=0.84, bevel=False)
    b.add_cylinder((0.0, -0.54, 1.24), (0.0, -0.68, 1.20), 0.042, 0.030, segs=8,
                   mat_name=T1896, band="brass_bevel", grime=0.0, ao_bias=0.92)
    # Molded cyma-recta stone cornice cap (1.96..2.18m) + central Baroque crest & twin urn finials (Z=2.45m!)
    b.add_ogee_moldura(-1.18, 1.18, -0.54, 1.96, 2.18, proj=0.10, mat_name=T1896, band="moldura_zocalo", y_back=0.60)
    b.add_chamfered_column(0.0, 0.0, 0.62, 0.34, 0.08, 2.16, 2.45, T1896, "stone", grime=0.0, ao_bias=0.96)
    for ux in (-0.92, 0.92):
        b.add_baroque_urn(ux, 0.0, 2.16, height=0.29, r_belly=0.14, segs=10, mat_name=T1896, band="stone")

    ob = b.to_object(name)
    finalize_v3_arch_mesh(ob, bevel_width=0.020, grime_max_z=0.70)
    cols = [add_ucx_box(name, 1, -1.15, 1.15, -0.58, 0.58, 0.0, 2.45)]
    return export_and_audit_v3(name, ob, cols, tri_limit=2600, min_z_check=2.42, out_dir=EXPORT_V5_FOUND_DIR)


# ===========================================================================
# 9. SM_Cover_B_AvenidaTaxiCubby_0p85m_V5 (#191 P0-3 — B Avenida Crouch Micro-Cubby!)
#    Dimensions: 2.40m W x 0.85m D x 0.85m H | Suggested Unity pos=(24.60, 0.00, -10.50), yaw=0
# ===========================================================================
def build_cover_b_avenida_taxi_cubby_v5():
    name = "SM_Cover_B_AvenidaTaxiCubby_0p85m_V5"
    reset_scene()
    b = V3ArchBuilder([T2026, CONC, LRT_BLUE])
    # Sloped DPWH reinforced-concrete Avenida taxi-bay jersey barrier body (2.10m core, exact 0.85m H!)
    jb_yz = [
        (-0.42, 0.0), (0.42, 0.0), (0.42, 0.18), (0.30, 0.36),
        (0.24, 0.76), (-0.24, 0.76), (-0.30, 0.36), (-0.42, 0.18),
    ]
    b.add_prism_yz(jb_yz, -0.96, 0.96, CONC, "full", peel=0.30, grime=1.0, tint=0.40, ao_bias=0.92)
    # Beveled precast concrete cap (Z=0.74..0.85m) + DPWH safety yellow-black hazard fascia band
    b.add_box(-0.99, 0.99, -0.27, 0.27, 0.74, 0.85, T2026, "concrete_rc", grime=0.0, ao_bias=0.96)
    b.add_box(-0.92, 0.92, -0.29, 0.29, 0.50, 0.68, T2026, "curb_yb", grime=0.0, ao_bias=0.96, bevel=False)
    # Twin cylindrical yellow-black steel crash bollards flanking both ends (X=±1.09, total width 2.40m!)
    for bx in (-1.09, 1.09):
        b.add_cylinder((bx, 0.0, -0.01), (bx, 0.0, 0.10), 0.13, 0.12, segs=10, mat_name=T2026, band="truss_steel", grime=1.0, ao_bias=0.88)
        b.add_cylinder((bx, 0.0, 0.08), (bx, 0.0, 0.78), 0.095, 0.092, segs=10, mat_name=T2026, band="curb_yb", grime=0.6, ao_bias=0.94)
        b.add_cylinder((bx, 0.0, 0.76), (bx, 0.0, 0.84), 0.092, 0.065, segs=10, mat_name=LRT_BLUE, band="full", grime=0.0, ao_bias=0.96)
        b.add_box(bx - 0.11 if bx > 0 else bx + 0.01, bx - 0.01 if bx > 0 else bx + 0.11, -0.04, 0.04, 0.42, 0.50,
                  T2026, "truss_steel", grime=0.0, ao_bias=0.88, bevel=False)

    ob = b.to_object(name)
    finalize_v3_arch_mesh(ob, bevel_width=0.018, grime_max_z=0.68)
    cols = [add_ucx_box(name, 1, -1.20, 1.20, -0.425, 0.425, 0.0, 0.85)]
    return export_and_audit_v3(name, ob, cols, tri_limit=1800, min_z_check=0.83, out_dir=EXPORT_V5_FOUND_DIR)


# ===========================================================================
# 10. SM_Cover_LowVault_StepCrate_0p85m_V5 (#191 P0-3 — Silent-Drop / Low-Vault Crate!)
#     Dimensions: 1.10m W x 1.10m D x 0.85m H | Suggested below Azotea & B-Concourse drops
# ===========================================================================
def build_cover_lowvault_step_crate_v5():
    name = "SM_Cover_LowVault_StepCrate_0p85m_V5"
    reset_scene()
    b = V3ArchBuilder([T1896, T2026])
    # Heavy Escolta/harbor hardwood timber shipping crate (1.10 x 1.10 x 0.85m) w/ steel corner straps & skids!
    # Twin bottom timber pallet skids (Z=0.00..0.09m)
    for sy in (-0.42, 0.42):
        b.add_box(-0.54, 0.54, sy - 0.09, sy + 0.09, 0.0, 0.09, T1896, "narra", grime=1.0, ao_bias=0.82)
    # Recessed inner plank core box (Z=0.08..0.82m)
    b.add_box(-0.51, 0.51, -0.51, 0.51, 0.08, 0.82, T1896, "narra", grime=0.7, ao_bias=0.90)
    # Proud outer timber perimeter framing rails & corner posts (Z=0.08..0.85m)
    for cx in (-0.48, 0.48):
        for cy in (-0.48, 0.48):
            b.add_box(cx - 0.068, cx + 0.068, cy - 0.068, cy + 0.068, 0.08, 0.84, T1896, "narra", grime=0.8, ao_bias=0.92, bevel=False)
    # Top lid plank cap (strictly flush at Z=0.850m!)
    b.add_box(-0.54, 0.54, -0.54, 0.54, 0.80, 0.850, T1896, "narra", grime=0.0, ao_bias=0.95)
    # Steel strapping bands wrapping crate cleanly (staggered +4mm outside core -> 0 coplanar!)
    for bz in (0.18, 0.74):
        b.add_box(-0.552, 0.552, -0.552, 0.552, bz - 0.025, bz + 0.025, T2026, "truss_steel", grime=0.3 if bz < 0.3 else 0.0, ao_bias=0.88, bevel=False)
    for sx in (-0.30, 0.30):
        b.add_box(sx - 0.026, sx + 0.026, -0.555, 0.555, 0.836, 0.854, T2026, "truss_steel", grime=0.0, ao_bias=0.92, bevel=False)

    ob = b.to_object(name)
    finalize_v3_arch_mesh(ob, bevel_width=0.012, grime_max_z=0.55)
    cols = [add_ucx_box(name, 1, -0.55, 0.55, -0.55, 0.55, 0.0, 0.85)]
    return export_and_audit_v3(name, ob, cols, tri_limit=1200, min_z_check=0.83, out_dir=EXPORT_V5_FOUND_DIR)


# ===========================================================================
# 11. SM_2026_LRT_TactilePlatformStrip_4m_V5 (#191 P0-6 — Flush B Site Carriedo Tactile Paving!)
#     Dimensions: 4.00m L x 0.65m W x 0.008m proud bevel (zero trip snag!)
# ===========================================================================
def build_lrt_tactile_platform_strip_4m_v5():
    name = "SM_2026_LRT_TactilePlatformStrip_4m_V5"
    reset_scene()
    b = V3ArchBuilder([T2026])
    # Flush recessed precast concrete edge frame (staggered >=6mm Z separation between layers -> 0 coplanar faces!)
    b.add_box(-2.00, 2.00, -0.325, 0.325, -0.026, 0.002, T2026, "concrete_rc", grime=0.2, ao_bias=0.92, subdiv_m=1.0, bevel=False)
    # 8 crisp 0.47m safety-yellow LRT-1 tactile tile blocks sitting +8mm proud above concrete border (Z=-0.012..+0.010)
    for i in range(8):
        tx0 = -1.98 + i * 0.495
        tx1 = tx0 + 0.470
        b.add_box(tx0, tx1, -0.265, 0.265, -0.012, 0.010, T2026, "lrt_yellow_v", grime=0.0, ao_bias=0.96, bevel=False)
        # 2 crisp low-relief tactile directional guide bars per tile (Z=+0.004..+0.016, +6mm proud above yellow tile!)
        for ry in (-0.12, 0.12):
            b.add_box(tx0 + 0.03, tx1 - 0.03, ry - 0.035, ry + 0.035, 0.004, 0.016, T2026, "lrt_yellow_v", grime=0.0, ao_bias=0.98, bevel=False)

    ob = b.to_object(name)
    finalize_v3_arch_mesh(ob, bevel_width=0.0, grime_max_z=0.0, is_floor=True, planar_uv2=True)
    cols = [add_ucx_box(name, 1, -2.00, 2.00, -0.325, 0.325, -0.026, 0.014)]
    return export_and_audit_v3(name, ob, cols, tri_limit=900, min_z_check=0.010, out_dir=EXPORT_V5_FOUND_DIR)


# ===========================================================================
# 12. SM_2026_LRT1_VistaPier_Deep_V5 (#193 P-02 — Deep-Footing Viaduct Pier Under LRT1_Train!)
#     Exact Unity Placements: (23.80, 0.00, 50.00), (23.80, 0.00, 68.00), (23.80, 0.00, -24.00), yaw=0!
# ===========================================================================
def build_lrt1_vista_pier_deep_v5():
    name = "SM_2026_LRT1_VistaPier_Deep_V5"
    reset_scene()
    b = V3ArchBuilder([T2026, CONC])
    # Deep underwater/earth reinforced concrete pile-cap footing (Z=-1.60..-0.55m) + submerged shaft (-0.58..0.02m)
    b.add_chamfered_column(0.0, 0.0, 1.55, 1.48, 0.30, -1.60, -0.55, CONC, "full", peel=0.2, grime=1.0, tint=0.30, ao_bias=0.84)
    b.add_chamfered_column(0.0, 0.0, 1.18, 1.12, 0.24, -0.58, 0.04, CONC, "full", peel=0.2, grime=1.0, tint=0.35, ao_bias=0.88)
    # Above-grade pier exact match to V6 sculpted SM_2026_LRT1_HammerheadPier (0.78m DPWH wrap + smooth curved haunch capital + 6.65m bearings!)
    b.add_chamfered_column(0.0, 0.0, 1.12, 1.05, 0.24, 0.0, 0.78, T2026, "curb_yb", grime=1.0, ao_bias=0.92)
    b.add_chamfered_column(0.0, 0.0, 1.04, 0.98, 0.22, 0.76, 0.90, T2026, "concrete_rc", grime=0.0, ao_bias=0.94)
    b.add_chamfered_column(0.0, 0.0, 0.95, 0.90, 0.20, 0.86, 4.26, CONC, "full", peel=0.25, grime=0.0, tint=0.35, ao_bias=0.94)
    for sx in (-0.98, 0.98):
        for sy in (-0.42, 0.42):
            b.add_box(sx - 0.05, sx + 0.05, sy - 0.14, sy + 0.14, 1.05, 4.18, T2026, "concrete_rc", grime=0.0, ao_bias=0.90)
    # V6 Rank #11 Continuous 7-section concave parabolic lofted RC hammerhead capital (zero angular box-cap step!)
    sections = [
        (4.22, 0.95, 0.90, 0.20),
        (4.56, 1.06, 0.93, 0.20),
        (4.88, 1.38, 0.96, 0.19),
        (5.16, 1.98, 1.00, 0.18),
        (5.42, 2.86, 1.03, 0.17),
        (5.68, 3.90, 1.05, 0.16),
        (6.24, 3.90, 1.05, 0.16),
    ]
    rings = []
    for z, hx, hy, ch in sections:
        rings.append([
            (-hx + ch, -hy, z), (hx - ch, -hy, z), (hx, -hy + ch, z), (hx, hy - ch, z),
            (hx - ch, hy, z), (-hx + ch, hy, z), (-hx, hy - ch, z), (-hx, -hy + ch, z),
        ])
    b.add_lofted_profiles(rings, CONC, band="full", peel=0.20, grime=0.0, tint=0.40, ao_bias=0.92, smooth_deg=44.0)
    b.add_chamfered_column(0.0, 0.0, 3.96, 1.10, 0.16, 6.18, 6.32, T2026, "concrete_rc", grime=0.0, ao_bias=0.94, bevel=False)
    b.add_chipped_corner_box(0.72, 1.18, -1.10, -0.68, -0.016, 0.80, T2026, "curb_yb",
                             chip_specs=[((1, -1, 1), 0.100)], grime=1.0, ao_bias=0.92, bevel=False)
    b.add_excess_pour_lip(-0.88, 0.88, -0.92, 4.24, T2026, band="concrete_rc", seed=19.2, max_proj=0.045, max_drop=0.065)
    _add_elastomeric_bearing_assembly(b, z_cap_top=6.30, xs_ped=(-2.55, 2.55), y_half_ped=0.56)

    ob = b.to_object(name)
    finalize_v3_arch_mesh(ob, bevel_width=0.018, overhang_z=4.30, grime_base_z=-1.60, grime_max_z=0.70,
                          imperfect={"seed": 19, "sag_z": 0.012, "slant_deg": -0.50, "swell_y": 0.014, "top_slope_z": -0.016, "z_min_protect": 0.30})
    cols = [
        add_ucx_box(name, 1, -1.55, 1.55, -1.48, 1.48, -1.60, 4.82),
        add_ucx_box(name, 2, -3.94, 3.94, -1.08, 1.08, 4.80, 6.65),
    ]
    return export_and_audit_v3(name, ob, cols, tri_limit=2600, min_z_check=6.60, out_dir=EXPORT_V5_FOUND_DIR)


BUILDERS_FOUNDATIONS_V5 = [
    build_binondo_church_embankment_v5,
    build_nw_estero_quay_retaining_v5,
    build_perimeter_quay_retaining_skirt_8m_v5,
    build_floor_1896_sangangdaan_west_v5,
    build_floor_1896_calle_escolta_v5,
    build_floor_1896_asite_plaza_v5,
    build_floor_1896_acloister_v5,
    # V6 #237/#238: SM_Cover_A_ColonialCisternAnchor_2p45m_V5 is exclusively owned & exported by @hero-props-artist!
    build_cover_b_avenida_taxi_cubby_v5,
    build_cover_lowvault_step_crate_v5,
    build_lrt_tactile_platform_strip_4m_v5,
    build_lrt1_vista_pier_deep_v5,
]
