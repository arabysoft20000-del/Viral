"""Target Fixation — shared library: desert-road world, the convertible, the driver.

Everything is built with the kit's own modules (sets / props_lib / toon_cow ink / toonrig),
reused unchanged. New content only: this story's set, car and wiring.

World layout (metres, +Y = direction of travel, road centre x=0):
  road strip y -60..200, width 7.4 | hero tree at (0.6, 75) | sign at (5.6, 61)
  car lane x=+1.7 | driver in the LEFT seat (x=-0.42 in car space)
"""
import bpy, os, sys, math, json, random, subprocess, hashlib
from mathutils import Vector, Quaternion, Matrix

KIT = os.environ.get("KIT_ROOT", "/opt/cartoon-kit")
RM = os.path.join(KIT, "rick-match"); ST = os.path.join(RM, "stories", "01-salted-cows")
for p in (KIT, RM, ST, os.path.join(ST, "cow3d"), os.path.join(RM, "kit2"), os.path.join(ST, "rig")):
    if p not in sys.path: sys.path.insert(0, p)
import kit_config as KC
import sets as S
import props_lib as P
import toon_cow as TC
import toonrig as TR
from shotlib import EaseCam   # noqa: F401  (re-exported for section scripts)

FPS = 30
HERE = os.path.dirname(os.path.abspath(__file__))
TREE_XY = (0.6, 75.0)
SIGN_XY = (5.6, 61.0)
DRIVER_H = 1.75


def arg(k, d=None):
    a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    return a[a.index(k) + 1] if k in a else d


def setup(samples, pct):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    S.render_settings(samples)
    sc = bpy.context.scene
    KC.apply_view(sc); KC.apply_device(sc)
    sc.render.resolution_percentage = pct
    sc.render.fps = FPS
    sc.render.use_persistent_data = True
    return sc


def make_cam(sc, name="cam"):
    cd = bpy.data.cameras.new(name); cam = S.link(bpy.data.objects.new(name, cd)); sc.camera = cam
    cd.sensor_fit = "AUTO"; cd.sensor_width = 36.0; cd.clip_start = 0.05; cd.clip_end = 3000
    cd.dof.use_dof = True; cd.dof.aperture_fstop = 3.2; cd.dof.aperture_blades = 7
    cam.rotation_mode = "QUATERNION"
    return cam


def set_cam(cam, loc, aim, lens, focus=None):
    cam.location = Vector(loc)
    cam.rotation_quaternion = (Vector(aim) - Vector(loc)).to_track_quat("-Z", "Y")
    cam.data.lens = lens
    if focus is not None:
        cam.data.dof.focus_distance = max(0.3, (Vector(focus) - Vector(loc)).length)


# ------------------------------------------------------------------ terrain
def _smooth(a, b, x):
    t = max(0.0, min(1.0, (x - a) / (b - a))); return t * t * (3 - 2 * t)


def gz(x, y):
    """desert height: dead flat in the road corridor, gentle shoulders, dunes far out"""
    ax = abs(x)
    if ax < 5.4 and -70 < y < 210: base = 0.0
    else:
        base = 0.35 * S.fbm(x, y, 0.05, 3, 6.0) * _smooth(5.4, 14.0, ax)
    dune = _smooth(26.0, 190.0, max(ax, abs(y - 60) * 0.7)) * (2.2 * S.fbm(x, y, 0.012, 4, 9.0) + 1.2 * S.fbm(x, y, 0.05, 3, 4.0))
    return base + dune


def _sign_texture(path=None):
    """painted warning board (cream, red border, tree + '!') — pre-painted with PIL and
    committed as sign_board.png next to this file (Blender's python has no PIL)."""
    return os.path.join(HERE, "sign_board.png")


