"""Generic final-video assembler + gates (runs on GitHub Actions via .github/workflows/assemble.yml).

python assemble.py --slices DIR --voice VOICE [--words words.json] --out OUTDIR [--font-dir DIR] [--allow-reencode]

  --slices  folder holding the rendered slices (*.mp4, searched recursively). Order = natural sort of the
            path relative to --slices (artifact folder name first, then file name), so final-s01/seg.mp4,
            final-s02/seg.mp4, ... or seg_s01.mp4, seg_s02.mp4 ... both come out in story order.
  --voice   voice wav/mp3. Kept untouched apart from ONE linear gain to -14 LUFS integrated
            (no tempo, no compression, no limiter, no music).
  --words   words.json: [{"w": word, "s": start_s, "e": end_s, "p": trailing punctuation (optional)}, ...]
            ({"words": [...]} and word/start/end keys are accepted too). If missing/empty it is generated
            from the voice with faster-whisper (language ar) - see words.py.
  --out     writes final.mp4, nocap.mp4, captions.ass, words.json (the one used), gates.json,
            contact_sheet.jpg, caption_check.jpg, gates/*.txt

Picture: slices are checked (1080x1920, 30 fps, same codec/params) and joined with the concat demuxer
(-c copy, lossless). Captions are then burnt in one final x264 encode (crf 16).
Captions: Cairo Black (fonts/CairoCapBlack.ttf, static OFL instance, wght 1000, slnt 0), white, thin black outline, no box, centred at 70%
of the height, 1-2 words per caption. Arabic is shaped by libass (HarfBuzz + FriBidi, shaping=complex).
"""
import argparse, glob, json, os, re, shutil, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.abspath(os.path.join(HERE, "..", "..", "tools"))
W, H, FPS = 1080, 1920, 30
CAP_Y = 0.70
RLM = "\u200f"

ap = argparse.ArgumentParser()
ap.add_argument("--slices", required=True)
ap.add_argument("--glob", default="*.mp4", help="slice file pattern inside --slices (searched recursively)")
ap.add_argument("--voice", required=True)
ap.add_argument("--words", default="")
ap.add_argument("--out", required=True)
ap.add_argument("--font-dir", default=os.path.join(HERE, "fonts"))
ap.add_argument("--font-name", default="CairoCapBlack")
ap.add_argument("--font-size", type=int, default=104)
ap.add_argument("--outline", type=float, default=4)
ap.add_argument("--allow-reencode", action="store_true",
                help="if slices differ in codec params, re-encode them (crf 12) instead of failing")
ap.add_argument("--whisper-model", default="small")
ap.add_argument("--script", default="", help="optional script.txt: whisper times are mapped onto its words")
a = ap.parse_args()

OUT = os.path.abspath(a.out)
G = os.path.join(OUT, "gates")
os.makedirs(G, exist_ok=True)
rep = {"ok": True, "problems": []}


def sh(cmd, check=False):
    print("+", cmd[:240], flush=True)
    r = subprocess.run(cmd, shell=True, capture_output=True, text=True)
    if check and r.returncode:
        sys.stderr.write(r.stderr[-3000:])
        raise SystemExit("command failed: " + cmd[:200])
    return r


def problem(msg):
    print("PROBLEM:", msg, flush=True)
    rep["problems"].append(msg)
    rep["ok"] = False


def natkey(p):
    return [int(t) if t.isdigit() else t.lower() for t in re.split(r"(\d+)", p)]


def probe(path):
    r = sh("ffprobe -v error -show_entries stream=codec_type,codec_name,profile,width,height,pix_fmt,r_frame_rate,"
           "time_base,nb_frames:format=duration -of json '%s'" % path, check=True)
    return json.loads(r.stdout)


def dur(path):
    return float(probe(path)["format"]["duration"])


# ------------------------------------------------------------------ 1. slices -> nocap.mp4 (lossless concat)
SL = os.path.abspath(a.slices)
segs = sorted(glob.glob(os.path.join(SL, "**", a.glob), recursive=True), key=lambda p: natkey(os.path.relpath(p, SL)))
if not segs:
    raise SystemExit("no %s slices under %s" % (a.glob, SL))
