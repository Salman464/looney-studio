"""Trusted Blender process. Shot descriptions are data, never Python."""
import bpy as b,json,subprocess,math,time,sys
from mathutils import Vector
from pathlib import Path
b.ops.wm.read_factory_settings(use_empty=True)
s=b.context.scene
s.render.engine='CYCLES'
s.cycles.samples=5
s.cycles.use_denoising=True
s.cycles.max_bounces=3
s.render.use_persistent_data=True
s.render.image_settings.file_format='JPEG'
s.render.image_settings.quality=98
s.render.filepath=str(Path('frame.jpg').resolve())
s.view_settings.view_transform='AgX'
s.world=b.data.worlds.new('Sky')
timeline=json.loads(Path('timeline.json').read_text())
shots=json.loads(Path('sets.json').read_text())
w,h=timeline['size']
s.render.resolution_x=w;s.render.resolution_y=h;s.render.resolution_percentage=100
s.render.fps=24
def color(hexcode):
 return tuple((c/255)**2.2 for c in bytes.fromhex(hexcode.strip('#')))+(1,)
def vec(v):
 assert len(v)==3 and all(abs(float(n))<10000 for n in v)
 return Vector(v)
def aim(o,target):
 o.rotation_euler=(target-o.location).to_track_quat('-Z','Y').to_euler()
def paint(o,c,glow=False):
 m=b.data.materials.new('surface');m.use_nodes=True
 node=m.node_tree.nodes.get('Principled BSDF')
 node.inputs['Base Color'].default_value=color(c)
 if glow:
  node.inputs['Emission Color'].default_value=color(c);node.inputs['Emission Strength'].default_value=2
 o.data.materials.append(m)
def build(o):
 kind=o['shape']
 if kind=='ball':b.ops.mesh.primitive_uv_sphere_add(segments=32,ring_count=16)
 elif kind=='box':b.ops.mesh.primitive_cube_add()
 elif kind=='cone':b.ops.mesh.primitive_cone_add()
 elif kind=='ring':b.ops.mesh.primitive_torus_add(major_radius=.84,minor_radius=.16)
 elif kind=='tube':b.ops.mesh.primitive_cylinder_add(vertices=40)
 elif kind=='label':
  b.ops.object.text_add()
  a=b.context.object.data;a.body=o['text'][:60];a.align_x='CENTER';a.align_y='CENTER';a.extrude=.025
 else:raise ValueError(kind)
 obj=b.context.object;obj.scale=vec(o['scale'])
 if kind=='ball':b.ops.object.shade_smooth()
 if kind in ('box','tube'):
  bevel=obj.modifiers.new('Soft edges','BEVEL');bevel.width=.06;bevel.segments=3
 paint(obj,o['color'],kind=='label' or o.get('glow',False))
 return obj
def tween(o,field,q,default=None):
 a=vec(o.get(field,default));return a.lerp(vec(o.get(field+'End',a)),q)
def shoot(key,start,end,line):
 b.ops.object.select_all(action='SELECT');b.ops.object.delete()
 b.ops.outliner.orphans_purge(do_recursive=True)
 spec=shots[str(key)]
 s.world.color=color(spec['sky'])[:3]
 for pos,power in [((-4,-5,7),1050),((3,3,5),1300),((4,-4,2),350)]:
  b.ops.object.light_add(type='AREA',location=pos)
  light=b.context.object;light.data.energy=power;light.data.size=5;aim(light,Vector((0,0,1)))
 b.ops.object.camera_add()
 cam=s.camera=b.context.object;cam.data.lens=spec.get('lens',42)
 cam.data.sensor_fit='HORIZONTAL';cam.data.sensor_width=36
 assert 3<=len(spec['objects'])<=500
 actors=[(build(o),o) for o in spec['objects']]
 words=line.split();count=max(1,math.ceil(len(words)/(4 if h>w else 8)))
 b.ops.object.text_add()
 caption=b.context.object;caption.parent=cam;caption.data.align_x='CENTER';caption.data.align_y='CENTER'
 caption.location=(0,-.34*h/w*36/cam.data.lens,-1);paint(caption,'ffffff',True)
 b.ops.mesh.primitive_cube_add()
 plate=b.context.object;plate.parent=cam;plate.location=caption.location*1.02
 paint(plate,'071423');plate.visible_shadow=False;caption.visible_shadow=False
 for f in range(start,end):
  q=(f-start)/max(1,end-start-1)
  # Ease the dolly and pan together, keeping a little velocity through cuts.
  t=q*(.35+.65*q*(3-2*q))
  cam.location=tween(spec,'camera',t)+vec(spec.get('cameraArc',[0,0,0]))*(4*t*(1-t))
  aim(cam,tween(spec,'target',t))
  for obj,o in actors:
   u=q*q*(3-2*q) if o.get('ease') else q
   obj.scale=tween(o,'scale',u)
   obj.location=tween(o,'at',u)
   obj.location.z+=o.get('arc',0)*4*q*(1-q)
   obj.rotation_euler=[math.radians(n) for n in tween(o,'rot',u,[0,0,0])]
  i=min(count-1,int(q*count))
  caption.data.body=' '.join(words[round(i*len(words)/count):round((i+1)*len(words)/count)])
  width=36/cam.data.lens
  caption.data.size=width*min(.066 if h>w else .034,1.23/max(1,len(caption.data.body)))
  plate.scale=(width*.475,caption.data.size*.75,.002)
  b.ops.render.render(write_still=True)
  pipe.stdin.write(Path('frame.jpg').read_bytes())
  Path('meter.tmp').write_text(json.dumps([f+1,total,time.monotonic()-begin]))
  Path('meter.tmp').replace('meter.json')
total=timeline['shots'][-1][2]
begin=time.monotonic()
with subprocess.Popen(['ffmpeg','-v','error','-y','-f','image2pipe','-vcodec','mjpeg','-framerate','24','-i','-','-c:v','libx264','-preset','veryfast','-crf','17','-pix_fmt','yuv420p','replacement.mp4'],stdin=subprocess.PIPE) as pipe:
 for row in timeline['shots']:shoot(*row)
if pipe.returncode:sys.exit(1)