def build_world(cache_dir, haze=False):
    """the desert set. Returns dict(key=<card light key empty>, gz=gz)."""
    import glob as _glob
    hdr = sorted(_glob.glob(os.path.join(KC.ASSETS, "dl_hdri", "kloofendal_48d_partly_cloudy_puresky_*.hdr")))
    assert hdr, "HDRI missing: fetch hdri:kloofendal_48d_partly_cloudy_puresky"
    S.sky(os.path.basename(hdr[0]), 1.0, sky_only=(1.05, 0.85), sun_az=-50, sat=1.3)
    s = S.sun(S.sky_sun_az(-50), 38, 8.0, "#fff2dc", angle=S.KEY_ANGLE)
    key = S.key_from_sun(s)
    S.bounce_fill(s, 0.4, "#fff4e4")
    if haze: S.haze((0, 60, 18), (700, 900, 38), 0.0008, "#ffedd6", 0.5)

    hc = "#e3d3ae"
    gm = S.ground_mat("desert", [("aerial_sand", "#dcbc7e", 30.0, 0.20), ("coast_sand_03", "#c9a05e", 17.0, 0.22)],
                      haze_col=hc, haze_d=(140, 1000, 0.85))
    S.ground("ground", (190, 300), (190, 300), gz, gm,
             {"g1": lambda x, y: 0.5 + 0.5 * math.sin(x * 0.11 + 1.7) * math.cos(y * 0.07),
              "g2": lambda x, y: max(0.0, 1.0 - abs(abs(x) - 5.6) / 2.6)}, center=(0, 62))
    far = S.ground_mat("desert_far", [("aerial_sand", "#d8b878", 48.0, 0.22)], haze_col=hc, haze_d=(200, 1500, 0.95))
    S.ground("ground_far", (1500, 1500), (60, 60), lambda x, y: gz(x, y) - 0.25, far, center=(0, 62))
    hm = S.ground_mat("dunes", [("aerial_sand", "#cfa964", 26.0, 0.25)], haze_col=hc, haze_d=(200, 1500, 0.95))
    S.hill_ring("dunes", 0, 62, 200, 950, 55, hm, seed=7.0)

    # ---- the road: asphalt strip + worn edge lines + dashed centre line
    amb = P.MB()
    y0, y1, hw = -60.0, 200.0, 3.7
    P.box(amb, (0, (y0 + y1) / 2, 0.005), (hw * 2, y1 - y0, 0.03), mi=0)
    am = P.tex_mat("tf_asphalt", "asphalt_03", "#8f8f92", contrast=0.55, size=2.6, rough=0.94, bump=0.2, spec=0.0)
    amb.build("road", [am], None, sharp=60)
    lm = S.flat_mat("lane_paint", "#e8e2d2", 0.85)
    mb = P.MB()
    for yy in range(-58, 199, 6):
        if abs(yy - TREE_XY[1]) < 3.4: continue
        P.box(mb, (0, yy, 0.028), (0.15, 2.6, 0.012), mi=0)
    for sd in (-1, 1):
        P.box(mb, (sd * 3.42, 70, 0.028), (0.13, 258, 0.012), mi=0)
    mb.build("lane_lines", [lm], None, sharp=60)

    # ---- hero tree mid-road + background trees
    S.asset("island_tree_02", (TREE_XY[0], TREE_XY[1], 0.02), rot_z=0.7, height=7.6)
    for i, (tx, ty, th) in enumerate([(-26, 18, 8.5), (31, 96, 9.5), (-38, 128, 7.5), (24, 152, 8.0), (-20, -18, 7.0), (44, 40, 10.0)]):
        S.asset("island_tree_02", (tx, ty, gz(tx, ty)), rot_z=1.3 * i, height=th)

    # ---- rocks + dry bushes + verge grass
    S.scatter_kit("boulder_01", 7, lambda r: (r.choice((-1, 1)) * r.uniform(9, 60), r.uniform(-40, 180)), gz, (0.8, 2.4), seed=13)
    S.scatter_kit("rock_07", 16, lambda r: (r.choice((-1, 1)) * r.uniform(6.5, 45), r.uniform(-40, 180)), gz, (0.3, 0.9), seed=14)
    S.scatter_kit("dry_branches_medium_01", 18, lambda r: (r.choice((-1, 1)) * r.uniform(12, 42), r.uniform(-40, 180)), gz, (0.5, 1.1), seed=15)
    gt = ("#6a5a28", "#9a8a4a", "#dcc794")
    def verge(r):
        return (r.choice((-1, 1)) * r.uniform(4.6, 10.5), r.uniform(-45, 185))
    S.grass_scatter(800, verge, gz, gt, (0.22, 0.55), seed=16, low=1)

    # ---- power poles (parallax) down the left side
    pm = P.tex_mat("tf_pole", "rough_wood", "#7a5c3e", contrast=0.8, size=0.9, rough=0.9, bump=0.4, nmap=0.6)
    pb = P.MB()
    for yy in range(-40, 181, 45):
        z0 = gz(-8.5, yy)
        P.tube(pb, (-8.5, yy, z0 - 0.2), (-8.5, yy, z0 + 6.8), 0.09, mi=0)
        P.box(pb, (-8.5, yy, z0 + 6.3), (1.9, 0.09, 0.09), mi=0)
    pb.build("poles", [pm], None, sharp=50)

    # ---- roadside sign for beat 9 (painted board, faces the approaching driver: -Y)
    texp = _sign_texture(os.path.join(cache_dir, "sign_board.png"))
    root = P._root("sign", (SIGN_XY[0], SIGN_XY[1], gz(*SIGN_XY)), rot_z=math.radians(-8))
    sb = P.MB()
    P.box(sb, (0, 0, 1.3), (0.11, 0.11, 2.6), mi=0)
    sb.build("sign_post", [pm], root, sharp=40)
    board = S.plane("sign_board", 1.25, 0.94, S.image_mat("sign_board", texp, 0.7), (0, 0, 0), (0, 0, 0))
    board.parent = root; board.matrix_parent_inverse = Matrix.Identity(4)
    board.location = (0, -0.07, 2.2)   # S.plane already faces -Y (toward the approaching driver)
    TC.add_ink(board, 0.012)

    S.motes((0, 55, 2.2), (26, 130, 4.5), 700, "#fff2d0", seed=6, emit=0.0)
    # shimmer attempt 5 (ladder item 7 pulled forward): motes EMIT OFF. Local analysis of
    # the attempt-4 frames: the boil floor is ~p99 25-35 even in CALM segments (full-S1
    # anatomy), and the frame-diff shows hundreds of bright mote specks sweeping the flat
    # sand/sky pool — 700 emissive motes parallaxing across flat pixels is enough to own
    # the pooled p99. Motes at emit 0.15 were never a visible approved element; the
    # geometry stays, the emission goes. (Attempts so far: 1 tex-scale 39.22 full-S1;
    # 2 micro-normal softening 86.27 excerpt; 3 atadenoise ~82 local; 4 tiles+spec 92.16
    # excerpt — none touched the motes.)
    # temporal-crawl control (shimmer gate): fine sand grain + leaf glints crawl under camera
    # motion and read as boil at the gate's 480p analysis. Cubic texture filtering everywhere,
    # and kill specular glints on foliage materials.
    for m in bpy.data.materials:
        if not m.use_nodes: continue
        for n in m.node_tree.nodes:
            if n.type == "TEX_IMAGE":
                try: n.interpolation = "Cubic"
                except Exception: pass
        if "leaf" in m.name.lower() or "leaves" in m.name.lower():
            for n in m.node_tree.nodes:
                if n.type == "BSDF_PRINCIPLED":
                    n.inputs["Specular IOR Level"].default_value = 0.0
                    n.inputs["Roughness"].default_value = 0.95
    # shimmer fix attempt 2 (attempt 1 = texture scale/filter, p99 39.22 -> 37.25, not the
    # cause): the boil localises to micro-surface response — localisation on the attempt-1
    # frames showed every band hot, worst at the near ground. Sand normal maps at strength
    # 0.9 and the fine asphalt bump crawl under any camera move at the gate's 480p analysis.
    # Flatten the micro response; macro shading (the approved look) is unchanged.
    for mname in ("desert", "desert_far", "dunes"):
        m = bpy.data.materials.get(mname)
        if m and m.use_nodes:
            for n in m.node_tree.nodes:
                if n.type == "NORMAL_MAP": n.inputs["Strength"].default_value = 0.3
    am_ = bpy.data.materials.get("tf_asphalt")
    if am_ and am_.use_nodes:
        for n in am_.node_tree.nodes:
            if n.type == "BUMP": n.inputs["Strength"].default_value = 0.05
    # shimmer attempt 4 (attempt 2 verdict: p99 86.27 on the S1 excerpt — WORSE;
    # attempt 3 atadenoise on those frames: 82.35 — the error is NOT temporal
    # noise, it is the sand's fine grain/mottle pattern ALIASING as it streams:
    # hotmap shows the hot flat pixels sitting on the sand patches, worst in the
    # low/fast half of the B1 swoop; per-frame p99 swings 5.9 (at the f30 key,
    # slow) to 143 (low+fast)). Attack the pattern's high-frequency energy:
    # tiles ~doubled above (texel ~2x, grain frequency ~half; the world-scale
    # mottling from the blend noise is unchanged), the layer-blend noise detail
    # softened (6 -> 3), and specular glitter killed on ground + asphalt
    # (research attempt 4). Macro look (patch pattern, colours) is unchanged.
    for mname in ("desert", "desert_far", "dunes"):
        m = bpy.data.materials.get(mname)
        if m and m.use_nodes:
            for n in m.node_tree.nodes:
                if n.type == "BSDF_PRINCIPLED":
                    n.inputs["Specular IOR Level"].default_value = 0.0
                if n.type == "TEX_NOISE" and n.inputs["Detail"].default_value == 6:
                    n.inputs["Detail"].default_value = 3.0
    ok = S.one_shadow_check()
    print("WORLD BUILT one_shadow_ok=%s" % ok, flush=True)
    return dict(key=key, gz=gz, sun=s)


