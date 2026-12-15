"""Check preservation and explicitly report the incomplete routing of V2."""
import json,math,hashlib,importlib.util
from pathlib import Path
import pcbnew
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'verification/compact-v2'
b=pcbnew.LoadBoard(str(ROOT/'hardware/v2/main/pump-direct.kicad_pcb'));fps={f.GetReference():f for f in b.GetFootprints()};groups={g.GetName():g for g in b.Groups()}
copychecks={}
for name in ['main','panel']:
 for p in (ROOT/'hardware'/name).glob('*'):
  if p.is_file() and (p.suffix in ['.kicad_sch','.kicad_pro','.kicad_dru'] or p.name=='bom.csv'):
   q=ROOT/'hardware/v2'/name/p.name
   assert p.read_bytes()==q.read_bytes(),str(q)
   copychecks[str(q.relative_to(ROOT))]=hashlib.sha256(q.read_bytes()).hexdigest()
markers={}
for name,g in groups.items():
 if not name.startswith(('IC_PIN1_','POL_PIN1_')):continue
 ref=name.rsplit('_',1)[1];fp=fps[ref];pad=next(p for p in fp.Pads() if p.GetNumber()=='1');shape=list(g.GetItems())[0];points=list(shape.GetPolyShape().Outline(0).CPoints());tip=points[0];bx,by=(points[1].x+points[2].x)/2,(points[1].y+points[2].y)/2
 dx,dy=tip.x-bx,tip.y-by;tx,ty=pad.GetPosition().x-tip.x,pad.GetPosition().y-tip.y
 assert dx*tx+dy*ty>0 and abs(dx*ty-dy*tx)<2e6,(name,'arrow does not point to actual pad 1')
 assert shape.GetLayer()==(pcbnew.F_SilkS if fp.GetLayer()==pcbnew.F_Cu else pcbnew.B_SilkS)
 markers[ref]={'pad1_net':pad.GetNetname(),'side':fp.GetLayerName()}
ics={r for r in fps if r.startswith('U')};assert ics.issubset(markers)
spec=importlib.util.spec_from_file_location('pol',ROOT/'tools/check_polarity_markers.py');mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
reg=json.loads((ROOT/'tools/data/polarity-markers.json').read_text())['main'];bars={}
for ref,rule in reg['cathode_bar_parts'].items():
 bars[ref]=mod.cathode_bars(b,fps[ref],rule);assert bars[ref],ref
assert fps['C1'].FindPadByNumber('1').GetNetname()==reg['positive_marks']['C1']['positive_net']
assert 'POL_PLUS_C1' in groups
report=json.loads((OUT/'main-drc.json').read_text());assert not report['violations'],report['violations'];assert not report['schematic_parity']
assert len(report['unconnected_items'])>0,'Placement draft unexpectedly claims complete routing'
field_unconnected=[v for v in report['unconnected_items'] if any('CTRL_A_' in x.get('description','') or 'CTRL_B_' in x.get('description','') for x in v['items'])]
assert not field_unconnected,field_unconnected
field={}
for tr in b.GetTracks():
 assert tr.GetNetname().startswith(('CTRL_A_','CTRL_B_'))
 assert tr.GetClass()=='PCB_TRACK' and abs(pcbnew.ToMM(tr.GetWidth())-2.8)<1e-6
 field.setdefault(tr.GetNetname(),set()).add(tr.GetLayerName())
assert len(field)==6 and all(s=={'F.Cu','B.Cu'} for s in field.values())
res={'status':'PLACEMENT REVIEW ONLY; incomplete routing is a release blocker','board_sha256':hashlib.sha256((ROOT/'hardware/v2/main/pump-direct.kicad_pcb').read_bytes()).hexdigest(),'copied_electrical_sources_sha256':copychecks,'ERC_violations':sum(len(s['violations']) for s in json.loads((OUT/'main-erc.json').read_text())['sheets']),'placement_DRC_violations':0,'schematic_parity_issues':0,'unconnected_items':len(report['unconnected_items']),'field_unconnected_items':0,'field_routes_on_both_outer_layers':{n:sorted(v) for n,v in field.items()},'field_route_width_mm':2.8,'pin1_markers':markers,'cathode_bars':bars,'capacitor_positive_mark_retained':True,'thermal_or_switching_qualification':False,'starter_fit_verified':False,'manufacturing_release':False}
assert res['ERC_violations']==0
(OUT/'validation-summary.json').write_text(json.dumps(res,indent=2)+'\n')
print('PASS: unchanged electrical sources; correct assembly markers; zero placement DRC/parity violations; all six contact nets connected on both outer layers at 2.8 mm. NOT RELEASED:',res['unconnected_items'],'unconnected items remain.')
