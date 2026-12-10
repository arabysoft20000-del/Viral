"""Character card drawer (Redrawn, 2026-12-09): one of Araby's spec JSONs -> the Cartoon Shorts Kit's rig parts.

    python draw.py parts SPEC.json [SPEC.json ...] --out OUT           -> OUT/parts/<role>/{body,head,hat,tails}.png + *_n.png,
                                                                          meta.json, spec.json, faces/<preset>.png, props/*.png
    python draw.py faces JOBS.json --out OUT [-j 8]                     -> OUT/faces/<role>/<key>.png (the rig's face-job format)
    python draw.py card SPEC.json --out OUT                             -> OUT/cards/<role>.png (whole card assembled, preview)

Parts format = exactly what the kit's rig (stories/01-salted-cows/rig/toonrig.py, Toon) loads from rig/parts/<role>/:
  body.png  6R x 5R (960x800 at R=160), head centre at (3R, -0.35R): torso, clothes, skirt (pivot = the hips, rides the spine)
  head.png  4R x 4R (640x640), head centre at the canvas centre: head + hair (rides the head bone, pivot = the neck)
  hat.png   4.6R x 5.4R (736x864), head centre at (2.3R, 3.7R): the hat only (rides the hat bone, lags on a spring)
  tails.png same canvas as body.png: coat tails / long coat skirt alone (hung BEHIND the legs, swings) - only for coats
  *_n.png   tangent-space OpenGL normal maps (blurred-silhouette bump, the kit's recipe)
  meta.json {role, R, geom (rest skeleton in head units), has_hat, has_tails, colors{sleeve, legs}, head_c, hat{w,h,cy},
             body{w,h,oy}, coat_kind} - the keys toonrig reads, plus our own extras (drawer, head shape, limbs, props)
  faces     the rig paints a face per frame from its face controls (eo ew arc look brow brow_lift mo_open mo_smile mo_wide
            mo_asym mo_teeth red sweat vein) onto the head canvas; `draw.py faces` paints those jobs for our characters.
            Presets (neutral, blink, laugh-squint, visemes rest/A/E/I/O/U/MBP/FV, ...) are also written to parts/<role>/faces/.
Arms and legs are NOT painted: the rig draws them as live ink strokes with ink ball hands/feet (same as the kit)."""
import os, sys, json, math, hashlib, copy, glob
import numpy as np
from PIL import Image, ImageChops

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import ink
from ink import Canvas, catmull, ell, mix, shade, rgb, hexc, INK, sseed, lum
import spec as SPEC

R_DEF = 160
HEAD_C = 4.0
HAT_W, HAT_H, HAT_CY = 4.6, 5.4, 3.7
BODY_W, BODY_H, BODY_OY = 6.0, 5.0, -0.35
LW = 0.058          # main outline (hu)
LW_IN = 0.032       # inner garment lines
VERSION = "drawer-v1"


# =============================================================================================== head geometry
def head_geom(sp):
    r = np.random.default_rng(sseed(sp["role"], "head", sp["hair"].get("seed", 1)))
    b = sp["body"]["build"]
    hw = {"stout": 1.03, "curvy": 1.0, "medium": 1.0, "slim": 0.96, "kid": 1.0}.get(b, 1.0) + r.uniform(-0.02, 0.02)
    ry = 1.05 + r.uniform(-0.02, 0.03)
    harm = [(2, r.uniform(-0.015, 0.01), 0.0), (3, r.uniform(0.008, 0.02), math.pi / 2), (4, r.uniform(0.012, 0.028), math.pi), (5, 0.006, r.uniform(0, 6.28))]
    return dict(rx=hw, ry=ry, harm=harm)


def head_path(hg, grow=0.0, n=180):
    return ell(0, 0, hg["rx"] + grow, hg["ry"] + grow, n=n, harm=hg["harm"])


def head_x_at(hg, y):
    """half width of the head at height y (approx, ignores the wobble)"""
    t = max(0.0, 1 - (y / hg["ry"]) ** 2); return hg["rx"] * math.sqrt(t)


# =============================================================================================== patterns
def pattern(cv, pat, mask, box, base):
    """paint a fabric pattern inside mask. box = (x0, y0, x1, y1) hu of the garment (fractions are of its height/width)"""
    if not pat or not cv.on: return
    t = pat.get("type"); c = pat.get("color", shade(base, -0.25)); x0, y0, x1, y1 = box; H = y1 - y0; W = x1 - x0
    r = np.random.default_rng(sseed(cv.seed, "pat", t, x0, y0))
    if t == "stripes" and pat.get("vertical"): t = "vstripes"
    if t == "stripes":
        fr, to = pat.get("from"), pat.get("to"); ev, wd = pat.get("every"), pat.get("width")
        if fr is None and to is None and ev is None: fr, to, ev, wd = 0.0, 1.0, 0.12, 0.05
        fr = 0.0 if fr is None else fr; to = 1.0 if to is None else to
        bands = []
        if ev and ev < (to - fr):
            y = fr
            while y < to - 1e-6: bands.append((y, min(to, y + (wd or ev * 0.45)))); y += ev
        else:
            if wd and ev: bands.append((fr, min(to, fr + max(wd, to - fr))))
            else: bands.append((fr, to))
        for a, b in bands:
            ya, yb = y0 + a * H, y0 + b * H
            cv.fill([(x0 - 0.3, ya), (x1 + 0.3, ya + 0.02), (x1 + 0.3, yb), (x0 - 0.3, yb + 0.015)], c, clip=mask, grad=0.06, wob=0.006)
    elif t == "vstripes":
        ev = pat.get("every", 0.16); wd = pat.get("width", ev * 0.45)
        x = x0 + (W % ev) / 2
        while x < x1:
            cv.fill([(x, y0 - 0.2), (x + wd, y0 - 0.2), (x + wd + 0.01, y1 + 0.2), (x + 0.01, y1 + 0.2)], c, clip=mask, grad=0.05, wob=0.004)
            x += ev
    elif t == "dots":
        sp_ = pat.get("every", 0.2); rr = pat.get("r", 0.035); row = 0; y = y0 + sp_ * 0.4
        while y < y1 + sp_:
            x = x0 + (sp_ / 2 if row % 2 else 0) + r.uniform(-0.01, 0.01)
            while x < x1 + sp_:
                cv.blob(ell(x + r.uniform(-0.012, 0.012), y + r.uniform(-0.012, 0.012), rr, rr * 0.92, n=14), c, clip=mask)
                x += sp_
            y += sp_ * 0.86; row += 1
    elif t == "tartan":
        ev = pat.get("every", 0.2); ln = pat.get("line")
        y = y0 + ev * 0.3
        while y < y1:
            cv.fill([(x0 - 0.2, y), (x1 + 0.2, y), (x1 + 0.2, y + ev * 0.38), (x0 - 0.2, y + ev * 0.38)], c, clip=mask, grad=0, tex=0.02, opacity=0.55, wob=0.004)
            if ln: cv.line([(x0 - 0.2, y + ev * 0.66), (x1 + 0.2, y + ev * 0.66)], 0.012, ln, clip=mask, taper=False)
            y += ev
        x = x0 + ev * 0.2
        while x < x1:
            cv.fill([(x, y0 - 0.2), (x + ev * 0.38, y0 - 0.2), (x + ev * 0.38, y1 + 0.2), (x, y1 + 0.2)], c, clip=mask, grad=0, tex=0.02, opacity=0.55, wob=0.004)
            if ln: cv.line([(x + ev * 0.66, y0 - 0.2), (x + ev * 0.66, y1 + 0.2)], 0.012, ln, clip=mask, taper=False)
            x += ev
    elif t in ("speckle", "tweed"):
        n = int(W * H * (90 if t == "speckle" else 140))
        cols = [c] if t == "speckle" else [c, pat.get("light", shade(base, 0.25))]
        for i in range(n):
            x, y = r.uniform(x0, x1), r.uniform(y0, y1); a = r.uniform(0, math.pi); L_ = r.uniform(0.015, 0.04)
            cv.line([(x, y), (x + math.cos(a) * L_, y + math.sin(a) * L_)], r.uniform(0.008, 0.014), cols[i % len(cols)], clip=mask, opacity=0.8, taper=False, smooth=False)
        if t == "tweed":
            k = 0.12; x = x0
            while x < x1:
                cv.line([(x, y0), (x + (y1 - y0) * 0.25, y1)], 0.008, c, clip=mask, opacity=0.35, taper=False, smooth=False); x += k


