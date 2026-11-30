"""Find all smallest test sets distinguishing the observed CAD behaviours. Standard library only."""
import argparse
import csv
import itertools
import json
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
METRICS = ('a_mm', 'R_mm', 'h_mm')
STATES = ('I', 'II', 'III', 'IV', 'V')


def load_rows(path):
    with path.open(encoding='utf-8-sig', newline='') as f:
        rows = list(csv.DictReader(f, delimiter=';'))
    cases = {}
    for row in rows:
        name = Path(row['file']).stem
        state = row['state']
        observed = cases.setdefault(name, {})
        if state in observed or row['one_valid_solid'] != '1':
            raise ValueError(f'Duplicate state or invalid solid: {name}, {state}')
        observed[state] = tuple(Decimal(row[col]) for col in METRICS)
    if not cases or any(set(obs) != set(STATES) for obs in cases.values()):
        raise ValueError('Expected one complete record per case and state')
    return cases


def select(cases, tolerance):
    if tolerance < 0:
        raise ValueError('Tolerance must be nonnegative')
    nominal = tuple(map(Decimal, ('36', '20.20', '9.70')))
    groups = {}
    excluded = []
    for name, obs in cases.items():
        if any(abs(x-y) > tolerance for x, y in zip(obs['I'], nominal)):
            excluded.append(name)
            continue
        # Exactly equal signatures at the precision stored in the CSV form one class.
        signature = tuple(obs[s] for s in STATES)
        groups.setdefault(signature, []).append(name)
    signatures = list(groups)
    pairs = set(itertools.combinations(range(len(signatures)), 2))
    coverage = {}
    for j, state in enumerate(STATES[1:], start=1):
        coverage[state] = {pair for pair in pairs if any(abs(x-y) > 2*tolerance
            for x, y in zip(signatures[pair[0]][j], signatures[pair[1]][j]))}

    def minimum(allowed):
        for count in range(len(allowed)+1):
            results = [list(trial) for trial in itertools.combinations(allowed, count)
                       if set().union(*(coverage[s] for s in trial)) == pairs]
            if results:
                return results
        return []

    return dict(tolerance_mm=str(tolerance), excluded=excluded, classes=list(groups.values()),
                class_pairs=len(pairs), pair_counts={s: len(p) for s, p in coverage.items()},
                covered_pairs={s: sorted(list(pair) for pair in p) for s, p in coverage.items()},
                minimum_single_factor=minimum(STATES[1:4]), minimum_all=minimum(STATES[1:]))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--measurements', type=Path, default=ROOT/'Проверка'/'Проверка_корпусов.csv')
    parser.add_argument('--tolerance', type=Decimal, default=Decimal('0.02'))
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    data = json.dumps(select(load_rows(args.measurements), args.tolerance), ensure_ascii=False, indent=2)+'\n'
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(data, encoding='utf-8')
    else:
        print(data, end='')


if __name__ == '__main__':
    main()
