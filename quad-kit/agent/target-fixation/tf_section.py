"""Target Fixation — one section renderer (S1..S5), driven by SHOTS data below.
blender -b -y --factory-startup -P tf_section.py -- --section S1 --out DIR --parts DIR
    [--pct 40] [--samples 12] [--frames a-b]   (frames are GLOBAL frame numbers)
Renders out/frames/f####.png (global numbering) for the section's range.
Camera/acting/car data lives in tf_shots.py so tuning edits one file."""
import bpy, os, sys, math, time
from mathutils import Vector, Quaternion, Matrix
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
SEC0, SEC1 = SH.RANGES[SEC]
F0, F1 = SEC0, SEC1
fr = TF.arg("--frames", None)
if fr: F0, F1 = int(fr.split("-")[0]), int(fr.split("-")[1])
CLIP = TF.arg("--clip", None)
if CLIP:
    F0, F1 = SH.CLIPS[CLIP][SEC]
FRAMES = list(range(F0, F1 + 1))
if TF.arg("--qa", None):
    FRAMES = list(SH.QA_FRAMES[SEC]); F0, F1 = FRAMES[0], FRAMES[-1]

sc = TF.setup(SPP, PCT); sc.frame_start, sc.frame_end = F0, F1
if TF.arg("--nodenoise", None): sc.cycles.use_denoising = False
cam = TF.make_cam(sc)
W = TF.build_world(CACHE)
if TF.arg("--flatworld", None):
    _fm = TF.S.flat_mat("diag_flat", "#d9bd85", rough=0.95)
    for o in bpy.data.objects:
        if o.type == "MESH" and any(n in o.name for n in ("ground", "hills", "road")):
            o.data.materials.clear(); o.data.materials.append(_fm)
if TF.arg("--notufts", None) or TF.arg("--notuftshadow", None):
    for o in bpy.data.objects:
        if o.name.startswith(("gt", "gl")) and o.type == "MESH":
            if TF.arg("--notufts", None): o.hide_render = True
            else: o.visible_shadow = False
car = TF.build_car()
drv = TF.make_driver(PARTS, W["key"], cam, car)
if SEC == "S1":
    # shot 1 (scenario): his LEFT hand rests on the open door, relaxed — the grab
    # target itself glides door -> wheel across f116-134, so the hand slaps back
    # onto the wheel just as the yank begins (shot 6). gL stays 1 throughout.
    _gl = car["grips"]["gripL"]; _door = car["doorL"]
    def _grabL(f, _gl=_gl, _door=_door):
        a = _door.matrix_world.translation.copy(); b = _gl.matrix_world.translation.copy()
        u = max(0.0, min(1.0, (f - 116) / 18.0)); u = u * u * (3 - 2 * u)
        return a.lerp(b, u)
    drv.grab["L"] = _grabL
VO = os.path.join(TF.HERE, "voice.wav"); WJ = os.path.join(TF.HERE, "words.json")
# the shock phrase (2.83-4.19) is EXCLUDED from the lipsync spans on purpose: the
# scenario directs that moment as pure experience — mouth half-open, no sound coming
# out of HIM (the narration is his inner voice there). His mouth is keyed acting on
# those frames; lipsync owns every other phrase as usual. Span 1 ends at 2.60, not
# 2.83: proof v2 showed the last included word's decay tail (mo_smile clamped to
# 0.54, teeth) bleeding ~9 frames into the shock — «شجرة» is sacrificed from the
# lipsync instead (shot 3 is over his shoulder; his mouth is barely visible there).
drv.speak([(0.0, 2.60), (4.19, 39.73)], -(SEC0 - 1) / 30.0, WJ, VO, fps=30, nf=SEC1, gain=0.85)
for f, kv in SH.ACTING[SEC]: drv.key(f, **kv)
drv.solve(FRAMES)
# ------------------------------------------------------------- THE BLINK DEVICE
# DIRECTOR'S CONTRACT (DIRECTOR_SCENARIO.md): from «عينه» (f197) until «الخلاصة»
# (f942) the driver does NOT blink. solve() mixed the rig's automatic blinks into
# eo/arc; restore the pure keyed values across f197..f941 (val() is the exact
# function solve() sampled, so this is a perfect undo, not an approximation).
# The FIRST blink then lands ON «الخلاصة»: forced here at centre f946 with the
# rig's own blink profile (a natural blink also sits at f945 — they reinforce).
NB0, NB1, BC = 197, 941, 946
for f in FRAMES:
    if NB0 <= f <= NB1:
        drv.solved[f]["eo"] = drv.val("eo", f)
        drv.solved[f]["arc"] = drv.val("arc", f)
    if abs(f - BC) <= 2:
        _bl = min(1.0, 1.6 * max(0.0, 1.0 - abs(f - BC) / 1.6))
        if _bl > 0:
            drv.solved[f]["eo"] *= (1.0 - _bl)
            drv.solved[f]["arc"] = min(drv.solved[f]["arc"], -0.6 * _bl)
