from pathlib import Path
import sys,bpy,bmesh,numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from touch193 import *
def clean(s):
    # Remove connected rootlets from the old display only when their host stem was
    # withdrawn, or they emerge through a freshly restored paving face.
    retired=np.array([r[2]for r in rec('旧锚点避让.json')['rejected']if r[-1]])
    footprints=[o for o in s.objects if o.get('r193_surface')]
    boxes=[bounds(o)for o in footprints]
    trees=[BVHTree.FromObject(o,bpy.context.evaluated_depsgraph_get())for o in footprints]
    removed=[]
    for o in list(s.objects):
        if o.type!='MESH'or o.get('r19_borrow')or o.hide_render:continue
        if not ('根' in o.name or '腐屑' in o.name or '落叶' in o.name or '草叶' in o.name or ('plant_scale'in o.data.attributes and not o.data.polygons)):continue
        if pid(o)or o.get('r191_role')in ('wood','shoots')or o.get('r192_role')in ('wood','fine','spray'):continue
        v=xyz(o)
        if not len(v):continue
        excluded=np.zeros(len(v),bool)
        if o.data.polygons:
            for x,y,z in retired:
                excluded|=((v[:,0]-x)**2+(v[:,1]-y)**2<.44**2)&(abs(v[:,2]-z)<.66)
        for j,(a,b,z,c,d,w) in enumerate(boxes):
            mask=(v[:,0]>a-.074)&(v[:,0]<c+.074)&(v[:,1]>b-.074)&(v[:,1]<d+.074)&(v[:,2]>z-.57)&(v[:,2]<w+.68)
            for ix in np.flatnonzero(mask):
                x,y,h=v[ix]
                if any(trees[j].ray_cast(Vector((x+dx,y+dy,h+.78)),Vector((0,0,-1)),1.52)[0] is not None for dx,dy in [(0,0),(.062,0),(-.062,0),(0,.062),(0,-.062)]):excluded[ix]=True
        if not excluded.any():continue
        if o.data.users>1:o.data=o.data.copy()
        m=o.data;bm=bmesh.new();bm.from_mesh(m);bm.verts.ensure_lookup_table()
        here={bm.verts[i]for i in np.flatnonzero(excluded)}
        if o.data.polygons:
            q=list(here)
            while q:
                vtx=q.pop()
                for ed in vtx.link_edges:
                    v1=ed.other_vert(vtx)
                    if v1 not in here:here.add(v1);q.append(v1)
        if o.data.polygons and len(here)>max(2000,len(v)*.25):
            bm.free();note('held',o.name,len(here));continue
        bmesh.ops.delete(bm,geom=list(here),context='VERTS')
        bm.to_mesh(m);bm.free();m.update()
        removed.append([o.name,int(excluded.sum()),len(here)])
    log('次根与边缘避让.json',removed);note('root fragments',len(removed),sum(r[2]for r in removed))
