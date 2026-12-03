"""Verify measured probe sensitivity, or rebuild the two measurement tables with FreeCAD."""
import argparse
import csv
import hashlib
import sys
from decimal import Decimal as D
from itertools import combinations
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
CONTROLS = ROOT / "Проверка" / "Корпуса"
GRID = tuple(D(n) / 100 for n in range(40, 66))
MID = D("0.525")
PROBES = sorted((*GRID, MID))
TOL = D("0.00001")  # numerical agreement of geometric outputs (mm)
TAU = D("0.02")  # teaching tolerance on each signed clearance (mm)
MAIN = ("Эталон_А", "К53", "К71")
ADDITIONAL = ("К11", "К37")
TRANSFER = {
    "II": (20, 10, D("0.40")),
    "III": (18, 12, D("0.40")),
    "IV": (18, 10, D("0.65")),
    "extra": (18, 10, D("0.50")),
}
FIELDS = "model z b_mm g_mm left_x_mm right_x_mm R_mm h_left_mm h_right_mm c_mm one_valid_solid source_sha256".split()
METRICS = tuple(FIELDS[4:10])


def model_path(name):
    folder = ROOT / "extension" if name == "К71" else CONTROLS
    return folder / (name + ".FCStd")


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def rows(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f, delimiter=";"))


def indexed(data, key):
    index = {key(row): row for row in data}
    if len(index) != len(data):
        raise ValueError("Duplicate measurement key")
    return index


def near(actual, target, key):
    if abs(D(actual) - D(target)) > TOL:
        raise ValueError(f"{key}: {actual} != {target}")


def separation(values):
    return min(abs(a-b) for a, b in combinations(values, 2))


def analytical(g):
    x = g - D("0.40")
    ref = D("0.10")
    catalogue = D("0.40") if g < MID else D("0.65")
    return (ref, ref-x, ref+g-catalogue)


