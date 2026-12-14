#!/usr/bin/env python3
"""Pre-flight Match Audit tool for Match Telestrator.

Validates that ALL goals in a match highlights video are accounted for,
scorer names are explicitly verified from scoreboard/jerseys, and clip folders exist.
"""
import argparse, json, os, sys


def main():
    p = argparse.ArgumentParser(description="Validate match_audit.json before writing VO or rendering")
    p.add_argument("project", nargs="?", default=".", help="Film project directory")
    p.add_argument("--init", action="store_true", help="Create a starter match_audit.json template if missing")
    args = p.parse_args()

    D = os.path.abspath(args.project)
    audit_path = os.path.join(D, "match_audit.json")

    if args.init and not os.path.isfile(audit_path):
        starter = {
            "match": "Home v Away",
            "final_score": "0-0",
            "expected_total_goals": 1,
            "goals": [
                {
                    "goal_num": 1,
                    "clip": "a",
                    "minute": "10'",
                    "score_before": "0-0",
                    "score_after": "1-0",
                    "scorer": "UNVERIFIED",
                    "scorer_verified": False,
                    "freeze_frame": 80
                }
            ]
        }
        with open(audit_path, "w", encoding="utf-8") as f:
            json.dump(starter, f, ensure_ascii=False, indent=2)
        print(f"Created starter {audit_path}")
        return

    if not os.path.isfile(audit_path):
        print(f"ERROR: Missing {audit_path}. Run with --init or create it before writing VO scripts.")
        sys.exit(1)

    data = json.load(open(audit_path, encoding="utf-8-sig"))
    goals = data.get("goals", [])
    expected = int(data.get("expected_total_goals", len(goals)))
    errors = []

    if len(goals) != expected:
        errors.append(f"Goal count mismatch: expected {expected}, found {len(goals)} in match_audit.json.")

    for g in goals:
        num = g.get("goal_num", "?")
        clip = g.get("clip", "")
        clip_dir = os.path.join(D, "assets", clip)
        if not clip or not os.path.isdir(clip_dir):
            errors.append(f"Goal {num}: missing clip directory assets/{clip}/")
        if not g.get("scorer_verified"):
            errors.append(f"Goal {num} ({g.get('minute', '?')}): scorer '{g.get('scorer')}' is NOT marked scorer_verified=true.")
        fz = g.get("freeze_frame")
        if fz and clip:
            fz_img = os.path.join(clip_dir, f"{int(fz):03d}.jpg")
            if not os.path.isfile(fz_img):
                errors.append(f"Goal {num}: freeze frame {fz_img} does not exist.")

    if goals and data.get("final_score"):
        last_score = goals[-1].get("score_after")
        if last_score != data["final_score"]:
            errors.append(f"Final score mismatch: last goal score_after='{last_score}' != final_score='{data['final_score']}'.")

    if errors:
        print("MATCH AUDIT FAILED:")
        for e in errors:
            print("  -", e)
        sys.exit(1)

    print(f"MATCH AUDIT PASSED: {data.get('match')} ({data.get('final_score')}), {len(goals)}/{expected} verified goals.")


if __name__ == "__main__":
    main()
