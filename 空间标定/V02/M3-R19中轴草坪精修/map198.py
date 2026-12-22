"""Metric UV and weathering coordinates for R19.7, leaving vertex and triangle buffers untouched."""
import sys,re,collections,bpy,numpy as np,hashlib
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from context198 import *
from base19 import note
def family(t):
 if t.startswith('日常 · '):
    name=t.split(' · ')[-1]
    if name in ('青布','帆布','藏青','绿篷','篷边'):return 'textile'
    if name in ('车座','皮','革'):return 'leather'
    if name in ('栗','柚木'):return 'timber'
    if name in ('银','铝','墨铁','铜','钢蓝','玄漆'):return 'metal'
    if name in ('朱','枣红','墨绿','黄','樱','旧红','珐琅','米白','青瓷','烟蓝','蓝','旧白'):return 'enamel'
    if name=='橡胶':return 'rubber'
    if name.startswith('砖')or name in ('花岗岩','地基'):return 'paving'
    if name in ('书脊','纸','象牙'):return 'paper'
    if name in ('落黄','叶','枯叶','叶2','新叶','深叶'):return 'leaf'
    return
 if '户外木条'in t:return 'timber'
 if t.startswith(('R195 · beech','R195 · oak','R195 · walnut'))or(t.startswith('R194 · ')and (' wood ' in t or ' wood_light 'in t)):return 'casewood'
 if t.startswith(('R195 · fabric_gray','R195 · leather'))or(t.startswith('R194 · ')and (' fabric 'in t or ' white linen'in t)):return 'textile'
 if t.startswith(('R195 · lime','R195 · offwhite','R195 · cornice')) or (t.startswith('R194 · ')and ' plaster ' in t):return 'lime'
 if t.startswith('R195 · interior')or (t.startswith('R194 · ')and ' floor 'in t):return 'interior'
 if t.startswith(('R185 怀士堂 · glaze','R172 537 glaze','R186 · glazed','R186 · tilebase','R186 · tileedge','R193 · 蓝釉花砖'))or (t.startswith(('R193 ','R194 ·','R17 0'))and (' roof 'in t or ' glazed 'in t or ' tile 'in t or ' clay roof_clay'in t)):return 'glaze'
 if t.startswith('R195 · primer'):return 'mark'
 if t.startswith(('新梢 · 叶面','R17.1 · 乔木 · ','R17.1 · 地表自然物','R17 · 林下弧垂','R10 · R162 林下草本','R17 · 叶 '))and ('叶' in t or '草本' in t or '蕨' in t):return 'leaf'
 if '矮茬材质' in t:return 'lawn'
 if t.startswith('R16.2 · 生活细节 · 花岗岩'):return 'stone'
 if t.startswith(('连续树皮 ·','R17 · CC0 扫描树皮')):return 'bark'
 if t.startswith(('中轴 · 草坡 · 细叶','中轴 · 附生','中轴 · 西侧草沿','中轴 · 棕榈叶','中轴 · 落叶','R19 · 荫绿','中轴 · 鲜叶')):return 'leaf'
 if t.startswith(('R17 · 校园土草过渡','R193 · 阴生草毡')):return 'soil'
 if 'mortar' in t or t.startswith('R193 · 旧灰缝'):return 'mortar'
 if t.startswith(('R193 · 红褐旧砖','R193 · 手砌深砖','005 · brick.','R172 537 clay'))or (' brick 'in t and t.startswith(('R193 ','R194 ·','R17 000003')) and not any(x in t for x in ('brick-bond','288 ·'))):return 'clay'
 if t.startswith(('东道 · 暖褐主路','东道 · 窄压边石','R182 · 支路洗石','R182 · 道板','R182 · 水泥接面','R182 · 亲新细粒','入户实铺 · 浅','入户实铺 · 旧','入户实铺 · 灰','入户实铺 · 边','R17.1 校道 ·','R193 · 压边石','R193 · 石阶','R195 · concrete','R195 · edge_stone','R195 · weather','全校 · R05 · 齐平切石边')):return 'paving'
 if t.startswith(('R182 · 砂浆','入户实铺 · 座浆')):return 'joint'
 if t.startswith('R194 ·')and (' stone 'in t or ' tread 'in t):return 'step' if '81 · stone stone.001' in t or 'tread'in t else 'stone'
 if t.startswith('R193 ') and ' stone 'in t:return 'stone'
 if t.startswith('R195 · glass ') or re.match(r'^R195 · (80|81|89|91|115|124) · glass ',t):return 'glass'
def uvwrite(m,arr):
 assert len(arr)==len(m.loops)
 active=m.uv_layers.active.name if m.uv_layers.active else ''
 render=next((x.name for x in m.uv_layers if x.active_render),None)
 u=m.uv_layers.new(name='R198_detail',do_init=False)
 if not u:raise ValueError(m.name)
 u.data.foreach_set('uv',np.ascontiguousarray(arr,dtype='f').ravel())
 if active:
    m.uv_layers.active=m.uv_layers[active]
    if render:m.uv_layers[render].active_render=True
