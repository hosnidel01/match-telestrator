#!/usr/bin/env python3
"""Match Telestrator Audio Mixer — NO MUSIC by default (VO + match sound + procedural foley)."""
import argparse, json, os, wave
import numpy as np
from scipy.signal import butter, sosfilt

SR = 48000

def read_wav_stereo(path):
    with wave.open(path, "rb") as w:
        ch, sw, sr, n = w.getnchannels(), w.getsampwidth(), w.getframerate(), w.getnframes()
        raw = w.readframes(n)
    if sw == 2:
        arr = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
    elif sw == 4:
        arr = np.frombuffer(raw, dtype=np.int32).astype(np.float32) / 2147483648.0
    else:
        raise ValueError(f"Unsupported sample width {sw}")
    arr = arr.reshape(-1, ch)
    if ch == 1:
        arr = np.repeat(arr, 2, axis=1)
    elif ch > 2:
        arr = arr[:, :2]
    if sr != SR:
        x_old = np.linspace(0, 1, len(arr))
        x_new = np.linspace(0, 1, int(round(len(arr) * SR / sr)))
        arr = np.column_stack([np.interp(x_new, x_old, arr[:, 0]), np.interp(x_new, x_old, arr[:, 1])])
    return arr

def write_wav_stereo(path, arr):
    arr = np.clip(arr, -0.98, 0.98)
    pcm = (arr * 32767.0).astype(np.int16)
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with wave.open(path, "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes(pcm.tobytes())

def lowpass(arr, hz=420):
    sos = butter(4, hz, btype="low", fs=SR, output="sos")
    return np.column_stack([sosfilt(sos, arr[:, 0]), sosfilt(sos, arr[:, 1])])

def bandpass(x, lo, hi):
    sos = butter(3, [lo, hi], btype="band", fs=SR, output="sos")
    return sosfilt(sos, x)

def add_at(dst, src, t0, gain=1.0):
    i0 = int(round(t0 * SR))
    if i0 >= len(dst): return
    s0 = max(0, -i0); d0 = max(0, i0)
    n = min(len(src) - s0, len(dst) - d0)
    if n > 0:
        dst[d0:d0+n] += src[s0:s0+n] * gain

def foley_shutter():
    n = int(0.09 * SR); t = np.arange(n) / SR
    c1 = np.exp(-t * 140) * np.random.randn(n) * 0.45
    c2 = np.exp(-t * 110) * np.random.randn(n) * 0.35
    out = np.zeros(n + int(0.03 * SR))
    out[:n] += c1
    out[int(0.03 * SR):] += c2
    return np.column_stack([out, out])

def foley_whoosh(dur=0.28):
    n = int(dur * SR); t = np.linspace(0, 1, n)
    env = np.sin(np.pi * t) ** 1.5
    nz = bandpass(np.random.randn(n), 350, 1900) * env * 0.25
    return np.column_stack([nz, nz])

def foley_squeak(dur=0.22):
    n = int(dur * SR); t = np.linspace(0, 1, n)
    env = np.sin(np.pi * t) * (0.6 + 0.4 * np.sin(2 * np.pi * 24 * t))
    nz = bandpass(np.random.randn(n), 2200, 4800) * env * 0.14
    return np.column_stack([nz, nz])

def foley_tick():
    n = int(0.025 * SR); t = np.arange(n) / SR
    s = np.sin(2 * np.pi * 1650 * t) * np.exp(-t * 200) * 0.14
    return np.column_stack([s, s])

def main():
    p = argparse.ArgumentParser(description="Mix Match Telestrator audio (no music by default)")
    p.add_argument("project", nargs="?", default=".", help="Film project directory")
    p.add_argument("--out", default=None, help="Output WAV path (default: <project>/out/mix.wav)")
    args = p.parse_args()

    D = os.path.abspath(args.project)
    out_wav = args.out or os.path.join(D, "out", "mix.wav")
    tl = json.load(open(os.path.join(D, "timeline.json"), encoding="utf-8"))
    dur = float(tl["dur"])
    N = int(round(dur * SR))

    bed = np.zeros((N, 2), dtype=np.float32)
    vo_bus = np.zeros((N, 2), dtype=np.float32)
    foley = np.zeros((N, 2), dtype=np.float32)

    # Load match audio stems (orig_<clip>.wav)
    orig = {}
    clips = sorted({s["clip"] for s in tl.get("seg", []) if "clip" in s} | {"a", "b", "c", "d", "e", "f"})
    for clip in clips:
        p_wav = os.path.join(D, "audio", f"orig_{clip}.wav")
        if os.path.isfile(p_wav):
            orig[clip] = read_wav_stereo(p_wav)

    # Place live / slow / freeze match audio
    crowd_src = orig.get("a", np.zeros((SR * 4, 2), dtype=np.float32))
    crowd_bed = lowpass(crowd_src[:min(len(crowd_src), SR * 5)], 420) * 0.35

    for s in tl["seg"]:
        t0, t1 = s["t0"], s["t1"]
        n_seg = int(round((t1 - t0) * SR))
        if n_seg <= 0: continue
        if s["id"] in ("sting", "map", "notes"):
            # Soft looped crowd bed under board pages
            rep = int(np.ceil(n_seg / len(crowd_bed)))
            seg_arr = np.tile(crowd_bed, (rep, 1))[:n_seg] * 0.65
            add_at(bed, seg_arr, t0, 1.0)
        elif "clip" in s and s["clip"] in orig:
            src = orig[s["clip"]]
            if s["id"].endswith("fz") or "fz" in s["id"]:
                rep = int(np.ceil(n_seg / len(crowd_bed)))
                seg_arr = np.tile(crowd_bed, (rep, 1))[:n_seg]
                add_at(bed, seg_arr, t0, 1.0)
                add_at(foley, foley_shutter(), t0, 1.0)
                add_at(foley, foley_squeak(), t0 + 0.35, 1.0)
            else:
                f0 = s.get("f0", 1) / float(tl.get("fps", 30))
                i_src = int(round(f0 * SR))
                chunk = src[i_src:i_src + n_seg]
                if len(chunk) < n_seg:
                    chunk = np.pad(chunk, ((0, n_seg - len(chunk)), (0, 0)))
                add_at(bed, chunk, t0, 0.78)
        if s["id"].endswith("live") or s["id"] == "notes":
            add_at(foley, foley_whoosh(), max(0.0, t0 - 0.14), 1.0)
        if s["id"] == "g3slow":
            tt = t0
            while tt < t1 - 0.1:
                add_at(foley, foley_tick(), tt, 0.8)
                tt += 0.2

    # Place VO + compute ducking envelope
    duck = np.ones(N, dtype=np.float32)
    for v in tl.get("vo", []):
        vp = os.path.join(D, "audio", "vo", f"{v['id']}.wav")
        if not os.path.isfile(vp): continue
        vw = read_wav_stereo(vp)
        add_at(vo_bus, vw, v["t"], 1.0)
        i0 = max(0, int(round((v["t"] - 0.08) * SR)))
        i1 = min(N, int(round((v["t"] + len(vw) / SR + 0.18) * SR)))
        duck[i0:i1] = np.minimum(duck[i0:i1], 0.45)

    # Smooth ducking envelope
    duck = np.convolve(duck, np.ones(int(0.04 * SR)) / int(0.04 * SR), mode="same")
    mix = (bed + foley) * duck[:, None] + vo_bus
    pk = float(np.max(np.abs(mix))) or 1.0
    if pk > 0.88:
        mix = mix * (0.88 / pk)
    write_wav_stereo(out_wav, mix)
    print(f"Wrote {out_wav} (NO MUSIC, {dur:.2f}s, peak={float(np.max(np.abs(mix))):.3f})")

if __name__ == "__main__":
    main()
