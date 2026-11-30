"""Reopen each file at each test, update inputs and measure the resulting FreeCAD BRep."""
import argparse
import csv
import hashlib
from pathlib import Path

import FreeCAD as App
import Part

ROOT = Path(__file__).resolve().parents[1]
STATES = [('I', 18, 10, .40), ('II', 20, 10, .40), ('III', 18, 12, .40),
          ('IV', 18, 10, .65), ('V', 20, 12, .65)]
FORMS = {'Заготовка': 'А', 'Эталон_А': 'А', 'Эталон_Б': 'Б',
         'К11': 'А', 'К24': 'Б', 'К37': 'А', 'К42': 'А', 'К53': 'А'}


def locate(name):
    if name == 'Заготовка':
        return ROOT / 'Занятие' / 'Участнику_по_назначению' / (name + '.FCStd')
    return ROOT / 'Проверка' / 'Корпуса' / (name + '.FCStd')


def measure(shape):
    cylinders = [f.Surface for f in shape.Faces if isinstance(f.Surface, Part.Cylinder)
                 and abs(f.Surface.Axis.z) > .9999 and abs(f.Surface.Center.y) < .004
                 and 16 < f.Surface.Radius < 25]
    centers = sorted({round(c.Center.x, 5) for c in cylinders})
    radii = {round(c.Radius, 5) for c in cylinders}
    floors = {round(f.CenterOfMass.z, 5) for f in shape.Faces
              if isinstance(f.Surface, Part.Plane) and abs(f.normalAt(0, 0).z) > .999999
              and -15 < f.CenterOfMass.z < -6 and f.Area > 400}
    if (len(centers), len(radii), len(floors)) != (2, 1, 1):
        raise ValueError('Unexpected working surfaces; inspect the BRep.')
    return centers[0], centers[1], radii.pop(), -floors.pop()


def rebuild(path, z, b, g):
    doc = App.openDocument(str(path))
    try:
        for cell, value in [('B3', str(z)), ('B4', f'{b} mm'), ('B5', f'{g} mm')]:
            doc.Params.set(cell, value)
        doc.recompute()
        shape = doc.Case.Shape
        if not shape.isValid() or len(shape.Solids) != 1:
            raise ValueError('Invalid housing: ' + path.name)
        return measure(shape)
    finally:
        App.closeDocument(doc.Name)


def main(output):
    rows = []
    for name, form in FORMS.items():
        path = locate(name)
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        for state, z, b, g in STATES:
            left, right, radius, depth = rebuild(path, z, b, g)
            span = round(right - left, 5)
            radial = round(radius - (z + 2), 5)
            end = round(depth + (g if form == 'А' else .40) - b, 5)
            errors = [abs(left + z), abs(right - z), abs(span-2*z), abs(radial-.20), abs(end-.10)]
            rows.append(dict(file=path.name, form=form, state=state, z=z, b_mm=b,
                             g_mm=g, left_x_mm=left, right_x_mm=right, a_mm=span, R_mm=radius,
                             h_mm=depth, radial_clearance_mm=radial, end_clearance_mm=end,
                             one_valid_solid=1, meets_geometry=int(max(errors) <= .02000001),
                             sha256=digest))
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open('w', encoding='utf-8-sig', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=rows[0], delimiter=';')
        writer.writeheader()
        writer.writerows(rows)
    print(f'{len(rows)} independently rebuilt states -> {output}', flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=ROOT/'build'/'measurements.csv')
    main(parser.parse_args().output)
