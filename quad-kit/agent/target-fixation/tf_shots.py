"""Target Fixation — shot data: car tracks, cameras, acting keys per section.
All frames are GLOBAL (f = round(s*30)+1 on Araby's take). World: road +Y, tree (0.6, 75),
sign (5.6, 61), car lane x=+1.7. Camera keys: (frame, loc, aim, lens) for shotlib.EaseCam;
loc/aim may be functions of the car position at that frame (tracked shots) — resolved by
cameras() into plain EaseCams per section run."""
import math
from mathutils import Vector
import tf_lib as TF
from shotlib import EaseCam
import toonrig as TR

RANGES = {"S1": (1, 119), "S2": (120, 370), "S3": (371, 744), "S4": (745, 941), "S5": (942, 1212)}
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
        # yaw from the path tangent; travel = accumulated path length (numeric)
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


# car paths per section: (x keys, y keys) in global frames
_CAR_KEYS = {
    "S1": ([(1, 1.7), (119, 1.7)], [(1, -30.0), (60, -8.0), (61, 8.0), (119, 20.0)]),
    "S2": ([(120, 1.7), (239, 2.3), (316, 2.3), (370, 1.9)],
           [(120, 26.0), (239, 36.0), (316, 41.0), (370, 47.0)]),
    "S3": ([(371, 1.9), (522, 1.35), (592, 1.3), (744, 1.05)],
           [(371, 47.0), (522, 53.0), (592, 55.0), (744, 59.0)]),
    "S4": ([(745, 1.05), (941, 0.95)], [(745, 59.0), (823, 63.0), (941, 68.0)]),
    "S5": ([(942, 0.95), (1000, 0.95), (1073, -1.6), (1212, -0.5)],
           [(942, 68.0), (1014, 71.5), (1073, 76.5), (1212, 95.0)]),
}


def car_tracks(sec):
    xk, yk = _CAR_KEYS[sec]
    return _car(xk, yk)


def _carpos(sec):
    fn = car_tracks(sec)
    return lambda f: fn(f)[0]


def _head(sec):
    cp = _carpos(sec)
    return lambda f: cp(f) + Vector((-0.42, -0.36, 1.33))


def _tree_top(f):
    return Vector((TREE.x, TREE.y, 4.6))


