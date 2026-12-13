# VALORANT × Deadlock Anti-Uncanny Pattern & Shape Bible (Studio Master Reference)

> **Reusable Studio Standard Across All Future Maps (`BRANCH`, `BLEND`, `FIESTA`, `VACATION`, and Beyond):** Eliminates wallpaper texture tiling, double-grid modular clones, sterile CAD primitives, showroom symmetry, uniform prop spacing, and directionless procedural noise — while preserving **Riot VALORANT** calm combat readability, **`1.30 m` *Youngstars* Deadlock OTS** tactical precision, and **Android Mobile 60 FPS** (`Unity 6000.5.8f1` · `URP 17.5.0` · `Blender 5.3.1+` · `<= 7.71 GB` dev-laptop RAM).
>
> **Companion Studio Reference Bibles (100% Reconciled — Zero Cross-Document Contradictions):**
> - **[ONE_SHOT_MAP_PRODUCTION_GUIDE.md](file:///c:/Users/Jnorlynne/Downloads/maps/ONE_SHOT_MAP_PRODUCTION_GUIDE.md):** 9-Gate end-to-end production workflow (`V1 == Shipping AAA`), human scale anchors, and swarm execution order.
> - **[VALORANT_MATERIAL_BIBLE.md](file:///c:/Users/Jnorlynne/Downloads/maps/VALORANT_MATERIAL_BIBLE.md):** 6-domain stylized PBR contract, `DMR = 0.86` matte gate, `effective_p95 = N_p95 × _BumpScale`, `VC-1..VC-5` Linear Vertex Colors, `<= 60` PSO budget, and `<= 16.50 MB` active Env ASTC VRAM ceiling.
> - **[VALORANT_SCULPTING_AND_IMPERFECT_BLOCKOUT_BIBLE.md](file:///c:/Users/Jnorlynne/Downloads/maps/VALORANT_SCULPTING_AND_IMPERFECT_BLOCKOUT_BIBLE.md):** Live-verified Blender `5.3.1` sculpting fixes (`"FSTR_AFFECTED"`, `colors_type="LINEAR"`, string-name `UV2` re-fetch, `v3_arch_lib` seam-locked warps, `POLYINTERP_NEAREST` foliage normals), tiered `< 200k` `LOD0` bevel budgets, and `1.30 m` OTS cover/camera/sweep locks.
> - **[PRODUCTION_CRAFT_AND_ANTI_AI_SLOP_STANDARD.md](file:///c:/Users/Jnorlynne/Downloads/maps/PRODUCTION_CRAFT_AND_ANTI_AI_SLOP_STANDARD.md):** 15 instant 2-second AI/scripted tells, Hard Ban on Multi-Material Voxel Remesh, `>= 4:1–10:1` edge contrast, Blueprint-First texture de-slop, 50-item hardware/waterproofing catalog, Gate 2.5 turntable & Gate 5.5 `12` Adversarial `1.2 m` Kill-Shots.

---

## Part 1 — Perceptual Science, Coprime Math & The 8 Uncanny Tells

### 1.1 The `< 150 ms` Pre-Attentive Uncanny Cascade

Players decide a 3D environment looks **"fake / CG / generated / modular"** inside a single **`< 150 ms` feedforward visual sweep** — before conscious thought or eye saccades ever engage (Thorpe et al. 1996; Schmolesky et al. 1998; Lamme & Roelfsema 2000):

| Neural Stage | Feedforward Latency | Exact Computational Detector | Uncanny Artifact Caught Instantly |
|---|---:|---|---|
| **Retina & LGN** | `20–35 ms` | Bandpass Contrast Sensitivity Function (**CSF peak `3–6 cpd`**, sensitivity `0.2–0.5%` contrast; Wilkins visual stress peak **`3 cpd`**) | Subtle `±2.5%` tiling blotches falling inside `3–6 cpd` on floors/walls |
| **V1 (Primary Cortex)** | `34–46 ms` | Gabor orientation/frequency filters + **Association Field** collinear contour chaining (`Δθ < 30°`, Field et al. 1993) | Repeating Dirac spectral spikes (`1/f` violation), razor `90°` edges, `>= 12 m` collinear facades, `>= 16 m` flat rooflines |
| **V2 (Texture Statistics)** | `40–60 ms` | Higher-order joint texture correlations (Freeman & Simoncelli 2011) | Cloned brushstrokes, flat intra-material brick/plank color (`ΔE < 1.5`), isotropic Perlin noise |
| **V3 / V4 (Wallpaper & Symmetry)** | `50–100 ms` | Periodic lattice group detectors (Kohler et al. 2016) + **vertical bilateral mirror symmetry** (`50–100 ms` flash — faster than translation!, Barlow & Reeves 1979; Treder 2010) | `4×4` wallpaper grids, identical-angle paired shutters, mirrored doorway props, symmetrical organic rocks/trees |
| **IT / LOC (Non-Accidental Properties)** | `80–120 ms` | Lowe (1985) & Biederman (1987) **NAPs** (exact parallelism, `90.0°` perpendicularity, unbroken straightness, T-junction occlusion) | Untapered CAD cylinders, parallel piers, razor `0 mm` wall-floor cuts lacking Contact AO/plinths |
| **Pre-Attentive Verdict** | **`120–150 ms`** | Feedforward integration -> emotional uncanny rejection | Player instantly feels *"video-game box"* before spotting a single enemy! |

### 1.2 `1/f` Spectral Law & The `3.5×` Android Mobile Retinal Magnification Trap

Natural environments follow a smooth **`1/f^α`** spatial amplitude spectrum (**`α ∈ [0.8, 1.5]`**, mean `1.2`, Field 1987) with zero narrowband spikes. Periodic textures inject discrete **Dirac-comb spikes** that hyper-excite cortical neurons whenever their retinal angular frequency lands inside **`3–6 cpd`** (Campbell & Robson 1968; Fernandez & Wilkins 2008).

**Why Android Phones Expose Tiling `1.6×` Worse Than Desktop Monitors:**
Retinal angular magnification $M = \text{FOV}_{\text{game}} / \text{FOV}_{\text{physical\_screen}}$ compresses game-world angles onto a smaller physical viewport on mobile:
- **Desktop (`27"` monitor @ `65 cm`, `45°` physical FOV, `103°` game FOV):** $M_{\text{desk}} \approx \mathbf{2.2\times}$.
- **Android Mobile (`6.5"` phone @ `32 cm`, `25°` physical FOV, `90°` game FOV):** $M_{\text{mob}} \approx \mathbf{3.5\times}$ (**`1.6×` higher retinal spatial frequency!**).
- **Mipmap Unmasking Proof:** At `15 m` distance on a flat road (`h = 1.15 m` *Youngstars* eye height), GPU mipmapping low-pass filters away all crisp micro-detail (`> 4 cycles/tile`), leaving ONLY the tile's lowest harmonic (`k = 1`). On Android mobile, a `2.0 m` tile projects to **`5.99 cpd`** and a `4.0 m` tile projects to **`3.00 cpd`** — landing **dead-center on Wilkins' `3–6 cpd` hyper-sensitivity stress band!** That is why a tile that looks fine at `2 m` explodes into a glaring checkerboard at `15–40 m` on phones.

### 1.3 The Double-Grid Trap vs. Studio Coprime Decoupling (`LCM = 2,132 km`)

When a `4.0 m` modular building bay carries a `2.0 m` or `4.0 m` tiling texture (`T_bay / T_tex = 2.00` or `1.00`), their Fourier combs superimpose at identical phase across every bay (**Double-Grid Constructive Interference**), amplifying perceptual tiling salience by **`~10×`** via cross-cue semantic binding!

**Canonical Studio Coprime Decoupling Lock:**
Choose tile periods, modular bay spans, and global macro wash periods with **mutually coprime ratios (`gcd = 1`)** AND avoid low-denominator continued-fraction near-resonances (e.g., **NEVER** use `2.67 m` on a `4.0 m` bay — `2.67 / 4.00 ≈ 2/3`, creating a harsh `3:2` beat every `8.0 m`!):

| Coupled Layer | Studio Canonical Period | Phase Shift Per `4.0 m` Bay (`Δφ`) | Cumulative Non-Repeating LCM |
|---|---:|---:|---:|
| **Ground / Plaster Base Tile** | **`2.60 m`** *(soil)* / **`2.17 m`** *(plaster)* / **`2.08 m`** *(asphalt)* | `0.538` / `0.843` / `0.923` *(never `0.00` or `0.50`!)* | `52.0 m` (`2.6 m × 4.0 m`) |
| **Aperiodic Modular Bay Kit** | **`4 m / 3 m / 2 m / 1 m`** *(Fibonacci/Sturmian sequence)* | Breaks fixed `4.0 m` geometric Dirac comb | `4–5.5×` FFT peak suppression |
| **Global Coprime Macro Wash (`_BranchMacroWashMap`)** | **`17.3 m × 23.7 m`** *(`gcd(173, 237) = 1`, `512² ASTC 6×6 = 0.150 MB`)* | Non-square, non-commensurate on both X & Z | **`2,132 km`** (`2.6 × 4.0 × 17.3 × 23.7`)! |

### 1.4 Master Forensic Matrix: The 8 Uncanny Tells & 6 Causal Weathering Engines

| # | Uncanny Tell | Primary Neural Alarm | Quantitative Failure Trigger | Canonical Cure |
|---:|---|---|---|---|
| **1** | **Texture Wallpaper / Plaid** | V1 `1/f` spike + CSF `3–6 cpd` + V3 (`40–100 ms`) | `σ_4x4 > 0.025–0.032`; `R_fft > 14`; hero stain `> 8%` tile | Authoring toroidal `L*` leveling, `0` tile landmarks, `_ANTI_TILE_DUAL/STRIP`, `17.3×23.7 m` wash (**Part 2**) |
| **2** | **Repeated Bays & Collinear Lines** | V1 Association Field (`35–55 ms`) + LOC NAPs (`80–120 ms`) | `>= 3` identical bays; `>= 12 m` collinear (`Δdepth < 8 cm`); `>= 16 m` flat roof | Aperiodic `4/3/2/1 m` bays, `_A/_B/_C` triad, `±15–60 cm` parcel setbacks, `60/40` seam breakers (**Part 3**) |
| **3** | **Sterile Euclidean Primitives** | Lowe/Biederman NAPs + grazing aliasing (`40–100 ms`) | `0 mm` razor `90°` corners; `CV_bevel < 0.04`; `0.0°` plumb; untapered trunks | Variable material bevels (`4–42 mm`), `±2–5 cm` twin delta, `L/180–L/70` sags, `0.5–1.5°` lean (**Part 3**) |
| **4** | **Symmetrical Showroom Layout** | V3/V4/LOC vertical mirror symmetry (`50–100 ms` flash!) | Paired shutters `abs(Δθ) < 5°`; mirrored doorway props; organic `S_sym > 0.72` | Asymmetric occupancy states (`28°` vs `7°`), 4-sided asymmetric props, yaw entropy `abs(Δyaw) >= 18°` (**Part 3**) |
| **5** | **Uniform Grid Spacing** | Grid Dirac spikes vs retinal Blue Noise (`40–100 ms`) | Clark-Evans **`R > 1.35`** on props/trees; 1D `CV_nn < 0.18`; orphan singletons | **`R = 0.45–0.85`** Leeward Desire-Path `3`s/`5`s (urban props); `R = 1.08–1.28` Blue Noise (passive nature) (**Part 3**) |
| **6** | **Razor Material Cuts** | Broken T-junction occlusion + missing Contact AO (`60–120 ms`) | `0 mm` planar wall-to-floor cut; linear alpha mud blend | **4-Layer Grounding Skirt (`0–0.55 m`)**, `Col.A` Contact AO, `Col.R` height-mask (`h_stone`) blend (**Parts 2–3**) |
| **7** | **Identical Brick / Plank / Facade Color** | V2/V4 intra-material homogeneity detector (`50–100 ms`) | Brick `ΔE < 1.5`; flat mortar; zero plank/parcel HSV drift | Brick **`ΔE 3–12`** (`3–5` pallet mix), mortar **`ΔL* 5–15`**, `4`-strip variant atlases + `RSUV` tint (**Part 2**) |
| **8** | **Isotropic Perlin / Voronoi "Fake Wear"** | Causal physics violation (directionless, geometry-blind noise) | Mid-wall damp blobs; chips inside concave corners; uniform wear everywhere | Strictly **6 Dorsey-Hanrahan Causal Engines** below (**Parts 1–3**) |

**The 6 Dorsey-Hanrahan Causal Weathering Engines & The Golden Causality Test:**
Before adding *any* crack, dent, stain, moss patch, or chip, answer in one sentence: ***"What physical force put this here, from which direction did it act, and why did it stop here?"*** If the answer is *"just to break up the empty wall,"* **delete it!**
1. **Gravity & Rainwater Runoff (`-Y` Strictly Vertical):** Dark streaks hang solely beneath ledges, sills, roof scuppers, and AC brackets, fading as water runs out (Dorsey & Hanrahan 1996).
2. **Rising Damp & Rain Splashback (`Y = 0.00–0.55 m`, capillary `<= 0.90 m`):** Darkest at the floor joint, tapering upward with wicking fringes via `Col.G` — NEVER floating at `Y = 2.5 m` mid-wall!
3. **Mechanical Impact & Abrasion (`Y = 0.00–1.20 m` Convex Outer Corners ONLY):** Doorway jambs, convex pier corners, stair tread centers (`6–25 mm` concave scoop), and wheel/bumper heights. **Concave inner corners accumulate silt — they NEVER chip from impacts!**
4. **Human Touch & Desire-Path Polish (`Y = 0.85–1.30 m`):** Hand-oil smudges and smooth polish tightly around door handles, switches, and rail tops; dust-swept walking trails along floors.
5. **Sun / UV Bleaching vs. Sheltered Eaves:** Exposed upper walls bleach cooler/lighter and crack faster; walls under `+450–900 mm` eaves/balconies retain richer original pigment.
6. **Piecemeal Human Repair History:** Sharp localized contrast — mismatched cement patch over an old crack, half-*palitada* over CHB, painted-over graffiti ghosts, bolted replacement *yero* sheets — NEVER uniform `wear = 0.50` across an entire block!

### 1.5 The Stylization Amplification Paradox & 3-Band Vertical Architecture

Contrary to myth, **stylized games (*VALORANT*, *Arcane*, *Overwatch 2*, *TF2*) expose uncanny errors `3×–6×` (`+10–16 dB`) MORE harshly than photorealism!** By **Foley's (1994) Divisive Contrast Normalization**, $R(f_t) = E(f_t)^p / \big(Z + \sum_i w_i I(f_i)^q\big)$, stripping photorealistic high-frequency micro-noise drives the masking denominator $\sum w_i I(f_i)^q \to 0$. Every neuron rebounds to peak gain: inside Band B's narrow `0.09` luminance budget (`Lum 0.36–0.45`), a single `ΔL = 0.04` tile smudge consumes **`44%` of local value contrast**, and each bold simplified cornice edge carries `100×` more compositional weight!

**Resolution — 3-Band Vertical Frequency Separation (Locked Relative to Local Walkable `Y_floor`, Resetting on Heaven Decks!):**

| Vertical Band (Relative to Local `Y_floor`) | Perceptual Role | How Uncanny Perfection Is Destroyed | Sacred `1.30 m` Hero Readability Lock |
|---|---|---|---|
| **Band A — Grounding & Contact (`Y = 0.00–0.45 m`)** | Anchors mass to earth; kills LEGO clipping | High meso-entropy: 4-layer floor skirt (*zócalo*, splash apron, wavy asphalt lap, silt fillet), `±1–3°` settled curbs, convex shoe/wheel scuffs, `Col.A` Contact AO, `h_stone` soil creep, Rule-of-Odds dead-corner clutter | Strictly below crouching head (`0.85 m`); `Layer 0` floor collider stays razor-flat for `8.0 m/s` slides |
| **Band B — Sacred Combat Silhouette (`Y = 0.70–2.10 m`)** | Calm matte backdrop for `< 150 ms` enemy head (`1.12–1.17 m`) pop | **Ultra-Low-Frequency Craft & Macro Asymmetry ONLY (ZERO mid/high-freq clutter!):** Flat leveled tiles (`σ_4x4 <= 0.022–0.025`), coprime `17.3×23.7 m` wash (`±4–6%`), `±15–60 cm` parcel setbacks, aperiodic `4/3/2/1 m` bays, `±2–5 cm` pilaster deltas, variable `12–42 mm` bevels, convex corner spalls (`<= 35 mm` peek lock!) | **`70%` calm broad planes** (`HF_lap 0.025–0.031`, `Lum 0.36–0.45`, `Sat 0.28–0.36`, `abs(ΔL) >= 0.18` hero pop); `0` wall posters; `0` `22–30 cm` false-head props at `Y = 0.85–1.30 m`; cover strictly `0.85 m` or `>= 2.45 m` |
| **Band C — Expressive Skyline (`Y = 2.40–12.0+ m`)** | Destroys modular grid memory & builds *VALORANT* × *Arcane* soul | **Full Macro Silhouette Asymmetry:** `Tall–Med–Low–Sky Gap` skyline, `±0.35–1.80 m` parapet steps, `L/180–L/70` sagging eaves/awnings, `0.5–1.5°` historic lean, cantilevered *voladas*, asymmetric shutters (`28°` vs `7°`), hanging wires, *abang* rebar, unique landmarks | Entirely above `1.30 m` hero & `2.13 m` OTS camera boom (`>= 3.05 m` headroom!) — maximum craft, **zero** crosshair noise |

**The 4 Anti-Uncanny Laws of Stylized Craft:**
1. **Crafted Silhouettes, Calm Interiors (`70 / 20 / 10`):** Keep `70%` of wall interiors calm, put `20%` of interest into chunky varied bevels/reveals/skirts, and reserve `10%` for asymmetric focal vignettes.
2. **Banish the Ruler Without Melting the Form (*Arcane* Clay-Hand):** Keep architectural faces broad and planar (`top_face_nz >= 0.995`) while breaking Euclidean symmetry via slight tapers, asymmetric rail widths, non-uniform bevel weights, and parabolic gravity sags.
3. **Decouple Broad Brushstrokes From Periodic Lattices:** Keep tiling brushwork flat-leveled and low-contrast; delegate all bold leaks, cracks, and graffiti strictly to non-repeating `SH_Env_MeshDecal` (`VC-5` white) and vertex-masked causal zones.
4. **Break Visual Symmetry Inside Balanced Competitive Arenas:** Keep `Layer 0` cover geometry fair while giving opposite lanes distinct hue temperatures, parcel setbacks, shutter/awning states, repair eras, and Band C landmarks to silence V3/V4's `50–100 ms` bilateral symmetry alarm!

---

## Part 2 — Texture Anti-Tiling & Anti-Pattern Mastery (Verified Android Mobile URP `17.5.0`)

### 2.1 The 80/20 Authoring-Time Doctrine (`0` ALU · `0` Extra VRAM)

**`80%` of anti-tiling happens BEFORE a texture ever enters Unity!** No shader can cheaply salvage a base tile containing a dark corner blotch or a memorable diagonal crack.

1. **Reconciled Macro-Luminance Flatness Targets (`C8b` — Never Conflate `σ` Std vs. `Δμ` Range!):**
   - **Calm Authoring Target (Band B Plaster / Stucco / Clean Concrete):** `4×4` cell std **`σ_4x4 <= 0.022`**, `8×8` cell std **`σ_8x8 <= 0.018`**, `4×4` max-minus-min range **`Δμ_4x4 <= 0.028`**.
   - **Automated Ch. 04 QA Gate (4-Phase Shift-Invariant, All Repeating Tiles):** **`σ_4x4 <= 0.025`** PASS (`0.025–0.032` WARN, `> 0.032` FAIL), **`σ_8x8 <= 0.032`** PASS, worst single outlier cell **`max_cell_ΔL <= 0.060`** PASS (`> 0.080` FAIL), OKLab chroma **`σ_macro_C <= 0.018`**, Roughness **`σ_macro_4x4_R <= 0.035`**, Normal slope **`σ_macro_4x4_N <= 0.020`**.
2. **The `8% / 8%` No-Hero-Landmark Ban:** Ban ANY crack, stain, dark knot, chip, graffiti ghost, or moss spot inside a repeating base tile that exceeds **`> 8%` of tile width AND `> ±8%` linear luminance contrast**. Move 100% of hero storytelling to `SH_Env_MeshDecal` (`VC-5` pure white!) or `Col.R` height-blended peel.
3. **Toroidal CIELAB `L*` Leveling (`σ_macro = 180–256 px`):** Flatten macro illumination drift strictly on CIELAB `L*` (preserving painted chroma `a*, b*`!) using **periodic toroidal Gaussian convolution** (`mode='wrap'` in Python or `Input Tiled = True` in Substance Designer `Highpass` / `Equalize`) so zero edge seams are introduced.
4. **5-Step Crisp Hand-Painted Seamless Pipeline (Zero Blur / Zero Synthetic Noise!):**
   - **(1) Structure-Aligned Crop:** Crop to exact integer brick/plank/wave units before offset (`0` half-bricks!).
   - **(2) Half-Shift (`W/2, H/2`) Inspection:** Expose horizontal and vertical wrap seams dead-center.
   - **(3) Hard Gouache Patch Grafting:** Heal seams using opaque, crisp-edged hand-painted patch strokes aligned to mortar/grain — **NEVER** soft radial feathering or Gaussian cross-fading (`E_seam < 0.55` blurry seam artifact!).
   - **(4) Periodic Guided Filter (`r = 5–9`) on Masonry/Trims/Wood:** Preserves razor-crisp stone/plank edges while stripping noisy photo micro-grit (**BAN Kuwahara on masonry** — Kuwahara rounds corners into oily blobs; reserve Kuwahara `BaseColor`-only for organic clay/cloth props, and **BAN raw Python Perlin/Voronoi Albedo**!).
   - **(5) Height-Derived OpenGL `Y+` Normals & `4`-Strip / `2×2` Multi-Variant Atlases:** Derive `_N` strictly from geometric height `H_struct` (`effective_p95 = N_p95 × _BumpScale <= 0.045` calm plaster/wood/silver, `<= 0.11` masonry/asphalt/soil/fabric). For wood planks, *yero*, *teja*, and board-formed concrete, pack **4 visually distinct horizontal strips** (clean, sun-chalked, warm weathered, damp/rust-tinted) inside one `1024²` sheet — strictly obeying **`courses == 4` (or integer multiple `4k`)** AND **`>= 4 px` (`512²` ORM) / `>= 8 px` (`1024²` BC/N) ASTC block-boundary guard bands** along every strip divider (`V = 0.25, 0.50, 0.75`) so ASTC `6×6`/`8×8` blocks never bleed across variants (`C4`, `C8`)!

### 2.2 Verified Android Adreno/Mali URP `17.5.0` Shader Architecture (`C1–C7` Live-Reconciled)

Every runtime anti-tiling shader path below is verified line-by-line against live `SH_Env_StylizedLit.shader` + `Includes/BranchCommon.hlsl` on Unity `6000.5.8f1` / URP `17.5.0`:

1. **`_ANTI_TILE_DUAL` — Isotropic Surfaces ONLY (`C1` Reconciled: Plaster, Stucco, Asphalt, Soil, Mud, Gravel):**
   - **Phase Driver:** Samples **`macroWash.b`** (`SH_Env_StylizedLit.shader:L351` — NEVER `.r`! `.r` is Warm/Cool Temperature; `.b` keeps organic phase spatially decoupled from temperature drift!).
   - **Transform & Normals:** IQ-3 discrete 6-phase lookup (`idxA = floor(macroWash.b * 6.0)`) driving exact **`90°` UV quadrant swizzles (`BranchRot90UV`)** + matching **`90°` tangent-space XY normal counter-rotation (`BranchRot90NormalTS`)** on `Tap A` (`1.0×`) and `Tap B` (**`1.13×` coprime scale**).
   - **Sharp Contrast Weights:** Squared transition strictly inside `[0.42, 0.58]` (`~84%` single-tap crispness; optional `+3` ALU luminance bias `(lumA - lumB) * 0.35` hides blend transitions inside natural crevices -> kills `-29.3%` variance collapse!).
   - **Mandatory Pre-Branch `SAMPLE_TEXTURE2D_GRAD`:** Because `floor(macroWash.b * 6.0)` creates discrete jumps at `l = 1..5`, compute `float2 duvdx = ddx(surfUV); float2 duvdy = ddy(surfUV);` **unconditionally before any branch**, rotate/scale gradients (`dxA = BranchRot90UV(duvdx, qA)`, `dxB = BranchRot90UV(duvdx * 1.13, qB)`), and sample via `SAMPLE_TEXTURE2D_GRAD`!
   - **Exact Mobile Bandwidth & Distance Collapse:** **`+3` extra taps (`6` total: `2× BC/N/ORM`, `+22` ALU) inside `<= 24.0 m`**, collapsing cleanly to **`+0` extra taps (`3` total, `+4` ALU) beyond `> 24.0 m`** using the same pre-branch gradients!

2. **`_ANTI_TILE_STRIP` — Directional Courses, Planks, *Yero*, *Teja* (`C2–C4` Certified V9+ Canonical Upgrade!):**
   - **Zero Extra Taps (`+0` Taps / `3` Total: `1 BC + 1 N + 1 ORM`, `+14` ALU):** Splits `V` into integer courses (`rowId = floor(uv.y * courses)`), offsets each course horizontally along `U` using **Dave Hoskins' `float`-precision `sin`-free polynomial hash (`BranchHash22`)**, quantized to exact brick/block unit multiples (`quantizeStepsU` — **HARD BAN on `quantU == 1`**, because `floor([0,1)) / 1 == 0.0` silently disables U-shift! Use `quantU = 2+` or `quantU = 0` for continuous wood/slab shift!).
   - **Certified Live V4 Bug Fix (`C2` — Mandatory `mirrorSign` Gradient & Normal Flip):** Live V4 (`SH_Env_StylizedLit.shader:L380–389`) mirrored `localF.x = 1.0 - localF.x` without flipping `duvdx.x`/`duvdy.x` or `nTS.x`, inverting horizontal sunlight on 50% of mirrored brick/plank courses! Lock the canonical V9+ fix below:
   - **Luminance-Only Course Jitter (`C2`):** Never apply chromatic RGB multipliers per row (creates orange/cyan rainbow stripes on grey concrete/stone!). Clamp strictly to luminance-only `<= ±6%`.
   - **Slope Guard (`C5`):** `_WORLD_UV_GROUND` + `_ANTI_TILE_STRIP` works natively on flat/gentle floors up to **`<= 25°` slope**; steeper cliffs/embankments MUST use mesh `UV0` or `_WORLD_UV_WALL`.

3. **Canonical V9+ Copy-Paste HLSL (`_ANTI_TILE_STRIP` + Reconciled `17.3 × 23.7 m` `_BranchMacroWashMap` `C2, C6, C7`):**

```hlsl
// ALL world positions, UVs, hashes, floor/frac, and gradients MUST be highp `float` / `float2`!
struct StripSampleUV {
    float2 uv;           // highp post-jump UV
    float2 dx;           // highp pre-jump ddx(baseUV) w/ mirrorSign applied
    float2 dy;           // highp pre-jump ddy(baseUV) w/ mirrorSign applied
    half   mirrorSign;   // +1.0h normal, -1.0h U-mirrored (MUST multiply nTS.x!)
    half   courseDrift;  // [-1, +1] deterministic per-course luminance jitter seed
};

// Dave Hoskins sin-free float hash (zero Adreno/Mali/DX12 driver divergence)
float2 BranchHash22_Highp(float2 p) {
    float3 p3 = frac(float3(p.xyx) * float3(0.1031, 0.1030, 0.0973));
    p3 += dot(p3, p3.yzx + 33.33);
    return frac((p3.xx + p3.yz) * p3.zy);
}

// Compute OUTSIDE dynamic branches! quantizeStepsU MUST NEVER be 1.0 (use 0.0 or >= 2.0)!
StripSampleUV ComputeDirectionalStripUV_V9(
    float2 baseUV, float courses, float quantizeStepsU, float allowMirrorU
) {
    StripSampleUV o;
    float2 rawDx = ddx(baseUV);   // Unconditional pre-jump screen derivatives!
    float2 rawDy = ddy(baseUV);

    float  rowId  = floor(baseUV.y * courses);
    float2 h      = BranchHash22_Highp(float2(rowId, 17.31));
    float  uShift = (quantizeStepsU >= 2.0)
                  ? (floor(h.x * quantizeStepsU) / quantizeStepsU)
                  : h.x;

    float  uVal     = baseUV.x + uShift;
    bool   doMirror = (allowMirrorU > 0.5) && (h.y > 0.5);
    o.mirrorSign    = doMirror ? -1.0h : 1.0h;
    if (doMirror) {
        uVal     = 1.0 - frac(uVal);
        rawDx.x *= -1.0;
        rawDy.x *= -1.0;
    }

    o.uv          = float2(uVal, baseUV.y);
    o.dx          = rawDx;
    o.dy          = rawDy;
    o.courseDrift = (half)(h.y * 2.0 - 1.0);
    return o;
}

// Fragment Usage (1 Tap Total; Luminance-Only Jitter <= +/-6%; Normal Mirror Fix!)
// StripSampleUV s = ComputeDirectionalStripUV_V9(surfUV, _StripCourses, _StripQuantU, _StripMirrorU);
// half4 bc  = SAMPLE_TEXTURE2D_GRAD(_BaseMap, sampler_BaseMap, s.uv, s.dx, s.dy);
// half3 nTS = UnpackNormalScale(SAMPLE_TEXTURE2D_GRAD(_BumpMap, sampler_BumpMap, s.uv, s.dx, s.dy), _BumpScale);
// nTS.x    *= s.mirrorSign; // CERTIFIED V9+ FIX: eliminates inverted sunlight on mirrored courses!
// half4 orm = SAMPLE_TEXTURE2D_GRAD(_ORMMap,  sampler_ORMMap,  s.uv, s.dx, s.dy);
// bc.rgb    = saturate(bc.rgb * (1.0h + s.courseDrift * min(_StripCellJitter, 0.06h)));
```

**Reconciled `17.3 m × 23.7 m` Coprime `_BranchMacroWashMap` (`512² ASTC 6×6 = 0.150 MB`, `+0` ALU/VRAM, `C6` Formula Lock):**
Standardize ALL material specs and shaders strictly onto live `SH_Env_StylizedLit.shader`'s **`(mw - 0.5h) * 2.0h * strength`** formula so Inspector slider values equal exact `±` physical deltas (eliminating the silent `2×` drift between raw `(mw - 0.5)` and `* 2.0h`!):

```hlsl
// Coprime 17.3 m x 23.7 m world UV (gcd(173,237)=1; +0 ALU over 23.0m square via float2 invPeriod!)
float2 mwUV = positionWS.xz * float2(0.05780347, 0.04219409)
            + float2(positionWS.y * 0.017, (positionWS.x - positionWS.z) * 0.009);
half4 mw = SAMPLE_TEXTURE2D(_BranchMacroWashMap, sampler_BranchMacroWashMap, mwUV);

// .R Warm/Cool Temperature Drift (effective <= +/-1.5% per RGB channel max; <= +/-0.8% Band B walls!)
half3 warmCool = lerp(half3(0.95h, 0.98h, 1.05h), half3(1.05h, 1.01h, 0.95h), mw.r);
albedo *= lerp(1.0h, warmCool, min(_MacroHueStrength, 0.25h)); // 0.15..0.25 -> +/-0.75%..+/-1.25% RGB

// .G Low-Freq Value Clouding: Inspector value = exact +/- swing!
// Walls: 0.04..0.06 (+/-4..6%); Broad Ground/Roofs: 0.06..0.08 (+/-6..8%); Hard Clamp <= 0.08!
albedo = saturate(albedo * (1.0h + (mw.g - 0.5h) * 2.0h * min(_MacroWashStrength, 0.08h)));

// .B Unified Organic Mask -> drives _ANTI_TILE_DUAL phase, h_stone soil clear, peel & puddle breakup!
// .A Macro Roughness Drift: 0.02..0.04 (+/-0.02..0.04), STRICTLY BEFORE _DielectricMinRoughness (0.86) clamp!
roughness = saturate(roughness + (mw.a - 0.5h) * 2.0h * min(_MacroRoughnessStrength, 0.04h));
roughness = max(roughness, lerp(_DielectricMinRoughness, 0.14h, wetFactor)); // Anti-Bronze DMR lock!
```

4. **Organic Height-Masked Transitions (`h_stone` & `Col.R` Hard Peel):** Never use soft linear vertex-color cross-fades (causes plastic mud smears!). Pack cobble/flagstone height `h_stone` into `BC.a` (`alphaSource=FromInput, alphaIsTransparency=false` -> **`+0.000 MB` VRAM inside `ASTC 6×6`!**) so dirt creeps into sunken mortar joints first with a crisp `6 cm` `dustRim`. For plaster peeling over brick/CHB, bias `Col.R` by `macroWash.b` with a tight step + `_PeelLipColor`, enforcing **`0.00%` `_PeelMap_ST` scale parity** against standalone masonry!
5. **`highp float2` Precision Guard (`C7` — Adreno/Mali Stairstep Proof):** Android `half` (`fp16`, 10-bit mantissa) degrades to **`16.0` texels/ULP at `UV = 16.0` (`~32 m` from origin)** and **`32.0` texels/ULP at `UV = 32.0` (`~64 m`)**, causing diagonal stairstepping on phones that **never reproduces on Windows DX11/12**! Lock `positionWS`, `surfUV`, `mwUV`, `rowId`, `uShift`, `dx`, `dy`, `peelUV`, and `BranchComputeWorldMacroNoise`'s `scale` parameter (`BranchCommon.hlsl:L104` V9+ polish: `half scale -> float scale`) strictly to **`float` / `float2` / `float3`**! Only returned texture values use `half`.

### 2.3 Mobile GPU Shader Cost Matrix & Hard Bans (`C5` PSO & TBDR Budget)

Live `SH_Env_StylizedLit.shader` carries `9` `shader_feature_local` keywords with mutually exclusive `(_ANTI_TILE_DUAL, _ANTI_TILE_STRIP)` and `(_WORLD_UV_GROUND, _WORLD_UV_WALL)` pairs -> **`<= 7` active combos -> `14–18` `StylizedLit` PSOs -> `47–58 <= 60` total shipped map PSOs**, `CB = 1` SRP Batcher across all 5 passes, **`0 / 0 / 0` Depth/Opaque/DBuffer reads**, and **`<= 2` active texture layers**!

| Anti-Tiling Technique | Extra Taps (`BC+N+ORM`) | Extra ALU | `SampleGrad` Required? | Mobile TBDR Verdict | VRAM Delta | PSO Impact | Approved Usage |
|---|---:|---:|---|---|---|---|---|
| **Authoring-Time Leveling + `4`-Strip Atlas** | **`+0`** | **`+0`** | No | **FREE (100% Mandatory)** | `+0.00 MB` | `+0` | **100% of repeating tiles** |
| **Coprime `17.3×23.7 m` `_BranchMacroWashMap`** | `+1` *(cached `512²`)* | `+7` | No | **EXCELLENT** | **`+0.150 MB`** *(map total)* | `+0` | **100% of env shaders** |
| **`_ANTI_TILE_STRIP` (V9+ `mirrorSign`)** | **`+0`** (`3` total) | `+14` | **Yes (pre-jump!)** | **EXCELLENT** | `+0.00 MB` | Included | **All directional courses/planks/*yero*/*teja*** |
| **`_ANTI_TILE_DUAL` (`<=24 m` / `>24 m`)** | **`+3` (`<=24 m`) / `+0` (`>24 m`)** | `+22` / `+4` | **Yes (6-phase `floor`!)** | **APPROVED (LOD-capped)** | `+0.00 MB` | Included | **Isotropic surfaces `> 10 m` unbroken** |
| **`_LAYER_BLEND` (`Col.R` + `h_stone`)** | `+3` *(only masked)* | `+10` | No | **APPROVED (`<= 2` layers)** | Shared mat | Included | **Peeling plaster, cobble-to-dirt, tarmac patches** |
| **`Texture2DArray` Wang Tiles (`8–16` slices)** | **`+0`** (`3` total) | `+16` | **Yes (cell jumps!)** | **CONDITIONAL (Dedicated Shader ONLY!)** | **`+1.78–2.10 MB`** | **BAN in `StylizedLit`! (`1–2` separate PSOs)** | **ONLY rare `> 400 m²` hero plaza if `<= 16.50 MB` fits!** |
| **Full 3-Tap Hex-Tiling (`Mikkelsen 2022`)** | **`+6` (`9` total!)** | `+55–85` | **Yes (`3×` grads)** | **HARD BAN ON MOBILE!** | `+0.00 MB` | **BANNED (`2×` PSO blowup)** | **PC/High inactive reference only (`BranchCommon.hlsl`)** |
| **Shader Texture Bombing (`4–9` cell)** | **`+12–27`!** | `+65–130` | **Yes** | **HARD BAN ON MOBILE!** | `+0.15 MB` | **BANNED** | **Offline stamping / sparse `SH_Env_MeshDecal` only** |

### 2.4 The 7 Fatal Anti-Pattern Failure Modes

1. **Naive Dual-UV `lerp(..., 0.5)` -> `-29.3%` Contrast Collapse & Ghosting:** $\sigma_{\text{blend}} = \sigma\sqrt{w^2 + (1-w)^2} = 0.707\,\sigma$ at `w = 0.5`, plus uncorrelated normal XY cancellation. **Fix:** Steep squared weight in `[0.42, 0.58]` (+ luminance trough bias) + `90°` normal counter-rotation!
2. **Rotated Anti-Tiling on Directional Surfaces -> "Drunk Architecture":** Rotating brick, CHB, *teja*, *yero*, or planks turns courses vertical. **Fix:** Strict Binary Isotropy Gate -> directional surfaces lock strictly to `_ANTI_TILE_STRIP`.
3. **6-Layer Shader Soup -> VALORANT Clarity Death:** Noisy Band B backdrops (`HF_lap > 0.04`) camouflage `1.30 m` heroes and stall mobile TBDR. **Fix:** Max `<= 2` layers, `_MacroWashStrength <= 0.06` on walls, `70%` quiet planes.
4. **Missing or Branched `SampleGrad` -> 1-Pixel Mip-Pop Seam Grid & Mali `NaN`:** Calling `SAMPLE_TEXTURE2D` across `floor()` jumps or computing `ddx()` inside `if (...)` paints flickering dark lines. **Fix:** Unconditional pre-branch `ddx(baseUV)`/`ddy(baseUV)` -> `SAMPLE_TEXTURE2D_GRAD`.
5. **`half2` (`fp16`) World UVs -> Mobile Stairstepping Past `32 m`:** Invisible on Windows Editor, broken on Adreno/Mali. **Fix:** Strict `highp float`/`float2` world/UV/hash/grad paths (`C7`).
6. **Mirrored UVs Without `nTS.x *= mirrorSign` -> Inside-Out Sunlight:** Half of mirrored courses light backwards (`C2`). **Fix:** Negate `dx.x`, `dy.x`, and `nTS.x` on U-mirrored courses!
7. **Constructive Phase Lock (`T_tex == T_bay`) & Peel Scale Clash:** `2.0 m` tile on `4.0 m` bay beats `10×` louder; mismatched `_PeelMap_ST` exposes giant bricks under plaster. **Fix:** Coprime periods + **`0.00%` `_PeelMap_ST` parity**.

### 2.5 Decision Flowchart & Reconciled 20-Surface Mobile Preset Table (`C1–C8` Applied!)

```mermaid
flowchart TD
    A["START: New Repeating Texture"] --> B["MANDATORY AUTHORING GATE (0 ALU): sigma_4x4 <= 0.022-0.025, delta_mu <= 0.028, ZERO Hero Landmarks, Toroidal L* Leveling + Guided Filter"]
    B --> C{"Directional courses, grain, corrugations, or wind ripples?"}
    C -- "YES (Directional)" --> D{"Huge unobstructed plaza > 400 m2 viewed from elevation?"}
    D -- "YES (Rare)" --> E["Dedicated 1-2 PSO Texture2DArray Wang Shader ONLY if <= 16.50 MB ASTC fits (NEVER add keyword to StylizedLit!); else Strip + h_stone"]
    D -- "NO (95% Walls/Roofs/Planks)" --> F["LOCK _ANTI_TILE_STRIP (1 Tap + V9 mirrorSign + Lum-Only Jitter <= 0.06, quantU != 1) + 17.3x23.7m Wash; 4-Strip Atlas -> courses=4/4k + 4/8px ASTC Guards"]
    C -- "NO (Isotropic)" --> G{"Spans > 10 m unbroken in player sightlines?"}
    G -- "NO (< 10 m Props/Trim)" --> H["1-Tap Standard UV + 17.3x23.7m MacroWash + RSUV Tint (0 Extra Taps)"]
    G -- "YES (> 10 m Walls/Roads/Earth)" --> I["LOCK _ANTI_TILE_DUAL (macroWash.b 6-Phase + Pre-Branch SampleGrad + 90deg Normal Rot, +3 Taps <= 24m -> +0 > 24m) + 17.3x23.7m Wash"]
    F --> J{"Needs Organic 2nd Material (Peel / Soil / Patch)?"}
    I --> J
    E --> J
    J -- "YES" --> K["Add _LAYER_BLEND + Col.R + h_stone/macroWash.b + PeelLip (0.00% _PeelMap_ST Clash, <= 2 Layers)"]
    J -- "NO" --> L["Add Causal Col.G (0..0.55m Damp) + Sparse SH_Env_MeshDecal (VC-5 White)"]
    K --> L
    L --> M["FINAL GATE: highp float2 UVs, 256-512 px/m (<= 1.5x Parity), _WORLD_UV_GROUND <= 25deg Slope, Ch. 04 AU-01..AU-10 PASS"]
```

| # | Surface Material | Isotropy | Tile Period (`T_tile`) | Shipped Res & `px/m` *(All `256–512`!)* | UV Mode *(`Ground <= 25°`)* | Canonical Anti-Tile Mode | Reconciled Params (`* 2.0h` Macro Formula!) | Organic Breakup Layer |
|---:|---|---|---:|---|---|---|---|---|
| 1 | **Smooth Colonial Plaster (*Enlucido*)** | Isotropic | `2.17 m` *(coprime!)* | `1024²` (`472`) | `_WORLD_UV_WALL` | **`_ANTI_TILE_DUAL`** | `Wash 0.05`, `Hue 0.16`, `Rough 0.03` | `Col.R` Hard Peel + `_PeelLipColor`, `RSUV` |
| 2 | **Rough Trowel Stucco / *Palitada*** | Isotropic | `2.08 m` *(coprime!)* | `1024²` (`492`) | `_WORLD_UV_WALL` | **`_ANTI_TILE_DUAL`** | `Wash 0.06`, `Hue 0.18`, `Rough 0.03` | `Col.R` Brick/CHB Peel, `Col.G` Rising Damp |
| 3 | **Kiln Red Brick (*Ladrillo* `24×9 cm`)** | Directional | `2.00 m` (`8.3×8` *(crop 8×8 @ `2.0m`)*) | `1024²` (`512`) | `_WORLD_UV_WALL` | **`_ANTI_TILE_STRIP`** | `courses=8, quantU=8, mir=1, jit=0.04, Wash 0.05` | `Col.R` Lime Patch, `Col.G` Base Damp |
| 4 | **PH *Guadalupe Tuff* Adobe (`40×20 cm`)** | Directional | `2.00 m` (`5×10`) | `1024²` (`512`) | `_WORLD_UV_WALL` | **`_ANTI_TILE_STRIP`** | `courses=10, quantU=5, mir=1, jit=0.05, Wash 0.06` | `Col.G` *Lumot* Moss (`0..0.55 m`) |
| 5 | **PH CHB Hollow Block (`40×20 cm`)** *(C8a)* | Directional | **`2.00 m`** (`5×10`) *(or `1.60 m` @ `512²`)* | `1024²` (`512`) / `512²` (`320`) | `_WORLD_UV_WALL` | **`_ANTI_TILE_STRIP`** | `courses=10, quantU=5, mir=1, jit=0.04, Wash 0.05` | `Col.R` Half-*Palitada*, `0` baked blotches |
| 6 | **Precast Concrete (`120×240 cm`)** | Directional | `2.40 m` | `1024²` (`427`) | `_WORLD_UV_WALL` | **`_ANTI_TILE_STRIP`** | `courses=2, quantU=2, mir=0, jit=0.03, Wash 0.05` | `Rough 0.03` pre-DMR, `Col.G` Grime |
| 7 | **Board-Formed Concrete (`4`-Strip Atlas)** *(C4)* | Directional | `2.40 m` (`16` lifts) | `1024²` (`427`) | `_WORLD_UV_WALL` | **`_ANTI_TILE_STRIP`** | **`courses=8` (`4k`!)**, `quantU=0, mir=1, jit=0.04` | `4`-Strip Atlas (`8 px` guards) + `Wash 0.06` |
| 8 | **LRT Viaduct Pier Concrete (`240×120`)** | Directional | `2.40 m` | `1024²` (`427`) | `_WORLD_UV_WALL` | **`_ANTI_TILE_STRIP`** | `courses=2, quantU=2, mir=1, jit=0.04, Wash 0.06` | `3`-Zone `Col.G` Soot/Scupper + `MeshDecal` |
| 9 | **Cracked Sidewalk Slabs (`2.4–3.0 m`)** *(C3)* | Directional | `2.40 m` | `1024²` (`427`) | `_WORLD_UV_GROUND` | **`_ANTI_TILE_STRIP`** | `courses=1`, **`quantU=2` (or `0` — NEVER `1`!)**, `mir=1, jit=0.04` | `Wash 0.06`, `Col.B` Puddles, `MeshDecal` Cracks |
| 10 | **Dressed Limestone Ashlar** | Directional | `2.00 m` | `1024²` (`512`) | `_WORLD_UV_WALL` | **`_ANTI_TILE_STRIP`** | `courses=8, quantU=8, mir=1, jit=0.05, Wash 0.05` | `Hue 0.16`, `Col.G` Base Damp |
| 11 | ***Piedra China* Flagstones (`40×57 cm`)** | Directional | `2.00 m` (`5×3.5`) | `1024²` (`512`) | `_WORLD_UV_GROUND` | **`_ANTI_TILE_STRIP`** *(or Ded. Wang)* | `courses=5, quantU=4, mir=1, jit=0.04, Wash 0.06` | **`BC.a = h_stone` Inverted Soil Blend + `6 cm` `dustRim`** |
| 12 | **Terracotta *Teja* Barrel Roof (`4`-Strip)** *(C4)* | Directional | `2.00 m` | `1024²` (`512`) | Mesh `UV0` *(eave-locked)* | **`_ANTI_TILE_STRIP`** | **`courses=4` (`4k`!)**, `quantU=8, mir=0, jit=0.05` | `4`-Strip Kiln Atlas (`8 px` guards) + `Col.G` Moss |
| 13 | **Corrugated GI *Yero* (`4`-Strip, `7.6 cm`)** *(C4, C8a)* | Directional | **`1.82 m`** (`24` waves) | **`512²` (`281`)** *(or `2.13 m` @ `1024²`)* | Mesh `UV0` *(slope-locked)* | **`_ANTI_TILE_STRIP`** | **`courses=4` (`4k`!)**, `quantU=24, mir=0, jit=0.05` | `4`-Strip Clean/Chalk/Rust Atlas (`4/8 px` guards) |
| 14 | **Milled Wood Planks / Deck (`4`-Strip)** *(C4)* | Directional | `2.00 m` (`8` planks) | `1024²` (`512`) | Mesh `UV0` *(grain-locked)* | **`_ANTI_TILE_STRIP`** | **`courses=8` (`4k`!)**, `quantU=0, mir=1, jit=0.05` | `4`-Strip Variant Atlas (`8 px` guards) + `Col.R` Peel |
| 15 | **Subway (`20×10`) & *Machuca* (`20×20`) Tile** *(C8a)* | Directional | `1.00–1.20 m` | **`512²` (`427–512`)** *(-75% VRAM!)* | Mesh `UV0` *(room-locked)* | **Authoring Flat + `MacroWash`** *(0 strip warp on mosaic!)* | `Wash 0.04`, `Rough 0.03` | `Col.G` Scuff + `SH_Env_MeshDecal` Cracks |
| 16 | **Fresh & Aged Cracked Asphalt** | Isotropic | `2.08 m` *(coprime!)* | `1024²` (`492`) | `_WORLD_UV_GROUND` | **`_ANTI_TILE_DUAL`** | `Wash 0.07`, `Rough 0.04` pre-DMR | `Col.R` Patch, `Col.B` Puddles, `MeshDecal` Tar |
| 17 | **Compacted Manila Dirt & Dust** | Isotropic | `2.60 m` *(coprime!)* | `1024²` (`394`) / `512²` (`197`) | `_WORLD_UV_GROUND` | **`_ANTI_TILE_DUAL`** | `Wash 0.08`, `Hue 0.20`, `Rough 0.04` | `Col.R` `h_stone` Cobbles, `Col.B` Mud Puddles |
| 18 | **Wind-Rippled Beach Sand** | Directional | `2.40 m` | `1024²` (`427`) | `_WORLD_UV_GROUND` | **`_ANTI_TILE_STRIP`** *(wind-locked)* | `courses=6, quantU=0, mir=0, jit=0.03, Wash 0.06` | `Col.B` Wet Swash Strip |
| 19 | **Sticky Wet Mud & Loose Gravel** | Isotropic | `2.00 m` | `1024²` (`512`) / `512²` (`256`) | `_WORLD_UV_GROUND` | **`_ANTI_TILE_DUAL`** | `Wash 0.08`, `Rough 0.04` pre-DMR | `Col.B` Standing Water, `h_stone` Borders |
| 20 | **Stratified Cliff Basalt / Slate** | Directional | `3.20 m` | `1024²` (`320`) | `_WORLD_UV_WALL` / `UV0` | **`_ANTI_TILE_STRIP`** *(bedding-locked)* | `courses=4, quantU=0, mir=1, jit=0.04, Wash 0.07` | `Hue 0.20`, `Col.G` Top Moss Cap |

*(Texel Parity Rule: Standard maps running `1024²` @ `4.0 m` or `512²` @ `2.0 m` target **`256 px/m`** (`180–340 px/m` band); hero-wall maps running `1024²` @ `2.0–2.4 m` target **`427–512 px/m`** — in EVERY case, lock adjacent combat surfaces within **`<= 1.50×`** parity!)*

---

## Part 3 — Destroying Too-Perfect 3D Shapes, Modular Grid Lock & Uncanny Placement

### 3.1 Architectural Anti-Repetition & Grid Destruction (Macro Level)

1. **Fibonacci / Sturmian Aperiodic Bay Cadence (`4–5.5×` FFT Peak Suppression):** Never build `4-4-4-4-4 m` streetwalls! Mix `4 m / 3 m / 2 m / 1 m` bay widths (`[4, 2, 4, 3, 4, 2, 3, 4, 3, 2, ...]`) paired with the **Variant Triad (`58% _A_Clean`, `29% _B_Imperfect`, `13% _C_Unfinished`, never `_C` twice within `16 m`, `0` runs of `>= 3` identical meshes!)**.
2. **Parcel Push/Pull Setbacks (`±15–60 cm` Every `5–11 m`):** Divide every streetwall into independent ownership parcels (`5–10 m` wide) stepping **`±15–60 cm` in plan** with solid beveled return cheeks (`0` collinear runs **`>= 12.0 m`** with `Δdepth < 0.08 m`!).
3. **Syncopated Skylines & Cornice Staggers:** Pair subtle intra-building cornice micro-staggers (`±40–120 mm` on `_B_Imperfect` bays) with bold parcel roofline steps (**`±0.35–1.80 m`**, `0` flat skylines **`>= 16.0 m`** with `ΔroofY < 0.15 m`!), alternating `Flat Parapet` / `Yero Shed 12°` / `Teja Gable 32°` / `Stepped Baroque` in a **`Tall (10–14 m) — Medium (6.5–9 m) — Low (3.6–5 m) — Sky Gap (2–5 m)`** cadence!
4. **8 Physical `60/40` Off-Center Seam Breakers (`>= 80%` of Visible Joints Bridged!):** Cross vertical modular joints off-center (`60/40`) with: (1) rainwater downspouts (*tubo*), (2) stepped stone quoins/pilasters, (3) electrical conduits & Meralco meters, (4) crooked shop awnings, (5) Band C climbing vines, (6) feathered *palitada* repair patches, (7) steel fire escapes/ladders in dead corners, and (8) protruding drainage scuppers.
5. **4-Sided Asymmetric Props & Combinatorial Socket Reuse (`13` Meshes -> `108` Unique Facades):** Author every crate, boulder, planter, sack stack, and barrier with **4 distinct visual faces (`0° / 90° / 180° / 270°`)** so rotation never reads as cloning! Assemble facades via `3` base shells × `3` window/balcony sockets × `4` roof caps × `3` awning/trim attachments (`13` meshes -> `108` combos!). Seed deterministic per-instance micro-entropy: **`|Δyaw| >= 18°`** between sibling instances within `6 m`, **`±0.8°–2.5°` tilt** (strictly sinking bases **`-4..12 mm`** so zero corners ever float!), and `±2–5%` non-hero scale jitter.

### 3.2 Breaking CAD Perfection at the Meso Level & 6 Material Fracture Grammars

1. **Variable Causal Bevels (`Blender 5.3.1` Lock):** Ban BOTH razor `90.0°` cubes (`f_unbeveled_sharp > 0.25`) AND uniform robotic chamfers (`CV_bevel < 0.04`)! Drive variable chamfer width along vertical corners via `obj.data.attributes["bevel_weight_edge"]` + **`MITER_ARC` + `bev.face_strength_mode = "FSTR_AFFECTED"` + `WeightedNormal(keep_sharp=False)`** (keep planar faces `top_face_nz >= 0.995`!), matching material hardness: **`22–42 mm` plaster, `14–28 mm` stone, `12–22 mm` poured concrete, `8–18 mm` wood, `4–10 mm` cast steel** (making steel edges `2–4×` sharper than stone sells material contrast instantly!).
2. **Seam-Locked Organic Warps, Twin Deltas & Gravity Sags:** Break parallel twin pilasters/piers with **`±2–5 cm` thickness deltas**, give long spans parabolic gravity sags (**`L/180–L/70`**, `25–70 mm` mid-span dip on eaves/awnings/rafters), and apply `12–35 mm` mid-bay wall bow strictly via **`v3_arch_lib` seam-locked sinusoidal envelopes** returning to **`0.000 m` at `X = 0` and `X = W`** (**HARD BAN on `3×3×3 KEY_BSPLINE` lattices on modular bays** — causes cracked corner seams!).
3. **Broken Occupancy Symmetry:** Never pose paired windows/shutters symmetrically! Lock paired *persianas*/shutters to asymmetric human states (**`28°` vs `7°` ajar**, `|Δθ| >= 15°`), droop worn awnings `3°–5.5°` toward one rusty bracket, offset AC condensers off-center with refrigerant pipes dog-legging `90°` *around* structural beams into Band A drip splash zones, and segment curbs into `0.80–1.20 m` blocks settled **`±8–28 mm` / `±1.0°–3.0°`**!
4. **6 Material-Specific 3D Fracture Grammars (Ban Generic Blobby Wear!):**

| Material Family | Physical Fracture Mechanism | Signature 3D Silhouette & Dimensional Lock | BANNED Uncanny Tell |
|---|---|---|---|
| **1. Stone** *(Adobe, Ashlar, Basalt)* | Brittle crystalline cleavage along bedding planes | Sharp terraced chips (`14–28 mm`), planar conchoidal bites (`Multi-Plane Scrape 95°–120°`), flat `20–45°` undercut overhangs, `5–9` planar facets tilted `8–18°` to sun | Melted lumpy "potato rocks" |
| **2. Plaster / Stucco** *(Palitada)* | Layered moisture/impact delamination (`Y <= 1.25 m`) | **2-layer geometry:** Soft scalloped outer peel lip (**`12–22 mm` thick**, `22–42 mm` soft bevel) over **`2–4` recessed (`-15..35 mm`) staggered bricks/CHB** with raked mortar | Paper-thin decal holes or sharp metallic chips |
| **3. Wood** *(Posts, Planks, Shutters)* | Anisotropic fibrous moisture shrinkage | Transverse cupping (`3–8 mm`), longitudinal bow (`10–30 mm / 3 m`), end twist (`1–3°`), **`3:1–6:1` grain-aligned** edge chips & V-split end checks, `4–10 mm` staggered butt gaps | Razor-flat glued planks or cross-grain stone cracks |
| **4. Thin Sheet Metal** *(Yero, Ducts)* | Ductile buckling & elastic springback | `76 mm` pitch × `19 mm` waves + crushed concave dent pockets (`20–45 mm`) ringed by **pinched sharp crease rims**, `10–35 mm` upward-curled eave corners, `2–5 mm` solidified hem | Low-poly `25 cm` accordion folds or zero-thickness planes |
| **5. Concrete & Cast Metal** *(Buhos, Iron)* | Concrete tensile rebar spall · Cast high-modulus rigidity | Concrete (`12–22 mm` bevel): **`4–12 mm` proud formwork pour lips every `1.22 m`**, `15–25 mm` tie-rod cones, angular spalls exposing **`Ø18–26 mm` bent *abang* rebar** (`3–15°`). Cast Steel: crisp `4–10 mm` bevel + `2–4 mm` parting seams | Soft `35 mm` clay bevels on cast iron; smooth featureless piers |
| **6. Soft Cloth, Sacks & *Trapal*** | Gravity slump & 7-fold tensile anchoring | Sacks: pear slump (**`60–65%` mass in lower half**, `+15–28%` base bulge, `25–55 mm` floor roll, `30–60 mm` stack saddle, `7–11` cinched pleats). Canvas: `5–10%` catenary. PE *Trapal*: crisp origami facets radiating from grommets! | Sinusoidal "spaghetti" ripples or floating weightless sacks |

### 3.3 World Dressing: Desire-Path Clustering (`R = 0.45–0.85`) vs. Uniform Grids

Measure spatial organicity via the **Donnelly (1978) Edge-Corrected Clark-Evans Index ($R = \bar{r}_{\text{obs}} / \bar{r}_{E,\text{Donnelly}}$)**:
- **`R > 1.35` (HARD FAIL — Soldier Grid / "Intern Even Spacing"):** Banned for ALL props, trees, planters, crates, barrels, debris, and market clutter! *(Civic streetlights along a formal boulevard are the lone exception — still disrupt with 1 leaning pole `1.8°`, 1 dead bulb, and varied catenary spans!)*
- **`R = 1.08–1.28` (Blue-Noise / Poisson-Disk):** Use **ONLY for passive abiotic scatter** (fallen leaves, gravel pebbles, sidewalk joint weeds) where physical repulsion applies — NEVER for human street props!
- **`R = 0.45–0.85` (MANDATORY Urban Standard — Leeward Desire-Path Clustering):** Sweep clean unobstructed human walkways (**`>= 3.20 m` primary lane, `>= 1.40 m` sidewalk**), pushing props strictly into the **5 Leeward Eddies** (parcel setback re-entrant corners, under stair soffits, *sari-sari* delivery flanks, utility pole/downspout bases, dead-end alley shoulders — NEVER inside active `< 1.40 m` peek arcs!).
- **Rule of Odds (`3`s & `5`s) + `1 : 0.5 : 0.2` Triangular Silhouettes:** Ban isolated singletons (`<= 15%` orphan props `> 3.0 m` from any neighbor) and `50/50` mirror pairs. Cluster `1` large anchor (`3°–9°` yaw) + `1` overlapping medium (`22°–48°` yaw) + `1–3` Band A small accents (`Y <= 0.45 m`), preserving **`70%` breathable negative space**!

### 3.4 The Sacred Combat Collision Firewall (`1.30 m` Deadlock OTS Precision Locks)

**Uncontrolled art imperfection breaks competitive gameplay** (`BranchWeaponConvergence` Red-X phantom shots, stair airborne spread spikes, OTS periscopes, `8.0 m/s` slide snags). Enforce this hard architectural firewall on 100% of playable geometry:

| Playable Element | Visual Art Geometry (`LOD0`) | Sacred Runtime Collision (`Layer 0 / 11 / 16`) | Hard Tolerance Lock |
|---|---|---|---|
| **Stair Treads & Flights** | `6–12 mm` urban / `14–25 mm` colonial concave worn treads, stone edge chips | Continuous smooth **`<= 29.0°`** ramp prism (`Layer 0 + 16`) extended `-2 cm` into floor + `45°` inner-rail clippers | `0` stair steps in collider; slope strictly **`<= 29.0°`** |
| **Bridge Ramps & Plates** | Unique diagonal master fault (`25–65°`), 3-way Y-forks (`105–150°`), dead-end hairlines (`1.2–2.0 cm`), `12 cm` silver rim, `0` interior collars | Convex `UCX_*` perimeter frustum ramp strictly **`<= 16.0°`** (**`15.9°`** canonical, `0.421 m` run), **100% sealed flat top** bridging cracks | Slope strictly **`<= 16.0°`**; cracks bridged flush on `Layer 0` |
| **Doorways & Chokes** | Proud lintels (`+60–110 mm`), recessed reveals (`120–350 mm`), uneven jambs | Doorways **`2.00–2.40 m W × >= 2.60 m H`**; chokes **`2.80–3.20 m W × 2.85–3.15 m H`**; **`30°–45°` splayed `Layer 11` jambs** | `0` moldings inside `W_clear`; splayed `Layer 11` mandatory |
| **Band B Peek Corners (`Y = 0.70–2.10 m`)** | Variable `14–32 mm` chamfer; subtle outer chips ONLY within `<= 35 mm` | Clean plumb vertical `Layer 0` edge matching visual silhouette within **`±35 mm`** across full Band B | **HARD CEILING `<= 35 mm`** visual-to-collider delta! |
| **Crouch & Full Cover** | Crouch variable rim bevels (`±10 mm`); Full cover jagged coping strictly **upward (`2.45–2.80 m`)** | Crouch flat at **`0.850 m`** (`0.84–0.86 m` visual); Full **`>= 2.45 m`** everywhere. **HARD BAN `0.95–2.35 m`** (audit BOTH sides on curbs!) | **`0` cover tops in `0.95–2.35 m`** (`0` Red-X / OTS periscope!) |
| **Headroom & Heaven Decks** | Crooked eaves, hanging wires, *abang* rebar, staggered parapets strictly above `3.05 m` | **`>= 3.05 m`** plumb headroom everywhere; **`0.42 m` solid closed Heaven decks** (`downTris > 0`); `>= 6–8 mm` coplanar separation (`Hell Y_max <= 3.40 m`) | `0` headroom `< 3.05 m`; `0.000 m` coplanar overlap BANNED |
| **Street Poles & Bollards** | `0.8°–2.2°` lean, crooked brackets, white-VC (`VC-5`) flyers, catenary cables | **`100%` `Layer 0` smooth `CapsuleCollider` (`r = 0.10–0.14 m`) ONLY** — **100% BANNED on `Layer 11` CameraCollision**; `>= 1.40 m` off peek arcs | Never `BoxCollider`; NEVER `Layer 11` on poles (`Ø <= 0.28 m`) |
| **Curbs & Modular Seams** | `±8–28 mm` (`1–3°`) settled curbs, wheel ruts, mid-bay bow (`12–35 mm`) | Razor-flat `Layer 0` floors (`<= 0.18 m` ramped curbs); modular snap borders locked strictly to **`0.000 m`** (`v3_arch_lib`) | Seam delta **`0.000 m`** (`0` `KEY_BSPLINE` seam cracks!) |

---

## Part 4 — Automated "Anti-Uncanny & Anti-Slop" QA Detectors & 29-Metric Scorecard (`AU-01..AU-29`)

### 4.1 The 4 Production QA Auditors (Zero-Subjectivity Enforcement)

All 4 drop-in production scripts (complete source archived in [04_automated_uncanny_qa.md](file:///C:/Users/Jnorlynne/.gemini/antigravity/brain/961b35e5-dbb6-41bc-8dfd-0050e695f93e/scratch/uncanny_bible/04_automated_uncanny_qa.md)) run deterministically across Gates 2–5 with zero GPU/OpenCV/SciPy overhead and full `7.71 GB` laptop RAM safety:

1. **Tool 1 — 2D Texture Anti-Repetition & Multi-Distance Contact Sheet (`audit_texture_anti_repetition.py`, Gate 2 & Gate 3):**
   - **Deps & Invocation:** `numpy` + `Pillow` ONLY (`0` Blender/Unity runtime deps):
     ```powershell
     python audit_texture_anti_repetition.py "SourceArt\<MAP>\Textures_Final" --mode auto --tile-meters 4.0 --out-dir "QA\<MAP>\TexSheets"
     ```
   - **What It Proves:** Solves unwindowed periodic-comb infinity via Hann-windowed `4×4` lattice harmonic peak **`R_fft`** & fundamental energy share **`E_fund`**, plus $1/f^\beta$-whitened ring anisotropy **`R_fft_aniso`** (whitelisting strict `±7°` cardinal axes on `directional_structured` brick/plank/*yero* while still gating diagonal bias `B_diag` & macro fundamental!), circular **`ACF_max_off`** at full + `Mip 3` (`25–40 m`), **4-phase half-cell shift-invariant** `4×4`/`8×8` macro checks across Linear Luminance, OKLab Chroma, Roughness, and Normal slopes, unbiased 1st/2nd-order seam energy **`E_seam_1/2`** + `8 px` strip **`NCC_ratio`**, AND generates a **`2048 × 1280` 1-Glance Contact Sheet** (`BoxFilter` + `Aniso 4` perspective views at `2 / 8 / 20 / 40 m` + `σ = 10 px` Squint Strip!).

2. **Tool 2 — Single-Mesh CAD Perfection Auditor (`audit_mesh_cad_perfection.py`, Gate 3 Blender `5.3.1`):**
   - **API & Invocation:** Uses `obj.data.attributes.get("bevel_weight_edge")` + evaluated `bmesh` + `KDTree` (`bm.free()` & `obj_eval.to_mesh_clear()` in `finally:` for `7.71 GB` RAM safety!):
     ```powershell
     blender --background asset.blend --threads 4 --python audit_mesh_cad_perfection.py -- --asset-class auto --report cad_audit.json
     ```
   - **What It Proves:** Length-weighted dihedral histogram (`f_90deg`, `f_unbeveled_sharp`), evaluated bevel-strip width variation (`CV_bevel`), area-weighted PCA + 6-plane `KDTree` bilateral symmetry (`S_sym`), and **10-slice PCA non-tapered straight-cylinder detector** (`CV_r`, `T_taper`, `L_bend`) catching broomstick trunks/pillars on organic assets!

3. **Tool 3 — World Layout, Skyline, Clone & Spatial Distribution Auditor (`UncannyWorldLayoutAuditor.cs`, Gate 4 & Gate 5):**
   - **Placement & MenuItem:** `Assets/_Project/Scripts/Editor/UncannyWorldLayoutAuditor.cs` -> **`Tools/QA/Gate 5 - Audit Anti-Uncanny Layout & Props`** (Pure ASCII, Unity 6 `FindObjectsByType`, `#if UNITY_EDITOR`).
   - **What It Proves:** Clusters aligned facade bays (`<= 8°`, gap `<= 0.40 m`) to catch `>= 3` identical consecutive bays, `>= 12.0 m` collinear fronts (`Δdepth < 0.08 m`), `>= 16.0 m` flat skylines (`ΔroofY < 0.15 m`), and **Double-Grid Phase Lock** (`T_bay / T_tex ∈ {0.5, 1, 2, 3} ±6%` without anti-tile!). Computes 2D Convex-Hull **Donnelly (1978) Edge-Corrected Clark-Evans (`R`, `Z`)** + 1D sidewalk `CV_nn`, **all 4 circular yaw detectors** (adjacent `< 6 m` clones with `|Δyaw| < 5°`, 18-bin `H_yaw_norm`, multi-harmonic `R1/R2/R4` catching `90°`/`180°` cardinal locks, and Rao's `U`), plus orphan showroom prop singletons (`> 3.0 m`).

4. **Tool 4 — Texel Density & UV Gravity Orientation Auditor (`TexelDensityAndUVGravityAuditor.cs`, Gate 4 & Gate 5):**
   - **Placement & MenuItem:** `Assets/_Project/Scripts/Editor/TexelDensityAndUVGravityAuditor.cs` -> **`Tools/QA/Gate 5 - Audit Texel Density & UV Gravity`**.
   - **Critical Unity 6 Lock:** Uses **`UnityEditor.MeshUtility.AcquireReadOnlyMeshData(mesh)`** so `100%` of **`m_IsReadable = 0`** static meshes audit cleanly with zero re-imports, reading actual shipped **Android `TextureImporter` max size** (`GetPlatformTextureSettings("Android")`), `_BaseMap_ST`, world-matrix triangle areas, adjacent combat-zone `R_TD` (`<= 1.50×`), anisotropic UV stretch, AND exact world-space Jacobian V-axis gravity dot product $\hat{\mathbf{B}}_v \cdot \hat{\mathbf{Y}}$ catching **`90°` sideways walls/drips** and **`180°` upside-down stains**!

### 4.2 Master 29-Metric Anti-Uncanny & Anti-Slop Gate Scorecard (`AU-01 .. AU-29`, Reconciled!)

| ID | Gate | Tool | Metric | PASS | WARN | FAIL (Hard Blocker) |
|---:|---|---|---|---|---|---|
| **`AU-01`** | G2 / G3 | `audit_texture` | `4×4` Hann Lattice Peak `R_fft` (`_BC` `Y_lin`) | `<= 9.0` | `9.0 – 14.0` | **`> 14.0`** *(or `E_fund > 0.22`)* |
| **`AU-02`** | G2 / G3 | `audit_texture` | `1/f`-Whitened Aniso Peak `R_fft_aniso` | `<= 14.0` *(off-axis on brick)* | `14.0 – 22.0` | **`> 22.0`** |
| **`AU-03`** | G2 / G3 | `audit_texture` | Internal Clone `ACF_max_off` (Full & `Mip 3`) | `<= 0.28` (`<= 0.35` Mip3) | `0.28 – 0.38` | **`> 0.38`** (`> 0.45` Mip3) |
| **`AU-04`** | G2 / G3 | `audit_texture` | **Phase-Invariant `σ_macro_4x4` & `8×8` (`_BC` `Y_lin`)** *(C8b)* | **`σ_4x4 <= 0.025`** *(calm `<= 0.022`, `Δμ <= 0.028`)* · `σ_8x8 <= 0.032` | `σ_4x4 0.025–0.032` | **`σ_4x4 > 0.032`** *or `max_cell_ΔL > 0.080`* |
| **`AU-05`** | G2 / G3 | `audit_texture` | Macro OKLab Chroma `σ_macro_C` (`a*, b*`) | `<= 0.018` | `0.018 – 0.026` | **`> 0.026`** |
| **`AU-06`** | G2 / G3 | `audit_texture` | Macro Roughness `σ_4x4_R` & Normal `σ_4x4_N` | `R <= 0.035` · `N <= 0.020` | `R <= 0.050` · `N <= 0.028` | **`R > 0.050`** *or* **`N > 0.028`** |
| **`AU-07`** | G2 / G3 | `audit_texture` | 1st & 2nd-Order Boundary Seam `E_seam_1 / 2` | **`0.78 – 1.22`** | `0.55–0.78` or `1.22–1.35` | **`> 1.35`** *(step)* or **`< 0.55`** *(blurred!)* |
| **`AU-08`** | G2 / G3 | `audit_texture` | `8 px` Wrap Strip `NCC_ratio` (`ΔNCC`) | `>= 0.72` (`ΔNCC <= 0.14`) | `0.55 – 0.72` | **`< 0.55`** *(clipped motif!)* |
| **`AU-09`** | G2 / G3 | `audit_texture` | Polar Diagonal Bias `B_diag` & Iso `A_dir` | `B_diag <= 1.75` · `A_dir <= 1.9` | `B_diag 1.75–2.3` | **`B_diag > 2.3`** *(or iso `A_dir > 2.5`)* |
| **`AU-10`** | G2 / G3 | `audit_texture` | `2/8/20/40 m` Contact Sheet Visual + Squint | Zero visible plaid/stripes | Mild faint rhythm | **Visible grid at `20 m` / `40 m`!** |
| **`AU-11`** | G3 | `audit_mesh_cad` | Unbeveled Razor Corners `f_unbeveled_sharp` / `f_90deg` | `<= 0.15` *(organic `f_90 <= 0.01`)* | `0.15 – 0.25` | **`> 0.25`** *(organic `f_90 > 0.03`)* |
| **`AU-12`** | G3 | `audit_mesh_cad` | Evaluated Bevel Width Variation `CV_bevel` | **`>= 0.06`** *(weathered/imperfect)* | `0.04 – 0.06` | **`< 0.04`** *(machined CAD chamfer)* |
| **`AU-13`** | G3 | `audit_mesh_cad` | PCA + `KDTree` Bilateral Symmetry `S_sym` | Organic `<= 0.55` · `_B/_C <= 0.75` | Organic `0.55–0.72` | **Organic `> 0.72`** · **`_B/_C > 0.85`** |
| **`AU-14`** | G3 | `audit_mesh_cad` | Organic 10-Slice CAD Cylinder Check | Fails `>= 1` (`CV_r/T_taper/L_bend`) | Borderline taper | **`CV_r < 0.045 & T < 0.08 & L_bend < 0.015`** |
| **`AU-15`** | G4 / G5 | `LayoutAuditor` | Identical Consecutive Bay Mesh Run | **`<= 2`** | — | **`>= 3` identical consecutive bays** |
| **`AU-16`** | G4 / G5 | `LayoutAuditor` | Collinear Front-Face Run (`Δdepth < 0.08 m`) | **`< 12.0 m`** | `10.0 – 12.0 m` | **`>= 12.0 m`** *(unbroken CAD straightedge)* |
| **`AU-17`** | G4 / G5 | `LayoutAuditor` | Flat Connected Skyline Run (`ΔroofY < 0.15 m`) | **`< 16.0 m`** | `13.0 – 16.0 m` | **`>= 16.0 m`** *(flat skyline)* |
| **`AU-18`** | G4 / G5 | `LayoutAuditor` | Donnelly Clark-Evans `R` (`Z_CE`) & 1D `CV_nn` | **`R = 0.45–0.85`** *(urban)* / `<= 1.25` · `CV_nn >= 0.25` | `R 1.25 – 1.35` | **`R > 1.35 & Z > 1.96`** *or* **`CV_nn < 0.18`** |
| **`AU-19`** | G4 / G5 | `LayoutAuditor` | Yaw Entropy `H_norm`, `R4`, Rao's `U`, Adjacent Clones, Orphans | `H >= 0.55`, `R4 <= 0.55`, `0` adj clones, `<= 15%` orphans | `H 0.45–0.55`, `15–25%` orphans | **`H < 0.45`**, **`R4 > 0.65`**, **`> 0` adj clones (`< 6 m, < 5°`)**, **`> 25%` orphans** |
| **`AU-20`** | G4 / G5 | `TexelAuditor` | Combat Arch Texel Density Band *(reconciled tier!)* | **`180–340 px/m`** *(`256` tier)* or **`340–512 px/m`** *(`512` tier)* | Within `±15%` of map tier | **`< 160 px/m`** *or* **`> 540 px/m`** *(waste/blur)* |
| **`AU-21`** | G4 / G5 | `TexelAuditor` | Adjacent Combat-Zone Texel Ratio `R_TD` (`<= 0.5 m` pad) | **`<= 1.35×`** | `1.35× – 1.50×` | **`> 1.50×`** *(sharp/blurry seam cliff!)* |
| **`AU-22`** | G4 / G5 | `TexelAuditor` | Anisotropic UV Stretch Ratio (`p90`) | `<= 1.65×` | `1.65× – 2.20×` | **`> 2.20×`** |
| **`AU-23`** | G4 / G5 | `TexelAuditor` | Wall UV Gravity (`90°` Sideways / `180°` Upside-Down Area) | **`< 2.0%`** | `2.0% – 5.0%` | **`> 5.0%`** *(sideways drips/bricks!)* |
| **`AU-24`** | G3 / G5 | `audit_mesh_cad` | **Planar Wall Normal Deviation & Non-Planar Quad Warp** | **`<= 0.5°` spread** · **`<= 0.3 mm` warp** *(ALL vertical & horizontal flat faces!)* | `0.5°–0.8°` · `0.3–0.5 mm` | **`> 0.8°` normal spread** *or* **`> 0.5 mm` warp** *(diagonal quad-slash!)* |
| **`AU-25`** | G3 / G5 | `audit_mesh_cad` | **Hero Curve Sagitta & Cylinder Radial Barrel Smoothness** | Sagitta **`<= 2.5 mm`** (`>=24–32` seg `Ø>=0.8 m`; `>=12–16` smooth fruit/lamp); `0` barrel striping | `2.5–3.5 mm` sagitta | **`> 3.5 mm` sagitta**, **flat icosphere fruit**, or **cylinder zebra striping!** |
| **`AU-26`** | G3 / G5 | `audit_mesh_cad` | **Sliver-Triangle Aspect Ratio & Bevel-Corner Fan Gate** | Aspect **`< 5:1`** (`< 3:1` hero); chamfer pole valence `<= 5`; degen `0.0%` | `5:1 – 8:1` · valence `6` | **`>= 8:1` slivers**, **pole valence `> 6`**, or **`> 0.1%` degenerate area** |
| **`AU-27`** | G3 / G5 | `LayoutAuditor` | **Mechanical Load-Path Support & Zero Interpenetration** | **`dist_to_support == 0.00 m`** on corbels/brackets/ACs/rails/*rejas*/signs; `0` clip | `0.01–0.02 m` gap | **`> 0.02 m` floating bracket/rail end** *or* **`> 0.015 m` arch/parapet clip!** |
| **`AU-28`** | G3 / G5 | `TexelAuditor` | **Semantic Material-Surface & Rooted Botany Gate** | **`0`** wall tie-cones on treads/soffits; **`0`** flat roof *yero* mats; **`0`** floating vines | — | **ANY wall tie-cone on stair/soffit**, **corrugated mat on `< 5°` slab**, or **foliage `> 0.30 m` unrooted!** |
| **`AU-29`** | G2.5 / G5 | `LayoutAuditor` | **Placeholder Purge, Cloned Text Signs & Articulated Band B** | **`100%` `ART_APPROVED_G25`**; `0` cloned text signs `< 25 m`; `0` singleton pots `> 2.5 m`; `0` blank Band-B walls `> 6 m` | `1` borderline blank wall `5–6 m` | **ANY untagged placeholder**, **cloned readable sign `< 25 m`**, **orphan pot `> 2.5 m`**, or **unarticulated blank wall `> 6 m`!** |

### 4.3 Failure-to-Fix Rapid Routing Matrix (Zero-Guesswork Remediation)

| Failing Code | Root Diagnosis | Exact Remediation Action |
|---|---|---|
| **`AU-01` / `AU-04` / `AU-05` / `AU-10`** | Macro-luminance/chroma blotch or hero landmark inside base tile | Apply Blueprint-First `M_id`/`H_struct` mask + Halo-Free Log-Retinex De-Lighting + toroidal CIELAB `L*` leveling (`σ = 180–256 px`), move `> 8%` landmarks to `SH_Env_MeshDecal` (`VC-5` white), enable `_ANTI_TILE_DUAL`/`_STRIP` + `17.3×23.7 m` wash |
| **`AU-02` / `AU-03` / `AU-09`** | Clone-stamped knots, synthetic grid spikes, or accidental diagonal brush sweep | Re-paint diagonal strokes along orthogonal/varied angles; replace cloned spots with unique hard gouache grafts; run Periodic Guided Filter (`r = 5–9`) |
| **`AU-06`** | Glossy specular or pillowy normal tile domes | Flatten `_ORM.G` macro range (`σ_4x4_R <= 0.035`), verify `DMR = 0.86` matte lock, re-bake `_N` from leveled `H_struct` (`effective_p95 <= 0.045 / 0.11`) |
| **`AU-07` / `AU-08`** | Visible wrap seam (`> 1.35`), over-blurred seam (`< 0.55`), or clipped bricks (`NCC < 0.55`) | Crop to exact integer courses before `W/2` shift; replace Gaussian feathering with hard structure-aligned gouache grafts |
| **`AU-11` / `AU-12`** | Forgotten bevels or robotic uniform CAD chamfer | Apply material-matched `>= 4:1–10:1` edge contrast (`steel 3–8 mm` vs `plaster 20–45 mm`) via `bevel_weight_edge` + `MITER_ARC` + `"FSTR_AFFECTED"` + `WeightedNormal` |
| **`AU-13` / `AU-14`** | Mirror-symmetric organic/imperfect bay or broomstick cylinder trunk | Break bilateral symmetry (`±2–5 cm` twin deltas, asymmetric shutters `28°` vs `7°`); use S/C-curved ringed trunks (`14–20 cm` rings, crownshaft sheath, polygonal bark) |
| **`AU-15` / `AU-16` / `AU-17`** | Repeated bays (`>= 3`), collinear streetwall (`>= 12 m`), or flat skyline (`>= 16 m`) | Apply Fibonacci `4/3/2/1 m` bays + `_A/_B/_C` triad; step parcels `±15–60 cm` every `5–10 m` w/ return cheeks; stagger rooflines `±0.35–1.80 m` + `60/40` seam breakers |
| **`AU-18` / `AU-19`** | Soldier-row spacing (`R > 1.35`), `90°` cardinal yaw clones (`R4 > 0.65`), or showroom singletons | Regroup into Leeward Desire-Path `3`s/`5`s (`R = 0.45–0.85`), enforce `abs(Δyaw) >= 18°` & `±0.8–2.5°` tilt (`-4..12 mm` sink) using 4-sided asymmetric props |
| **`AU-20` / `AU-21` / `AU-22` / `AU-23`** | Texel cliff (`> 1.50×`), stretched UVs (`> 2.20×`), or `90°`/`180°` rotated wall drips | Match Android `TextureImporter` resolution (`512²` vs `1024²`) & `_BaseMap_ST` to map tier (`<= 1.50×`); re-project wall `UV0` with `+V` aligned strictly to world `+Y` |
| **`AU-24` / `AU-25` / `AU-26`** | Diagonal wall quad-slash, striped pier, faceted fruit/fountain, or sliver bevel fan | Keep wall quads planar (`<= 0.5 mm`) before warps; exclude cylinder barrels from unguarded `WeightedNormal`; raise hero rims to `24–32` segs & fruits to `12–16` smooth segs; add Boolean perimeter support cuts (`< 8:1` slivers) |
| **`AU-27` / `AU-28` / `AU-29`** | Floating corbel/AC/rail, tie-cone stair, unpurged LEGO cube, cloned sign, or blank Band-B wall | Snap brackets/flanges/returns to real supporting walls (50-Item Hardware Catalog); assign dedicated stair tread/nosing trims; trace woody vine stems to soil; purge non-`ART_APPROVED_G25` stubs; add low-contrast (`ΔL <= 0.05–0.08`) architectural articulation to walls `> 6 m` |

### 4.4 Anti-Goodhart Gate 5.5 — Mandatory `12` Adversarial `1.2 m` "Kill-Shot" Close-Ups

Numerical `AU-01..AU-29` compliance is the **floor**, NEVER the ceiling! Before any map ships, an **isolated Adversarial Art-Director Agent** reviews **12 close-up `1.0–2.0 m` Kill-Shots** (zero wide beauty postcards — full spec in [PRODUCTION_CRAFT_AND_ANTI_AI_SLOP_STANDARD.md §4.2](file:///c:/Users/Jnorlynne/Downloads/maps/PRODUCTION_CRAFT_AND_ANTI_AI_SLOP_STANDARD.md)): **(1)** stair tread/nosing + rail flange; **(2)** Heaven deck underside + corbel mate; **(3)** roof eave/gutter/flashing/ridge cap; **(4)** doorway frame/hinges/handle/threshold; **(5)** *rejas* lugs + *capiz* sheen + asymmetric shutters; **(6)** sign straps/U-bolts + pole footing + curb/gutter/drain; **(7)** kiosk/AC L-brackets + lineset + lit dressed interior; **(8)** centerpiece plinth + water/caustics; **(9)** Bridge brushed silver + variable spalled crack lip; **(10)** ringed palm/tree bark + peduncle fruit + mounded soil; **(11)** foreground cleated crate/hooped drum/lamp cluster; **(12)** waterfront/Ring-2 seawall & vista edge. **1 FAIL = AUTOMATIC NO-SHIP!**