# =============================================================================================== hair
def hair_paths(sp, hg):
    """-> (back_shapes, front_shapes, extras) in hu. each shape = (pts, colour, kind) ; kind 'fill' (outlined)"""
    h = sp["hair"]; st = h.get("style", "lobe"); c = h["colour"]; rx, ry = hg["rx"], hg["ry"]
    r = np.random.default_rng(sseed(sp["role"], "hair", h.get("seed", 1)))
    back, front, extra = [], [], []
    def arc(a0, a1, grow, n=40, bump=None):
        pts = []
        for i in range(n + 1):
            a = a0 + (a1 - a0) * i / n; g = grow
            if bump: g += bump(a, i)
            pts.append(((rx + g) * math.cos(a), (ry + g) * math.sin(a)))
        return pts
    jit = lambda s: r.uniform(-s, s)
    if h.get("back") and st not in ("bob", "long", "curly"):
        back.append((arc(math.pi - 0.15, 2 * math.pi + 0.15, 0.1, 30) + [(rx * 0.9, 0.3), (-rx * 0.9, 0.3)], h["back"], "fill"))
    if st == "lobe":
        hl = [(rx + 0.02, 0.18), (rx * 0.86, -0.18), (rx * 0.62, -0.42 + jit(0.03)), (0.25, -0.5 + jit(0.03)), (-0.05, -0.43), (-0.35, -0.55 + jit(0.03)), (-rx * 0.7, -0.4), (-rx * 0.88, -0.12), (-rx - 0.02, 0.18)]
        front.append((arc(math.pi - 0.17, 2 * math.pi + 0.17, 0.07, 40) + hl, c, "fill"))
        extra.append(("strands", [[(0.3, -0.9), (0.45, -0.7), (0.62, -0.5)], [(-0.2, -0.95), (-0.42, -0.78), (-0.6, -0.55)]]))
    elif st in ("short", "messy", "fringe", "bun", "ponytail", "pigtails", "buzz"):
        if st == "fringe":
            hl = [(rx + 0.03, 0.05), (rx * 0.85, -0.18), (0.55, -0.22), ("c", 0.0, -0.26), (-0.55, -0.22), (-rx * 0.85, -0.18), (-rx - 0.03, 0.05)]
            a0, a1, gr = math.pi - 0.05, 2 * math.pi + 0.05, 0.09
        elif st in ("bun", "ponytail", "pigtails"):
            hl = [(rx + 0.01, -0.1), (rx * 0.78, -0.42), (0.35, -0.6), (0.04, -0.66), ("c", 0.0, -0.55), (-0.05, -0.66), (-0.35, -0.6), (-rx * 0.78, -0.42), (-rx - 0.01, -0.1)]
            a0, a1, gr = math.pi + 0.1, 2 * math.pi - 0.1, 0.05
        elif st == "buzz":
            hl = [(rx * 0.98, -0.2), (rx * 0.72, -0.5), (0.0, -0.62), (-rx * 0.72, -0.5), (-rx * 0.98, -0.2)]
            a0, a1, gr = math.pi + 0.2, 2 * math.pi - 0.2, 0.015
        else:
            hl = [(rx + 0.02, -0.05), (rx * 0.85, -0.35), (0.5, -0.56 + jit(0.03)), (0.1, -0.6 + jit(0.03)), (-0.35, -0.55 + jit(0.03)), (-rx * 0.82, -0.36), (-rx - 0.02, -0.05)]
            a0, a1, gr = math.pi + 0.05, 2 * math.pi - 0.05, 0.06
        bump = None
        if st == "messy":
            ph = r.uniform(0, 6)
            bump = lambda a, i: 0.06 + 0.07 * max(0, math.sin(a * 9 + ph)) ** 3 + 0.03 * math.sin(a * 23 + ph)
        cap = arc(a0, a1, gr, 48, bump)
        if st == "messy":
            hl = [(rx + 0.03, -0.02), (rx * 0.8, -0.3), ("c", 0.55, -0.58), (0.4, -0.45), ("c", 0.2, -0.62), (0.05, -0.47), ("c", -0.18, -0.64), (-0.32, -0.48), ("c", -0.55, -0.6), (-rx * 0.82, -0.33), (-rx - 0.03, -0.02)]
        front.append((cap + hl, c if st != "buzz" else mix(c, sp["skin"], 0.45), "fill" if st != "buzz" else "buzz"))
        if st == "messy" or h.get("front"):
            k = 0.6 + 0.6 * float(h.get("front", 1.0))
            front.append(([("c", -0.18, -ry + 0.02), ("c", -0.12, -ry - 0.14 * k), ("c", 0.0, -ry - 0.02), ("c", 0.1, -ry - 0.2 * k), ("c", 0.16, -ry - 0.02), ("c", 0.3, -ry - 0.1 * k), ("c", 0.32, -ry + 0.06)], c, "fill"))
        if st == "bun":
            back.append((ell(0.0, -ry - 0.2, 0.36, 0.3, n=40, harm=[(5, 0.03, r.uniform(0, 6))]), c, "fill"))
            extra.append(("strands", [[(-0.2, -1.32), (0.0, -1.42), (0.22, -1.3)], [(-0.25, -1.18), (0.05, -1.3), (0.26, -1.15)]]))
        if st == "ponytail":
            L_ = 0.8 + 1.0 * float(h.get("length", 0.75))
            back.append(([(0.55, -0.95), (1.05, -0.85), (1.42, -0.45), (1.52, 0.1), (1.48, -0.2 + L_), ("c", 1.36, 0.1 + L_), (1.18, -0.1 + L_ * 0.6), (1.0, -0.2)], c, "fill"))
            extra.append(("tie", (1.06, -0.72, 0.1, h.get("tieColour", shade(c, -0.35)))))
        if st == "pigtails":
            for sd in (-1, 1):
                back.append(([(sd * 0.85, -0.35), (sd * 1.25, -0.25), (sd * 1.42, 0.15), (sd * 1.35, 0.55), ("c", sd * 1.18, 0.78), (sd * 1.12, 0.4), (sd * 0.95, 0.05)], c, "fill"))
                extra.append(("tie", (sd * 1.1, -0.28, 0.09, h.get("tieColour", "#c23a32"))))
    elif st in ("bob", "long"):
        L_ = 0.62 if st == "bob" else 1.75
        back.append((arc(math.pi - 0.55, 2 * math.pi + 0.55, 0.16, 40) + [(rx + 0.2, L_ - 0.05), (rx * 0.8, L_ + 0.03), (0.0, L_ + 0.05), (-rx * 0.8, L_ + 0.03), (-rx - 0.2, L_ - 0.05)], shade(c, -0.12), "fill"))
        if st == "long":
            back[-1] = (arc(math.pi - 0.55, 2 * math.pi + 0.55, 0.16, 40) + [(rx + 0.32, 1.2), (rx + 0.25, L_), ("c", rx * 0.6, L_ + 0.1), (0.0, 1.15), ("c", -rx * 0.6, L_ + 0.1), (-rx - 0.25, L_), (-rx - 0.32, 1.2)], shade(c, -0.12), "long")
        hl = [(rx + 0.16, 0.62), (rx * 0.9, 0.64), (rx * 0.8, 0.25), (rx * 0.76, -0.22), (0.45, -0.36), ("c", 0.0, -0.38), (-0.45, -0.36), (-rx * 0.76, -0.22), (-rx * 0.8, 0.25), (-rx * 0.9, 0.64), (-rx - 0.16, 0.62)]
        if st == "long":
            hl = [(rx + 0.12, 0.6), (rx * 0.82, 0.35), (rx * 0.74, -0.2), (0.4, -0.42), (0.1, -0.5), ("c", -0.02, -0.42), (-0.3, -0.5), (-rx * 0.74, -0.25), (-rx * 0.82, 0.35), (-rx - 0.12, 0.6)]
        front.append((arc(math.pi - 0.5, 2 * math.pi + 0.5, 0.15, 44) + hl, c, "fill"))
        extra.append(("strands", [[(0.35, -0.95), (0.62, -0.62), (0.82, -0.1)], [(-0.3, -0.98), (-0.6, -0.65), (-0.84, -0.15)]]))
    elif st == "curly":
        ph = r.uniform(0, 6)
        bumpy = lambda a, i: 0.05 * abs(math.sin(a * 7 + ph))
        back.append((arc(math.pi - 0.75, 2 * math.pi + 0.75, 0.24, 70, bumpy) + [(rx * 0.7, 0.75)] + [(-rx * 0.7, 0.75)], shade(c, -0.1), "fill"))
        hl = []
        for i in range(9):   # scalloped curls along the hairline
            t = i / 8.0; x = rx * 0.92 * (1 - 2 * t); y = -0.42 - 0.12 * math.cos((t - 0.5) * math.pi) * 0.8
            hl.append(("c", x, y + (0.12 if i in (0, 8) else 0.0)) if i % 2 == 0 else (x, y + 0.11))
        front.append((arc(math.pi - 0.25, 2 * math.pi + 0.25, 0.16, 60, bumpy) + [(rx + 0.08, 0.25)] + hl + [(-rx - 0.08, 0.25)], c, "fill"))
        extra.append(("curls", [(r.uniform(-0.75, 0.75), r.uniform(-1.05, -0.65)) for _ in range(10)]))
    elif st == "bald_sides":
        for sd in (-1, 1):
            ex = rx + 0.05
            front.append(([(sd * (rx - 0.08), -0.26), (sd * (ex - 0.03), -0.24), ("c", sd * (ex + 0.04), -0.14), (sd * (ex - 0.01), -0.04), ("c", sd * (ex + 0.05), 0.06), (sd * (ex - 0.02), 0.16), ("c", sd * (ex + 0.01), 0.24), (sd * (rx - 0.04), 0.27), (sd * (rx - 0.1), 0.1), (sd * (rx - 0.12), -0.1)], c, "side"))
        extra.append(("shine", None))
    elif st == "bald":
        extra.append(("shine", None))
    if h.get("wings"):
        extra.append(("wings", h["wings"]))
    return back, front, extra


def paint_hair_back(cv, sp, hg, back, where="head"):
    """long hair below the neck goes on body.png (behind the torso); the head card keeps the part above the shoulders"""
    for pts, col, kind in back:
        if kind == "long":
            if where == "head":
                cv.shape(pts, col, lw=LW * 0.85, grad=0.12, clip=cv.mask_of([(-3, -3), (3, -3), (3, 0.95), (-3, 0.95)]))
            else:
                cv.shape(pts, col, lw=LW * 0.85, grad=0.12)
        elif where == "head":
            cv.shape(pts, col, lw=LW * 0.85, grad=0.12)


def paint_head_base(cv, sp, hg):
    path = head_path(hg)
    P, _ = cv.hand(path, True, amp=0.008)
    m = cv.mask_of(P)
    if cv.on:
        cv.fill(None, sp["skin"], mask=m, grad=0.06, tex=0.02)
        cv.blob(ell(0.45, 0.28, 0.72, 0.9), "#e8d2c6", clip=m, opacity=0.5, blur=0.22)     # one soft shade crescent, low right
        cv.blob(ell(-0.12, -0.05, 0.74, 0.8), "#fffaf4", clip=m, opacity=0.45, blur=0.3)
        cv.stroke(P, LW * 1.08, INK, closed=True, prepared=True)
    return m


def paint_hair_front(cv, sp, hg, front, extra, hm):
    hair_m = None
    for pts, col, kind in front:
        if kind == "buzz":
            path = catmull(pts); P, _ = cv.hand(path, True, amp=0.004); mm = cv.mask_of(P)
            mm = ImageChops.multiply(mm, hm)
            cv.fill(None, col, mask=mm, grad=0.05, tex=0.06, opacity=0.85)
            r = np.random.default_rng(sseed(sp["role"], "buzz"))
            for _ in range(260):
                a = r.uniform(math.pi + 0.25, 2 * math.pi - 0.25); rr = r.uniform(0.6, 0.99)
                x, y = math.cos(a) * hg["rx"] * rr, math.sin(a) * hg["ry"] * rr
                if y < -0.5 + 0.05 * abs(x): cv.dot(x, y, 0.012, shade(sp["hair"]["colour"], -0.3), clip=mm)
            cv.line([(-hg["rx"] * 0.95, -0.22), (-0.6, -0.5), (0.0, -0.6), (0.6, -0.5), (hg["rx"] * 0.95, -0.22)], 0.016, shade(sp["hair"]["colour"], -0.4), clip=hm)
            hair_m = mm
            continue
        if kind == "side":
            mm = cv.shape(pts, col, lw=0.03, grad=0.12)
            xs = [p[-2] for p in pts]; sd = 1 if sum(xs) > 0 else -1
            for yy in (-0.2, -0.02, 0.16):
                cv.line([(sd * (hg["rx"] - 0.1), yy), (sd * (hg["rx"] + 0.02), yy + 0.06)], 0.012, shade(col, -0.4), clip=mm, opacity=0.8)
            hair_m = mm if hair_m is None else ImageChops.lighter(hair_m, mm)
            continue
        mm = cv.shape(pts, col, lw=LW * 0.85, grad=0.12)
        hair_m = mm if hair_m is None else ImageChops.lighter(hair_m, mm)
    c = sp["hair"]["colour"]
    for kind, data in extra:
        if kind == "strands" and hair_m is not None:
            for s in data: cv.line(s, 0.016, shade(c, -0.35), clip=hair_m, opacity=0.8)
            for s in data[:1]: cv.line([(x - 0.06, y + 0.02) for x, y in s], 0.022, shade(c, 0.3), clip=hair_m, opacity=0.6)
        elif kind == "curls" and hair_m is not None:
            for (x, y) in data:
                cv.line(ell(x, y, 0.06, 0.05, n=10, a0=0.3, a1=4.6), 0.014, shade(c, -0.35), clip=hair_m, opacity=0.85)
        elif kind == "tie":
            x, y, rr, tc = data; cv.oval(x, y, rr * 0.7, rr, tc, lw=0.03)
        elif kind == "shine":
            cv.blob(ell(-0.32, -0.72, 0.2, 0.08, rot=-0.5), "#ffffff", clip=hm, opacity=0.7, blur=0.03)
        elif kind == "wings":
            for sd in (-1, 1):
                cv.blob([(sd * (hg["rx"] - 0.02), -0.3), (sd * (hg["rx"] + 0.05), -0.05), (sd * (hg["rx"] + 0.04), 0.15), (sd * (hg["rx"] - 0.12), 0.1), (sd * (hg["rx"] - 0.15), -0.25)], data, clip=hair_m, opacity=0.9)


# =============================================================================================== face (per frame)
def face_defaults():
    return dict(eo=0.8, ew=0.0, arc=0.0, look=0.0, brow=0.0, brow_lift=0.0, mo_open=0.0, mo_smile=0.1, mo_wide=0.95, mo_asym=0.3,
                mo_teeth=0.0, red=0.0, sweat=False, vein=False, refl=0.0)


def eye(cv, x, y, w, h, eo, ew, arc, look, clip, sun=False, refl=0.0):
    if sun: return
    if eo < 0.1:
        b = 0.07 if arc > 0 else -0.05
        cv.line([(x - w * 1.25, y + 0.03), (x, y + 0.03 - b * (abs(arc) + 0.4)), (x + w * 1.25, y + 0.03)], 0.042, clip=clip)
        return
    lv = y - h + 2 * h * (0.32 * (1 - ew) + (1 - eo) * 0.62)
    lv = min(lv, y + h * 0.75)
    pts = ell(x + look * 0.035, y, w, h, n=40)
    cm = cv.mask_of(pts + [])
    lid = cv.mask_of([(x - w * 2, lv), (x + w * 2, lv - 0.01), (x + w * 2, y + h * 2), (x - w * 2, y + h * 2)])
    m = ImageChops.multiply(cm, lid)
    if clip is not None: m = ImageChops.multiply(m, clip)
    if ew > 0.3:   # wide: a white eye with a big pupil
        cv.fill(None, "#fffdf8", mask=ImageChops.multiply(cv.mask_of(ell(x, y, w * 1.25, h * 1.15, n=40)), clip) if clip is not None else cv.mask_of(ell(x, y, w * 1.25, h * 1.15, n=40)), grad=0, tex=0)
        cv.stroke(ell(x, y, w * 1.25, h * 1.15, n=40), 0.03, closed=True, clip=clip)
        pm = cv.mask_of(ell(x + look * 0.05, y + 0.02, w * 0.62, h * 0.66, n=24))
        cv.fill(None, INK, mask=pm if clip is None else ImageChops.multiply(pm, clip), grad=0, tex=0)
        if refl:
            # the fixation speck (target-fixation shot 7): a tiny tree standing in the
            # pupil — canopy + trunk in deep green on the ink, so the locked eye
            # literally holds what it is locked on. Drawn before the highlight.
            px, py = x + look * 0.05, y + 0.02
            cv.dot(px - w * 0.07, py - h * 0.13, 0.021, "#4a7d2a")
            cv.dot(px + w * 0.11, py - h * 0.05, 0.014, "#3c6b21")
            cv.line([(px, py - h * 0.03), (px, py + h * 0.17)], 0.010, "#2c4d16")
        cv.dot(x + look * 0.05 - w * 0.25, y - h * 0.25, 0.022, "#ffffff")
        return
    cv.fill(None, INK, mask=m, grad=0, tex=0)
    gx, gy = x + look * 0.035 - w * 0.35, max(lv + 0.035, y - h * 0.35)
    if gy < y + h * 0.5: cv.dot(gx, gy, 0.02, "#ffffff", clip=m)
    lid_w = w * (1.15 + 0.3 * (1 - eo))
    cv.line([(x - lid_w, lv + 0.012), (x, lv - 0.012), (x + lid_w * 1.15, lv - 0.004)], 0.045, clip=clip)


def brow(cv, x0, y0, x1, y1, th, clip):
    cv.line([(x0, y0), ((x0 + x1) / 2, min(y0, y1) - 0.03), (x1, y1)], th, clip=clip)


