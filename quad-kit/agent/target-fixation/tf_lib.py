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


def _sign_texture(path):
    """painted warning board: cream board, red border, a black tree + '!' (PIL, our own art)"""
    from PIL import Image, ImageDraw
    im = Image.new("RGB", (512, 384), (238, 228, 200)); d = ImageDraw.Draw(im)
    d.rectangle([10, 10, 502, 374], outline=(178, 32, 26), width=22)
    d.polygon([(256, 60), (170, 190), (225, 190), (150, 290), (362, 290), (287, 190), (342, 190)], fill=(30, 60, 30))
    d.rectangle([244, 280, 268, 330], fill=(90, 60, 35))
    d.ellipse([380, 250, 412, 282], fill=(178, 32, 26)); d.rectangle([390, 292, 402, 322], fill=(178, 32, 26))
    rng = random.Random(4)
    for _ in range(2600):
        x, y = rng.uniform(0, 512), rng.uniform(0, 384)
        v = rng.randint(-16, 16); c = tuple(max(0, min(255, q + v)) for q in (238, 228, 200))
        d.point((x, y), fill=c)
    im.save(path); return path


def build_world(cache_dir):
    """the desert set. Returns dict(key=<card light key empty>, gz=gz)."""
    import glob as _glob
    hdr = sorted(_glob.glob(os.path.join(KC.ASSETS, "dl_hdri", "kloofendal_48d_partly_cloudy_puresky_*.hdr")))
    assert hdr, "HDRI missing: fetch hdri:kloofendal_48d_partly_cloudy_puresky"
    S.sky(os.path.basename(hdr[0]), 1.0, sky_only=(1.05, 0.85), sun_az=-50, sat=1.3)
    s = S.sun(S.sky_sun_az(-50), 38, 8.0, "#fff2dc", angle=S.KEY_ANGLE)
    key = S.key_from_sun(s)
    S.bounce_fill(s, 0.4, "#fff4e4")
    S.haze((0, 60, 18), (700, 900, 38), 0.0008, "#ffedd6", 0.5)

    hc = "#e3d3ae"
    gm = S.ground_mat("desert", [("aerial_sand", "#dcbc7e", 7.0, 0.45), ("coast_sand_03", "#c9a05e", 3.0, 0.6)],
                      haze_col=hc, haze_d=(140, 1000, 0.85))
    S.ground("ground", (190, 300), (190, 300), gz, gm,
             {"g1": lambda x, y: 0.5 + 0.5 * math.sin(x * 0.11 + 1.7) * math.cos(y * 0.07),
              "g2": lambda x, y: max(0.0, 1.0 - abs(abs(x) - 5.6) / 2.6)}, center=(0, 62))
    far = S.ground_mat("desert_far", [("aerial_sand", "#d8b878", 26.0, 0.35)], haze_col=hc, haze_d=(200, 1500, 0.95))
    S.ground("ground_far", (1500, 1500), (60, 60), lambda x, y: gz(x, y) - 0.25, far, center=(0, 62))
    hm = S.ground_mat("dunes", [("aerial_sand", "#cfa964", 14.0, 0.4)], haze_col=hc, haze_d=(200, 1500, 0.95))
    S.hill_ring("dunes", 0, 62, 200, 950, 55, hm, seed=7.0)

    # ---- the road: asphalt strip + worn edge lines + dashed centre line
    amb = P.MB()
    y0, y1, hw = -60.0, 200.0, 3.7
    P.box(amb, (0, (y0 + y1) / 2, 0.005), (hw * 2, y1 - y0, 0.03), mi=0)
    am = P.tex_mat("tf_asphalt", "asphalt_03", "#8f8f92", contrast=0.55, size=2.6, rough=0.94, bump=0.2)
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
    S.scatter_kit("dry_branches_medium_01", 26, lambda r: (r.choice((-1, 1)) * r.uniform(6.2, 40), r.uniform(-40, 180)), gz, (0.5, 1.1), seed=15)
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

    S.motes((0, 55, 2.2), (26, 130, 4.5), 700, "#fff2d0", seed=6, emit=0.3)
    ok = S.one_shadow_check()
    print("WORLD BUILT one_shadow_ok=%s" % ok, flush=True)
    return dict(key=key, gz=gz, sun=s)


# ------------------------------------------------------------------ the car
SEAT_LOCAL = Vector((-0.42, -0.30, 0.34))     # floor point under the driver's seat (car space)
WHEEL_C = Vector((-0.42, 0.52, 1.03))         # steering wheel centre (car space)


