"""Build the article's clearance plot from the measured geometry of the three housings."""
import argparse
from decimal import Decimal
from pathlib import Path
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FixedLocator, FuncFormatter

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "probe-choice"))
from compare import separations

MODELS = ("Эталон_А", "К53", "К71")


def decimal_label(value):
    return f"{value:.2f}".replace(".", ",").replace("-", "−")


def tick_label(value, position):
    return "0" if value == 0 else f"{value:.1f}".replace(".", ",").replace("-", "−")


def draw(csv_path, output_dir):
    measurements = list(separations(csv_path))
    thicknesses = [g for g, _, _ in measurements]
    expected = [Decimal(n) for n in ("0.40", "0.50", "0.55", "0.65")]
    if thicknesses != expected:
        raise ValueError("Expected the four gasket thicknesses used in the article.")
    gaps = [gap for _, _, gap in measurements]
    plt.rcParams.update({
        "font.family": ["Liberation Serif", "DejaVu Serif"],
        "font.size": 10,
        "figure.dpi": 150,
        "mathtext.fontset": "stix",
        "axes.unicode_minus": True,
        "svg.fonttype": "none",
        "svg.hashsalt": "gear-pump-article-2026",
    })
    fig = plt.figure(figsize=(16.6 / 2.54, 6.25 / 2.54))
    bottom, top = 0.27, 0.775
    ymin, ymax = -0.48, 3.48
    positions = (3, 2, 1, 0)
    for model, left in zip(MODELS, (0.103, 0.36, 0.617)):
        ax = fig.add_axes([left, bottom, 0.228, top - bottom])
        ax.axvspan(0.08, 0.12, color=".88", zorder=0, lw=0)
        ax.set_xlim(-0.175, 0.225)
        ax.set_ylim(ymin, ymax)
        ax.axvline(0, color=".49", ls=(0, (2, 2)), lw=0.65, zorder=1)
        ax.set_xticks([-0.1, 0, 0.1, 0.2])
        ax.xaxis.set_minor_locator(FixedLocator([-0.15, -0.05, 0.05, 0.15]))
        ax.xaxis.set_major_formatter(FuncFormatter(tick_label))
        for y, (_, values, _) in zip(positions, measurements):
            ax.hlines(y, *ax.get_xlim(), color=".82", lw=0.45, zorder=1)
            ax.plot(float(values[model]), y, marker="o", color=".07", markersize=4.6, zorder=3)
        ax.set_title(model.replace("_", " "), fontsize=11, pad=4)
        ax.set_yticks([])
        ax.spines[["left", "top", "right"]].set_visible(False)
        ax.spines["bottom"].set_bounds(-0.15, 0.20)
        ax.spines["bottom"].set_linewidth(0.65)
        ax.tick_params(axis="x", length=2.6, width=0.65, pad=2, labelsize=9)
        ax.tick_params(axis="x", which="minor", length=1.5, width=0.45)
    for x, label in [(0.046, "$g$, мм"), (0.934, "$D(g)$, мм")]:
        fig.text(x, 0.81, label, ha="center", va="baseline", fontsize=10.5)
    for y, (g, _, gap) in zip(positions, measurements):
        height = bottom + (y - ymin) / (ymax - ymin) * (top - bottom)
        fig.text(0.046, height, decimal_label(g), ha="center", va="center", fontsize=10.3)
        weight = "bold" if gap == max(gaps) else "normal"
        fig.text(0.934, height, decimal_label(gap), ha="center", va="center", weight=weight, fontsize=10.3)
    fig.text(0.474, 0.055, "Торцевой зазор $c$, мм", ha="center", fontsize=11)
    output_dir.mkdir(parents=True, exist_ok=True)
    image = output_dir / "Fig_2_Clearances"
    fig.savefig(image.with_suffix(".png"), dpi=500, bbox_inches="tight", pad_inches=0.035)
    fig.savefig(image.with_suffix(".svg"), bbox_inches="tight", pad_inches=0.035, metadata={"Date": None})
    plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--csv", type=Path, default=ROOT / "probe-choice" / "measurements.csv")
    parser.add_argument("--out", type=Path, default=ROOT / "build" / "article")
    args = parser.parse_args()
    draw(args.csv, args.out)
