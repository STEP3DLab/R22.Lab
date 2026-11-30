"""Verify all published file hashes, compare a locally reproduced CAD CSV and rerun test selection."""
import argparse
import csv
import hashlib
import json
from decimal import Decimal
from pathlib import Path
from select_probes import ROOT, load_rows, select


def read_table(path):
    with path.open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f, delimiter=';'))


def verify(measured=None):
    catalog = ROOT/'CHECKSUMS.sha256'
    for line in catalog.read_text(encoding='utf-8').splitlines():
        digest, name = line.split('  ', 1)
        actual = hashlib.sha256((ROOT/name).read_bytes()).hexdigest()
        if actual != digest:
            raise ValueError('File hash differs: '+name)
    archived = ROOT/'Проверка'/'Проверка_корпусов.csv'
    rows = read_table(archived)
    if len(rows)!=40 or len({(r['file'],r['state']) for r in rows})!=40:
        raise ValueError('Expected 8 files × 5 distinct states')
    for row in rows:
        directory = (ROOT/'Занятие'/'Участнику_по_назначению' if row['file']=='Заготовка.FCStd'
                     else ROOT/'Проверка'/'Корпуса')
        if hashlib.sha256((directory/row['file']).read_bytes()).hexdigest()!=row['sha256']:
            raise ValueError('CAD source differs: '+row['file'])
    if measured is not None and read_table(measured)!=rows:
        raise ValueError('Rebuilt measurements differ from the archived table')
    computed=select(load_rows(archived), Decimal('.02'))
    expected=json.loads((ROOT/'data/probe-sets.json').read_text(encoding='utf-8'))
    if computed!=expected:
        raise ValueError('Recomputed set of tests differs')
    contact=read_table(ROOT/'data/contact.csv')
    if len(contact)!=2 or any(abs(float(r['signed_section_gap_mm']) -
        (float(r['lid_lower_mm'])-float(r['gear_top_mm'])))>1e-7 for r in contact):
        raise ValueError('Section height mismatch')
    print('Проверка пройдена. 40 перестроений, 5 классов, 10 пар. Минимальные наборы:',
          computed['minimum_all'])


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--measurements',type=Path)
    verify(parser.parse_args().measurements)