def mouth(cv, mx, my, sp, fp, clip):
    fw = sp["face"]; o = max(0.0, min(1.0, fp.get("mo_open", 0.0))); sm = fp.get("mo_smile", 0.1); wd = fp.get("mo_wide", 0.95)
    asy = fp.get("mo_asym", 0.0); te = fp.get("mo_teeth", 0.0)
    hw = 0.2 * fw.get("mouthWidth", 1.0) * wd * (1 + 0.25 * max(0, sm))
    dep = (0.035 + 0.36 * o) * fw.get("mouthSize", 1.0)
    cy = -0.07 * sm; ay = -0.035 * asy * (0.5 + max(0, sm))
    L = (mx - hw, my + cy); Rr = (mx + hw, my + cy + ay)
    if o < 0.06:
        sag = 0.05 * sm + 0.01
        cv.line([L, (mx - hw * 0.4, my + sag * 0.9), (mx + hw * 0.3, my + sag * 0.9 + ay * 0.3), Rr], 0.04, clip=clip)
        if sm > 0.25:
            for (px, py), sd in ((L, -1), (Rr, 1)):
                cv.line([(px + sd * 0.02, py - 0.035), (px - sd * 0.01, py + 0.025)], 0.024, clip=clip)
        return
    top_mid = my + cy * 0.25 + 0.02 * (1 - sm) - 0.03 * o * (1 - sm)
    bot = my + cy * 0.2 + dep
    pts = [L, (mx - hw * 0.45, top_mid), (mx + hw * 0.4, top_mid + ay * 0.4), Rr, (mx + hw * 0.62, bot - dep * 0.25 + ay * 0.3), (mx, bot), (mx - hw * 0.62, bot - dep * 0.25)]
    mm = cv.shape(pts, "#5c1a24", lw=0.038, clip=clip, grad=0.05)
    if te > 0.05:
        tb = cv.mask_of([(mx - hw * 1.2, top_mid - 0.1), (mx + hw * 1.2, top_mid - 0.1), (mx + hw * 1.2, top_mid + 0.035 + 0.045 * te), (mx - hw * 1.2, top_mid + 0.035 + 0.045 * te)])
        tm = ImageChops.multiply(tb, mm)
        cv.fill(None, "#fffdf6", mask=tm, grad=0, tex=0)
        for k in (-0.5, 0.0, 0.5):
            cv.line([(mx + hw * k, top_mid + 0.0), (mx + hw * k, top_mid + 0.03 + 0.04 * te)], 0.01, "#b8aaa8", clip=tm, taper=False)
    if o > 0.2:
        cv.blob(ell(mx + 0.01, bot - dep * 0.18, hw * 0.55, dep * 0.32, n=24), "#e87a84", clip=mm)
    cv.stroke(catmull(pts), 0.038, closed=True, clip=clip)


def facial_hair(cv, sp, hg, fp, hm, stage):
    fh = sp.get("facialHair")
    if not fh: return
    k = fh["kind"]; c = fh["color"]; s = float(fh.get("scale", 1.0)); rx, ry = hg["rx"], hg["ry"]
    o = fp.get("mo_open", 0.0); mx, my = 0.02, 0.4
    if stage == "under":
        if k == "stubble":
            r = np.random.default_rng(sseed(sp["role"], "stubble"))
            jm = ImageChops.multiply(hm, ImageChops.invert(cv.mask_of(ell(0.0, -0.32, 1.25, 0.66, n=60))))
            cv.blob(head_path(hg), shade(c, 0.45), clip=jm, opacity=0.13, blur=0.03)
            for _ in range(130):
                a = r.uniform(0.12, math.pi - 0.12); rr = r.uniform(0.55, 0.98)
                x, y = math.cos(a) * rx * rr, math.sin(a) * ry * rr
                cv.dot(x, y, 0.008, mix(c, sp['skin'], 0.35), clip=jm)
        if k in ("full",):
            low = ry - 0.04 + 0.3 * s
            pts = [(-rx - 0.05, -0.05), (-rx - 0.02, 0.45), (-rx * 0.7, low - 0.25), ("c", -0.12, low), (0.0, low - 0.06), ("c", 0.12, low), (rx * 0.7, low - 0.25), (rx + 0.02, 0.45), (rx + 0.05, -0.05),
                   (rx * 0.82, 0.05), (rx * 0.6, 0.3), (0.32, 0.3), (0.0, 0.24), (-0.32, 0.3), (-rx * 0.6, 0.3), (-rx * 0.82, 0.05)]
            hole = ImageChops.invert(cv.mask_of(ell(0.02, 0.43, 0.24, 0.13, n=40)))
            bm = cv.shape(pts, c, lw=LW * 0.8, grad=0.12, clip=hole)
            r = np.random.default_rng(sseed(sp["role"], "beard"))
            for _ in range(14):
                x = r.uniform(-0.7, 0.7); y = r.uniform(0.45, low - 0.15)
                cv.line([(x, y), (x + r.uniform(-0.03, 0.03), y + 0.09)], 0.014, shade(c, -0.35), clip=bm, opacity=0.8)
        if k == "goatee":
            cv.shape([(-0.17, 0.6), (0.0, 0.57), (0.19, 0.6), (0.18, 0.8), (0.1, ry + 0.08), (0.0, ry + 0.12), (-0.1, ry + 0.08), (-0.16, 0.8)], c, lw=0.035, grad=0.1)
        return
    # stage == "over": moustaches sit on the top lip, over the mouth
    top = my - 0.08
    if k in ("full", "moustache", "goatee"):
        w_ = 0.27 if k != "moustache" else 0.24
        cv.shape([(-w_, top + 0.07), (-w_ * 0.6, top - 0.03), (0.0, top - 0.02), (w_ * 0.6, top - 0.03), (w_, top + 0.07), (w_ * 0.5, top + 0.05), (0.0, top + 0.035), (-w_ * 0.5, top + 0.05)], c, lw=0.03, grad=0.1)
    elif k == "walrus":
        w_ = 0.36; d = 0.2 - 0.06 * o
        pts = [(-w_ - 0.02, top + d + 0.04), (-w_, top - 0.02), (-0.18, top - 0.1), (0.0, top - 0.06), (0.18, top - 0.1), (w_, top - 0.02), (w_ + 0.02, top + d + 0.04)]
        for i in range(6, -1, -1):   # ragged fringe along the bottom
            x = -w_ + 2 * w_ * i / 6; pts.append(("c", x, top + d + (0.03 if i % 2 else -0.0)))
        mm = cv.shape(pts, c, lw=0.035, grad=0.12)
        for x in (-0.24, -0.1, 0.05, 0.2):
            cv.line([(x, top - 0.02), (x + 0.01, top + d * 0.8)], 0.012, shade(c, -0.35 if lum(c) < 0.6 else -0.12), clip=mm, opacity=0.6)
    elif k == "handlebar":
        for sd in (-1, 1):
            cv.shape([(0.0, top - 0.02), (sd * 0.22, top - 0.04), (sd * 0.4, top + 0.02), (sd * 0.52, top - 0.1), ("c", sd * 0.5, top - 0.22), (sd * 0.44, top - 0.14), (sd * 0.42, top + 0.06), (sd * 0.22, top + 0.06), (0.0, top + 0.04)], c, lw=0.03, grad=0.1)


def glasses(cv, sp, hg, eyes):
    g = sp.get("glasses")
    if not g: return
    k = g.get("kind", "round"); fc = g.get("colour") or ("#2a2230" if k != "sun" else "#1c1a22")
    lens = []
    for (x, y, w, h) in eyes:
        if k == "square":
            rx_, ry_ = 0.19, 0.14
            pts = [(x - rx_, y - ry_), (x + rx_, y - ry_ - 0.01), (x + rx_ + 0.01, y + ry_), (x - rx_, y + ry_ + 0.01)]
            lens.append(catmull([(px, py) for px, py in pts], n=6))
        else:
            r_ = 0.18 if k == "round" else 0.2
            lens.append(ell(x, y + 0.01, r_, r_ * (0.95 if k == "round" else 0.82), n=40))
    for L in lens:
        if k == "sun":
            m = cv.mask_of(L); cv.fill(None, "#24202c", mask=m, grad=0.15, tex=0)
            xs = [p[0] for p in L]; ys = [p[1] for p in L]
            cv.blob(ell(min(xs) + 0.1, min(ys) + 0.07, 0.07, 0.03, rot=-0.5), "#ffffff", clip=m, opacity=0.55)
        else:
            m = cv.mask_of(L); cv.fill(None, "#dfefff", mask=m, grad=0, tex=0, opacity=0.18)
        cv.stroke(L, 0.04 if k != "sun" else 0.045, fc if k != "sun" else INK, closed=True)
    (x0, y0, _, _), (x1, y1, _, _) = eyes
    cv.line([(x0 + 0.17, y0 - 0.02), ((x0 + x1) / 2, y0 - 0.06), (x1 - 0.17, y1 - 0.02)], 0.03, fc if k != "sun" else INK)
    cv.line([(x0 - 0.19, y0 - 0.03), (-hg["rx"] + 0.03, y0 - 0.08)], 0.026, fc if k != "sun" else INK)
    cv.line([(x1 + 0.19, y1 - 0.03), (hg["rx"] - 0.03, y1 - 0.08)], 0.026, fc if k != "sun" else INK)


def paint_face(sp, R, fp, path=None):
    """the per-frame face layer on the head canvas: eyes, brows, mouth, cheeks, facial hair, glasses (transparent elsewhere)"""
    hg = head_geom(sp); S = HEAD_C * R
    cv = Canvas(S, S, S / 2, S / 2, R, seed=sseed(sp["role"], "face"))
    f = face_defaults(); f.update(fp or {})
    P, _ = Canvas(S, S, S / 2, S / 2, R, seed=sseed(sp["role"], "headpath")).hand(head_path(hg), True, amp=0.008)
    hm = cv.mask_of(P)
    fw = sp["face"]; es = float(fw.get("eyeSize", 1.0)); bt = float(fw.get("browThick", 1.3))
    sun = (sp.get("glasses") or {}).get("kind") == "sun"
    if f.get("red"):
        cv.blob(ell(0, 0.05, 0.95, 0.92), "#e8402a", clip=hm, opacity=min(1.0, float(f["red"])) * 0.55, blur=0.25)
    facial_hair(cv, sp, hg, f, hm, "under")
    eyes = [(-0.28, -0.04, 0.085 * es, 0.13 * es), (0.28, -0.05, 0.082 * es, 0.13 * es)]
    for (x, y, w, h) in eyes:
        eye(cv, x, y, w, h, f["eo"], f.get("ew", 0.0), f.get("arc", 0.0), f.get("look", 0.0), hm, sun=sun, refl=f.get("refl", 0.0))
    b = f.get("brow", 0.0) * 0.14; bl = f.get("brow_lift", 0.0) * 0.14 + (0.04 if sun else 0)
    by = -0.38 - bl; th = 0.05 * bt
    brow(cv, -0.46, by + 0.02, -0.14, by - 0.02 - b, th, hm)
    brow(cv, 0.13, by - 0.02 - b, 0.45, by + 0.01, th, hm)
    if f.get("mo_open", 0) > 0.35 or f.get("mo_smile", 0) > 0.6:
        for x in (-0.55, 0.55): cv.blob(ell(x, 0.24, 0.13, 0.07), "#f08a8a", clip=hm, opacity=0.35, blur=0.04)
    mouth(cv, 0.02, 0.4, sp, f, hm)
    facial_hair(cv, sp, hg, f, hm, "over")
    glasses(cv, sp, hg, eyes)
    if f.get("vein"):
        vx, vy = -0.52, -0.68
        for qx in (-1, 1):
            for qy in (-1, 1):
                cv.line([(vx + qx * 0.03, vy + qy * 0.12), (vx + qx * 0.07, vy + qy * 0.06), (vx + qx * 0.12, vy + qy * 0.03)], 0.035, "#d0202a", clip=hm)
    if f.get("sweat"):
        for (x, y, k) in ((0.88, -0.42, 1.0), (-0.95, -0.15, 0.8)):
            cv.shape([(x, y - 0.14 * k), (x + 0.07 * k, y), (x + 0.045 * k, y + 0.07 * k), (x - 0.045 * k, y + 0.07 * k), (x - 0.07 * k, y)], "#a8dcf8", lw=0.022, grad=0.05)
    im = cv.out()
    if path: im.save(path)
    return im


# =============================================================================================== hats
def hat_style(h):
    return h.get("kind", "none")