# ------------------------------------------------------------------ the car
SEAT_LOCAL = Vector((-0.42, -0.36, -0.064))   # rig root anchor: hips (2.25 head units = 0.654 m
# above the root) land exactly ON the seat cushion (top z 0.59, centre y -0.38). The old anchor
# (floor point z 0.34) put his pelvis 0.40 m ABOVE the cushion — he stood in the footwell
# instead of sitting (Araby's note, 2026-12-09). Legs still plant on the pedals, arms on the wheel.
WHEEL_C = Vector((-0.42, 0.48, 1.16))         # steering wheel centre (car space) — raised from
# z 1.03 (half-buried behind the dash top 1.10) to chest height 1.16, closer to the driver


def _glass_mat():
    """real car glass: fresnel mix of tinted see-through and sharp sky reflection.
    Face-on you see through it (dark tint); at grazing angles it mirrors the sky and
    catches a hard sun glint — that is what makes glass read as glass, not plastic."""
    m = bpy.data.materials.new("tf_glass"); m.use_nodes = True
    nt = m.node_tree; N = nt.nodes; L = nt.links.new
    out = N["Material Output"]
    transp = N.new("ShaderNodeBsdfTransparent"); transp.inputs["Color"].default_value = (0.62, 0.70, 0.74, 1)
    gloss = N.new("ShaderNodeBsdfGlossy"); gloss.inputs["Color"].default_value = (0.78, 0.85, 0.92, 1)
    gloss.inputs["Roughness"].default_value = 0.035
    fres = N.new("ShaderNodeFresnel"); fres.inputs["IOR"].default_value = 1.52
    mix = N.new("ShaderNodeMixShader")
    L(fres.outputs["Fac"], mix.inputs["Fac"]); L(transp.outputs[0], mix.inputs[1]); L(gloss.outputs[0], mix.inputs[2])
    L(mix.outputs[0], out.inputs["Surface"])
    return m


