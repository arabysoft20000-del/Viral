"""Target Fixation — REBUILD (acting-first): shot data for the DIRECTOR'S SCENARIO.

The contract is DIRECTOR_SCENARIO.md (Morgathia, approved by Araby 2026-12-10 with full
directorial authority): 22 shots in 5 movements, EVERY phrase performed by its owner
(face/body/gaze), the blink device (no blink f197..f941, first blink on «الخلاصة» f942 —
enforced in tf_section.py), shot 8 = TWO look-away attempts, shot 11 = unaware face in
foreground + hand drifting behind his focus, shot 16 = eye and hand micro-move in the
same frames, shot 7 = tree speck in the eyes (drawer "refl" face param, painted via
tf_lib.paint_faces' extra hook in tf_section.py), shot 22 mirrors shot 1.

Sections follow the scenario's movements (5 render legs):
  S1 f1-192   shots 1-6   (joy -> shock -> the yank)
  S2 f193-418 shots 7-10  (the stare, the war, the approach, the profile)
  S3 f419-665 shots 11-13 (the irony, the naming diagram, the snatch)
  S4 f666-941 shots 14-16 (the body dragged, the calm exception, eye+hand one piece)
  S5 f942-1212 shots 17-22 (the blink, the tear-away, the opening, the release)
All frames GLOBAL (f = round(s*30)+1 on Araby's take). World: road +Y, tree (0.6, 75),
sign (5.6, 61), car lane x=+1.7 -> swerve right -> drift back toward the tree -> pass on
the LEFT gap. The car path is ONE global track (same key positions/timings as the
approved build) so section boundaries can never break its continuity.
Camera keys: (frame, loc, aim, lens) for _RideCam; loc/aim may be callables of frame."""
import math
from mathutils import Vector
import tf_lib as TF
import toonrig as TR

RANGES = {"S1": (1, 192), "S2": (193, 418), "S3": (419, 665), "S4": (666, 941), "S5": (942, 1212)}
TREE = Vector((TF.TREE_XY[0], TF.TREE_XY[1], 0.0))
GZ = TF.gz


def _track(keys):
    """keys [(f, v)] -> fn(f) via the rig's monotone cubic"""
    ks = [(float(f), float(v)) for f, v in keys]
    return lambda f: TR.mono_cubic(ks, float(f))


def _car(xk, yk):
    fx, fy = _track(xk), _track(yk)
    cache = {}
    def fn(f):
        x, y = fx(f), fy(f)
        x2, y2 = fx(f + 1), fy(f + 1)
        yaw = math.degrees(math.atan2(-(x2 - x), (y2 - y))) if (x2 - x) or (y2 - y) else 0.0
        if not cache:
            px, py, acc = fx(1), fy(1), 0.0
            for g in range(1, f + 1):
                qx, qy = fx(g), fy(g); acc += math.hypot(qx - px, qy - py); px, py = qx, qy
            cache["t"] = acc; cache["f"] = f
        else:
            px, py, acc = fx(cache["f"]), fy(cache["f"]), cache["t"]
            step = 1 if f > cache["f"] else -1
            for g in range(cache["f"] + step, f + step, step):
                qx, qy = fx(g), fy(g); acc += step * math.hypot(qx - px, qy - py); px, py = qx, qy
            cache["t"] = acc; cache["f"] = f
        steer = max(-70.0, min(70.0, -yaw * 6.0))
        return (Vector((x, y, GZ(x, y) + 0.02)), yaw, steer, cache["t"])
    return fn


# ONE global car path (the approved choreography, merged): lane 1.7, the f60/61 knot is
# the designed cut spike (eyeballed clean in the old build), swerve right f119-239, drift
# back toward the tree f316-744, the pass on the left gap f1000-1073, away to f1212.
_CAR_X = [(1, 1.7), (119, 1.7), (239, 2.3), (316, 2.3), (370, 1.9), (522, 1.35), (592, 1.3),
          (744, 1.05), (941, 0.95), (1000, 0.95), (1073, -1.6), (1212, -0.5)]
_CAR_Y = [(1, -30.0), (60, -8.0), (61, 8.0), (119, 20.0), (120, 26.0), (239, 36.0), (316, 41.0),
          (370, 47.0), (522, 53.0), (592, 55.0), (744, 59.0), (823, 63.0), (941, 68.0),
          (1014, 71.5), (1073, 76.5), (1212, 95.0)]