def verify(directory):
    main = indexed(rows(directory / "measurements.csv"), lambda r: (r["model"], D(r["g_mm"])))
    transfer = indexed(rows(directory / "transfer.csv"), lambda r: (r["model"], r["state"]))
    if set(main) != {(m, g) for m in MAIN for g in PROBES}:
        raise ValueError("Expected three main housings at 26 grid points and the switching point")
    if set(transfer) != {(m, s) for m in ADDITIONAL for s in TRANSFER}:
        raise ValueError("Expected two additional housings at four states")
    hashes = {m: digest(model_path(m)) for m in (*MAIN, *ADDITIONAL)}
    for r in [*main.values(), *transfer.values()]:
        key = r["model"], r["z"], r["b_mm"], r["g_mm"]
        if hashes[r["model"]] != r["source_sha256"] or r["one_valid_solid"] != "1":
            raise ValueError(f"{key}: different source CAD or invalid solid")
        near(r["h_left_mm"], r["h_right_mm"], key)
        for h in ("h_left_mm", "h_right_mm"):
            near(D(r[h])+D(r["g_mm"])-D(r["b_mm"]), r["c_mm"], key)

    gaps = {}
    for g in PROBES:
        clearances = []
        for m, expected in zip(MAIN, analytical(g)):
            r = main[m, g]
            if int(r["z"]) != 18 or D(r["b_mm"]) != 10:
                raise ValueError(f"Unexpected inputs: {m}, {g}")
            for field, target in (("left_x_mm", "-18"), ("right_x_mm", "18"), ("R_mm", "20.2"), ("c_mm", expected)):
                near(r[field], target, (m, g, field))
            clearances.append(D(r["c_mm"]))
        gaps[g] = separation(clearances)

    original = rows(ROOT / "probe-choice" / "measurements.csv")
    if len(original) != 12:
        raise ValueError("Expected the 12 archived probe measurements")
    for old in original:
        new = main[old["model"], D(old["g_mm"])]
        for field in METRICS:
            near(new[field], old[field], (old["model"],old["g_mm"],field))
        if new["source_sha256"] != old["source_sha256"]:
            raise ValueError("Different source from the four-point calibration")

    archive = indexed(rows(ROOT / "Проверка" / "Проверка_корпусов.csv"), lambda r: (Path(r["file"]).stem, r["state"]))
    for (m, state), r in transfer.items():
        if (int(r["z"]), D(r["b_mm"]), D(r["g_mm"])) != TRANSFER[state]:
            raise ValueError(f"Different transfer inputs: {m}, {state}")
        if state != "extra":
            old = archive[m, state]
            for field, other in (("left_x_mm", "left_x_mm"), ("right_x_mm","right_x_mm"), ("R_mm","R_mm"),
                                 ("h_left_mm","h_mm"), ("h_right_mm","h_mm"), ("c_mm","end_clearance_mm")):
                near(r[field], old[other], (m, state, field))
            if r["source_sha256"] != old["sha256"]:
                raise ValueError(f"Different transfer source: {m}")
    for m, q5, q6, extra in (("К11", True, False, "0.20"), ("К37", True, True, "0.10")):
        for state, passes, h_target in (("III",q5,"11.70"), ("IV",q6,"9.45")):
            r = transfer[m,state]
            ok = abs(D(r["c_mm"])-D("0.10")) <= TAU and all(abs(D(r[h])-D(h_target)) <= TAU for h in ("h_left_mm","h_right_mm"))
            if ok != passes:
                raise ValueError(f"Different technical score: {m}, {state}")
        near(transfer[m,"extra"]["c_mm"], extra, (m,"extra"))
    best = max(gaps[g] for g in GRID)
    where = [g for g in GRID if gaps[g] == best]
    if where != [D("0.52")] or best != D("0.12") or gaps[MID] != 0:
        raise ValueError("Unexpected optimum or switching-point result")
    print(f"81 main rebuilds, 8 transfer rebuilds. Best of 26 grid points: {where[0]} mm; D = {best} mm.")
    for g in (D("0.50"), D("0.52"), MID):
        print(g, *(main[m,g]["c_mm"] for m in MAIN), "D =", gaps[g])
    print(sum(gaps[g] > 2*TAU for g in GRID), "of 26 grid points separate all three intervals.")
    print("Technical tests K5/K6: K11=1/0; K37=1/1.")


def rebuild(directory):
    sys.path.insert(0, str(ROOT / "extension"))
    from measure_catalog import measure
    directory.mkdir(parents=True, exist_ok=True)
    if any((directory / name).exists() for name in ("measurements.csv", "transfer.csv")):
        raise FileExistsError("Choose a directory without either output table")
    main = [(m, "", 18, 10, g) for g in PROBES for m in MAIN]
    transfer = [(m, s, *inputs) for m in ADDITIONAL for s, inputs in TRANSFER.items()]
    hashes = {m: digest(model_path(m)) for m in (*MAIN,*ADDITIONAL)}
    for name, with_state, inputs in (("measurements.csv", False, main), ("transfer.csv", True, transfer)):
        data = []
        for m, state, z, b, g in inputs:
            x1, x2, r, h, hr = measure(model_path(m), z, b, g)
            clearance = D(str(h)) + g - b
            entry = [m, z, f"{b:.2f}", f"{g:.3f}", *(f"{v:.6f}" for v in (x1,x2,r,h,hr,clearance)), 1, hashes[m]]
            data.append(([state] if with_state else []) + entry)
        with (directory / name).open("w", encoding="utf-8-sig", newline="") as stream:
            writer = csv.writer(stream, delimiter=";", lineterminator="\n")
            writer.writerow((["state"] if with_state else []) + FIELDS)
            writer.writerows(data)
    verify(directory)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rebuild", type=Path, metavar="DIR", help="remeasure in FreeCAD and verify new tables")
    args = parser.parse_args()
    if args.rebuild:
        rebuild(args.rebuild)
    else:
        verify(HERE)
