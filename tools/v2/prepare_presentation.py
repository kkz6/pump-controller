"""Create an ignored plotting-only copy with readable fabrication references.

This changes drawing text only; the V2 review project is not modified.
"""
import json,os
from pathlib import Path
import pcbnew
ROOT=Path(__file__).resolve().parents[2];DST=ROOT/'build/v2-view';DST.mkdir(parents=True,exist_ok=True)
b=pcbnew.LoadBoard(str(ROOT/'hardware/v2/main/pump-direct.kicad_pcb'))
for f in b.GetFootprints():
 f.Reference().SetVisible(False);f.Value().SetVisible(False)
 if f.GetReference() in ['U1','U2','U3','U21','U22','U33','J1','J10','J20','J21','J30','J35','J32','J40','J41','J2','K1','K2','F1','RV1','R1','L1','C1']:
  # Non-electrical plot annotation centred on the nominal body.
  import math
  d=json.loads((ROOT/'verification/compact-v2/baseline-geometry.json').read_text())[f.GetReference()]
  x0,y0,x1,y1=d['body'];a=math.radians(f.GetOrientationDegrees());x,y=(x0+x1)/2,(y0+y1)/2
  p=f.GetPosition();xx=p.x+pcbnew.FromMM(math.cos(a)*x+math.sin(a)*y);yy=p.y+pcbnew.FromMM(-math.sin(a)*x+math.cos(a)*y)
  t=pcbnew.PCB_TEXT(b);t.SetText(f.GetReference());t.SetLayer(pcbnew.F_Fab);t.SetPosition(pcbnew.VECTOR2I(round(xx),round(yy)));t.SetTextSize(pcbnew.VECTOR2I(pcbnew.FromMM(.9),pcbnew.FromMM(.9)));t.SetTextThickness(pcbnew.FromMM(.15));b.Add(t)
# Remove fields from fabrication graphics too: part Value fields above are hidden;
# original footprint text uses ${REFERENCE} in some library models.
for f in b.GetFootprints():
 for g in f.GraphicalItems():
  if g.GetClass()=='PCB_TEXT' and g.GetLayer() in [pcbnew.F_Fab,pcbnew.B_Fab]:g.SetVisible(False)
# Clear field strings in this drawing-only copy because KiCad can force their
# plotting even when their visibility flag is off. The source PCB is untouched.
for f in b.GetFootprints():
 f.Reference().SetText('');f.Value().SetText('')
# Absolute model paths for this plotting copy only.
for f in b.GetFootprints():
 for m in f.Models():m.m_Filename=m.m_Filename.replace('${KIPRJMOD}',str(ROOT/'hardware/v2/main'))
pcbnew.SaveBoard(str(DST/'main.kicad_pcb'),b)
print(DST/'main.kicad_pcb')
