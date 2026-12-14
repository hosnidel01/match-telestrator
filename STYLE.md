# Match Telestrator (تحليل المباريات) — Style Prompt

Based on Sports Telestrator (`telestrator`) from Lemo-Opuscar, separated into a dedicated football tactical analysis style.

> Play the real match clip at full speed, rewind, freeze, and draw directly onto the pitch — rings strictly under players' cleats, arrows strictly following the ball's forward travel, perspective-locked danger zones, vision cones, and meter distances — then switch to a dual-angle split, count frames on an isolation clock, and flatten the pitch into a top-down tactical board. Supports both **16:9 (`1920×1080`)** and **9:16 (`1080×1920`)** natively. Default audio is **no-music** (external English TTS + match crowd/commentary + procedural telestrator foley).

## 1. Essence, and what it is not
1. **Watch it, then take it apart.** Action always plays before it is explained.
2. **One freeze, one finding.** Each freeze makes one clear tactical point with one finding card and at most two overlay groups.
3. **Rings under feet, arrows with the ball.** Every player ring anchors to the player's **cleats on the grass** (never torso/waist). Every pass/shot arrow starts at the ball/passer and points strictly **forward in the direction of travel**.
4. **Pitch-accurate geometry.** When pitch markings are visible, fit a 4-point homography (`homography.py` → `pitch.json`) so zones, offside lines, and distances (`m`) respect camera perspective.
5. **Clean pundit audio.** Default mix has **no music**: clear voice-over ducks match audio and foley smoothly; live play keeps natural crowd & commentary energy; freezes drop to a low-passed crowd bed + procedural shutter/marker foley.

## 2. Dual-Format Layout (`1920×1080` & `1080×1920`)
- **Landscape (`1920×1080`)**:
  - Full-bleed footage; Corner Bug top-right (`PL | PITCH LINE + mode`); Score Bar bottom-right (`HOME n – n AWAY · min`); Source Clock top-left (`❚❚ 04.00s F121`); Subtitle bar bottom-center-left (`cx=700`, clear of score bar); Dual-angle split side-by-side (`960×1080` each).
- **Vertical (`1080×1920`)**:
  - Top Header (`y: 44..186`): `PL | PITCH LINE` left, Score Bar right, Source Clock / Match Bar below.
  - Video Stage (`y: 210..1190`, `1080×980`): Crops out top broadcaster bugs (`srcY0=105`) and pans horizontally (`panX`) around the play using a single unified `makeStageT(panX, punch)` transform so all overlays stay pixel-locked.
  - Dual-Angle Split (`y: 210..1190`): Stacked vertically (`484 px` Wide Angle top, `12 px` yellow divider, `484 px` Close-Up bottom).
  - Lower Zone (`y: 1220..1860`): Freeze Finding Card + Isolation Clock (`y: 1230`) and 2-line auto-wrapped English subtitle bar (`y: 1480`, `maxW=940`).
  - Board Pages (`map`, `notes`): Top-half flattened pitch (`y: 210..990`) + bottom-half strike rows (`y: 995..1420`); stacked 3-row data summary in `notes`.

## 3. Colour Identity
| Role | Colour |
|---|---|
| Followed team / player, ball, primary arrows | `#FFD400` fluorescent yellow |
| Opponents (rings, defensive line, block arrows) | `#3FD8FF` cyan |
| Uncovered space / danger zone | `#FF3B30` red (`0.36` fill + dashed edge) |
| Pitch lines, neutral stamps | `#F4F1E8` chalk |
| Show board | `#0C1411` dark pitch green-black |
| Cards & bugs | `rgba(8,12,14,0.92)` (`#080C0E` opaque over broadcaster logos) |

## 4. Type
- Titles / Finding Cards: `Sans` 900/700; Numbers / Condensed Subtitles / Mode Tags: `Cond` 800 Italic / 600; Frame Clocks: `Mono` 500.

## 5. Tactical Primitives (`template/telestrator_lib.js`)
- `ring(x, y, r, col, k, t, { beam })` — perspective ground ellipse (`ry = 0.36 * r`) + rotating dashed outer ring + optional vertical spotlight beam.
- `marker(pts, k, col, w, { dash, arrow })` — hand-wobbled glowing chalk/marker line with forward arrowhead.
- `patch(pts, k, col)` — dashed red uncovered-space polygon.
- `visionCone(x, y, angRad, spreadRad, len, col, k)` — translucent gradient field-of-view cone from player's head/body.
- `distLine(p1, p2, metersText, col, k)` — tactical gap measurement line with centered meter pill (`14.6 m`).
- `passTri(pts, col, k)` — shaded passing triangle / channel link.
- `playerTag(x, y, num, name, col, k)` — compact pill anchored above/beside a ringed player.
- `trackAt(track, f)` — returns `[x, y]` only inside `[f0, f1]` (`null` outside, preventing lingering rings).
- `ballTrail(X, pts, col, w)` — short fading comet trail for moving `*go` clips.
- `pitchDistMeters(H, p1, p2)` & `offsideLine(X, H, xMeters, y0, y1, col, k, T)` — real-world meter measurement and perspective defensive/offside lines via `H`.
- `drawTopLeftMask(X, title, clock, isLive, o)` — tall (`h=156`) opaque broadcast scorebug mask.

## 6. Audio, Match Audit & Scaffolding Workflow
- **Scaffold**: `python tools/init_film.py <dest> --title "..." --home HOM --away AWY --goals N` creates a ready-to-render project (`index.html`, `timeline.json`, `match_audit.json`, `telestrator_lib.js`, `tools/`).
- **Pre-flight Match Audit (Mandatory)**: Verify **every** goal in `match_audit.json` (`scorer_verified: true`, exact minute, score progression, and clip folder) using `python tools/audit_match.py <project>` before writing VO scripts.
- **Motion Tracking**: Use `python tools/track_points.py <project> --ncc` to generate `assets/tracks.json` from keyframe anchors (`tools/tracks_in.json`).
- **VO & Auto-fit**: External TTS WAVs go in `audio/vo/vo_01.wav`, etc. Run `python tools/check_vo.py <project> --autofix` to measure `dur.json`, auto-extend segment boundaries if any VO overruns, and write `audio/cues.json`.
- **Audio Mix**: Run `python tools/mix.py <project>` (loads all `orig_<clip>.wav` stems, no-music default).

## 7. Engine & Pitfalls
- Always verify keyframe coordinates on full-resolution frames using `tools/pick_coords.py` or `?dbg=1` — never guess from scaled contact sheets.
- Use `tools/scan_clip.py` (`-skip_frame nokey`) for fast scanning of long AV1/4K match highlights.
- Always route overlays through `makeStageT()` in vertical mode and the `punch` transform in landscape mode so graphics never slide off players during freeze zoom.
