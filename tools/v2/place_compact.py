"""Generate a reproducible, conservative placement trial; not a PCB router.

Input geometry is exported from R4 with KiCad's Python API. This packs the
unchanged footprints/pads on their existing mounting sides. Copper DRC is a
separate native KiCad gate, never inferred from the packing score.
"""
import json, math, random, time
from pathlib import Path
import numpy as np

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'verification/compact-v2'
D=json.loads((OUT/'baseline-geometry.json').read_text())
REFS=list(D); N=len(REFS); IDX={r:i for i,r in enumerate(REFS)}
W,H=75.,107.
fixed={
 'H1':(4,4,0),'H2':(71,41,0),'H3':(71,103,0),'H4':(33,103,0),
 'J1':(6.2,14,-90),'U1':(18,6,0),'F1':(4,43,0),'R1':(4,33.3,0),'RV1':(12,55,0),
 'J10':(4.7,67,-90),'U11':(31,65,180),'U10':(16,65,0),'Y1':(9,50,0),
 'K1':(32,83,180),'J30':(7,100.2,0),'K2':(70,83,180),'J35':(45,100.4,0),
 'J20':(62.5,8.5,180),'J21':(71.5,9.6,180),'J40':(71.33,28.5,90),'J32':(71.5,56,90),
 'J41':(58,42,0),'J2':(64,14.35,0),'U3':(55,22,90),
 'U2':(43.5,31.5,0),'L1':(48,31.7,0),'C3':(39.2,31.5,180),
 'C5':(53.2,31.5,0),'C4':(43.5,28,0),'C6':(57.5,31.5,0),'C1':(43.5,37.3,0),'C2':(43.5,19,0),
 'U33':(49.5,46.3,0),'U20':(58,55,0),'U21':(64,58,0),'U22':(60,50,0),
 'U41':(61.7,34,90),'U40':(57.5,36,0),'R2':(44,15.3,180),
}
P=np.zeros((N,3)); anchors=np.zeros((N,2)); regions=[]; sides=[]; bboxes=[]; pads=[]; owners=[]
for i,r in enumerate(REFS):
 d=D[r]; sides.append(0 if d['side']=='F' else 1); bboxes.append([-4.21,-4.21,4.21,4.21] if r.startswith('H') else (d.get('courtyard') or d['body']))
 mains=d['sheet'] in ('meter_ic','meter_inputs') or r in ('C58','C60','FB1','FB2')
 if mains:
  x=4+(d['pos'][0]-15)/20*23; y=48+(d['pos'][1]-27)/40*26
  regions.append((1.5,27,29,74))
 else:
  x=39+(d['pos'][0]-49)/51*33; y=16+(d['pos'][1]+6)/78*56
  regions.append((36,12,73.3,73))
 x,y=np.clip([x,y],[regions[-1][0],regions[-1][1]],[regions[-1][2],regions[-1][3]])
 P[i]=[x,y,d['angle']]; anchors[i]=[x,y]
 if r in fixed:P[i]=fixed[r]
 for p in d['pads']:
  owners.append(i); pads.append(p)
B=np.array(bboxes)
# Keep extra space for the small-package assembly triangle and silk outline.
B[IDX['U40']]+=np.array([-.45,-.45,.45,.45])
B[IDX['U41']]+=np.array([-.15,-.15,.15,.15])
SIDE=np.array(sides); O=np.array(owners); NP=len(O)
NET=np.array([p['net'] for p in pads]); live=np.array(['LIVE' in p['classes'] for p in pads]); selv=np.array(['SELV' in p['classes'] for p in pads]); field=np.array(['STARTER_FIELD' in p['classes'] for p in pads]); hv=np.array(['HV' in p['classes'] for p in pads]); pth=np.array([p['pth'] for p in pads]); pside=SIDE[O]
REQ=np.full((NP,NP),.22)
REQ[np.logical_and(pth[:,None],pth[None,:])]=.5
REQ[((hv[:,None]&live[None,:])|(live[:,None]&hv[None,:]))]=2.
# Divider class exceptions match the existing explicit design rules.
for n,di in [('DIV66',.6),('DIV132',1.2),('DIV198',1.8)]:
 v=np.array([n in p['classes'] for p in pads]); REQ[(v[:,None]&live[None,:])|(live[:,None]&v[None,:])]=di
