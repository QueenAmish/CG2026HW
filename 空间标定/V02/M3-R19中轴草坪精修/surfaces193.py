from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from base193 import *
from probe19 import *
def dump_ground(s):
    q=groups(s);meta=[];ex=[]
    for o in s.objects:
        if o.hide_render or o.type!='MESH'or not len(o.data.polygons):continue
        i=pid(o);m=o.data;name=o.name
        ground=('地表与附属'in q.get(o,'')and not any(x in name for x in ['杆','灯','树池','长凳','分类桶','垃圾','腐屑','石凳']))
        site=i in targets and not name.startswith('R17_In_') and (i not in (5,14) or 'ENTRY'in key(o)or 'steps'in name or 'screen'in name)
        if not (ground or site):continue
        m.calc_loop_triangles()
        v=xyz(o);f=np.empty((len(m.loop_triangles),3),'i');mi=np.empty(len(f),'i');idx=mi.copy()
        m.loop_triangles.foreach_get('vertices',f.ravel());m.loop_triangles.foreach_get('material_index',mi);m.loop_triangles.foreach_get('polygon_index',idx)
        tri=v[f];a,b,c=tri.transpose(1,0,2);area=np.cross(b-a,c-a)
        if ground:
            mask=(abs(area[:,2])>1.e-8)
            tag='soil'if ('接地与绿地'in name or'草肩'in name or '绿边还原'in name)else 'road'
        else:
            if i in (80,81,89,115,124):mask=np.ones(len(tri),bool)
            else:
                mask=(abs(area[:,2])>1.e-7)&(tri[:,:,2].min(1)<(28 if i==288 else 25 if i in (3,4,139,91,96)else 21.7))
            tag='building'
        if mask.any():
            n=len(meta);t=tri[mask].astype('f')
            np.savez_compressed(cache/f'ground{n}.npz',v=t,m=mi[mask],f=idx[mask])
            meta.append(dict(key=key(o),name=name,type=tag,pid=i,slots=[a.name if a else '' for a in m.materials],bbox=bounds(o),faces=len(t)))
        if i and site and i not in (5,14):
            for n in np.unique(mi):
                keep=mi==n;pts=tri[keep].reshape(-1,3)
                ex.append([i,name,int(n),m.materials[n].name if n<len(m.materials)and m.materials[n]else '',float(np.linalg.norm(area[keep],axis=1).sum()/2),pts.min(0),pts.max(0),int(keep.sum())])
    dump(cache/'materials.json',ex);dump(cache/'surface.json',meta);note('files',len(meta))
    # Unmodified model control locations, top surfaces and material at the nominal approaches.
    B=D.parent/'全校高精度白模'
    ps={int(r['part_id'][-6:]):(B/r['directory']).resolve()for r in read(B/'全校建筑推进台账.json')['parts'] if r.get('directory')and int(r['part_id'][-6:])in targets}
    entries={}
    for i,p in ps.items():
        if not (p/'model.json').is_file():continue
        r=read(p/'model.json')
        entries[i]={k:r.get(k)for k in ('site_contacts','paths','levels','control_points','campus_terrain_replace_world_xy')}
    dump(cache/'entries.json',entries)
if __name__=='__main__':dump_ground(openfile(prev))