def build_car():
    """code-built convertible roadster, +Y forward. Reworked 2026-12-09 (Araby's word):
    must read as a REAL car, not a toy — true proportions, wheel arches with the wheels
    tucked in, fresnel glass windshield, alloy wheels with real tires, chrome trim,
    grille, mirrors, lights, plates. Rig anchors (SEAT_LOCAL, WHEEL_C, grips, plants,
    wheel centres/radius) are UNCHANGED so the driver rig and shot data stay valid.
    Returns dict of the moving parts."""
    root = P._root("car", (0, 0, 0))
    paint = P.solid_mat("tf_paint", "#b02a20", rough=0.30, metal=0.0, coat=1.0)
    paint2 = P.solid_mat("tf_paint_dark", "#7e1d16", rough=0.38, metal=0.0, coat=0.6)
    trim = P.solid_mat("tf_trim", "#17141a", rough=0.6)
    cream = P.solid_mat("tf_cream", "#e6dbc4", rough=0.8)
    darkm = P.solid_mat("tf_dark", "#2a2526", rough=0.85)
    chrome = P.solid_mat("tf_chrome", "#d6dae0", rough=0.08, metal=1.0)
    tyre = P.solid_mat("tf_tyre", "#161416", rough=0.95)
    rim_m = P.solid_mat("tf_rim", "#43464c", rough=0.32, metal=0.9)
    glass = _glass_mat()
    lamp = P.solid_mat("tf_lamp", "#ffe9b0", rough=0.25, coat=0.8)
    tail = P.solid_mat("tf_tail", "#c22e2e", rough=0.3, coat=0.8)

    # ---- body shell: stepped hood slope, beltline doors, tail panel (mi 0 paint, 1 dark paint, 2 trim)
    mb = P.MB()
    P.box(mb, (0, -0.05, 0.47), (1.78, 4.15, 0.46), bevel=0.13, mi=0)                    # main tub
    P.box(mb, (0, 1.28, 0.72), (1.58, 0.95, 0.26), bevel=0.10, mi=0)                     # hood rear
    P.box(mb, (0, 1.92, 0.65), (1.56, 0.55, 0.22), bevel=0.09, mi=0)                     # hood front (lower: the slope)
    P.box(mb, (0, 2.13, 0.55), (1.66, 0.20, 0.44), bevel=0.07, mi=0)                     # front fascia
    P.box(mb, (0, -1.72, 0.70), (1.64, 0.95, 0.34), bevel=0.10, mi=0)                    # rear deck
    P.box(mb, (0, -2.14, 0.58), (1.68, 0.14, 0.36), bevel=0.06, mi=1)                    # tail panel
    for sd in (-1, 1):
        P.box(mb, (sd * 0.845, -0.25, 0.78), (0.10, 1.85, 0.40), bevel=0.045, mi=0)      # doors / beltline
        P.box(mb, (sd * 0.80, 0.62, 0.80), (0.16, 0.5, 0.4), bevel=0.05, mi=0)           # front wings
        P.box(mb, (sd * 0.80, -1.30, 0.78), (0.16, 0.7, 0.38), bevel=0.05, mi=0)         # rear wings
        P.box(mb, (sd * 0.87, -0.10, 0.22), (0.06, 2.60, 0.12), bevel=0.02, mi=2)        # rocker trim
    body = mb.build("car_body", [paint, paint2, trim], root, sharp=55)
    TC.add_ink(body, 0.013)

    # ---- wheel-arch shadow discs + arch lip tubes (wheels tuck INTO the body)
    mbd = P.MB()
    for sd in (-1, 1):
        for wy in (1.42, -1.42):
            P.box(mbd, (sd * 0.885, wy, 0.345), (0.02, 0.78, 0.72), mi=0)
    discs = mbd.build("arch_shadow", [trim], root, sharp=30)
    for sd in (-1, 1):
        for wy in (1.42, -1.42):
            ab = P.MB(); pts = []
            for k in range(7):
                a = math.radians(18 + k * 24)
                pts.append((sd * 0.90, wy + 0.44 * math.cos(a), 0.345 + 0.44 * math.sin(a)))
            for k in range(6):
                P.tube(ab, pts[k], pts[k + 1], 0.045, mi=0)
            ab.build("arch_lip", [paint], root, sharp=40)

    # ---- interior: dash + cluster, console + gear stick, seats with headrests, rear bench
    mb2 = P.MB()
    P.box(mb2, (0, 0.80, 1.00), (1.58, 0.30, 0.20), bevel=0.03, mi=0)               # dashboard
    P.box(mb2, (-0.42, 0.80, 1.12), (0.46, 0.24, 0.08), bevel=0.03, mi=0)           # cluster hood
    P.box(mb2, (0, -0.10, 0.30), (1.56, 2.0, 0.10), bevel=0.02, mi=1)              # floor
    P.box(mb2, (0, 0.02, 0.50), (0.30, 0.95, 0.14), bevel=0.03, mi=0)              # centre console
    for sx in (-0.42, 0.42):                                                        # front seats
        P.box(mb2, (sx, -0.38, 0.52), (0.54, 0.52, 0.14), bevel=0.05, mi=2)
        P.box(mb2, (sx, -0.66, 0.86), (0.54, 0.13, 0.66), bevel=0.05, mi=2)
        P.box(mb2, (sx, -0.70, 1.30), (0.40, 0.11, 0.27), bevel=0.05, mi=2)         # headrest
    P.box(mb2, (0, -1.28, 0.56), (1.5, 0.42, 0.16), bevel=0.05, mi=2)              # rear bench
    P.box(mb2, (0, -1.52, 0.88), (1.5, 0.12, 0.55), bevel=0.05, mi=2)
    inner = mb2.build("car_inner", [darkm, darkm, cream], root, sharp=55)
    TC.add_ink(inner, 0.010)
    gb = P.MB()
    P.tube(gb, (0, 0.16, 0.55), (0, 0.13, 0.68), 0.016, mi=0)
    gb.build("gear_stick", [chrome], root, sharp=30)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.032, location=(0, 0.125, 0.70))
    knob = bpy.context.active_object; knob.name = "gear_knob"; knob.parent = root
    knob.matrix_parent_inverse = Matrix.Identity(4); knob.data.materials.append(darkm)

    # ---- roll bar (roadster hoop behind the seats)
    rb = P.MB(); rpts = [(-0.62, -0.80, 0.92), (-0.60, -0.83, 1.18), (-0.34, -0.85, 1.335),
                         (0.0, -0.86, 1.38), (0.34, -0.85, 1.335), (0.60, -0.83, 1.18), (0.62, -0.80, 0.92)]
    for k in range(6):
        P.tube(rb, rpts[k], rpts[k + 1], 0.030, mi=0)
    rb.build("roll_bar", [paint2], root, sharp=40)

    # ---- windshield: raked frame + REAL GLASS pane (top rakes back toward the driver)
    wf = P.MB()
    for sd in (-1, 1):
        P.tube(wf, (sd * 0.72, 0.98, 0.92), (sd * 0.66, 0.80, 1.42), 0.024, mi=0)
    P.tube(wf, (-0.66, 0.80, 1.42), (0.66, 0.80, 1.42), 0.024, mi=0)
    P.tube(wf, (-0.72, 0.98, 0.92), (0.72, 0.98, 0.92), 0.020, mi=0)
    wf.build("ws_frame", [darkm], root, sharp=40)
    bpy.ops.mesh.primitive_plane_add(size=2.0, location=(0, 0.89, 1.17))
    pane = bpy.context.active_object; pane.name = "ws_glass"; pane.parent = root
    pane.matrix_parent_inverse = Matrix.Identity(4)
    pane.rotation_euler = (math.radians(110), 0, 0); pane.scale = (0.66, 0.27, 1)
    pane.data.materials.append(glass)

    # ---- chrome + details: bumpers, grille, mirrors, handles, side trim, exhaust, plates
    mc = P.MB()
    P.box(mc, (0, 2.26, 0.30), (1.70, 0.09, 0.13), bevel=0.03, mi=0)               # front bumper
    P.box(mc, (0, -2.26, 0.32), (1.70, 0.09, 0.13), bevel=0.03, mi=0)              # rear bumper
    for sd in (-1, 1):
        P.box(mc, (sd * 0.905, -0.30, 0.95), (0.02, 0.16, 0.035), mi=0)            # door handles
        P.box(mc, (sd * 0.90, -0.22, 1.005), (0.015, 1.80, 0.028), mi=0)           # beltline trim
        P.tube(mc, (sd * 0.88, 0.60, 1.04), (sd * 1.00, 0.65, 1.17), 0.014, mi=0)  # mirror stalks
    mc.build("car_chrome", [chrome], root, sharp=40)
    mg = P.MB()
    P.box(mg, (0, 2.205, 0.52), (1.05, 0.05, 0.22), mi=0)
    mg.build("grille", [trim], root, sharp=40)
    ms = P.MB()
    for z in (0.45, 0.52, 0.59):
        P.box(ms, (0, 2.235, z), (1.0, 0.012, 0.028), mi=0)
    ms.build("grille_slats", [chrome], root, sharp=30)
    for sd in (-1, 1):                                                              # mirror heads
        mh = P.MB(); P.box(mh, (sd * 1.01, 0.66, 1.19), (0.05, 0.17, 0.11), bevel=0.02, mi=0)
        mh.build("mirror", [darkm], root, sharp=30)
    ex = P.MB(); P.tube(ex, (0.52, -2.02, 0.22), (0.52, -2.34, 0.22), 0.034, mi=0)
    ex.build("exhaust", [chrome], root, sharp=30)
    mp = P.MB()
    P.box(mp, (0, 2.315, 0.30), (0.46, 0.02, 0.12), mi=0)
    P.box(mp, (0, -2.215, 0.62), (0.46, 0.02, 0.12), mi=0)
    mp.build("plates", [P.solid_mat("tf_plate", "#e8e6df", rough=0.5)], root, sharp=20)

    # ---- lights: chrome-ring headlights with lamp lenses, red tail strip
    for sd in (-1, 1):
        # rings sit PROUD of the fascia face (y 2.23) at fascia mid-height — the first
        # version had them at y 2.16 / z 0.80, inside the fascia box, so only the top arc
        # poked out of the hood line and read as grab handles (car stills run 48365230204)
        bpy.ops.mesh.primitive_torus_add(major_radius=0.105, minor_radius=0.018, location=(sd * 0.60, 2.245, 0.64))
        ring = bpy.context.active_object; ring.name = "hl_ring"; ring.parent = root
        ring.matrix_parent_inverse = Matrix.Identity(4); ring.rotation_euler = (math.radians(90), 0, 0)
        ring.data.materials.append(chrome)
        bpy.ops.mesh.primitive_circle_add(radius=0.10, location=(sd * 0.60, 2.25, 0.64))
        lens = bpy.context.active_object; lens.name = "hl_lens"; lens.parent = root
        lens.matrix_parent_inverse = Matrix.Identity(4); lens.rotation_euler = (math.radians(90), 0, 0)
        lens.data.materials.append(lamp)
    mt = P.MB()
    for sd in (-1, 1):
        P.box(mt, (sd * 0.55, -2.215, 0.66), (0.36, 0.05, 0.11), mi=0)
    mt.build("taillights", [tail], root, sharp=30)

    # steering: column + steer group (tilted toward the driver) with grip empties
    mb5 = P.MB()
    P.tube(mb5, (-0.42, 0.82, 1.01), (-0.42, 0.53, 1.13), 0.028, mi=0)
    mb5.build("column", [darkm], root, sharp=40)
    steer = bpy.data.objects.new("steer", None); bpy.context.scene.collection.objects.link(steer)
    steer.parent = root; steer.matrix_parent_inverse = Matrix.Identity(4)
    steer.location = WHEEL_C; steer.rotation_euler = (math.radians(-30), 0, 0)
    steer_spin = bpy.data.objects.new("steer_spin", None); bpy.context.scene.collection.objects.link(steer_spin)
    steer_spin.parent = steer; steer_spin.matrix_parent_inverse = Matrix.Identity(4)
    bpy.ops.mesh.primitive_torus_add(major_radius=0.19, minor_radius=0.020, location=(0, 0, 0))
    rim = bpy.context.active_object; rim.name = "wheel_rim"; rim.parent = steer_spin
    rim.matrix_parent_inverse = Matrix.Identity(4); rim.location = (0, 0, 0); rim.rotation_euler = (0, 0, 0)
    rim.data.materials.append(darkm)
    mb6 = P.MB()
    P.box(mb6, (0, 0, 0), (0.36, 0.035, 0.03), mi=0); P.box(mb6, (0, -0.085, 0), (0.035, 0.18, 0.03), mi=0)
    P.tube(mb6, (0, 0, -0.01), (0, 0, 0.05), 0.045, mi=0)
    spokes = mb6.build("wheel_spokes", [darkm], None, sharp=40); spokes.parent = steer_spin
    spokes.matrix_parent_inverse = Matrix.Identity(4); spokes.location = (0, 0, 0)
    grips = {}
    for nm, gx in (("gripL", -0.185), ("gripR", 0.185)):
        e = bpy.data.objects.new(nm, None); bpy.context.scene.collection.objects.link(e)
        e.parent = steer_spin; e.matrix_parent_inverse = Matrix.Identity(4); e.location = (gx, 0.01, 0.01)
        grips[nm] = e

    # wheels: real tires (torus) + alloy rims (barrel + 5 spokes + chrome hub);
    # spinner empties (front pair also yaw with steering). Outer radius stays 0.34.
    wheels = {}
    for nm, (wx, wy) in {"wFL": (-0.84, 1.42), "wFR": (0.84, 1.42), "wRL": (-0.84, -1.42), "wRR": (0.84, -1.42)}.items():
        yaw_e = bpy.data.objects.new(nm + "_yaw", None); bpy.context.scene.collection.objects.link(yaw_e)
        yaw_e.parent = root; yaw_e.matrix_parent_inverse = Matrix.Identity(4); yaw_e.location = (wx, wy, 0.34)
        wspin = bpy.data.objects.new(nm + "_spin", None); bpy.context.scene.collection.objects.link(wspin)
        wspin.parent = yaw_e; wspin.matrix_parent_inverse = Matrix.Identity(4)
        bpy.ops.mesh.primitive_torus_add(major_radius=0.242, minor_radius=0.098, location=(0, 0, 0))
        t_ = bpy.context.active_object; t_.name = nm; t_.parent = wspin; t_.matrix_parent_inverse = Matrix.Identity(4)
        t_.location = (0, 0, 0); t_.rotation_euler = (0, math.radians(90), 0)
        t_.data.materials.append(tyre)
        bpy.ops.mesh.primitive_cylinder_add(radius=0.200, depth=0.150, location=(0, 0, 0), end_fill_type="NOTHING")
        barrel = bpy.context.active_object; barrel.name = nm + "_rim"; barrel.parent = wspin
        barrel.matrix_parent_inverse = Matrix.Identity(4); barrel.location = (0, 0, 0)
        barrel.rotation_euler = (0, math.radians(90), 0); barrel.data.materials.append(rim_m)
        bpy.ops.mesh.primitive_cylinder_add(radius=0.130, depth=0.024, location=(0, 0, 0))
        disc = bpy.context.active_object; disc.name = nm + "_brake"; disc.parent = wspin
        disc.matrix_parent_inverse = Matrix.Identity(4); disc.location = (0, 0, 0)
        disc.rotation_euler = (0, math.radians(90), 0); disc.data.materials.append(darkm)
        for k in range(5):
            bpy.ops.mesh.primitive_cube_add(size=2.0, location=(0, 0, 0))
            sp = bpy.context.active_object; sp.name = nm + "_spoke"; sp.parent = wspin
            sp.matrix_parent_inverse = Matrix.Identity(4); sp.location = (0, 0, 0)
            sp.scale = (0.020, 0.165, 0.040); sp.rotation_euler = (math.radians(72 * k), 0, 0)
            sp.data.materials.append(rim_m)
        bpy.ops.mesh.primitive_cylinder_add(radius=0.058, depth=0.175, location=(0, 0, 0))
        hub = bpy.context.active_object; hub.name = nm + "_hub"; hub.parent = wspin
        hub.matrix_parent_inverse = Matrix.Identity(4); hub.location = (0, 0, 0)
        hub.rotation_euler = (0, math.radians(90), 0); hub.data.materials.append(chrome)
        wheels[nm] = (yaw_e, wspin)
    # foot plant empties (car space)
    plants = {}
    for nm, fp in (("footL", (-0.56, 0.42, 0.36)), ("footR", (-0.28, 0.52, 0.37))):
        e = bpy.data.objects.new(nm, None); bpy.context.scene.collection.objects.link(e)
        e.parent = root; e.matrix_parent_inverse = Matrix.Identity(4); e.location = fp
        plants[nm] = e
    # door-top rest point for the driver's left hand (rebuild, scenario shot 1: one
    # hand relaxed on the open door while the other rests on the wheel)
    doorL = bpy.data.objects.new("doorL", None); bpy.context.scene.collection.objects.link(doorL)
    doorL.parent = root; doorL.matrix_parent_inverse = Matrix.Identity(4)
    doorL.location = (-0.90, -0.28, 1.02)
    print("CAR BUILT (real-car rework)", flush=True)
    return dict(root=root, steer=steer, spin=steer_spin, grips=grips, plants=plants, wheels=wheels, doorL=doorL)


