"""Storyboard key frames: poses a lead-in range per section but RENDERS only target frames.
blender -b -y --factory-startup -P tf_board.py -- --section S1 --out DIR --parts DIR
    [--pct 40] [--samples 12] --range a-b --targets f,f,...
Same world/car/driver/shots as tf_section.py — what the board shows is what the final
render will show (current code: real car + seated driver + fixed wheel)."""
import bpy, os, sys, math, time
from mathutils import Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tf_lib as TF
import tf_shots as SH

OUT = os.path.abspath(TF.arg("--out", "out")); os.makedirs(OUT, exist_ok=True)
PARTS = os.path.abspath(TF.arg("--parts", os.path.join(OUT, "parts")))
SEC = TF.arg("--section", "S1")
PCT = int(TF.arg("--pct", "40")); SPP = int(TF.arg("--samples", "12"))
CACHE = os.path.join(OUT, "cache"); os.makedirs(CACHE, exist_ok=True)
FR = os.path.join(OUT, "frames"); os.makedirs(FR, exist_ok=True)
t0 = time.time()
PLAN = {   # section -> (lead-in range, target frames): the storyboard key frames
    "S1": ((1, 90), [30, 90]),          # B1 aerial car entering / B2 the tree ahead
    "S2": ((160, 260), [205, 230, 255]),  # stare snap / cabin: seat+wheel / eye dart away
    "S3": ((405, 665), [450, 660]),     # B6 interior push (sweat) / B8 thread gag
    "S4": ((745, 795), [765, 792]),     # glance at the sign / the shrug
    "S5": ((1005, 1185), [1050, 1180]),  # threading the gap / pull-out payoff
}
if TF.arg("--range"):
    _ra, _rb = TF.arg("--range").split("-"); F0, F1 = int(_ra), int(_rb)
    TARGETS = [int(x) for x in TF.arg("--targets").split(",")]
else:
    (F0, F1), TARGETS = PLAN[SEC]
FRAMES = list(range(F0, F1 + 1))

sc = TF.setup(SPP, PCT); sc.frame_start, sc.frame_end = F0, F1
cam = TF.make_cam(sc)
W = TF.build_world(CACHE)
car = TF.build_car()
drv = TF.make_driver(PARTS, W["key"], cam, car)
VO = os.path.join(TF.HERE, "voice.wav"); WJ = os.path.join(TF.HERE, "words.json")
drv.speak([(0.0, 39.73)], -(F0 - 1) / 30.0, WJ, VO, fps=30, nf=F1, gain=0.85)
for f, kv in SH.ACTING[SEC]: drv.key(f, **kv)
drv.solve(FRAMES)
FACES = TF.paint_faces(PARTS, [drv], TARGETS)
print("setup %.1fs" % (time.time() - t0), flush=True)

CAR = SH.car_tracks(SEC)
SHOTS = SH.cameras(SEC)
THREAD = SH.thread(SEC)
thread_objs = []
if THREAD:
    tm = TF.P.solid_mat("tf_thread", "#c22626", rough=0.5)
    for i in range(2):
        bpy.ops.mesh.primitive_cylinder_add(radius=0.008, depth=1.0, location=(0, 0, -50))
        o = bpy.context.active_object; o.name = "thread%d" % i; o.data.materials.append(tm)
        o.visible_shadow = False; thread_objs.append(o)

def _seg(o, a, b):
    d = b - a; L = d.length
    if L < 1e-5: o.scale = (1, 1e-4, 1); o.location = a; return
    o.location = (a + b) / 2
    o.rotation_mode = "QUATERNION"
    o.rotation_quaternion = Vector((0, 1, 0)).rotation_difference(d.normalized())
    o.scale = (1, L, 1)

def _eye_world(f):
    q, X, Y, Z = drv.frame_axes(f)
    c = drv.o_face.matrix_world.translation
    rel = (drv.hc - drv.neck)
    return c + X * (rel.x * drv.u) + Y * ((rel.y + 0.12) * drv.u) + X * (0.16 * drv.u)

for f in TARGETS:
    sc.frame_set(f)
    loc, yaw, steer, travel = CAR(f)
    TF.pose_car(car, loc, yaw, steer, travel,
                roll=steer * 0.05 + 0.25 * math.sin(f * 0.45), pitch=0.3 * math.sin(f * 0.33 + 1.0))
    ec, foc = None, None
    for a, b, e, ff in SHOTS:
        if a <= f <= b: ec, foc = e, ff; break
    cl, aim, lens = ec.at(f)
    TF.set_cam(cam, cl, aim, lens, focus=foc(f) if foc else None)
    bpy.context.view_layer.update()
    drv.pose(f, FACES[(drv.name, f)])
    if THREAD:
        on = THREAD[0] <= f <= THREAD[1]
        for o in thread_objs: o.hide_render = not on
        if on:
            bpy.context.view_layer.update()
            eye = _eye_world(f); hand = drv.hands["R"].matrix_world.translation.copy()
            mid = (eye + hand) / 2 + Vector((0, 0, -0.05))
            _seg(thread_objs[0], eye, mid); _seg(thread_objs[1], mid, hand)
    sc.render.filepath = os.path.join(FR, "f%04d" % f)
    bpy.ops.render.render(write_still=True)
    print("BOARD FRAME", f, "%.1fs" % (time.time() - t0), flush=True)
print("BOARD %s DONE" % SEC, flush=True)
