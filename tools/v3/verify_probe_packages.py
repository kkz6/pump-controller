"""Validate both TI probe layouts against pin tables and example board layouts.
Run with KiCad Python, supplying PCB, exported kicadxml netlist, output JSON.
All dimensions in mm, top-view coordinates relative to package centre.
"""
from argparse import ArgumentParser
from pathlib import Path
from itertools import combinations
import csv, hashlib, math, json, re, sys
import xml.etree.ElementTree as ET
import pcbnew as k

PACKAGES = {
    'U20':('TLV9004IRUCR','4220584/A',k.B_Cu,
           'IN1- IN1+ V+ IN2+ IN2- OUT2 OUT3 IN3- IN3+ V- IN4+ IN4- OUT4 OUT1'.split(),
           [(-.9,-.8),(-.9,-.4),(-.9,0),(-.9,.4),(-.9,.8),(-.2,.9),(.2,.9),
            (.9,.8),(.9,.4),(.9,0),(.9,-.4),(.9,-.8),(.2,-.9),(-.2,-.9)]),
    'U22':('ADS1115IRUGR','4231745/B',k.F_Cu,
           'ADDR ALERT_RDY GND AIN0 AIN1 AIN2 AIN3 VDD SDA SCL'.split(),
           [(-.675,-.75),(-.675,-.25),(-.675,.25),(-.675,.75),(0,.9),
            (.675,.75),(.675,.25),(.675,-.25),(.675,-.75),(0,-.9)])}
def size(ref, n):
    if ref=='U20':
        return (.2,.6) if n in (6,7,13,14) else (.6,.2)
    if n in (5,10):
        return (.3,.6)
    return (.55,.25 if n in (1,4,6,9) else .2)

def xy(p):
    return p.x/1e6,p.y/1e6

def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def close(a,b):
    return math.dist(a,b)<.00001

def main():
    p=ArgumentParser(description=__doc__)
    for arg in ('pcb','netlist','result'):
        p.add_argument(arg,type=Path)
    args=p.parse_args()
    b=k.LoadBoard(str(args.pcb))
    xml=ET.parse(args.netlist)
    bom_path=args.pcb.parent/'bom.csv'
    with bom_path.open() as f:
        bom={row[0]:row for row in csv.reader(f)}
    errs=[]
    report=dict(board_sha256=sha(args.pcb),netlist_sha256=sha(args.netlist),
                bom_sha256=sha(bom_path),packages={},errors=errs)
    for ref,(mpn,drawing,layer,funcs,centres) in PACKAGES.items():
        def expect(ok,msg):
            if not ok:
                errs.append(ref+' '+msg)
        f=b.FindFootprintByReference(ref)
        exp=xml.find(f'components/comp[@ref="{ref}"]')
        fp_id=str(f.GetFPID().GetLibNickname())+':'+str(f.GetFPID().GetLibItemName())
        expect(exp.findtext('footprint')==fp_id==bom[ref][4],'footprint mismatch')
        expect(exp.findtext('fields/field[@name="MPN"]')==mpn==bom[ref][2]==f.GetFieldText('MPN'),'MPN mismatch')
        expect(f.GetLayer()==layer,'face')
        pads=list(f.Pads())
        ns={p.get('pin'):(p.get('pinfunction'),net.get('name')) for net in xml.findall('nets/net') for p in net.findall(f'node[@ref="{ref}"]')}
        expect(len(pads)==len(ns)==len(funcs),'pin count')
        a=math.radians(f.GetOrientationDegrees())
        def local(v):
            x,y=xy(v-f.GetPosition())
            return (x*math.cos(a)-y*math.sin(a),(-1 if layer==k.B_Cu else 1)*(x*math.sin(a)+y*math.cos(a)))
        geom={}
        q=dict(mpn=mpn,footprint=fp_id,ti_example=drawing,pins=[])
        report['packages'][ref]=q
        for n,func in enumerate(funcs,1):
            pad=f.FindPadByNumber(str(n))
            pf,net=ns[str(n)]
            expect(re.sub('_'+str(n)+'$','',pf)==func and net==pad.GetNetname(),f'pin {n} signal')
            expect(close(local(pad.GetPosition()),centres[n-1]), f'pin {n} position')
            expect(close(xy(pad.GetSize()),size(ref,n)), f'pin {n} size')
            expect(abs(math.remainder(pad.GetOrientationDegrees()-f.GetOrientationDegrees(),180))<.001, f'pin {n} angle')
            expect(pad.GetShape()==k.PAD_SHAPE_ROUNDRECT and abs(pad.GetRoundRectCornerRadius()/1e6-.05)<.00001,f'pin {n} corner radius')
            want={k.B_Cu,k.B_Mask,k.B_Paste} if layer==k.B_Cu else {k.F_Cu,k.F_Mask,k.F_Paste}
            expect(set(pad.GetLayerSet().Seq())==want,f'pin {n} copper mask paste')
            geom[n]=(local(pad.GetPosition()),xy(pad.GetSize()))
            q['pins'].append(dict(pin=n,signal=func,net=net))
        def gap(i,j):
            xy1,wh1=geom[i]
            xy2,wh2=geom[j]
            return math.hypot(*[max(0,abs(x-y)-(w+v)/2) for x,y,w,v in zip(xy1,xy2,wh1,wh2)])
        q['minimum_rectangular_pad_gap_mm']=round(min(gap(i,j) for i,j in combinations(geom,2)),6)
        expect(q['minimum_rectangular_pad_gap_mm']>=.2,'internal pad spacing')
        group=next(g for g in b.Groups() if g.GetName()=='IC_PIN1_'+ref)
        mark=list(group.GetItems())[0]
        expect(mark.GetLayer()==(k.B_SilkS if layer==k.B_Cu else k.F_SilkS),'pin 1 marker face')
        points=[local(v) for v in mark.GetPolyShape().Outline(0).CPoints()]
        tip=min(points,key=lambda v:math.dist(v,centres[0]))
        q['pin_1_tip_package_mm']=tuple(round(i,4) for i in tip)
        gap1=math.dist(tip,centres[0])
        expect(len(points)==3 and gap1<1.1 and all(math.dist(tip,c)>gap1 for c in centres[1:]),'pin 1 marker distance or alignment')
    report['verified']=not errs
    args.result.write_text(json.dumps(report,indent=2)+'\n')
    print('Probe package checks', 'OK' if not errs else errs)
    return bool(errs)
if __name__=='__main__':
    sys.exit(main())
