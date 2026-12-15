"""Inspect compact controller electrical geometry against its supplied R4 board.

Use the Python bundled with KiCad. Screen native copper geometry for a
separate projected domain comparison with projected_spacing.py. This is a
CAD comparison, not a voltage, temperature-rise or switching-life test.
"""
import argparse
from collections import defaultdict
from pathlib import Path
import hashlib
import json
import math

import pcbnew as pcb

FIELD = {
    'NO': ('4', '5', '1'),
    'COM': ('3', '6', '2'),
    'NC': ('2', '7', '3'),
}
SENSITIVE = ('BUCK_SW', 'USB_CONN_DP', 'USB_CONN_DM', 'USB_PROT_DP', 'USB_PROT_DM',
             'USB_DP', 'USB_DM', 'USB_DP_MCU', 'USB_DM_MCU', 'M_XIN', 'M_XOUT', 'M_REF')


def xy(point):
    return point.x, point.y


def relay_local(point, footprint):
    x, y = xy(point - footprint.GetPosition())
    angle = math.radians(footprint.GetOrientationDegrees())
    return (round(x * math.cos(angle) - y * math.sin(angle)),
            round(x * math.sin(angle) + y * math.cos(angle)))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def inspect_board(path):
    board = pcb.LoadBoard(str(path))
    fps = {fp.GetReference(): fp for fp in board.GetFootprints()}
    tracks = defaultdict(list)
    pads = defaultdict(list)
    for fp in fps.values():
        for pad in fp.Pads():
            pads[pad.GetNetname()].append((fp.GetReference(), pad))
    for track in board.GetTracks():
        tracks[track.GetNetname()].append(track)
    field = {}
    errors = []
    for chan, relay, terminal in [('A', 'K1', 'J30'), ('B', 'K2', 'J35')]:
        fp = fps[relay]
        for suffix, (p1, p2, p3) in FIELD.items():
            net = f'CTRL_{chan}_{suffix}'
            contacts = pads[net]
            if {(r, p.GetNumber()) for r, p in contacts} != {(relay, p1), (relay, p2), (terminal, p3)}:
                errors.append(f'{net}: unexpected relay or terminal connection')
            sl = defaultdict(list)
            for item in tracks[net]:
                if item.GetClass() != 'PCB_TRACK':
                    errors.append(f'{net}: separate via or non-straight segment')
                    continue
                sl[item.GetLayerName()].append(item)
            if set(sl) != {'F.Cu', 'B.Cu'}:
                errors.append(f'{net}: unexpected field-current copper layers {sorted(sl)}')
            geom = {}
            for layer in ('F.Cu', 'B.Cu'):
                graph = defaultdict(set)
                signatures = []
                for tr in sl[layer]:
                    s, e = xy(tr.GetStart()), xy(tr.GetEnd())
                    graph[s].add(e)
                    graph[e].add(s)
                    a, b = sorted((relay_local(tr.GetStart(), fp), relay_local(tr.GetEnd(), fp)))
                    signatures.append((a, b, tr.GetWidth()))
                    if tr.GetWidth() < pcb.FromMM(2.8):
                        errors.append(f'{net}: narrowed on {layer}')
                locations = {xy(p.GetPosition()) for _, p in contacts}
                reached = set()
                todo = list(locations)[:1]
                while todo:
                    node = todo.pop()
                    if node in reached:
                        continue
                    reached.add(node)
                    todo.extend(graph[node] - reached)
                if not locations.issubset(reached):
                    errors.append(f'{net}: both physical relay contacts must reach terminal on {layer}')
                geom[layer] = sorted(signatures)
            field[net] = geom
    measures = {}
    for net in SENSITIVE:
        tr = tracks[net]
        lines = [t for t in tr if t.GetClass() != 'PCB_VIA']
        measures[net] = {
            'length_mm_summed_over_all_branches': round(sum(t.GetLength() for t in lines)/1e6, 3),
            'vias': len(tr)-len(lines), 'layers': sorted({t.GetLayerName() for t in lines}),
            'widths_mm': sorted({round(t.GetWidth()/1e6, 3) for t in lines})}
    zones = []
    for z in board.Zones():
        layers = z.GetLayerSet().Seq()
        zones.append({
            'kind':'keepout' if z.GetIsRuleArea() else 'zone',
            'name': z.GetZoneName() if z.GetIsRuleArea() else z.GetNetname(),
            'layers': [board.GetLayerName(l) for l in layers],
            'filled_islands': sum(z.GetFilledPolysList(l).OutlineCount() for l in layers),
            'forbids_copper': all((z.GetDoNotAllowPads(), z.GetDoNotAllowTracks(),
                                  z.GetDoNotAllowVias(), z.GetDoNotAllowZoneFills()))})
    geometry = {
        ref: sorted((p.GetNumber(),p.GetNetname(),xy(p.GetDrillSize()),xy(p.GetSize()),
                     relay_local(p.GetPosition(),fps[ref])) for p in fps[ref].Pads())
        for ref in ('K1','K2','J30','J35','U1')}
    result = {'board_sha256': sha(path), 'layers':board.GetCopperLayerCount(),
              'thickness_mm': pcb.ToMM(board.GetDesignSettings().GetBoardThickness()),
              'mpns':{ref:fps[ref].GetFieldText('MPN') for ref in geometry},
              'power_footprint_geometry_nm':geometry, 'field_copper_nm':field,
              'sensitive_route_metrics':measures, 'zones':zones}
    return result, errors


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('r4',type=Path)
    parser.add_argument('candidate',type=Path)
    parser.add_argument('report',type=Path)
    args=parser.parse_args()
    baseline, baseline_errors=inspect_board(args.r4)
    candidate, errors=inspect_board(args.candidate)
    for key in ('field_copper_nm','power_footprint_geometry_nm','mpns','layers','thickness_mm'):
        if baseline[key]!=candidate[key]:
            errors.append(f'{key}: differs from R4')
    report={'baseline':baseline,'candidate':candidate,'field_errors':errors,
            'baseline_field_errors':baseline_errors,'field_geometry_preserved':not (errors or baseline_errors)}
    args.report.write_text(json.dumps(report,indent=2)+'\n')
    print('Field errors:',baseline_errors, errors)
    raise SystemExit(bool(errors or baseline_errors))
