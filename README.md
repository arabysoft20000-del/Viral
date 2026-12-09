# Viral

Cartoon shorts pipeline built on Mr Quad's Cartoon Shorts Kit (Blender 5.3), adapted for our channel.

Rules
- Full kit style: hand-drawn 2D character cards inside a real-lit Poly Haven Blender world.
- Our own stories and characters only. Never the Salted Cows characters, story or art.
- 1080x1920, 30 fps, ACES 1.3 (AgX banned).
- Voice untouched at -14 LUFS, no music, light CC0 SFX only.
- Captions: Cairo Black, white, thin black outline, no box, ~70% from top, 1-2 words, never on faces or key props.
- All rendering on GitHub Actions. Nothing is published from this repo.
- Agents work on their own branch (agent/<name>), never push to main.

Layout
- quad-kit/                 the kit (skill, references, kit code, tools)
- quad-kit/tools/           gates: motion_check, camera_measure + camera_gate, shimmer, cuts
- quad-kit/ci/              CI smoke scene and render estimate
- .github/workflows/        quad-kit-smoke.yml (CPU smoke test + timing)

Assembly (final video, on Actions only)
- Never assemble on your own machine. `.github/workflows/assemble.yml` does it on GitHub Actions.
- From a fork: open the Actions tab and enable workflows once. Render your slices with your render workflow so each slice is an artifact (e.g. `final-s01`, `final-s02`, ... each holding one 1080x1920 30 fps mp4). Commit your voice (and words.json if you have one).
- Run "Assemble" (Actions > Assemble > Run workflow, or `POST /repos/<you>/Viral/actions/workflows/assemble.yml/dispatches`) with:
  - `render_run_id` = the run id of your render run, `artifact_pattern` = e.g. `final-s*`
  - `voice` = repo path of the voice wav/mp3; `words` = repo path of words.json, or empty to time the words on the runner (faster-whisper, Arabic; add `script` to keep your script's spelling)
  - `out_name` = name of the output artifact
- It joins the slices losslessly in name order, sets the voice to -14 LUFS with one gain (nothing else), burns Cairo Black captions (white, thin outline, 70% height, 1-2 words, Arabic shaped right-to-left), runs the gates (motion_check, freezedetect, camera_measure + camera_gate, LUFS, duration) and uploads `<out_name>` = final.mp4 + gates.json + contact_sheet.jpg + caption_check.jpg. `gates.json` `verdict` is PASS or FIX; look at caption_check.jpg before calling it done.
- Code: `quad-kit/agent/assemble/` (assemble.py, words.py, fonts/ = Cairo Black, OFL). Test: run "Assemble Test Render", then Assemble with that run id, `voice=quad-kit/agent/assemble/test/voice_test.mp3`, `words=quad-kit/agent/assemble/test/words_test.json`.
