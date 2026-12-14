---
name: match-telestrator
description: Build, modify, audit, and render football match tactical-analysis videos using this repository. Use when working on Match Telestrator projects, tactical overlays, match timelines, tracking, voice-over synchronization, or audio mixing.
---

# Match Telestrator Skill

Use this repository as the source of truth. Read `STYLE.md` before changing visual behavior and `CHANGES.md` for the project evolution. Preserve the existing architecture and avoid replacing working project files with unrelated implementations.

## Core visual rules

- Support both landscape 16:9 (`1920×1080`) and portrait 9:16 (`1080×1920`).
- Show the real match action before explaining it. Each freeze should communicate one clear tactical finding.
- Anchor player rings to the cleats/feet contact point on the grass, never the torso or waist.
- Start pass/shot arrows at the ball or passer and point forward in the actual direction of travel.
- When pitch markings are visible, use the four-point homography workflow so pitch lines, zones, offside lines, and meter distances follow camera perspective.
- Keep the default audio mix music-free. Preserve match crowd/commentary, clear voice-over ducking, and procedural telestrator foley.
- In portrait mode, route all overlays through the shared stage transform so overlays remain aligned with the footage.

## Required workflow

1. Inspect the project files and read `STYLE.md`.
2. Scaffold a new film with `python tools/init_film.py <dest> --title "..." --home HOM --away AWY --goals N` when starting a new match.
3. Before writing voice-over scripts, verify every goal and score progression in `match_audit.json` with `python tools/audit_match.py <project>`. Do not invent scorers, minutes, or match events; flag anything unverified.
4. For motion tracking, inspect anchors and run `python tools/track_points.py <project> --ncc` as appropriate.
5. Verify coordinates on full-resolution frames using `tools/pick_coords.py` or the project's debug view; do not estimate final coordinates from scaled contact sheets.
6. Place external TTS WAV files in `audio/vo/vo_01.wav`, etc., then run `python tools/check_vo.py <project> --autofix` to validate timing and generate cues.
7. Run `python tools/mix.py <project>` for the default no-music mix.
8. Re-run the relevant audit/check scripts after changes and report what was actually verified. Do not claim a render or test succeeded unless it was run successfully.

## Tactical drawing library

Prefer the existing primitives in `template/telestrator_lib.js`, including `ring`, `marker`, `patch`, `visionCone`, `distLine`, `passTri`, `playerTag`, `trackAt`, `ballTrail`, `pitchDistMeters`, `offsideLine`, and `drawTopLeftMask`. Reuse the existing coordinate transforms and timeline conventions rather than duplicating their behavior.

## Change discipline

- Keep the established color identity and typography from `STYLE.md`.
- Avoid lingering rings: respect tracking frame bounds and `trackAt()` behavior.
- Validate arrow direction, player-foot anchoring, portrait crops, dual-angle layouts, subtitles, and scorebug masking when relevant.
- Keep changes focused, explain modified files, and include exact commands and test outcomes in the handoff.
