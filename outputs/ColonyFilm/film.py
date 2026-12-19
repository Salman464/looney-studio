from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageOps
import numpy as np, soundfile as sf
from functools import lru_cache
from math import *
import shutil,json,sys,subprocess,random,os
P=Path(__file__).resolve().parent
D=P.parents[1]/'work'
W,H,F=720,1280,24
ink='#17232e';gold='#ffe563'
def clip(x):return min(1,max(0,x))
def ease(x):
 x=clip(x);return x*x*(3-2*x)
@lru_cache(None)
def font(size):return ImageFont.truetype(os.getenv('COLONY_FONT','/System/Library/Fonts/Avenir Next.ttc'),size,index=0 if os.getenv('COLONY_FONT') else 8)
def txt(x,y,s,n,c='white',sw=5):
 while font(n).getlength(s)>642:n-=1
 for off,col in [(5,ink),(0,c)]:d.text((x,y+off),s,font=font(n),fill=col,stroke_width=sw,stroke_fill=ink,anchor='mm')
def oval(x,y,w,h,c,o=None,b=2):d.ellipse((x-w,y-h,x+w,y+h),fill=c,outline=o,width=b)
def line(p,c,n):d.line(p,c,n,joint='curve')
def poly(p,c):d.polygon(p,c)
def arrow(x,y,X,Y):
 t=atan2(Y-y,X-x)
 for w,c in [(14,ink),(7,gold)]:
  line([(x,y),(X,Y)],c,w)
  for k in [-.65,.65]:line([(X,Y),(X-23*cos(t+k),Y-23*sin(t+k))],c,w)
@lru_cache(None)
def grad(a,b):
 im=Image.new('RGB',(W,H));dr=ImageDraw.Draw(im)
 for y in range(H):dr.line((0,y,W,y),tuple(round(x+(z-x)*y/H) for x,z in zip(a,b)))
 return im
def leaf(x,y,r,t,c='#80bd40'):
 u,v=cos(t)*r,sin(t)*r
 p=[(x,y),(x+u*.41-v*.22,y+v*.41+u*.22),(x+u,y+v),(x+u*.45+v*.21,y+v*.45-u*.21)]
 poly(p,'#34784b');poly([p[0],p[1],p[2]],c);line([p[0],p[2]],'#b1d85a',2)
@lru_cache(None)
def bank():
 global im,d
 im=grad((111,192,217),(255,247,189)).copy();d=ImageDraw.Draw(im)
 rng=random.Random(11)
 oval(510,174,89,89,'#fff1b9')
 for k in range(3):
  for j in range(13):
   x=rng.randrange(-35,760);y=rng.randrange(175,310)+k*43
   oval(x,y,100,110,['#89beb0','#559f84','#347962'][k])
 for x in [12,90,655,714]:
  line([(x,390),(x+32,0)],'#3b6255',28)
  for a in range(6):leaf(x,365,122+rng.random()*110,-rng.random()*pi)
 for x in range(0,W,19):leaf(x,382,rng.randrange(27,88),rng.uniform(-2.5,-.7))
 return im
bank()
@lru_cache(None)
def sprite(view,j,w,angle,flip):
 a=Image.open(D/f'ant{view}{j}.png').convert('RGBA').resize((w,int(w*.75)),Image.Resampling.LANCZOS)
 if flip:a=ImageOps.mirror(a)
 if angle:a=a.rotate(angle,resample=Image.Resampling.BICUBIC,expand=True)
 return a
def ant(x,y,w,angle=0,v=0,j=None,flip=False):
 a=sprite(v,int(t*15 if j is None else j)%8,int(w),int(angle),flip)
 im.paste(a,(int(x-a.width/2),int(y-a.height/2)),a)
def water(y,deep=False):
 y=int(y)
 a=grad((56,196,195),(12,62,103)) if deep else grad((87,211,210),(20,119,164))
 im.paste(a.crop((0,0,W,H-y)),(0,y))
 for i in range(90):
  x=int((i*313+t*(14+i%23))%860)-70;Y=y+9+(i*127)%1170
  line([(x,Y),(x+17+i%57,Y+2*sin(i+t))],(200,255,250,47 if deep else 85),2+i%4)
 line([(x,y+4*sin(x*.027+t*3)) for x in range(0,730,6)],'#defff4',6)
def bubble(x,y,r):
 oval(x,y,r,r,(186,248,255,68),'#ccffff',max(2,int(r/21)))
 d.arc((x-r*.8,y-r*.8,x+r*.8,y+r*.8),206,265,'white',max(2,int(r/10)))
 oval(x+r*.5,y+r*.4,r*.08,r*.08,'white')
def rain():
 for i in range(55):
  y=(i*87+t*820)%1200;x=(i*233-y*.23)%760
  line([(x,y),(x-8,y+34)],(236,255,254,135),3)
def soil(y):
 d.rectangle((0,y,W,H),'#ad633c')
 rng=random.Random(23)
 for i in range(320):
  x=rng.randrange(W);Y=rng.randrange(y,H);r=rng.randint(2,16)
  oval(x,Y,r,r*.68,rng.choice(['#955135','#ce8352','#c0764c','#81442e']))
 for x in range(-20,770,40):oval(x,y,40,29,'#669631');oval(x,y-12,40,18,'#a5d346')
