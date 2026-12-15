"""Package actual CAD exports as review images, lightweight GLBs and a fit PDF."""
from pathlib import Path
import json,collections,hashlib
import numpy as np
import trimesh
from trimesh.visual.material import PBRMaterial
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle,Circle
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
from PIL import Image,ImageDraw,ImageFont
import cairosvg
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'docs/3d/v2';V=ROOT/'verification/compact-v2'

def world_meshes(path,predicate=None):
 scene=trimesh.load(path)
 for node in scene.graph.nodes_geometry:
  t,g=scene.graph[node]
  if predicate and not predicate(g):continue
  mesh=scene.geometry[g].copy();mesh.apply_transform(t);yield mesh

def rgba(m):
 try:c=np.array(m.visual.material.baseColorFactor)
 except AttributeError:c=np.array(m.visual.main_color)
 if c.max()<=1:c=np.round(c*255)
 return tuple(c.astype(int))

def compact_glb(paths,out):
 grouped=collections.defaultdict(list)
 for path,predicate in paths:
  for mesh in world_meshes(path,predicate):grouped[rgba(mesh)].append(mesh)
 result=trimesh.Scene()
 for i,(color,meshes) in enumerate(grouped.items()):
  m=trimesh.util.concatenate(meshes);m.visual=trimesh.visual.TextureVisuals(material=PBRMaterial(baseColorFactor=color,metallicFactor=.12,roughnessFactor=.65,alphaMode='BLEND' if color[3]<255 else 'OPAQUE',doubleSided=True));result.add_geometry(m,node_name=f'CAD_material_{i}')
 result.export(out);print(out.name,len(grouped),'materials',round(out.stat().st_size/1e6,2),'MB',flush=True)
 return result

main=compact_glb([(OUT/'main-raw.glb',None)],OUT/'main.glb')
panel=compact_glb([(OUT/'panel-raw.glb',None),(ROOT/'mechanical/panel/pump-panel-rev-f-with-display.glb',lambda name:name=='SOLID' or name in {f'SOLID_{i}' for i in range(1,18)})],OUT/'door-panel-with-display.glb')
# The panel PNG is rendered natively by KiCad from the drawing-only panel copy.
assert (OUT/'door-panel-display-iso.png').exists()
# Clean native PCB plot. The drawing-only copy has hidden overlapping value text.
cairosvg.svg2png(url=str(OUT/'main-pcb.svg'),write_to=str(OUT/'main-pcb-raw.png'),output_width=1200,background_color='#ffffff')
font='/System/Library/Fonts/Supplemental/Arial.ttf'
def ft(n):return ImageFont.truetype(font,n)
raw=Image.open(OUT/'main-pcb-raw.png').convert('RGB');canvas=Image.new('RGB',(raw.width+100,raw.height+180),'white');canvas.paste(raw,(50,110));draw=ImageDraw.Draw(canvas);draw.text((50,25),'V2 compact PCB · 75 × 107 mm',font=ft(32),fill='#162d36');draw.text((50,70),'PLACEMENT REVIEW  |  Circuit routing incomplete  |  Not for fabrication',font=ft(18),fill='#8a4a23');draw.text((50,canvas.height-48),'Same relays, terminals, six-layer stackup and 2.8 mm contact paths on both outer layers.',font=ft(17),fill='#3d515b');canvas.save(OUT/'main-pcb.png')
# Actual-size fit sheet, not a manufacturing/drilling template.
D=json.loads((V/'baseline-geometry.json').read_text());P=json.loads((V/'placement.json').read_text())['components']
fig=plt.figure(figsize=(210/25.4,297/25.4));ax=fig.add_axes([15/210,45/297,180/210,225/297]);ax.set(xlim=(0,180),ylim=(0,225),aspect='equal');ax.set_axis_off();ox,oy=15,70
ax.add_patch(Rectangle((ox,oy),100,118.5,fill=False,ls='--',lw=1,ec='#a1adb5'));ax.add_patch(Rectangle((ox,oy),75,107,fill=False,lw=1.8,ec='#157c71'));ax.text(ox,oy+123,'R4: 100 × 118.5 mm',fontsize=10,color='#66717a');ax.text(ox,oy-8,'V2 PCB: 75 × 107 mm',fontsize=11,color='#126b62')
for r in ['U1','F1','R1','RV1','K1','K2','J1','J10','J20','J21','J30','J35','J32','J40','J41']:
 x,y=P[r]['position_mm'];l,t,rr,b=D[r]['body'];a=np.deg2rad(P[r]['angle_deg']);v=np.array([[l,t],[rr,t],[l,b],[rr,b]]);v=v@np.array([[np.cos(a),-np.sin(a)],[np.sin(a),np.cos(a)]])+[x,y];left,top=v.min(0);right,bot=v.max(0)
 ax.add_patch(Rectangle((ox+left,oy+107-bot),right-left,bot-top,fc='#e2eeeb',ec='#78978e',lw=.6));ax.text(ox+(left+right)/2,oy+107-(top+bot)/2,r,ha='center',va='center',fontsize=6)
