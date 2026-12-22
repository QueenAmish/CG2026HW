from detail22 import *
import re
def carry():
 for p in DIST.rglob('*'):
    if not p.is_file():continue
    k=p.relative_to(DIST).as_posix()
    if k.startswith(('装配/','公共设施/','连片分区/','复现/','复核/重开/')) or p.suffix=='.blend' or k in ['技术报告.md','打开说明.md','独立复核.py','SHA256SUMS.txt']:continue
    dst=target(p);dst.parent.mkdir(parents=True,exist_ok=True)
    if p.suffix in ['.html','.csv','.py']:
        s=p.read_text('utf8').replace(SCENE.name,HOST.name)
        if k=='校园导览.html':
            s=s.replace('R18.3','R18.4').replace('检查图/绿地/R183_校园总览.png','检查图/近景/R184_校园总览.png').replace('<a class="pill" href="绿地近景对照.html">','<a class="pill" href="球场与校道对照.html">最新对照</a><a class="pill" href="绿地近景对照.html">')
        if k=='绿地近景对照.html':
            s=s.replace('<nav>','<nav><a href="球场与校道对照.html">R18.4 近景</a>').replace('从树根到道路边缘，沿十个地面机位回看校园。','本页是 R18.3 地被修订存档。看最新材质和道路，请打开 R18.4 近景。')
        dst.write_text(s,'utf8')
    elif not dst.exists():shutil.copyfile(p,dst)
 (OUT/'复核/重开').mkdir(exist_ok=True)
def verifier():
 s=(DIST/'独立复核.py').read_text('utf8')
 s=s.replace('*R18.3.blend','*R18.4.blend').replace("'R18_Road':303","'R18_Road':334")
 s=s.replace(" result=dict(revision='R18.3',",''' scene_file,herb_host=p,h
 # R18.4 compares the saved mesh at every base and both ends of every rail.
 cage=rd(QA/'近景/围网分段.json')
 hosts=[seen[k]for k in seen if k.startswith('R184/COURT/')]
 assert len(hosts)==len(cage['courts'])==7
 turf=next(g for g in bpy.data.node_groups if g.get('r184_surface'))
 assert sum(bool(n.type=='TEX_IMAGE'and n.image and n.image.packed_file)for n in turf.nodes)==20
 assert sum(1 for g in bpy.data.node_groups if g.get('r184_finish'))==7
 assert all(len(g.nodes)>0 for g in bpy.data.node_groups if g.get('r184_finish'))
 assert len([m for m in bpy.data.materials if m.get('r184_bark')])>=20
 assert len([o for o in bpy.data.objects if o.get('r184_split_north')==52])>=1
 slab=seen['R184/ROAD/284']
 assert len(slab.data.polygons)>5000 and not slab.hide_render
 checks=0;rails=0;footerr=[];insertion=[];gaps=[]
 def foot(o):
    x=o.evaluated_get(dg).data
    return BVHTree.FromPolygons([o.matrix_world@v.co for v in x.vertices],[p.vertices[:]for p in x.polygons])
 pads=[(np.array([o.matrix_world@__import__('mathutils').Vector(c)for c in o.bound_box]),foot(o))for k,o in seen.items() if k.startswith('CAMPUS/TERRAIN/') and k.endswith('/3')and not o.hide_render]
 def z_at(p):
    hit=[]
    for box,bvh in pads:
        if (p[:2]<box[:,:2].min(0)-.001).any()or(p[:2]>box[:,:2].max(0)+.001).any():continue
        pos=bvh.ray_cast((*p[:2],80.),(0.,0.,-1.),140.)[0]
        if pos:hit.append(pos.z)
    assert hit,p
    return max(hit)
 for a in cage['courts']:
    ob=seen['R184/COURT/'+a['key']]
    assert not ob.hide_render and len(ob.data.polygons)==a['faces']
    v=np.empty((len(ob.data.vertices),3),'f');ob.data.vertices.foreach_get('co',v.ravel())
    for j,p,z in a['uprights']:
        mid=v[j:j+4].astype(float).mean(0)
        assert np.linalg.norm(mid[:2]-p[:2])<.00012
        floor=z_at(mid)
        footerr.append(abs(floor-p[2]))
        if i==0:
            edge=np.array([z_at(k) for k in v[j:j+4]])
            assert np.all(v[j:j+4,2]<edge)and np.all(v[j+4:j+8,2]>edge),a['key']
        assert v[j,2]<floor<v[j+4,2]
        assert v[j+8,2]<v[j+4,2] and v[j+16,2]<v[j+12,2] and v[j+24,2]<v[j+20,2]
        checks+=1
    for j,p,q,h0,h1 in a['spans']:
        p,q=np.asarray(p),np.asarray(q)
        d=q[:2]-p[:2];L=np.linalg.norm(d);d/=L
        for b,h in [(j,h0),(j+8,h1)]:
            ends=v[b:b+8].astype(float)
            reach=(ends[:,:2]-p[:2])@d
            insertion.extend([.0415-reach.min(),.0415-(L-reach.max())])
            assert abs(ends.mean(0)[2]-(p[2]+q[2])*.5-h)<.00012
            rails+=1
    gaps.extend(gate['width']for gate in a['gates'])
 assert s.get('r184_edition')=='R18.4'
 assert control.get('r184_hard_clear')==3 and gn.get('r184_hard_clear')==7
 assert sum(k.startswith('R184/EDGE/')for k in seen)==7
 assert sum(k.startswith('R184/CAM/')for k in seen)==8
 import gzip
 rootlines=json.loads(gzip.decompress((QA/'近景/实根.json.gz').read_bytes()).decode('utf8'))
 buried=[]
 for row in rootlines:
    x,y=row['bucket'];o=seen['R184/ROOT/%d/%d'%(x,y)];p=row['end']
    ring=np.array([v.co[:]for v in o.data.vertices[p:p+12]])
    assert len(ring)==12 and ring[3,2]>ring[9,2]
    buried.append(float(row['tip'][2]-ring[:,2].max()))
 assert min(buried)>.014 and len(buried)==1230
 assert min(insertion)>.008 and min(gaps)>1.7 and max(footerr)<.001
 p,h=scene_file,herb_host
 result=dict(revision='R18.4',root_tips=len(buried),min_burial=min(buried),court_bases=checks,gate_count=len(gaps),min_opening_m=min(gaps),rails=rails,min_insertion_m=float(min(insertion)),support_delta_max_m=max(footerr),''')
 (OUT/'独立复核.py').write_text(s,'utf8')
if __name__=='__main__':carry();verifier()
