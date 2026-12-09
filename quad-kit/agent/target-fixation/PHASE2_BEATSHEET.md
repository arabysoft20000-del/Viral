# Phase 2 — Beat sheet + camera plan (on the APPROVED take)

Voice: voice.wav — Araby's take, 39.73 s, 116 words, approved by him
2026-12-09 as-is ("اعتمدت اللي بعته، الـ 40 ثانية"). Timings: words.json
(from his word file, 1:1). Beat clock f = round(s*30)+1, T0 = 0.
Total picture: f1-1212 (last word ends f1191 / 39.66 s + ~0.7 s moving hold).
Character: driver (driver.json). World: desert road, Poly Haven puresky day,
one sun key. Camera law (SKILL.md): always moving, median ~0.065 fw/s,
eases >= 15 f, land 8-15 f before the word served, holds 0.5-3.5 s,
hard cuts on voice beats only. Captions sit ~70% height: keep faces and the
tree out of that band in every framing below.

## S1 — f1-119: the road, then the tree (0.0-3.97 s)
B1 f2-52 (0.02-1.70) "العربية طايرة على طريق فاضي"
  WS aerial drift over an empty desert road, car small and fast, push-in to
  a tracking shot. Heat shimmer, long shadow, nothing else alive.
B2 f61-119 (1.99-3.93) "وفجأة شجرة نطت في وش السواق"
  HARD CUT on "وفجأة" (f61): the lone tree stands in the middle of the road
  ahead (hero gag prop). Fast push toward it; land before "شجرة" (f80).

## S2 — f120-370: swerve, lock-on, drift (4.0-12.3 s)
B3 f127-231 (4.19-7.67) "لف الدريكسيون بسرعة عشان يتفاداها بس عينه اتسمرت عليها"
  Interior: hands yank the wheel (IK on wheel), car rolls; on "اتسمرت"
  (f205) his face snaps into a stare at the tree (look + wide eyes), mouth
  open. Camera slides across the cabin, lands on the stare.
B4 f241-307 (7.99-10.20) "كل ما يحاول يبعد يرجع يبص لها تاني"
  MCU: eyes dart to the open road (f252), snap back to the tree (f282);
  once more, faster (gag). Tiny push-in on each return.
B5 f317-370 (10.53-12.31) "والعربية بتقرب أكتر وأكتر"
  Exterior side tracking: the car veers toward the tree, lane line sliding
  under it; tree grows in frame. Slow lateral camera, speed from the car.

## S3 — f371-744: the focus steers; the name (12.4-24.8 s)
B6 f378-513 (12.55-17.07) "هنا هو مش بس شايف الشجرة ده تركيزه المرعب ده هو اللي بيوجه الدريكسيون من غير ما يحس"
  Slow push-in inside the cabin across the whole sentence: stare locked,
  hands creeping the wheel toward the tree on "بيوجه الدريكسيون" (f458),
  blink rate drops; sweat bead at "المرعب" (f432). Land and hold.
B7 f523-587 (17.40-19.54) "دي ظاهرة اسمها تثبيت النظر على الهدف"
  HARD CUT to a calmer wide: car + tree + open gap all readable in one
  frame for the first time. Slow pull. The naming beat breathes.
B8 f593-744 (19.72-24.78) "لما تركيزك كله يتخطف للحاجة اللي خايف منها فجسمك وإيدك بيوجهوك ليها غصب عنك"
  Profile interior: a thin thread gag — a drawn line from his eye-line to
  his hand (setup on "يتخطف" f621, payoff as the hand is pulled on
  "بيوجهوك" f695). Gentle arc move.

## S4 — f745-941: the nuance (24.9-31.4 s)
B9 f760-815 (25.30-27.14) "طبعاً مش أي حد بيبص على حاجة بيخبط فيها"
  Light beat: he glances at a roadside sign, nothing happens, small shrug
  (reaction 23-45 f). Drift hold, comic timing.
B10 f824-930 (27.44-30.98) "بس في لحظات الخطر والسرعة عينك وإيدك بيبقوا حتة واحدة"
  Speed returns: wind, road roar, the tree close again; on "حتة واحدة"
  (f913) eye-line and hand move as one in a single gesture. Push-in.

## S5 — f942-1212: the lesson and the payoff (31.4-40.4 s)
B11 f942-1073 (31.38-35.72) "الخلاصة شيل عينك من على اللي بتخاف منه وبص على الطريق الفاضي اللي عايز تعدي فيه"
  On "شيل عينك" (f965) his eyes leave the tree and HOLD on the open gap;
  hands ease the wheel straight. Exterior: the car threads the gap beside
  the tree. Tracking move, land before "تعدي فيه" (f1058).
B12 f1080-1212 (35.96-40.4) "لأن ببساطة جسمك بيروح دايماً للمكان اللي عينك متعلقة بيه"
  Payoff on the last word "بيه" (f1189): pull-out (16-24% class) — the car
  sails into the open road, the tree shrinking behind it. ~0.7 s moving
  hold after the last word. No CTA.

## Notes for later phases
- Sets (Phase 3): heightfield desert + hill ring, ground_mat (2-3 Poly Haven
  textures, 2 scales), puresky HDRI day, one_shadow_check; car = code-built
  prop with inverted-hull ink, wheel takes IK hands; one hero tree.
- Slice plan for assemble.yml: one artifact per section (final-s01..s05).
