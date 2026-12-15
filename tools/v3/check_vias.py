"""Screen via drill edges against both sides' SMT copper including same-net pads.

Run with the KiCad Python interpreter. One micrometre outer polygon tolerance.
The optional notes flag gaps below 0.15 mm for review. This is a geometry
screen and makes no allowance for drill registration, mask or solder spread.
"""
import hashlib
import json
import math
import sys
from pathlib import Path

import pcbnew as k


def distance_to_segment(p, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    denom = dx*dx + dy*dy
    if not denom:
        return math.dist(p, a)
    t = min(1, max(0, ((p[0]-a[0])*dx+(p[1]-a[1])*dy)/denom))
    return math.hypot(p[0]-a[0]-t*dx, p[1]-a[1]-t*dy)


def screen(path):
    board = k.LoadBoard(str(path))
    lands = []
    for fp in board.GetFootprints():
        for pad in fp.Pads():
            if pad.GetAttribute() != k.PAD_ATTRIB_SMD:
                continue
            if not (pad.IsOnLayer(k.F_Cu) or pad.IsOnLayer(k.B_Cu)):
                continue
            poly = k.SHAPE_POLY_SET()
            layer = k.F_Cu if pad.IsOnLayer(k.F_Cu) else k.B_Cu
            pad.TransformShapeToPolygon(poly, layer, 0, 1000, k.ERROR_OUTSIDE)
            for i in range(poly.OutlineCount()):
                pts = [(q.x,q.y) for q in poly.COutline(i).CPoints()]
                x,y = zip(*pts)
                lands.append((fp.GetReference(), pad, pts, (min(x), min(y), max(x), max(y))))
    nearby = []
    count = 0
    for via in board.GetTracks():
        if via.GetClass() != 'PCB_VIA':
            continue
        count += 1
        v = via.GetPosition()
        radius = via.GetDrillValue()/2
        for ref, pad, pts, (x,y,X,Y) in lands:
            if max(x-v.x, y-v.y, v.x-X, v.y-Y) > radius + 151000:
                continue
            gap = min(distance_to_segment((v.x,v.y),a,b)
                      for a,b in zip(pts, pts[1:]+pts[:1])) - radius
            if pad.HitTest(v):
                gap = -radius
            if gap < 150000:
                nearby.append(dict(ref=ref, pad=pad.GetNumber(), net=via.GetNetname(),
                                   same_net=via.GetNetname()==pad.GetNetname(),
                                   drill_mm=2*radius/1e6, x_mm=v.x/1e6, y_mm=v.y/1e6,
                                   gap_mm=round(gap/1e6,5)))
    return dict(board_sha256=hashlib.sha256(path.read_bytes()).hexdigest(), vias=count,
                review=sorted(nearby, key=lambda row: row['gap_mm']))


if __name__ == '__main__':
    previous, candidate = (screen(Path(s)) for s in sys.argv[1:3])
    introduced = [r for r in candidate['review'] if r not in previous['review']]
    report = dict(baseline=previous, candidate=candidate, introduced=introduced,
                  scope='Drill to SMT copper gaps under 0.15 mm, including same-net vias. Nominal XY geometry only.')
    Path(sys.argv[3]).write_text(json.dumps(report, indent=2)+'\n')
    if introduced or any(row['gap_mm'] <= 0 for row in candidate['review']):
        sys.exit('Inspect new or overlapping drills before release')
