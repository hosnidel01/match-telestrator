---
name: match-telestrator
description: Build, modify, audit, and render football match tactical-analysis videos using this repository. Use when working on Match Telestrator projects, tactical overlays, match timelines, tracking, voice-over synchronization, or audio mixing.
---

# Match Telestrator Skill

Use this repository as the source of truth. Read `STYLE.md` before changing visual behavior and `CHANGES.md` for the project evolution. Preserve the existing architecture and avoid replacing working project files with unrelated implementations.

## Before you start

Check these first. If something is missing, say so and ask; do not guess.

- **Repository:** `STYLE.md`, `tools/`, and `template/telestrator_lib.js` are present. If not, stop the build/render work and ask for the project folder. Planning and script drafting can still continue.
- **Environment:** Python and the dependencies the repository declares are available. Check its requirements files and script imports before the first run.
- **Inputs:** match footage, teams, final score, goals (or a source for them), target format (16:9, 9:16, or both), and voice-over language.

## Core visual rules

- Support both landscape 16:9 (`1920×1080`) and portrait 9:16 (`1080×1920`).
- Show the real match action before explaining it. Each freeze should communicate one clear tactical finding.
- Anchor player rings to the cleats/feet contact point on the grass, never the torso or waist.
- Start pass/shot arrows at the ball or passer and point forward in the actual direction of travel.
- When pitch markings are visible, use the four-point homography workflow so pitch lines, zones, offside lines, and meter distances follow camera perspective.
- Keep the default audio mix music-free. Preserve match crowd/commentary, clear voice-over ducking, and procedural telestrator foley.
- In portrait mode, route all overlays through the shared stage transform so overlays remain aligned with the footage.

### Suggested defaults

`STYLE.md` and the user's instructions override these.

- Freeze length: about 3–6 seconds, and long enough for its voice-over line.
- Density: at most 3 tactical overlays visible at once.
- Portrait safe area: keep key players, labels, and subtitles clear of roughly the top 10% and bottom 20%.

## Required workflow

1. **Inspect** the project files and read `STYLE.md`.
2. **Scaffold** (new match only): `python tools/init_film.py <dest> --title "..." --home HOM --away AWY --goals N`
3. **Audit** before writing any script: run `python tools/audit_match.py <project>` and verify every goal and score progression in `match_audit.json`. Do not invent scorers, minutes, or match events. For each goal, tell the user the source used; flag anything without one as unverified.
4. **Storyboard:** list each freeze with its timestamp, the single tactical finding, the overlays, and the draft voice-over line. Get the user's approval before building.
5. **Track:** inspect anchors and run `python tools/track_points.py <project> --ncc` as appropriate.
6. **Verify coordinates** on full-resolution frames using `tools/pick_coords.py` or the project's debug view; do not estimate final coordinates from scaled contact sheets.
7. **Voice-over:** place external TTS WAV files in `audio/vo/vo_01.wav`, etc., then run `python tools/check_vo.py <project> --autofix`. Review what it changed.
8. **Mix:** run `python tools/mix.py <project>` for the default no-music mix.
9. **Preview:** check one still from every freeze, in each target format, before a full render.
10. **Render:** use the repository's own render command (find it in the README or `tools/`). If there is none, say so rather than inventing one.
11. **Verify:** re-run the relevant audit/check scripts, open the output, and confirm duration, resolution, audio, and overlay alignment.

## When something fails

| Problem | What to do |
|---|---|
| Too few pitch markings for homography | Do not show meter distances or a precise offside line. Use simple rings and arrows. |
| Tracking drifts (occlusion, camera cut, blur) | Restrict the frame bounds or set points manually, then re-check. |
| Voice-over longer than its freeze | Shorten the line or extend the freeze; do not cut the audio. |
| Match fact cannot be verified | Leave it out of the script or ask the user. |
| A script fails | Report the command and the error. Do not present the step as done. |

## Tactical drawing library

Prefer the existing primitives in `template/telestrator_lib.js`, including `ring`, `marker`, `patch`, `visionCone`, `distLine`, `passTri`, `playerTag`, `trackAt`, `ballTrail`, `pitchDistMeters`, `offsideLine`, and `drawTopLeftMask`. Read a function's signature in that file before calling it. Reuse the existing coordinate transforms and timeline conventions rather than duplicating their behavior.

## Change discipline

- Keep the established color identity and typography from `STYLE.md`.
- Avoid lingering rings: respect tracking frame bounds and `trackAt()` behavior.
- Validate arrow direction, player-foot anchoring, portrait crops, dual-angle layouts, subtitles, and scorebug masking when relevant.
- Keep changes focused.

## Handoff

Report: files changed and why, the exact commands run and their outcomes, what was checked visually, and anything still unverified. Do not claim a render or test succeeded unless it was run successfully.