def pose_car(car, loc, yaw_deg, steer_deg, travel, roll=0.0, pitch=0.0):
    """place the car for a frame. travel = metres driven (wheel spin). steer_deg: + = wheels right."""
    r = car["root"]; r.location = Vector(loc)
    r.rotation_euler = (math.radians(pitch), math.radians(roll), math.radians(yaw_deg))
    car["spin"].rotation_euler = (0, 0, math.radians(-steer_deg))
    for nm, (yaw_e, spin) in car["wheels"].items():
        yaw_e.rotation_euler = (0, 0, math.radians(-steer_deg * 0.45) if nm.startswith("wF") else 0.0)
        spin.rotation_euler = (travel / 0.34, 0, 0)
    bpy.context.view_layer.update()


# ------------------------------------------------------------------ the driver
def thread_mat():
    """the B8 gag thread: bright red with a touch of emission so it reads against sky,
    sand and cabin alike (plain lit red rendered near-black in the board v1 frames)."""
    m = bpy.data.materials.new("tf_thread"); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (0.85, 0.08, 0.08, 1)
    b.inputs["Roughness"].default_value = 0.5
    try:
        b.inputs["Emission Color"].default_value = (0.85, 0.08, 0.08, 1)
        b.inputs["Emission Strength"].default_value = 0.45
    except Exception:
        pass
    return m


