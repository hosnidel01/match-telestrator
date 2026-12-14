#!/usr/bin/env python3
"""Measure external TTS WAVs (audio/vo/*.wav), write dur.json & cues.json,
check overlaps, and optionally --autofix timeline.json segment durations so no VO overruns."""
import argparse, json, os, wave


def wav_dur(path):
    with wave.open(path, "rb") as w:
        return round(w.getnframes() / float(w.getframerate()), 3)


def main():
    p = argparse.ArgumentParser(description="Check VO durations & optionally autofix timeline.json")
    p.add_argument("project", nargs="?", default=".", help="Film project directory")
    p.add_argument("--autofix", action="store_true", help="Extend segments & shift later VOs to prevent overruns")
    p.add_argument("--margin", type=float, default=0.25, help="Tail margin after VO ends (default 0.25s)")
    args = p.parse_args()

    proj = os.path.abspath(args.project)
    vo_dir = os.path.join(proj, "audio", "vo")
    tl_path = os.path.join(proj, "timeline.json")

    dur = {}
    if os.path.isdir(vo_dir):
        for fn in sorted(os.listdir(vo_dir)):
            if fn.lower().endswith(".wav"):
                vid = os.path.splitext(fn)[0]
                dur[vid] = wav_dur(os.path.join(vo_dir, fn))
        with open(os.path.join(vo_dir, "dur.json"), "w", encoding="utf-8") as f:
            json.dump(dur, f, indent=2)
        print(f"Wrote dur.json ({len(dur)} WAVs):", dur)

    if not os.path.isfile(tl_path):
        return

    tl = json.load(open(tl_path, encoding="utf-8-sig"))
    segs = tl.get("seg", [])
    vo = tl.get("vo", [])

    if args.autofix and segs and vo:
        changed = False
        for i, v in enumerate(vo):
            d = dur.get(v["id"], 2.8)
            vo_end = v["t"] + d + args.margin
            # Find the boundary of the current goal/block before the next VO or end of timeline
            next_t = vo[i + 1]["t"] if i + 1 < len(vo) else tl["dur"]
            # Find the segment containing vo_end - args.margin (or the last segment ending <= next_t)
            target_idx = None
            for si, s in enumerate(segs):
                if s["t0"] <= v["t"] + d <= s["t1"] + 0.01:
                    target_idx = si
                    break
            if target_idx is None:
                for si, s in enumerate(segs):
                    if s["t1"] <= next_t + 0.01:
                        target_idx = si
            # Check if VO overruns the next VO or overruns the segment it belongs to
            if vo_end > next_t:
                delta = round(vo_end - next_t, 2)
                if target_idx is not None and delta > 0:
                    segs[target_idx]["t1"] = round(segs[target_idx]["t1"] + delta, 2)
                    for sj in range(target_idx + 1, len(segs)):
                        segs[sj]["t0"] = round(segs[sj]["t0"] + delta, 2)
                        segs[sj]["t1"] = round(segs[sj]["t1"] + delta, 2)
                    for vj in range(i + 1, len(vo)):
                        vo[vj]["t"] = round(vo[vj]["t"] + delta, 2)
                    tl["dur"] = round(tl["dur"] + delta, 2)
                    changed = True
                    print(f"AUTOFIX: Extended '{segs[target_idx]['id']}' by +{delta:.2f}s for {v['id']} (new dur={tl['dur']:.2f}s)")
        if changed:
            with open(tl_path, "w", encoding="utf-8") as f:
                json.dump(tl, f, ensure_ascii=False, indent=2)
            print(f"Updated {tl_path}")

    cues = []
    for i, v in enumerate(vo):
        d = dur.get(v["id"], 2.8)
        t1 = v["t"] + d + 0.45
        if i + 1 < len(vo):
            nx = vo[i + 1]["t"]
            if v["t"] + d > nx - 0.05:
                print(f"WARNING: {v['id']} ({v['t']:.2f} + {d:.2f} = {v['t']+d:.2f}s) overlaps next VO at {nx:.2f}s!")
            t1 = min(t1, nx - 0.08)
        cues.append({"t0": v["t"], "t1": round(t1, 3), "text": v["text"]})
    os.makedirs(os.path.join(proj, "audio"), exist_ok=True)
    with open(os.path.join(proj, "audio", "cues.json"), "w", encoding="utf-8") as f:
        json.dump(cues, f, ensure_ascii=False, indent=1)
    print(f"Wrote audio/cues.json ({len(cues)} cues)")


if __name__ == "__main__":
    main()