def tunnel():
 soil(372)
 pts=[(585,325),(585,467),(164,735),(164,834),(585,1044)]
 for color,r in [('#e39559',145),('#5d352e',129),('#392631',109)]:
  line(pts,color,r)
  for x,y in pts[1:]:oval(x,y,r/2,r/2,color)
 for x,y in [(150,794),(551,1050)]:oval(x,y,151,100,'#5d352e');oval(x,y,142,91,'#392631')
def raft(x,y,r,n,view=1):
 for k in range(3):oval(x,y+19,r+24+k*24,r*.53+12+k*15,None,(198,255,249,125-k*29),3)
 oval(x,y+12,r,r*.53,(13,61,75,108))
 for i in range(n):
  a=i*2.39996;l=sqrt(i/n)*r
  X=x+l*cos(a);Y=y+l*.52*sin(a)+4*sin(t*3+i)
  ant(X,Y,round(r/sqrt(n)*2.38),round(degrees(a)/30)*30,view,i+int(t*3))
def reed(x,y):
 line([(x+42,0),(x-9,y*.6),(x,y)],'#215944',49)
 line([(x+42,0),(x-9,y*.6),(x,y)],'#88b437',36)
 line([(x+36,0),(x-16,y*.6),(x-7,y)],'#d3e463',7)
 for i in range(3):leaf(x,290+i*116,190,-2.68 if i%2==0 else -.7)
def shot(k,label,q,u,sec):
 global im,d,t
 t=sec;im=bank().copy();d=ImageDraw.Draw(im,'RGBA')
 b=sin(t*3)*8
 if k in ('flood','escape'):
  tunnel()
  if k=='flood':
   Y=1120-226*q
   ant(482-268*q,939-133*q,166,-26,0,flip=True)
   ant(160,753-31*q,117,33)
   water(Y,True);arrow(350,616,465-260*q,854-128*q)
  else:
   for i in range(4):
    f=clip(q*1.39-i*.136)
    ant(163+420*min(f/.72,1),730-267*min(f/.72,1)-152*clip((f-.72)/.28),118,33 if f<.72 else 89)
   water(858-446*q,True)
  rain()
 elif k=='island':
  water(364);r=319-177*q
  oval(360,702,r+8,r*.5+30,'#855031');oval(360,687,r,r*.5,'#9bc549')
  for i in range(32):
   a=i*2.4;l=sqrt(i/32)*r*.9
   ant(360+l*cos(a),668+l*.47*sin(a),89,round(degrees(a)/30)*30,2)
  rain()
 elif k=='join':
  water(355)
  oval(360,749,326,54,None,'#a9fff5',6)
  f=ease(q*1.9)
  for i in [-1,1]:ant(360+i*(311-160*f),649+b,427,0,0,None,i==1)
  if q>.45:arrow(359,444,359,658)
  if q>.6:
   for i in [-1,1]:ant(360+i*(425-169*ease((q-.6)*3)),808+b,243,0,2,None,i==1)
 elif k in ['spread','reach','bridge']:
  water(351)
  if k=='spread':
   r=122+164*q;raft(360,647+b,r,int(16+72*q))
   for i in range(5):
    a=i*1.257;f=(q*2+i/5)%1
    ant(360+f*r*cos(a),619+b+f*r*.53*sin(a),82,int(-degrees(a)),1)
  else:
   x=65+110*ease(q) if k=='reach' else 175
   reed(650,805);raft(x,688+b,208,50)
   if k=='reach':arrow(479,428,599,594)
   else:
    for i in range(15):
     f=ease((q-i*.044)*3)
     if f>0:ant(312+f*(55+18*i),678+17*(-1)**i+b,80,0,1)
 elif k in ['below','air','float']:
  water(418,True)
  for i in range(8):
   x=(i*147+30)%780
   poly([(x,430),(x+44,430),(x-211,H),(x-342,H)],(189,255,245,21))
  for i in range(20):bubble((i*159)%720,1270-(i*109+t*37)%794,3+i%8)
  if k=='air':
   ant(365,622+b,676,0,0,int(t*3))
   for i,(x,y,r) in enumerate([(129,739,41),(235,761,67),(355,717,44),(443,766,48),(557,738,64)]):
    bubble(x,y+b,r*(.26+.74*ease((q-.17-i*.047)*4)))
   arrow(237,940,248,832+b)
  else:
   Y=(502+50*ease(q)) if k=='below' else 552-50*ease(q)
   for j in range(2):
    for i in range(5):
     x=i*203-47+j*73
     ant(x,Y-96+j*89+b,262,0,0,int(t*4+i),i%2)
     if j and k=='float':
      for h in range(3):bubble(x-54+52*h,Y+66+b,19+h*4)
   if k=='below':arrow(364,882,364,Y+96)
   else:
    for x in [137,360,582]:arrow(x,927+b,x,805+b)
 elif k=='land':
  water(348);reed(565,838);raft(222,708+b,224-68*q,52-int(30*q))
  for i in range(11):
   if i>=int(4*q):ant(342+i*20,711+b,84,0,1,int(t*3))
  for i in range(12):
   f=(q*1.65-i*.123)
   if f>=0:ant(335+223*min(1,f*3),692-507*max(0,f-.333),97,90 if f>.333 else 0,1)
 elif k=='end':
  soil(725);water(879);reed(79,980)
  for i in range(8):ant(770*q+184-i*157,647+8*sin(i+t*5),204,0,0)
  for x in [0,710]:
   for a in range(6):leaf(x,736,168,-a*.56)
 if k in ['island','join','spread','bridge','reach','land']:
  for i in range(3):
   x=80+580*(i%2)+27*cos(t*.7+i);y=1190+60*sin(i*3+t*.52)+i*64
   oval(x,y+8,123,54,'#25696a')
   d.pieslice((x-123,y-54,x+123,y+54),20,352,'#69ae43','#306e48',3)
   d.pieslice((x-119,y-50,x+119,y+50),185,325,'#95c948')
   for a in range(7):leaf(x,y,67,a*2*pi/7,'#b3d957')
 if k=='end':
  for i in range(12):leaf(i*69,1285,100+i%3*35,-1.9+i%3*.43)
 if k in ['flood','escape','spread','air','below','island','reach','end']:
  z=int((55 if k in ['flood','below'] else 29)*ease(q))
  if z:
   im=im.crop((z,round(z*16/9),720-z,1280-round(z*16/9))).resize((720,1280),Image.Resampling.BILINEAR)
   d=ImageDraw.Draw(im,'RGBA')
 txt(360,215,label,70,('#9ff7ff' if k in ['below','air','float'] else gold),6)
 return im