def prop(m,vs,ix,poly,sl,bench,hash0):
 # Wood runs along the long local axis of every independent seat.
 v=vs[ix];n=np.empty((len(m.polygons),3),'f');m.polygons.foreach_get('normal',n.ravel())
 normal=np.abs(n[poly]);axis=normal.argmax(axis=1)
 if bench:
    u=np.where(axis==0,v[:,1]/.3,np.where(axis==1,v[:,2]/.56,v[:,1]/.53))
    w=np.where(axis==0,v[:,2]/.46,v[:,0]/1.88)
    # Adjacent boards have different cuts through the same source.
    u+=np.where(v[:,2]>.521,.153,0)+hash0
    w+=np.where(v[:,2]>.521,.263,0)+hash0*.713
 else:
    # For vertical weave use the horizontal component perpendicular to the face.
    u=np.where(axis==0,-v[:,1],v[:,0])
    w=np.where(axis==2,v[:,1],v[:,2])
    for i,t in enumerate(sl):
        if t in ('timber','textile','leather','casewood'):
            take=np.where(mi_from_poly(m,poly)==i)[0]
            if t=='casewood':
                # Follow vertical stiles and horizontal boards independently.
                l=np.minimum.reduceat(v,np.r_[0,np.flatnonzero(np.diff(poly))+1],axis=0)
                h=np.maximum.reduceat(v,np.r_[0,np.flatnonzero(np.diff(poly))+1],axis=0)
                span=(h-l)[poly[take]]
                ax=span.argmax(axis=1)
                vv=v[take]
                u[take]=np.where(ax==0,vv[:,1]+vv[:,2],np.where(ax==1,vv[:,0]+vv[:,2],vv[:,1]+vv[:,0]))/.58
                w[take]=vv[np.arange(len(vv)),ax]/1.66
            elif t=='timber':
                cross=(axis[take]==1)&(np.abs(v[take,0])<.155)
                a,b=u[take].copy(),w[take].copy()
                u[take]=np.where(cross,b,a)/.47;w[take]=np.where(cross,a,b)/1.18
            else:
                step=.187 if t=='leather'else .312
                u[take]/=step;w[take]/=step
    u+=hash0;w+=hash0*.7
 uvwrite(m,np.c_[u,w])
def mi_from_poly(m,poly):
 a=np.empty(len(m.polygons),'i');m.polygons.foreach_get('material_index',a);return a[poly]
def masonry(o,v,ix,mi,start,count,sl,hash0):
 m=o.data
 use=np.flatnonzero(np.array([k=='clay' for k in sl])[mi]&(count==4))
 if len(use)<4:return 0
 idx=start[use,None]+np.arange(4)
 # Lengths are taken on saved face edges, not an assumed wall pitch.
 A=v[ix[idx]];side1=A[:,1]-A[:,0];side2=A[:,3]-A[:,0]
 a=np.linalg.norm(side1,axis=1);b=np.linalg.norm(side2,axis=1)
 L=np.maximum(a,b);S=np.minimum(a,b)
 val=(L>.072)&(L<.334)&(S>.031)&(S<.137)&(np.abs((side1*side2).sum(1))<a*b*.061)&(np.linalg.norm(A[:,2]-A[:,1]-side2,axis=1)<.009)
 if val.sum()<5:return 0
 idx=idx[val];v0=A[val].mean(1);L=L[val];S=S[val]
 phase=(v0@np.array([37.77,28.443,114.578])+360*hash0)
 r=(np.sin(phase)*2924.165)%1.;i=np.minimum((r*56).astype(int),55)
 # UV islands stay inside the brick faces of red_brick_03. Never paste its pointing on the model.
 cx=(np.where((i//4)%2==0,.193,.094)+(i%4)*.196)
 cy=1-((i//4+.604)/14.)
 u=np.where((a[val]>b[val])[:,None],np.array([0.,1.,1.,0.]),np.array([0.,0.,1.,1.]))
 w=np.where((a[val]>b[val])[:,None],np.array([0.,0.,1.,1.]),np.array([0.,1.,1.,0.]))
 atlas=np.full((len(m.loops),2),.5,'f')
 atlas[idx,0]=cx[:,None]+(u-.5)*(.123+.008*np.sin(phase))[:,None]*np.sign(np.sin(phase*2.3))[:,None]
 atlas[idx,1]=cy[:,None]+(w-.5)*.032*np.sign(np.sin(phase*.87))[:,None]
 uvwrite(m,atlas)
 colour=np.zeros((len(m.loops),4),'f')
 colour[idx,0]=u;colour[idx,1]=w;colour[idx,2]=r[:,None];colour[idx,3]=1.
 attr=m.color_attributes.new(name='R198_unit',type='BYTE_COLOR',domain='CORNER')
 attr.data.foreach_set('color',colour.ravel())
 return len(idx)
def prep(s):
 used=set();done=[];totals=collections.Counter()
 for o in s.objects:
    if o.type!='MESH' or o.hide_render or not o.data.polygons:continue
    m=o.data
    if m in used:continue
    used.add(m);sl=[family(x.name)if x else None for x in m.materials]
    put=bool({'timber','textile','leather','casewood'}&set(sl))
    if not put and ('clay'not in sl or len(m.polygons)<5):continue
    ix=np.empty(len(m.loops),'i');m.loops.foreach_get('vertex_index',ix)
    st=np.empty(len(m.polygons),'i');m.polygons.foreach_get('loop_start',st)
    mi=st.copy();m.polygons.foreach_get('material_index',mi)
    count=np.diff(st,append=len(ix))
    A=np.empty((len(m.vertices),3),'f');m.vertices.foreach_get('co',A.ravel())
    frac=int.from_bytes(hashlib.sha256(o.name.encode()).digest()[:3],'little')/16777216.
    if put:
        prop(m,A,ix,np.repeat(np.arange(len(st)),count),sl,o.name.startswith('木石长凳'),frac)
        totals['directional']+=1;done.append([o.name,'UV',len(st)])
    elif 'clay'in sl:
        q=masonry(o,A,ix,mi,st,count,sl,frac)
        if q:totals['faces']+=int(q);done.append([o.name,'brick',int(q)])
 note('detail map',totals,len(done))
 return dict(results=done,counts=dict(totals))
