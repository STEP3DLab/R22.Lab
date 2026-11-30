import sys,math,json
from pathlib import Path
import bpy
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
base=(Path(__file__).resolve().parents[1] / "build" / "generation");assets=base/'assets'
kind=sys.argv[sys.argv.index('--')+1];scene=bpy.context.scene
bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
def mat(name,col,met,rough,bump=False):
 m=bpy.data.materials.new(name);m.diffuse_color=(*col,1);m.use_nodes=True;nt=m.node_tree;pr=nt.nodes.get('Principled BSDF');pr.inputs['Base Color'].default_value=(*col,1);pr.inputs['Metallic'].default_value=met;pr.inputs['Roughness'].default_value=rough
 if bump:
  tc=nt.nodes.new('ShaderNodeTexCoord');no=nt.nodes.new('ShaderNodeTexNoise');no.inputs['Scale'].default_value=3.2;no.inputs['Detail'].default_value=2.0;nt.links.new(tc.outputs['Object'],no.inputs['Vector']);bu=nt.nodes.new('ShaderNodeBump');bu.inputs['Strength'].default_value=.13;bu.inputs['Distance'].default_value=.055;nt.links.new(no.outputs['Fac'],bu.inputs['Height']);nt.links.new(bu.outputs['Normal'],pr.inputs['Normal'])
 return m
materials={'body':mat('Литой корпус',(.028,.135,.154),.59,.30,True),'driver':mat('Ведущая шестерня',(.65,.37,.115),.78,.24),'idler':mat('Ведомая шестерня',(.22,.285,.32),.84,.27),'shaft':mat('Шлифованная сталь',(.42,.47,.50),.84,.23),'bronze':mat('Втулки',(.57,.30,.093),.80,.29),'cover':mat('Матовый металл',(.45,.53,.56),.75,.30,True),'seal':mat('Плоское уплотнение',(.47,.14,.045),.28,.49,True),'bolt':mat('Оксидированная сталь',(.11,.133,.144),.77,.25),'floor':mat('Фон',(.69,.735,.74),0,.86)}
def getmat(key):
 if key in materials:return key
 if 'shaft' in key or key.startswith('union'):return 'shaft'
 if key.startswith('screw'):return 'bolt'
 return 'bronze'
bodies=[]
if kind == 'cutaway':
 project = Path(__file__).resolve().parents[1]
 assets = project / 'build' / 'section'
 mesh_dir = assets / 'mesh'
 data = [dict(key=key, group='solid') for key in json.loads((assets/'parts.json').read_text())]
else:
 data = json.loads((assets/'bodies.json').read_text())
 mesh_dir = assets
if kind=='hero':
 offsets={'body':(0,0,0),'gears':(0,0,13),'seal':(51,35,7),'cover':(79,45,13),'screws':(79,45,20)}
 camera_dir=(.78,-1.55,1.22);res=(2100,1150); floor=-20.5
elif kind=='student':
 offsets={'body':(0,0,0)};camera_dir=(.56,-1.65,1.33);res=(1460,730);floor=-20.5
elif kind=='open':
 offsets={'body':(0,0,0),'gears':(0,0,5)};camera_dir=(.75,-1.30,1.48);res=(1540,980);floor=-20.5
elif kind == 'cutaway':
 offsets={'solid':(0,0,0)};camera_dir=(.53,-1.68,1.04);res=(1900,1200);floor=-20.12
else:raise ValueError(kind)
for entry in data:
 key=entry['key'];grp=entry['group']
 if grp not in offsets:continue
 if kind=='student' and key!='body':continue
 bpy.ops.wm.stl_import(filepath=str(mesh_dir/(key+'.stl')),use_facet_normal=True);ob=bpy.context.active_object;ob.name=key;ob.location=offsets[grp];bodies.append(ob);ob.data.materials.append(materials[getmat(key)])
 # Small bevels make machined edges catch the studio light; the scientific measurements use the original BRep.
 bev=ob.modifiers.new('Свет на кромках','BEVEL');bev.width=.17 if grp!='seal' else .028;bev.segments=2;bev.limit_method='ANGLE';bev.angle_limit=.52
 n=ob.modifiers.new('Нормали','WEIGHTED_NORMAL');n.keep_sharp=True
 for poly in ob.data.polygons:
  if max(abs(poly.normal.z),abs(poly.normal.y),abs(poly.normal.x))<.99994:poly.use_smooth=True
