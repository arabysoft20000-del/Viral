# WORKLOG — «تثبيت النظر على الهدف» (target fixation), Viral fork, branch agent/morgathia

Coordinator notes for Phases 3–7 (autonomous run, Araby's order 2026-12-09: gates are the
judge; stop only if the same gate fails twice after fixes, or a hard blocker).

## Fixed facts
- Voice: voice.wav, 39.73 s, 116 words, UNTOUCHED. words.json = his timings 1:1.
- Beat clock: f = round(s*30)+1, T0=0. Film = f1–1212 (40.4 s). Duration ~40 s is BY
  ARABY'S DECISION (ignore 55–67 s rules).
- Sections: S1 f1–119, S2 f120–370, S3 f371–744, S4 f745–941, S5 f942–1212.
- Driver: driver.json (Morgathia's spec), drawn by quad-kit/agent/drawer, rig = kit toonrig
  with toonrig.HERE -> drawer output. Height 1.75 m.
- Render: 1080x1920, 30 fps, ACES 1.3, Cycles seed 0, OIDN, no adaptive, no mblur (Cycles).
- Assembly: assemble.yml with artifacts final-s01..s05, voice + words.json from this folder,
  out_name=target-fixation-final.

## World plan (Phase 3)
- Desert road along +Y, straight (road centre x=0, width 7.4 m asphalt strip y −60..200).
- Hero tree (PH island_tree_02) MID-ROAD at (0.6, 75). Roadside sign at (5.6, 61) for B9.
- Car lane x=+1.7 (tree is to his LEFT-front). B3 swerve right (x→2.3); drift back to x≈0.75
  (B5–B10); B11 look at the LEFT gap, steer to x=−1.6, pass tree (dist ≥2.2 m); B12 away.
- Car: code-built convertible roadster (red), driver left seat x=−0.42, steering wheel with
  grip empties (grab targets), foot plant empties on floor/pedals. Convertible = driver fully
  visible in exterior shots, no roof occlusion.
- Sky: kloofendal_48d_partly_cloudy_puresky (2k in CI), sun_az −50 recipe from kit road set,
  sun el 38, 8.0, #fff2dc, bounce_fill 0.4, haze, dust motes. one_shadow_check must print OK.
- Ground: near heightfield 170x280 @1 m + far disc; ground_mat layers aerial_sand +
  coast_sand_03 (g1 patches, g2 near-road darker sand). Dune hill_ring r0 180 r1 900 h 55.
- Dressing: boulders/rocks (PH), dry branches, sparse dry grass at verges, power poles x=−8.5
  every 45 m (parallax), 5 background PH trees off-road.

## Shots (13)
- S1: A f1–60 aerial WS push to tracking; B f61–119 front-side push, tree ahead.
- S2: B3 f120–239 interior slide (wheel yank f127+, stare snap f205); B4 f240–316 MCU eye
  darts (away f252, back f282, again f295+); B5 f317–370 exterior side tracking, veer.
- S3: B6 f371–522 interior slow push (sweat f432, wheel creep f440–500); B7 f523–592 calm
  wide pull (car+tree+gap); B8 f593–744 profile interior + RED THREAD gag (in f621, hand
  pulled f680–720).
- S4: B9 f745–823 exterior front 3/4, glance at sign f765, shrug f790–815; B10 f824–941
  front push-in, eye+hand one gesture f913.
- S5: B11a f942–1014 interior MCU (eyes leave tree f965, hold on gap); B11b f1015–1073
  exterior tracking, threads the gap, passes tree; B12 f1074–1212 pull-out to aerial.

## Camera-gate strategy (pooled over the whole film)
- median speed target ~0.065 fw/s: most shots are tracking/push moves (background streams).
- p90 ≥ 0.35: fast segments in B1 swoop, B2 push, B10, B11b pass, B12 pull start.
- pull-out 16–24% (194–291 f): B7 slow pull (70 f) + B12 pull-out (139 f) + gentle pulls in
  B9/B5 tails. Zoom < −5 %/s must actually register — verify per-section with camera_measure.
- Lipsync: driver.speak() over the whole VO (Arabic words -> per-word "a" shapes + loudness
  envelope from voice.wav; gain 0.8). He narrates his own story.

## Log
- (start) Phase 3: writing tf_lib.py (world + car), tf_stills.py, workflow tf.yml.
- CI access: workflow_dispatch 404s for workflows not on the fork's default branch, and we
  never push to main. Solution: tf.yml triggers on PUSH to agent/morgathia when
  run/request.json changes; the JSON carries {script, args, name, drawer, gates}. One push =
  one run. All later runs go through request.json edits.
- Phase 3 (runs 48340470192, 48343509160): set BUILT, ONE-SHADOW OK hard=['sun']
  soft=['bounce_fill']. Stills inspected: desert/road/tree/sign/car all read rich and lit;
  sign pictogram readable, hero tree mid-road with one clean shadow. Fixes made: windshield
  rake (+68 deg, top toward driver), lighter glass.
- TIMING (CPU runner): pct50/32spp still = ~103 s WITH volume haze, ~30 s WITHOUT. Volume
  haze dropped for good (build_world haze=False): the no-haze still is also more saturated /
  closer to the reference; distance haze still comes from ground_mat's _haze_mix.
  Budget: previews pct40/12spp ~7 s/f; finals pct50/24spp ~22 s/f (S3 374 f ≈ 2.3 h, fits
  the 350 min job timeout; sections run as parallel matrix legs of one run for assembly).
- Phase 4 (runs 48343593426 fail, 48344599268 fail, 48345081599 OK): driver draws, rigs and
  ACTS — face strip inspected: neutral grin / talk / look (pupils shift) / shock all read in
  the kit style; hands stay on the wheel; motion_check PASS, freeze 0. Two kit traps fixed:
  (1) mo_teeth must be keyed once or toonrig.solve() KeyErrors; (2) face painting must run
  under system python3 (PIL) — Blender's own python has no PIL (sys.executable is wrong).
  Fixes after inspection: windshield glass pane REMOVED (alpha pane + DOF = huge blurred
  slab in front of the driver; posts alone read fine); dry branches moved to |x| 12..42
  (near-road ones read as black worms behind the cockpit).
  SHIMMER at pct40/16spp: FLAT-AREA p99 27.45 vs limit 5.0 FAIL — suspected OIDN boil at low
  spp (motes are static, seed fixed). Test running: S1 at final settings pct50/24spp
  (run 48351281804) doubles as the shimmer verdict; S3 content preview at pct40/16spp
  (run 48351324873) validates the thread gag + B7/B8 framings.
- Workflow upgraded: request.json supports "matrix": "S1,..." (parallel legs, one run id)
  and "final": "true" (lanczos upscale to 1080x1920 seg.mp4, full gates on the runner,
  sample jpgs every 30th frame, frames/parts trimmed; artifact named final-s01..s05).

## SUCCESSOR COORDINATOR — Araby's binding instruction (voice call, 2026-12-09 ~19:33 Cairo)
1. LOCKED/APPROVED AS-IS: the set, the desert road, the hero tree, and the frames Araby saw
   and liked (tree frame, car-entering frame). Never rebuilt or re-rendered from scratch.
2. THE ONLY CHANGE: the car model — must read as a REAL car, not a toy (real proportions/
   materials: body, glass, tires) under the same one-sun lighting.
3. New renders scoped to the car change only (shots where the car appears), reusing the
   approved set/tree/world everywhere else.
4. Then as planned: gates, finals, assemble.yml, caption check, final report.
- Shimmer status at handover: preview p99 27.45 FAIL; S1 at FINAL settings (run 48351281804)
  p99 39.22 FAIL (motion PASS, freeze 0; camera per-section fails expected — pooled metric).
  Fix attempt (68478a4: bigger sand tiles 16/9 m, contrast down, cubic filtering, leaf glint
  kill) being tested by run 48362808635 (S1 excerpt f20-49, final settings).
- CAR REWORK (tf_lib.build_car rewritten): stepped/sloped hood + fascia + tail panel, lower
  beltline doors, wheel-arch shadow panels + painted arch lips (wheels tuck in), torus tires
  (outer R still 0.34) + open alloy barrels with 5 spokes, brake discs, chrome hubs; fresnel
  GLASS windshield (raked frame, top toward driver — the old alpha pane stays out, this is a
  real fresnel glass shader); roll bar; headrests, cluster hood, console + gear stick;
  chrome bumpers/grille slats/mirror stalks+heads/handles/beltline trim, exhaust, plates;
  chrome-ring headlights with lamp lenses. Rig anchors UNCHANGED (SEAT_LOCAL, WHEEL_C, grips,
  plants, wheel centres). Also fixed: pose_car's car["spin"] now really is steer_spin (the old
  code returned the last wheel spin, so the steering wheel never visually turned).