def make_driver(parts_dir, key, cam, car):
    TR.HERE = parts_dir
    root_o = car["root"]
    HIPS_M = 2.25 * (DRIVER_H / 6.02)          # hips height above the rig root (drawer geom), m
    CUSHION = Vector((-0.42, -0.36, 0.59))     # seat cushion top centre, car space
    def root_fn(f):
        # The rig builds the body from the root point along the CAMERA's up axis. With a
        # plain anchor, high/aerial cameras tilt that axis and slide a seated driver off
        # his seat (board v1 S1 f0030: he sat over the rear bench). Compensate per frame:
        # return the root that lands his HIPS exactly on the cushion for the camera that
        # will pose the frame (pose() runs after the camera is set; solve() sees a static
        # camera, so the springs just read zero root velocity, as before).
        q = cam.matrix_world.to_quaternion()
        Y = q @ Vector((0, 1, 0))
        return root_o.matrix_world @ CUSHION - Y * HIPS_M
    t = TR.Toon("driver", "driver", DRIVER_H, key, cam, seed=3, root=root_fn)
    gl, gr = car["grips"]["gripL"], car["grips"]["gripR"]
    pl, pr = car["plants"]["footL"], car["plants"]["footR"]
    t.grab["L"] = lambda f: gl.matrix_world.translation.copy()
    t.grab["R"] = lambda f: gr.matrix_world.translation.copy()
    t.plant["L"] = lambda f: pl.matrix_world.translation.copy()
    t.plant["R"] = lambda f: pr.matrix_world.translation.copy()
    # mo_teeth must be keyed once: it is in FAST_T but not in toonrig.DEF, and solve()'s
    # lipsync block reads V["mo_teeth"] (KeyError otherwise — found in the phase 4 test run)
    t.key(1, gL=1.0, gR=1.0, pL=1.0, pR=1.0, fL=1.0, fR=1.0, mo_teeth=0.0)
    return t