_CAR_FN = _car(_CAR_X, _CAR_Y)


def car_tracks(sec):
    return _CAR_FN


# extra steering (deg) on top of the path-derived steer: the shot-6 YANK, the shot-11
# creep, the shot-16 eye+hand micro-gesture (keys land on the SAME frames as the look
# keys in ACTING S4 — eye and hand move as one piece, per the scenario).
_STEER_KEYS = [(127, 0.0), (136, 34.0), (150, 40.0), (168, 26.0), (185, 6.0), (193, 0.0),
               (455, 0.0), (480, -7.0), (513, -9.0), (522, -4.0), (530, 0.0),
               (690, 0.0), (720, -5.0), (759, -3.0), (770, 0.0),
               (850, 3.0), (856, 0.0), (884, 3.5), (890, 0.0), (913, 4.5), (920, 0.0)]
_steer_fn = _track(_STEER_KEYS)


def steer_add(f):
    return _steer_fn(f)


def _carpos(sec):
    return lambda f: _CAR_FN(f)[0]


def _head(sec):
    cp = _carpos(sec)
    return lambda f: cp(f) + Vector((-0.42, -0.36, 1.33))


def _ss(u):
    u = max(0.0, min(1.0, u)); return u * u * u * (u * (u * 6 - 15) + 10)


