# Live Agent Performance & QA Monitor Log (`zelva-pistol-pete-regen`)

Continuous audit of every agent's execution, bottlenecks, mistakes caught, and permanent fixes to bake into our 7 reusable skills.

| # | Agent | Issue / Bottleneck Caught | Root Cause | Fix Applied / Permanent Skill Rule |
|---|---|---|---|---|
| 1 | **Agent 3 & 5 (Characters + Camera/VFX)** | Ghost 3D bullets & muzzle flashes would accumulate across frames | `spawn_bullet_and_flash` created per-frame meshes inside the render loop without cleanup | Returned created mesh list and unlinked/removed them immediately after each `render(write_still=True)` |
| 2 | **Agent 3 (Characters)** | Rigid 2D cutouts felt stiff and couldn't support 360° camera orbits | Flat 2D planes disappear from side angles and only pivot in Z | Switched to full 3D human-proportioned toon-shaded rigged armatures with flat 2-tone cel shading + inverted-hull black ink outlines |
| 3 | **Agent 5 (Cloud Blender)** | 6 workers took ~67 min on full-length render | High per-worker frame count (516 frames/worker) + heavy procedural fog shader | Scaled to **12 parallel Cloud Blender workers**, `taa_render_samples=6`, `scale=0.5` (~3x faster) |
| 4 | **Agent 6 (Sound)** | Final audio duration drifted to `126.49s` vs reference `105s` (`1:45`) | Default TTS speaking rate (`+5%`) + generous `0.15–0.25s` inter-shot padding | Add an auto-calibrating **Target-Duration Rate Tuner** in `zelva-sound` to lock runtime to `±3s` of target |
| 5 | **Infra (Cloud Actions)** | Private repo blocked GitHub Actions due to private-minute limit | Free unlimited Actions minutes apply to public repos | Use public render repo (or user-configured Actions quota) for Cloud Blender runs |
| 6 | **Agent 7 (Editor / POV)** | **Post-Render 22-Shot Visual Audit Completed** | Inspected all 22 mid-shot tiles on `contact_sheet.jpg` | **Catches logged below** — 4 camera framing bugs (`S01, S03, S07, S19`) + major visual-quality finding: primitive cube/cylinder 3D humans look blocky/toy-like and washed-out compared to Zelva's hand-inked aesthetic. |

---

## Post-Render 22-Shot Viewer-POV QA Audit (`run #51789985444`)
- **What Worked (Keep in 7-Agent System):**
  - 100% crash-free 12-worker Cloud Blender pipeline (`33 min` total for 3,795 frames).
  - Strong directorial shot variety matching `@ZelvaStudio`: `S02` crying boy, `S05` blurred OTS listener, `S10` 4-pane cabin window, `S14` steep top-down bird's-eye funeral with motionless mourners, `S15` twin brothers standoff, `S17` OTS saloon doors, `S20` handshake + cheering townsfolk, `S21` stadium crowd, `S22` Pistol Pete mascot wink.
  - Crisp lower-third golden-yellow captions + 4-layer multi-voice audio & gunfight SFX.
- **Mistakes Caught (MUST Fix Before Locking Permanent 7-Agent Skills):**
  1. **Agent 3 (Blocky Primitive Humans):** Procedural cube/cylinder characters look like blocky toys rather than Zelva's expressive hand-inked humans. **Fix:** Never build hero humans from primitive boxes — use either (a) sculpted CC0 `.glb` stylized rigs + Grease Pencil Line Art + high-contrast lighting, (b) clean empty-BG 2D cutout rigs, or (c) AI 2D keyframes animated with Gemini Omni/Veo video generation.
  2. **Agent 3/4 (Low Contrast / Thin Outlines):** High sky ambient washed out shadows and `0.014` outlines vanished at `0.5` scale. **Fix:** Darken world ambient (`< 0.25`), stronger directional warm/cool split lights, thicker comic ink lines.
  3. **Agent 5 (4 Framing Bugs):** `S01` (rider passed camera), `S03` (camera aimed at dirt between hands), `S07` (Frank cropped off left edge), `S19` (Frank cropped off left edge during saloon shootout). **Fix:** Mandatory **1-frame-per-shot Keyframe Visual Gate** in Cloud Blender (takes ~2 min) BEFORE launching full 3,795-frame renders!
