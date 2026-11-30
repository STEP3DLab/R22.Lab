from pathlib import Path
from math import sin,cos,tan,acos,radians,pi,hypot,atan2
import FreeCAD as A,Part,MeshPart,json
V=A.Vector
ROOT=(Path(__file__).resolve().parents[1] / "build" / "generation"); ART=ROOT/'assets';ART.mkdir(exist_ok=True,parents=True)
MODELS=ROOT/'work'/'models';MODELS.mkdir(exist_ok=True,parents=True)
BOLTS=[(-35.,-23.),(35.,-23.),(-35.,23.),(35.,23.)]
teal=(.083,.32,.36);silver=(.74,.78,.80);bronze=(.71,.45,.19);steel=(.32,.39,.44)
def cyl(r,h,x=0,y=0,z=0):return Part.makeCylinder(r,h,V(x,y,z))
def along_y(r,lo,hi,z=-7):
 return Part.makeCylinder(r,hi-lo,V(0,lo,z),V(0,1,0))
def shifted(sh,dx=0,dy=0,dz=0):
 s=sh.copy();s.translate(V(dx,dy,dz));return s
def rotz(sh,deg,about=(0,0,0)):
 s=sh.copy();s.rotate(V(*about),V(0,0,1),deg);return s
def fuse(*shapes):return shapes[0].multiFuse(list(shapes[1:])).removeSplitter() if len(shapes)>1 else shapes[0]
# The casting outline includes four mounting bosses and curved transitions between the two chambers.
low=[(-47,0),(-46,-10),(-43,-15),(-44,-23),(-41,-28),(-35,-31),(-29,-30),(-24,-26),(-15,-26.6),(-8,-24.2),(8,-24.2),(15,-26.6),(24,-26),(29,-30),(35,-31),(41,-28),(44,-23),(43,-15),(46,-10),(47,0)]
outline=low+[(x,-y) for x,y in low[-2:0:-1]]
def outer(z=0,scale=1):
 pts=[V(x*scale,y*scale,z) for x,y in outline];n=len(pts);starts=[];ends=[]
 for i,pt in enumerate(pts):
  prev=pts[(i-1)%n];nxt=pts[(i+1)%n];starts.append(pt+(prev-pt)*.34);ends.append(pt+(nxt-pt)*.34)
 edges=[]
 for i,p in enumerate(pts):
  bz=Part.BezierCurve();bz.setPoles([starts[i],p,ends[i]]);edges.append(bz.toShape())
  edges.append(Part.makeLine(ends[i],starts[(i+1)%n]))
 return Part.Wire(edges)
def shell(z,h,edge=.7):
 return Part.makeLoft([outer(z,.979),outer(z+edge),outer(z+h-edge),outer(z+h,.979)],True,True) if edge else Part.Face(outer(z)).extrude(V(0,0,h))
def trimmed(sh):
 sh=sh.removeSplitter();assert sh.isValid() and len(sh.Solids)==1, (sh.isValid(),len(sh.Solids));return sh
def make_blank():
 base=shell(-20,20)
 base=fuse(base,along_y(6.9,-31,-12),along_y(6.9,12,31))
 for x,y in BOLTS:base=base.cut(cyl(2.5,15,x,y,-14))
 for y0,y1 in [(-32,-3.0),(3.,32)]:base=base.cut(along_y(3.35,y0,y1))
 return trimmed(base)
def borepair(rad,depth,span,z0):
 return fuse(cyl(rad,depth,-span/2,0,z0),cyl(rad,depth,span/2,0,z0))
def basefinished(blank,depth=9.7,span=36,r=20.2):
 s=blank.cut(borepair(r,depth+.1,span,-depth))
 for x in [-span/2,span/2]:s=s.cut(cyl(6,22,x,0,-21))
 return trimmed(s)
def cover():
 s=shell(.4,5.8,.52)
 for x,y in BOLTS:
  s=s.cut(cyl(2.8,7.5,x,y,0)).cut(cyl(4.65,3.75,x,y,2.60))
 # The driven shaft passes through the upper cover; the other shaft has a blind upper seat.
 s=s.cut(cyl(6.0,8,-18,0,0)).cut(cyl(6.0,4.7,18,0,0))
 # Low ribs outside the cavity stiffen the top face.
 for yy in [-11.4,11.4]:
  ridge=Part.makeBox(48,2.5,1.45,V(-24,yy-1.25,6.15))
  for x in [-24,24]:ridge=ridge.fuse(cyl(1.25,1.45,x,yy,6.15))
  s=s.fuse(ridge)
 topboss=cyl(8.7,1.9,-18,0,6.16).cut(cyl(6,3,-18,0,6.0))
 return trimmed(s.fuse(topboss))
def gasket():
 sh=Part.Face(outer(0,.966)).extrude(V(0,0,.4))
 sh=sh.cut(borepair(21.7,.70,36,-.1))
 for x,y in BOLTS:sh=sh.cut(cyl(2.9,1,x,y,-.1))
 return trimmed(sh)
