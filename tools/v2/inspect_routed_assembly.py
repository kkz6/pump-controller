"""Compare assembly, component selection, electrical nets and silkscreen with R4."""
import hashlib
import json
import math
import sys
from pathlib import Path

import pcbnew as k

repo = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(repo / 'tools'))
from check_polarity_markers import cathode_bars

def inventory(board):
    return {f.GetReference(): (f.GetValue(), f.GetFieldText('MPN'), f.GetFPIDAsString(),
                               f.IsDNP(), f.GetLayerName(),
                               sorted((p.GetNumber(), p.GetNetname()) for p in f.Pads()))
            for f in board.GetFootprints()}

boardfile = Path(sys.argv[1])
board = k.LoadBoard(str(boardfile))
r4 = k.LoadBoard(str(repo / 'hardware/main/pump-direct.kicad_pcb'))
assert inventory(board) == inventory(r4), 'component, footprint, value, side, DNP or pad-net mismatch'
markers = {g.GetName(): g for g in board.Groups()}
fps = {f.GetReference(): f for f in board.GetFootprints()}
base_groups = {g.GetName() for g in r4.Groups() if g.GetName().startswith(('IC_PIN1_', 'POL_PIN1_', 'POL_PLUS_'))}
assert base_groups <= markers.keys(), sorted(base_groups - markers.keys())
def positive_mark_offsets(design):
    fp = design.FindFootprintByReference('C1')
    pad = fp.FindPadByNumber('1').GetPosition()
    angle = math.radians(fp.GetOrientationDegrees())
    group = next(g for g in design.Groups() if g.GetName()=='POL_PLUS_C1')
    def relative(point):
        d = point - pad
        return (round(d.x*math.cos(angle) - d.y*math.sin(angle)),
                round(d.x*math.sin(angle) + d.y*math.cos(angle)))
    return sorted((s.GetLayerName(), s.GetText(), relative(s.GetPosition()))
                  for s in group.GetItems())

assert positive_mark_offsets(board) == positive_mark_offsets(r4), 'C1 positive mark offset'
failures = []
for name in sorted(base_groups):
    f = fps[name.split('_')[-1]]
    shapes = list(markers[name].GetItems())
    if name == 'POL_PLUS_C1':
        assert f.FindPadByNumber('1').GetNetname() == '+5V'
        continue
    tip, a, b = list(shapes[0].GetPolyShape().Outline(0).CPoints())
    pin = f.FindPadByNumber('1').GetPosition()
    dx, dy = tip.x - (a.x + b.x)/2, tip.y - (a.y + b.y)/2
    tx, ty = pin.x - tip.x, pin.y - tip.y
    alignment = (dx*tx + dy*ty) / (math.hypot(dx,dy)*math.hypot(tx,ty))
    if alignment < .999 or shapes[0].GetLayer() != (k.F_SilkS if f.GetLayer()==k.F_Cu else k.B_SilkS):
        failures.append((name, round(alignment,4)))
rule = json.loads((repo/'tools/data/polarity-markers.json').read_text())['main']
bars = {r: cathode_bars(board, fps[r], v) for r,v in rule['cathode_bar_parts'].items()}
assert all(bars.values()), [r for r, v in bars.items() if not v]
edges = [p for s in board.GetDrawings() if s.GetLayer() == k.Edge_Cuts for p in (s.GetStart(), s.GetEnd())]
bounds = [min(p.x for p in edges), min(p.y for p in edges), max(p.x for p in edges), max(p.y for p in edges)]
w, h = (bounds[2]-bounds[0])/1e6, (bounds[3]-bounds[1])/1e6
report = dict(board_sha256=hashlib.sha256(boardfile.read_bytes()).hexdigest(), board_mm=[w,h],
              same_component_and_pad_inventory_as_r4=True, footprint_count=len(fps), pin1_marker_errors=failures,
              marker_groups=len(base_groups), checked_cathode_bars=sorted(bars), positive_mark='C1',
              drill_centers_from_top_left_mm={r:[(fps[r].GetPosition().x-bounds[0])/1e6,
                  (fps[r].GetPosition().y-bounds[1])/1e6] for r in ('H1','H2','H3','H4')})
protected_supply_nets = ('MAINS_L','MAINS_N','L_FUSED','L_PROTECTED','PSU_5V_RAW')
def minimum_widths(design):
    return {net: min(k.ToMM(t.GetWidth()) for t in design.GetTracks()
                     if t.GetClass() == 'PCB_TRACK' and t.GetNetname() == net)
            for net in protected_supply_nets}
reference_widths = minimum_widths(r4)
actual_widths = minimum_widths(board)
assert all(actual_widths[n] >= reference_widths[n] for n in protected_supply_nets), actual_widths
report['minimum_supply_track_width_mm'] = actual_widths
report['baseline_minimum_supply_track_width_mm'] = reference_widths
report['unchanged_source_files'] = {}
for source in sorted((repo / 'hardware/main').iterdir()):
    if source.suffix not in ('.kicad_sch','.kicad_dru','.kicad_pro') and source.name != 'bom.csv':
        continue
    candidate = boardfile.parent / source.name
    assert candidate.read_bytes() == source.read_bytes(), source.name
    report['unchanged_source_files'][source.name] = hashlib.sha256(source.read_bytes()).hexdigest()
Path(sys.argv[2]).write_text(json.dumps(report,indent=2)+'\n')
print(w,h,failures)
assert not failures, failures
