"""Reopen three editable housings at four gasket thicknesses and measure both bores."""
import argparse
import csv
import hashlib
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT / 'extension'))
from measure_catalog import measure

MODELS = {
    'Эталон_А': ROOT / 'Проверка' / 'Корпуса' / 'Эталон_А.FCStd',
    'К53': ROOT / 'Проверка' / 'Корпуса' / 'К53.FCStd',
    'К71': ROOT / 'extension' / 'К71.FCStd',
}
GASKETS = (0.40, 0.50, 0.55, 0.65)


def collect():
    rows = []
    for name, path in MODELS.items():
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        for gasket in GASKETS:
            left, right, radius, depth, other_depth = measure(path, 18, 10, gasket)
            if abs((right-left) - 36) > 0.00001 or abs(radius - 20.20) > 0.00001:
                raise ValueError(f'Carried dimensions changed in {name} at g={gasket}')
            rows.append({
                'model': name, 'z': 18, 'b_mm': '10.00', 'g_mm': f'{gasket:.2f}',
                'left_x_mm': f'{left:.6f}', 'right_x_mm': f'{right:.6f}',
                'R_mm': f'{radius:.6f}', 'h_left_mm': f'{depth:.6f}',
                'h_right_mm': f'{other_depth:.6f}',
                'c_mm': f'{depth + gasket - 10:.6f}', 'one_valid_solid': 1,
                'source_sha256': digest,
            })
        if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
            raise RuntimeError(f'Input changed: {path}')
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, help='New verification CSV',
                        default=ROOT / 'build' / 'three-housings.csv')
    output = parser.parse_args().out.resolve()
    if output == HERE / 'measurements.csv' or output in MODELS.values():
        parser.error('Choose a separate verification file.')
    rows = collect()
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open('w', encoding='utf-8-sig', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0], delimiter=';')
        writer.writeheader()
        writer.writerows(rows)
    print(f'{len(rows)} BRep rebuilds: {output}')


if __name__ == '__main__':
    main()
