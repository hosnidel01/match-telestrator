#!/usr/bin/env python3
"""Scaffold a new Match Telestrator film project in one command."""
import argparse, json, os, shutil


def main():
    p = argparse.ArgumentParser(description="Initialize a new Match Telestrator project")
    p.add_argument("dest", help="Target film directory (e.g. films/my-match-telestrator)")
    p.add_argument("--title", default="PL · HOME v AWAY", help="Top-left match title")
    p.add_argument("--home", default="HOM", help="3-letter home team code")
    p.add_argument("--away", default="AWY", help="3-letter away team code")
    p.add_argument("--goals", type=int, default=1, help="Expected total goals in match_audit.json")
    args = p.parse_args()

    style_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    tpl_dir = os.path.join(style_dir, "template")
    tools_dir = os.path.join(style_dir, "tools")
    dest = os.path.abspath(args.dest)

    for sub in ("assets", "audio/vo", "tools", "out"):
        os.makedirs(os.path.join(dest, sub), exist_ok=True)

    shutil.copy2(os.path.join(tpl_dir, "telestrator_lib.js"), os.path.join(dest, "telestrator_lib.js"))
    shutil.copy2(os.path.join(tpl_dir, "timeline_16x9.json"), os.path.join(dest, "timeline.json"))

    html_src = os.path.join(tpl_dir, "index_16x9.html")
    if os.path.isfile(html_src):
        txt = open(html_src, encoding="utf-8").read()
        txt = txt.replace("__MATCH_TITLE__", args.title).replace("__HOME__", args.home).replace("__AWAY__", args.away)
        with open(os.path.join(dest, "index.html"), "w", encoding="utf-8") as f:
            f.write(txt)

    for fn in os.listdir(tools_dir):
        if fn.endswith(".py"):
            shutil.copy2(os.path.join(tools_dir, fn), os.path.join(dest, "tools", fn))

    audit = {
        "match": args.title,
        "final_score": "0-0",
        "expected_total_goals": args.goals,
        "goals": [
            {
                "goal_num": i + 1,
                "clip": chr(ord("a") + i),
                "minute": "0'",
                "score_before": "0-0",
                "score_after": "0-0",
                "scorer": "UNVERIFIED",
                "scorer_verified": False,
                "freeze_frame": 80,
            }
            for i in range(args.goals)
        ],
    }
    with open(os.path.join(dest, "match_audit.json"), "w", encoding="utf-8") as f:
        json.dump(audit, f, ensure_ascii=False, indent=2)

    with open(os.path.join(dest, "CREDITS"), "w", encoding="utf-8") as f:
        f.write(f"Match Telestrator — {args.title}\n- User holds responsibility for broadcast/clip usage rights.\n- Engine: Match Telestrator (no-music mix).\n")

    print(f"Initialized Match Telestrator project at {dest}")
    print("Next: 1) Extract clips into assets/<clip>/  2) Verify match_audit.json via tools/audit_match.py  3) Calibrate coords & VO")


if __name__ == "__main__":
    main()