bpy.context.view_layer.update()
camdat=bpy.data.cameras.new('Studio');cam=bpy.data.objects.new('Studio',camdat);scene.collection.objects.link(cam);camdat.type='ORTHO';camdat.clip_start=.1;camdat.clip_end=2400
direction=Vector(camera_dir).normalized();q=(-direction).to_track_quat('-Z','Y');right=q@Vector((1,0,0));up=q@Vector((0,1,0))
xyz=[o.matrix_world@v.co for o in bodies for v in o.data.vertices];xs=[p.dot(right) for p in xyz];ys=[p.dot(up) for p in xyz]
cen=right*((max(xs)+min(xs))/2)+up*((max(ys)+min(ys))/2)
cam.rotation_euler=q.to_euler();cam.location=cen+direction*390;camdat.ortho_scale=max((max(xs)-min(xs))*1.145,(max(ys)-min(ys))*res[0]/res[1]*1.17);scene.camera=cam
bpy.ops.mesh.primitive_plane_add(size=3500,location=(0,0,floor));bpy.context.object.data.materials.append(materials['floor'])
def area(name,pos,aim,power,x,y,col):
 l=bpy.data.lights.new(name,'AREA');l.energy=power;l.shape='RECTANGLE';l.size=x;l.size_y=y;l.color=col
 ob=bpy.data.objects.new(name,l);scene.collection.objects.link(ob);ob.location=pos;ob.rotation_euler=(Vector(aim)-ob.location).to_track_quat('-Z','Y').to_euler()
area('Окно слева',(-50,-58,140),(30,10,0),280000,110,68,(1,.91,.78))
area('Рисующий справа',(122,-40,94),(26,9,0),132000,64,94,(.79,.92,1))
area('Задний рассеиватель',(52,117,100),(28,22,0),335000,136,42,(.93,.96,1))
scene.world=bpy.data.worlds.new('Студия');scene.world.use_nodes=True;wd=scene.world.node_tree.nodes.get('Background');wd.inputs[0].default_value=(.74,.83,.89,1);wd.inputs[1].default_value=.37
scene.render.engine='CYCLES';scene.cycles.device='CPU';scene.cycles.samples=50 if kind=='cutaway' else 24;scene.cycles.use_denoising=False;scene.cycles.use_adaptive_sampling=True;scene.cycles.adaptive_threshold=.075;scene.cycles.max_bounces=5
scene.view_settings.view_transform='AgX';scene.view_settings.look='AgX - Medium High Contrast';scene.render.resolution_x,scene.render.resolution_y=res;scene.render.resolution_percentage=100
scene.render.image_settings.file_format='PNG';scene.render.image_settings.color_mode='RGB';scene.render.filepath=str(assets/(kind+'.png'));bpy.context.view_layer.update()
cent={'body':(-35,-17,-9),'driver':(-24,-8,13.3),'idler':(23,7,13.3),'seal':(25,26,7.4),'cover':(95,59,20.6),'union':(0,-37,-4)}
if kind == 'cutaway':
 cent={'gear':(-10,-7,.30),'cover':(18,19,6.2),'floor':(-29,-15.4,-9.70),'line':(-6,0,.3),'seal':(28,17.9,.25),'body':(-5,-24.4,-16)}
pr={}
for k,pos in cent.items():
 v=world_to_camera_view(scene,cam,Vector(pos));pr[k]=[round(v.x*res[0],2),round((1-v.y)*res[1],2)]
(assets/(kind+'_xy.json')).write_text(json.dumps(pr))
bpy.ops.render.render(write_still=True)
