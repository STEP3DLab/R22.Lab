from geometry import *
import ctypes as C,math,csv
g=C.CDLL('libgeos_c.so.1');P=C.c_void_p
def reg(n,rt,*args):
 f=getattr(g,n);f.restype=rt;f.argtypes=list(args);return f
ctx=reg('GEOS_init_r',P)(); reader=reg('GEOSWKTReader_create_r',P,P)(ctx)
load=reg('GEOSWKTReader_read_r',P,P,P,C.c_char_p)
area=reg('GEOSArea_r',C.c_int,P,P,C.POINTER(C.c_double))
inter=reg('GEOSIntersection_r',P,P,P,P)
distance=reg('GEOSDistance_r',C.c_int,P,P,P,C.POINTER(C.c_double))
free=reg('GEOSGeom_destroy_r',None,P,P)
def polygon(xy,center,theta):
 c=cos(theta);s=sin(theta);p=[(center+(x-center)*c-y*s,(x-center)*s+y*c) for x,y in xy];p+=[p[0]]
 return load(ctx,reader,('POLYGON(('+','.join('%.9f %.9f'%t for t in p)+'))').encode('ascii'))
d=A.openDocument(str(MODELS/'Насос_А_сборка.FCStd'));gears=[]
for key in ['driver','idler']:
 s=d.getObject(key).Shape;w=max(s.slice(V(0,0,1),-5),key=lambda a:a.Length);gears.append([(v.Point.x,v.Point.y) for v in w.OrderedVertexes])
data=[]
for i in range(41):
 degrees=i*.5;t=radians(degrees);a=polygon(gears[0],-18,t);b=polygon(gears[1],18,-t)
 ins=inter(ctx,a,b);ar=C.c_double();dist=C.c_double();assert area(ctx,ins,C.byref(ar))==1 and distance(ctx,a,b,C.byref(dist))==1
 data.append([degrees,round(ar.value,8),round(dist.value,6)]);free(ctx,ins);free(ctx,a);free(ctx,b)
maxover=max(r[1] for r in data);print('gear phase',len(data),maxover,min(r[2] for r in data),max(r[2] for r in data),flush=True)
with (ART/'Профили_шестерён.csv').open('w',encoding='utf-8-sig',newline='') as f:
 wr=csv.writer(f,delimiter=';');wr.writerow(['drive_angle_deg','intersection_mm2','min_profile_distance_mm']);wr.writerows(data)
assert maxover<1e-6
