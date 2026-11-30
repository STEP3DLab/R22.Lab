"""Use OCCT on the gear and cover solids to check geometry and create a nominal cutaway."""
import argparse
import csv
import gzip
import json
from pathlib import Path
import shutil

import FreeCAD as App
import Part
import MeshPart

from measure_cad import ROOT, locate, rebuild

V = App.Vector


def moved(shape, dz):
    result = shape.copy()
    result.translate(V(0, 0, dz))
    return result


def axial_interval(shape, x=-6., y=0.):
    line = Part.makeLine(V(x, y, -30), V(x, y, 35))
    edges = shape.common(line).Edges
    if len(edges) != 1:
        raise ValueError(f'Axial section at x={x}, y={y} has {len(edges)} intervals')
    return sorted(round(v.Point.z, 7) for v in edges[0].Vertexes)


def run(out):
    out.mkdir(parents=True, exist_ok=True)
    doc = App.openDocument(str(ROOT/'Сборки'/'Насос_А_сборка.FCStd'))
    try:
        base_gear = doc.driver.Shape
        base_cover = doc.cover.Shape
        rows = []
        for name in ('Эталон_А', 'К53'):
            *_, depth = rebuild(locate(name), 18, 10, .65)
            # Seat the bottom of the gear in the measured bore; locate the lid by gasket height.
            gear = moved(base_gear, -depth - base_gear.BoundBox.ZMin)
            cover = moved(base_cover, .65 - base_cover.BoundBox.ZMin)
            distance = gear.distToShape(cover)[0]
            overlap = gear.common(cover)
            zgear = axial_interval(gear)
            zlid = axial_interval(cover)
            rows.append(dict(model=name, state='IV', x_mm=-6, y_mm=0,
                             gear_bottom_mm=zgear[0], gear_top_mm=zgear[1],
                             lid_lower_mm=zlid[0], lid_upper_mm=zlid[1],
                             signed_section_gap_mm=round(zlid[0]-zgear[1],7),
                             minimum_solid_distance_mm=round(distance,7),
                             common_volume_mm3=round(overlap.Volume,6)))
        with (out/'contact.csv').open('w', encoding='utf-8-sig', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=rows[0], delimiter=';')
            writer.writeheader()
            writer.writerows(rows)

        meshes = out/'mesh'
        meshes.mkdir(exist_ok=True)
        cut = App.newDocument('Cutaway')
        front = Part.makeBox(160, 96, 45, V(-80,-81,-12))
        window = Part.makeBox(160, 84.5, 50, V(-80,-100,-12.5))
        names = []
        for item in doc.Objects:
            key = item.Name
            shape = item.Shape.copy()
            if key in ('cover','seal'):
                shape = shape.cut(front)
            elif key == 'body':
                shape = shape.cut(window)
            elif key in ('screw0','screw1','union_front'):
                continue
            if shape.isNull() or not shape.isValid():
                raise ValueError(key)
            obj = cut.addObject('Part::Feature', key)
            obj.Label = item.Label
            obj.Shape = shape
            mesh = MeshPart.meshFromShape(Shape=shape, LinearDeflection=.055,
                                          AngularDeflection=.12, Relative=False)
            mesh.write(str(meshes/(key+'.stl')))
            names.append(key)
        cut.recompute()
        import Import
        step = out/'nominal-section.step'
        Import.export(cut.Objects, str(step))
        with step.open('rb') as source, gzip.open(str(step)+'.gz','wb') as dest:
            shutil.copyfileobj(source, dest)
        App.closeDocument(cut.Name)
        (out/'parts.json').write_text(json.dumps(names),encoding='utf-8')
        print(rows, flush=True)
    finally:
        App.closeDocument(doc.Name)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=ROOT/'build'/'section')
    run(parser.parse_args().out)
