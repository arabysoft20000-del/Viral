"""Target Fixation — one section renderer (S1..S5), driven by SHOTS data below.
blender -b -y --factory-startup -P tf_section.py -- --section S1 --out DIR --parts DIR
    [--pct 40] [--samples 12] [--frames a-b]   (frames are GLOBAL frame numbers)
Renders out/frames/f####.png (global numbering) for the section's range.
Camera/acting/car data lives in tf_shots.py so tuning edits one file."""
import bpy, os, sys, math, time
from mathutils import Vector, Quaternion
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
F0, F1 = SH.RANGES[SEC]
fr = TF.arg("--frames", None)
if fr: F0, F1 = int(fr.split("-")[0]), int(fr.split("-")[1])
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
FACES = TF.paint_faces(PARTS, [drv], FRAMES)   # system python3 (PIL), not Blender's python
print("setup %.1fs" % (time.time() - t0), flush=True)

CAR = SH.car_tracks(SEC)          # fn(f) -> (loc Vector, yaw, steer, travel)
SHOTS = SH.cameras(SEC)           # [(f0, f1, EaseCam, focus_fn)]
THREAD = SH.thread(SEC)           # None or (f_in, f_out)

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
    rel = (drv.hc - drv.neck)   # neck -> head centre, rig plane units
    return c + X * (rel.x * drv.u) + Y * ((rel.y + 0.12) * drv.u) + X * (0.16 * drv.u)

for f in FRAMES:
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
    if (f - F0) % 60 == 0: print("frame", f, "%.1fs" % (time.time() - t0), flush=True)
print("SECTION %s DONE %d frames %.1fs" % (SEC, len(FRAMES), time.time() - t0), flush=True)
