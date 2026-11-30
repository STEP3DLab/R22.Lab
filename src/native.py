from geometry import *
from math import isclose
import csv,hashlib,sys
def setvals(s,kind):
 for i,(key,label,val) in enumerate([('Modul','Модуль зубьев','2 mm'),('Teeth','Число зубьев колеса','18'),('WidthGear','Ширина шестерни','10 mm'),('GasketThickness','Толщина прокладки g','0.40 mm'),('HardStop','Высота упора s','0.40 mm'),('RadialGap','Радиальный зазор','0.20 mm'),('AxialGap','Торцевой зазор','0.10 mm')],2):
    s.set('A'+str(i),label);s.set('B'+str(i),val);s.setAlias('B'+str(i),key)
 s.set('A1','Входные параметры');s.set('B1','Значение');s.set('A9','Размеры корпуса');s.set('B9','Значение')
 for ix,label,alias,default,expr in [(10,'Межосевое расстояние a','AxleSpan','36 mm','=B2*B3'),(11,'Радиус расточки R','BoreRadius','20.20 mm','=B2*(B3+2)/2+B7'),(12,'Глубина расточки h','PocketDepth','9.70 mm','=B4+B8-'+('B6' if kind in ['ref_B','K11'] else 'B5'))]:
  s.set('A'+str(ix),label)
  s.set('B'+str(ix),default if kind=='start' or (kind=='K37' and ix in (10,11)) else expr)
  s.setAlias('B'+str(ix),alias)
 s.setColumnWidth('A',233);s.setColumnWidth('B',124)
def make_model(key,path):
 doc=A.newDocument('PumpCase');ss=doc.addObject('Spreadsheet::Sheet','Params');ss.Label='Размеры';setvals(ss,key);doc.recompute()
 sh=Part.Shape();sh.read(str(ART/'casting.brep'));base=doc.addObject('Part::Feature','Stock');base.Shape=sh;base.Label='Отливка с двумя каналами'
 cuts=[]
 for ix in range(2):
  o=doc.addObject('Part::Cylinder','Pocket'+str(ix));o.Label='Расточка '+str(ix+1)
  o.setExpression('Radius','Params.BoreRadius');o.setExpression('Height','Params.PocketDepth + 0.1 mm');o.setExpression('Placement.Base.z','-Params.PocketDepth');o.setExpression('Placement.Base.x',('' if ix else '-')+'Params.AxleSpan / 2')
  t=doc.addObject('Part::Cylinder','Seat'+str(ix));t.Label='Гнездо втулки '+str(ix+1);t.Radius=6;t.Height=22;t.Placement.Base # Placement needs replacing as whole
  t.Placement=A.Placement(V(0,0,-21),A.Rotation())
  t.setExpression('Placement.Base.x',('' if ix else '-')+'Params.AxleSpan / 2');cuts.extend([o,t])
 tools=doc.addObject('Part::MultiFuse','Tools');tools.Shapes=cuts;tools.Label='Расточки и гнёзда';tools.Refine=True
 out=doc.addObject('Part::Cut','Case');out.Base=base;out.Tool=tools;out.Refine=True;out.Label='Корпус'
 doc.recompute()
 assert out.Shape.isValid() and len(out.Shape.Solids)==1
 for o in doc.Objects:
  if hasattr(o,'Visibility'):o.Visibility=(o==out)
 doc.Label='Корпус маслонасоса';doc.Comment='Размеры в миллиметрах. Внутренний результат — объект Case.';doc.saveAs(str(path));A.closeDocument(doc.Name)
def measure(shape):
 fs=[f for f in shape.Faces if isinstance(f.Surface,Part.Cylinder) and abs(f.Surface.Axis.z)>.9999 and abs(f.Surface.Center.y)<.004 and 16<f.Surface.Radius<25]
 centers=sorted({round(f.Surface.Center.x,5) for f in fs}); radii={round(f.Surface.Radius,5) for f in fs}
 assert len(centers)==2 and len(radii)==1,(centers,radii)
 floors=[round(x.CenterOfMass.z,5) for x in shape.Faces if isinstance(x.Surface,Part.Plane) and abs(x.normalAt(0,0).z)>.999999 and -15<x.CenterOfMass.z<-6 and x.Area>400]
 assert len(set(floors))==1,floors
 return centers[0],centers[1],radii.pop(),-floors[0]
samples=[('I',18,10,.4),('II',20,10,.4),('III',18,12,.4),('IV',18,10,.65),('V',20,12,.65)]
models=[('start','Заготовка.FCStd','А'),('ref_A','Эталон_А.FCStd','А'),('ref_B','Эталон_Б.FCStd','Б'),('K11','К11.FCStd','А'),('K24','К24.FCStd','Б'),('K37','К37.FCStd','А')]
def complete():
 for key,name,form in models:make_model(key,MODELS/name)
if __name__ == '__main__':
    complete()