def paint_hat(sp, R, path=None, preview=False):
    h = sp["hat"]; k = h.get("kind", "none")
    if k in ("none", None, ""): return None
    hg = head_geom(sp); rx, ry = hg["rx"], hg["ry"]
    cv = Canvas(HAT_W * R, HAT_H * R, HAT_W * R / 2, HAT_CY * R, R, seed=sseed(sp["role"], "hat"))
    dy = float((h.get("mount") or {}).get("y", 0.0)) * 0.3
    def T(pts): return [(p[0], p[1] + dy) if len(p) == 2 else (p[0], p[1], p[2] + dy) for p in pts]
    crown = h.get("crownMid") or h.get("crownLit") or h.get("crown") or "#555"
    if k == "bowler":
        band = h.get("band", shade(crown, -0.4)); brim = h.get("brimLit") or shade(crown, -0.15)
        cm = cv.shape(T([(-0.84, -0.6), (-0.86, -1.0), (-0.6, -1.38), (0.0, -1.5), (0.6, -1.38), (0.86, -1.0), (0.84, -0.6)]), crown, LW * 0.9, grad=0.16)
        cv.fill(T([(-0.9, -0.78), (0.9, -0.78), (0.9, -0.62), (-0.9, -0.62)]), band, clip=cm, grad=0.05)
        cv.line(T([(-0.86, -0.78), (0.0, -0.79), (0.86, -0.78)]), LW_IN, clip=cm)
        cv.blob(T(ell(-0.38, -1.2, 0.22, 0.08, rot=-0.6)), h.get("arc", "#ffffff"), clip=cm, opacity=0.35 * float(h.get("arcOn", 1.0)))
        if h.get("stripe"): cv.line(T([(0.5, -1.25), (0.7, -0.95)]), 0.02, h["stripe"], clip=cm, opacity=float(h.get("stripeOn", 1.0)))
        bm = cv.shape(T([(-1.14, -0.66), ("c", -1.2, -0.76), (-0.95, -0.62), (0.0, -0.58), (0.95, -0.62), ("c", 1.2, -0.76), (1.14, -0.66), (1.0, -0.52), (0.0, -0.47), (-1.0, -0.52)]), brim, LW * 0.85, grad=0.1)
        if h.get("brimEdge"): cv.line(T([(-1.0, -0.54), (0.0, -0.5), (1.0, -0.54)]), 0.016, h["brimEdge"], clip=bm, opacity=float(h.get("brimEdgeOn", 1.0)))
    elif k == "tophat":
        H = 1.0 * float(h.get("height", 1.0)); y0 = -0.66
        cm = cv.shape(T([(-0.7, y0), (-0.74, y0 - H * 0.6), ("c", -0.8, y0 - H), (0.0, y0 - H - 0.03), ("c", 0.8, y0 - H), (0.74, y0 - H * 0.6), (0.7, y0)]), crown, LW * 0.9, grad=0.16)
        if h.get("band"): cv.fill(T([(-0.9, y0 - 0.26), (0.9, y0 - 0.26), (0.9, y0), (-0.9, y0)]), h["band"], clip=cm, grad=0.08); cv.line(T([(-0.72, y0 - 0.26), (0.72, y0 - 0.26)]), LW_IN, clip=cm, taper=False)
        cv.blob(T([(-0.52, y0 - H + 0.1), (-0.4, y0 - H + 0.1), (-0.42, y0 - 0.32), (-0.54, y0 - 0.32)]), "#ffffff", clip=cm, opacity=0.16)
        bm = cv.shape(T([(-1.16, y0 - 0.02), ("c", -1.24, y0 - 0.12), (-0.9, y0 + 0.02), (0.0, y0 + 0.06), (0.9, y0 + 0.02), ("c", 1.24, y0 - 0.12), (1.16, y0 - 0.02), (0.9, y0 + 0.16), (0.0, y0 + 0.2), (-0.9, y0 + 0.16)]), shade(crown, 0.05), LW * 0.85, grad=0.1)
        if h.get("trim"): cv.line(T([(-1.1, y0 + 0.06), (-0.6, y0 + 0.15), (0.0, y0 + 0.18), (0.6, y0 + 0.15), (1.1, y0 + 0.06)]), 0.03, h["trim"], clip=bm)
    elif k == "flatcap":
        band = h.get("band", shade(crown, -0.3)); y0 = -0.5
        cm = cv.shape(T([(-0.96, y0 - 0.02), (-1.02, y0 - 0.3), (-0.78, y0 - 0.62), (-0.1, y0 - 0.74), (0.62, y0 - 0.7), (1.06, y0 - 0.46), (1.04, y0 - 0.1), (0.96, y0)]), crown, LW * 0.9, grad=0.14)
        pattern(cv, dict(type="tweed", color=shade(crown, -0.2), light=shade(crown, 0.2)), cm, (-1.1, y0 - 0.8, 1.1, y0 + 0.1), crown)
        cv.line(T([(-0.3, y0 - 0.72), (-0.1, y0 - 0.35), (0.05, y0 - 0.12)]), LW_IN, clip=cm)
        cv.dot(-0.3, y0 - 0.71 + dy, 0.04, band)
        cv.shape(T([(-0.86, y0 - 0.06), (-0.4, y0 - 0.16), (0.3, y0 - 0.17), (0.9, y0 - 0.08), (0.94, y0 + 0.04), (0.3, y0 + 0.12), (-0.4, y0 + 0.11), (-0.9, y0 + 0.05)]), band, LW * 0.8, grad=0.1)
    elif k == "beanie":
        cuff = h.get("cuff") or shade(crown, -0.12); y0 = -0.42; sl = float(h.get("slouch", 0.0)) * 2.5
        top = [(-0.95, y0 - 0.2), (-0.92, y0 - 0.6), (-0.62, y0 - 0.95 - sl * 0.2), (0.0 + sl * 0.3, y0 - 1.05 - sl * 0.5), (0.62 + sl * 0.6, y0 - 0.92 - sl * 0.6), (0.98 + sl * 0.6, y0 - 0.6 - sl * 0.4), (0.96, y0 - 0.2)]
        cm = cv.shape(T(top), crown, LW * 0.9, grad=0.14)
        for x in np.linspace(-0.7, 0.7, 8): cv.line(T([(x, y0 - 0.2), (x * 1.05, y0 - 0.75)]), 0.012, shade(crown, -0.25), clip=cm, opacity=0.6)
        if h.get("pom"): cv.oval(0.0 + sl * 0.3, y0 - 1.12 + dy - sl * 0.5, 0.2, 0.18, crown, LW * 0.75, harm=[(7, 0.08, 0.3)])
        km = cv.shape(T([(-1.0, y0 - 0.26), (0.0, y0 - 0.3), (1.0, y0 - 0.26), (1.02, y0 + 0.02), (0.0, y0 + 0.06), (-1.02, y0 + 0.02)]), cuff, LW * 0.85, grad=0.08)
        for x in np.linspace(-0.9, 0.9, 13): cv.line(T([(x, y0 - 0.24), (x, y0 + 0.02)]), 0.01, shade(cuff, -0.3), clip=km, opacity=0.7, taper=False)
    elif k == "ballcap":
        bill = h.get("bill") or shade(crown, -0.18); y0 = -0.5
        if h.get("backwards"):
            cv.shape(T([(0.35, y0 - 0.62), (1.1, y0 - 0.95), ("c", 1.22, y0 - 0.86), (0.98, y0 - 0.66), (0.5, y0 - 0.45)]), bill, LW * 0.8, grad=0.1)
        cm = cv.shape(T([(-0.98, y0 + 0.04), (-0.94, y0 - 0.4), (-0.6, y0 - 0.74), (0.0, y0 - 0.84), (0.6, y0 - 0.74), (0.94, y0 - 0.4), (0.98, y0 + 0.04)]), crown, LW * 0.9, grad=0.14)
        for x in (-0.42, 0.42): cv.line(T([(0.0, y0 - 0.82), (x, y0 - 0.45), (x * 1.3, y0 + 0.02)]), LW_IN * 0.8, clip=cm)
        cv.dot(0.0, y0 - 0.84 + dy, 0.05, shade(crown, -0.1))
        if h.get("backwards"):
            om = cv.fill(T([(-0.2, y0 + 0.05), (-0.17, y0 - 0.08), (0.0, y0 - 0.13), (0.17, y0 - 0.08), (0.2, y0 + 0.05)]), sp["hair"]["colour"], grad=0.05)
            cv.line(T([(-0.2, y0 + 0.04), (-0.17, y0 - 0.08), (0.0, y0 - 0.13), (0.17, y0 - 0.08), (0.2, y0 + 0.04)]), LW_IN * 0.8)
            cv.line(T([(-0.24, y0 + 0.0), (0.24, y0 + 0.0)]), 0.035, shade(crown, -0.3), taper=False)
        else:
            cv.shape(T([(-0.9, y0 + 0.02), (-0.5, y0 - 0.06), (0.5, y0 - 0.06), (0.9, y0 + 0.02), (0.75, y0 + 0.2), (0.0, y0 + 0.26), (-0.75, y0 + 0.2)]), bill, LW * 0.85, grad=0.1)
    elif k == "strawhat":
        band = h.get("band", "#8a4a2a"); y0 = -0.5; sun = h.get("sun", True)
        bw = 1.85 if sun else 1.35
        bm = cv.shape(T([(-bw, y0 + 0.02), ("c", -bw - 0.06, y0 - 0.06), (-1.0, y0 - 0.12), (0.0, y0 - 0.14), (1.0, y0 - 0.12), ("c", bw + 0.06, y0 - 0.06), (bw, y0 + 0.02), (1.2, y0 + 0.2), (0.0, y0 + 0.25), (-1.2, y0 + 0.2)]), crown, LW * 0.9, grad=0.12)
        cm = cv.shape(T([(-0.8, y0 - 0.06), (-0.78, y0 - 0.5), (-0.5, y0 - 0.8), (0.0, y0 - 0.86), (0.5, y0 - 0.8), (0.78, y0 - 0.5), (0.8, y0 - 0.06)]), crown, LW * 0.9, grad=0.14)
        for m_, (a, b, n_) in ((bm, (-bw, bw, 22), ), (cm, (-0.8, 0.8, 10),)):
            pass
        for x in np.linspace(-bw + 0.1, bw - 0.1, 26): cv.line(T([(x, y0 - 0.05), (x * 1.08, y0 + 0.18)]), 0.01, shade(crown, -0.3), clip=bm, opacity=0.55, taper=False)
        for yy in np.linspace(y0 - 0.75, y0 - 0.2, 6): cv.line(T([(-0.8, yy), (0.0, yy - 0.03), (0.8, yy)]), 0.01, shade(crown, -0.3), clip=cm, opacity=0.55, taper=False)
        cv.fill(T([(-0.9, y0 - 0.3), (0.9, y0 - 0.32), (0.9, y0 - 0.1), (-0.9, y0 - 0.08)]), band, clip=cm, grad=0.06)
        cv.line(T([(-0.8, y0 - 0.31), (0.8, y0 - 0.31)]), LW_IN * 0.8, clip=cm)
    elif k == "officer":
        lit = h.get("crownLit", crown); mid = h.get("crownMid", crown); dark = h.get("crownDark", shade(crown, -0.3))
        band = h.get("band", "#16121a"); vis = h.get("visor", band); gold = h.get("gold", "#d8b24a"); y0 = -0.56
        top = cv.shape(T([(-0.86, y0 - 0.2), (-1.14, y0 - 0.58), ("c", -1.12, y0 - 0.72), (-0.5, y0 - 0.86), (0.0, y0 - 0.88), (0.5, y0 - 0.86), ("c", 1.12, y0 - 0.72), (1.14, y0 - 0.58), (0.86, y0 - 0.2)]), mid, LW * 0.9, grad=0.16)
        cv.blob(T(ell(-0.35, y0 - 0.72, 0.5, 0.08)), lit, clip=top, opacity=0.8)
        cv.blob(T(ell(0.5, y0 - 0.45, 0.5, 0.18)), dark, clip=top, opacity=0.6, blur=0.05)
        cv.shape(T([(-0.88, y0 - 0.24), (0.0, y0 - 0.27), (0.88, y0 - 0.24), (0.9, y0 + 0.02), (0.0, y0 + 0.04), (-0.9, y0 + 0.02)]), band, LW * 0.85, grad=0.12)
        cv.line(T([(-0.84, y0 - 0.2), (0.0, y0 - 0.23), (0.84, y0 - 0.2)]), 0.022, gold, taper=False)
        cv.shape(T([(-0.82, y0 + 0.0), (0.0, y0 + 0.02), (0.82, y0 + 0.0), (0.62, y0 + 0.2), (0.0, y0 + 0.26), (-0.62, y0 + 0.2)]), vis, LW * 0.85, grad=0.14)
        cv.blob(T(ell(-0.3, y0 + 0.1, 0.22, 0.03, rot=0.12)), "#ffffff", opacity=0.35)
        bx, by_ = 0.0, y0 - 0.38
        if h.get("wings") or sp.get("preset") == "inspector":
            for sd in (-1, 1): cv.shape(T([(bx + sd * 0.06, by_ - 0.02), (bx + sd * 0.32, by_ - 0.12), (bx + sd * 0.26, by_ - 0.02), (bx + sd * 0.3, by_ + 0.04), (bx + sd * 0.06, by_ + 0.04)]), gold, 0.022, grad=0.1)
        cv.oval(bx, by_ + dy, 0.09, 0.1, gold, 0.024)
    elif k in ("headscarf", "headband"):
        col = h.get("crown", "#c23a32")
        if k == "headscarf":
            y0 = -0.18
            cm = cv.shape(T([(-rx - 0.06, y0), (-rx - 0.08, y0 - 0.5), (-0.7, y0 - 0.95), (0.0, -ry - 0.12), (0.7, y0 - 0.95), (rx + 0.08, y0 - 0.5), (rx + 0.06, y0), (0.7, y0 - 0.32), (0.0, y0 - 0.4), (-0.7, y0 - 0.32)]), col, LW * 0.9, grad=0.14)
            if h.get("dots"): pattern(cv, dict(type="dots", color="#f4efe6", every=0.22, r=0.04), cm, (-1.2, -1.3, 1.2, 0.0), col)
            for x in (-0.4, 0.3): cv.line(T([(x, -ry), (x * 1.2, y0 - 0.5)]), LW_IN * 0.7, clip=cm, opacity=0.6)
            knot = h.get("knot", "back")
            if knot:   # the knot at the nape shows as two ends past the jaw on the far side
                kx = rx + 0.02
                cv.shape(T([(kx - 0.1, y0 - 0.05), (kx + 0.28, y0 + 0.2), (kx + 0.2, y0 + 0.45), (kx - 0.02, y0 + 0.2)]), shade(col, -0.08), LW * 0.75, grad=0.1)
                cv.shape(T([(kx - 0.12, y0 + 0.02), (kx + 0.05, y0 + 0.35), (kx - 0.12, y0 + 0.5), (kx - 0.2, y0 + 0.2)]), col, LW * 0.75, grad=0.1)
        else:
            ya, yb = -0.84, -0.6
            xa, xb = head_x_at(hg, ya) + 0.06, head_x_at(hg, yb) + 0.06
            cm = cv.shape(T([(-xa, ya), (0.0, ya - 0.05), (xa, ya), (xb, yb), (0.0, yb + 0.02), (-xb, yb)]), col, LW * 0.85, grad=0.1)
            if h.get("stripe"): cv.fill(T([(-xb - 0.1, (ya + yb) / 2 - 0.035), (xb + 0.1, (ya + yb) / 2 - 0.035 - 0.02), (xb + 0.1, (ya + yb) / 2 + 0.03), (-xb - 0.1, (ya + yb) / 2 + 0.035)]), h["stripe"], clip=cm, grad=0)
            if h.get("knot") not in (False, None):
                cv.shape(T([(xb - 0.05, yb - 0.08), (xb + 0.3, yb + 0.1), (xb + 0.18, yb + 0.25), (xb, yb + 0.05)]), col, LW * 0.75, grad=0.1)
    elif k == "diver":
        shell = h.get("shell", "#c79a3e"); trim = h.get("trim", shade(shell, -0.4))
        outer = ell(0, 0.06, 1.3, 1.26, n=120)
        port = ell(0.0, 0.08, 0.74, 0.72, n=80)
        mo = cv.mask_of(outer)
        # collar / corselet (the helmet sits on it)
        cv.shape(T([(-1.05, 0.95), (0.0, 0.9), (1.05, 0.95), ("c", 1.32, 1.2), (1.2, 1.45), (0.0, 1.55), (-1.2, 1.45), ("c", -1.32, 1.2)]), shade(shell, -0.08), LW * 0.9, grad=0.12)
        for x in np.linspace(-1.0, 1.0, 6): cv.oval(x, 1.28 - 0.1 * (1 - abs(x)) + dy, 0.045, 0.045, trim, 0.016)
        hole = ImageChops.invert(cv.mask_of(ell(0.0, 0.08 + dy, 0.6, 0.58, n=80)))
        hm_ = cv.shape(T(outer), shell, LW * 1.0, clip=hole, grad=0.2)
        P_, _ = cv.hand(T(outer), True, amp=0.008)
        cv.stroke(P_, LW, INK, closed=True, prepared=True)
        cv.blob(T(ell(-0.55, -0.6, 0.3, 0.13, rot=-0.7)), "#fff4d8", clip=hm_, opacity=0.55, blur=0.05)
        ring = ImageChops.multiply(cv.mask_of(T(ell(0.0, 0.08, 0.78, 0.76, n=80))), hole)
        cv.fill(None, trim, mask=ring, grad=0.15)
        cv.stroke(T(ell(0.0, 0.08, 0.78, 0.76, n=80)), LW_IN * 1.2, closed=True)
        cv.stroke(T(ell(0.0, 0.08, 0.6, 0.58, n=80)), LW_IN * 1.2, closed=True)
        for i in range(8):
            a = i * math.pi / 4 + 0.2; cv.oval(0.69 * math.cos(a), 0.08 + 0.67 * math.sin(a) + dy, 0.035, 0.035, shade(shell, 0.2), 0.012)
        glass = cv.mask_of(T(ell(0.0, 0.08, 0.6, 0.58, n=80)))
        cv.fill(None, "#cfe8f0", mask=glass, grad=0, tex=0, opacity=0.14)
        cv.blob(T(ell(-0.28, -0.25, 0.18, 0.05, rot=-0.7)), "#ffffff", clip=glass, opacity=0.5)
        for sd in (-1, 1):
            cv.oval(sd * 1.08, -0.2 + dy, 0.17, 0.19, trim, 0.03)
            cv.oval(sd * 1.08, -0.2 + dy, 0.1, 0.11, "#8fb8c4", 0.02, grad=0.05)
        cv.oval(0.0, -1.2 + dy, 0.2, 0.11, trim, 0.03)
    elif k == "chef":
        H = 0.6 + float(h.get("height", 0.55)) * 1.2; pf = float(h.get("puff", 0.11)); col = h.get("crown", "#fbf8f4"); y0 = -0.6
        top = []
        n = 7
        for i in range(n + 1):
            t = i / n; x = -0.98 + 1.96 * t
            top.append((x, y0 - 0.3 - H + 0.18 * (abs(t - 0.5) * 2) ** 2))
        pts = [(-0.82, y0 - 0.25), (-1.0, y0 - 0.5)] + [("c", x, y) if i % 2 == 0 else (x, y - pf * 2.2) for i, (x, y) in enumerate(top)] + [(1.0, y0 - 0.5), (0.82, y0 - 0.25)]
        cm = cv.shape(T(pts), col, LW * 0.9, grad=0.1)
        for x in (-0.5, -0.1, 0.32, 0.7): cv.line(T([(x * 0.8, y0 - 0.3), (x, y0 - 0.3 - H * 0.75)]), LW_IN * 0.7, "#b8b0aa", clip=cm, opacity=0.8)
        bm = cv.shape(T([(-0.88, y0 - 0.34), (0.0, y0 - 0.38), (0.88, y0 - 0.34), (0.9, y0 + 0.04), (0.0, y0 + 0.08), (-0.9, y0 + 0.04)]), col, LW * 0.85, grad=0.08)
        cv.line(T([(-0.85, y0 - 0.16), (0.85, y0 - 0.16)]), 0.012, "#c8c0b8", clip=bm, opacity=0.7)
    elif k == "hickory":
        col = h.get("crown", "#3f5f9a"); stp = h.get("stripe", "#f2efe8"); y0 = -0.48
        cm = cv.shape(T([(-0.96, y0 + 0.02), (-1.06, y0 - 0.38), (-0.82, y0 - 0.78), (0.0, y0 - 0.92), (0.82, y0 - 0.78), (1.06, y0 - 0.38), (0.96, y0 + 0.02)]), col, LW * 0.9, grad=0.12)
        for x in np.arange(-1.0, 1.05, 0.12):
            cv.line(T([(x * 0.98, y0 + 0.05), (x * 0.85, y0 - 0.5), (x * 0.5, y0 - 0.95)]), 0.022, stp, clip=cm, taper=False)
        cv.blob(T(ell(0.4, y0 - 0.3, 0.5, 0.4)), "#1a2440", clip=cm, opacity=0.18, blur=0.1)
        cv.shape(T([(-0.86, y0 + 0.0), (0.0, y0 - 0.05), (0.86, y0 + 0.0), (0.7, y0 + 0.16), (0.0, y0 + 0.2), (-0.7, y0 + 0.16)]), shade(col, -0.35), LW * 0.85, grad=0.1)
    else:
        print("  ! unknown hat kind", k, "- skipped", flush=True); return None
    im = cv.out()
    if path: ink.save_part(im, path, R)
    return im


