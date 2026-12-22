"""Read-only signed 336 in-memory placement and portable copy of the facing 1.4 m strip."""
from position import *
import bpy,gzip,json
NAME='R17_Out_000043'
N_SHA='69b4ea43cc1ea13e44544c64a0628a8e57c94144230ffd4fa774df221ce2428c'
def attach(context,extract=False):
    near=HERE.parents[2]/'M3-R17全校白模区环境提升/实景精修/装配/实网格/000043.blend'
    snap=HERE/'R171.336.north.json.gz'
    if near.exists():
        assert sha(near)==N_SHA
        with bpy.data.libraries.load(str(near),link=False)as (d,w):w.collections=[NAME]
        group=w.collections[0]
        context.children.link(group)
        bpy.context.view_layer.update()
        if extract:
            verts=[];polys=[]
            for o in group.all_objects:
                if o.type!='MESH':continue
                points=[list(o.matrix_world@v.co)for v in o.data.vertices]
                vv=[inv(*t)[1]for t in points]
                mp={}
                for face in o.data.polygons:
                    if max(vv[t]for t in face.vertices)<-15.34:continue
                    ids=[]
                    for t in face.vertices:
                        if t not in mp:mp[t]=len(verts);verts.append(points[t])
                        ids.append(mp[t])
                    polys.append(ids)
            d=dict(source_sha256=N_SHA,source_group=NAME,vertices=verts,polys=polys)
            with gzip.GzipFile(filename=str(snap),mode='wb',mtime=0)as f:f.write(json.dumps(d,separators=(',',':')).encode('utf8'))
            write('R171.336.north.json',dict(source_sha256=N_SHA,sha256=sha(snap),vertices=len(verts),polygons=len(polys)))
    else:
        assert not extract and sha(snap)==load('R171.336.north.json')['sha256']
        with gzip.open(snap,'rt',encoding='utf8')as f:d=json.load(f)
        assert d['source_sha256']==N_SHA
        group=bpy.data.collections.new(NAME)
        context.children.link(group)
        mesh=bpy.data.meshes.new('336 · original northern band')
        mesh.from_pydata(d['vertices'],[],d['polys']);mesh.update()
        ob=bpy.data.objects.new('R17.Out.000043.Selected',mesh);group.objects.link(ob)
        bpy.context.view_layer.update()
    front=max(inv(*(o.matrix_world@p.co))[1]for o in group.all_objects if o.type=='MESH'for p in o.data.vertices)
    assert front < -NS-.3
    return dict(signed_neighbour='000043',sha256=N_SHA,northern_extent_toward_hall_m=front)
def extract_readonly():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    print(attach(bpy.context.scene.collection,True))

