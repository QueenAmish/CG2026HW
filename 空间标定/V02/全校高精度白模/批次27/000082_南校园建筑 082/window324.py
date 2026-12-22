"""Measure sill bearing and any likely coincidence between the visible stone and wall reveal."""
from pathlib import Path
import sys
sys.dont_write_bytecode=True;sys.path.insert(0,str(Path(__file__).resolve().parent))
from readback import *

def inspect(d,stamp,target):
    rows={};contact_errors=[];coincidences=[]
    outer={'west':(0,-1),'east':(0,1),'front':(1,-1),'rear':(1,1),'west.annex':(0,-1),
           'annex.sun':(1,-1),'annex.rear':(1,1),'wash.west':(0,-1),'wash.east':(0,1)}
    for name,(v,f)in d.items():
        if not name.startswith('glass.'):continue
        opening=name[6:];section=opening.rsplit('.',1)[0]
        a,s=outer.get(section,outer.get(section.split('.')[0]))
        m=d['skin.'+section];w=d['frame.'+opening]
        wall=index([m]);sill=index([w])
        middle=(v.min(0)+v.max(0))*.5;inner=min(m[0][:,a]*s)
        seat=min(v[:,2])-.103
        rows0=[]
        for offset in [-.162,0.,.162]:
            loc=middle.copy()
            # At 211 mm from the outside, behind the wood lower rail, inside the
            # exposed stone on all original and revised wall thicknesses.
            loc[a]=(max(m[0][:,a]*s)-.211)*s;loc[1-a]+=offset
            x,y=loc[:2]
            high=down(sill,x,y,seat+.051,.211)
            low=up(sill,x,y,seat-.164,.292)
            top=down(wall,x,y,seat+.047,.238)
            rows0.append(dict(x=x,y=y,sill_surface=high,wall_surface=top,sill_underside=low))
            if abs(high-top)<.001:coincidences.append([opening,x,y,high-top])
            if abs(low-top)>.001:contact_errors.append([opening,x,y,low-top])
        rows[opening]=rows0
    report(target,dict(sha256=stamp['sha256'],total_windows=len(rows),probes=sum(map(len,rows.values())),
      visible_coincidence=coincidences,bearing_difference=contact_errors,samples_local_m=rows))
    print('sills:',len(rows),'windows',len(coincidences),'coincident probes',len(contact_errors),'bad bearings',flush=True)
    return rows
if __name__=='__main__':
    inspect(*read_all('model.blend'),'内窗台复查.json')