# =============================================================================================== body
def body_geom(sp):
    b = sp["body"]; W = float(b["W"]); Hh = float(b["H"])
    kid = b["build"] == "kid"
    bw = W * (0.98 if not kid else 1.0)
    bh = (2.08 if not kid else 1.55) * Hh
    y0 = 0.78; y1 = y0 + bh; bx = 0.0
    leg = float(sp["limbs"].get("legLen", 1.3))
    # the rig's leg bones are fixed (1.17 + 1.12 hu): hip-to-foot well under that reads as bent knees, so leg length only
    # nudges the stance (2.05..2.22 below the torso, the kit default is 2.05); real height differences come from the Toon's height h
    feet = y1 + max(2.05, min(2.22, 2.05 * (leg / 1.3) ** 0.3))
    x0, x1 = bx - bw, bx + bw
    return dict(bw=bw, bh=bh, bx=bx, y0=y0, y1=y1, x0=x0, x1=x1, feet=feet, hips=(bx, y1 - 0.2), neck=(bx * 0.5, y0),
                shL=(x0 + 0.15, y0 + 0.4), shR=(x1 - 0.15, y0 + 0.4), hipL=(bx - 0.28, y1 - 0.2), hipR=(bx + 0.3, y1 - 0.2), headk=1.0)


def torso_path(sp, g):
    bw, y0, y1, bh = g["bw"], g["y0"], g["y1"], g["bh"]; sh = sp["body"]["shape"]
    if sh == "egg":
        R_ = [(0.0, y0 - 0.03), (bw * 0.6, y0 + 0.02), (bw * 0.88, y0 + 0.32), (bw * 1.0, y0 + bh * 0.62), (bw * 0.92, y1 - 0.16), (bw * 0.62, y1 + 0.01), (0.0, y1 + 0.03)]
    elif sh == "pear":
        R_ = [(0.0, y0 - 0.03), (bw * 0.62, y0 + 0.02), (bw * 0.78, y0 + 0.3), (bw * 0.8, y0 + bh * 0.42), (bw * 1.0, y0 + bh * 0.78), (bw * 0.9, y1 - 0.08), (bw * 0.55, y1 + 0.02), (0.0, y1 + 0.03)]
    else:
        R_ = [(0.0, y0 - 0.03), (bw * 0.72, y0 + 0.01), (bw * 0.95, y0 + 0.24), (bw * 1.0, y0 + bh * 0.5), (bw * 0.98, y1 - 0.2), (bw * 0.8, y1 - 0.01), (0.0, y1 + 0.02)]
    L_ = [(-x, y) for x, y in reversed(R_[1:-1])]
    return R_ + L_


def has_skirt(sp): return bool(sp.get("skirt"))


def outer_kind(sp):
    ts = [L["t"] for L in sp["layers"]]
    for t in ("coat", "jacket", "jumper", "shirt", "blouse"):
        if t in ts: return t
    return "shirt"


def skirt_geom(sp, g):
    s = sp["skirt"]; leg = g["feet"] - g["y1"]
    top = g["y1"] - 0.2
    bot = g["y1"] + leg * (0.52 if s.get("length", "knee") == "knee" else 0.86)
    bot = min(bot, 5.3)
    fl = float(s.get("flare", 1.25)); wt = g["bw"] * 0.86; wb = wt * fl
    return top, bot, wt, wb


def paint_skirt(cv, sp, g):
    s = sp["skirt"]; top, bot, wt, wb = skirt_geom(sp, g); col = s.get("color", "#6a6a6a")
    if s.get("shape") == "bell":
        pts = [(-wt, top), (0.0, top - 0.02), (wt, top), (wt * 1.18, top + (bot - top) * 0.35), (wb, bot - 0.06), (wb * 0.5, bot + 0.02), (0.0, bot), (-wb * 0.5, bot + 0.02), (-wb, bot - 0.06), (-wt * 1.18, top + (bot - top) * 0.35)]
    else:
        pts = [(-wt, top), (0.0, top - 0.02), (wt, top), ("c", wb, bot - 0.04), (wb * 0.5, bot + 0.02), (0.0, bot), (-wb * 0.5, bot + 0.02), ("c", -wb, bot - 0.04)]
    m = cv.shape(pts, col, LW, grad=0.12)
    pattern(cv, s.get("pattern"), m, (-wb, top, wb, bot), col)
    n = int(s.get("pleats", 0) or 0)
    if n:
        for i in range(1, n):
            t = i / n; xa = -wt + 2 * wt * t; xb = -wb + 2 * wb * t
            cv.line([(xa, top + 0.15), (xb, bot - 0.02)], LW_IN * 0.6, clip=m, opacity=0.6, taper=True)
    else:
        for t in (0.3, 0.7):
            xa = -wt + 2 * wt * t; xb = -wb + 2 * wb * t
            cv.line([(xa, top + (bot - top) * 0.45), (xb, bot - 0.03)], LW_IN * 0.6, clip=m, opacity=0.5)
    return m


def neck_V(g, openW, tipf, bw):
    """jacket/coat front opening: half-width openW (fraction of bw) at the neck, closing at tip (fraction of torso height)"""
    y0, bh = g["y0"], g["bh"]; ow = max(0.08, openW * bw * 0.9); ty = y0 + tipf * bh
    return [(-ow, y0 - 0.15), (ow, y0 - 0.15), (ow * 0.95, y0 + 0.05), ("c", 0.0, ty), (-ow * 0.95, y0 + 0.05)], ty, ow