def _raw_cameras(sec):
    """[(f0, f1, raw_keys, focus_fn)] — segments tile the section; cuts land on the
    scenario's phrase starts. look convention (cockpit cameras): + = toward the tree."""
    C = _carpos(sec); H = _head(sec)
    rel = lambda dx, dy, dz: (lambda f: C(f) + Vector((dx, dy, dz)))
    Wp = lambda f: C(f) + Vector((-0.42, 0.48, 1.16))          # steering wheel centre
    EYE = lambda f: C(f) + Vector((-0.42, -0.30, 1.47))        # eye line (shot 7 ECU aim: eyes only, mouth cropped out)
    treeAim = lambda f: Vector((TREE.x, TREE.y, 2.6))
    carC = lambda f: C(f) + Vector((0, 1, 0.8))
    aim6 = lambda f: Wp(f).lerp(H(f), _ss((f - 130) / 28.0))   # shot 6: wheel -> face
    aim11 = lambda f: H(f).lerp(C(f) + Vector((-0.42, 0.44, 1.20)), _ss((f - 455) / 45.0))
    aim12 = lambda f: Vector(((C(f).x + TREE.x) / 2, (C(f).y + TREE.y) / 2, 0.8))
    aimB8 = lambda f: C(f) + Vector((-0.42, 0.08, 1.35))
    aimB9 = lambda f: C(f) + Vector((0, 2.2, 1.0))
    aimB10 = lambda f: C(f) + Vector((-0.42, 0.05, 1.29))
    aimB14 = lambda f: C(f) + Vector((-0.42, 0.10, 1.24))
    aimB15 = lambda f: C(f) + Vector((1.35, 1.0, 1.02))
    aimB16 = lambda f: C(f) + Vector((-0.42, 0.16, 1.235))     # between face and wheel
    aimB19 = lambda f: C(f) + Vector((-0.55, 9.5, 0.9))        # the open gap ahead
    aimB20 = lambda f: C(f) + Vector((-0.42, 0.48, 1.15))
    if sec == "S1":
        return [
            # shots 1+2: face-level tracking from outside the car — HE is the first
            # shot, enjoying the speed; the same move breathes through the gap
            (1, 60, [(1, rel(-2.7, 2.3, 1.46), H, 40),
                     (30, rel(-2.45, 2.0, 1.44), H, 42),
                     (60, rel(-2.25, 1.8, 1.43), H, 44)], H),
            # shot 3: over his shoulder — the tree stands in his road; he hasn't seen it
            (61, 85, [(61, rel(0.38, -1.25, 1.64), treeAim, 33),
                      (85, rel(0.33, -1.08, 1.60), treeAim, 35)], treeAim),
            # shots 4+5: the shock fills the frame, then the face FREEZES in it.
            # Camera rides a touch HIGH (proof v2: from level, the cap brim eats the
            # brow band — a slight top angle + the cap-lift key bares the brows).
            (86, 126, [(86, rel(-0.92, 1.02, 1.60), H, 48),
                       (104, rel(-0.86, 0.96, 1.58), H, 50),
                       (126, rel(-0.82, 0.92, 1.57), H, 51)], H),
            # shot 6: hands yank the wheel (front-left, close — wheel + both hands
            # fill the frame), the camera rises from the wheel to his strained face
            (127, 192, [(127, rel(-1.05, 0.72, 1.46), aim6, 35),
                        (158, rel(-0.86, 0.86, 1.52), aim6, 37),
                        (192, rel(-0.72, 0.92, 1.54), aim6, 38)], aim6),
        ]
    if sec == "S2":
        return [
            # shot 7: EXTREME close on the eyes (scenario: «عينيه بس») — the aim sits
            # ON the eye line so the mouth rides to the bottom edge; the tree speck
            # lives in the pupils (refl). Proof v1 (1.04m) framed the whole face and
            # the talking grin broke the stare; v2/v3 tried 0.46-0.67m and the frame
            # went black under the cap (proximity failure, cause unproven) — so this
            # framing returns to the v1-proven ~1.0m distance and wins the crop by
            # AIM (eye line at frame centre), not by moving in.
            (193, 240, [(193, rel(-0.58, 0.62, 1.49), EYE, 56),
                        (240, rel(-0.56, 0.60, 1.485), EYE, 57)], EYE),
            # shot 8: the war — MCU (the old B4 geometry, proven), two attempts
            (241, 316, [(241, rel(-1.30, 1.42, 1.56), aimB8, 33),
                        (316, rel(-1.16, 1.26, 1.53), aimB8, 35)], H),
            # shot 9: left-side tracking — the tree grows ahead over the car
            (317, 376, [(317, rel(-5.4, 0.8, 1.55), aimB9, 29),
                        (376, rel(-4.9, 0.4, 1.50), aimB9, 31)], carC),
            # shot 10: side close — his eye tied to the tree, background falls soft
            (377, 418, [(377, rel(-1.58, 0.55, 1.53), aimB10, 38),
                        (418, rel(-1.50, 0.48, 1.52), aimB10, 39)], H),
        ]
    if sec == "S3":
        return [
            # shot 11: THE IRONY — his unaware face big in the foreground (focus on
            # HIM), the camera sinks eye -> hand while the hand drifts behind his focus
            (419, 522, [(419, rel(-1.60, 2.00, 1.55), aim11, 30),
                        (470, rel(-1.38, 1.62, 1.50), aim11, 33),
                        (522, rel(-1.18, 1.30, 1.44), aim11, 36)], H),
            # shot 12: the naming — aerial diagram, car + tree + the sight line
            (523, 592, [(523, rel(-6.5, -7.5, 12.5), aim12, 26),
                        (592, rel(-8.5, -10.0, 16.0), aim12, 24)], carC),
            # shot 13: back on his face — the fear has changed into painful focus
            (593, 665, [(593, rel(-1.06, 1.16, 1.53), H, 42),
                        (665, rel(-0.96, 1.06, 1.51), H, 44)], H),
        ]
    if sec == "S4":
        return [
            # shot 14: wider inside — the whole BODY leans toward the tree
            (666, 759, [(666, rel(-1.52, 1.62, 1.52), aimB14, 34),
                        (759, rel(-1.40, 1.48, 1.50), aimB14, 35)], H),
            # shot 15: the calm exception (the old B9 geometry — the sign reads)
            (760, 823, [(760, rel(-6.4, 10.5, 2.5), aimB15, 27),
                        (823, rel(-8.2, 13.4, 3.1), aimB15, 25)], carC),
            # shot 16: eye top of frame, hand bottom — ONE composition, one gesture
            (824, 941, [(824, rel(-1.38, 1.52, 1.68), aimB16, 35),
                        (890, rel(-1.28, 1.40, 1.65), aimB16, 37),
                        (941, rel(-1.20, 1.32, 1.63), aimB16, 38)], aimB16),
        ]
    if sec == "S5":
        return [
            # shot 17: «الخلاصة» — stillness, then the FIRST BLINK (gate-forced, f946)
            (942, 961, [(942, rel(-1.02, 1.12, 1.53), H, 42),
                        (961, rel(-0.99, 1.09, 1.525), H, 43)], H),
            # shot 18: the tear-away — the eyes drag off the tree with visible effort
            (962, 1014, [(962, rel(-0.97, 1.06, 1.515), H, 44),
                         (1014, rel(-0.90, 0.99, 1.505), H, 46)], H),
            # shot 19: over his shoulder the open road unfolds, his face at the edge
            (1015, 1078, [(1015, rel(-1.18, -0.88, 1.60), aimB19, 30),
                          (1078, rel(-1.10, -0.80, 1.58), aimB19, 31)], aimB19),
            # shot 20: the hands let go of their tension (shoulders drop, wheel steadies)
            (1079, 1109, [(1079, rel(0.40, 0.05, 1.32), aimB20, 37),
                          (1109, rel(0.38, 0.08, 1.33), aimB20, 38)], aimB20),
            # shot 21: wide — his body settles upright, the car takes the open road
            (1110, 1159, [(1110, rel(-5.6, 2.6, 2.05), carC, 28),
                          (1159, rel(-4.8, 3.6, 2.45), carC, 27)], carC),
            # shot 22: MIRROR of shot 1 — same framing, the calm smile this time
            (1160, 1212, [(1160, rel(-2.7, 2.3, 1.46), H, 40),
                          (1190, rel(-2.45, 2.0, 1.44), H, 42),
                          (1212, rel(-2.25, 1.8, 1.43), H, 44)], H),
        ]
    raise ValueError(sec)


