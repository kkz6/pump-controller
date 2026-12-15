"""Sample signal centerlines against actual native filled ground polygons on the neighboring layer.

Native pad, via and track copper on the reference net also count. Results
locate plane apertures for layout review; they are not an impedance estimate.
"""
from collections import defaultdict
import json
import math
import sys
import pcbnew as p
REFS={
  'USB_CONN_DP':('In1.Cu','GND'),'USB_CONN_DM':('In1.Cu','GND'),
  'USB_PROT_DP':('In1.Cu','GND'),'USB_PROT_DM':('In1.Cu','GND'),
  'USB_DP':('In1.Cu','GND'),'USB_DM':('In1.Cu','GND'),
  'USB_DP_MCU':('In1.Cu','GND'),'USB_DM_MCU':('In1.Cu','GND'),
  'M_XIN':('In4.Cu','M_GND'),'M_XOUT':('In4.Cu','M_GND'),
  'M_VINTA':('In4.Cu','M_GND'),'BUCK_SW':('In1.Cu','GND')}
b=p.LoadBoard(sys.argv[1]); by_layer={}
for lname,net in set(REFS.values()):
 l=b.GetLayerID(lname)
 fills=[z.GetFilledPolysList(l) for z in b.Zones() if not z.GetIsRuleArea() and z.IsOnLayer(l) and z.GetNetname()==net]
 shapes=[t.GetEffectiveShape(l) for t in b.GetTracks() if t.GetNetname()==net and t.IsOnLayer(l)]
 for f in b.GetFootprints():
  for pa in f.Pads():
   if pa.GetNetname()==net and pa.IsOnLayer(l):shapes.append(pa.GetEffectiveShape(l))
 by_layer[lname,net]=(fills,shapes)
out=defaultdict(lambda:{'trace_length_mm':0,'sampled_unreferenced_mm':0,'sample_gaps':[],'unexpected_layers':[]})
for t in b.GetTracks():
 n=t.GetNetname()
 if n not in REFS or t.GetClass()!='PCB_TRACK':continue
 ref=REFS[n];ln=t.GetLayerName()
 if ln!=('F.Cu' if ref[0]=='In1.Cu' else 'B.Cu'):
  out[n]['unexpected_layers'].append(ln);continue
 fills,shapes=by_layer[ref]
 x,y=tuple(t.GetStart());xe,ye=tuple(t.GetEnd())
 length=t.GetLength()/1e6;num=max(1,math.ceil(length/.05));out[n]['trace_length_mm']+=length
 run=0;first=None
 for j in range(num):
  f=(j+.5)/num;q=p.VECTOR2I(round(x+f*(xe-x)),round(y+f*(ye-y)))
  connected=any(z.Contains(q) for z in fills) or any(s.Collide(q) for s in shapes)
  if not connected:
   out[n]['sampled_unreferenced_mm']+=length/num
   if not run:first=tuple(round(k/1e6,3) for k in (q.x,q.y))
   run+=1
  if run and (connected or j==num-1):
   out[n]['sample_gaps'].append({'start':first,'length_mm':round(run*length/num,3)})
   run=0
for n,d in out.items():
 d['trace_length_mm']=round(d['trace_length_mm'],3);d['sampled_unreferenced_mm']=round(d['sampled_unreferenced_mm'],3);d['unexpected_layers']=sorted(set(d['unexpected_layers']))
print(json.dumps(out,indent=2))