def paint_body(sp, R, path=None, want=("body",)):
    """body.png (want body) or tails.png (want tails)."""
    g = body_geom(sp)
    cv = Canvas(BODY_W * R, BODY_H * R, BODY_W * R / 2, BODY_OY * R, R, seed=sseed(sp["role"], "body", want[0]))
    bw, y0, y1, bh = g["bw"], g["y0"], g["y1"], g["bh"]
    layers = sp["layers"]
    coat = next((L for L in layers if L["t"] == "coat" or L.get("tails")), None)
    if want[0] == "tails":
        if not coat: return None
        import re
        long_ = coat.get("tails") or bool(re.search(r"long [a-z -]{0,20}coat", sp["doc"].lower()))
        Lc = 1.35 if long_ else 0.62
        col = coat["color"]; ta, tb = y1 - 0.35, y1 + Lc
        wtop = bw * 0.92; wbot = bw * (0.95 if not coat.get("tails") else 0.8)
        if coat.get("tails"):   # frock: two narrow tails hanging from the waist seam, a gap between them
            for sd in (-1, 1):
                m = cv.shape([("c", sd * 0.03, ta), ("c", sd * wtop * 0.95, ta), ("c", sd * wtop * 0.78, tb - 0.05), (sd * wtop * 0.55, tb + 0.02), ("c", sd * 0.12, tb - 0.08)], col, LW, grad=0.14)
                pattern(cv, coat.get("pattern"), m, (-bw, ta, bw, tb), col)
                cv.line([(sd * wtop * 0.5, ta + 0.1), (sd * wtop * 0.45, tb - 0.15)], LW_IN * 0.7, clip=m, opacity=0.6)
        else:   # coat skirt: straight flared sides, a curved hem, a short back vent
            wb2 = wtop * 1.08
            wb2 = wtop * (1.15 if long_ else 1.1)
            m = cv.shape([("c", -wtop, ta), ("c", wtop, ta), ("c", wb2, tb - 0.04), (wb2 * 0.5, tb + 0.02), (0.0, tb + 0.03), (-wb2 * 0.5, tb + 0.02), ("c", -wb2, tb - 0.04)], col, LW, grad=0.14)
            pattern(cv, coat.get("pattern"), m, (-bw, ta, bw, tb), col)
            for sd in (-1, 1): cv.line([(sd * wtop * 0.55, ta + 0.15), (sd * wb2 * 0.6, tb - 0.06)], LW_IN * 0.6, clip=m, opacity=0.5)
        im = cv.out()
        if path: ink.save_part(im, path, R)
        return im
    tp = torso_path(sp, g)
    T, _ = cv.hand(catmull(tp), True, amp=0.01)
    tm = cv.mask_of(T)
    box = (-bw, y0, bw, y1)
    skirt = has_skirt(sp)
    tr = sp.get("trousers")
    band = float(sp["body"].get("band", 0.07 if tr else 0.0) or 0.0)
    if skirt: band = 0.0
    oc = outer_kind(sp)
    hem = y1 - band * bh if band else y1 + 0.2
    # --- base under everything: skin at the neck, then trousers band
    if sp["hair"].get("style") == "long":
        paint_hair_back(cv, sp, head_geom(sp), hair_paths(sp, head_geom(sp))[0], where="body")
    cv.fill(None, sp["skin"], mask=tm, grad=0.05)
    if tr and not skirt:
        cv.fill(None, tr, mask=tm, grad=0.1)
    def region(yb):
        return ImageChops.multiply(tm, cv.mask_of([(-3, y0 - 0.4), (3, y0 - 0.4), (3, yb), (0.0, yb + 0.015), (-3, yb)]))
    deferred = []; under_neck = None
    for i, L in enumerate(layers):
        t = L["t"]; col = L.get("color", "#888888")
        if t in ("belt", "apron", "pocket", "buttons", "chain", "rose") or (skirt and t in ("belt",)):
            deferred.append(L); continue
        if t in ("shirt", "blouse"):
            m = region(hem if not skirt else y1 + 0.2)
            cv.fill(None, col, mask=m, grad=0.12)
            pattern(cv, L.get("pattern"), m, box, col)
            cv.line([(-bw * 1.1, hem), (0.0, hem + 0.015), (bw * 1.1, hem)], LW_IN, clip=tm) if (tr and not skirt) else None
            cl = L.get("collar", "point" if t == "shirt" else "round"); cw = float(L.get("collarW", 0.3)) * 0.95
            if L.get("placket", t == "shirt") and cl != "none":
                cv.line([(0.0, y0 + 0.1), (0.005, hem - 0.04)], LW_IN * 0.7, clip=m, opacity=0.8)
                for yy in np.arange(y0 + 0.3, hem - 0.1, 0.3): cv.dot(0.04, yy, 0.025, shade(col, -0.3), clip=m)
            if cl == "point":
                for sd in (-1, 1):
                    cv.shape([(sd * 0.03, y0 + 0.02), ("c", sd * (cw + 0.12), y0 - 0.06), (sd * (cw + 0.06), y0 + 0.12), ("c", sd * (0.1 + cw * 0.3), y0 + 0.28)], shade(col, 0.06), LW_IN * 1.1, grad=0.05)
            elif cl == "round":
                for sd in (-1, 1):
                    cv.shape([(sd * 0.02, y0 + 0.02), (sd * (cw + 0.04), y0 - 0.04), (sd * (cw + 0.1), y0 + 0.1), (sd * (cw * 0.6), y0 + 0.24), (sd * 0.05, y0 + 0.17)], shade(col, 0.1), LW_IN * 1.1, grad=0.04)
            under_neck = col
        elif t == "jumper":
            nw = float(L.get("neckW", 0.36)) * 0.62; nd = float(L.get("neckD", 0.09)) * 1.6 + 0.06
            m = region(hem if not skirt else y1 + 0.2)
            neck = cv.mask_of(catmull([(-nw, y0 - 0.2), (nw, y0 - 0.2), (nw, y0 - 0.02), (nw * 0.7, y0 + nd * 0.7), (0.0, y0 + nd), (-nw * 0.7, y0 + nd * 0.7), (-nw, y0 - 0.02)]))
            if under_neck is None:
                cv.fill(None, sp["skin"], mask=ImageChops.multiply(neck, tm), grad=0.05)
            m = ImageChops.subtract(m, neck)
            cv.fill(None, col, mask=m, grad=0.13)
            pattern(cv, L.get("pattern"), m, (-bw, y0, bw, hem), col)
            cv.stroke(catmull([(-nw, y0 - 0.02), (-nw * 0.7, y0 + nd * 0.7), (0.0, y0 + nd), (nw * 0.7, y0 + nd * 0.7), (nw, y0 - 0.02)], closed=False), LW_IN * 1.2, clip=tm)
            cv.stroke(catmull([(-nw - 0.07, y0 - 0.02), (-nw * 0.75 - 0.06, y0 + nd * 0.7 + 0.06), (0.0, y0 + nd + 0.08), (nw * 0.75 + 0.06, y0 + nd * 0.7 + 0.06), (nw + 0.07, y0 - 0.02)], closed=False), LW_IN * 0.7, clip=m, opacity=0.7)
            if not skirt:   # ribbed hem
                hb = hem - 0.13
                cv.line([(-bw * 1.1, hb), (0.0, hb + 0.01), (bw * 1.1, hb)], LW_IN * 0.8, clip=m)
                for x in np.arange(-bw, bw, 0.07): cv.line([(x, hb + 0.02), (x, hem - 0.01)], 0.009, shade(col, -0.3), clip=m, taper=False, opacity=0.7)
                if tr: cv.line([(-bw * 1.1, hem), (0.0, hem + 0.015), (bw * 1.1, hem)], LW_IN, clip=tm)
            under_neck = col
        elif t in ("jacket", "coat"):
            lap = L.get("lapels", t == "jacket"); ow_ = float(L.get("openW", 0.36)); tip = float(L.get("tip", 0.45))
            jhem = (y1 + 0.2) if (t == "coat" or skirt or L.get("vest") is None and False) else hem
            if L.get("vest"): jhem = hem
            if t == "jacket" and not skirt: jhem = hem
            V, ty, ow = neck_V(g, ow_, tip, bw)
            vm = cv.mask_of(catmull(V))
            m = ImageChops.subtract(region(jhem), vm)
            # small hem split below the closure
            if t == "jacket" and not L.get("vest"):
                m = ImageChops.subtract(m, cv.mask_of([(0.0, jhem - 0.16), (0.12, jhem + 0.05), (-0.12, jhem + 0.05)]))
            cv.fill(None, col, mask=m, grad=0.14)
            pattern(cv, L.get("pattern"), m, (-bw, y0, bw, jhem), col)
            if L.get("rim"): cv.blob([(-bw * 0.95, y0 + 0.3), (-bw * 0.85, y0 + 0.3), (-bw * 0.83, y1 - 0.4), (-bw * 0.93, y1 - 0.4)], shade(col, 0.45), clip=m, opacity=0.6, blur=0.03)
            # edges of the opening
            cv.line([(-ow * 0.95, y0 + 0.03), ("c", 0.0, ty)] if False else [(-ow * 0.95, y0 + 0.03), (-ow * 0.45, (y0 + ty) / 2), (0.0, ty)], LW_IN * 1.15, clip=tm)
            cv.line([(ow * 0.95, y0 + 0.03), (ow * 0.45, (y0 + ty) / 2), (0.0, ty)], LW_IN * 1.15, clip=tm)
            cv.line([(0.0, ty), (0.01, jhem - 0.02)], LW_IN, clip=m)
            if lap:
                lc = L.get("lapelColor", shade(col, -0.1))
                for sd in (-1, 1):
                    cv.shape([(sd * ow * 0.95, y0 + 0.02), (sd * (ow + 0.2), y0 + 0.06), ("c", sd * (ow + 0.14), y0 + 0.22), (sd * (ow + 0.26), y0 + 0.3), ("c", sd * 0.05, ty - 0.02), (sd * ow * 0.5, (y0 + ty) / 2)], lc, LW_IN * 1.1, clip=tm, grad=0.08)
            nb = int(L.get("buttons", 0) or 0); gap = float(L.get("buttonGap", 0.0) or 0.0)
            bc = L.get("buttonColor", shade(col, -0.35))
            if nb:
                ys = [ty + 0.12 + i * (gap * bh if gap else min(0.26, (jhem - ty - 0.25) / max(1, nb - 0.5))) for i in range(nb)]
                if tip > 0.8:   # buttoned to the neck: the buttons run from the collar down
                    ys = [y0 + 0.2 + i * (gap * bh if gap else (jhem - y0 - 0.45) / max(1, nb - 1)) for i in range(nb)]
                for yy in ys:
                    if yy < jhem - 0.08: cv.oval(0.05 if tip <= 0.8 else 0.0, yy, 0.045, 0.045, bc, 0.018, grad=0.25)
            if L.get("collarButtons"):
                for sd in (-1, 1): cv.oval(sd * 0.2, y0 + 0.1, 0.035, 0.035, bc, 0.015)
            wl = L.get("welts", True if t == "jacket" else False)
            nwl = int(wl) if not isinstance(wl, bool) else (2 if wl else 0)
            if nwl:
                for k_, (x, y) in enumerate([(-0.55, y1 - 0.5), (0.55, y1 - 0.5), (0.5, y0 + 0.45)][:nwl]):
                    cv.line([(x * bw - 0.14, y), (x * bw + 0.14, y - 0.01)], LW_IN * 0.8, clip=m)
            under_neck = col
        elif t == "tie":
            ln = min(y1 - 0.35, y0 + bh * 0.55)
            m = cv.shape([(-0.06, y0 + 0.04), (0.06, y0 + 0.04), (0.05, y0 + 0.16), (0.11, ln - 0.08), ("c", 0.0, ln + 0.02), (-0.11, ln - 0.08), (-0.05, y0 + 0.16)], col, LW_IN * 1.1, clip=tm, grad=0.12)
            if L.get("stripes"):
                for yy in np.arange(y0 + 0.2, ln, 0.12): cv.line([(-0.12, yy), (0.12, yy - 0.07)], 0.02, L["stripes"], clip=m, taper=False)
            if L.get("dots"):
                for yy in np.arange(y0 + 0.22, ln - 0.05, 0.1): cv.dot(0.0 + (0.03 if int(yy * 10) % 2 else -0.03), yy, 0.017, L["dots"], clip=m)
            cv.shape([(-0.07, y0 + 0.0), (0.07, y0 + 0.0), (0.055, y0 + 0.13), (-0.055, y0 + 0.13)], shade(col, -0.08), LW_IN, clip=tm, grad=0.05)
        elif t == "bowtie":
            for sd in (-1, 1): cv.shape([(sd * 0.03, y0 + 0.07), (sd * 0.2, y0 - 0.02), (sd * 0.22, y0 + 0.2), (sd * 0.03, y0 + 0.12)], col, LW_IN, grad=0.1)
            cv.oval(0.0, y0 + 0.09, 0.05, 0.05, shade(col, -0.15), LW_IN)
        elif t == "scarf":
            tl = float(L.get("tail", 0.3)) * 1.8
            cv.shape([(-0.55, y0 - 0.05), (0.0, y0 + 0.08), (0.55, y0 - 0.05), (0.5, y0 + 0.13), (0.0, y0 + 0.26), (-0.5, y0 + 0.13)], col, LW_IN * 1.2, grad=0.1, clip=tm)
            cv.shape([(0.12, y0 + 0.14), (0.34, y0 + 0.2), (0.4, y0 + 0.2 + tl), ("c", 0.26, y0 + 0.24 + tl), (0.18, y0 + 0.24 + tl * 0.6), (0.08, y0 + 0.3)], shade(col, -0.06), LW_IN * 1.1, grad=0.1)
            cv.oval(0.14, y0 + 0.17, 0.08, 0.07, col, LW_IN)
        elif t == "suspenders":
            xs = float(L.get("x", 0.45)) * bw; dc = L.get("dash")
            for sd in (-1, 1):
                m = cv.shape([(sd * xs - 0.05, y0 - 0.1), (sd * xs + 0.05, y0 - 0.1), (sd * xs * 0.92 + 0.05, hem + 0.02), (sd * xs * 0.92 - 0.05, hem + 0.02)], col, LW_IN, clip=tm, grad=0.08, smooth=False)
                if dc and dc != col:
                    for yy in np.arange(y0, hem, 0.08): cv.line([(sd * xs * (1 - 0.08 * (yy - y0) / bh) - 0.02, yy), (sd * xs * (1 - 0.08 * (yy - y0) / bh) - 0.02, yy + 0.04)], 0.008, dc, clip=m, taper=False)
                elif dc:
                    for yy in np.arange(y0, hem, 0.08): cv.line([(sd * xs - 0.025, yy), (sd * xs - 0.025, yy + 0.04)], 0.008, shade(col, 0.35), clip=m, taper=False)
                cv.oval(sd * xs * 0.93, hem - 0.12, 0.035, 0.035, shade(col, 0.3), 0.012)
        elif t == "placket":
            x = float(L.get("x", 0.0)) * bw; to = y0 + float(L.get("to", 0.9)) * bh
            cv.line([(x, y0 + 0.08), (x + 0.005, min(to, hem - 0.02))], LW_IN * 0.9, clip=tm)
            cv.line([(x + 0.025, y0 + 0.08), (x + 0.03, min(to, hem - 0.02))], 0.008, "#d8d4cc", clip=tm, opacity=0.7, taper=False)
            cv.shape([(x - 0.03, y0 + 0.1), (x + 0.03, y0 + 0.1), (x + 0.025, y0 + 0.24), (x - 0.025, y0 + 0.24)], "#c8c4bc", 0.012, grad=0.2)
    # the torso outline (heavy) before the skirt so the skirt sits on top
    if not skirt or True:
        cv.stroke(T, LW, INK, closed=True, prepared=True)
    if skirt:
        sm = paint_skirt(cv, sp, g)
        allm = ImageChops.lighter(tm, sm)
    else:
        allm = tm
    for L in deferred:
        t = L["t"]; col = L.get("color", "#888888")
        if t == "belt":
            yb = y1 - float(L.get("y", 0.2)) * bh; hh = max(0.07, float(L.get("h", 0.05)) * bh * 0.9)
            if skirt: yb = min(yb, y1 - 0.2)
            m = cv.shape([(-bw * 1.2, yb - hh / 2), (bw * 1.2, yb - hh / 2 - 0.01), (bw * 1.2, yb + hh / 2), (-bw * 1.2, yb + hh / 2 + 0.01)], col, LW_IN, clip=tm if not skirt else allm, grad=0.1, smooth=False)
            bk = L.get("buckle")
            if bk:
                cv.shape([(-0.09, yb - hh / 2 - 0.02), (0.09, yb - hh / 2 - 0.02), (0.09, yb + hh / 2 + 0.02), (-0.09, yb + hh / 2 + 0.02)], bk, LW_IN * 0.9, grad=0.2, smooth=False)
                if bk != col: cv.fill([(-0.04, yb - hh / 4), (0.04, yb - hh / 4), (0.04, yb + hh / 4), (-0.04, yb + hh / 4)], col, grad=0)
        elif t == "apron":
            bib = L.get("bib", 0.0); bib = 0.5 if bib is True else float(bib or 0.0)
            wa = float(L.get("width", 0.7)) * bw; wb_ = float(L.get("bibW", 0.5)) * bw * 0.8
            yw = y1 - float(L.get("waist", 0.3)) * bh
            if skirt:
                st, sb, _, _ = skirt_geom(sp, g); bot = yw + float(L.get("to", 0.8)) * (sb - yw)
            else:
                full = y1 + 0.35; bot = yw + float(L.get("to", 1.0)) * (full - yw)
            ybt = yw - bib * bh
            pts = [(-wb_, ybt), (wb_, ybt), (wb_ * 1.02, yw), ("c", wa, yw + 0.04), (wa * 1.05, bot - 0.05), (0.0, bot + 0.01), (-wa * 1.05, bot - 0.05), ("c", -wa, yw + 0.04), (-wb_ * 1.02, yw)]
            if bot <= yw + 0.05: pts = [(-wb_, ybt), (wb_, ybt), (wb_ * 1.02, bot), (-wb_ * 1.02, bot)]
            if bib <= 0.01: pts = [("c", -wa * 0.95, yw), ("c", wa * 0.95, yw), ("c", wa * 1.05, bot - 0.04), (0.0, bot + 0.01), ("c", -wa * 1.05, bot - 0.04)]
            m = cv.shape(pts, col, LW_IN * 1.2, grad=0.1)
            pattern(cv, L.get("pattern"), m, (-wa, ybt, wa, bot), col)
            for sd in ((-1, 1) if bib > 0.01 else ()):
                cv.line([(sd * wb_ * 0.9, ybt + 0.02), (sd * (wb_ + 0.18), y0 + 0.12), (sd * (wb_ + 0.25), y0 - 0.05)], 0.05, shade(col, -0.1), clip=tm)
                if L.get("overalls"): cv.oval(sd * wb_ * 0.75, ybt + 0.1, 0.04, 0.04, "#c8b060", 0.014)
            if not L.get("overalls") and bot > yw + 0.05:
                cv.line([(-wa * 1.0, yw), (0.0, yw + 0.01), (wa * 1.0, yw)], 0.035, shade(col, -0.15), clip=m)
        elif t == "pocket":
            x = float(L.get("x", 0.0)) * bw; yy = y1 - float(L.get("y", 0.3)) * bh
            w = float(L.get("w", 0.24)) * bw * 1.1; hh = float(L.get("h", 0.05)) * bh
            clipm = allm
            if hh < 0.15:
                cv.shape([(x - w / 2, yy - 0.02), (x + w / 2, yy - 0.025), (x + w / 2, yy + max(0.05, hh * 0.5)), (x - w / 2, yy + max(0.05, hh * 0.5))], col, LW_IN * 0.85, clip=clipm, grad=0.05, smooth=False)
            else:
                cv.shape([(x - w / 2, yy - hh / 2), (x + w / 2, yy - hh / 2 - 0.01), (x + w / 2 - 0.01, yy + hh / 2), (x - w / 2 + 0.01, yy + hh / 2 + 0.01)], col, LW_IN * 0.9, clip=clipm, grad=0.08, smooth=False)
                if L.get("flap"):
                    cv.shape([(x - w / 2 - 0.02, yy - hh / 2 - 0.02), (x + w / 2 + 0.02, yy - hh / 2 - 0.03), (x + w / 2, yy - hh / 2 + 0.1), (x, yy - hh / 2 + 0.14), (x - w / 2, yy - hh / 2 + 0.1)], shade(col, -0.08), LW_IN * 0.9, clip=clipm, grad=0.08)
                    cv.oval(x, yy - hh / 2 + 0.08, 0.025, 0.025, shade(col, -0.4), 0.01)
        elif t == "buttons":
            n = int(L.get("n", 3)); a = float(L.get("from", 0.6)); b = float(L.get("to", 0.3)); x = float(L.get("x", 0.0)) * bw
            r_ = max(0.022, float(L.get("r", 0.03)) * 1.7)
            for i in range(n):
                yy = y1 - (a + (b - a) * (i / max(1, n - 1))) * bh
                cv.oval(x, yy, r_, r_, col, 0.014, grad=0.25)
        elif t == "chain":
            yy = y1 - float(L.get("y", 0.4)) * bh
            cv.line([(0.05, yy), (bw * 0.25, yy + 0.12), (bw * 0.5, yy + 0.02)], 0.022, col)
            if L.get("fob"): cv.oval(bw * 0.24, yy + 0.2, 0.05, 0.06, col, 0.015)
            else: cv.oval(bw * 0.5, yy + 0.02, 0.05, 0.05, col, 0.015)
        elif t == "rose":
            x = float(L.get("x", -0.45)) * bw; yy = y1 - float(L.get("y", 0.8)) * bh
            cv.line([(x, yy + 0.04), (x - 0.03, yy + 0.18)], 0.02, "#3a6a2a")
            cv.oval(x, yy, 0.08, 0.075, col, 0.02, harm=[(5, 0.1, 0.0)])
            cv.line(ell(x, yy, 0.035, 0.03, n=10, a0=0.5, a1=5.2), 0.01, shade(col, -0.4))
    doc = sp["doc"].lower(); r = np.random.default_rng(sseed(sp["role"], "marks"))
    if "oil on" in doc:   # "oil on his belly"
        for _ in range(3):
            x, y = r.uniform(-bw * 0.4, bw * 0.4), r.uniform(y1 - bh * 0.45, y1 - bh * 0.2)
            cv.blob(ell(x, y, r.uniform(0.07, 0.13), r.uniform(0.04, 0.08), rot=r.uniform(0, 3), harm=[(3, 0.2, r.uniform(0, 6))]), "#2a2620", clip=allm, opacity=0.55)
    if "stained" in doc or "dusty" in doc or "dirty" in doc:
        sc_ = "#8a7a5a" if "stained" in doc else "#c8bca4"
        for _ in range(7 if "stained" in doc else 40):
            x, y = r.uniform(-bw * 0.8, bw * 0.8), r.uniform(y0 + 0.3, y1 + (0.3 if "stained" in doc else 0))
            rr = r.uniform(0.04, 0.09) if "stained" in doc else r.uniform(0.01, 0.025)
            cv.blob(ell(x, y, rr, rr * 0.8, harm=[(3, 0.2, r.uniform(0, 6))]), sc_, clip=allm, opacity=0.35 if "stained" in doc else 0.5)
    im = cv.out()
    if path: ink.save_part(im, path, R)
    return im