for r in ['H1','H2','H3','H4']:
 x,y=P[r]['position_mm'];ax.add_patch(Circle((ox+x,oy+107-y),1.6,fill=False,ec='#126b62'))
ax.add_patch(Rectangle((112,85),60,45,fill=False,ec='#52708c'));ax.text(112,134,'Separate door panel',fontsize=9);ax.text(112,79,'60 × 45 mm PCB',fontsize=8)
ax.plot([15,65],[36,36],color='black');ax.plot([15,15],[34,38],color='black');ax.plot([65,65],[34,38],color='black');ax.text(40,29,'50 mm scale check',ha='center',fontsize=9)
fig.text(.07,.94,'Compact V2 · physical placement check',fontsize=15,color='#173a42');fig.text(.07,.90,'Print at 100% / Actual size. Disable Fit to page.',fontsize=10);fig.text(.07,.07,'Allow extra space for the enclosure, mated plugs, wire bends and door movement.\nCheck only with the starter de-energised. This sheet is not a drilling or fabrication template.',fontsize=9,color='#4f5f65');fig.savefig(OUT/'fit-check-actual-size.pdf');plt.close(fig)
# A clear two-part 3D review image, at different scales to show both assemblies.
img=Image.new('RGB',(1800,1250),'white');dr=ImageDraw.Draw(img);dr.text((55,30),'Compact V2 · separate main board and door panel',font=ft(38),fill='#163641');dr.text((55,88),'Placement draft — circuit routing and physical starter fit remain to be verified.',font=ft(22),fill='#88522d')
a=Image.open(OUT/'main-iso.png').convert('RGB');a.thumbnail((1150,1040));img.paste(a,(15,150));p=Image.open(OUT/'door-panel-display-iso.png').convert('RGB');p.thumbnail((640,650));img.paste(p,(1150,180));dr.text((1190,820),'Door unit: 60 × 45 mm PCB',font=ft(25),fill='#163641');dr.text((1190,864),'OLED + START / STOP / MODE',font=ft(21),fill='#52636c');dr.text((1190,900),'SET / NEXT',font=ft(21),fill='#52636c');dr.text((1190,982),'Main board: 75 × 107 mm',font=ft(25),fill='#163641');dr.text((1190,1025),'32.3% less PCB area than R4',font=ft(21),fill='#157c71');dr.text((55,1190),'CAD-derived views. Major power parts use the existing simplified mechanical envelope models.',font=ft(20),fill='#52636c');img.save(OUT/'v2-3d-overview.png')
summary=json.loads((V/'validation-summary.json').read_text());summary['views']={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in OUT.iterdir() if p.suffix in ['.png','.glb','.svg','.pdf']};summary['main_model_bounds_mm']=(main.bounds*1000).round(3).tolist();summary['main_enclosure_depth_budget_mm']={'floor':3,'underside_support':6.5,'highest_point_above_pcb_underside':round(main.bounds[1][1]*1000,3),'lid_inside':36.1,'lid_thickness':2.5,'overall_target':38.6,'top_gap_nominal':round(36.1-9.5-main.bounds[1][1]*1000,3),'bottom_gap_nominal':round(6.5+main.bounds[0][1]*1000,3),'enclosure_cad_or_cabinet_fit_approved':False};(V/'view-manifest.json').write_text(json.dumps(summary,indent=2)+'\n')
print('Packaged PCB view, CAD models, 3D overview and 1:1 fit sheet.',flush=True)