def gear_poly(z=18,mod=2):
 alpha=radians(20);rp=mod*z/2;rb=rp*cos(alpha);ra=rp+mod;rf=rp-1.25*mod
 half=pi/(2*z)+tan(alpha)-alpha-.12/(4*rp)
 inv=lambda r:tan(acos(min(1,rb/r)))-acos(min(1,rb/r))
 half_at=lambda r:half-inv(r)
 points=[]; per=2*pi/z
 for j in range(z):
  mid=j*per
  pol=[(rf,mid-half-.015),(rb,mid-half)]
  pol.extend((r,mid-half_at(r)) for r in [rb+(ra-rb)*i/7 for i in range(1,8)])
  pol.extend((ra,mid-half_at(ra)+2*half_at(ra)*i/4) for i in range(1,5))
  pol.extend((r,mid+half_at(r)) for r in [ra-(ra-rb)*i/7 for i in range(1,8)])
  pol.append((rf,mid+half+.015))
  lo=mid+half+.015; hi=mid+per-half-.015
  pol.extend((rf,lo+(hi-lo)*i/4) for i in range(1,4))
  points.extend((r*cos(a),r*sin(a)) for r,a in pol)
 return points
def gear(right=False):
 pts=[V(x,y,-9.7) for x,y in gear_poly()];w=Part.makePolygon(pts+[pts[0]]);s=Part.Face(w).extrude(V(0,0,10))
 s=s.cut(cyl(4.57,11,0,0,-10));s=s.cut(Part.makeBox(2.0,2.4,11,V(3.93,-1.2,-10)))
 # The shallow engraved ring is below the nominal face of the gear.
 rin=cyl(8.1,.24,0,0,.11).cut(cyl(7.72,.6,0,0,-.05))
 s=s.cut(rin)
 s=trimmed(s)
 return shifted(rotz(s,10 if right else 0),18 if right else -18)
def shaft(right=False):
 x=18 if right else -18;top=4.20 if right else 19.4
 s=cyl(4.49,top+19.5,0,0,-19.5)
 key=Part.makeBox(1.4,2.28,9.6,V(4.42,-1.14,-9.52));s=s.fuse(key)
 if not right:s=s.cut(Part.makeBox(3.,3.,12.0,V(3.35,-1.5,10)))
 return shifted(rotz(trimmed(s),10 if right else 0),x)
def bearing(x,z,h):
 return trimmed(cyl(5.97,h,x,0,z).cut(cyl(4.56,h+1,x,0,z-.5)))
def fastener(x,y):
 s=cyl(2.42,10.,x,y,-7.28).fuse(cyl(4.28,3.35,x,y,2.65))
 pts=[V(x+2.1*cos(k*pi/3),y+2.1*sin(k*pi/3),4.2) for k in range(6)]
 s=s.cut(Part.Face(Part.makePolygon(pts+[pts[0]])).extrude(V(0,0,2.05)))
 return trimmed(s)
def connector(side):
 def py(lo,hi,r):return along_y(r,min(side*lo,side*hi),max(side*lo,side*hi))
 pts=[V(8.15*cos(k*pi/3),30.7*side,-7+8.15*sin(k*pi/3)) for k in range(6)]
 hexp=Part.Face(Part.makePolygon(pts+[pts[0]])).extrude(V(0,5.1*side,0))
 s=fuse(hexp,py(35.7,39.0,6.6),py(38.9,40,7.0))
 return trimmed(s.cut(py(29.8,40.4,3.36)))
def export_mesh(sh,key,tol=.075):
 me=MeshPart.meshFromShape(Shape=sh,LinearDeflection=tol,AngularDeflection=.15,Relative=False);me.write(str(ART/(key+'.stl')))
def main():
 b=make_blank();b.exportBrep(str(ART/'casting.brep'))
 dat=[('body','Корпус с рабочими расточками',basefinished(b),teal,'body'),('driver','Ведущая шестерня',gear(),bronze,'gears'),('idler','Ведомая шестерня',gear(True),steel,'gears'),('drive_shaft','Ведущий вал со шпонкой',shaft(),steel,'gears'),('idle_shaft','Ведомый вал со шпонкой',shaft(True),silver,'gears'),('seal','Плоская прокладка',gasket(),(.65,.27,.10),'seal'),('cover','Крышка с гнездом вала',cover(),silver,'cover'),('union_front','Присоединительная втулка',connector(-1),silver,'body'),('union_back','Присоединительная втулка',connector(1),silver,'body')]
 for i,(x,y) in enumerate(BOLTS):dat.append(('screw'+str(i),'Винт крышки '+str(i+1),fastener(x,y),steel,'screws'))
 for i,x in enumerate([-18,18]):
  dat.append(('lower'+str(i),'Нижняя втулка '+str(i+1),bearing(x,-19.9,10.15),bronze,'body'))
  dat.append(('upper'+str(i),'Верхняя втулка '+str(i+1),bearing(x,.45,7.3 if i==0 else 4.12),bronze,'cover'))
 doc=A.newDocument('OilPump'); data=[]
 for key,lbl,sh,col,group in dat:
  assert len(sh.Solids)==1 and sh.isValid(),key
  o=doc.addObject('Part::Feature',key);o.Label=lbl;o.Shape=sh
  export_mesh(sh,key)
  data.append(dict(key=key,label=lbl,color=col,group=group,volume=round(sh.Volume,4)))
 doc.recompute();doc.Label='Учебный шестерённый маслонасос — корпус А';doc.saveAs(str(MODELS/'Насос_А_сборка.FCStd'))
 import Import
 Import.export(doc.Objects,str(MODELS/'Насос_А_сборка.step'))
 export_mesh(dat[0][2],'reference_scan',.16)
 (ART/'bodies.json').write_text(json.dumps(data,ensure_ascii=False,indent=2))
 print('assembly completed',len(dat),flush=True);A.closeDocument(doc.Name)
if __name__=='__main__':main()