## Araby notes round 2 (voice call, 2026-12-09 ~19:45 Cairo) — recorded by successor
- DRIVER'S LOOK LOCKED as drawn/rigged ("هو شكله كويس مفيش مشاكل") — no restyle, ever.
- Only two open fixes, both in the cabin, spotted by Araby in the char-test frame:
  (a) steering wheel wrong in the cabin; (b) driver not actually seated on the seat.
- STORYBOARD STEP (welcomed by Araby, PRIORITY — he is waiting for it): after the two
  fixes, send a storyboard of key frames (>=1 per section S1-S5, labelled) BEFORE any
  full final render. Finals start only after the board goes to him.
- FIX (b) seating: rig math found it — hips sit 2.25 head units x u 0.2907 = 0.654 m above
  the root anchor; old SEAT_LOCAL z 0.34 (floor) put his pelvis at z 0.994, i.e. 0.40 m
  ABOVE the cushion (top 0.59): he stood in the footwell. New SEAT_LOCAL (-0.42,-0.36,-0.064)
  puts hips exactly on the cushion; head centre lands z 1.333, matching the shot data's
  aim height 1.32 (the shots were designed for a seated driver all along).
- FIX (a) wheel: centre raised z 1.03 -> 1.16 (dash top is 1.10: the wheel was half-buried
  behind the dash), y 0.52 -> 0.48 (closer), tilt -24 -> -30 deg, column re-aimed. Grips are
  children of steer_spin, so the driver's hands follow automatically.
