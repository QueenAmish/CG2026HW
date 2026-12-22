"""Combine scalar channels to cut shader samplers. Preserve colour, XY mapping and bump inputs."""
from base18 import *
import bpy
def optimize(s):
 out=[];cache={}
 for g in list(bpy.data.node_groups):
    if not g.name.startswith(('R17 · CC0 土','R17.1 · 低茬')):continue
    d=collections.defaultdict(dict)
    for n in list(g.nodes):
        if n.type!='TEX_IMAGE' or not n.image:continue
        for tag in ('AO','Rough','Displacement'):
            if '_'+tag+'.' in n.image.name:
                d[n.image.name.split('_'+tag+'.')[0]][tag]=n
    for label,nodes in d.items():
        if len(nodes)!=3:continue
        ordered=[nodes[x]for x in ['AO','Rough','Displacement']]
        uv=[n.inputs[0].links[0].from_socket if n.inputs[0].links else None for n in ordered]
        if len(set(uv))!=1:continue
        ref=ordered[0]
        if label not in cache:
            w,h=ref.image.size
            assert all(tuple(n.image.size)==(w,h) and n.image.colorspace_settings.name=='Non-Color'for n in ordered),[(n.image.name,n.image.colorspace_settings.name,list(n.image.size))for n in ordered]
            px=np.ones((w*h,4),'f');tmp=np.empty_like(px)
            for i,n in enumerate(ordered):
                n.image.pixels.foreach_get(tmp.ravel());px[:,i]=tmp[:,0]
            data=bpy.data.images.new('ARD '+label,width=w,height=h,alpha=False,is_data=True)
            data.colorspace_settings.name='Non-Color';data.pixels.foreach_set(px.ravel());data.update()
            data.file_format='PNG';data.filepath_raw=str(D/('packed-'+str(len(cache))+'.png'))
            data.save();data.pack();data.filepath='//ARD/'+str(len(cache))+'.png'
            cache[label]=data
            del px,tmp
        t=g.nodes.new('ShaderNodeTexImage');t.location=ref.location;t.image=cache[label]
        t.interpolation=ref.interpolation;t.extension=ref.extension;t.projection=ref.projection;t.label='微遮蔽 / 粗糙度 / 起伏'
        if uv[0]:g.links.new(uv[0],t.inputs[0])
        sp=g.nodes.new('ShaderNodeSeparateColor');sp.location=(t.location.x+285,t.location.y-100);g.links.new(t.outputs[0],sp.inputs[0])
        for j,n in enumerate(ordered):
            assert not n.outputs[1].is_linked
            for edge in list(n.outputs[0].links):g.links.new(sp.outputs[j],edge.to_socket)
            g.nodes.remove(n)
        out.append([label,g.name])
        print('ARD',g.name,label,flush=True)
 write(CHECK/'地表通道.json',dict(packed=out,unique=len(cache)))
 assert out
