"""Compare the saved V2.2 and V3 controller projects with KiCad's Python.

Usage: python3 audit_power.py BASE_DIR CANDIDATE_DIR REPORT.json

Run after filling and saving zones. Compares board geometry in absolute nm and
requires the two supply nets to be connected. Run native DRC and projected
spacing separately. This comparison cannot verify fabrication, copper weight,
insulation ratings, switching current, relay life or thermal performance.
"""
import argparse
from collections import Counter, defaultdict
import csv
from fnmatch import fnmatchcase
import hashlib
import json
from pathlib import Path

import pcbnew as pcb

DOMAINS = ('STARTER_FIELD', 'LIVE')
SHEETS = {'power', 'meter_ic', 'meter_inputs', 'meter_isolation',
          'relay_protection_1', 'relay_protection_2', 'service_inhibit'}
REQUIRED = {'K1', 'K2', 'J30', 'J35', 'U1', 'J1', 'F1', 'R1', 'RV1', 'U11',
            'D31', 'D32', 'Q30', 'Q31', 'U30', 'U31', 'U32', 'U34', 'J41'}
RAILS = ('PSU_5V_RAW', '+5V_CMD')
FIELD = {f'CTRL_{ch}_{contact}' for ch in 'AB' for contact in ('NC', 'NO', 'COM')}
LAYERS = ['F.Cu', 'In1.Cu', 'In2.Cu', 'In3.Cu', 'In4.Cu', 'B.Cu']


def digest(data):
    return hashlib.sha256(data).hexdigest()


def encode(data):
    return json.dumps(data, sort_keys=True, separators=(',', ':'))


def xy(v):
    return v.x, v.y


def polygons(poly):
    # Ignore serialization order, start vertex and winding. Retain every point.
    def ring(line):
        points = [xy(pt) for pt in line.CPoints()]
        if len(points) > 1 and points[0] == points[-1]:
            points.pop()
        first = min(points)
        return min(seq[i:] + seq[:i] for seq in (points, points[::-1])
                   for i, p in enumerate(seq) if p == first)

    data = sorted((ring(poly.COutline(i)), sorted(ring(poly.CHole(i, j))
                  for j in range(poly.HoleCount(i)))) for i in range(poly.OutlineCount()))
    return len(data), digest(encode(data).encode())


def pad_record(fp, p, layers):
    # Include pad-stack dimensions, shape, angle, offsets and actual per-layer
    # copper polygons. The latter also cover chamfers and custom primitives.
    stack = []
    for layer, name in layers:
        if not p.IsOnLayer(layer):
            continue
        outline = pcb.SHAPE_POLY_SET()
        p.TransformShapeToPolygon(outline, layer, 0, 1000, pcb.ERROR_OUTSIDE)
        stack.append((name, p.GetShape(layer), xy(p.GetSize(layer)), xy(p.GetOffset(layer)),
                      p.GetRoundRectCornerRadius(layer), polygons(outline)))
    return ('pad', fp.GetReference(), p.GetNumber(), xy(p.GetPosition()),
            p.GetOrientationDegrees() % 360, p.GetAttribute(), p.GetDrillShape(),
            xy(p.GetDrillSize()), p.GetUnconnectedLayerMode(), stack)


def route_record(item, layers):
    if item.GetClass() == 'PCB_VIA':
        return ('via', xy(item.GetPosition()), item.GetViaType(), item.GetDrillValue(),
                item.TopLayer(), item.BottomLayer(),
                [(name, item.GetWidth(layer)) for layer, name in layers if item.IsOnLayer(layer)])
    assert item.GetClass() in ('PCB_TRACK', 'PCB_ARC'), item.GetClass()
    ends = sorted([xy(item.GetStart()), xy(item.GetEnd())])
    mid = xy(item.GetMid()) if item.GetClass() == 'PCB_ARC' else None
    return ('track', item.GetLayerName(), item.GetWidth(), ends, mid)


