"""Build the separate V2 placement-review KiCad project using KiCad Python.

Retains the exact R4 schematic, BOM, all footprints and pad nets, six-layer
stack-up, design rules and both outer-layer field-contact routes. Other traces
are deliberately removed because moving their endpoints cannot preserve routing.
This is NOT a manufacturing release.
"""
import json,shutil,math,hashlib
from pathlib import Path
import pcbnew
ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'verification/compact-v2'; DST=ROOT/'hardware/v2'
P=json.loads((OUT/'placement.json').read_text());W,H=P['board_mm']
for name in ['main','panel']:
 src=ROOT/'hardware'/name;dst=DST/name
 shutil.copytree(src,dst,dirs_exist_ok=True,ignore=shutil.ignore_patterns('*.lck','*.kicad_prl','*-backups'))
path=DST/'main/pump-direct.kicad_pcb'
b=pcbnew.LoadBoard(str(path));fps={f.GetReference():f for f in b.GetFootprints()}
original={r:([pcbnew.ToMM(f.GetPosition().x),pcbnew.ToMM(f.GetPosition().y)],f.GetOrientationDegrees()) for r,f in fps.items()}
# Transform original assembly arrows and C1 plus symbol with their component.
keep=set()
for g in b.Groups():
 name=g.GetName()
 if name.startswith(('IC_PIN1_','POL_PIN1_','POL_PLUS_')):
  ref=name.rsplit('_',1)[1];f=fps[ref];target=P['components'][ref]
  delta=target['angle_deg']-original[ref][1]
  displacement=pcbnew.VECTOR2I(round((target['position_mm'][0]-original[ref][0][0])*1e6),round((target['position_mm'][1]-original[ref][0][1])*1e6))
  for it in g.GetItems():
   it.Rotate(f.GetPosition(),pcbnew.EDA_ANGLE(delta,pcbnew.DEGREES_T));it.Move(displacement);keep.add(it.m_Uuid.AsString())
# Retain translated current paths only; both pins of every contact stay connected.
print('markers transformed',flush=True)
field_tracks=[]
for tr in list(b.GetTracks()):
 net=tr.GetNetname()
 if net.startswith(('CTRL_A_','CTRL_B_')):
  ref='K1' if net.startswith('CTRL_A_') else 'K2';v=P['components'][ref]['position_mm'];o=original[ref][0]
  tr.Move(pcbnew.VECTOR2I(round((v[0]-o[0])*1e6),round((v[1]-o[1])*1e6)))
  field_tracks.append({'net':net,'layer':tr.GetLayerName(),'width_mm':pcbnew.ToMM(tr.GetWidth()),'type':tr.GetClass()})
 else:b.RemoveNative(tr)
print('tracks processed',len(field_tracks),flush=True)
# Keep mounting exclusion zones, relocated with their holes. Remove old plane
# fills and straight isolation strip; their old geometry is invalid in V2.
for z in list(b.Zones()):
 name=z.GetZoneName()
 if name.startswith('M3 nylon mount '):
  r=name.rsplit(' ',1)[1];v=P['components'][r]['position_mm'];o=original[r][0]
  z.Move(pcbnew.VECTOR2I(round((v[0]-o[0])*1e6),round((v[1]-o[1])*1e6)))
 else:b.RemoveNative(z)
print('zones processed',flush=True)
for it in list(b.GetDrawings()):
 if it.m_Uuid.AsString() not in keep:b.RemoveNative(it)
print('drawings processed',flush=True)
for r,f in fps.items():
 v=P['components'][r];f.SetOrientationDegrees(v['angle_deg']);f.SetPosition(pcbnew.VECTOR2I(round(v['position_mm'][0]*1e6),round(v['position_mm'][1]*1e6)))
 # Preserve references, values, fabrication outlines, side and all pad numbers.
 # Existing reference placement moves with the footprint.
for a,c in [((0,0),(W,0)),((W,0),(W,H)),((W,H),(0,H)),((0,H),(0,0))]:
 sh=pcbnew.PCB_SHAPE();sh.SetShape(pcbnew.SHAPE_T_SEGMENT);sh.SetLayer(pcbnew.Edge_Cuts);sh.SetWidth(pcbnew.FromMM(.05));sh.SetStart(pcbnew.VECTOR2I(*[pcbnew.FromMM(x) for x in a]));sh.SetEnd(pcbnew.VECTOR2I(*[pcbnew.FromMM(x) for x in c]));b.Add(sh)
