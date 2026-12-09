"""Word timings for the assembler: python words.py VOICE OUT.json [--model small] [--lang ar] [--script script.txt]

faster-whisper (CPU, int8) with word timestamps. Writes [{"w", "s", "e", "p"}] where p is trailing punctuation.
With --script, Whisper's times are mapped onto the script's own words (spelling from the script), which is
what you want for captions; without it the transcription itself is used (check it reads right).
The voice is only decoded here, never changed.
"""
import argparse, difflib, json, re, subprocess
import numpy as np

ap = argparse.ArgumentParser()
ap.add_argument("voice"); ap.add_argument("out")
ap.add_argument("--model", default="small"); ap.add_argument("--lang", default="ar")
ap.add_argument("--script", default="")
a = ap.parse_args()

PUN = "؟?!.,،؛:…\"'«»()"
from faster_whisper import WhisperModel
m = WhisperModel(a.model, device="cpu", compute_type="int8")
pcm = subprocess.run(["ffmpeg", "-v", "error", "-i", a.voice, "-ac", "1", "-ar", "16000", "-f", "f32le", "-"],
                     capture_output=True, check=True).stdout
audio = np.frombuffer(pcm, np.float32).copy()
segs, _ = m.transcribe(audio, language=a.lang, word_timestamps=True, vad_filter=False)
hyp = []
for s in segs:
    for w in s.words:
        t = w.word.strip()
        core = t.strip(PUN)
        if core:
            hyp.append({"w": core, "s": round(w.start, 3), "e": round(w.end, 3), "p": t[len(t.rstrip(PUN)):]})

if a.script:
    toks = open(a.script, encoding="utf-8").read().split()
    sw = [{"w": t.strip(PUN), "p": t[len(t.rstrip(PUN)):]} for t in toks if t.strip(PUN)]
    norm = lambda x: re.sub(r"[\u064B-\u0652\u0640]", "", x).replace("أ", "ا").replace("إ", "ا").replace("آ", "ا").replace("ة", "ه").replace("ى", "ي")
    A, B = [norm(x["w"]) for x in sw], [norm(h["w"]) for h in hyp]
    times = [None] * len(A)
    for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(a=A, b=B, autojunk=False).get_opcodes():
        if tag == "equal":
            for k in range(i2 - i1): times[i1 + k] = (hyp[j1 + k]["s"], hyp[j1 + k]["e"])
        elif tag == "replace":
            s0, e0 = hyp[j1]["s"], hyp[j2 - 1]["e"]
            for k in range(i2 - i1): times[i1 + k] = (s0 + (e0 - s0) * k / (i2 - i1), s0 + (e0 - s0) * (k + 1) / (i2 - i1))
    for k in range(len(times)):
        if times[k] is None:
            prv = next((times[j][1] for j in range(k - 1, -1, -1) if times[j]), 0.0)
            nxt = next((times[j][0] for j in range(k + 1, len(times)) if times[j]), prv + 0.3)
            times[k] = (prv, max(prv + 0.05, nxt))
    words = [{"w": x["w"], "s": round(t[0], 3), "e": round(t[1], 3), "p": x["p"]} for x, t in zip(sw, times)]
else:
    words = hyp
json.dump(words, open(a.out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("words", len(words), " ".join(x["w"] for x in words))