def _raw_cameras(sec):
    """[(f0, f1, raw_keys, focus_fn)] — a key's loc/aim may be a callable of frame
    (car-riding shots); cameras() below bakes them into plain EaseCams."""
    C = _carpos(sec); H = _head(sec)
    H3 = lambda f: H(f) + Vector((0, 0, -0.08))   # B3 caption-clearing aim (see S2)
    rel = lambda dx, dy, dz: (lambda f: C(f) + Vector((dx, dy, dz)))
    if sec == "S1":
        return [
            # B1 aerial: aim TRACKS the car (first version aimed ahead of it and the car
            # left the frame entirely — caught in the S1 preview frames)
            (1, 60, [(1, (13, -38, 20), rel(0, 1.5, 0.3), 26),
                     (30, (9.5, -25, 12), rel(0, 1.0, 0.3), 30),
                     (60, (6.5, -13.5, 6.5), rel(0, 0.5, 0.3), 34)], lambda f: C(f)),
            # B2: a real push (start farther, end closer). Camera audit R1: focus on the
            # CAR, not _tree_top — the tree is ~174 deg off-axis and never in this frame;
            # tree focus put the car inside the near focus limit for the back half.
            # R6: mid key 86 -> 76 so the stop lands before "شجرة" (f80).
            (61, 119, [(61, rel(6.2, 16.0, 3.2), rel(0.2, 4.6, 1.1), 30),
                       (76, rel(5.2, 13.5, 2.8), rel(0.2, 4.3, 1.1), 33),
                       (119, rel(4.4, 11.5, 2.4), rel(0.2, 4.0, 1.1), 36)], lambda f: C(f)),
        ]
    if sec == "S2":
        return [
            # B3 interior slide. Camera audit R3: inserted f193 key so the move LANDS
            # 12 f before the stare snap "اتسمرت" (f205) instead of sliding through it.
            # Caption fix (finisher, §5): the assembled film showed the 70% caption
            # line grazing the bottom edge of his chin in this close framing — aim
            # 0.08 m below the head centre so the face rides ~10% higher and the
            # chin clears the caption band. Focus stays on H (his face).
            (120, 239, [(120, rel(0.55, -0.05, 1.52), H3, 30),
                        (160, rel(0.48, 0.25, 1.51), H3, 32),
                        (193, rel(0.44, 0.38, 1.505), H3, 34),
                        (239, rel(0.40, 0.52, 1.50), H3, 34)], H),
            # B4 eyes MCU. Visual QA (c): board frame put his chin at ~78-80% (inside the
            # 70% caption band) — pulled back + widened so the lower face clears the band.
            (240, 316, [(240, rel(-1.30, 1.42, 1.56), rel(-0.42, 0.08, 1.35), 33),
                        (316, rel(-1.16, 1.26, 1.53), rel(-0.42, 0.10, 1.36), 35)], H),
            (317, 370, [(317, rel(6.8, -3.0, 1.7), rel(0, 2, 0.9), 30),
                        (370, rel(6.4, -1.0, 1.6), rel(0, 3, 0.9), 32)], lambda f: C(f) + Vector((0, 1, 0.8))),
        ]
    if sec == "S3":
        return [
            # B6: aim nudged down 0.03 (visual QA minor: wheel rim grazed the caption band)
            (371, 522, [(371, rel(-1.6, 2.0, 1.55), rel(-0.4, 0.1, 1.27), 30),
                        (450, rel(-1.15, 1.45, 1.5), rel(-0.42, 0.1, 1.30), 35),
                        (522, rel(-0.88, 1.05, 1.47), rel(-0.42, 0.1, 1.32), 40)], H),
            # B7 wide pull. Camera audit R2(b): key1 moved closer so the pull rate
            # registers (zoom -11 -> -14.7%/s) for the pooled pull-out quota.
            (523, 592, [(523, (-11.8, 45.5, 4.7), (0.4, 64, 1.2), 26),
                        (592, (-16.5, 41, 6.4), (0.4, 65, 1.2), 24)], lambda f: C(f) + Vector((0, 4, 0.6))),
            (593, 744, [(593, rel(-1.60, 1.35, 1.52), rel(-0.42, 0.05, 1.27), 36),
                        (670, rel(-1.52, 1.28, 1.50), rel(-0.42, 0.05, 1.28), 37),
                        (744, rel(-1.46, 1.22, 1.50), rel(-0.42, 0.05, 1.27), 38)], H),
        ]
    if sec == "S4":
        return [
            # B9 sign beat. Visual QA (d): the old front-right camera left the roadside
            # sign ~25 deg off-axis = out of frame for the f763-782 glance. Camera moved
            # front-LEFT, aimed right of the car so the sign reads behind it; camera
            # audit R2(a) folded in: the move is now a gentle PULL (lens/dist) toward
            # the pooled pull-out quota instead of the old +5.4%/s push.
            (745, 823, [(745, rel(-6.4, 10.5, 2.5), rel(1.4, 1.0, 1.05), 27),
                        (823, rel(-8.2, 13.4, 3.1), rel(1.3, 1.0, 1.0), 25)], lambda f: C(f) + Vector((0, 1, 0.8))),
            # B10: camera audit R4 — key2 stop 890 -> 901, lands 12 f before the
            # "حتة واحدة" eye+hand gesture (f913) instead of 23 f.
            (824, 941, [(824, rel(-3.4, 6.8, 1.85), rel(-0.3, 0.2, 1.15), 30),
                        (901, rel(-2.7, 5.2, 1.7), rel(-0.35, 0.2, 1.22), 33),
                        (941, rel(-2.15, 4.1, 1.62), rel(-0.4, 0.15, 1.28), 36)], H),
        ]
    if sec == "S5":
        return [
            # B11a: aim nudged down 0.03 (visual QA minor: wheel rim grazed the band)
            (942, 1014, [(942, rel(-1.1, 1.25, 1.52), rel(-0.42, 0.1, 1.31), 38),
                         (1014, rel(-0.98, 1.1, 1.5), rel(-0.42, 0.1, 1.32), 40)], H),
            (1015, 1073, [(1015, rel(-5.6, 2.6, 2.10), rel(-0.2, 0.6, 0.85), 28),
                          (1073, rel(-5.2, 3.8, 1.95), rel(-0.2, 0.6, 0.85), 30)], lambda f: C(f) + Vector((0, 1, 0.8))),
            (1074, 1212, [(1074, rel(5.2, 3.5, 1.8), rel(0, 2, 0.9), 32),
                          (1140, rel(9.0, -4.0, 6.5), rel(0, 3, 0.6), 27),
                          (1212, rel(13.0, -13.0, 13.5), rel(0, 4, 0.4), 23)], lambda f: C(f) + Vector((0, 2, 0.5))),
        ]
    raise ValueError(sec)


def _smoother(t):
    t = max(0.0, min(1.0, t)); return t * t * t * (t * (t * 6 - 15) + 10)