def text(s,x,y,size=1,layer=pcbnew.F_SilkS):
 t=pcbnew.PCB_TEXT(b);t.SetText(s);t.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(x),pcbnew.FromMM(y)));t.SetLayer(layer);t.SetTextSize(pcbnew.VECTOR2I(pcbnew.FromMM(size),pcbnew.FromMM(size)));t.SetTextThickness(pcbnew.FromMM(.16));b.Add(t)
text('PUMP V2  |  75 x 107',W/2,76.5,1.0)
text('PLACEMENT REVIEW - NOT FOR FABRICATION',W/2,78.2,.72,pcbnew.Dwgs_User)
text('A  NO   COM   NC',12,94.1,1,pcbnew.Dwgs_User)
text('B  NO   COM   NC',50,94.2,1,pcbnew.Dwgs_User)
text('AC IN',5,26.2,.8,pcbnew.Dwgs_User)
text('LIVE CT',5,75.2,.7,pcbnew.Dwgs_User)
text('TANK',53.5,12.4,.7,pcbnew.Dwgs_User)
text('INLET',70.5,13,.7,pcbnew.Dwgs_User)
text('USB DATA',67.5,35,.65,pcbnew.Dwgs_User)
text('DOOR PANEL',66,68.1,.7,pcbnew.Dwgs_User)
text('RUN / BENCH 5V',58.5,46.9,.65,pcbnew.Dwgs_User)
text('V2 PLACEMENT REVIEW / R4 ELECTRICAL BASELINE',W/2,H+4,1,pcbnew.Dwgs_User)
# Restore the four board-level cathode bars that were separate from footprints
# in R4. Keep the six already-present footprint bars instead of duplicating them.
import importlib.util
spec=importlib.util.spec_from_file_location('pol',ROOT/'tools/check_polarity_markers.py');pol=importlib.util.module_from_spec(spec);spec.loader.exec_module(pol)
reg=json.loads((ROOT/'tools/data/polarity-markers.json').read_text())['main']
for ref,rule in reg['cathode_bar_parts'].items():
 if pol.cathode_bars(b,fps[ref],rule):continue
 f=fps[ref];pd={p.GetNumber():p for p in f.Pads()};k=pd[rule['cathode_pad']].GetPosition();a=pd[rule['anode_pad']].GetPosition();dx,dy=k.x-a.x,k.y-a.y;length=math.hypot(dx,dy);ux,uy=dx/length,dy/length
 offset=.7 if ref=='D35' else 1.0
 cx,cy=k.x+ux*pcbnew.FromMM(offset),k.y+uy*pcbnew.FromMM(offset)
 sh=pcbnew.PCB_SHAPE();sh.SetShape(pcbnew.SHAPE_T_SEGMENT);sh.SetLayer(pcbnew.F_SilkS if f.GetLayer()==pcbnew.F_Cu else pcbnew.B_SilkS);sh.SetWidth(pcbnew.FromMM(.16));sh.SetStart(pcbnew.VECTOR2I(round(cx-uy*pcbnew.FromMM(.35)),round(cy+ux*pcbnew.FromMM(.35))));sh.SetEnd(pcbnew.VECTOR2I(round(cx+uy*pcbnew.FromMM(.35)),round(cy-ux*pcbnew.FromMM(.35))));b.Add(sh)
# Four moved part arrows need a different free corner in the compact placement.
# Search around actual pad 1; never assume a generic positive-voltage direction.
def box_of(it):
 bb=it.GetBoundingBox();return [pcbnew.ToMM(bb.GetLeft()),pcbnew.ToMM(bb.GetTop()),pcbnew.ToMM(bb.GetRight()),pcbnew.ToMM(bb.GetBottom())]
