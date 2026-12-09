"""Phase 4 gate: the driver on the kit rig, in the car — moving acting test + face stills.
blender -b -y --factory-startup -P tf_char_test.py -- --out DIR --parts DIR [--pct 40] [--samples 16]
Renders: out/frames/f####.png (90-frame cockpit acting test), out/face_*.png (close-ups)."""
import bpy, os, sys, math, time
from mathutils import Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tf_lib as TF

OUT = os.path.abspath(TF.arg("--out", "out")); os.makedirs(OUT, exist_ok=True)
PARTS = os.path.abspath(TF.arg("--parts", os.path.join(OUT, "parts")))
PCT = int(TF.arg("--pct", "40")); SPP = int(TF.arg("--samples", "16"))
CACHE = os.path.join(OUT, "cache"); os.makedirs(CACHE, exist_ok=True)
FR = os.path.join(OUT, "frames"); os.makedirs(FR, exist_ok=True)
t0 = time.time()
sc = TF.setup(SPP, PCT)
cam = TF.make_cam(sc)
W = TF.build_world(CACHE)
car = TF.build_car()
TF.pose_car(car, (1.7, 20, TF.gz(1.7, 20) + 0.02), 0, 0, 90.0)

drv = TF.make_driver(PARTS, W["key"], cam, car)
NF = 90
VO = os.path.join(TF.HERE, "voice.wav"); WJ = os.path.join(TF.HERE, "words.json")
drv.speak([(0.0, 2.4)], 0.0, WJ, VO, fps=30, nf=NF, gain=0.85)
# acting: neutral -> talk -> look darts -> shock (after the line) -> grin
drv.key(1, eo=0.8, look=0.0, mo_smile=0.15)
drv.key(25, look=-0.85); drv.key(33, look=-0.85); drv.key(38, look=0.9); drv.key(46, look=0.9); drv.key(52, look=0.0)
drv.key(66, brow=0.2)
drv.key(74, eo=1.0, ew=1.0, brow_lift=0.7, brow=-0.4, mo_open=0.55, mo_wide=0.7, tilt=-3)
drv.key(82, eo=1.0, ew=1.0, brow_lift=0.7, mo_open=0.3)
drv.key(86, eo=0.85, ew=0.2, brow_lift=0.2, brow=0.1, mo_open=0.0, mo_smile=0.85, arc=0.6, tilt=2)
frames = list(range(1, NF + 1))
drv.solve(frames)
FACES = TF.paint_faces(PARTS, [drv], frames)   # system python3 (PIL); NOT sys.executable (Blender's)
print("setup+faces %.1fs" % (time.time() - t0), flush=True)

# cockpit camera: slow push from the passenger side toward his face
from shotlib import EaseCam
CARP = Vector((1.7, 20, TF.gz(1.7, 20) + 0.02))
EC = EaseCam([(1, CARP + Vector((1.55, 1.9, 1.62)), CARP + Vector((-0.35, 0, 1.25)), 30),
              (45, CARP + Vector((1.15, 1.35, 1.55)), CARP + Vector((-0.38, 0.1, 1.32)), 34),
              (90, CARP + Vector((0.95, 1.05, 1.5)), CARP + Vector((-0.4, 0.15, 1.35)), 38)])
FACE_AT = {5: "neutral", 30: "talk", 60: "look", 76: "shock", 88: "grin"}
for f in frames:
    sc.frame_set(f)
    if f >= 55: TF.pose_car(car, tuple(CARP), 0, -18, 90.0)   # wheel tugs over for the shock beat
    loc, aim, lens = EC.at(f)
    TF.set_cam(cam, loc, aim, lens, focus=CARP + Vector((-0.4, 0.1, 1.3)))
    bpy.context.view_layer.update()
    drv.pose(f, FACES[(drv.name, f)])
    sc.render.filepath = os.path.join(FR, "f%04d" % f)
    bpy.ops.render.render(write_still=True)
    if f in FACE_AT:   # a tighter close-up of the same pose for the face strip
        TF.set_cam(cam, CARP + Vector((0.62, 0.85, 1.52)), CARP + Vector((-0.42, 0.1, 1.38)), 44,
                   focus=CARP + Vector((-0.42, 0.1, 1.38)))
        bpy.context.view_layer.update()
        drv.pose(f, FACES[(drv.name, f)])
        sc.render.filepath = os.path.join(OUT, "face_%s_f%03d" % (FACE_AT[f], f))
        bpy.ops.render.render(write_still=True)
    if f % 30 == 0: print("frame", f, "%.1fs" % (time.time() - t0), flush=True)
print("CHAR TEST DONE", flush=True)
