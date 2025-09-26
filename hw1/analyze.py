import argparse
import math
import os
from typing import List

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


def read_cycles(path: str) -> np.ndarray:
    vals: List[float] = []
    with open(path, "r") as f:
        for line in f:
            s = line.strip()
            if not s:
                continue
            try:
                vals.append(float(s))
            except ValueError:
                pass
    arr = np.array(vals, dtype=float)
    if arr.size == 0:
        raise ValueError("No numeric values found in file.")
    return arr


def percentile(x: np.ndarray, q):
    """NumPy >=1.22 uses `method=`, older uses `interpolation=`; support both."""
    return np.percentile(x, q, method="linear")

def describe(x: np.ndarray) -> dict:
    mean = float(np.mean(x))
    std = float(np.std(x, ddof=1)) if x.size > 1 else float("nan")
    sem = std / math.sqrt(x.size) if x.size > 1 else float("nan")
    z = 1.96  # 95% CI (normal approx)
    ci_low = mean - z * sem if x.size > 1 else float("nan")
    ci_high = mean + z * sem if x.size > 1 else float("nan")
    qs = percentile(x, [10, 25, 50, 75, 90, 95, 99])
    return {
        "n": int(x.size),
        "min": float(np.min(x)),
        "p10": float(qs[0]),
        "p25": float(qs[1]),
        "median": float(qs[2]),
        "p75": float(qs[3]),
        "p90": float(qs[4]),
        "p95": float(qs[5]),
        "p99": float(qs[6]),
        "max": float(np.max(x)),
        "mean": mean,
        "std": std,
        "ci95_low": ci_low,
        "ci95_high": ci_high,
    }


def fd_bins(x: np.ndarray) -> int:
    # Freedman–Diaconis rule with guardrails
    q1, q3 = percentile(x, 25), percentile(x, 75)
    iqr = q3 - q1
    if iqr <= 0:
        return min(100, max(10, int(np.sqrt(x.size))))
    h = 2 * iqr * (x.size ** (-1/3))
    bins = int(np.ceil((x.max() - x.min()) / max(h, 1e-9)))
    return int(min(300, max(20, bins)))


def plot_histogram(x: np.ndarray, out_path: str):
    plt.figure()
    plt.hist(x, bins=fd_bins(x))
    plt.xlabel("cycles per memcpy")
    plt.ylabel("count")
    plt.title("Histogram")
    plt.tight_layout()
    plt.savefig(out_path, dpi=200)
    plt.close()


def plot_ecdf(x: np.ndarray, out_path: str):
    xs = np.sort(x)
    ys = np.arange(1, xs.size + 1) / xs.size
    plt.figure()
    plt.plot(xs, ys, drawstyle="steps-post")
    plt.xlabel("cycles per memcpy")
    plt.ylabel("ECDF")
    plt.title("Empirical CDF")
    plt.tight_layout()
    plt.savefig(out_path, dpi=200)
    plt.close()


def plot_mean_ci(mean: float, low: float, high: float, out_path: str):
    plt.figure()
    plt.errorbar([0], [mean], yerr=[[mean - low], [high - mean]], fmt="o", capsize=5)
    plt.xticks([0], ["mean ± 95% CI"])
    plt.ylabel("cycles per memcpy")
    plt.title("Mean with 95% CI")
    plt.tight_layout()
    plt.savefig(out_path, dpi=200)
    plt.close()


def save_set(x: np.ndarray, prefix_path: str):
    stats = describe(x)
    plot_histogram(x, f"{prefix_path}_hist.png")
    plot_ecdf(x, f"{prefix_path}_ecdf.png")
    plot_mean_ci(stats["mean"], stats["ci95_low"], stats["ci95_high"], f"{prefix_path}_mean_ci.png")
    return stats


def main():
    ap = argparse.ArgumentParser(description="Analyze memcpy cycle timings (one value per line).")
    ap.add_argument("input", help="Path to output.txt")
    ap.add_argument("--prefix", default="analysis", help="Filename prefix for saved plots")
    ap.add_argument("--clip-pct", type=float, default=99.0,
                    help="Also save clipped plots up to this percentile (set 0 to disable). Default: 99.")
    args = ap.parse_args()

    x = read_cycles(args.input)
    script_dir = os.path.dirname(os.path.abspath(__file__))
    base = os.path.join(script_dir, args.prefix)

    # Full-range set
    stats_full = save_set(x, base)

    print("=== Summary (cycles, full range) ===")
    for k in ["n","min","p10","p25","median","p75","p90","p95","p99","max","mean","std","ci95_low","ci95_high"]:
        print(f"{k:>10}: {stats_full[k]}")

    # Clipped set (for readability)
    if args.clip_pct and args.clip_pct > 0:
        upper = percentile(x, args.clip_pct)
        x_clip = x[x <= upper]
        clip_base = f"{base}_clip{int(args.clip_pct)}"
        save_set(x_clip, clip_base)
        print(f"\nSaved clipped plots up to P{args.clip_pct} (<= {upper:.2f} cycles) with prefix: {clip_base}_*.png")

    print("\nSaved base plots with prefix:", f"{base}_*.png")


if __name__ == "__main__":
    main()
