# Phase 2 — Beat sheet + camera plan (DRAFT — frame numbers land with the voice)

Status: script APPROVED by Araby 2026-12-09. This plan is per VO sentence;
exact frames come from words.json of the approved take
(f = round((s - T0) * 30) + 1) and replace the estimates before any build.
Camera law for every beat (SKILL.md): always moving, median ~0.065 fw/s,
eases >= 15 f, land 8-15 f before the word it serves, hold 0.5-3.5 s,
hard cuts on voice beats only. Character: driver (driver.json) in his car;
world: desert road, Poly Haven puresky day, one sun key.

## Sections and beats

S1 — The empty road (beats 1-2)
1. "هو كان سايق عربيته على طريق صحراوي فاضي، الشمس ضاربة، ومفيش مخلوق غيره في الدنيا."
   WS aerial drift over an endless desert road; the car small in frame,
   push-in to tracking MS. Nothing else alive: heat shimmer, one cloud shadow.
2. "وفجأة، من العدم، طلعت له شجرة."
   HARD CUT on "فجأة": the lone tree stands mid-road ahead (gag prop,
   absurdly alone). Fast push toward it, land before "شجرة".

S2 — The lock-on (beats 3-5)
3. "شجرة واحدة وحيدة، واقفة في نص الطريق كأنها مستنياه هو بالذات."
   INSERT of the tree (slight sway), cut to MCU driver: brow up, puzzled
   half-smile. Slow drift.
4. "لف الدركسيون بسرعة عشان يتفاداها، بس عينه اتسمرت عليها."
   Interior 2-shot feel: hands yank the wheel (IK on the wheel), car body
   rolls; face snaps to stare (look toward tree), mouth open. Camera slides
   across the cabin.
5. "وكل ما يحاول يبص بعيد، عينه ترجع لها تاني لوحدها."
   MCU: eyes dart to the open road (look away), snap back to the tree —
   twice, faster the second time (gag). Tiny push-in each return.

S3 — The drift (beats 6-7)
6. "والعربية، من غير ما ياخد باله، بدأت تزحف ناحية الشجرة حتة حتة."
   Exterior side tracking: the car visibly veers, lane line sliding, toward
   the tree while the driver still stares. Slow lateral camera.
7. "الشجرة بتكبر في عينه بسرعة، وقلبه بيدق، وبينه وبينها ثلاث ثواني بس."
   Driver POV: swoop push-in (<= 0.6 fw/s), the tree grows huge; cut to MCU:
   sweat bead, fast blink, hands white on the wheel. Countdown energy.

S4 — The explanation (beats 8-9)
8. "شايف، مخك لما بيخاف من حاجة عينك مثبتة عليها، بيبعت إيدك وراها كأنها مربوطة بخيط."
   The "you see" turn: profile interior, a literal thin thread visual from
   his eye-line to his hand on the wheel (simple drawn gag, setup >= 1 s).
   Camera arcs gently.
9. "ودي ظاهرة حقيقية اسمها تثبيت النظر على الهدف، ومدارس السواقة بره بيحذروا منها أي حد لسه بيتعلم، وبيفهموه يبص للمخرج مش للخطر."
   Calmer wide two-plane shot: car + tree + the open gap beside it all in
   frame; the gap reads clearly for the first time. Slow pull.

S5 — The fix and the payoff (beats 10-12)
10. "الحل عمره ما كان إنك تبص للشجرة أكتر."
    MCU: small head shake, jaw set. Drift hold.
11. "الحل إنك تشيل عينك منها، وتبص على الفراغ اللي جنبها، على الطريق اللي انت عايز تعدي منه."
    Eyes shift to the gap (look away from tree and HOLD), hands ease the
    wheel; exterior: the car straightens and threads the gap. Tracking move.
12. "لأنه ببساطة: جسمك دايماً بيروح للمكان اللي عينك متعلقة بيه."
    Payoff on the last word: pull-out (16-24% class) — car sails into the
    open road, tree shrinking behind, ~0.6-0.9 s moving hold, no CTA.

## Open build notes for later phases
- Car: code-built prop with inverted-hull ink (kit rule) or Poly Haven CC0
  car if one fits the look; steering wheel must take IK hands.
- The tree: one hero tree prop, oversized read at distance.
- Sets (Phase 3): heightfield desert + hill ring, ground_mat with 2-3 Poly
  Haven textures, puresky HDRI day, one_shadow_check before characters.
