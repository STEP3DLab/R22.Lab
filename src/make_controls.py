"""Build two intentional control models from the editable reference. Run with FreeCAD's Python."""
from pathlib import Path
import tempfile
from zipfile import ZipFile, ZIP_DEFLATED
import FreeCAD as App

root = Path(__file__).resolve().parents[1]
cases = root / 'Проверка' / 'Корпуса'
formulas = {
    'К42': '9.70 mm',
    'К53': '=B4+B8-B5+(B4-10 mm)/8-(B5-0.40 mm)',
}
for code, formula in formulas.items():
    doc = App.openDocument(str(cases / 'Эталон_А.FCStd'))
    doc.Params.set('B12', formula)
    doc.Label = 'Контрольный корпус ' + code
    doc.recompute()
    if not doc.Case.Shape.isValid():
        raise ValueError(code)
    with tempfile.TemporaryDirectory() as directory:
        out = Path(directory) / (code + '.FCStd')
        doc.saveAs(str(out))
        App.closeDocument(doc.Name)
        # Headless FreeCAD omits the GUI state. The tree uses the exact same object names.
        with ZipFile(cases / 'Эталон_А.FCStd') as ref, ZipFile(out, 'a') as dest:
            if 'GuiDocument.xml' not in dest.namelist():
                dest.writestr('GuiDocument.xml', ref.read('GuiDocument.xml'), compress_type=ZIP_DEFLATED)
        (cases / out.name).write_bytes(out.read_bytes())
