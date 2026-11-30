import os
from pathlib import Path
import FreeCAD as A,FreeCADGui as G
from PySide2 import QtWidgets
root=(Path(__file__).resolve().parents[1] / "build" / "generation");src=root/'work/finalmodels/Заготовка.FCStd';dst=root/'work/adjusted/Заготовка.FCStd';dst.parent.mkdir(exist_ok=True)
app=QtWidgets.QApplication.instance() or QtWidgets.QApplication([]);G.showMainWindow()
for w in G.getMainWindow().findChildren(QtWidgets.QOpenGLWidget):w.hide()
d=A.openDocument(str(src))
for row,value in [(10,'35 mm'),(11,'19.80 mm'),(12,'9.30 mm')]:d.Params.set('B'+str(row),value)
d.recompute();assert d.Case.Shape.isValid();d.saveAs(str(dst));A.closeDocument(d.Name);os.replace(dst,src);os._exit(0)