def inventory(project, board, errors):
    fps = {fp.GetReference(): fp for fp in board.GetFootprints()}
    result = {}
    with (project/'bom.csv').open(encoding='utf-8-sig', newline='') as stream:
        for row in csv.DictReader(stream):
            ref = row['Reference']
            if row['Sheet'] not in SHEETS and ref not in REQUIRED:
                continue
            if ref in result:
                errors.append(f'{ref} repeated in BOM')
            if ref not in fps:
                errors.append(f'{ref} absent from PCB')
                continue
            fp = fps[ref]
            part = dict(Value=fp.GetValue(), MPN=fp.GetFieldText('MPN'),
                        Footprint=fp.GetFPIDAsString(), DNP=str(fp.IsDNP()))
            for field, value in part.items():
                if value != row[field]:
                    errors.append(f'{ref} BOM/PCB {field} differ')
            part['pins'] = sorted((p.GetNumber(), p.GetNetname()) for p in fp.Pads())
            result[ref] = part
    for ref in sorted(REQUIRED - result.keys()):
        errors.append(f'{ref} missing from required power BOM')
    for ref in ('U35', 'C76', 'U36', 'C77'):
        if (ref in fps) != (ref in result):
            errors.append(f'{ref} BOM and PCB disagree about presence')
    return result


def inspect(project):
    path = project/'pump-direct.kicad_pcb'
    pro = project/'pump-direct.kicad_pro'
    board = pcb.LoadBoard(str(path))
    board.BuildConnectivity()
    layers = [(l, board.GetLayerName(l)) for l in board.GetEnabledLayers().CuStack()
              if pcb.IsCopperLayer(l)]
    classes = sorted((r['netclass'], r['pattern']) for r in
                     json.loads(pro.read_text())['net_settings']['netclass_patterns']
                     if r['netclass'] in DOMAINS)

    def domain(n):
        return next((group for group in DOMAINS if any(
            role == group and fnmatchcase(n, pattern) for role, pattern in classes)), None)

    errors = []
    copper = defaultdict(list)
    pads = defaultdict(list)
    tracks = defaultdict(list)
    for fp in board.GetFootprints():
        for p in fp.Pads():
            n = p.GetNetname()
            if n in RAILS:
                pads[n].append(p)
            if domain(n):
                copper[n].append(pad_record(fp, p, layers))
    for item in board.GetTracks():
        n = item.GetNetname()
        if n in RAILS:
            tracks[n].append(item)
        if domain(n):
            copper[n].append(route_record(item, layers))
    for z in board.Zones():
        n = z.GetNetname()
        if z.GetIsRuleArea() or not domain(n):
            continue
        for layer in z.GetLayerSet().Seq():
            fill = polygons(z.GetFilledPolysList(layer))
            if not fill[0]:
                errors.append(f'{n} saved zone has no copper on {board.GetLayerName(layer)}')
            copper[n].append(('zone', board.GetLayerName(layer), polygons(z.Outline()), fill))

    summary = {}
    records = {}
    for n, items in sorted(copper.items()):
        records[n] = sorted(map(encode, items))
        widths = sorted({i[2] for i in items if i[0] == 'track'})
        summary[n] = dict(domain=domain(n), items=dict(Counter(i[0] for i in items)),
                          widths_nm=widths, sha256=digest('\n'.join(records[n]).encode()))
        if n in FIELD and (not widths or min(widths) < 2800000):
            errors.append(f'{n} missing field copper or width below 2.8 mm')
    if {n for n in summary if domain(n) == 'STARTER_FIELD'} != FIELD:
        errors.append('Expected six STARTER_FIELD contact nets')
    if not {'MAINS_L', 'MAINS_N', 'L_FUSED', 'L_PROTECTED', 'M_GND'} <= summary.keys():
        errors.append('Missing mains/live metering copper')
    if [name for _, name in layers] != LAYERS:
        errors.append('Unexpected copper stack')
    rails = {}
    for n in RAILS:
        pp, tt = pads[n], tracks[n]
        lines = [t for t in tt if t.GetClass() != 'PCB_VIA']
        widths = sorted({t.GetWidth() for t in lines})
        connected = {o.m_Uuid.AsString() for o in board.GetConnectivity().GetConnectedItems(pp[0])} if pp else set()
        missing = [o for o in pp[1:] + tt if o.m_Uuid.AsString() not in connected]
        rails[n] = dict(pins=sorted([p.GetParentAsString(), p.GetNumber()] for p in pp),
                        tracks=len(lines), vias=len(tt)-len(lines), widths_nm=widths,
                        min_width_mm=min(widths)/1e6 if widths else None,
                        disconnected_items=len(missing))
        if not widths or min(widths) < 500000:
            errors.append(f'{n} no tracks or width below 0.5 mm')
        if len(pp) < 2 or missing:
            errors.append(f'{n} incomplete connectivity')
    info = dict(files={f.name: digest(f.read_bytes()) for f in (path, pro, project/'bom.csv')},
                layers=[name for _, name in layers],
                thickness_nm=board.GetDesignSettings().GetBoardThickness(),
                netclass_patterns=classes, nets=summary, rails=rails,
                parts=inventory(project, board, errors))
    return info, records, errors


