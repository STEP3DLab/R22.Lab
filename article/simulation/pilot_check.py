"""Check a planned factorial contrast on explicitly synthetic scores for 24 package slots."""

import argparse
import csv
from collections import defaultdict
from fractions import Fraction
from io import StringIO
from itertools import product
from pathlib import Path

HERE = Path(__file__).resolve().parent
PLAN = Path("Занятие/Ведущему/Пакеты_24_слота.csv")
CASES, RULE = "Случаи → правило", "Правило → случаи"
EARLY, LATE = "Каретка", "Архив"
FORMS = ("А", "Б")
CELLS = set(product(FORMS, (CASES, RULE), (EARLY, LATE)))


def make_scores(plan):
    counts = defaultdict(int)
    rows = []
    profiles = [(0, 0), (1, 0), (1, 1)]
    with plan.open(encoding="utf-8-sig", newline="") as stream:
        slots = sorted(csv.DictReader(stream, delimiter=";"), key=lambda r: int(r["Номер пакета"]))
    if [int(r["Номер пакета"]) for r in slots] != list(range(1, 25)):
        raise ValueError("Expected slots 1 to 24.")
    for r in slots:
        form, order, before = r["Исполнение"], r["Порядок"], r["До сдачи"]
        cell = (form, order, before)
        if cell not in CELLS or {before, r["После сдачи"]} != {EARLY, LATE} or counts[cell] >= 3:
            raise ValueError(f"Unexpected assignment to cell {cell}.")
        k5, k6 = profiles[counts[cell]]
        counts[cell] += 1
        change = int(order == CASES and before == EARLY)
        rows.append(dict(kind="SYNTHETIC", slot=r["Номер пакета"], form=form,
                         order=order, before=before, K1=0, K2=0, K3=1,
                         K4_baseline=0, K4_shift=change, K5=k5, K6=k6, K7=0, K8=0))
    if set(counts) != CELLS or set(counts.values()) != {3}:
        raise ValueError("Expected exactly three slots in each of the eight cells.")
    return rows


def contrast(rows, k4_field):
    cells = defaultdict(list)
    for r in rows:
        score = r[k4_field] + sum(r[k] for k in ("K1", "K2", "K3", "K5", "K6", "K7", "K8"))
        cells[r["form"], r["order"], r["before"]].append(score)
    by_form = {}
    for form in FORMS:
        if any(len(cells[form, order, card]) != 3 for order, card in product((CASES, RULE), (EARLY, LATE))):
            by_form[form] = None
            continue
        differences = []
        for order in (CASES, RULE):
            early = Fraction(sum(cells[form, order, EARLY]), 3)
            late = Fraction(sum(cells[form, order, LATE]), 3)
            differences.append(early - late)
        by_form[form] = differences[0] - differences[1]
    overall = None if None in by_form.values() else (by_form["А"] + by_form["Б"]) / 2
    return by_form["А"], by_form["Б"], overall


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", type=Path, default=HERE.parents[1])
    parser.add_argument("--out-dir", type=Path, help="Write the synthetic fixture here.")
    args = parser.parse_args()
    rows = make_scores(args.project / PLAN)
    partial = [row for row in rows if (row["form"], row["order"], row["before"]) != ("А", CASES, EARLY)]
    checks = [
        ("baseline", rows, "K4_baseline", (0, 0, 0)),
        ("shift", rows, "K4_shift", (1, 1, 1)),
        ("lost cell A", partial, "K4_shift", (None, 1, None)),
        ("lost one slot", rows[1:], "K4_shift", (1, None, None)),
    ]
    for name, subset, field, expected in checks:
        result = contrast(subset, field)
        if result != expected:
            raise ValueError(f"{name}: {result} != {expected}")
        print(f"SYNTHETIC {name} (full score 0–8, A/B/mean):",
              " / ".join("NA" if value is None else str(value) for value in result))
    stream = StringIO(newline="")
    writer = csv.DictWriter(stream, rows[0].keys(), delimiter=";", lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    data = stream.getvalue().encode("utf-8-sig")
    if args.out_dir is None:
        if (HERE / "pilot_synthetic.csv").read_bytes() != data:
            raise ValueError("Synthetic fixture differs from the published CSV.")
    else:
        args.out_dir.mkdir(parents=True, exist_ok=True)
        (args.out_dir / "pilot_synthetic.csv").write_bytes(data)


if __name__ == "__main__":
    main()
