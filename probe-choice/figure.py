"""Plot the signed CAD clearances measured at four discrete gasket thicknesses."""
import argparse
from decimal import Decimal
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
from matplotlib import pyplot as plt
from matplotlib.lines import Line2D
from compare import separations

HERE = Path(__file__).resolve().parent
MODELS = (
    ('Эталон_А', 'Эталон А', 'o', '#17645e', .18),
    ('К53', 'К53', 'X', '#ae492b', 0),
    ('К71', 'К71', 's', '#323e62', -.18),
)


def ru(number):
    return f'{number:.2f}'.replace('.', ',').replace('-', '−')


def plot(measurements, output):
    rows = list(separations(measurements))
    plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 10.8,
                         'svg.fonttype': 'none', 'svg.hashsalt': 'r22-probe-choice-v12'})
    fig = plt.figure(figsize=(7.25, 2.72), facecolor='white')
    ax = fig.add_axes([.124, .245, .682, .595])
    positions = list(range(len(rows)-1, -1, -1))
    levels = [float(g) for g, _, _ in rows]
    ax.axvspan(.08, .12, color='#e4eaec', zorder=0)
    ax.axvline(.10, color='#809199', lw=.8)
    ax.set_xlim(-.183, .226)
    ax.set_ylim(-.49, len(rows)-.51)
    ax.set_yticks(positions, [ru(g) for g in levels])
    ticks = [-.15, -.10, -.05, 0, .05, .10, .15, .20]
    ax.set_xticks(ticks, [ru(x) if x else '0' for x in ticks], fontsize=10)
    ax.tick_params(length=0, pad=5)
    for side in ax.spines.values():
        side.set_visible(False)
    for y, (_, values, closest) in zip(positions, rows):
        ax.axhline(y, color='#d4d7d9', lw=.65, zorder=0)
        for key, _, symbol, colour, offset in MODELS:
            ax.scatter(float(values[key]), y+offset, s=54, marker=symbol,
                       facecolor=colour, edgecolor='white', linewidth=.65, zorder=3)
        ax.text(1.135, y, ru(closest), transform=ax.get_yaxis_transform(),
                ha='center', va='center', fontweight='bold' if closest == Decimal('.10') else 'normal')
    fig.text(.024, .89, 'g, мм', fontweight='bold')
    fig.text(.895, .89, 'D, мм', ha='center', fontweight='bold')
    ax.set_xlabel('Торцевой зазор c, мм', labelpad=5)
    handles = [Line2D([], [], ls='none', marker=s, color=col, markersize=7.2, label=label)
               for _, label, s, col, _ in MODELS]
    fig.legend(handles=handles, loc='upper center', ncol=3, bbox_to_anchor=(.49, .986),
               frameon=False, handletextpad=.3, columnspacing=1.2, borderpad=0)
    output.parent.mkdir(parents=True, exist_ok=True)
    metadata = {'Date': None} if output.suffix.lower() == '.svg' else None
    fig.savefig(output, dpi=300, metadata=metadata)
    plt.close(fig)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--csv', type=Path, default=HERE / 'measurements.csv')
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    plot(args.csv, args.out)
