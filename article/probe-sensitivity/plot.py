"""Рисунок 2. Запуск из любой папки: python3 article/probe-sensitivity/plot.py."""

import csv
from decimal import Decimal
from itertools import combinations
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.ticker import FuncFormatter


HERE = Path(__file__).resolve().parent
MODELS = ("Эталон_А", "К53", "К71")
EDGE = Decimal("0.525")
TOLERANCE = Decimal("0.02")


def load_measurements():
    grid = {}
    with (HERE / "measurements.csv").open(encoding="utf-8-sig", newline="") as stream:
        for row in csv.DictReader(stream, delimiter=";"):
            g = Decimal(row["g_mm"])
            values = grid.setdefault(g, {})
            model = row["model"]
            if row["one_valid_solid"] != "1" or model not in MODELS or model in values:
                raise ValueError(f"Invalid or duplicate measurement: {g}, {model}")
            values[model] = Decimal(row["c_mm"])
    expected = {Decimal(i) / 100 for i in range(40, 66)} | {EDGE}
    if set(grid) != expected or any(set(v) != set(MODELS) for v in grid.values()):
        raise ValueError("Expected three measurements at each of 27 thicknesses.")
    return grid


def tick_mm(value, _):
    return f"{value:.2f}".replace(".", ",").replace("-", "−")


def draw_section(axis, states, values, style):
    axis.plot([float(g) for g in states], [float(values[g]) for g in states],
              linewidth=0.65, clip_on=True, **style)


def main():
    grid = load_measurements()
    states = sorted(grid)
    # The catalogue rule changes between the last regular value on the left and
    # the measured tie. Keep the two sections separate for both K71 and D.
    parts = ([g for g in states if g < EDGE], [g for g in states if g >= EDGE])
    gap = {g: min(abs(a - b) for a, b in combinations(v.values(), 2)) for g, v in grid.items()}

    plt.rcParams.update({
        "font.family": "serif", "font.serif": ["Liberation Serif", "Times New Roman", "DejaVu Serif"],
        "font.size": 8, "axes.linewidth": 0.6, "xtick.major.width": 0.6, "ytick.major.width": 0.6,
        "xtick.major.size": 2.4, "ytick.major.size": 2.4, "svg.fonttype": "path",
        "svg.hashsalt": "gear-pump-sensitivity-figure", "mathtext.fontset": "stix",
    })
    fig = plt.figure(figsize=(3152 / 480, 1033 / 480), dpi=480)
    left = fig.add_axes([0.073, 0.241, 0.391, 0.539])
    right = fig.add_axes([0.575, 0.241, 0.397, 0.539])
    for axis in (left, right):
        axis.spines["top"].set_visible(False)
        axis.spines["right"].set_visible(False)
        axis.set_xlim(0.395, 0.655)
        axis.set_xticks([0.40, 0.45, 0.50, 0.55, 0.60, 0.65])
        axis.xaxis.set_major_formatter(FuncFormatter(tick_mm))
        axis.yaxis.set_major_formatter(FuncFormatter(tick_mm))
        axis.tick_params(pad=2)
        axis.set_axisbelow(True)
        axis.grid(axis="y", color="0.88", linewidth=0.4)

    left.set_ylim(-0.167, 0.239)
    left.set_yticks([-0.15, -0.10, 0, 0.10, 0.20])
    left.axhspan(0.08, 0.12, color="0.89", linewidth=0, zorder=0)
    styles = [
        dict(color="0.18", linestyle="-", marker="o", markersize=2.2, markeredgewidth=0.45),
        dict(color="0.09", linestyle=(0, (3, 2)), marker="s", markersize=3.3,
             markeredgewidth=0.65, markerfacecolor="none"),
        dict(color="0.35", linestyle=(0, (1, 1)), marker="^", markersize=4.2,
             markeredgewidth=0.65, markerfacecolor="none"),
    ]
    for model, style in zip(MODELS, styles):
        values = {g: v[model] for g, v in grid.items()}
        for section in parts if model == "К71" else (states,):
            draw_section(left, section, values, style)

    right.set_ylim(-0.006, 0.128)
    right.set_yticks([0, 0.04, 0.08, 0.12])
    ref_style = dict(color="0.28", linestyle=(0, (4, 3)), linewidth=0.85)
    right.axhline(float(2 * TOLERANCE), **ref_style)
    for section in parts:
        draw_section(right, section, gap, dict(color="0.14", marker="o", markersize=2.6,
                                                markeredgewidth=0.4))
    # Labels are the thicknesses g. All ordinate values come from the input CSV.
    for g_text, label_xy in [("0.50", (0.472, 0.105)), ("0.52", (0.547, 0.115)),
                             ("0.525", (0.499, 0.021))]:
        g = Decimal(g_text)
        point = (float(g), float(gap[g]))
        right.plot(*point, marker="o", markerfacecolor="white", markeredgecolor="0.1",
                   markeredgewidth=0.8, markersize=3.7, zorder=4)
        right.annotate(g_text.replace(".", ","), xy=point, xytext=label_xy, fontsize=7.4,
                       ha="center", va="center", bbox=dict(fc="white", ec="none", pad=0.4),
                       arrowprops=dict(arrowstyle="-", lw=0.5, shrinkA=1, shrinkB=2.5, color="0.28"))

    fig.text(0.073, 0.963, "А. Торцевой зазор $c$, мм", fontsize=9, va="top")
    fig.text(0.575, 0.963, "Б. Минимальная разность $D$, мм", fontsize=9, va="top")
    legend_style = dict(frameon=False, borderpad=0, borderaxespad=0, handlelength=1.65,
                        handletextpad=0.35, columnspacing=1.1, fontsize=7.6)
    fig.legend([Line2D([], [], linewidth=0.75, **s) for s in styles], ["Эталон А", "К53", "К71"],
               loc="upper left", bbox_to_anchor=(0.073, 0.875), ncol=3, **legend_style)
    fig.legend([Line2D([], [], **ref_style)], ["Порог различения 0,04 мм"],
               loc="upper left", bbox_to_anchor=(0.575, 0.875), **legend_style)
    fig.text(0.521, 0.023, "Толщина сжатой прокладки $g$, мм", ha="center", va="bottom", fontsize=9)

    destination = HERE / "figures"
    destination.mkdir(exist_ok=True)
    stem = destination / "Fig_2_Clearances"
    fig.savefig(stem.with_suffix(".png"), dpi=480, facecolor="white")
    fig.savefig(stem.with_suffix(".svg"), facecolor="white", metadata={"Date": None})
    plt.close(fig)


if __name__ == "__main__":
    main()
