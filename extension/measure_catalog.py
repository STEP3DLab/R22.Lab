"""Build the editable catalogue control or repeat the geometric measurements in FreeCAD."""
import argparse
import csv
import hashlib
import shutil
import tempfile
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

import FreeCAD as App
import Part

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
REFERENCE = ROOT / 'Проверка' / 'Корпуса' / 'Эталон_А.FCStd'
CONTROL = HERE / 'К71.FCStd'
PUBLISHED_CSV = HERE / 'measurements.csv'
FORMULA = '=B4+B8-(B5 < 0.525 mm ? 0.40 mm : 0.65 mm)'
STATES = (
    ('I', 18, 10, .40), ('II', 20, 10, .40), ('III', 18, 12, .40),
    ('IV', 18, 10, .65), ('V', 20, 12, .65), ('VI', 18, 10, .50),
    ('VII', 18, 10, .55),
)
TOLERANCE = .02  # Digital acceptance threshold in millimetres.


def build_control(output):
    """Generate a new editable copy while preserving the reference GUI tree state."""
    if output.exists():
        raise FileExistsError(f'Choose a new output path: {output}')
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        model = Path(tmp) / 'К71.FCStd'
        doc = App.openDocument(str(REFERENCE))
        try:
            doc.Params.set('B12', FORMULA)
            doc.Label = 'Контрольный корпус К71'
            doc.recompute()
            check_solid(doc.Case.Shape)
            doc.saveAs(str(model))
        finally:
            App.closeDocument(doc.Name)
        with ZipFile(REFERENCE) as source, ZipFile(model, 'a') as target:
            if 'GuiDocument.xml' not in target.namelist():
                target.writestr('GuiDocument.xml', source.read('GuiDocument.xml'),
                                compress_type=ZIP_DEFLATED)
        shutil.copyfile(model, output)


def check_solid(shape):
    if shape.isNull() or not shape.isValid() or len(shape.Solids) != 1:
        raise ValueError('The housing must be one valid solid.')


def surfaces(shape):
    """Identify the axes and radius of the machined bores, and the mounting plane."""
    cylinders = []
    reference_planes = []
    for face in shape.Faces:
        surface = face.Surface
        if isinstance(surface, Part.Cylinder):
            if (abs(surface.Axis.z) > .9999 and abs(surface.Center.y) < .004
                    and 16 < surface.Radius < 25):
                cylinders.append(surface)
        elif isinstance(surface, Part.Plane):
            z = face.CenterOfMass.z
            if abs(z) < .005 and abs(face.normalAt(0, 0).z) > .99999 and face.Area > 60:
                reference_planes.append(round(z, 6))
    axes = sorted({round(c.Center.x, 6) for c in cylinders})
    radii = {round(c.Radius, 6) for c in cylinders}
    planes = set(reference_planes)
    if len(axes) != 2 or len(radii) != 1 or len(planes) != 1:
        raise ValueError('Inspect the working cylinders and mounting plane in the BRep.')
    return axes[0], axes[1], radii.pop(), planes.pop()


def pocket_depth(shape, center_x, reference_z):
    """Use a line 10 mm off the shaft centre: its top solid endpoint is the pocket floor."""
    gauge = Part.makeLine(App.Vector(center_x, 10, -40), App.Vector(center_x, 10, 5))
    intervals = shape.common(gauge).Edges
    if len(intervals) != 1:
        raise ValueError('A depth gauge must intersect one continuous solid interval.')
    floor_z = max(v.Point.z for v in intervals[0].Vertexes)
    return round(reference_z - floor_z, 6)


def measure(path, teeth, width, gasket):
    doc = App.openDocument(str(path))
    try:
        doc.Params.set('B3', str(teeth))
        doc.Params.set('B4', f'{width} mm')
        doc.Params.set('B5', f'{gasket} mm')
        doc.recompute()
        shape = doc.Case.Shape
        check_solid(shape)
        left, right, radius, reference_z = surfaces(shape)
        left_depth = pocket_depth(shape, left, reference_z)
        right_depth = pocket_depth(shape, right, reference_z)
        if abs(left_depth - right_depth) > 1e-5:
            raise ValueError('Depths of the two pockets disagree.')
        return left, right, radius, left_depth, right_depth
    finally:
        App.closeDocument(doc.Name)


def measure_all(control, output):
    if output.resolve() in (PUBLISHED_CSV, REFERENCE, CONTROL, control.resolve()):
        raise ValueError('Choose a separate output CSV in a working directory.')
    measurements = []
    for name, path in [('Эталон_А', REFERENCE), ('К71', control)]:
        sha = hashlib.sha256(path.read_bytes()).hexdigest()
        for state, z, b, g in STATES:
            left, right, radius, h, h_right = measure(path, z, b, g)
            span = round(right-left, 6)
            radial_gap = round(radius - (z+2), 6)  # Module is 2 mm for this gear pair.
            end_gap = round(h + g - b, 6)  # Form A rests on the compressed gasket.
            errors = (left+z, right-z, span-2*z, radial_gap-.20, end_gap-.10)
            measurements.append(dict(model=name, form='А', state=state, z=z, b_mm=b,
                g_mm=g, left_x_mm=left, right_x_mm=right, a_mm=span, R_mm=radius,
                h_mm=h, h_right_mm=h_right, radial_clearance_mm=radial_gap,
                end_clearance_mm=end_gap, one_valid_solid=1,
                meets_geometry=int(max(map(abs, errors)) <= TOLERANCE + 1e-9), sha256=sha))
        if hashlib.sha256(path.read_bytes()).hexdigest() != sha:
            raise RuntimeError(f'Input file changed during measurement: {path}')
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open('w', encoding='utf-8-sig', newline='') as out:
        writer = csv.DictWriter(out, fieldnames=measurements[0], delimiter=';')
        writer.writeheader()
        writer.writerows(measurements)
    print(f'{len(measurements)} independent BRep rebuilds written to {output}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='action', required=True)
    build = sub.add_parser('build', help='Generate a separate editable control model.')
    build.add_argument('--output', type=Path, required=True)
    run = sub.add_parser('measure', help='Reopen both models independently at each input state.')
    run.add_argument('--control', type=Path, default=CONTROL)
    run.add_argument('--output', type=Path, default=ROOT/'build'/'catalog-measurements.csv')
    args = parser.parse_args()
    if args.action == 'build':
        build_control(args.output.resolve())
    else:
        measure_all(args.control.resolve(), args.output.resolve())


if __name__ == '__main__':
    main()
