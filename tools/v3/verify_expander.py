"""Verify U33 against Microchip DS20001952 Table 2-1 and C04-2105A, and V2.2 net assignments.
Run in KiCad Python. Normal mode also requires VSS to EP connectivity and checks vias.
"""
import argparse
import hashlib
import json
import math
import re
import xml.etree.ElementTree as ET
from pathlib import Path

import pcbnew as k

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('pcb', type=Path)
parser.add_argument('result', type=Path)
parser.add_argument('--baseline', type=Path, default=Path('hardware/v2/compact-main/pump-direct.kicad_pcb'))
parser.add_argument('--netlist', type=Path, help='KiCad XML export for independent pin name and net comparison')
parser.add_argument('--placement', action='store_true', help='Skip connectivity and via checks on unrouted designs')
args = parser.parse_args()
def sha(f):
    return hashlib.sha256(f.read_bytes()).hexdigest()

def near(a,b):
    return math.dist(a,b) < 0.00001

def xy(p):
    return (p.x/1e6,p.y/1e6)

def clean(n):
    return re.sub(r'-Pad\d+\)$', ')', n)

def check(ok, message):
    if not ok:
        raise ValueError(message)

board = k.LoadBoard(str(args.pcb))
baseline = k.LoadBoard(str(args.baseline))
u = board.FindFootprintByReference('U33')
ss = baseline.FindFootprintByReference('U33')
check(u.GetValue()=='MCP23017-E/ML' and u.GetLayer()==k.F_Cu, 'U33 should be a front-side ML package')
check(ss.GetValue()=='MCP23017-E/SS', 'Baseline must be SSOP')
q = {int(p.GetNumber()):p for p in u.Pads() if p.GetNumber()}
s = {int(p.GetNumber()):p for p in ss.Pads()}
paste = [p for p in u.Pads() if not p.GetNumber()]
check(len(list(u.Pads()))==38 and len(q)==29 and len(paste)==9, 'Check U33 signal, EP and stencil pad counts')
center = xy(u.GetPosition())
angle = math.radians(u.GetOrientationDegrees())
def local(pt):
    x,y = (i-j for i,j in zip(xy(pt), center))
    return (x*math.cos(angle)-y*math.sin(angle), x*math.sin(angle)+y*math.cos(angle))

names = 'GPB4 GPB5 GPB6 GPB7 VDD VSS NC SCL SDA NC A0 A1 A2 RESET_N INTB INTA GPA0 GPA1 GPA2 GPA3 GPA4 GPA5 GPA6 GPA7 GPB0 GPB1 GPB2 GPB3 EP'.split()
netlist = {}
if args.netlist:
    for net in ET.parse(args.netlist).iter('net'):
        for node in net.findall('node[@ref="U33"]'):
            n = int(node.get('pin'))
            check(n not in netlist, f'Schematic pin {n} has multiple nets')
            netlist[n] = [re.sub('_'+str(n)+'$', '', node.get('pinfunction')),net.get('name')]
    check(len(netlist)==29, 'All schematic pins must be represented')
report = dict(board_sha256=sha(args.pcb), baseline_sha256=sha(args.baseline),
              mode='placement' if args.placement else 'routed', reference='U33', part=u.GetValue(),
              center_mm=center, angle_deg=u.GetOrientationDegrees(), pins=[])
if args.netlist:
    report['netlist_sha256'] = sha(args.netlist)
for i,name in enumerate(names,1):
    p = q[i]
    n = p.GetNetname()
    if args.netlist:
        check(netlist[i]==[name,n], f'U33.{i} schematic {netlist[i]}, expected {name} on {n}')
    if i<=28:
        old = i+4 if i<=24 else i-24
        check(clean(n)==clean(s[old].GetNetname()), f'U33.{i} expected SSOP {old} net {s[old].GetNetname()} found {n}')
        row = (i-1)//7
        along = [-1.95,-1.30,-.65,0,.65,1.30,1.95][(i-1)%7]
        pt = [(-2.85,along),(along,2.85),(2.85,-along),(-along,-2.85)][row]
        dims = [(1,.35),(.35,1)][row%2]
        check(p.IsOnLayer(k.F_Paste), f'No paste on contact {i}')
    else:
        old, pt, dims = None, (0,0), (4.25,4.25)
        check(n==q[6].GetNetname()=='GND' and not p.IsOnLayer(k.F_Paste), 'EP must be grounded with separate stencil apertures')
    check(near(local(p.GetPosition()), pt) and near(xy(p.GetSize()), dims), f'Incorrect land {i}')
    check(p.IsOnLayer(k.F_Cu) and p.IsOnLayer(k.F_Mask) and not p.IsOnLayer(k.B_Cu), f'Incorrect land layers {i}')
    report['pins'].append(dict(ml=i, ss=old, function=name, net=n, local_mm=pt))
for x in (-1.42,0,1.42):
    for y in (-1.42,0,1.42):
        choices = [p for p in paste if near(local(p.GetPosition()),(x,y))]
        check(len(choices)==1, f'Incorrect paste position {x}, {y}')
        p = choices[0]
        check(near(xy(p.GetSize()),(1.14,1.14)) and p.IsOnLayer(k.F_Paste) and len(p.GetLayerSet().Seq())==1, 'Incorrect EP paste layers or dimensions')
report['ep_paste_apertures']=len(paste)
group, = [g for g in board.Groups() if g.GetName()=='IC_PIN1_U33']
marker, = list(group.GetItems())
poly = marker.GetPolyShape()
points = list(poly.Outline(0).CPoints())
tip, a, b = [local(pt) for pt in points]
base = ((a[0]+b[0])/2,(a[1]+b[1])/2)
pin = local(q[1].GetPosition())
cosine = sum((x-y)*(z-x) for x,y,z in zip(tip,base,pin))/math.dist(tip,base)/math.dist(pin,tip)
check(marker.GetLayer()==k.F_SilkS and cosine>.999 and math.dist(pin,tip)<1.5, f'Misaligned pin 1 marker {tip}')
report['pin1_marker_cosine']=cosine
if not args.placement:
    for item in board.GetTracks():
        if isinstance(item,k.PCB_VIA) and item.IsOnLayer(k.F_Cu):
            pos = local(item.GetPosition())
            dist = math.hypot(*(max(0,abs(v)-2.125) for v in pos))
            check(dist > item.GetDrillValue()/2e6, f'Via drilling into EP at {pos}')
    board.BuildConnectivity()
    conn = board.GetConnectivity()
    check(q[6].m_Uuid.AsString() in [it.m_Uuid.AsString() for it in conn.GetConnectedItems(q[29])], 'EP not connected to pin 6 VSS')
    report.update(vss_connected_to_ep=True,ep_clear_of_via_drills=True)
args.result.write_text(json.dumps(report,indent=2)+'\n')
print('U33 passed',report['mode'],'checks.',args.result)