def captions(line,duration):
 words=line.split();weights=[len(w)**.66+1+2*(w[-1] in '.,?') for w in words];total=sum(weights)
 groups=[];a=0
 for i,w in enumerate(words):
  if i+1==len(words) or w[-1] in '.?!' or i-a>=3 or font(48).getlength(' '.join(words[a:i+2]))>620:
   groups.append((sum(weights[:a])/total*(duration-.46), ' '.join(words[a:i+1])))
   a=i+1
 return groups
def mix(audio):
 a=np.concatenate(audio);n=len(a);sr=24000
 t=np.arange(n)/sr;bed=np.zeros(n);rng=np.random.default_rng(4)
 for i in range(int(t[-1]/.32)):
  start=int(i*.32*sr);u=t[:min(sr*2,n-start)]
  note=[50,57,62,65,48,55,60,64,46,53,58,62,48,55,64,67][i%16]+(12 if i%4 else 0)
  v=u*2*pi*440*2**((note-69)/12)
  bed[start:start+len(u)]+=(.043 if i%4==0 else .021)*(np.sin(v)+.21*np.sin(2.01*v))*np.exp(-u*4)*np.minimum(1,u*130)
 for i in range(130):
  start=int(rng.random()*n);u=t[:min(3400,n-start)]
  bed[start:start+len(u)]+=.016*np.sin((rng.uniform(270,820)+u*2500)*u*6.28)*np.exp(-u*34)
 bed+=rng.normal(size=n)*.009*np.clip((13-t)/3,0,1)
 return np.tanh(a*1.46+bed*np.clip((t[-1]-t)*1.7,0,1))
def main(plan,output,preview=False):
 from voice import speak
 audio=[];subs=[];frames=0
 if preview:board=Image.new('RGB',(960,426*ceil(len(plan)/4)))
 else:
  for file in speak(plan):
   a,sr=sf.read(file);audio.append(np.pad(a,(0,-len(a)%1000)))
  sf.write(output.with_suffix('.wav'),mix(audio),24000)
  proc=subprocess.Popen([shutil.which('ffmpeg') or '/usr/local/bin/ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24','-s','720x1280','-r','24','-i','-','-i',str(output.with_suffix('.wav')),'-c:v','libx264','-preset','veryfast','-crf','16','-pix_fmt','yuv420p','-c:a','aac','-b:a','160k','-movflags','+faststart',str(output)],stdin=subprocess.PIPE)
 for i,(k,label,line) in enumerate(plan):
  n=100 if preview else len(audio[i])//1000
  sub=captions(line,n/F)
  print(k,n,flush=True)
  for j in ([65] if preview else range(n)):
   pic=shot(k,label,j/(n-1),j/F,(frames+j)/F)
   txt(360,1037,[s for start,s in sub if start<=j/F][-1],48)
   if preview:board.paste(pic.resize((240,426)),(i%4*240,i//4*426))
   else:proc.stdin.write(pic.tobytes())
  frames+=n
 if preview:board.save(output)
 else:
  proc.stdin.close()
  if proc.wait():raise RuntimeError('FFmpeg failed')
if __name__=='__main__':
 main(json.loads(Path(sys.argv[1]).read_text()),Path(sys.argv[2]),'--preview' in sys.argv)
