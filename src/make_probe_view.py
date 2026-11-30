"""Build a completely offline HTML view of the exact pair coverage report."""
import csv
import json
from pathlib import Path
root = Path(__file__).resolve().parents[1]
depth = {}
with (root/'Проверка'/'Проверка_корпусов.csv').open(encoding='utf-8-sig') as f:
    for row in csv.DictReader(f, delimiter=';'):
        name = Path(row['file']).stem
        depth.setdefault(name, {})[row['state']] = float(row['h_mm'])
result = json.loads((root/'data/probe-sets.json').read_text(encoding='utf-8'))
source = Path(__file__).with_name('probe_view.html').read_text(encoding='utf-8')
data = json.dumps(dict(result=result, depth=depth), ensure_ascii=False)
(root/'Просмотр'/'Выбор_проверок.html').write_text(source.replace('__DATA__',data), encoding='utf-8')