print("BLINK GATE: no-blink f%d-%d restored, forced blink @f%d" % (NB0, NB1, BC), flush=True)
# shot 7 (the fixation ECU, f193-240): the tree speck painted in his eyes (drawer
# "refl" face param) — the reflection the scenario demands, drawn not dropped.
def _extra_fp(f):
    return {"refl": 1.0} if 193 <= f <= 240 else {}
FACES = TF.paint_faces(PARTS, [drv], FRAMES, extra=_extra_fp)   # system python3 (PIL), not Blender's python
print("setup %.1fs" % (time.time() - t0), flush=True)

CAR = SH.car_tracks(SEC)          # fn(f) -> (loc Vector, yaw, steer, travel)
SHOTS = SH.cameras(SEC)           # [(f0, f1, EaseCam, focus_fn)]
_fstop = TF.arg("--fstop", None)
if _fstop: cam.data.dof.aperture_fstop = float(_fstop)
_lock = TF.arg("--camlock", None)
if _lock:
    _lf = int(_lock)
    class _Lock:
        def __init__(self, e): self.e = e
        def at(self, _f): return self.e.at(_lf)
    SHOTS = [(a, b, _Lock(e), (lambda g: (lambda f: g(_lf)))(ff)) for (a, b, e, ff) in SHOTS]
THREAD = SH.thread(SEC)           # None or (f_in, f_out, mode): "tree" = the shot-12 sight line

thread_objs = []
if THREAD:
    tm = TF.thread_mat()
    for i in range(2):
        bpy.ops.mesh.primitive_cylinder_add(radius=0.008, depth=1.0, location=(0, 0, -50))
        o = bpy.context.active_object; o.name = "thread%d" % i; o.data.materials.append(tm)
        o.visible_shadow = False; thread_objs.append(o)

def _seg(o, a, b):
    d = b - a; L = d.length
    if L < 1e-5: o.scale = (1, 1, 1e-4); o.location = a; return
    o.location = (a + b) / 2
    o.rotation_mode = "QUATERNION"
    o.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(d.normalized())
    o.scale = (1, 1, L)

def _eye_world(f):
    q, X, Y, Z = drv.frame_axes(f)
    c = drv.o_face.matrix_world.translation
    rel = (drv.hc - drv.neck)   # neck -> head centre, rig plane units
    return c + X * (rel.x * drv.u) + Y * ((rel.y + 0.12) * drv.u) + Z * (0.10 * drv.u)