- Car stills (run 48365230204) inspected: fresnel glass reads as real glass, clearcoat +
  chrome + arches + seats good. One defect: headlight rings were inside the fascia (only
  the top arc poked out, reading as grab handles) — moved proud of the face (y 2.245, z 0.64).
- Board: tf_board.py (poses lead-in ranges, renders only target frames; PLAN in-file).
- Board v1 (run 48366572154, all 5 legs OK) inspected frame by frame. GOOD: S3 B6 f0450
  (driver seated, wheel at chest, sweat drop), S2 B4 MCU f0255, S4 B9 f0765 (new headlights
  read), S5 B12 f1180 pull-out, S1 B1 composition. DEFECTS fixed for board v2:
  (1) S1 f0030 aerial: the rig builds the body along the CAMERA up axis, so high cameras
      slid him back over the rear bench -> root_fn now compensates per frame (hips land on
      the cushion for any camera; make_driver in tf_lib).
  (2) _head() aimed 0.46 m in front of his real head -> corrected to (-0.42,-0.36,1.33).
  (3) S2 B3 was an exterior front-left shot through the reflective glass (driver out of
      frame) -> true interior slide from the passenger side.
  (4) S3 B8 profile too wide, thread lost/black -> tighter profile (lens 38-42, aim at the
      eye-hand midpoint), thread thicker (r 0.014) + emissive red (TF.thread_mat).
  (5) S1 B2 camera was parked ahead of the car (empty road, no car) -> car-relative push.
  (6) S5 B11b shot from the right put the tree trunk over the whole frame at the pass ->
      coverage moved to the left (the gap side).
  NOTE: board v2 frames also carry shimmer fix attempt 2 (ground normal 0.9->0.3, asphalt
  bump 0.05, ground contrast down, motes dimmer) — micro-texture only, nothing the board
  approves changes if it is reverted.
- Board v2 (run 48368813915) inspected: compensation works (aerial f0030: correct height,
  correct seat — the rear-quarter angle occludes his body behind the roll bar, as a real
  seated driver reads from a drone). GOOD: B11a f0975, B4 f0255, B6 f0450, B9, B12.
  Still broken, fixed for v3: B3 interior sat at dash height (dash blurred across frame,
  face hidden) -> raised to z 1.50-1.52 over the passenger seat; B8 from the right was
  blocked by the windshield frame, driver out of frame, thread a red pole across the lens
  -> driver-side front-left, aim at the eye-hand midpoint; B2 aim too far ahead (car half
  out of frame) -> aim pulled to 4-4.6 m ahead of the car; B11b from behind-left put the
  trunk centre-frame at the pass -> front-left tracking.
- Board v3 (run 48370443915): B3 interior now works (f0205 cockpit MS: driver, wheel,
  hand on wheel, tree ahead). B2 works (car + tree ahead). B8 v3 failed differently: the
  front-left angle looks through the fresnel windshield at grazing incidence — the glass
  mirrors the sign/sky and the driver vanishes -> v4 shoots B8 from the left-rear (open
  side, no glass in the line). B11b v3: the pass read (car threads the gap) but too
  close/cropped -> v4 pulls back and widens (lens 28-30).