# =============================================================================================== head
def paint_head(sp, R, path=None):
    hg = head_geom(sp); S = HEAD_C * R
    cv = Canvas(S, S, S / 2, S / 2, R, seed=sseed(sp["role"], "head"))
    back, front, extra = hair_paths(sp, hg)
    paint_hair_back(cv, sp, hg, back)
    # exactly the same hand path as paint_face's head mask
    P, _ = Canvas(S, S, S / 2, S / 2, R, seed=sseed(sp["role"], "headpath")).hand(head_path(hg), True, amp=0.008)
    hm = cv.mask_of(P)
    cv.fill(None, sp["skin"], mask=hm, grad=0.05, tex=0.02)
    cv.blob(ell(0.45, 0.3, 0.72, 0.9), "#e9d3c7", clip=hm, opacity=0.5, blur=0.22)
    cv.blob(ell(-0.15, -0.08, 0.72, 0.78), "#fffaf4", clip=hm, opacity=0.4, blur=0.3)
    cv.stroke(P, LW * 1.1, INK, closed=True, prepared=True)
    paint_hair_front(cv, sp, hg, front, extra, hm)
    im = cv.out()
    if path: ink.save_part(im, path, R)
    return im


# =============================================================================================== props (separate cards, not used by the rig)
def paint_prop(kind, p, R, path):
    W, H = int(2.4 * R), int(3.2 * R)
    cv = Canvas(W, H, W / 2, H / 2, R, seed=sseed("prop", kind))
    if kind == "cane":
        L_ = float(p.get("length", 2.0)) * 0.75
        cv.line([(0.0, -L_ / 2), (0.02, L_ / 2)], 0.09, INK, taper=False); cv.line([(0.0, -L_ / 2), (0.02, L_ / 2)], 0.05, "#3a2418", taper=False)
        cv.line([(0.0, -L_ / 2), (-0.05, -L_ / 2 - 0.2), (-0.28, -L_ / 2 - 0.22), (-0.32, -L_ / 2 - 0.05)], 0.09, INK, taper=False)
        cv.line([(0.0, -L_ / 2), (-0.05, -L_ / 2 - 0.2), (-0.28, -L_ / 2 - 0.22), (-0.32, -L_ / 2 - 0.05)], 0.05, "#e0b048", taper=False)
    elif kind == "saw":
        cv.shape([(-0.9, -0.1), (0.55, -0.2), (0.55, 0.18), ("c", -0.9, 0.08)], "#c8ccd2", LW * 0.7, grad=0.2)
        for x in np.linspace(-0.85, 0.5, 18): cv.line([(x, 0.06 + (x + 0.9) * 0.07), (x + 0.04, 0.13 + (x + 0.9) * 0.07)], 0.012, taper=False)
        cv.shape([(0.5, -0.3), (0.95, -0.32), (1.0, 0.28), (0.5, 0.26)], "#a8642e", LW * 0.7, grad=0.15)
        cv.shape([(0.65, -0.12), (0.85, -0.13), (0.86, 0.1), (0.66, 0.1)], "#000000", LW_IN, grad=0)
    elif kind == "teacup":
        cv.shape([(-0.46, 0.2), (0.46, 0.2), (0.38, 0.3), (-0.38, 0.3)], "#f4efe6", LW_IN * 1.2, grad=0.1)
        m = cv.shape([(-0.25, -0.2), (0.25, -0.2), (0.2, 0.15), (0.0, 0.2), (-0.2, 0.15)], "#f4efe6", LW_IN * 1.2, grad=0.15)
        cv.line([(-0.22, -0.12), (0.22, -0.12)], 0.02, "#7a4a9a", clip=m)
        cv.line(ell(0.32, -0.02, 0.1, 0.09, n=16, a0=-1.6, a1=1.6), LW_IN * 1.2)
    elif kind == "newspaper":
        w, h = 0.6 * float(p.get("w", 1.0)), 0.8 * float(p.get("h", 1.28)) * 0.8
        m = cv.shape([(-w, -h), (w, -h - 0.02), (w + 0.02, h), (-w, h + 0.02)], "#ece6d6", LW_IN * 1.3, grad=0.1, smooth=False)
        cv.fill([(-w + 0.08, -h + 0.08), (w - 0.08, -h + 0.08), (w - 0.08, -h + 0.25), (-w + 0.08, -h + 0.25)], "#2a2430", clip=m, grad=0)
        for yy in np.arange(-h + 0.35, h - 0.05, 0.07): cv.line([(-w + 0.08, yy), (-0.05, yy)], 0.012, "#7a7480", clip=m, taper=False); cv.line([(0.05, yy), (w - 0.08, yy)], 0.012, "#7a7480", clip=m, taper=False)
    elif kind == "marble":
        r_ = max(0.12, float(p.get("r", 0.05)) * 3)
        m = cv.oval(0, 0, r_, r_, "#5aa0d8", LW_IN, grad=0.3); cv.line([(-r_ * 0.6, 0.0), (0.0, -r_ * 0.3), (r_ * 0.6, 0.1)], 0.02, "#f4f4f4", clip=m)
        cv.dot(-r_ * 0.35, -r_ * 0.4, r_ * 0.15, "#ffffff", clip=m)
    else:
        return False
    im = cv.out(); bb = im.getbbox()
    ink.save_part(im, path, R); return True