def build_car():
    """code-built convertible roadster, +Y forward. Returns dict of the moving parts."""
    root = P._root("car", (0, 0, 0))
    paint = P.solid_mat("tf_paint", "#b8352a", rough=0.32, metal=0.05, coat=0.7)
    paint2 = P.solid_mat("tf_paint_dark", "#8e271e", rough=0.4, metal=0.05, coat=0.5)
    cream = P.solid_mat("tf_cream", "#e6dbc4", rough=0.8)
    darkm = P.solid_mat("tf_dark", "#2a2526", rough=0.85)
    chrome = P.solid_mat("tf_chrome", "#c8ccd2", rough=0.25, metal=0.9)
    tyre = P.solid_mat("tf_tyre", "#1d1a1c", rough=0.95)

    mb = P.MB()
    P.box(mb, (0, 0, 0.46), (1.78, 4.30, 0.52), bevel=0.10, mi=0)                    # tub
    P.box(mb, (0, 1.52, 0.80), (1.58, 1.28, 0.30), bevel=0.09, mi=0)                 # hood
    P.box(mb, (0, -1.78, 0.74), (1.66, 0.92, 0.36), bevel=0.09, mi=1)               # rear deck
    for sd in (-1, 1):
        P.box(mb, (sd * 0.83, -0.28, 0.82), (0.12, 1.78, 0.44), bevel=0.04, mi=0)   # doors
        P.box(mb, (sd * 0.80, 0.62, 0.80), (0.16, 0.5, 0.4), bevel=0.05, mi=0)      # front wings
        P.box(mb, (sd * 0.80, -1.30, 0.78), (0.16, 0.7, 0.38), bevel=0.05, mi=0)   # rear wings
    body = mb.build("car_body", [paint, paint2], root, sharp=55)
    TC.add_ink(body, 0.02)

    mb2 = P.MB()
    P.box(mb2, (0, 0.80, 1.00), (1.58, 0.30, 0.20), bevel=0.03, mi=0)               # dashboard
    P.box(mb2, (0, -0.10, 0.30), (1.56, 2.0, 0.10), bevel=0.02, mi=1)              # floor
    for sx in (-0.42, 0.42):                                                        # front seats
        P.box(mb2, (sx, -0.38, 0.52), (0.54, 0.52, 0.14), bevel=0.05, mi=2)
        P.box(mb2, (sx, -0.66, 0.86), (0.54, 0.13, 0.66), bevel=0.05, mi=2)
    P.box(mb2, (0, -1.28, 0.56), (1.5, 0.42, 0.16), bevel=0.05, mi=2)              # rear bench
    P.box(mb2, (0, -1.52, 0.88), (1.5, 0.12, 0.55), bevel=0.05, mi=2)
    P.box(mb2, (0, 2.16, 0.52), (1.7, 0.10, 0.30), bevel=0.04, mi=3)                # front bumper panel
    P.box(mb2, (0, -2.16, 0.52), (1.7, 0.10, 0.30), bevel=0.04, mi=3)              # rear bumper
    inner = mb2.build("car_inner", [darkm, darkm, cream, chrome], root, sharp=55)
    TC.add_ink(inner, 0.012)

    # windshield: two posts + a low glass pane (raked back)
    glass_m = bpy.data.materials.new("tf_glass"); glass_m.use_nodes = True
    gb = glass_m.node_tree.nodes["Principled BSDF"]
    gb.inputs["Base Color"].default_value = (0.55, 0.68, 0.75, 1.0); gb.inputs["Alpha"].default_value = 0.28
    gb.inputs["Roughness"].default_value = 0.06; gb.inputs["Metallic"].default_value = 0.0
    ws = S.plane("windshield", 1.5, 0.52, glass_m, (0, 0, 0), (0, 0, 0))
    ws.parent = root; ws.matrix_parent_inverse = Matrix.Identity(4)
    ws.location = (0, 0.94, 1.22); ws.rotation_euler = (math.radians(-68), 0, 0)
    ws.visible_shadow = False
    mb3 = P.MB()
    for sd in (-1, 1):
        P.tube(mb3, (sd * 0.74, 0.90, 0.98), (sd * 0.74, 1.02, 1.46), 0.022, mi=0)
    mb3.build("ws_posts", [chrome], root, sharp=40)

    # headlights / taillights
    mb4 = P.MB()
    for sd in (-1, 1):
        P.tube(mb4, (sd * 0.58, 2.14, 0.72), (sd * 0.58, 2.22, 0.72), 0.085, mi=0)
        P.box(mb4, (sd * 0.55, -2.20, 0.66), (0.34, 0.06, 0.12), mi=1)
    mb4.build("car_lights", [P.solid_mat("tf_lamp", "#ffe9b0", rough=0.3, coat=0.8),
                             P.solid_mat("tf_tail", "#c22e2e", rough=0.35, coat=0.6)], root, sharp=40)

    # steering: column + steer group (tilted toward the driver) with grip empties
    mb5 = P.MB()
    P.tube(mb5, (-0.42, 0.80, 0.94), (-0.42, 0.56, 1.02), 0.028, mi=0)
    mb5.build("column", [darkm], root, sharp=40)
    steer = bpy.data.objects.new("steer", None); bpy.context.scene.collection.objects.link(steer)
    steer.parent = root; steer.matrix_parent_inverse = Matrix.Identity(4)
    steer.location = WHEEL_C; steer.rotation_euler = (math.radians(-24), 0, 0)
    spin = bpy.data.objects.new("steer_spin", None); bpy.context.scene.collection.objects.link(spin)
    spin.parent = steer; spin.matrix_parent_inverse = Matrix.Identity(4)
    bpy.ops.mesh.primitive_torus_add(major_radius=0.19, minor_radius=0.021, location=(0, 0, 0))
    rim = bpy.context.active_object; rim.name = "wheel_rim"; rim.parent = spin
    rim.matrix_parent_inverse = Matrix.Identity(4); rim.location = (0, 0, 0); rim.rotation_euler = (0, 0, 0)
    rim.data.materials.append(darkm)
    mb6 = P.MB()
    P.box(mb6, (0, 0, 0), (0.36, 0.035, 0.03), mi=0); P.box(mb6, (0, -0.085, 0), (0.035, 0.18, 0.03), mi=0)
    P.tube(mb6, (0, 0, -0.01), (0, 0, 0.05), 0.045, mi=0)
    spokes = mb6.build("wheel_spokes", [darkm], None, sharp=40); spokes.parent = spin
    spokes.matrix_parent_inverse = Matrix.Identity(4); spokes.location = (0, 0, 0)
    grips = {}
    for nm, gx in (("gripL", -0.185), ("gripR", 0.185)):
        e = bpy.data.objects.new(nm, None); bpy.context.scene.collection.objects.link(e)
        e.parent = spin; e.matrix_parent_inverse = Matrix.Identity(4); e.location = (gx, 0.01, 0.01)
        grips[nm] = e

    # wheels: spinner empties (front pair also yaw with steering)
    wheels = {}
    for nm, (wx, wy) in {"wFL": (-0.84, 1.42), "wFR": (0.84, 1.42), "wRL": (-0.84, -1.42), "wRR": (0.84, -1.42)}.items():
        yaw_e = bpy.data.objects.new(nm + "_yaw", None); bpy.context.scene.collection.objects.link(yaw_e)
        yaw_e.parent = root; yaw_e.matrix_parent_inverse = Matrix.Identity(4); yaw_e.location = (wx, wy, 0.34)
        spin = bpy.data.objects.new(nm + "_spin", None); bpy.context.scene.collection.objects.link(spin)
        spin.parent = yaw_e; spin.matrix_parent_inverse = Matrix.Identity(4)
        bpy.ops.mesh.primitive_cylinder_add(radius=0.34, depth=0.22, location=(0, 0, 0))
        w = bpy.context.active_object; w.name = nm; w.parent = spin; w.matrix_parent_inverse = Matrix.Identity(4)
        w.location = (0, 0, 0); w.rotation_euler = (0, math.radians(90), 0)
        w.data.materials.append(tyre)
        bpy.ops.mesh.primitive_cylinder_add(radius=0.17, depth=0.235, location=(0, 0, 0))
        hub = bpy.context.active_object; hub.name = nm + "_hub"; hub.parent = spin
        hub.matrix_parent_inverse = Matrix.Identity(4); hub.location = (0, 0, 0); hub.rotation_euler = (0, math.radians(90), 0)
        hub.data.materials.append(chrome)
        wheels[nm] = (yaw_e, spin)
    # foot plant empties (car space)
    plants = {}
    for nm, fp in (("footL", (-0.56, 0.42, 0.36)), ("footR", (-0.28, 0.52, 0.37))):
        e = bpy.data.objects.new(nm, None); bpy.context.scene.collection.objects.link(e)
        e.parent = root; e.matrix_parent_inverse = Matrix.Identity(4); e.location = fp
        plants[nm] = e
    print("CAR BUILT", flush=True)
    return dict(root=root, steer=steer, spin=spin, grips=grips, plants=plants, wheels=wheels)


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
def make_driver(parts_dir, key, cam, car):
    TR.HERE = parts_dir
    root_o = car["root"]
    def root_fn(f):
        return root_o.matrix_world @ SEAT_LOCAL
    t = TR.Toon("driver", "driver", DRIVER_H, key, cam, seed=3, root=root_fn)
    gl, gr = car["grips"]["gripL"], car["grips"]["gripR"]
    pl, pr = car["plants"]["footL"], car["plants"]["footR"]
    t.grab["L"] = lambda f: gl.matrix_world.translation.copy()
    t.grab["R"] = lambda f: gr.matrix_world.translation.copy()
    t.plant["L"] = lambda f: pl.matrix_world.translation.copy()
    t.plant["R"] = lambda f: pr.matrix_world.translation.copy()
    t.key(1, gL=1.0, gR=1.0, pL=1.0, pR=1.0, fL=1.0, fR=1.0)
    return t


def paint_faces(parts_dir, toons, frames, py="python3"):
    """same job/key format as toonrig.paint_faces, painted by OUR drawer (draw.py faces)."""
    jobs = []; out = {}
    for t in toons:
        for f in frames:
            fp = t.face_fp(f)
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