class _RideCam:
    """EaseCam semantics (smootherstep between keys, zero speed at keys), but a
    callable key loc/aim is evaluated AT THE QUERY FRAME, not baked at its key
    frame. ROOT-CAUSE FIX (2026-12-09, finisher): the old cameras() baked rel()/H
    keys at their key frames, so the camera followed a smootherstep lerp of car
    positions while the car (and the driver on it) followed the mono_cubic path;
    the two diverged mid-segment — B1's aim led the car ~5 m by f45 (car exits
    frame f44+) and in B3 the driver slid out of frame f198-212, right across the
    f205 stare snap. Evaluating riding keys per frame makes the camera track the
    car's true path exactly; at key frames the values are identical to before."""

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
# Face/body keys per section (global frames). look: + = pupils screen-right.
# The tree sits screen-LEFT of his lane in exterior views; in cockpit views (camera on his
# right/passenger side) the tree ahead reads screen-right — tune after previews.
ACTING = {
    "S1": [(1, dict(mo_smile=0.25, look=0.1)), (61, dict(eo=0.9, brow_lift=0.3)),
           (80, dict(eo=1.0, ew=0.7, brow_lift=0.55, mo_smile=0.0)), (110, dict(eo=0.95, ew=0.6))],
    "S2": [(120, dict(mo_smile=0.2, look=0.2)),
           (127, dict(lean=-5, tilt=-4)), (150, dict(lean=2, tilt=1)),            # the yank + settle
           (196, dict(eo=0.9, brow=0.2)), (205, dict(eo=1.0, ew=0.85, brow_lift=0.6, mo_smile=-0.1, look=0.55)),
           (231, dict(eo=1.0, ew=0.85, look=0.55)),
           (240, dict(look=0.55)), (250, dict(look=-0.8)), (266, dict(look=-0.8)),   # dart to the open road
           (280, dict(look=0.6)), (292, dict(look=0.6)), (296, dict(look=-0.7)),    # snap back; again, faster
           (303, dict(look=-0.7)), (307, dict(look=0.6)), (316, dict(look=0.6, eo=0.95, ew=0.7)),
           (330, dict(brow=-0.3, mo_smile=-0.15)), (370, dict(look=0.5))],
    "S3": [(371, dict(look=0.55, eo=1.0, ew=0.8, brow_lift=0.4, mo_smile=-0.1)),
           (432, dict(sweat=1.0)), (470, dict(sweat=1.0, brow=-0.35)), (505, dict(sweat=0.0, brow=-0.2)),
           (523, dict(eo=0.85, ew=0.3, brow_lift=0.2, mo_smile=0.05)),               # the naming beat breathes
           (560, dict(look=0.3)), (592, dict(look=0.45)),
           (593, dict(look=0.5, eo=0.95, ew=0.6)), (621, dict(brow=-0.3)),
           (680, dict(lean=2.5)), (720, dict(lean=2.5, brow=-0.4)), (744, dict(lean=0.5))],
    "S4": [(745, dict(look=0.4, eo=0.9, ew=0.5)),
           (763, dict(look=0.95)), (782, dict(look=0.95, brow_lift=0.3)),           # glance at the sign
           (790, dict(look=0.2, brow_lift=0.45, mo_smile=0.3, hop=0.03)),           # shrug
           (806, dict(hop=0.0, mo_smile=0.15)), (823, dict(look=0.45)),
           (824, dict(eo=0.95, ew=0.65, look=0.5)), (880, dict(brow=-0.3)),
           (905, dict(look=0.75, lean=2.0)), (930, dict(look=0.75, eo=1.0, ew=0.8)),  # eye+hand as one
           (941, dict(brow=-0.2))],
    "S5": [(942, dict(look=0.6, eo=0.95, ew=0.7, brow=-0.25)),
           (963, dict(look=-0.75, brow_lift=0.35)),                                  # شيل عينك — eyes leave the tree
           (990, dict(look=-0.75, mo_smile=0.35, eo=0.9, ew=0.3)),                   # hold on the gap
           (1014, dict(look=-0.6, mo_smile=0.45)),
           (1030, dict(lean=-3)), (1073, dict(lean=0, mo_smile=0.6, brow_lift=0.2)),
           (1120, dict(mo_smile=0.65)), (1180, dict(mo_smile=0.7, look=-0.2)), (1212, dict(mo_smile=0.7))],
}


def thread(sec):
    return (615, 744) if sec == "S3" else None


# stills for QA verification of the film cameras (tf_section.py --qa)
QA_FRAMES = {"S1": [35, 61, 90, 119], "S2": [205, 230, 255], "S3": [450, 680],
             "S4": [765, 790], "S5": [975]}
