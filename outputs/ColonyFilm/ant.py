import sys
import bpy as b
from mathutils import Vector
from math import *
from pathlib import Path
out=Path(sys.argv[1])
b.ops.wm.read_factory_settings(use_empty=True)
s=b.context.scene
s.render.engine='CYCLES';s.cycles.samples=6;s.cycles.use_denoising=True
s.render.resolution_x=512;s.render.resolution_y=384;s.render.resolution_percentage=100
s.render.film_transparent=True;s.view_settings.view_transform='Standard'
s.world=b.data.worlds.new('Softbox');s.world.color=(.42,.36,.32)
def mat(name,c):
 m=b.data.materials.new(name);m.diffuse_color=(*c,1);m.roughness=.34;return m
red=mat('Paprika',(.72,.082,.018));brown=mat('Amber',(.27,.029,.009));dark=mat('Mahogany',(.085,.009,.006));black=mat('Eyes',(.008,.003,.004));white=mat('Glint',(1,1,.9))
def ball(p,r,m):
 b.ops.mesh.primitive_uv_sphere_add(segments=24,ring_count=14,location=p)
 a=b.context.object;a.scale=r;a.data.materials.append(m)
 for f in a.data.polygons:f.use_smooth=True
 return a
def link(a,p,q,r):
 d=Vector(q)-Vector(p);a.location=(Vector(p)+Vector(q))*.5;a.scale=(r,r,d.length*.59);a.rotation_euler=d.to_track_quat('Z','Y').to_euler()
def stick(p,q,r,m):link(ball(p,(1,1,1),m),p,q,r)
for x,z,w,h,m in [(-1.18,.78,.74,.53,dark),(-.53,.69,.21,.2,brown),(-.28,.64,.18,.17,red),(.14,.69,.41,.34,red),(.91,.77,.56,.51,red)]:
 ball((x,0,z),(w,h,h),m)
legs=[]
for k in [-1,1]:
 ball((1.12,.414*k,.9),(.176,.125,.196),black)
 ball((1.17,.516*k,.98),(.047,)*3,white)
 stick((1.24,.21*k,.56),(1.61,.09*k,.44),.086,brown)
 stick((1.16,.18*k,1.1),(1.48,.39*k,1.66),.039,dark)
 stick((1.48,.39*k,1.66),(1.94,.69*k,1.49),.036,dark)
 ball((1.94,.69*k,1.49),(.064,)*3,brown)
 for i in [-1,0,1]:
  legs.append((i,k,[ball((0,0,0),(1,)*3,brown) for _ in range(3)]))
for pos,power,size in [((3,-4,6),480,5),((-3,3,4),630,3)]:
 b.ops.object.light_add(type='AREA',location=pos);l=b.context.object;l.data.energy=power;l.data.size=size;l.rotation_euler=(-Vector(pos)).to_track_quat('-Z','Y').to_euler()
b.ops.object.camera_add();c=s.camera=b.context.object;c.data.type='ORTHO';c.data.ortho_scale=4.5
for v,e in enumerate([.22,1.47,.72]):
 c.location=(0,-8*cos(e),.81+8*sin(e));c.rotation_euler=(pi/2-e,0,0)
 for j in range(8):
  for i,k,parts in legs:
   t=j*pi/4+(pi if k*(-1 if i else 1)<0 else 0)
   x=.12+i*1.16+.31*cos(t);z=.19*max(0,sin(t))
   pts=[(.12+.2*i,k*.18,.62),(.11+.76*i+.14*cos(t),k*.62,.87+z),(x,k*.97,z+.06),(x+i*.18+.05,k*1.13,z)]
   for a,p,q,r in zip(parts,pts,pts[1:],[.077,.055,.039]):
    link(a,p,q,r)
    for prop in ['location','rotation_euler','scale']:a.keyframe_insert(data_path=prop,frame=j+1)
  s.frame_set(j+1);s.render.filepath=str(out/f'ant{v}{j}.png')
  b.ops.render.render(write_still=True)
 if not v:
  s.frame_end=8;b.ops.wm.save_as_mainfile(filepath=str(out/"Worker.blend"))
