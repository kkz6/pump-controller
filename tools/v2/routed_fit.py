"""Write an actual-size SVG of the native main PCB and its mounting holes.

Run with KiCad Python. Envelopes use the assembled footprint courtyards. The
four circles use the actual NPTH drill diameters and positions in the board.
"""
import argparse
from pathlib import Path
from xml.etree.ElementTree import Element, SubElement, ElementTree

import pcbnew as k

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('board', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    board = k.LoadBoard(str(args.board))
    cuts = [item for item in board.GetDrawings() if item.GetLayer() == k.Edge_Cuts]
    coords = [point for item in cuts for point in (item.GetStart(), item.GetEnd())]
    x0, y0 = min(p.x for p in coords), min(p.y for p in coords)
    w = (max(p.x for p in coords) - x0)/1e6
    h = (max(p.y for p in coords) - y0)/1e6
    def point(pos):
        return ((pos.x-x0)/1e6 + 15, (pos.y-y0)/1e6 + 32)
    svg = Element('svg', {'xmlns':'http://www.w3.org/2000/svg', 'width':'148mm', 'height':'210mm', 'viewBox':'0 0 148 210'})
    def draw(tag, **atts):
        return SubElement(svg,tag,{key.replace('_','-'):str(value) for key,value in atts.items()})
    def legend(x,y,text,size=3):
        draw('text', x=x,y=y,font_size=size,font_family='sans-serif',fill='#183732').text=text
    legend(15,14,'Pump controller V2 · main board',5)
    legend(15,21,f'{w:g} × {h:g} mm · Print at 100% and check the scale below')
    draw('rect',x=15,y=32,width=w,height=h,fill='white',stroke='#174e43',stroke_width=.4)
    front = {'U1','K1','K2','F1','RV1','R1','J1','J10','J20','J21','J30','J35','J32','J40','J41'}
    for footprint in board.GetFootprints():
        ref = footprint.GetReference()
        if ref in front:
            side = k.F_CrtYd if footprint.GetLayer()==k.F_Cu else k.B_CrtYd
            yard = footprint.GetCourtyard(side)
            if not yard.OutlineCount():
                continue
            contour=yard.Outline(0)
            coords = ' '.join(f'{x:.4f},{y:.4f}' for x,y in map(point,contour.CPoints()))
            draw('polygon',points=coords,fill='#e9efec',stroke='#7c9990',stroke_width=.2)
            center=point(yard.BBox().Centre())
            legend(center[0]-1.6,center[1]+.7,ref,2.1)
        if ref in ('H1','H2','H3','H4'):
            pad=next(p for p in footprint.Pads() if p.GetAttribute()==k.PAD_ATTRIB_NPTH)
            x,y=point(pad.GetPosition())
            draw('circle',cx=x,cy=y,r=k.ToMM(pad.GetDrillSize().x)/2,fill='white',stroke='#164d41',stroke_width=.25)
    draw('path',d='M15 151 v4 m0 -2 h50 m0 -2 v4',stroke='black',stroke_width=.35,fill='none')
    legend(15,162,'This line should measure 50 mm.')
    legend(15,174,'Outline and hole locations are taken from the routed KiCad board.')
    legend(15,181,'Allow room for plugs, wires and the closed door in the isolated starter.')
    legend(15,188,'Component courtyards show approximate occupied area.')
    ElementTree(svg).write(args.output, encoding='UTF-8',xml_declaration=True)

if __name__ == '__main__':
    main()
