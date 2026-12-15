import pcbnew as k,sys,json,math
def coord(p):return round(k.ToMM(p.x),5),round(k.ToMM(p.y),5)
def data(net):return net.startswith("USB_") and ("DP" in net or "DM" in net)
from collections import defaultdict
import xml.etree.ElementTree as et
import heapq
b=k.LoadBoard(sys.argv[1])
xml=et.parse(sys.argv[2])
srcpads={n.get('name'):sorted([s.get('ref')+'.'+s.get('pin') for s in n.findall('node')]) for n in xml.findall('.//nets/net') if n.get('name','').startswith('USB_')}
pads=defaultdict(list);loc={}
for f in b.GetFootprints():
 for p in f.Pads():
  if p.GetNetname().startswith('USB_'):
   ref=f.GetReference()+'.'+p.GetNumber()
   pads[p.GetNetname()].append(ref)
   loc[ref]=coord(p.GetPosition())
bad={n:dict(src=s,pcb=sorted(pads[n])) for n,s in srcpads.items() if s!=sorted(pads[n])}
graph=defaultdict(dict)
lens=defaultdict(float)
for t in b.GetTracks():
 net=t.GetNetname()
 if not data(net):continue
 assert t.GetLayerName()=='F.Cu' and t.GetClass()=='PCB_TRACK'
 p,q=coord(t.GetStart()),coord(t.GetEnd())
 length=math.dist(p,q)
 lens[net]+=length
 graph[p][q]=graph[q][p]=length
def dist(a,b):
 start,end=loc[a],loc[b];queue=[(0,start)];cost={start:0}
 while queue:
  current,p=heapq.heappop(queue)
  if p==end:return current
  for q,w in graph[p].items():
   trial=current+w
   if trial<cost.get(q,9999):cost[q]=trial;heapq.heappush(queue,(trial,q))
 raise ValueError((a,b))
summary={}
for plug in ('A','B'):
 pair={}
 for sig,contact,esd in [('DP','6','6'),('DM','7','4')]:
  pair[sig]=dist('J40.'+plug+contact,'D42.'+esd)+sum(lens[n] for n in ('USB_PROT_'+sig,'USB_'+sig,'USB_'+sig+'_MCU'))
 pair['mismatch_mm']=abs(pair['DP']-pair['DM']);summary[plug]=pair
totals={s:sum(v for n,v in lens.items() if s in n) for s in ('DP','DM')}
def report():
 print(json.dumps(dict(schematic_nets_checked=len(srcpads),pad_mismatches=bad,via_count=0,layer='F.Cu',lengths_mm=lens,total_trace_mm=totals,plug_path_mm=summary,pads={n:s for n,s in srcpads.items() if data(n)},note='Centreline lengths to routed endpoints, excluding component internals. Total includes both J40 contact branches. Impedance, signal quality, ground continuity and plug clearance require further verification.'),indent=2))
report()

assert not bad and len(lens)==8