# =============================================================================================== parts writer
FACE_PRESETS = {
    "neutral": dict(eo=0.8, mo_smile=0.1),
    "blink": dict(eo=0.0, arc=-0.6, mo_smile=0.1),
    "smile": dict(eo=0.75, mo_smile=0.7, mo_open=0.0),
    "laugh": dict(eo=0.0, arc=0.8, mo_open=0.75, mo_smile=0.8, mo_wide=1.1, mo_teeth=1.0),
    "shock": dict(eo=1.0, ew=1.0, brow_lift=0.8, mo_open=0.8, mo_wide=0.6),
    "angry": dict(eo=0.6, brow=-0.9, mo_open=0.4, mo_smile=-0.4, mo_teeth=1.0, red=0.5, vein=True),
    "worried": dict(eo=0.8, brow=0.9, mo_smile=-0.3, sweat=True),
    "look_l": dict(eo=0.8, look=-1.0), "look_r": dict(eo=0.8, look=1.0),
    # visemes for lip sync (lipsync.py SHAPE: a o u e i + m/b/p shut, f/v teeth on the lip)
    "v_rest": dict(eo=0.8, mo_open=0.0, mo_smile=0.2), "v_A": dict(eo=0.8, mo_open=0.88, mo_wide=1.05, mo_teeth=0.7),
    "v_O": dict(eo=0.8, mo_open=0.7, mo_wide=0.6, mo_teeth=0.35), "v_U": dict(eo=0.8, mo_open=0.46, mo_wide=0.48, mo_teeth=0.2),
    "v_E": dict(eo=0.8, mo_open=0.56, mo_wide=1.25, mo_teeth=1.0), "v_I": dict(eo=0.8, mo_open=0.44, mo_wide=1.2, mo_teeth=1.0),
    "v_MBP": dict(eo=0.8, mo_open=0.0, mo_wide=0.85, mo_smile=0.0), "v_FV": dict(eo=0.8, mo_open=0.1, mo_wide=1.0, mo_teeth=1.0),
}


def coat_kind(sp):
    for L in sp["layers"]:
        if L.get("tails"): return "frock"
        if L["t"] == "coat": return "duster"
    return "jacket" if any(L["t"] == "jacket" for L in sp["layers"]) else "plain"


def parts(spec_path, out, R=R_DEF, presets=True):
    raw = json.load(open(spec_path)); sp = SPEC.load(spec_path); role = sp["role"]
    d = os.path.join(out, "parts", role); os.makedirs(d, exist_ok=True)
    paint_body(sp, R, os.path.join(d, "body.png"))
    paint_head(sp, R, os.path.join(d, "head.png"))
    has_hat = paint_hat(sp, R, os.path.join(d, "hat.png")) is not None
    if not has_hat and os.path.exists(os.path.join(d, "hat.png")): os.remove(os.path.join(d, "hat.png")); os.remove(os.path.join(d, "hat_n.png"))
    has_tails = paint_body(sp, R, os.path.join(d, "tails.png"), want=("tails",)) is not None
    if not has_tails:
        for f in ("tails.png", "tails_n.png"):
            if os.path.exists(os.path.join(d, f)): os.remove(os.path.join(d, f))
    g = body_geom(sp)
    outer = next((L for L in reversed(sp["layers"]) if L["t"] in ("coat", "jacket", "jumper", "shirt", "blouse")), sp["layers"][0])
    meta = dict(role=role, R=R, geom=g, has_hat=has_hat, has_tails=has_tails,
                colors=dict(sleeve=outer.get("color", "#c8b89a"), legs=sp.get("trousers") or "#3a3240"),
                head_c=HEAD_C, hat=dict(w=HAT_W, h=HAT_H, cy=HAT_CY), body=dict(w=BODY_W, h=BODY_H, oy=BODY_OY), coat_kind=coat_kind(sp),
                drawer=dict(version=VERSION, name=sp["name"], spec=os.path.basename(spec_path), head=head_geom(sp), hat_kind=sp["hat"].get("kind"),
                            hair=sp["hair"].get("style"), limbs=sp["limbs"], skirt=bool(sp.get("skirt")), props=[p.get("kind") for p in sp["props"]],
                            face_presets=sorted(FACE_PRESETS) if presets else []))
    json.dump(meta, open(os.path.join(d, "meta.json"), "w"), indent=1)
    json.dump(raw, open(os.path.join(d, "spec.json"), "w"), indent=1)
    if presets:
        fd = os.path.join(d, "faces"); os.makedirs(fd, exist_ok=True)
        for k, fp in FACE_PRESETS.items():
            if presets == "neutral" and k != "neutral": continue
            paint_face(sp, R, fp, os.path.join(fd, k + ".png"))
    for p in sp["props"]:
        pd = os.path.join(d, "props"); os.makedirs(pd, exist_ok=True)
        paint_prop(p.get("kind"), p, R, os.path.join(pd, p.get("kind") + ".png"))
    print("parts", role, flush=True)
    return meta


def face_key(fp, ver="rk4"):
    """the rig's face-cache key (toonrig.paint_faces): md5 of the 0.02-quantised controls + the mouth version"""
    q = {k: (round(v / 0.02) * 0.02 if isinstance(v, float) else v) for k, v in sorted(fp.items())}
    q["_v"] = ver
    return hashlib.md5(json.dumps(q, sort_keys=True).encode()).hexdigest()[:14], q


_SPEC_CACHE = {}


def spec_for_role(out, role):
    if role not in _SPEC_CACHE:
        p = os.path.join(out, "parts", role, "spec.json"); raw = json.load(open(p))
        _SPEC_CACHE[role] = SPEC.resolve(raw, role)
    return _SPEC_CACHE[role]


def _face_job(job):
    out, faces_dir, role, key, fp, R = job
    p = os.path.join(faces_dir, role, key + ".png")
    if os.path.exists(p): return 0
    os.makedirs(os.path.dirname(p), exist_ok=True)
    paint_face(spec_for_role(out, role), R, fp, p + ".tmp.png"); os.replace(p + ".tmp.png", p); return 1


# =============================================================================================== assembled card (preview)
def assemble(out, role, R=R_DEF, face=None, pose="rest", bg=None, scale=0.5):
    """whole card as the rig rests it: body + tails, ink stick legs and arms (rig widths) with ink ball hands/feet, head, face, hat"""
    d = os.path.join(out, "parts", role); m = json.load(open(os.path.join(d, "meta.json"))); g = m["geom"]
    W, H = int(5.0 * R), int((g["feet"] + 2.6 + 0.4) * R)
    ox, oy = W / 2, 2.6 * R
    if m["has_hat"]: pass
    canvas = Image.new("RGBA", (W, H), (0, 0, 0, 0) if bg is None else bg)
    def at(img, cx_hu, cy_hu, cxp, cyp):
        canvas.alpha_composite(img, (int(round(ox + cx_hu * R - cxp)), int(round(oy + cy_hu * R - cyp))))
    sk = Canvas(W, H, ox, oy, R, seed=sseed(role, "limbs"))
    def limbs(front):
        if not front:
            for s, sg in (("L", -1), ("R", 1)):
                hp = g["hip" + s]; ft = (hp[0] + sg * 0.06, g["feet"])
                kn = ((hp[0] + ft[0]) / 2 + sg * 0.04, (hp[1] + ft[1]) / 2)
                sk.line([hp, kn, ft], 0.078 * 2, INK, taper=False)
                sk.oval(ft[0] + sg * 0.1, ft[1] - 0.03, 0.22, 0.085, INK, 0.01, grad=0)
        else:
            for s, sg in (("L", -1), ("R", 1)):
                sh = g["sh" + s]; sh = (sh[0], sh[1] - 0.08)
                hd = (sh[0] + sg * 0.35, sh[1] + 1.3); el = (sh[0] + sg * 0.3, sh[1] + 0.7)
                sk.line([sh, el, hd], 0.068 * 2, INK, taper=False)
                sk.oval(hd[0], hd[1], 0.14, 0.14, INK, 0.01, grad=0)
    if m["has_tails"]:
        t = Image.open(os.path.join(d, "tails.png")); at(t, 0, 0, t.width / 2, BODY_OY * R)
    limbs(False); canvas.alpha_composite(sk.out()); sk = Canvas(W, H, ox, oy, R, seed=sseed(role, "limbs2"))
    b = Image.open(os.path.join(d, "body.png")); at(b, 0, 0, b.width / 2, BODY_OY * R)
    limbs(True); canvas.alpha_composite(sk.out())
    h = Image.open(os.path.join(d, "head.png")); at(h, 0, 0, h.width / 2, h.height / 2)
    f = face if face is not None else Image.open(os.path.join(d, "faces", "neutral.png"))
    at(f, 0, 0, f.width / 2, f.height / 2)
    if m["has_hat"]:
        t = Image.open(os.path.join(d, "hat.png")); at(t, 0, 0, t.width / 2, HAT_CY * R)
    bb = canvas.getbbox()
    if scale != 1: canvas = canvas.resize((int(W * scale), int(H * scale)), Image.LANCZOS)
    return canvas


if __name__ == "__main__":
    a = sys.argv[1:]
    def opt(k, d=None): return a[a.index(k) + 1] if k in a else d
    out = os.path.abspath(opt("--out", "out"))
    if a[0] == "parts":
        specs = [x for x in a[1:] if x.endswith(".json")]
        nj = int(opt("-j", "1")); pr = opt("--presets", "all"); pr = True if pr == "all" else pr
        if nj > 1:
            from multiprocessing import Pool
            with Pool(nj) as pool: pool.starmap(parts, [(s, out, R_DEF, pr) for s in specs])
        else:
            for s in specs: parts(s, out, R_DEF, pr)
    elif a[0] == "faces":
        jobs = json.load(open(a[1])); nj = int(opt("-j", "8")); fdir = os.path.abspath(opt("--faces", os.path.join(out, "faces")))
        todo, seen = [], set()
        for j in jobs:
            k = (j["role"], j["key"])
            if k in seen or os.path.exists(os.path.join(fdir, j["role"], j["key"] + ".png")): continue
            seen.add(k); todo.append((out, fdir, j["role"], j["key"], j["fp"], j.get("R", R_DEF)))
        print("faces to paint", len(todo), flush=True)
        from multiprocessing import Pool
        with Pool(nj) as pool: n = sum(pool.imap_unordered(_face_job, todo))
        print("faces done", n, flush=True)
    elif a[0] == "card":
        os.makedirs(os.path.join(out, "cards"), exist_ok=True)
        for s in [x for x in a[1:] if x.endswith(".json")]:
            role = SPEC.load(s)["role"]
            assemble(out, role, scale=1.0).save(os.path.join(out, "cards", role + ".png"))