for a,b,di in [('L_PROTECTED','M_VDIV_0',.6),('M_VDIV_0','M_VDIV_1',.6),('M_VDIV_1','M_VDIV_2',.6),('M_VDIV_0','M_VDIV_2',1.2)]:
 REQ[((NET[:,None]==a)&(NET[None,:]==b))|((NET[:,None]==b)&(NET[None,:]==a))]=di
for n in ['MAINS_L','L_FUSED','L_PROTECTED']:
 REQ[((NET[:,None]==n)&(NET[None,:]=='MAINS_N'))|((NET[:,None]=='MAINS_N')&(NET[None,:]==n))]=3.2
REQ[(live[:,None]&selv[None,:])|(selv[:,None]&live[None,:])]=8.
REQ[(field[:,None]&live[None,:]&~field[None,:])|(live[:,None]&~field[:,None]&field[None,:])]=8.
# Outer-layer SMT pads on opposite sides need projected separation only for isolation.
REQ[(pside[:,None]!=pside[None,:])&~pth[:,None]&~pth[None,:]&(REQ<7.9)]=0
REQ[(NET[:,None]==NET[None,:])|(O[:,None]==O[None,:])|(NET[:,None]=='')|(NET[None,:]=='')]=0
npth=np.array([p.get('npth',False) for p in pads]);REQ[(npth[:,None]|npth[None,:])&(O[:,None]!=O[None,:])]=.33
REQ[REQ>0]+=.03
PB=np.zeros((NP,4)); BB=np.zeros((N,4)); NETGROUPS={n:np.flatnonzero(NET==n) for n in set(NET) if n and not n.startswith('unconnected-')}
FORPAD=[np.flatnonzero(O==i) for i in range(N)]
NETSFOR=[list({NET[k] for k in FORPAD[i] if NET[k] in NETGROUPS and len(NETGROUPS[NET[k]])>1}) for i in range(N)]

def rot(x,y,a):
 a=math.radians(a); c,s=math.cos(a),math.sin(a);return c*x+s*y,-s*x+c*y

def update(i):
 x,y,a=P[i];l,t,r,b=B[i];v=np.array([rot(px,py,a) for px,py in [(l,t),(l,b),(r,t),(r,b)]])
 BB[i]=[v[:,0].min()+x,v[:,1].min()+y,v[:,0].max()+x,v[:,1].max()+y]
 for k in FORPAD[i]:
  p=pads[k];dx,dy=rot(*p['pos'],a);w,h=p['size'];pa=math.radians(a+p['angle']);w,h=abs(math.cos(pa))*w+abs(math.sin(pa))*h,abs(math.sin(pa))*w+abs(math.cos(pa))*h
  PB[k]=[x+dx-w/2,y+dy-h/2,x+dx+w/2,y+dy+h/2]

for i in range(N):update(i)