- Board v4 (run 48371813880): B11b fixed (car threads the gap, full frame). B8 v4 from
  the left-rear was hopeless — a rear angle can never show his eye (his own headrest
  hides his head). v5 uses B6's proven front-left geometry (sight lines pass through the
  OPEN side of the windshield frame, not the glass), aimed at the true eye-hand midpoint
  rel(-0.42, 0.05), lens 36-38.
- Board v5 (run 48372636126): B8 framing finally right (driver + wheel + hand in frame),
  but the thread rendered as a thick red pole through his face: the eye anchor floated
  0.16 m in FRONT of the face along the heading (projects above the cap from this
  angle) and radius 0.014 is a pole at 1.7 m. Fixed: eye offset 0.05 forward / 0.03 up,
  thread radius 0.008. Re-check on the S3 board leg, then the board is assembled.
- Board v6 (run 48373518942) was dispatched with UNPATCHED code (an earlier patch
  script asserted on a mis-remembered string and died before editing; its commit only
  carried WORKLOG + request). Ignore its S3 thread. REAL thread bug found by reading the
  code: _seg() treated the cylinder as if its length axis were Y — Blender cylinders run
  along Z, so rotation_difference from (0,1,0) + scale (1,L,1) produced a mis-aimed,
  mis-scaled pole (the red bar through his face in v5). Fixed in tf_board.py +
  tf_section.py: base axis (0,0,1), scale (1,1,L). Also the eye anchor's proud-of-face
  offset ran along rig-right X (0.16u) — now along the card normal Z (0.10u); radius
  0.014 -> 0.008.
- Board v7 (run 48374126795): thread FIXED — a thin red line from his eye line down to
  his steering hand (the cylinder-axis bug was the whole problem). BOARD COMPLETE:
  labelled sheets assembled locally from the best board frames (v3 S1/S2/S4, v4 S5,
  v7 S3) at ~/workspace/your_files/storyboard-tf/ (storyboard-sheet-1.png,
  storyboard-sheet-2.png + 12 individual frames). Delivered to Araby via the parent
  agent. FULL FINAL RENDER DOES NOT START until the board has gone to Araby.
- Shimmer attempt 2 (micro-texture softening, in commit 3b0128a code) is still UNTESTED
  — its S1 excerpt test is the first job after the storyboard delivery.
- FINISHER (2026-12-09 evening): Araby amended the guard rule for the shimmer gate —
  iterate attempts 2,3,4... until it PASSES; no two-failure stop on this gate, no
  waiting for him. Board delivered; finals follow the gate.
  Attempt 2 test dispatched: S1 excerpt f20-49, pct50/24spp, gates on (tf-shimmer-a2).
- FINISHER round (2026-12-09 late): three agent inputs folded in BEFORE finals.
  (1) Shimmer research: attempt 3 = kit S09 atadenoise post-pass (world.md:294);
      attempt 4 = specular kill on ground/asphalt; 5 = spp 32; 7 = motes emit 0.
      Attempts 6/8 (f-stop, haze) change the approved look — A/B + report only.
  (2) Visual QA fixes (camera-level only): B4 widened/pulled back (chin clears the
      70% caption band); B9 camera moved front-left aimed right of the car (sign
      now reads; was ~25 deg off-axis); B8 thread re-routed OUT along the gaze
      (eye-edge anchor on the hand side + forward step) instead of down his face;
      B6/B11a aim -0.03 (wheel rim vs band). B3-seated board frame was a
      diagnostic through-glass angle — the FILM B3 shot gets verified via --qa
      stills (f205/f230) before finals.
  (3) Camera audit fixes: R1 B2 focus tree->car (tree is off-axis, never in
      frame; flag for the report: B2 as keyed shows the approaching car, the
      tree reveal is NOT in B2); R2 pull-out: B7 key1 closer (zoom -14.7%/s) +
      B9 reframed as a gentle pull (was a push) -> pooled estimate ~17.5-18%;
      R3 B3 lands at f193 (12 f before the f205 stare); R4 B10 key2 890->901
      (12 f before the f913 gesture); R6 B2 mid key 86->76. Median contingencies
      NOT pre-applied (measure S3 first).
  Code: tf_shots.py (cameras + QA_FRAMES), tf_section.py (--qa stills mode,
  speak offset fixed to the section's true start, thread re-route, --tdenoise
  post-pass per shot segment so cuts never smear). SFX (Araby confirmed):
  light CC0 foley, post-assembly mux, voice untouched — after picture locks.
