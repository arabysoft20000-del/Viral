"""Phase 3 gate: build the desert set + car, render stills, check by eye.
blender -b -y --factory-startup -P tf_stills.py -- --out DIR [--pct 50] [--samples 32]"""
import bpy, os, sys, math, time
from mathutils import Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tf_lib as TF

OUT = os.path.abspath(TF.arg("--out", "out")); os.makedirs(OUT, exist_ok=True)
PCT = int(TF.arg("--pct", "50")); SPP = int(TF.arg("--samples", "32"))
CACHE = os.path.join(OUT, "cache"); os.makedirs(CACHE, exist_ok=True)
t0 = time.time()
sc = TF.setup(SPP, PCT)
cam = TF.make_cam(sc); cam.data.dof.use_dof = False
W = TF.build_world(CACHE, haze=TF.arg("--nohaze", None) is None)
car = TF.build_car()
print("setup %.1fs" % (time.time() - t0), flush=True)

STILLS = [
    # name, car (x, y, yaw, steer, travel), cam loc, aim, lens
    ("a_aerial", (1.7, -4, 0, 0, 30.0), (17, -26, 25), (0.5, 6, 0.3), 26),
    ("b_tree_ahead", (1.7, 38, 0, 0, 160.0), (9.5, 56, 3.0), (0.4, 68, 1.6), 32),
    ("c_tree_close", (1.9, 52, -2, -8, 220.0), (5.2, 64, 2.4), (0.6, 75, 3.4), 36),
    ("d_sign", (1.7, 47, 0, 0, 190.0), (-6.5, 47, 2.3), (5.6, 61, 1.7), 30),
    ("e_car_detail", (0.6, 0, -14, 12, 0.0), (4.4, 5.6, 1.5), (0, 0.4, 0.65), 34),
    ("f_cockpit", (1.7, 20, 0, 0, 90.0), (3.1, 23.4, 1.7), (1.2, 19.4, 0.9), 30),
]
ONLY = TF.arg("--only", None)
for name, (cx, cy, yaw, steer, trav), cl, aim, lens in STILLS:
    if ONLY and name not in ONLY.split(","): continue
    TF.pose_car(car, (cx, cy, TF.gz(cx, cy) + 0.02), yaw, steer, trav)
    TF.set_cam(cam, cl, aim, lens)
    bpy.context.view_layer.update()
    sc.render.filepath = os.path.join(OUT, name)
    bpy.ops.render.render(write_still=True)
    print("STILL", name, "%.1fs total" % (time.time() - t0), flush=True)
print("STILLS DONE", flush=True)