def check_parts(a, b, errors):
    # This is the only intentional relay-protection change. Verify both gate
    # maps and the retained bypass, rather than just skipping these references.
    if set(a) - set(b) != {'U35', 'C76'} or set(b) - set(a):
        errors.append('Expected only U35 and C76 removed from power/protection BOM')
    for ref in sorted((a.keys() & b.keys()) - {'U36'}):
        if a[ref] != b[ref]:
            errors.append(f'{ref} part or pin mapping changed')
    for ref, nets in [('U35', ['HH_SENSE', 'GND', 'INTERLOCK_OK', '+3V3']),
                      ('U36', ['SAFE_CLEAR_N', 'GND', 'ARM_CLEAR_N', '+3V3'])]:
        old = a.get(ref, {})
        if (old.get('MPN') != 'SN74LVC1G17DBVR' or old.get('DNP') != 'False'
                or old.get('pins') != list(zip('12345', [f'unconnected-({ref}-NC-Pad1)'] + nets))):
            errors.append(f'{ref} unexpected single Schmitt gate')
    dual = b.get('U36', {})
    pins = ['HH_SENSE', 'GND', 'SAFE_CLEAR_N', 'ARM_CLEAR_N', '+3V3', 'INTERLOCK_OK']
    if (dual.get('MPN') != 'SN74LVC2G17DCKR' or dual.get('DNP') != 'False'
            or dual.get('Footprint') != 'Package_TO_SOT_SMD:SOT-363_SC-70-6'
            or dual.get('pins') != list(zip('123456', pins))):
        errors.append('U36 unexpected dual Schmitt gate or pin map')
    if (a.get('C76') != b.get('C77') or not b.get('C77')
            or b['C77']['pins'] != [('1', '+3V3'), ('2', 'GND')] or b['C77']['DNP'] != 'False'):
        errors.append('Dual-gate bypass not preserved')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('baseline', 'candidate', 'report'):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    a, aa, ae = inspect(args.baseline)
    b, bb, be = inspect(args.candidate)
    errors = ['baseline '+e for e in ae] + ['candidate '+e for e in be]
    for key in ('netclass_patterns', 'layers', 'thickness_nm'):
        if a[key] != b[key]:
            errors.append(f'{key} differs')
    for n in RAILS:
        if a['rails'][n]['pins'] != b['rails'][n]['pins']:
            errors.append(f'{n} endpoints differ')
    check_parts(a['parts'], b['parts'], errors)
    changed = {}
    for n in sorted(aa.keys() | bb.keys()):
        old, new = Counter(aa.get(n, [])), Counter(bb.get(n, []))
        if old != new:
            errors.append(f'{n} copper differs')
            changed[n] = {'removed': list(map(json.loads, (old-new).elements())),
                          'added': list(map(json.loads, (new-old).elements()))}
    report = dict(pass_all=not errors, errors=errors, changed_copper_nm=changed,
                  baseline=a, candidate=b,
                  scope='Saved native copper and specified power BOM only. Independent DRC, spacing, fabrication and load checks are required.')
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(report, indent=2, sort_keys=True)+'\n')
    print(f'{len(bb)} nets, {sum(map(len, bb.values()))} copper items, {len(changed)} changed nets')
    print('Rail minima (mm)', {n: b['rails'][n]['min_width_mm'] for n in RAILS})
    print('PASS' if not errors else '\n'.join(errors))
    return bool(errors)


if __name__ == '__main__':
    raise SystemExit(main())
