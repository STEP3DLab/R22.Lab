"""Enumerate the specified explanation profiles and three CAD controls for housing A."""

import argparse
import csv
from decimal import Decimal
from io import StringIO
from itertools import product
from pathlib import Path

HERE = Path(__file__).resolve().parent
TARGET = Decimal("0.10")
TOLERANCE = Decimal("0.02")
MODELS = ("Эталон_А", "К53", "К71")
STATES = {"width": ("12.00", "0.40"), "gasket": ("10.00", "0.65"),
          "extra": ("10.00", "0.50")}
NA = "NA"


def load_measurements(path):
    probes = {}
    with path.open(encoding="utf-8-sig", newline="") as stream:
        for row in csv.DictReader(stream, delimiter=";"):
            key = (row["model"], row["probe"])
            width, gasket = Decimal(row["b_mm"]), Decimal(row["g_mm"])
            if key in probes or row["model"] not in MODELS or row["probe"] not in STATES:
                raise ValueError(f"Unexpected or repeated measurement: {key}")
            if (width, gasket) != tuple(map(Decimal, STATES[row["probe"]])) or row["z"] != "18":
                raise ValueError(f"Unexpected parameters: {key}")
            if row["one_valid_solid"] != "1":
                raise ValueError(f"Invalid control body: {key}")
            depths = [Decimal(row[column]) for column in ("h_left_mm", "h_right_mm")]
            gaps = [depth + gasket - width for depth in depths]
            probes[key] = depths, gaps
    if set(probes) != set(product(MODELS, STATES)):
        raise ValueError("The nine expected measurements are required.")
    return probes


def within(value, target):
    return abs(value - target) <= TOLERANCE


def classify(model, measurements):
    _, width_gaps = measurements[model, "width"]
    gasket_depths, gasket_gaps = measurements[model, "gasket"]
    _, extra_gaps = measurements[model, "extra"]
    if extra_gaps[0] != extra_gaps[1]:
        raise ValueError("A single extra-probe value requires equal gaps in both bores.")
    k5 = int(all(within(gap, TARGET) for gap in width_gaps))
    k6 = int(all(within(gap, TARGET) for gap in gasket_gaps)
             and all(within(depth, Decimal("9.45")) for depth in gasket_depths))
    return k5, k6, f"{extra_gaps[0]:.2f}"


def record(kind, model, k3, k4, k5, k6, extra):
    scores = (k3, k4, k5, k6)
    total = NA if NA in scores else sum(scores)
    return dict(kind=kind, model=model, K3=k3, K4=k4, K5=k5, K6=k6, T=total,
                c_extra_mm=extra)


def build_tables(measurements):
    scores = {model: classify(model, measurements) for model in MODELS}
    scenarios = [record("synthetic", model, k3, k4, *scores[model])
                 for k3, k4 in product((0, 1), repeat=2) for model in MODELS]
    missing = [record("explanation_missing", "К71", NA, NA, *scores["К71"]),
               record("file_missing", NA, 1, 1, NA, NA, NA)]
    return {"scenarios.csv": scenarios, "missing_examples.csv": missing}


def encoded_table(rows):
    stream = StringIO(newline="")
    writer = csv.DictWriter(stream, rows[0].keys(), delimiter=";", lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return stream.getvalue().encode("utf-8-sig")


def summarize(rows):
    totals = {r["T"] for r in rows}
    profiles = [tuple(r[k] for k in ("K3", "K4", "K5", "K6")) for r in rows]
    refined = {(profile, r["c_extra_mm"]) for profile, r in zip(profiles, rows)}
    return (f"{len(rows)} synthetic scenarios; {len(totals)} totals; "
            f"{len(set(profiles))} score profiles; {len(refined)} profiles with extra clearance")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--inputs", type=Path, default=HERE / "measurements.csv")
    parser.add_argument("--out-dir", type=Path,
                        help="Write generated CSVs here. By default compare with published CSVs.")
    args = parser.parse_args()
    tables = build_tables(load_measurements(args.inputs))
    for filename, rows in tables.items():
        data = encoded_table(rows)
        if args.out_dir is None:
            if (HERE / filename).read_bytes() != data:
                raise ValueError(f"Published table differs: {filename}")
        else:
            args.out_dir.mkdir(parents=True, exist_ok=True)
            (args.out_dir / filename).write_bytes(data)
    rows = tables["scenarios.csv"]
    print("Full enumeration:", summarize(rows))
    restricted = [r for r in rows if (r["K3"], r["K4"]) != (0, 1)]
    print("If K4=1 requires K3=1:", summarize(restricted))
    print(f'{len(tables["missing_examples.csv"])} separate missing-data examples')


if __name__ == "__main__":
    main()