def _smoother(t):
    t = max(0.0, min(1.0, t)); return t * t * t * (t * (t * 6 - 15) + 10)


class _RideCam:
    """EaseCam semantics (smootherstep between keys, zero speed at keys), but a
    callable key loc/aim is evaluated AT THE QUERY FRAME, not baked at its key
    frame. (Root-cause fix from the old build, kept: baking riding keys made the
    camera follow a lerp of car positions while the car followed its cubic path;
    the two diverged mid-segment and the driver slid out of frame.)"""

    def __init__(self, raw):
        self.raw = [(float(f), l, t, float(n)) for (f, l, t, n) in raw]

    def _ev(self, k, f):
        _, l, t, _ = k
        L = l(f) if callable(l) else Vector(l)
        A = t(f) if callable(t) else Vector(t)
        return L, A

    def at(self, f):
        K = self.raw
        if f <= K[0][0]:
            L, A = self._ev(K[0], f); return L, A, K[0][3]
        if f >= K[-1][0]:
            L, A = self._ev(K[-1], f); return L, A, K[-1][3]
        i = max(j for j in range(len(K) - 1) if K[j][0] <= f)
        u = _smoother((f - K[i][0]) / (K[i + 1][0] - K[i][0]))
        L0, A0 = self._ev(K[i], f); L1, A1 = self._ev(K[i + 1], f)
        return L0.lerp(L1, u), A0.lerp(A1, u), K[i][3] + (K[i + 1][3] - K[i][3]) * u


def cameras(sec):
    """[(f0, f1, cam, focus_fn)] — cam.at(f) -> (loc, aim, lens); riding keys track."""
    return [(a, b, _RideCam(raw), ff) for a, b, raw, ff in _raw_cameras(sec)]


