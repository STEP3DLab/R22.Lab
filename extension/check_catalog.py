"""Check the 14 archived (or newly measured) rows against the CAD files and original controls."""
import argparse
import csv
import hashlib
from math import isclose
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
REFERENCE = ROOT/'Проверка'/'Корпуса'/'Эталон_А.FCStd'
PREVIOUS = ROOT/'Проверка'/'Проверка_корпусов.csv'
STATES = {
    'I': (18, 10, .40), 'II': (20, 10, .40), 'III': (18, 12, .40),
    'IV': (18, 10, .65), 'V': (20, 12, .65), 'VI': (18, 10, .50),
    'VII': (18, 10, .55),
}
METRICS = ('left_x_mm', 'right_x_mm', 'a_mm', 'R_mm', 'h_mm', 'h_right_mm',
           'radial_clearance_mm', 'end_clearance_mm')


def rows(path):
    with path.open(encoding='utf-8-sig', newline='') as source:
        return list(csv.DictReader(source, delimiter=';'))


def close(value, other, label):
    if not isclose(float(value), float(other), abs_tol=1e-5, rel_tol=0):
        raise ValueError(f'{label}: {value} != {other}')


def indexed(source):
    records = rows(source)
    found = {(row['model'], row['state']): row for row in records}
    wanted = {(model, state) for model in ('Эталон_А', 'К71') for state in STATES}
    if len(records) != len(wanted) or set(found) != wanted:
        raise ValueError(f'{source}: expected exactly seven states for each of two models.')
    return found


def verify(source, control):
    published = indexed(HERE/'measurements.csv')
    actual = indexed(source)
    previous = {r['state']: r for r in rows(PREVIOUS) if r['file'] == REFERENCE.name}
    if set(previous) != set(('I', 'II', 'III', 'IV', 'V')):
        raise ValueError('Reference rows of the original release are incomplete.')
    cad = {'Эталон_А': REFERENCE, 'К71': control}
    hashes = {model: hashlib.sha256(path.read_bytes()).hexdigest() for model, path in cad.items()}
    for (model, state), row in actual.items():
        if row['sha256'] != hashes[model] or row['one_valid_solid'] != '1' or row['form'] != 'А':
            raise ValueError(f'{model} / {state}: file hash, validity or form differs.')
        for col, value in zip(('z', 'b_mm', 'g_mm'), STATES[state]):
            close(row[col], value, f'{model} / {state} / {col}')
        for metric in METRICS:
            close(row[metric], published[model,state][metric], f'{model} / {state} / {metric}')
        if state in previous:
            for metric in METRICS:
                old_metric = 'h_mm' if metric == 'h_right_mm' else metric
                close(row[metric], previous[state][old_metric], f'Baseline {model} / {state} / {metric}')
        expected = .10
        if model == 'К71' and state in ('VI', 'VII'):
            expected = .20 if state == 'VI' else .0
        close(row['end_clearance_mm'], expected, f'{model} / {state} / axial clearance')
        expected_pass = '1' if abs(expected-.10) <= .020000001 else '0'
        if row['meets_geometry'] != expected_pass:
            raise ValueError(f'{model} / {state}: incorrect acceptance flag.')
    print('14 состояний проверены. В I–V обе модели совпали с исходным эталоном. '
          'В VI и VII зазор К71 составляет 0,20 и 0,00 мм.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--csv', type=Path, default=HERE/'measurements.csv')
    parser.add_argument('--control', type=Path, default=HERE/'К71.FCStd')
    args = parser.parse_args()
    verify(args.csv, args.control)
