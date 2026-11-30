from geometry import *
import Import
d=A.openDocument(str(MODELS/'Насос_А_сборка.FCStd'))
def stadium(r,z,h):
 return fuse(cyl(r,h,-18,0,z),cyl(r,h,18,0,z),Part.makeBox(36,2*r,h,V(-18,-r,z)))
def ring(ro,ri,z,h):
 return stadium(ro,z,h).cut(stadium(ri,z-.1,h+.2))
d.cover.Shape=trimmed(d.cover.Shape.cut(ring(23.62,21.75,.38,.70)));d.cover.Label='Крышка Б с пазом под уплотнение'
d.seal.Shape=trimmed(ring(23.36,22.03,0,.97));d.seal.Label='Кольцо в отдельном пазу';export_mesh(d.seal.Shape,'seal_B');export_mesh(d.cover.Shape,'cover_B')
for i,(x,y) in enumerate(BOLTS):
 s=trimmed(cyl(4.2,.4,x,y,0).cut(cyl(2.8,1,x,y,-.1)));o=d.addObject('Part::Feature','stop'+str(i));o.Label='Жёсткий упор '+str(i+1);o.Shape=s;export_mesh(s,'stop'+str(i))
d.Label='Учебный шестерённый маслонасос — корпус Б';d.recompute();d.saveAs(str(MODELS/'Насос_Б_сборка.FCStd'));Import.export(d.Objects,str(MODELS/'Насос_Б_сборка.step'));A.closeDocument(d.Name)