# ------------------------------------------------------------------ acting
# The performance score, per section (global frames). Face channels ride on top of the
# lipsync (which owns the mouth on word frames — eyes/brows/body carry the acting there,
# exactly as the scenario directs). look: + = toward the tree in cockpit views.
ACTING = {
    "S1": [
        (1, dict(eo=0.85, ew=0.1, mo_smile=0.45, look=0.05, brow_lift=0.15)),   # joy, one hand on the door (grab wrap)
        (30, dict(mo_smile=0.5)), (52, dict(mo_smile=0.55)),
        (55, dict(mo_smile=0.62, brow_lift=0.2)),                               # shot 2: the smile grows — last safe moment
        (61, dict(eo=0.85, look=0.1, tilt=-2.0)),                               # shot 3: head high, hasn't seen it
        (80, dict(eo=0.95, ew=0.5, brow_lift=0.45)),                            # «شجرة» lands — registering
        (86, dict(eo=1.0, ew=1.0, brow_lift=1.0, arc=0.1,
                  mo_open=0.45, mo_smile=-0.25, mo_teeth=0.25, hop=0.02, squash=0.97)),  # shot 4: SHOCK — brows max, mouth acted (no lipsync on this phrase). NO hat_lift: the rig adds it as a world-space forward slide, not a rise — proof v2-v4 showed it drags the cap over the face and shadows the ECU black.
        (92, dict(hop=0.0, squash=1.0)),                                         # the jolt settles, the face doesn't
        (110, dict(eo=1.0, ew=0.95, brow_lift=0.95, mo_open=0.4, mo_smile=-0.25)),  # shot 5: frozen in it
        (120, dict(mo_open=0.42, mo_smile=-0.3)),
        (127, dict(lean=-6.0, tilt=-5.0, mo_teeth=0.9, brow=-0.35, eo=1.0, ew=0.85, hat_lift=0.04)),  # shot 6: the yank, teeth gritted
        (145, dict(lean=4.0, tilt=3.0, mo_teeth=0.9)),                           # his whole body throws with the wheel
        (170, dict(lean=2.5, tilt=2.0, mo_teeth=0.8, ew=0.85, brow=-0.3)),       # strain SUSTAINED (v1 relaxed into calm — wrong)
        (192, dict(eo=1.0, ew=0.85, look=0.5, brow=-0.2, mo_teeth=0.5)),         # eyes already locking (shot 7 next)
    ],
    "S2": [
        (193, dict(eo=1.0, ew=0.85, look=0.5, brow_lift=0.6)),                  # shot 7: THE STARE (refl in the eyes)
        (215, dict(brow_lift=0.55, look=0.52)),
        (240, dict(look=0.55)),
        (252, dict(look=-0.85, hdx=-0.05, tilt=-3.0)),                          # shot 8 attempt 1: head starts to the road
        (266, dict(look=-0.85)),
        (278, dict(look=0.6, hdx=0.0, tilt=0.0, brow_lift=0.65)),               # SNAP back — the eyes win
        (292, dict(look=0.6)),
        (296, dict(look=-0.9, hdx=-0.09, tilt=-5.0, lean=-3.5)),                # attempt 2: bigger — shoulder joins
        (306, dict(look=-0.9)),
        (312, dict(look=0.62, hdx=0.0, tilt=0.0, lean=0.0, brow_lift=0.7, ew=0.9)),  # SNAP back, harder
        (317, dict(look=0.55, brow=-0.3, mo_asym=0.55)),                        # shot 9: the approach
        (355, dict(ew=0.75, brow=-0.35)),
        (377, dict(eo=1.0, ew=0.6, look=0.55, brow=-0.25)),                      # shot 10: tied to the tree
        (405, dict(ew=0.65)),
        (418, dict(look=0.55)),
    ],
    "S3": [
        (419, dict(eo=0.82, ew=0.2, brow_lift=0.1, brow=0.0, look=0.3, mo_asym=0.35)),  # shot 11: LOOSE, unaware
        (432, dict(sweat=1.0)),                                                 # «المرعب» — the bead he doesn't feel
        (470, dict(look=0.34)), (505, dict(sweat=1.0, look=0.36)), (520, dict(sweat=0.0)),
        (523, dict(eo=0.9, ew=0.4, look=0.45)),                                 # shot 12: the diagram (face small, still bound)
        (593, dict(eo=1.0, ew=0.55, brow=-0.45, brow_lift=0.15, look=0.55)),    # shot 13: painful focus
        (614, dict(look=0.55)),
        (620, dict(look=-0.2)),                                                 # «يتخطف» — a micro-move toward the open road
        (628, dict(look=0.55, brow=-0.5)),                                      # snatched back
        (650, dict(brow=-0.45)),
        (665, dict(look=0.55)),
    ],
    "S4": [
        (666, dict(lean=3.0, brow=-0.3, look=0.5, eo=0.98, ew=0.6)),            # shot 14: the body starts to go
        (700, dict(lean=6.5, hop=-0.02)),
        (724, dict(lean=8.0, brow_lift=0.5, ew=0.85)),                           # «غصب عنك» — he NOTICES, fear doubles
        (744, dict(lean=7.5)), (759, dict(lean=6.0)),
        (760, dict(lean=0.5, eo=0.85, ew=0.15, brow=0.0, brow_lift=0.1, look=0.3, mo_smile=0.3)),  # shot 15: calm
        (765, dict(look=0.95)), (782, dict(look=0.95, brow_lift=0.3)),           # the glance at the sign
        (790, dict(look=0.2, hop=0.03, mo_smile=0.35)),                          # the shrug
        (806, dict(hop=0.0)), (823, dict(look=0.4)),
        (824, dict(eo=0.98, ew=0.65, look=0.5, brow=-0.2, lean=0.0, hop=0.0)),   # shot 16: danger returns
        (850, dict(look=0.58)), (880, dict(look=0.5)), (884, dict(look=0.6)),    # eye micros (steer micros on the same frames)
        (905, dict(lean=2.0, look=0.7)),
        (913, dict(look=0.78, ew=0.8)),                                          # «حتة واحدة» — eye+hand, one gesture
        (930, dict(look=0.75, eo=1.0, ew=0.8)), (941, dict(look=0.72)),
    ],
    "S5": [
        (942, dict(eo=1.0, ew=0.7, look=0.6, brow=-0.2)),                        # shot 17: the stare holds into «الخلاصة»
        (952, dict(brow_lift=0.3, ew=0.5)),                                      # relief dawning (the blink itself is gate-forced @946)
        (962, dict(look=0.6, brow=-0.35, brow_lift=0.35, tilt=2.0)),             # shot 18: the tear-away begins — effort
        (968, dict(look=0.46)), (974, dict(look=0.28)), (980, dict(look=0.05)),
        (985, dict(hdy=0.035)),                                                  # the chin lifts against the magnet
        (986, dict(look=-0.25)), (990, dict(tilt=-3.0)), (992, dict(look=-0.52)),
        (998, dict(look=-0.72)), (1005, dict(look=-0.78)),
        (1014, dict(look=-0.75, mo_smile=0.4, ew=0.35, eo=0.9, brow=0.0)),       # held on the gap
        (1030, dict(mo_smile=0.5, brow_lift=0.35)),                              # shot 19: wonder — there IS a road
        (1079, dict(lean=1.5, hop=0.0)),                                         # shot 20: the release reaches the body
        (1090, dict(lean=0.3, hop=-0.015, mo_smile=0.5)),                        # shoulders drop
        (1110, dict(lean=0.0, mo_smile=0.55, look=-0.5)),                        # shot 21: upright, confident
        (1140, dict(mo_smile=0.6)),
        (1160, dict(eo=0.85, ew=0.1, mo_smile=0.55, look=-0.3, brow_lift=0.15)),  # shot 22: shot 1's mirror, calm
        (1190, dict(mo_smile=0.6)), (1212, dict(mo_smile=0.6, look=-0.25)),
    ],
}