def cost(i):
 b=BB[i];same=(SIDE==SIDE[i]);same[i]=False
 dx=np.maximum(BB[:,0]-b[2],b[0]-BB[:,2]);dy=np.maximum(BB[:,1]-b[3],b[1]-BB[:,3])
 # Maintain body separation; includes through-hole body obstruction on its mounted face.
 ov=np.maximum(0,.12-np.maximum(dx,dy)); val=1200*np.sum(ov[same]**2)
 # Mounting-hole exclusion cylinders projected onto both faces, screened as rectangles.
 for r in ['H1','H2','H3','H4']:
  j=IDX[r]
  if i==j:continue
  if r.startswith('H'):
   overlap=max(0,.2-max(dx[j],dy[j]));val+=2000*overlap**2
 k=FORPAD[i];a=PB[k];rx=np.maximum(PB[None,:,0]-a[:,None,2],a[:,None,0]-PB[None,:,2]);ry=np.maximum(PB[None,:,1]-a[:,None,3],a[:,None,1]-PB[None,:,3]);dist=np.hypot(np.maximum(rx,0),np.maximum(ry,0))
 gap=np.maximum(0,REQ[k]-dist);val+=1800*np.sum(gap**2)
 # Plated/locating holes must not penetrate an opposite-side body courtyard.
 mech=(pth|npth)&(O!=i)&(pside!=SIDE[i])
 mdx=np.maximum(PB[:,0]-b[2],b[0]-PB[:,2]);mdy=np.maximum(PB[:,1]-b[3],b[1]-PB[:,3]);mgap=np.maximum(0,.12-np.maximum(mdx,mdy));val+=1600*np.sum(mgap[mech]**2)
 # Body and pad border clearances.
 val+=3000*sum(max(0,z)**2 for z in [.4-b[0],.4-b[1],b[2]-(W-.4),b[3]-(H-.4)])
 val+=2000*np.sum(np.maximum(0,.7-a[:,0])**2+np.maximum(0,.7-a[:,1])**2+np.maximum(0,a[:,2]-(W-.7))**2+np.maximum(0,a[:,3]-(H-.7))**2)
 lo,top,hi,bot=regions[i];x,y=P[i,:2]
 val+=40*sum(max(0,z)**2 for z in [lo-x,top-y,x-hi,y-bot])
 # Anchor and approximate local net length keep functional blocks together.
 val+=.012*np.sum((P[i,:2]-anchors[i])**2)
 for net in NETSFOR[i]:
  q=NETGROUPS[net];px=(PB[q,0]+PB[q,2])/2;py=(PB[q,1]+PB[q,3])/2
  val+=.003*((px.max()-px.min())+(py.max()-py.min()))
 return val

MOV=[i for i,r in enumerate(REFS) if r not in fixed]
random.seed(261212)
start=time.time();best=1e99;bestP=None
# Progress and resume allow later runs to refine this same review placement.
resume=OUT/'placement.json'
if resume.exists() and json.loads(resume.read_text())['board_mm']==[W,H]:
 old=json.loads(resume.read_text())
 for i,r in enumerate(REFS):
  if r in old['components'] and r not in fixed:
   v=old['components'][r];P[i]=[*v['position_mm'],v['angle_deg']];update(i)
for stage in range(9):
 for step in range(16000):
  i=random.choice(MOV);prev=P[i].copy();old=cost(i);T=max(.015,8*(1-(step/16000))**3)*(.5**stage)
  sigma=[2.5,1.5,1,.6,.35,.2,.15,.1,.05][stage]
  if old>5 and random.random()<.08:
   lo,top,hi,bot=regions[i];P[i,0]=random.uniform(lo,hi);P[i,1]=random.uniform(top,bot);P[i,2]=random.choice([0,90,180,270])
  elif random.random()<.045 and stage<5:P[i,2]=(P[i,2]+random.choice([-90,90]))%360
  else:
   P[i,0]+=random.gauss(0,sigma);P[i,1]+=random.gauss(0,sigma)
  update(i);new=cost(i)
  if new>old and random.random()>math.exp(min(0,(old-new)/max(.001,T))):P[i]=prev;update(i)
 score=sum(cost(i) for i in MOV)
 data={'status':'placement trial; not manufacturing release','board_mm':[W,H], 'score':round(score,3),'components':{r:{'position_mm':[round(v,3) for v in P[i,:2]],'angle_deg':round(P[i,2],3),'side':D[r]['side'],'fixed':r in fixed} for i,r in enumerate(REFS)}}
 (OUT/'placement.json').write_text(json.dumps(data,indent=2)+'\n')
 print('stage',stage,'cost',round(score,2),'elapsed',round(time.time()-start,1),flush=True)
# Detailed top contributors are diagnostic, not an approval criterion.
print(sorted([(round(cost(i),3),REFS[i]) for i in MOV],reverse=True)[:20])