def paint_faces(parts_dir, toons, frames, py="python3", extra=None):
    """same job/key format as toonrig.paint_faces, painted by OUR drawer (draw.py faces).
    extra: optional fn(f) -> dict merged into the frame's face params before hashing
    (rebuild: the shot-7 "refl" tree speck in the eyes, which is not a rig channel)."""
    jobs = []; out = {}
    for t in toons:
        for f in frames:
            fp = t.face_fp(f)
            if extra: fp.update(extra(f))
            q = {k: (round(v / 0.02) * 0.02 if isinstance(v, float) else v) for k, v in sorted(fp.items())}
            q["_v"] = TR.MOUTH_V
            k_ = hashlib.md5(json.dumps(q, sort_keys=True).encode()).hexdigest()[:14]
            jobs.append(dict(role=t.role, key=k_, fp=q, R=t.R))
            out[(t.name, f)] = os.path.join(parts_dir, "faces", t.role, k_ + ".png")
    jp = os.path.join(parts_dir, "_tf_jobs.json"); json.dump(jobs, open(jp, "w"))
    draw = os.path.join(HERE, "..", "drawer", "draw.py")
    subprocess.run([py, draw, "faces", jp, "--out", parts_dir, "-j", "8"], check=True)
    print("FACES PAINTED %d jobs -> %d unique" % (len(jobs), len({j['key'] for j in jobs})), flush=True)
    return out
