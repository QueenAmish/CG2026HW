import sys,bpy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))

from seat29 import *
from mathutils.bvhtree import BVHTree
from mathutils import Vector
import runpy
def tree(ob,top=None):
 m=ob.data;m.calc_loop_triangles()
 v=xyz(ob);f=np.empty((len(m.loop_triangles),3),'i')
 m.loop_triangles.foreach_get('vertices',f.ravel())
 return BVHTree.FromPolygons(v,f[:top],all_triangles=True)
def cast(b,p,z0=16.9):
 h=b.ray_cast((float(p[0]),float(p[1]),float(z0)),(0,0,-1),8)[0]
 return h.z if h else -99.
def run(white):
 path=LOCAL/'预审.blend'if white else FINAL
 s=op(path);s.view_layers[0].update();by={str(cid(o)):o for o in s.objects}
 assert s['edition_patch']=='R18.10'and len(bpy.data.libraries)==136
 assert all(not q.is_missing and Path(bpy.path.abspath(q.filepath)).resolve().is_relative_to(LOCAL.resolve())for q in bpy.data.libraries)
 assert not any(o.is_missing or (o.data and o.data.is_missing)for o in s.objects)
 assert not any(im.source=='FILE'and im.users and not im.packed_file for im in bpy.data.images)
 assert by['R17/DISPLAY/R17_Out_000290_000']['r1810_west_trim']==396
 layers={}
 for k,ref in {'link':'R18/NETWORK/LINK/197','pavers':'R182/FLAGS/paths/0382','roadbed':'CAMPUS/TERRAIN/1/1/0','corner':'R189/CHUNHUI/new28','fore':'R189/STONES/ARC359_tiles','base':'R1810/SONG/base','flags':'R1810/SONG/flags','spring':'R17/DISPLAY/R17_Out_000290_000','foot':'R1810/SONG/plinth'}.items():
    layers[k]=tree(by[ref],by[ref].get('top_triangles'))
 # Door landing at the far end uses its original slot-6 granite; joints there expose that same underlying stone.
 host=by['CAMPUS/TERRAIN/1/1/0'];mm=host.data;mm.calc_loop_triangles()
 assert '支路与步行硬地'in mm.materials[6].name
 floor_plates=[q.vertices[:]for q in mm.loop_triangles if q.material_index==6]
 layers['apron']=BVHTree.FromPolygons(xyz(host),floor_plates,all_triangles=True)
 def walk(p):
    return max((cast(layers[k],p),k)for k in ('link','pavers','corner','fore','base','flags','spring','apron'))
 d=read(IN/'probe.json');rec={};stems=[];obstacles=[]
 for k in ['R17/AMENITY/PATH-301016520-004','R17/AMENITY/PATH-301016548-009','R17/DISPLAY/R17_Out_000290_000','R17/DISPLAY/R17_Out_000278_000']:
    obstacles.append((k,tree(by[k])))
 if not white:
    for k,o in by.items():
        if k.startswith('R1810/SONG/tree') and o.type=='MESH':
            obstacles.append((k,tree(o)))
 full=[];recs=[]
 for name,lines in d['paths'].items():
    counts=0;maxjump=0;block=[];off=[];val=[];g=[];skips=[]
    for j,pts in enumerate(lines):
        zz=[]
        for p in pts:
            h,owner=walk(p)
            ref=cast(layers['roadbed'],p);counts+=1
            if h<0:off.append([j,p,h,ref])
            if ref-h>.004:skips.append([j,p,h,ref])
            zz.append(h)
        # Longitudinal checks at walker height. Include the two poles on the fork.
        for i,(p,q) in enumerate(zip(pts,pts[1:])):
            u=np.array([*p,zz[i]]);v=np.array([*q,zz[i+1]]);vec=v-u
            for k0,ob in obstacles:
                for shift in (.63,1.63):
                    if ob.ray_cast(u+[0,0,shift],vec,np.linalg.norm(vec)+.0001)[0]is not None:block.append([k0,j,p,shift])
        jumps=abs(np.diff(zz));worst=int(np.argmax(jumps));val.append([j,float(jumps[worst]),pts[worst],zz[worst],zz[worst+1]])
        maxjump=max(maxjump,float(jumps[worst]));g.append(zz)
    recs.append(dict(route=name,count=counts,gap_count=len(off),example=off[:2],cover=len(skips),intrusion=skips[:2],jump=maxjump,worst=val,obstruction_count=len(block),contacts=block[:2]))
    full.append(dict(name=name,lines=lines,z=g))
    print('route',name,counts,len(off),len(skips),len(block),maxjump,val[1],flush=True)
 seam=[]
 for kind,l,r in d['seams']:
    x,k=walk(l);y,w=walk(r);seam.append([abs(x-y),kind,l,r,k,w,x,y])
 peer=[]
 for d0 in d['existing']:
    q=d0['p'];h,k=walk(q)
    peer.append([abs(q[2]-h),q,k,h])
 print('joins',len(seam),max(seam),flush=True)
 print('existing',len(peer),max(peer),flush=True)
 floor=by['R1810/SONG/plinth']
 points=xyz(floor)[:4];bmin=[]
 for i,p in enumerate(points):
    for t in np.linspace(.0,1.,31):
        q=p*(1.-t)+points[(i+1)%4]*t;bmin.append(cast(layers['roadbed'],q)-q[2])
 print('solid',min(bmin),max(bmin),flush=True)
 seamtest=read(IN/'pier.json');fails=[];shift=[]
 main=by['R17/DISPLAY/R17_Out_000290_000'];q=main.data;q.calc_loop_triangles()
 lift=xyz(main)
 f=np.asarray([face.vertices[:] for face in q.loop_triangles if face.material_index==0])
 levels=lift[f,2]
 mask=(abs(levels.max(1)-12.365)<.00001)&(abs(levels.min(1)-10.28)<.00001)
 print('plinth vertical triangles',mask.sum(),flush=True)
 assert mask.sum()>=64
 pier=BVHTree.FromPolygons(lift,f[mask],all_triangles=True)
 for x,y,lev,dx,dy,edge in seamtest:
    h=pier.ray_cast((x,y,lev),(dx,dy,0),.075)[0]
    if not h:fails.append([x,y,lev,edge])
    else:shift.append(abs(float(np.hypot(h.x-x,h.y-y))-.033))
 print('wall',len(seamtest),len(fails),max(shift),fails[:2],flush=True)
 assert not fails and max(shift)<.001
 passed=not any(q['gap_count'] or q['cover']or q['obstruction_count'] or q['jump']>(.168 if q['route']=='step'else .037)for q in recs)and max(seam)[0]<.03 and max(peer)[0]<.03 and min(bmin)>.03
 rec=dict(passed=bool(passed),file=path.name,sha=digest(path),libraries=len(bpy.data.libraries),walks=recs,old_count=len(peer),worst_old=max(peer),paired=len(seam),peak=max(seam),base_checks=len(bmin),base_bury=float(min(bmin)),objects=len(s.objects),wall_probes=len(seamtest),wall_error=max(shift))
 write(OUT/('白模验证.json' if white else '定版验证.json'),rec)
 write(OUT/('白模剖面.json' if white else '定版剖面.json'),dict(paths=full,seams=seam))
 assert passed,rec
if __name__=='__main__':run('white' in sys.argv)