rep["slices"] = [os.path.relpath(p, SL) for p in segs]
print("slices in order:\n  " + "\n  ".join(rep["slices"]))
sig = []
for p in segs:
    v = [s for s in probe(p)["streams"] if s["codec_type"] == "video"][0]
    sig.append((v["codec_name"], v.get("profile"), v["width"], v["height"], v["pix_fmt"], v["r_frame_rate"], v["time_base"]))
    if (v["width"], v["height"]) != (W, H) or v["r_frame_rate"] != "%d/1" % FPS:
        problem("slice %s is %sx%s @ %s, need %dx%d @ %d fps" % (os.path.relpath(p, SL), v["width"], v["height"],
                                                               v["r_frame_rate"], W, H, FPS))
same = len(set(sig)) == 1
rep["concat"] = "lossless copy" if same else "mismatched params"
if not same or not rep["ok"]:
    if not a.allow_reencode:
        print(json.dumps(sig, indent=1))
        raise SystemExit("slices differ in size/fps/codec params; fix the render or set allow_reencode=true")
    norm = os.path.join(OUT, "_norm"); os.makedirs(norm, exist_ok=True)
    fixed = []
    for i, p in enumerate(segs):
        q = os.path.join(norm, "s%03d.mp4" % i)
        sh("ffmpeg -v error -y -i '%s' -an -vf scale=%d:%d:force_original_aspect_ratio=decrease,pad=%d:%d:-1:-1,fps=%d "
           "-c:v libx264 -crf 12 -pix_fmt yuv420p '%s'" % (p, W, H, W, H, FPS, q), check=True)
        fixed.append(q)
    segs = fixed
    rep["concat"] = "re-encoded (allow_reencode)"
    rep["ok"] = True; rep["problems"] = [x for x in rep["problems"] if not x.startswith("slice ")]
open(os.path.join(OUT, "concat.txt"), "w").write("".join("file '%s'\n" % p.replace("'", "'\\''") for p in segs))
NOCAP = os.path.join(OUT, "nocap.mp4")
sh("ffmpeg -v error -y -f concat -safe 0 -i '%s/concat.txt' -map 0:v:0 -c copy -movflags +faststart '%s'" % (OUT, NOCAP), check=True)
vdur = dur(NOCAP)
rep["video_duration_s"] = round(vdur, 3)

# ------------------------------------------------------------------ 2. words
WJ = os.path.join(OUT, "words.json")
if a.words and os.path.isfile(a.words) and os.path.getsize(a.words) > 2:
    raw = json.load(open(a.words, encoding="utf-8"))
    rep["words_source"] = a.words
else:
    sh("python '%s/words.py' '%s' '%s' --model %s%s" % (HERE, a.voice, WJ, a.whisper_model,
                                                     (" --script '%s'" % a.script) if a.script else ""), check=True)
    raw = json.load(open(WJ, encoding="utf-8"))
    rep["words_source"] = "faster-whisper (%s, ar) on the voice" % a.whisper_model
if isinstance(raw, dict):
    raw = raw.get("words", [])
words = []
for x in raw:
    w = (x.get("w") or x.get("word") or "").strip()
    if not w:
        continue
    words.append({"w": w, "s": float(x.get("s", x.get("start", 0))), "e": float(x.get("e", x.get("end", 0))),
                  "p": x.get("p", "")})
