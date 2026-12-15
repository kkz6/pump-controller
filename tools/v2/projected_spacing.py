"""Screen all-layer copper projections across voltage domains.

Run this file with Shapely >=2; --native-python names KiCad's Python.
The check deliberately collapses Z and complements native layer-aware DRC.
Clearance numbers are lateral screen results, not an IEC insulation rating.
"""
import argparse
import collections
import fnmatch
import hashlib
import json
from pathlib import Path
import subprocess
import sys


def outlines(polyset):
    def ring(loop):
        return [[p.x/1e6, p.y/1e6] for p in loop.CPoints()]
    return [[ring(polyset.COutline(i))] +
            [ring(polyset.CHole(i,j)) for j in range(polyset.HoleCount(i))]
            for i in range(polyset.OutlineCount())]


def native_extract(board_path, project_path, out_path):
    import pcbnew as pcb
    board=pcb.LoadBoard(str(board_path))
    patterns=json.loads(Path(project_path).read_text())['net_settings']['netclass_patterns']
    layers=[l for l in board.GetEnabledLayers().CuStack() if pcb.IsCopperLayer(l)]
    features=[]
    excluded=collections.Counter()

    def domain(net,ref,pin):
        groups={row['netclass'] for row in patterns if fnmatch.fnmatchcase(net,row['pattern'])}
        for group in ('STARTER_FIELD','LIVE','SELV','CABINET'):
            if group in groups:
                return group
        if net.startswith('unconnected-'):
            # The isolated side of U11 is pin 9-16; U10 includes the live meter.
            if ref=='U10' or ref=='U11' and int(pin)>=9:
                return 'LIVE'
            if ref in ('U2','U3','U11','U20','U21','U30','U31','U32','U34','U36','U37','U40','U41','U42','J40'):
                return 'SELV'
        return None

    def add(polyset,net,item,layer,ref='',pin=''):
        paths=outlines(polyset)
        if not paths:
            return
        role=domain(net,ref,pin)
        if not role:
            excluded[(net,item.split('.')[0])]+=1
            return
        features.append([net,item,layer,role,paths])

    def item_polys(item,layers,label,ref='',pin=''):
        for l in layers:
            shape=pcb.SHAPE_POLY_SET()
            item.TransformShapeToPolygon(shape,l,0,1000,pcb.ERROR_OUTSIDE)
            add(shape,item.GetNetname(),label,board.GetLayerName(l),ref,pin)
    for fp in board.GetFootprints():
        r=fp.GetReference()
        for p in fp.Pads():
            if p.GetAttribute()==pcb.PAD_ATTRIB_NPTH:
                continue
            item_polys(p,[l for l in layers if p.IsOnLayer(l)],
                       f'{r}.{p.GetNumber()}',r,p.GetNumber())
    for t in board.GetTracks():
        item_polys(t,[l for l in layers if t.IsOnLayer(l)],t.GetClass())
    for z in board.Zones():
        if z.GetIsRuleArea():
            continue
        for l in z.GetLayerSet().Seq():
            add(z.GetFilledPolysList(l),z.GetNetname(),'filled zone',board.GetLayerName(l))
    Path(out_path).write_text(json.dumps({'features':features,'unclassified_copper':[
        [net,item,n] for (net,item),n in excluded.items()]}))


def analysis(board,project,native,out):
    from shapely import Polygon, STRtree
    from shapely.ops import nearest_points
    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        export=Path(tmp)/'copper.json'
        subprocess.run([native,__file__,'extract',str(board),str(project),str(export)],check=True)
        data=json.loads(export.read_text())
    groups=collections.defaultdict(list)
    records={}
    repaired=0
    for net,item,layer,role,parts in data['features']:
        for shell,*holes in parts:
            if len(shell)<3:
                continue
            geom=Polygon(shell,[h for h in holes if len(h)>=3])
            if not geom.is_valid:
                # KiCad may store fractured filled polygons with touching bridges.
                geom=geom.buffer(0)
                repaired+=1
            if geom.is_empty:
                continue
            k=(net,item,layer)
            records[id(geom)]=k
            groups[role].append(geom)
    results={}
    for a,b,target in [('SELV','LIVE',8),('SELV','STARTER_FIELD',8),('STARTER_FIELD','LIVE',8),
                       ('CABINET','LIVE',8),('CABINET','STARTER_FIELD',8),('CABINET','SELV',3)]:
        if not groups[a] or not groups[b]:
            continue
        geoms_a, geoms_b=groups[a],groups[b]
        tree=STRtree(geoms_b)
        index,dist=tree.query_nearest(geoms_a,all_matches=False,return_distance=True)
        ii=int(dist.argmin())
        first,second=geoms_a[index[0,ii]],geoms_b[index[1,ii]]
        pts=nearest_points(first,second)
        near=tree.query(geoms_a,predicate='dwithin',distance=target-0.01)
        violations=collections.Counter()
        example={}
        for i,j in zip(*near):
            f,s=geoms_a[i],geoms_b[j]
            fn,fi,fl=records[id(f)]
            sn,si,sl=records[id(s)]
            key=(fn,sn)
            violations[key]+=1
            d=f.distance(s)
            if key not in example or d<example[key]['distance_mm']:
                p=nearest_points(f,s)
                example[key]={'distance_mm':round(d,4),'items':[[fn,fi,fl],[sn,si,sl]],
                              'points_mm':[[round(t.x,3),round(t.y,3)] for t in p]}
        results[f'{a}/{b}']={'minimum_projected_mm':round(float(dist[ii]),4),
            'baseline_rule_mm':target,'closest':[records[id(first)],records[id(second)]],
            'points_mm':[[round(p.x,3),round(p.y,3)] for p in pts],
            'net_pairs_below_target_minus_0.01mm':len(violations),
            'closest_below_target_examples':sorted(example.values(),key=lambda x:x['distance_mm'])[:15]}
    report={'board_sha256':hashlib.sha256(Path(board).read_bytes()).hexdigest(),
            'screen':'All native copper layers projected into XY. Outer polygon approximation tolerance 0.001 mm. No measurement of vertical dielectric separation, 3-D component surfaces or creepage.',
            'results':results,'unclassified_copper':data['unclassified_copper'],
            'fractured_polygons_normalized':repaired}
    Path(out).write_text(json.dumps(report,indent=2)+'\n')
    for pair,r in results.items():
        print(pair,r['minimum_projected_mm'],r['net_pairs_below_target_minus_0.01mm'],r['closest'],r['points_mm'])
    print('copper unclassified:',data['unclassified_copper'])


if __name__=='__main__':
    if len(sys.argv)>1 and sys.argv[1]=='extract':
        native_extract(*sys.argv[2:])
    else:
        cli=argparse.ArgumentParser(description=__doc__)
        cli.add_argument('board',type=Path)
        cli.add_argument('project',type=Path)
        cli.add_argument('report',type=Path)
        cli.add_argument('--native-python',required=True)
        args=cli.parse_args()
        analysis(args.board,args.project,args.native_python,args.report)
