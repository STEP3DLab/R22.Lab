import os,time,sys
from pathlib import Path
import json
import FreeCAD as A,FreeCADGui as G
from PySide2 import QtWidgets,QtCore
root=(Path(__file__).resolve().parents[1] / "build" / "generation");mods=root/'work/models';dest=root/'work/finalmodels';dest.mkdir(exist_ok=True)
app=QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
G.showMainWindow();main=G.getMainWindow()
for w in main.findChildren(QtWidgets.QOpenGLWidget):w.hide()
A.ParamGet('User parameter:BaseApp/Preferences/Document').SetBool('SaveThumbnail',False)
(root/'qa').mkdir(parents=True,exist_ok=True)
colors={o['key']:o['color'] for o in json.loads((root/'assets/bodies.json').read_text())}
for src in sorted(mods.glob('*.FCStd')):
 d=A.openDocument(str(src));g=G.activeDocument()
 for o in d.Objects:
  vo=o.ViewObject;name=o.Name
  if 'ShapeColor' in vo.PropertiesList:
   vo.ShapeColor=tuple(colors.get(name,(.16,.42,.46) if name=='Case' else (.47,.53,.53)))
   if 'LineColor' in vo.PropertiesList:vo.LineColor=(.1,.18,.19)
   if 'DisplayMode' in vo.PropertiesList and 'Shaded' in vo.listDisplayModes():vo.DisplayMode='Shaded' if src.name.startswith('Насос') else 'Flat Lines'
  vo.Visibility=src.name.startswith('Насос') or name=='Case'
 try:g.activeView().viewAxonometric();g.activeView().fitAll()
 except Exception:pass
 d.recompute();d.saveAs(str(dest/src.name));A.closeDocument(d.Name)
# Capture the radio-inspection view after changing the part specification.
import SpreadsheetGui
doc=A.openDocument(str(dest/'Эталон_А.FCStd'));doc.Params.set('B5','0.65 mm');doc.recompute()
G.activeDocument().setEdit(doc.Params.Name)
for i in range(12):app.processEvents(QtCore.QEventLoop.ExcludeUserInputEvents);time.sleep(.035)
tbl=next(t for t in main.findChildren(QtWidgets.QTableView) if t.model() and t.model().rowCount()>15)
tbl.setMinimumSize(575,420);tbl.resize(575,420);tbl.setColumnWidth(0,240);tbl.setColumnWidth(1,135);tbl.setCurrentIndex(tbl.model().index(11,1));tbl.scrollTo(tbl.model().index(0,0))
for i in range(4):app.processEvents(QtCore.QEventLoop.ExcludeUserInputEvents)
grab=tbl.grab();grab.save(str(root/'assets/FreeCAD_размеры_А.png'))
(root/'qa/screenshot.txt').write_text(str([(i+1,tbl.model().index(i,1).data()) for i in range(12)]))
os._exit(0)
