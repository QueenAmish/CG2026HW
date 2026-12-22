"""Place three unedited R17 neighbour fragments at their native coordinates before construction."""
from position import *
import bpy,gzip
D=[('000047','R17_Out_000047','b2efee20d332d912cb60345fb8537273ea197abd7853e25165c79ca9f2bd6c44',1,1),('000052','R17_Out_000052','0f2d6adf4545f4b0b7684726844c17a8be127eb66392a35a49de0490102ad784',0,1),('000050','R172_Out_000050','a5473a2a6482c259d183d73dbd6126d31624e40363f233d08cd86db85bc10bc1',1,-1)]
def path(name):
    if name=='000050':return HERE.parents[1]/'批次25/000050_第二教学楼/scene.blend'
    return HERE.parents[2]/'M3-R17全校白模区环境提升/实景精修/装配/实网格'/(name+'.blend')
def attach(collection,extract=False,whole=False):
    frozen=HERE/'R171.facing.json.gz'
    info={}
    if extract:window={}
    else:
        assert sha(frozen)==load('实楼接边.json')['window_sha256']
        with gzip.open(frozen,'rt',encoding='utf8')as g:window=json.load(g)
    for name,group,dig,axis,sign in D:
        file=path(name)
        if extract or(whole and file.is_file()and sha(file)==dig):
            assert sha(file)==dig
            with bpy.data.libraries.load(str(file),link=False)as (d,w):w.collections=[group]
            c=w.collections[0];collection.children.link(c)
            bpy.context.view_layer.update();raw=[];lo=9999
            for o in c.all_objects:
                if o.type!='MESH':continue
                pts=[list(o.matrix_world@v.co)for v in o.data.vertices]
                val=[inv(*q)[axis]*sign for q in pts]
                raw.append((o,pts,val));lo=min(lo,min(val))
            if extract:
                verts=[];faces=[]
                for o,points,vals in raw:
                    local_map={}
                    if min(vals)>lo+1.45:continue
                    for f in o.data.polygons:
                        if min(vals[i]for i in f.vertices)>lo+1.45:continue
                        poly=[]
                        for i in f.vertices:
                            if i not in local_map:local_map[i]=len(verts);verts.append(points[i])
                            poly.append(local_map[i])
                        faces.append(poly)
                window[name]=dict(points=verts,faces=faces,sha=dig)
        else:
            clip=window[name];assert clip['sha']==dig
            c=bpy.data.collections.new(group);collection.children.link(c)
            m=bpy.data.meshes.new(name+' facing strip')
            m.from_pydata(clip['points'],[],clip['faces']);m.update()
            c.objects.link(bpy.data.objects.new(name+' · true facing strip',m))
            lo=min(inv(*p)[axis]*sign for p in clip['points'])
        info[name]=dict(source_sha256=dig,local_axis=axis,extreme=float(sign*lo),side=sign,
            lower_bound_m=float(lo-max(q[axis]*sign for q in MAIN)))
        print(name,info[name]['lower_bound_m'],flush=True)
        assert info[name]['lower_bound_m']>.2
    if extract:
        with gzip.GzipFile(filename=str(frozen),mode='wb',mtime=0)as f:f.write(json.dumps(window,separators=(',',':')).encode('utf8'))
        write('实楼接边.json',dict(source=info,window_sha256=sha(frozen)))
    return info
if __name__=='__main__':attach(bpy.context.scene.collection,True,True)

