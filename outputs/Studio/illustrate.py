"""Fast flat cut-paper animation using the same declarative shots as Blender."""
import json,math,os,subprocess,time
from pathlib import Path
from functools import lru_cache
from PIL import Image,ImageDraw,ImageFont
import numpy as np

@lru_cache(maxsize=96)
def font(size):
 return ImageFont.truetype(os.getenv('COLONY_FONT','/System/Library/Fonts/Avenir Next.ttc'),size,index=0 if os.getenv('COLONY_FONT') else 2)
def rgb(value):
 return tuple(bytes.fromhex(value.lstrip('#')))
def shade(c,k):
 return tuple(min(255,round(n*k)) for n in c)
def vec(o,key,t,default=(0,0,0)):
 a=np.array(o.get(key,default),float)
 if key+'End' not in o and key+'Mid' not in o:return a
 end=np.asarray(o.get(key+'End',a),dtype=float)
 pose=a+(end-a)*t
 if key+'Mid' in o:
  pose+=4*t*(1-t)*(np.asarray(o[key+'Mid'],dtype=float)-(a+end)*.5)
 return pose
def unit(v):return v/max(.0001,np.linalg.norm(v))
def scene(s,w,h):
 # Draw at double resolution so edges and fine details move in half-pixel steps.
 w*=2
 h*=2
 color=rgb(s['sky'])
 bg=Image.linear_gradient('L').resize((w,h))
 bg=Image.composite(Image.new('RGB',(w,h),shade(color,1.18)),Image.new('RGB',(w,h),shade(color,.82)),bg)
 if not 1<=len(s['objects'])<=500:raise ValueError('Scene size')
 def draw(q,line):
  im=bg.copy()
  d=ImageDraw.Draw(im)
  t=.25*q+.75*q*q*(3-2*q)
  cam=vec(s,'camera',t)+vec(s,'cameraArc',0)*4*t*(1-t)
  forward=unit(vec(s,'target',t)-cam)
  right=unit(np.cross(forward,[0,0,1] if abs(forward[2])<.999 else [0,1,0]))
  up=np.cross(right,forward)
  focal=w*s.get('lens',42)/36
  layers=[]
  for o in s['objects']:
   start,stop=o.get('motion',(0,1))
   phase=max(0,min(1,(q-start)/max(.001,stop-start)))
   u=phase*phase*(3-2*phase) if o.get('ease') else phase
   pos=vec(o,'at',u)-cam
   pos[2]+=4*phase*(1-phase)*o.get('arc',0)
   depth=pos@forward
   if depth<=.05:continue
   k=focal/depth
   x=w/2+k*(pos@right);y=h/2-k*(pos@up)
   a,b,c=np.abs(vec(o,'scale',u))*k
   angle=math.radians(vec(o,'rot',u)[1])
   # Keep facial features and other cutouts in stable stacking order during pans.
   order=pos[1] if forward[1]>.90 else depth
   layers.append((order,o,x,y,min(w*5,a),min(h*5,c),b,angle))
  for _,o,x,y,a,c,b,angle in sorted(layers,key=lambda row:-row[0]):
   fill=rgb(o['color']);edge=shade(fill,.54)
   kind=o['shape']
   if kind=='label':
    d.text((x,y),o.get('text','')[:60],font=font(max(10,min(360,int(c)))),fill=fill,anchor='mm',stroke_width=5,stroke_fill=edge)
    continue
   a,c=max(1,a),max(1,c)
   if kind=='ring' and c<.25*a:c=max(c,a*.32)
   if kind in ('ball','ring','tube') and not angle:
    bounds=(x-a,y-c,x+a,y+c)
    if kind=='ring':d.ellipse(bounds,outline=fill,width=max(2,int(min(a,c)*.3)))
    elif kind=='ball':
     # Offset nested silhouettes form a cel-shaded lower rim and soft top light.
     rim=min(1,min(a,c)/130)
     d.ellipse(bounds,shade(fill,1-.18*rim),edge,width=5)
     if min(a,c)>8:
      d.ellipse((x-a+5,y-c+5,x+a-5-.045*a*rim,y+c-5-.13*c*rim),fill)
     if min(a,c)>30:
      d.arc((x-.90*a,y-.89*c,x+.82*a,y+.81*c),208,280,shade(fill,1+.18*rim),width=max(2,min(10,int(a*.035))))
    else:
     r=min(c*.4,a*.25)
     d.rounded_rectangle(bounds,r,fill,edge,width=5)
     d.ellipse((x-a,y-c,x+a,y-c+2*r),shade(fill,1.15),edge,width=4)
    continue
   pts=[(-a,-c),(a,-c),(a,c),(-a,c)]
   if kind=='cone':pts=[(0,-c),(a,c),(-a,c)]
   if kind in ('ball','ring'):pts=[(a*math.cos(j*math.pi/24),c*math.sin(j*math.pi/24)) for j in range(48)]
   cs,sn=math.cos(angle),math.sin(angle)
   pts=[(x+xx*cs-yy*sn,y+xx*sn+yy*cs) for xx,yy in pts]
   if kind=='ring':d.line(pts+[pts[0]],fill,width=max(2,int(min(a,c)*.3)))
   else:d.polygon(pts,fill,edge,width=5)
  words=line.split()
  if words:
   groups=math.ceil(len(words)/(4 if h>w else 8))
   i=min(groups-1,int(q*groups))
   text=' '.join(words[round(i*len(words)/groups):round((i+1)*len(words)/groups)])
   size=round(w*(.061 if h>w else .032))
   size=max(12,min(size,int(size*w*.86/max(1,d.textlength(text,font=font(size))))))
   f=font(size);x=w/2;y=h*.815
   l,top,r,bot=d.textbbox((x,y),text,font=f,anchor='mm')
   d.rounded_rectangle((l-60,top-40,r+60,bot+40),44,'#10192a')
   d.text((x,y),text,font=f,anchor='mm',fill='white')
  return im.resize((w//2,h//2),Image.Resampling.LANCZOS)
 return draw

def render():
 timeline=json.loads(Path('timeline.json').read_text())
 sets=json.loads(Path('sets.json').read_text())
 w,h=timeline['size'];total=timeline['shots'][-1][2]
 begin=time.monotonic()
 with subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{w}x{h}','-r',str(timeline.get('fps',30)),'-i','-','-c:v','libx264','-preset','veryfast','-crf','15','-vf','scale=out_color_matrix=bt709','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-pix_fmt','yuv420p','replacement.mp4'],stdin=subprocess.PIPE) as proc:
  for key,start,end,line in timeline['shots']:
   draw=scene(sets[str(key)],w,h)
   for frame in range(start,end):
    proc.stdin.write(draw((frame-start)/max(1,end-start-1),line).tobytes())
    if frame%12==0 or frame+1==total:
     Path('meter.tmp').write_text(json.dumps([frame+1,total,time.monotonic()-begin]))
     Path('meter.tmp').replace('meter.json')
 if proc.returncode:raise RuntimeError('FFmpeg failed')
if __name__=='__main__':render()