- Shimmer attempt 2 VERDICT (run 48379666616, S1 excerpt f20-49, pct50/24spp):
  p99 86.27 FAIL — worse than attempt 1's 37.25 on the same excerpt (the
  flatter micro-surface enlarged the gate's flat pool; the noise itself is not
  micro-normal response). Motion PASS (2 jerk checks), freeze 0.
- Shimmer attempt 3 (atadenoise) pre-tested LOCALLY on the attempt-2 frames:
  p99 82.35 — a ~5% change, NOT the kit-S09 cure here. Diagnosis (local masked
  analysis + hotmap): the hot flat pixels sit on the SAND's grain/mottle
  pattern (road band excl. car p99 169, sand 57-73, car box 149 — the car is
  not the cause); per-frame p99 swings 5.9 at the f30 camera key (slow) to
  143 in the low/fast swoop — pattern-motion ALIASING of the fine sand grain
  (5.9 m / 3.3 m second-scale tiles) as it streams, not denoiser boil.
- Shimmer attempt 4 (this commit): sand tiles ~doubled (30/17 m; far 48;
  dunes 26), layer-blend noise detail 6->3, specular killed on the three
  ground mats + asphalt spec=0.0 (research attempt 4 folded in). Tests:
  A = pct50/24spp excerpt (isolates the texture change);
  B = same code at pct75/24spp (measures the render-scale multiplier:
  analysis resize averages ~2.25x more pixels, BICUBIC).
- Shimmer attempt 4 VERDICT (run 48388457482, test A pct50): p99 92.16 FAIL (motion PASS,
  freeze 0). Test B (pct75, run 48388465194) still running at handover to finisher.
- FINISHER analysis (local, on attempt-4 + attempt-1 frames): full-S1 anatomy (attempt-1
  settings) — per-triplet p99 is 25-80 across the WHOLE section, calm segments included;
  excluding the worst 30 triplets the pooled p99 is still 29.41. So there is a scene-wide
  boil FLOOR of ~25-35, not just a swoop problem. Frame-diff of the excerpt shows hundreds
  of bright mote specks sweeping the flat pool; temp-avg2 halves the mean (independent
  per-frame events), spatial blur does almost nothing (they are already soft blobs).
  Prime suspect: the 700 emissive dust motes parallaxing across flat sand/sky.
- Shimmer attempt 5 (this commit): motes emit 0.15 -> 0.0 (ladder item 7 pulled forward
  on this evidence). Excerpt test tf-shimmer-a5 dispatched (pct50/24spp, f20-49).
- Shimmer attempt 4 VERDICTS: test A (pct50/24spp) run 48388457482 p99 92.16;
  test B (pct75/24spp) run 48388465194 p99 90.20. NO movement — the error is
  invariant to texture scale, blend detail, specular, render pct and temporal
  filtering. Decomposition (local, attempt-2/4 frames): per-frame flat p99
  tracks the EaseCam speed curve exactly (7.8 at the near-still f30 key,
  ~170 mid-swoop) => the gate here measures moving soft-shading curvature
  (v^2 * f'') — dune/tuft/car shadow edges streaming under the aerial — on
  top of a ~8 static floor at 24spp. Discrimination round next (3 parallel
  excerpt tests): --camlock 35 (true static floor), --fstop 1.8 and --fstop 8
  (DOF: is defocus the smoother or the noise source?). tf_section gained
  --fstop / --camlock diagnostic flags.
- AMENDMENT (Araby, 2026-12-09 ~22:35 Cairo, BINDING — his word beats the brief): the
  shimmer battle CLOSES after the current round. Finish the round in flight (attempt 5
  excerpt), apply the single best evidence-supported fix that does NOT touch the
  approved look, take ONE final measurement at final settings (the final render's own
  gate suite), then STOP iterating on shimmer and proceed: B3 --qa -> finals -> assembly
  -> caption check -> SFX mux -> final report — even if the closing p99 is still > 5.0.
  Araby's judgment (backed by the analysis that much of the measured value is moving
  soft-shading under a fast camera, which reads as natural motion on a phone): viewing
  visibility is the real test. ONE exception: if the excerpt frames show PLAINLY VISIBLE
  boiling/flicker to the eye, flag it in the report with the frames — never silently
  ship visible boiling. The final report states the full shimmer history honestly.