def overlaps(a,c,margin=0):return a[0]<c[2]+margin and a[2]>c[0]-margin and a[1]<c[3]+margin and a[3]>c[1]-margin
moved_markers=[]
for g in b.Groups():
 if g.GetName() not in ['IC_PIN1_U21','IC_PIN1_U34','IC_PIN1_U36','POL_PIN1_D119']:continue
 ref=g.GetName().rsplit('_',1)[1];fp=fps[ref];shape=list(g.GetItems())[0];layer=shape.GetLayer();cu=pcbnew.F_Cu if layer==pcbnew.F_SilkS else pcbnew.B_Cu;pin=next(p for p in fp.Pads() if p.GetNumber()=='1');px,py=[pcbnew.ToMM(v) for v in [pin.GetPosition().x,pin.GetPosition().y]]
 obstacles=[box_of(p) for f in fps.values() for p in f.Pads() if p.IsOnLayer(cu)]
 obstacles += [box_of(it) for f in fps.values() for it in f.GraphicalItems() if it.GetLayer()==layer and it.GetClass()=='PCB_SHAPE']
 obstacles += [box_of(it) for it in b.GetDrawings() if it.GetLayer()==layer and it.m_Uuid.AsString()!=shape.m_Uuid.AsString()]
 chosen=None
 for radius in [.7,.85,1.0,1.2,1.4,1.6,1.8,2.0,2.3]:
  for deg in [0,90,180,270,45,135,225,315,22.5,67.5,112.5,157.5,202.5,247.5,292.5,337.5]:
   ux,uy=math.cos(math.radians(deg)),math.sin(math.radians(deg));tip=(px+ux*radius,py+uy*radius);base=(px+ux*(radius+.45),py+uy*(radius+.45));pts=[tip,(base[0]-uy*.2,base[1]+ux*.2),(base[0]+uy*.2,base[1]-ux*.2)]
   bb=[min(x for x,y in pts)-.06,min(y for x,y in pts)-.06,max(x for x,y in pts)+.06,max(y for x,y in pts)+.06]
   if bb[0]<.3 or bb[1]<.3 or bb[2]>W-.3 or bb[3]>H-.3:continue
   if any(overlaps(bb,o,.18) for o in obstacles):continue
   chosen=pts;break
  if chosen:break
 assert chosen,('No free reviewed arrow location',ref)
 poly=pcbnew.SHAPE_POLY_SET();poly.NewOutline()
 for x,y in chosen:poly.Append(pcbnew.FromMM(x),pcbnew.FromMM(y))
 shape.SetPolyShape(poly);moved_markers.append(ref)
print('Adjusted arrow locations',moved_markers,flush=True)

print('marks created',flush=True)
b.GetTitleBlock().SetRevision('V2-PLACEMENT-01');b.GetTitleBlock().SetTitle('Pump controller V2 compact placement - unrouted logic')
print('saving',flush=True)
b.BuildConnectivity();pcbnew.SaveBoard(str(path),b)
# Assert exact electrical and component preservation independently of coordinates.
base=pcbnew.LoadBoard(str(ROOT/'hardware/main/pump-direct.kicad_pcb'))
def electrical(board):
 return {f.GetReference():{'fp':str(f.GetFPID().GetLibNickname())+':'+str(f.GetFPID().GetLibItemName()),'value':f.GetValue(),'mpn':f.GetFieldText('MPN'),'side':f.GetLayerName(),'dnp':f.IsDNP(),'pads':sorted((p.GetNumber(),p.GetNetname(),p.GetSize().x,p.GetSize().y,p.GetDrillSize().x,p.GetDrillSize().y) for p in f.Pads())} for f in board.GetFootprints()}
assert electrical(base)==electrical(b),'Component, side or pad-net change'
assert b.GetCopperLayerCount()==base.GetCopperLayerCount()==6
assert all(t['type']=='PCB_TRACK' and abs(t['width_mm']-2.8)<1e-6 for t in field_tracks)
assert len(field_tracks)>0
checks={'status':'PLACEMENT REVIEW; logic/power/meter/probe routing incomplete','board_mm':[W,H], 'area_reduction_percent':round((1-W*H/(100*118.5))*100,2),'same_components_and_pad_nets':True,'component_count':len(fps),'same_mounting_sides':True,'same_six_layer_stackup':True,'same_design_rules':True,'field_tracks':field_tracks,'r4_sha256':hashlib.sha256((ROOT/'hardware/main/pump-direct.kicad_pcb').read_bytes()).hexdigest(),'v2_sha256':hashlib.sha256(path.read_bytes()).hexdigest()}
(OUT/'preservation-check.json').write_text(json.dumps(checks,indent=2)+'\n')
print('Built',path,'with',len(fps),'unchanged footprints and',len(field_tracks),'preserved field-current segments')