json.dump(words, open(WJ, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
rep["words"] = len(words)

# ------------------------------------------------------------------ 3. captions (1-2 words)
groups, cur = [], []
for w in words:
    if cur:
        prev = cur[-1]
        joined = sum(len(x["w"]) for x in cur) + len(w["w"])
        if prev["p"] or len(cur) >= 2 or w["s"] - prev["e"] > 0.12 or joined > 13 or (w["e"] - cur[0]["s"]) > 1.1:
            groups.append(cur); cur = []
    cur.append(w)
if cur:
    groups.append(cur)


def ts(t):
    t = max(0.0, t); h = int(t // 3600); m = int(t % 3600 // 60); s = t % 60
    return "%d:%02d:%05.2f" % (h, m, s)


def esc(t):
    return t.replace("\\", "\\\\").replace("{", "(").replace("}", ")")


ev, spans = [], []
for gi, g in enumerate(groups):
    s0, e0 = g[0]["s"], g[-1]["e"]
    if gi + 1 < len(groups) and groups[gi + 1][0]["s"] - e0 < 0.25:
        e0 = groups[gi + 1][0]["s"]
    e0 = min(max(e0, s0 + 0.2), vdur)
    txt = " ".join(x["w"] + (x["p"] or "") for x in g)
    # RLM anchors an RTL paragraph so trailing punctuation (؟ !) stays on the left end of Arabic text
    rtl = bool(re.search(r"[\u0600-\u06FF\u0750-\u077F\uFB50-\uFDFF\uFE70-\uFEFF]", txt))
    ev.append("Dialogue: 0,%s,%s,Cap,,0,0,0,,{\\an5\\pos(%d,%d)}%s%s" % (ts(s0), ts(e0), W // 2, int(H * CAP_Y),
                                                                       RLM if rtl else "", esc(txt)))
    spans.append((s0, e0, txt))
ass = """[Script Info]
ScriptType: v4.00+
PlayResX: %d
PlayResY: %d
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Cap,%s,%d,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,%g,0,5,40,40,0,178

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
""" % (W, H, a.font_name, a.font_size, a.outline) + "\n".join(ev) + "\n"
ASS = os.path.join(OUT, "captions.ass")
open(ASS, "w", encoding="utf-8").write(ass)
rep["captions"] = len(ev)
rep["caption_words_max"] = max((len(t.split()) for _, _, t in spans), default=0)

# ------------------------------------------------------------------ 4. voice: one gain to -14 LUFS
m = sh("ffmpeg -hide_banner -nostats -i '%s' -af ebur128 -f null -" % a.voice).stderr
I_in = float(re.findall(r"I:\s+(-?[\d.]+) LUFS", m)[-1])
gain = -14.0 - I_in
rep["voice_in_lufs"] = I_in
rep["voice_gain_db"] = round(gain, 2)
vodur = dur(a.voice)
rep["voice_duration_s"] = round(vodur, 3)
if vodur > vdur + 0.05:
    problem("voice (%.2f s) is longer than the picture (%.2f s); the end would be cut" % (vodur, vdur))
VN = os.path.join(OUT, "voice_m14.wav")
sh("ffmpeg -v error -y -i '%s' -af volume=%.3fdB,aresample=48000,apad -t %.3f -c:a pcm_f32le '%s'"
   % (a.voice, gain, vdur, VN), check=True)

# ------------------------------------------------------------------ 5. final encode (captions burnt)
FINAL = os.path.join(OUT, "final.mp4")
fd = os.path.abspath(a.font_dir)
r = sh("ffmpeg -v error -y -i '%s' -i '%s' -vf \"ass='%s':fontsdir='%s':shaping=complex\" -map 0:v -map 1:a "
       "-c:v libx264 -preset slow -crf 16 -pix_fmt yuv420p -r %d -c:a aac -b:a 192k -movflags +faststart '%s'"
       % (NOCAP, VN, ASS, fd, FPS, FINAL))
if r.returncode:
    sys.stderr.write(r.stderr[-3000:]); raise SystemExit("final encode failed")
if "fontselect" in r.stderr.lower() or "font" in r.stderr.lower():
    print(r.stderr[-1500:])

# ------------------------------------------------------------------ 6. gates on the final
pf = probe(FINAL)
vs = [s for s in pf["streams"] if s["codec_type"] == "video"][0]
rep["final"] = {"width": vs["width"], "height": vs["height"], "fps": vs["r_frame_rate"], "duration_s": round(float(pf["format"]["duration"]), 3)}
if (vs["width"], vs["height"], vs["r_frame_rate"]) != (W, H, "%d/1" % FPS):
    problem("final is not %dx%d @ %d fps" % (W, H, FPS))

lu = sh("ffmpeg -hide_banner -nostats -i '%s' -map 0:a -af ebur128=peak=true -f null -" % FINAL).stderr
mI = re.findall(r"I:\s+(-?[\d.]+) LUFS", lu); mT = re.findall(r"Peak:\s+(-?[\d.]+) dBFS", lu)
rep["lufs_I"] = float(mI[-1]) if mI else None
rep["true_peak_dbfs"] = float(mT[-1]) if mT else None
if rep["lufs_I"] is None or abs(rep["lufs_I"] + 14) > 0.5:
    problem("final loudness %s LUFS, need -14 +-0.5" % rep["lufs_I"])
if rep["true_peak_dbfs"] is not None and rep["true_peak_dbfs"] > -1.0:
    rep.setdefault("warnings", []).append("true peak %.1f dBFS after the plain gain (no limiter by rule): loud peaks may clip on playback; "
                                          "a voice recorded with less peak-to-loudness range fixes it" % rep["true_peak_dbfs"])

fz = sh("ffmpeg -hide_banner -nostats -i '%s' -map 0:v -vf freezedetect=n=0.001:d=0.2 -f null -" % FINAL).stderr
fr = re.findall(r"freeze_start: ([\d.]+)", fz)
rep["freezes"] = len(fr); rep["freeze_starts_s"] = [float(x) for x in fr]
open(os.path.join(G, "freezedetect.txt"), "w").write(fz[-4000:])
if fr:
    problem("freezedetect found %d frozen stretch(es) >= 0.2 s" % len(fr))

mc = sh("python '%s/motion_check.py' '%s' --fps %d" % (TOOLS, FINAL, FPS))
open(os.path.join(G, "motion_check.txt"), "w").write(mc.stdout[-8000:] + mc.stderr[-2000:])
v = re.findall(r"VERDICT: (\w+)\s*(\([^)]*\))?", mc.stdout)
rep["motion_check"] = (v[-1][0] + " " + v[-1][1]).strip() if v else "error (see gates/motion_check.txt)"
if not rep["motion_check"].startswith("PASS"):
    problem("motion_check " + rep["motion_check"])

cj = os.path.join(G, "camera.json")
sh("python '%s/camera_measure.py' '%s' '%s'" % (TOOLS, FINAL, cj))
cg = sh("python '%s/camera_gate.py' '%s'" % (TOOLS, cj)).stdout if os.path.isfile(cj) else "camera_measure failed"
open(os.path.join(G, "camera_gate.txt"), "w").write(cg)
cam = {}
for line in cg.splitlines():
    mm = re.match(r"(.{16})\s+(-?[\d.]+)\s+(.*?)\s+(ok|FAIL)$", line)
    if mm:
        cam[mm.group(1).strip()] = {"value": float(mm.group(2)), "target": mm.group(3).strip(), "pass": mm.group(4) == "ok"}
rep["camera_gate"] = cam
rep["camera_gate_verdict"] = "PASS" if "GATE PASS" in cg else ("FAIL" if "GATE FAIL" in cg else "error")
if rep["camera_gate_verdict"] != "PASS":
    problem("camera_gate " + rep["camera_gate_verdict"])

# ------------------------------------------------------------------ 7. contact sheet + caption check frame
n = 12
sh("ffmpeg -v error -y -i '%s' -vf \"fps=%.5f,scale=270:480,tile=4x3\" -frames:v 1 -q:v 3 '%s'"
   % (FINAL, n / max(vdur, 0.1), os.path.join(OUT, "contact_sheet.jpg")))
two = [s for s in spans if len(s[2].split()) >= 2] or spans
if two:
    t = (two[0][0] + two[0][1]) / 2
    sh("ffmpeg -v error -y -ss %.3f -i '%s' -frames:v 1 -q:v 2 '%s'" % (t, FINAL, os.path.join(OUT, "caption_check.jpg")))
    rep["caption_check"] = {"t": round(t, 3), "text": two[0][2]}

for f in (VN, os.path.join(OUT, "concat.txt")):
    if os.path.exists(f): os.remove(f)
shutil.rmtree(os.path.join(OUT, "_norm"), ignore_errors=True)
rep["verdict"] = "PASS" if rep["ok"] else "FIX"
json.dump(rep, open(os.path.join(OUT, "gates.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(json.dumps({k: v for k, v in rep.items() if k not in ("slices", "freeze_starts_s")}, ensure_ascii=False, indent=1))
print("VERDICT:", rep["verdict"])
