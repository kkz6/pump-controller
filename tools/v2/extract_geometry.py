import pcbnew,json,csv,math
from pathlib import Path
b=pcbnew.LoadBoard('hardware/main/pump-direct.kicad_pcb')
sheets={r['Reference']:r['Sheet'] for r in csv.DictReader(open('hardware/main/bom.csv'))}
pro=json.load(open('hardware/main/pump-direct.kicad_pro'))
classes={}
for it in pro['net_settings']['netclass_patterns']:
 classes.setdefault(it['pattern'],[]).append(it['netclass'])
def mm(v): return pcbnew.ToMM(v)
def xy(v): return [mm(v.x),mm(v.y)]
res={}
for f in b.GetFootprints():
 pos=xy(f.GetPosition()); ang=f.GetOrientationDegrees()
 def local(pt):
  x,y=xy(pt); a=math.radians(ang)
  dx,dy=x-pos[0],y-pos[1]
  return [math.cos(a)*dx-math.sin(a)*dy,math.sin(a)*dx+math.cos(a)*dy]
 pads=[]
 for p in f.Pads():
  pads.append({'number':p.GetNumber(),'net':p.GetNetname(),'classes':classes.get(p.GetNetname(),[]),'pos':local(p.GetPosition()),'size':xy(p.GetSize()),'angle':p.GetOrientationDegrees()-ang,'pth':p.GetAttribute()==pcbnew.PAD_ATTRIB_PTH,'npth':p.GetAttribute()==pcbnew.PAD_ATTRIB_NPTH,'drill':xy(p.GetDrillSize()),'layers':[p.IsOnLayer(pcbnew.F_Cu),p.IsOnLayer(pcbnew.B_Cu)]})
 layer=pcbnew.F_Fab if f.GetLayer()==pcbnew.F_Cu else pcbnew.B_Fab
 points=[]
 for it in f.GraphicalItems():
  if it.GetLayer()!=layer or it.GetClass()!='PCB_SHAPE':continue
  if it.GetShape() in (pcbnew.SHAPE_T_SEGMENT,pcbnew.SHAPE_T_RECT):
   points.extend([local(it.GetStart()),local(it.GetEnd())])
  elif it.GetShape()==pcbnew.SHAPE_T_POLY:
   ps=it.GetPolyShape()
   for i in range(ps.OutlineCount()):points.extend(local(p) for p in ps.Outline(i).CPoints())
  elif it.GetShape()==pcbnew.SHAPE_T_CIRCLE:
   c=local(it.GetCenter()); r=mm(it.GetRadius());points.extend([[c[0]-r,c[1]-r],[c[0]+r,c[1]+r]])
 if not points:
  for p in pads:
   x,y=p['pos']; w,h=p['size'];points.extend([[x-w/2,y-h/2],[x+w/2,y+h/2]])
 bbox=[min(p[0] for p in points),min(p[1] for p in points),max(p[0] for p in points),max(p[1] for p in points)]
 res[f.GetReference()]={'pos':pos,'angle':ang,'side':'F' if f.GetLayer()==pcbnew.F_Cu else 'B','body':bbox,'courtyard':None,'pads':pads,'sheet':sheets.get(f.GetReference(),'mechanical'),'dnp':f.IsDNP(),'fp':str(f.GetFPID().GetLibItemName()),'value':f.GetValue()}
# Export courtyard boxes as a conservative packing envelope.
for f in b.GetFootprints():
 layer=pcbnew.F_CrtYd if f.GetLayer()==pcbnew.F_Cu else pcbnew.B_CrtYd
 pos=xy(f.GetPosition()); ang=math.radians(f.GetOrientationDegrees());points=[]
 for it in f.GraphicalItems():
  if it.GetLayer()!=layer or it.GetClass()!='PCB_SHAPE':continue
  if it.GetShape() in (pcbnew.SHAPE_T_SEGMENT,pcbnew.SHAPE_T_RECT):points.extend([xy(it.GetStart()),xy(it.GetEnd())])
  elif it.GetShape()==pcbnew.SHAPE_T_CIRCLE:
   cx,cy=xy(it.GetCenter());r=mm(it.GetRadius());points.extend([[cx-r,cy-r],[cx+r,cy+r]])
  elif it.GetShape()==pcbnew.SHAPE_T_POLY:
   ps=it.GetPolyShape()
   for i in range(ps.OutlineCount()):points.extend(xy(p) for p in ps.Outline(i).CPoints())
 if points:
  pts=[(math.cos(ang)*(x-pos[0])-math.sin(ang)*(y-pos[1]),math.sin(ang)*(x-pos[0])+math.cos(ang)*(y-pos[1])) for x,y in points]
  res[f.GetReference()]['courtyard']=[min(x for x,y in pts),min(y for x,y in pts),max(x for x,y in pts),max(y for x,y in pts)]
Path('verification/compact-v2/baseline-geometry.json').write_text(json.dumps(res,indent=2))
print('Extracted',len(res),'footprints')