- Shimmer attempt 5 VERDICT (run 48392292414): p99 92.16 — motes were NOT the term.
  Diagnostics (parallel round): f/1.8 (48396338404) p99 92.16; f/8 (48396344717)
  p99 92.16; CAMLOCK (48396331006, camera locked at the f35 pose): p99 5.88 — the true
  static renderer floor at 24spp is 5.88; everything above it in moving shots is
  camera-motion-coupled soft-shading (shadow edges streaming, v^2*f''), i.e. real
  moving shading, not renderer boil. CONCLUSION per Araby's closing amendment: the
  single look-neutral fix applied to the finals is the kit S09 atadenoise post-pass
  (--tdenoise, already coded); motes-off stays (harmless, look-neutral). The finals'
  own per-section gate suite is the closing measurement.
- B1 AERIAL DRIVER (Araby, 2026-12-09): he reviewed f0035 zoomed — the driver reads
  as a flat sheet of paper from the steep drone (the 2D card seen at a steep angle).
  GO given: tilt/billboard the driver CARD toward the camera in B1 (S1 f1-60) only —
  design, seat position and drone camera unchanged. Implemented in tf_section.py
  (--cardtilt DEG; pitches body/head/face/hat cards + shadow twins about each card's
  own centre on the rig's lateral axis; limbs/hands untouched). B1 drone geometry:
  view elevation ~49 deg -> tilt 40 deg. QA: S1 --qa stills now include f35.
- Diagnostics verdicts (all S1 excerpt f20-49, pct50/24spp): camlock (static
  camera at f35 pose, car still drives through) p99 5.88 — rows 3-4 only (the
  car's shadow sweep on the road). f/1.8 and f/8: 92.16, IDENTICAL metric to
  attempt 4 (frames differ slightly; DOF is not the term). Parallel agent's
  attempt 5 (motes emit 0, run 48392292414): 92.16 — motes are not the term.
  Pixel traces: bright-sand pixels hold ~stable then spike/drop +-100-200 in
  the fastest frames — sub-analysis-pixel shadow features aliasing through
  the downscale, plus OIDN reconstruction crawl is now the prime suspect
  (invariant to texture/specular/DOF/pct/atadenoise; the kit runs OIDN at
  160 spp where its input is nearly clean). Next tests: --nodenoise (raw
  24spp) and --nodenoise + --tdenoise. tf_section gained --nodenoise.
  NOTE: excerpt p99 ~= 2.35x the full-section p99 (39.22 full vs ~92 excerpt
  at their respective codes) — the excerpt is the worst 30 frames of B1.
- B1 tilt reference (confirmed via parent, 2026-12-09): Araby's reference video is
  Mr Quad's own breakdown of this exact free skill (rick-style-short) — it shows the
  kit's own files (SKILL.md, shimmer.py, gate.py, motion_check.py) and a wall of
  shorts made with it. In ALL of the tool's own output the character card is
  presented face-to-camera at near-eye-level; the card is never filmed steeply from
  above. The B1 card tilt therefore follows the tool's own presentation convention.
- Diagnostics round 2 verdicts (S1 excerpt): raw/no-denoise 80.39 (OIDN is not
  the amplifier); raw+atadenoise 74.51; tufts hidden 88.24; tuft shadows off
  90.20. Every content suspect eliminated except the ground material family
  as a whole -> --flatworld diagnostic added (ground/road/hills -> one flat
  colour, geometry kept).
- CRITICAL B3 FINDING (parallel agent's QA + dense runs 48401079645 /
  48402933737, verified on the frames): the driver VANISHES for a window of
  frames around the f205 stare snap (absent f203-f207 at least; present
  f195, f210, f215) in the FILM B3 shot — not a sparse-solve artifact (dense
  solve identical). The empty frames poison S2's shimmer too (dense excerpt
  measured 460). Finals must not ship until the vanish is fixed + verified;
  suspect zone: rig root_fn billboard/seat compensation or the f205 face
  snap in make_driver. B4 reframe verified on QA f255: chin ~68% (clears the
  70% caption band, tight), face flush-left by design.
- MR QUAD RULES CONFIRMED BINDING (Araby, 2026-12-09): work by all of Mr Quad's
  rules from his video study — locking absolute (approved elements never rebuild,
  only the changed thing re-renders), every shot passes Rick's camera numbers,
  clean cuts on the voice only (no transitions), SFX light foley only, and the
  assembled film is judged against his failure list (barely-moving characters,
  flat textureless color, one flat light / no real shadows, doll-sliding).
- VANISH ROOT CAUSE FOUND (finisher, 2026-12-09): two linked symptoms, one cause.
  (1) B3 (S2): the driver slides out of frame f198-212 (measured: cap centroid
  x 0.71 -> 0.95 -> gone -> back by f215), exactly across the f205 stare snap.
  Dense test (run 48402933737) proved it is NOT a QA sparse-solve artifact.
  (2) B1 (S1): Araby's added check — "the driver disappears when the camera goes
  up drone": in the f/1.8 diagnostic excerpt (current cameras) the driver IS
  present and readable f31-43, but the CAR itself drifts out of frame f44+ (gone
  by f49) — the back half of B1 was never eyeballed before. CAUSE: cameras()
  baked car-riding keys (rel()/H) at their key frames, so the camera followed a
  smootherstep lerp of car positions while the car followed its mono_cubic path
  (whose tangent blows up at the f60/61 teleport key: car y at f45 is -18.6, not
  the linear -13.6); the paths diverged mid-segment in every riding shot.
  FIX (tf_shots._RideCam): callable keys are now evaluated AT the query frame —
  the camera tracks the car's true path exactly; key-frame values unchanged, so
  approved key compositions and all locked elements are untouched. One change
  for one note (Mr Quad's rule). Verification renders dispatched.
- B1 tilt QA caveat: the earlier +/-40 QA stills (runs 48401057762 / 48402188188)
  are inconclusive — f35 sat inside the same tracking divergence and sparse QA
  solve; the tilt is re-verified on dense frames with the tracking fix.
- RIDE FIX VERIFIED (runs 48411163559 / 48411227850): S2 f205 — the driver is
  present, centred, wide-eyed stare at the tree, hand at the wheel; f210 talking.
  The B3 vanish is FIXED. S1: the car now stays framed through f48 (was: exits
  f44+). BUT with --cardtilt the driver is STILL absent in dense renders — the
  tilt block itself was broken: it read matrix_world without a depsgraph update
  (stale/creation transforms), rotating the cards around their creation spots
  and teleporting him out of the car. Fixed: view_layer.update() before the
  tilt math (same pattern as the thread block). Re-verifying.
- TILT VERIFIED (run 48420877612, +40 with the depsgraph fix): at f35 and f41 the
  driver presents to the drone — cap, face (eyes readable) and teal torso all
  visible; he reads as a seated person, not paper. The -40 run (48417611664)
  pitched the cards forward-down (cap-top only, torso hidden) — wrong direction.
  Finals will use --cardtilt 40 (S1 f1-60 only; guard in tf_section).
- FRESH CAMERA AUDIT (static, tf_shots @ 75c430d): file clean (no half-applied
  edits); pull-out PASS predicted 21.1-23.0% (subject-scale proxy) — no pull-out
  edit; NO required camera edits; cuts on beats PASS; B3 f193 landing verified.
  One flag: smear/whip zone at the f61 cut from the S1 car y-knot (60,-8)/(61,8)
  speed spike — dense stills f49-70 ordered before finals to eyeball it. Known
  deliberate deviation left alone: B2 first-segment eases + f76 stop (R6 design).
- WHIP ZONE EYEBALLED (run 48423468562, stills f49-70): clean — no smear (the kit
  renders without motion blur); f53-60 is a fast drone orbit that lands on the
  f61 cut, car framed throughout (ride fix), driver present and readable at
  f57/f60 (face to camera via the tilt). B2 f61-70 push reads steady. Per the
  audit's instruction: proceed to finals UNTOUCHED — the S1 y-knot is NOT
  softened (it would retime the approved car move). B1 driver-presence check
  (Araby's added check) now spans the whole drone move: f28-48 (tilt3 run),
  f49-60 (whip run) — present and readable throughout.
- FINALS DISPATCHED: matrix S1-S5, final:true, pct50/24spp, --tdenoise 1
  (the shimmer closing fix), --cardtilt 40 (inert outside S1 f1-60).
- FINALS DONE (run 48425200244, all 5 legs success). Per-section shimmer closing
  measurements (atadenoise applied): S1 54.90, S2 17.65, S3 5.88, S4 25.49,
  S5 54.90 — all above the 5.0 limit; gate closed by Araby's decision (see the
  closing amendment; the metric tracks camera speed, static floor is 5.88).
  Assembly run 48461375145: final.mp4 1080x1920 30fps 40.4s, voice -14.4 LUFS I,
  true peak +1.8 dBFS (assembler's warning — the approved voice's peaks clip
  after the plain gain; no limiter by rule), 64 captions max 2 words, freezes 0.
  Pooled camera gate: median 0.039 (band 0.04-0.08), p90 0.13 (>= 0.35),
  pull-out 28.9% (band 16-24%), push-in 38.9% ok, smeared 0.6% ok — GATE FAIL
  (the pixel measure vs the audit's subject-scale proxy PASS: the ride fix holds
  the subject steady, which lowers pixel flow; reported, not chased — the camera
  design is approved and locked). motion_check FIX 5+2 — every flagged frame is
  a designed hard cut (f61, f744, f1074 boundaries); S2/S4 pass clean.
- CAPTION FIX (§5): caption_check.jpg itself is clean, but the contact sheet +
  full-res frames show the 70% caption line grazing the bottom edge of his chin
  in B3's close framing (e.g. «عينه اتسمرت» t=6.83). Per §5: B3 aim lowered
  0.08 m (H3) so the chin clears the band; S2 re-renders alone; assembly is then
  run with the kit's own assemble.py on the five seg.mp4 files (the assemble.yml
  wrapper takes slices from ONE run only, so a section-only re-render cannot go
  through it — the kit script itself is the same tool the workflow runs).
- ASSEMBLY 1 REJECTED BY ARABY (2026-12-10): he watched the assembled film
  (run 48461375145) and rejected it wholesale — "النسخه كلها بايظه" (the whole
  version is ruined). STOP on this version: no re-assembly, no SFX mux, nothing
  toward shipping it. The S2 re-render (run 48462248794, B3 chin fix) may finish
  but is NOT to be assembled. A fix list built from Araby's specific notes is
  being collected by the parent agent; work resumes only on that list.

## REBUILD — ACTING FIRST (2026-12-10, coordinator: Morgathia as DIRECTOR)
- Araby's diagnosis of assembly 1: «مفيش تمثيل» — no acting. His rules, now the
  house law: «الشورتس كلو مفروض تمثيل» and «كل كلمه ليها صاحب» (every word has an
  owner performing it). He approved Morgathia's NEW directing scenario
  (DIRECTOR_SCENARIO.md in this folder: 22 shots, 5 movements, the driver's FACE
  is the hero) and then gave FULL directorial authority: "انا موافق للنهايه عيزك
  تكوني المخرج و صاحب القرار" — no mid-build approval checkpoints; the director
  judges the acting previews herself, fixes weak beats on her own authority, and
  delivers ONE final report. Staffing: unlimited helpers authorized ("100 agent")
  on one condition — the work comes out good; single-writer rule stands (this
  coordinator alone writes/pushes/dispatches; helpers read-only).
- FIRST DELIVERABLE (his ask: «محتاج اشوفك اتعلمتي الدرس» — proof, not promises):
  the shock->fixation PROOF CLIP (scenario shots 4+7, f86-231) at preview
  settings, ahead of everything else.
- What changed vs the rejected build (performance layer only — world, car,
  driver design, seat/wheel/ride fixes and the voice stay locked):
  * tf_shots.py REWRITTEN: sections follow the scenario's movements
    (S1 f1-192, S2 f193-418, S3 f419-665, S4 f666-941, S5 f942-1212); 22 shot
    segments with cuts on phrase starts; ONE global car track (the approved key
    positions/timings merged) so boundaries can't break continuity; a full
    ACTING score per shot (face/brows/gaze/body/hands); STEER_ADD keys (shot-6
    yank, shot-11 creep, shot-16 micros landing on the SAME frames as the look
    micros); TILT now data-driven (shot 12's aerial only, 40 deg); the thread
    gag moved to shot 12 as the eye->tree sight line.
  * THE BLINK DEVICE (tf_section.py): solve()'s automatic blinks are perfectly
    undone across f197..f941 by restoring drv.val("eo"/"arc") post-solve (ten
    natural blinks die there: f258, 316, 363, 447, 509, 571, 617, 690, 767,
    855); the FIRST blink is forced on «الخلاصة» at centre f946 with the rig's
    own blink profile (a natural blink at f945 reinforces it).
  * SHOT 7 REFLECTION: a true reflection isn't possible on a painted card, so
    the drawer paints it: new face param "refl" (draw.py eye(), wide branch) —
    a tiny tree (green canopy + trunk) standing in the pupil. Injected per-frame
    via tf_lib.paint_faces' new extra hook (f193-240 only), so the face cache
    key carries it. NOT silently dropped — judged on the proof clip.
  * Shot 1's relaxed door hand: build_car gained a doorL rest empty; in S1 the
    left grab target glides door->wheel f116-134 (hand slaps back for the yank).
  * Local uncommitted tf_lib.py experiment (ground blend weights) REVERTED —
    HEAD is the code that rendered the approved finals; the rebuild changes the
    performance layer, not the locked world.
- Proof dispatch: matrix S1,S2, --clip proof, pct40/12spp, gates on (each leg
  encodes its own preview.mp4).
