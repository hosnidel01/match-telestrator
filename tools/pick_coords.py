#!/usr/bin/env python3
"""Full-resolution interactive pixel coordinate picker for feet rings, ball arrows, and pitch corners."""
import argparse, sys
import tkinter as tk
from PIL import Image, ImageTk

def main():
    p = argparse.ArgumentParser(description="Click on full-res frame to read exact 1920x1080 coords")
    p.add_argument("image", help="Path to 1920x1080 JPEG frame")
    p.add_argument("--scale", type=float, default=0.65, help="Display window scale (coords still reported in native image px)")
    args = p.parse_args()

    im = Image.open(args.image)
    nw, nh = im.size
    dw, dh = int(nw * args.scale), int(nh * args.scale)
    disp = im.resize((dw, dh), Image.Resampling.LANCZOS)

    root = tk.Tk()
    root.title(f"Match Telestrator Picker — {args.image} ({nw}x{nh})")
    cv = tk.Canvas(root, width=dw, height=dh, cursor="crosshair")
    cv.pack()
    tk_im = ImageTk.PhotoImage(disp)
    cv.create_image(0, 0, anchor="nw", image=tk_im)

    pts = []
    def on_click(ev):
        sx = round(ev.x / args.scale)
        sy = round(ev.y / args.scale)
        pts.append([sx, sy])
        r = 5
        cv.create_oval(ev.x - r, ev.y - r, ev.x + r, ev.y + r, outline="#FFD400", width=2)
        cv.create_text(ev.x + 10, ev.y - 10, text=f"{len(pts)}: [{sx}, {sy}]", fill="#FFD400", anchor="nw", font=("Consolas", 10, "bold"))
        print(f"Point {len(pts)}: [{sx}, {sy}]", flush=True)
        if len(pts) >= 2:
            print(f"  Arrow/Line so far: {pts}", flush=True)

    cv.bind("<Button-1>", on_click)
    print(f"Loaded {args.image} ({nw}x{nh}). Click points in order (e.g. feet, or ball start -> target). Close window when done.")
    root.mainloop()
    print("\nFinal points array:", pts)

if __name__ == "__main__":
    main()