def thread(sec):
    """the sight-line gag, now on shot 12 (the naming diagram): a thin line from his
    eye-line to the tree, seen from above. Returns (f0, f1, mode) or None."""
    return (523, 592, "tree") if sec == "S3" else None


# card tilt (Araby's GO from the old build): the driver card pitches toward the camera
# in the one steep top-down shot — shot 12's aerial — so he never reads as paper.
TILT = {"S3": (523, 592, 40.0)}

# preview clips (tf_section.py --clip NAME): frame ranges per section
CLIPS = {
    "proof": {"S1": (86, 192), "S2": (193, 231)},       # shots 4+5+6+7: shock -> fixation (Araby's proof)
    "beats": {"S1": (61, 85), "S2": (241, 316), "S3": (419, 522), "S4": (824, 941), "S5": (942, 1014)},  # one key beat per section, one dispatch
    "reveal": {"S1": (61, 85)},                          # shot 3
    "war": {"S2": (241, 316)},                           # shot 8
    "irony": {"S3": (419, 522)},                         # shot 11
    "onepiece": {"S4": (824, 941)},                      # shot 16
    "release": {"S5": (942, 1014)},                      # shots 17+18
}

# stills for QA verification of the film cameras (tf_section.py --qa)
QA_FRAMES = {"S1": [30, 70, 100, 150], "S2": [205, 230, 262, 300], "S3": [450, 560, 630],
             "S4": [700, 790, 913], "S5": [946, 985, 1100, 1180]}
