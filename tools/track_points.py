#!/usr/bin/env python3
"""Frame-accurate point tracker for Match Telestrator (NumPy/SciPy/PIL — no OpenCV required).

Takes a JSON spec of tracks (each with clip, f0, f1, and >=2 anchor keyframes [[f, x, y], ...])
and produces assets/tracks.json with per-frame [x, y] coordinates.
Optionally refines intermediate frames via Normalized Cross-Correlation (NCC) patch matching (--ncc).
"""
import argparse, json, os
import numpy as np
from PIL import Image
from scipy.signal import correlate2d


def catmull_rom_or_linear(anchors, f):
    """Piecewise smooth interpolation across sorted [frame, x, y] anchors."""
    anchors = sorted(anchors, key=lambda a: a[0])
    if f <= anchors[0][0]:
        return [float(anchors[0][1]), float(anchors[0][2])]
    if f >= anchors[-1][0]:
        return [float(anchors[-1][1]), float(anchors[-1][2])]
    for i in range(len(anchors) - 1):
        f0, x0, y0 = anchors[i]
        f1, x1, y1 = anchors[i + 1]
        if f0 <= f <= f1:
            u = (f - f0) / float(f1 - f0 or 1)
            return [x0 + (x1 - x0) * u, y0 + (y1 - y0) * u]
    return [float(anchors[-1][1]), float(anchors[-1][2])]


def ncc_refine(img_prev, img_curr, pt_prev, pt_guess, patch_r=18, search_r=16):
    """Refine pt_guess in img_curr using Normalized Cross-Correlation around pt_prev."""
    px, py = int(round(pt_prev[0])), int(round(pt_prev[1]))
    gx, gy = int(round(pt_guess[0])), int(round(pt_guess[1]))
    H, W = img_prev.shape
    if px - patch_r < 0 or py - patch_r < 0 or px + patch_r >= W or py + patch_r >= H:
        return pt_guess
    sx0, sx1 = max(0, gx - patch_r - search_r), min(W, gx + patch_r + search_r + 1)
    sy0, sy1 = max(0, gy - patch_r - search_r), min(H, gy + patch_r + search_r + 1)
    tpl = img_prev[py - patch_r:py + patch_r + 1, px - patch_r:px + patch_r + 1]
    win = img_curr[sy0:sy1, sx0:sx1]
    if win.shape[0] < tpl.shape[0] or win.shape[1] < tpl.shape[1]:
        return pt_guess
    tpl_z = tpl - tpl.mean()
    tpl_norm = np.sqrt((tpl_z ** 2).sum()) + 1e-6
    corr = correlate2d(win - win.mean(), tpl_z, mode="valid") / tpl_norm
    iy, ix = np.unravel_index(np.argmax(corr), corr.shape)
    rx = sx0 + ix + patch_r
    ry = sy0 + iy + patch_r
    # Clamp max drift from linear guess to avoid jumping to wrong player
    if np.hypot(rx - pt_guess[0], ry - pt_guess[1]) > search_r:
        return pt_guess
    return [float(rx), float(ry)]


def load_gray(path):
    return np.asarray(Image.open(path).convert("L"), dtype=np.float32)


def main():
    p = argparse.ArgumentParser(description="Build frame-accurate player/ball tracks for Match Telestrator")
    p.add_argument("project", nargs="?", default=".", help="Film project directory")
    p.add_argument("--spec", default=None, help="Input spec JSON (default: <project>/tools/tracks_in.json)")
    p.add_argument("--out", default=None, help="Output JSON (default: <project>/assets/tracks.json)")
    p.add_argument("--ncc", action="store_true", help="Refine intermediate frames using NCC patch matching")
    args = p.parse_args()

    D = os.path.abspath(args.project)
    spec_path = args.spec or os.path.join(D, "tools", "tracks_in.json")
    out_path = args.out or os.path.join(D, "assets", "tracks.json")
    spec = json.load(open(spec_path, encoding="utf-8-sig"))

    out = {}
    gray_cache = {}
    for tid, tr in spec.items():
        clip = tr["clip"]
        f0, f1 = int(tr["f0"]), int(tr["f1"])
        anchors = sorted(tr["anchors"], key=lambda a: a[0])
        pts = {}
        prev_pt = None
        prev_img = None
        for f in range(f0, f1 + 1):
            guess = catmull_rom_or_linear(anchors, f)
            is_anchor = any(int(a[0]) == f for a in anchors)
            if args.ncc and not is_anchor and prev_img is not None:
                fp = os.path.join(D, "assets", clip, f"{f:03d}.jpg")
                if os.path.isfile(fp):
                    if fp not in gray_cache:
                        gray_cache[fp] = load_gray(fp)
                    curr_img = gray_cache[fp]
                    guess = ncc_refine(prev_img, curr_img, prev_pt, guess)
                    prev_img = curr_img
            elif args.ncc:
                fp = os.path.join(D, "assets", clip, f"{f:03d}.jpg")
                if os.path.isfile(fp):
                    if fp not in gray_cache:
                        gray_cache[fp] = load_gray(fp)
                    prev_img = gray_cache[fp]
            pts[str(f)] = [round(guess[0], 1), round(guess[1], 1)]
            prev_pt = guess
        out[tid] = {"clip": clip, "f0": f0, "f1": f1, "pts": pts}
        print(f"Track {tid}: clip={clip} f={f0}..{f1} ({len(pts)} frames, {len(anchors)} anchors)")

    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(out, f, indent=1)
    print(f"Wrote {out_path}")


if __name__ == "__main__":
    main()
