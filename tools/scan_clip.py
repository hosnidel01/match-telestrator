#!/usr/bin/env python3
"""Fast keyframe contact sheet generator for long / AV1 match highlights."""
import argparse, os, subprocess, sys

def main():
    p = argparse.ArgumentParser(description="Fast keyframe contact sheet using -skip_frame nokey")
    p.add_argument("video", help="Path to match highlight video")
    p.add_argument("--out", default="scan_sheet.jpg", help="Output contact sheet image")
    p.add_argument("--cols", type=int, default=4, help="Grid columns")
    p.add_argument("--rows", type=int, default=6, help="Grid rows")
    p.add_argument("--width", type=int, default=480, help="Tile width in px")
    p.add_argument("--step-sec", type=float, default=10.0, help="Seconds between sampled keyframes (fps=1/step)")
    args = p.parse_args()

    fps_val = 1.0 / max(args.step_sec, 0.5)
    vf = (
        f"fps={fps_val:.4f},"
        f"scale={args.width}:-1,"
        f"drawtext=text='%{{pts\\:hms}}':x=8:y=8:fontsize=18:fontcolor=yellow:box=1:boxcolor=black@0.7,"
        f"tile={args.cols}x{args.rows}"
    )
    cmd = [
        "ffmpeg", "-y",
        "-skip_frame", "nokey",
        "-i", args.video,
        "-vf", vf,
        "-frames:v", "1",
        "-q:v", "3",
        args.out
    ]
    print("Running:", " ".join(cmd))
    subprocess.run(cmd, check=True)
    print(f"Saved keyframe sheet -> {args.out}")

if __name__ == "__main__":
    main()
