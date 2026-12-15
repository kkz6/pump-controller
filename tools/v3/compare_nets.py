"""Compare KiCad CLI kicadxml netlists for the signed V2.2 and optimized V3.

Usage: python3 compare_nets.py old.xml new.xml [report.json]
Export each via kicad-cli sch export netlist --format kicadxml.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import sys
import xml.etree.ElementTree as ET

DUAL = {"U35.2":"U36.1", "U35.3":"U36.2", "U35.4":"U36.6", "U35.5":"U36.5",
        "U36.2":"U36.3", "U36.3":"U36.2", "U36.4":"U36.4", "U36.5":"U36.5"}
NEW_FUNCTIONS = {"U36.1":"1A", "U36.2":"GND", "U36.3":"2A",
                 "U36.4":"2Y", "U36.5":"VCC", "U36.6":"1Y", "U33.29":"EP"}
DROPPED = {"U35.1":"unconnected-(U35-NC-Pad1)", "U36.1":"unconnected-(U36-NC-Pad1)",
           "C76.1":"+3V3", "C76.2":"GND"}
def check(before,after,mode='v3'):
    errors=[]
    def read(path):
        raw=Path(path).read_bytes()
        doc=ET.fromstring(raw)
        ns=doc.findall("nets/net")
        refs=[c.get('ref') for c in doc.findall("components/comp")]
        pins={}
        funcs={}
        names=set()
        for net in ns:
            name=net.get("name")
            if not name or name in names:
                errors.append(f"Missing or duplicate net name {name} in {path}")
            names.add(name)
            is_nc=(name or "").startswith("unconnected-")
            nodes=net.findall("node")
            if not nodes or (is_nc and len(nodes)!=1):
                errors.append(f"{name} has {len(nodes)} nodes in {path}")
            for node in nodes:
                ref,num=node.attrib["ref"],node.attrib["pin"]
                key=f"{ref}.{num}"
                if key in pins:
                    errors.append(f"{key} appears on multiple nets in {path}")
                pins[key]=name
                funcs[key]=re.sub('_'+re.escape(num)+'$', '',node.get('pinfunction',''))
                if is_nc!=('no_connect' in node.get('pintype','')):
                    errors.append(f"{key} no-connect flag inconsistent with {name} in {path}")
        if len(set(refs))!=len(refs):
            errors.append(f"Duplicate symbols in {path}")
        return pins, funcs, set(refs), dict(sha256=hashlib.sha256(raw).hexdigest(),
                  xml_component_entries=len(refs),nets=len(ns),pins=len(pins),
                  nc_pins=sum((n or '').startswith('unconnected-') for n in pins.values()))
    old,f_old,components_old,meta_old=read(before)
    new,f_new,components_new,meta_new=read(after)
    if len(old)!=747 or meta_old['nets']!=190 or len(components_old)!=245:
        errors.append('Expected signed V2.2 baseline containing 747 pins, 190 nets and 245 XML components including helper symbols')
    mapping={f'U20.{n}':f'U20.{(n-2)%14+1}' for n in range(1,15)}
    removed={}
    additions={}
    omitted=set()
    if mode=='v3':
        mapping.update({f'U33.{n}':f'U33.{(n-5)%28+1}' for n in range(1,29)})
        mapping.update(DUAL)
        additions={'U33.29':'GND'}
        removed=DROPPED
        omitted={'U35','C76'}
        for dst,func in NEW_FUNCTIONS.items():
            if f_new.get(dst)!=func:
                errors.append(f'{dst} expected function {func}, found {f_new.get(dst)}')
    for k,net in {**removed,'C77.1':'+3V3','C77.2':'GND'}.items():
        if old.get(k)!=net:
            errors.append(f'{k} has unexpected baseline assignment {old.get(k)}')
    for k in sorted(components_new^(components_old-omitted)):
        errors.append(f'{k} unexpectedly added or removed')
    expected=dict(additions)
    remapped={}
    for src,net in old.items():
        if src in removed:
            continue
        dst=mapping.get(src,src)
        if (net or '').startswith('unconnected-') and src!=dst:
            net=re.sub(r'-Pad[0-9]+\)$','-Pad'+dst.split('.')[1]+')',net)
        if dst in expected and expected[dst]!=net:
            errors.append(f'{dst} merges different signals: {net} vs {expected[dst]}')
        expected[dst]=net
        if src in mapping or src.startswith('U22.'):
            remapped[src]=dict(destination=dst,expected_net=net,actual_net=new.get(dst))
        if (mode!='v3' or src not in DUAL) and f_old[src] != f_new.get(dst):
            errors.append(f'{src} ({f_old[src]}) has function {f_new.get(dst)} at {dst}')
    for dst in sorted(set(expected)|set(new)):
        if expected.get(dst)!=new.get(dst):
            errors.append(f'{dst} expected {expected.get(dst)}, found {new.get(dst)}')
    return dict(verified=not errors,mode=mode,scope='All KiCad XML pins including named no-connects. Hardware functionality and timing are separate tests.',
                baseline=meta_old,candidate=meta_new,expected_candidate_pins=len(expected),mapped_pins=remapped,
                removed=removed,added=additions,errors=errors)
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('baseline',type=Path)
    p.add_argument('candidate',type=Path)
    p.add_argument('report',nargs='?',type=Path)
    p.add_argument('--mode',choices=['v3','probes-only'],default='v3')
    args=p.parse_args()
    result=check(args.baseline,args.candidate,args.mode)
    s=json.dumps(result,indent=2)+'\n'
    if args.report:
        args.report.write_text(s)
        print(f"Compared {result['baseline']['pins']} baseline and {result['candidate']['pins']} candidate pins. Errors: {len(result['errors'])}")
        for reason in result['errors'][:12]:
            print(reason,file=sys.stderr)
    else:
        sys.stdout.write(s)
    return 0 if result['verified'] else 1
if __name__=='__main__':
    sys.exit(main())