for f in FRAMES:
    sc.frame_set(f)
    loc, yaw, steer, travel = CAR(f)
    steer = steer + SH.steer_add(f)   # the yank / the creep / the eye+hand micro (tf_shots)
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
        mode = THREAD[2] if len(THREAD) > 2 else "hand"
        if mode == "tree":
            thread_objs[0].hide_render = not on
            thread_objs[1].hide_render = True
            if on:
                bpy.context.view_layer.update()
                # shot 12 (the naming diagram): the sight line from his eye-line
                # straight to the tree — the "ربطة" seen from outside, from above.
                _seg(thread_objs[0], _eye_world(f), Vector((TF.TREE_XY[0], TF.TREE_XY[1], 5.0)))
        else:
            for o in thread_objs: o.hide_render = not on
            if on:
                bpy.context.view_layer.update()
                # (the old build's eye->hand routing, kept for completeness)
                q, X, Y, Z = drv.frame_axes(f)
                hand = drv.hands["R"].matrix_world.translation.copy()
                hc = drv.o_face.matrix_world.translation
                side = 1.0 if (hand - hc).dot(X) >= 0 else -1.0
                eye = _eye_world(f) + X * (0.14 * drv.u * side)
                gaze = eye + Z * (0.22 * drv.u) + X * (0.10 * drv.u * side) - Y * (0.02 * drv.u)
                _seg(thread_objs[0], eye, gaze); _seg(thread_objs[1], gaze, hand)
    # CARD TILT (Araby's GO, 2026-12-09): in a steep top-down shot the driver card
    # stays car-upright, so the drone sees its edge — he reads as a sheet of paper.
    # Pitch the card planes (body/head/face/hat + their shadow twins) around each
    # card's own centre, about the rig's lateral axis, so he presents to the camera.
    # His design, seat position and the camera are untouched; limbs/hands are NOT
    # rotated (hands stay on the wheel). Shots/frames/degrees come from tf_shots.TILT
    # (rebuild: shot 12's aerial only); --cardtilt stays the master switch.
    _tilt = TF.arg("--cardtilt", None)
    _ts = SH.TILT.get(SEC)
    if _tilt and _ts and _ts[0] <= f <= _ts[1]:
        # matrix_world is STALE here (pose() sets loc/rot/scale; nothing updated the
        # depsgraph since) — the first tilt version rotated the cards around their
        # creation positions and teleported the driver out of the car. Update first
        # (same pattern as the thread block above).
        bpy.context.view_layer.update()
        _q, _X, _Y, _Z = drv.frame_axes(f)
        _R = Quaternion(_X, math.radians(_ts[2])).to_matrix().to_4x4()
        _cards = [o for o in (drv.o_body, drv.o_head, drv.o_face, drv.o_hat) if o]
        _twins = {id(p): sh for p, sh in (drv._shadow or [])}
        for o in _cards:
            _piv = o.matrix_world.translation.copy()
            _M = Matrix.Translation(_piv) @ _R @ Matrix.Translation(-_piv)
            o.matrix_world = _M @ o.matrix_world
            if id(o) in _twins:
                _twins[id(o)].matrix_world = _M @ _twins[id(o)].matrix_world
    sc.render.filepath = os.path.join(FR, "f%04d" % f)
    bpy.ops.render.render(write_still=True)
    if (f - F0) % 60 == 0: print("frame", f, "%.1fs" % (time.time() - t0), flush=True)

if TF.arg("--tdenoise", None):
    # Shimmer attempt 3 (kit S09 finals pipeline, references/world.md): temporal
    # denoise of the RENDERED frames with ffmpeg atadenoise, applied per shot
    # segment so it never smears across a hard cut. The filtered frames REPLACE
    # the raw ones in out/frames — what the gate measures is what ships.
    import subprocess as _sp, shutil as _sh
    ATA = "atadenoise=0a=0.03:0b=0.06:1a=0.03:1b=0.06:2a=0.03:2b=0.06:s=7"
    TD = os.path.join(OUT, "frames_td"); os.makedirs(TD, exist_ok=True)
    done = []
    for (a, b, _e, _ff) in SHOTS:
        lo, hi = max(a, FRAMES[0]), min(b, FRAMES[-1])
        if hi - lo < 2: continue
        _sp.run(["ffmpeg", "-v", "error", "-y", "-framerate", "30", "-start_number", str(lo),
                 "-i", os.path.join(FR, "f%04d.png"),
                 "-vf", "format=gbrp16le,%s,format=rgb48le" % ATA,
                 "-start_number", str(lo), os.path.join(TD, "f%04d.png")], check=True)
        done.extend(range(lo, hi + 1))
        print("tdenoise segment %d-%d ok" % (lo, hi), flush=True)
    for f in done:
        _sh.move(os.path.join(TD, "f%04d.png" % f), os.path.join(FR, "f%04d.png" % f))
    os.rmdir(TD)
    print("TDENOISE DONE %d frames" % len(done), flush=True)
print("SECTION %s DONE %d frames %.1fs" % (SEC, len(FRAMES), time.time() - t0), flush=True)
