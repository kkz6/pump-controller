"""Add a nominal OLED envelope to an ignored drawing-only panel copy.

The three body rectangles match the existing mechanical OLED model's bounds.
No electrical source or actual panel PCB is modified.
"""
from pathlib import Path
import pcbnew,shutil
ROOT=Path(__file__).resolve().parents[2];DST=ROOT/'build/v2-view';DST.mkdir(parents=True,exist_ok=True)
# Absolute bounds: x, KiCad-y, height above PCB underside, in mm.
boxes=[((12,4,2.6),(48,16.5,3.8),(.08,.18,.60)),((15.5,5.75,3.8),(44.5,14.75,4.79),(.025,.025,.035)),((18.81,7.46,4.79),(41.19,13.04,4.9),(.10,.20,.27))]
vrml=['#VRML V2.0 utf8','# Nominal OLED envelope from existing mechanical panel assembly; drawing only.']
for lo,hi,color in boxes:
 cx=((lo[0]+hi[0])/2-3)/2.54;cy=-((lo[1]+hi[1])/2-3)/2.54;cz=((lo[2]+hi[2])/2-1.51)/2.54;size=[(b-a)/2.54 for a,b in zip(lo,hi)]
 vrml.append('Transform { translation %f %f %f children Shape { appearance Appearance { material Material { diffuseColor %f %f %f } } geometry Box { size %f %f %f } } }'%(cx,cy,cz,*color,*size))
shutil.copytree(ROOT/'hardware/v2/panel/models',DST/'models',dirs_exist_ok=True)
modelpath=DST/'OLED-nominal-envelope.wrl';modelpath.write_text('\n'.join(vrml)+'\n')
b=pcbnew.LoadBoard(str(ROOT/'hardware/v2/panel/pump-panel-rev-f.kicad_pcb'))
for f in b.GetFootprints():
 for m in f.Models():m.m_Filename=m.m_Filename.replace('${KIPRJMOD}',str(ROOT/'hardware/v2/panel'))
 if f.GetReference()=='H1':
  model=pcbnew.FP_3DMODEL();model.m_Filename=str(modelpath);model.m_Scale.x=model.m_Scale.y=model.m_Scale.z=1;f.Models().push_back(model)
pcbnew.SaveBoard(str(DST/'panel-with-display.kicad_pcb'),b)
print('Prepared drawing-only panel copy with nominal OLED body.')
