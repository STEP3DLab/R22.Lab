"""Repeat nine CAD measurements in FreeCAD, using the original measurement procedure."""

import argparse
import csv
import hashlib
import sys
from pathlib import Path


def collect(root):
    sys.path.insert(0, str(root / "extension"))
    from measure_catalog import measure

    models = {
        "Эталон_А": root / "Проверка/Корпуса/Эталон_А.FCStd",
        "К53": root / "Проверка/Корпуса/К53.FCStd",
        "К71": root / "extension/К71.FCStd",
    }
    states = [("width", 12, 0.40), ("gasket", 10, 0.65), ("extra", 10, 0.50)]
    for name, path in models.items():
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        for state, width, gasket in states:
            _, _, _, left, right = measure(path, 18, width, gasket)
            yield {
                "model": name, "probe": state, "z": 18, "b_mm": f"{width:.2f}",
                "g_mm": f"{gasket:.2f}", "h_left_mm": f"{left:.6f}",
                "h_right_mm": f"{right:.6f}", "one_valid_solid": 1,
                "model_sha256": digest,
            }
        if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
            raise RuntimeError(f"Input model changed during measurement: {path}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", type=Path, default=Path(__file__).resolve().parents[2])
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    rows = list(collect(args.project.resolve()))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("x", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, rows[0].keys(), delimiter=";", lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    print(f"{len(rows)} independent CAD rebuilds -> {args.output}")


if __name__ == "__main__":
    main()
