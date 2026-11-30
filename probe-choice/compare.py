"""Find the closest pair of signed clearances for each measured gasket thickness."""
import argparse
import csv
from decimal import Decimal
from itertools import combinations
from pathlib import Path


def separations(path):
    by_gasket = {}
    with path.open(encoding='utf-8-sig', newline='') as stream:
        for row in csv.DictReader(stream, delimiter=';'):
            if row['one_valid_solid'] != '1' or Decimal(row['h_left_mm']) != Decimal(row['h_right_mm']):
                raise ValueError('Invalid solid or inconsistent depths')
            values = by_gasket.setdefault(Decimal(row['g_mm']), {})
            if row['model'] in values:
                raise ValueError('Duplicate model for this thickness')
            values[row['model']] = Decimal(row['c_mm'])
    for thickness, values in sorted(by_gasket.items()):
        if values.keys() != {'Эталон_А', 'К53', 'К71'}:
            raise ValueError('Expected one result for each of the three models')
        closest = min(abs(a-b) for a, b in combinations(values.values(), 2))
        yield thickness, values, closest


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('csv', type=Path, nargs='?', default=Path(__file__).with_name('measurements.csv'))
    print('g_mm;reference_mm;K53_mm;K71_mm;min_pair_gap_mm;separated_at_tau_0.02')
    for g, values, gap in separations(parser.parse_args().csv):
        print(f'{g:.2f};{values["Эталон_А"]:.2f};{values["К53"]:.2f};'
              f'{values["К71"]:.2f};{gap:.2f};{int(gap > Decimal("0.04"))}')
