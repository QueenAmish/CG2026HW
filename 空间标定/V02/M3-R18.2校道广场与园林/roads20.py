import sys,bpy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from land20 import *
from mathutils import Vector
from math import cos,sin,pi,tau
from finish18 import feed,make
def materials():
 with bpy.data.libraries.load(str(REL/'装配/建筑饰面R181.blend'),link=True)as (a,b):b.node_groups=list(a.node_groups)
 b.node_groups[0].library.filepath='//建筑饰面R181.blend'
 atlas={n.name.split(' · ')[1]:n for n in b.node_groups}
 arr=[]
 def add(name,color,scan,w,r,s,a,metal=0.):
    m=bpy.data.materials.new('R182 · '+name+' '+color);m.diffuse_color=colarr(color);m.roughness=r;m.metallic=metal;m.use_nodes=True
    tr=m.node_tree;p=tr.nodes['Principled BSDF'];p.inputs['Metallic'].default_value=metal
    n=tr.nodes.new('ShaderNodeGroup');n.node_tree=atlas[scan];n.location=(-485,273)
    g=make(tr,'NewGeometry',-745,185)
    vals=[colarr(color),colarr(color),g.outputs['Normal'],r,w,.75 if not metal else .17,s,a,.67 if not metal else .22,.0,.37]
    for j,v in enumerate(vals):feed(tr,n.inputs[j],v)
    for j,nm in enumerate(['Base Color','Roughness','Normal']):feed(tr,p.inputs[nm],n.outputs[j])
    m['r182_scan']=scan;arr.append(m)
 for h in ['aaa594','a19d8d','aca799','a49e8e','b2ad9f','736958','796953','807d71']:
    add('亲新细粒花岗石',h,'trowel',.37,.72,1.46,.1228)
 for h in ['a5a194','b8b5a9','aaa696','b1a997','918a7a']:add('道板',h,'trowel',.33,.67,1.24,-.179)
 for h in ['8d8c82','8a897f','99968c','918d82']:add('水泥接面',h,'deck',.39,.81,.81,.11)
 for h in ['a79b86','a6998a','aeaa9c','9e9483']:add('支路洗石',h,'trowel',.36,.76,1.5,.0)
 for name,h,kind,w,r,m in [('砂浆','5d584b','aggregate',.25,.84,0),('青灰压顶','8b897d','trowel',.32,.72,0),('素色石基','aaa38f','softstone',.30,.78,0),('铁灰喷涂','344442','ceramic',.18,.43,.45),('铸铁','434844','aggregate',.32,.63,.67),('网底','191d1b','ceramic',.13,.81,0),('木板心','855237','varnish',.48,.54,0),('木板边','95623f','varnish',.46,.52,0),('紧固件','8b8a7b','ceramic',.12,.37,.82),('树床','5e6536','glaze',.66,.88,0),('湿石','717268','trowel',.38,.77,0),('草褐','686c36','glaze',.48,.78,0),('分拣口','47766b','ceramic',.24,.41,.33),('石腰','ada28d','trowel',.25,.69,0)]:
    add(name,h,kind,w,r,1.4 if m else 1.15,.123,m)
 assert len(arr)==35,len(arr)
 return arr
def mesh(v,f,mi,k,caption,group,unit=None,level='inferred'):
 v=np.asarray(v,'f');f=np.array(f,'i');mi=np.asarray(mi,'i')
 assert np.isfinite(v).all() and mi.min()>=0 and mi.max()<len(PALETTE)
 m=bpy.data.meshes.new(caption)
 m.vertices.add(len(v));m.vertices.foreach_set('co',v.ravel());m.loops.add(f.size);m.loops.foreach_set('vertex_index',f.ravel());m.polygons.add(len(f));m.polygons.foreach_set('loop_start',np.arange(len(f),dtype='i')*f.shape[1])
 use,idx=np.unique(mi,return_inverse=True)
 for x in use:m.materials.append(PALETTE[int(x)])
 m.polygons.foreach_set('material_index',idx.astype('i'))
 if unit is not None:m.attributes.new('r182_flag_id','INT','FACE').data.foreach_set('value',np.asarray(unit,'i'))
 m.update(calc_edges=True)
 if k!='BEDS/NORTH':
    m.polygons.foreach_set('use_smooth',np.zeros(len(f),'?'))
    m.update()
 o=bpy.data.objects.new(caption,m);group.objects.link(o)
 o['component_id']='R182/'+k;o['source']='R18.1 / evaluated triangles';o['evidence']=level;o['version']='R18.2';o['display_only']=True
 return o
class Batch:
 def __init__(self):
    self.v=[];self.f=[];self.mi=[]
 def poly(self,a,m):
    for j in range(2,len(a)):self.f.append((a[0],a[j-1],a[j]));self.mi.append(m)
 def rings(self,a,m,cap=True,loop=False):
    s=len(self.v);n=len(a);w=len(a[0]);self.v.extend(np.array(a).reshape(-1,3).tolist())
    for i in range(n-1+int(loop)):
        for j in range(w):
            k=(j+1)%w;p=s+i*w;q=s+((i+1)%n)*w
            self.poly([p+j,p+k,q+k,q+j],m)
    if cap and not loop:self.poly(list(range(s,s+w))[::-1],m);self.poly(list(range(s+(n-1)*w,s+n*w)),m)
 def box(self,x,y,z,l,d,h,m,chamfer=0.):
    a=l*.5;b=d*.5;r=min(chamfer,.84*min(a,b,.5*h))
    def loop(t,margin):
        u=a-margin;v=b-margin;q=r*.62 if margin==0 else r*.26
        ps=[[-u,-v],[u,-v],[u,v],[-u,v]]if not r else[[-u+q,-v],[u-q,-v],[u,-v+q],[u,v-q],[u-q,v],[-u+q,v],[-u,v-q],[-u,-v+q]]
        return [[x+i,y+j,t]for i,j in ps]
    rings=[loop(z,r)]
    if r:rings.extend([loop(z+r,0.),loop(z+h-r,0.)])
    rings.append(loop(z+h,r));self.rings(rings,m)
 def cyl(self,p,q,r,m,n=14):
    self.sweep([p,q],r,m,n)
 def sweep(self,points,radius,m,n=16):
    pts=list(map(Vector,points));rings=[]
    for i,p in enumerate(pts):
        d=(pts[min(i+1,len(pts)-1)]-pts[max(0,i-1)]).normalized()
        a=d.orthogonal().normalized()if i==0 else (a-d*d.dot(a)).normalized();b=d.cross(a)
        rings.append([p+radius*(a*cos(tau*j/n)+b*sin(tau*j/n))for j in range(n)])
    self.rings(rings,m)
def scatter():
 receipt=[]
 for layer in ('square','paths','caps'):
    for p in sorted((TMP/layer).glob('*.npz')):
        d=np.load(p);v=d['v'].reshape(-1,3);labels=d['a'];rise=float(d['rise'])
        # Build the joint reveals on the actual exposed edges only, never on internal diagonals.
        keys=np.round(v,5);vv,ix=np.unique(keys,axis=0,return_inverse=True);tris=ix.reshape(-1,3)
        n=np.cross(vv[tris[:,1]]-vv[tris[:,0]],vv[tris[:,2]]-vv[tris[:,0]])[:,2];ok=n>1.e-6
        tris=tris[ok];labels=labels[ok];top=len(tris)
        edges=tris[:,[[0,1],[1,2],[2,0]]].reshape(-1,2)
        edges2=np.sort(edges,axis=1);ix0=edges2[:,0]*np.int64(len(vv))+edges2[:,1];u,first,counts=np.unique(ix0,return_index=True,return_counts=True)
        own=first[counts==1];a,b=edges[own].T
        down=np.array(vv);down[:,2]-=rise+.0015
        lo,idx=np.unique(np.r_[a,b],return_inverse=True);A,B=np.split(len(vv)+idx,2)
        vs=np.r_[vv,down[lo]];ff=np.vstack((tris,np.c_[b,a,A],np.c_[b,A,B]))
        tag=labels[:,0];mi=np.r_[tag,np.full(len(a)*2,30 if np.all(tag==30)else 21)]
        unit=np.r_[labels[:,1],np.full(len(a)*2,-1)]
        caption={'square':'亲新广场 · 连续错缝','paths':'公共校道 · 分材实铺','caps':'步行端口 · 横收'}[layer]+' '+p.stem
        if layer=='caps' and p.stem=='0003':caption='岭南路 · 斜向绿边还原'
        if layer=='caps' and p.stem=='0004':caption='格兰堂 · 门前接续踏面'
        o=mesh(vs,ff,mi,'FLAGS/'+layer+'/'+p.stem,caption,FLAGS,unit)
        o['top_count']=top;o['r182_offset']=rise;o['carrier_id']=int(p.stem)if layer=='paths' else -1
        receipt.append(dict(key=cid(o),tops=top,returns=2*len(a),n=int(len(np.unique(labels[:,1])))))
        if len(receipt)%16==0:print('courses',len(receipt),flush=True)
 return receipt
def structure():
 import mathutils.geometry as geo
 for k,r in np.load(TMP/'seats.npz').items():
    ob=Batch();n=len(r)
    v=np.r_[r[:,:3],r[:,[0,1,3]]]
    ob.v.extend(v.tolist())
    signed=np.sum(v[:n,0]*np.roll(v[:n,1],-1)-v[:n,1]*np.roll(v[:n,0],-1))
    for j in range(n):
        l=(j+1)%n
        f=[j,l,l+n,j+n];ob.poly(f if signed>0 else f[::-1],23)
    for face in geo.tessellate_polygon([[Vector(v0)for v0 in v[n:]]]):
        tri=list(face)
        if signed<0:tri=tri[::-1]
        ob.poly(tri[::-1],21);ob.poly([i+n for i in tri],23)
    o=mesh(ob.v,ob.f,ob.mi,'CONTACT/000284/'+k,'生科入口 · 接地填隙显示体 '+k,AMEN)
    o['part_id']='SYSU-SC-DRAFT-PART-000284';o['usage']='unmeasured_terrain_contact_preview'
def seats():
 for detail in read(QC/'石脚补接.json'):
    g=Batch()
    for item in detail['components']:
        p=np.array(item['pts']);n=len(p)
        sg=np.sum(p[:,0]*np.roll(p[:,1],-1)-p[:,1]*np.roll(p[:,0],-1))
        lo=np.c_[p,np.full(len(p),item['bottom']) if np.isscalar(item['bottom'])else np.array(item['bottom'])]
        hi=np.c_[p,np.full(n,item['top'])]
        if sg<0:hi=hi[::-1];lo=lo[::-1]
        g.rings([lo,hi],23)
    num=detail['code'];code=str(detail['index'])
    ob=mesh(g.v,g.f,g.mi,'JOIN/'+num+'/'+code,'门前石脚收口 · '+num+'-'+code,AMEN)
    ob['part_id']='SYSU-SC-DRAFT-PART-'+num;ob['role']='unmeasured_terrain_contact_preview';ob['source_component']=detail['reference']
def beds():
 data=np.load(TMP/'northsoil.npz');v=data['tri'];v=v[np.abs(np.cross(v[:,1]-v[:,0],v[:,2]-v[:,0])[:,2])>.000007]
 vertices,j=np.unique(np.round(v.reshape(-1,3),5),axis=0,return_inverse=True)
 mesh(vertices,j.reshape(-1,3),np.full(len(v),30),'BEDS/NORTH','北门 · 六片起伏种植土',BEDS)
 for key in data.files:
    if not key.startswith('edge'):continue
    a=data[key][:-1];vals=Batch()
    delta=np.roll(a[:,:2],-1,0)-np.roll(a[:,:2],1,0);normal=delta[:,::-1]*[1.,-1.]
    normal/=np.maximum(.00001,np.linalg.norm(normal,axis=1)[:,None])
    def v(j,t,h):
        return [*list(a[j,:2]+normal[j]*t),a[j,2]+h]
    profile=[(-.076,-.044),(.076,-.044),(.076,.085),(.066,.10),(-.066,.10),(-.076,.085)]
    rings=[[v(j,t,h)for t,h in profile]for j in range(len(a))]
    vals.rings(rings,22,False,True)
    mesh(vals.v,vals.f,vals.mi,'BEDS/'+key,'北门 · 弧边树池 '+key,BEDS)
def fixtures():
 rows=read(QC/'校道设施落位.json')
 for e in rows:
    typ=e['kind'];a=np.array(e['axis']);b=a[::-1]*[-1.,1.];P=np.array(e['xy']);sl=np.array(e['plane'])
    obj=Batch();box=obj.box;cyl=obj.cyl
    if typ=='bench':
        for x in (-.683,.683):
            box(x,0,-.034,.235,.529,.409,23,.022)
            box(x,0,.367,.151,.548,.037,24,.005)
            obj.sweep([(x,.243,.347),(x,.249,.42),(x,.274,.53),(x,.314,.79)],.022,24,14)
        for j in range(6):
            y=-.2275+j*.091
            box(0,y,.401,1.87,.080,.054,27+j%2,.008)
            for x in (-.683,.683):cyl((x,y,.449),(x,y,.456),.007,29)
        for j in range(3):box(0,.245+.018*j,.535+j*.102,1.858,.054,.09,27+(j%2),.008)
        for x in (-.69,.69):
            obj.sweep([(x,-.176,.447),(x,-.176,.549),(x,-.165,.573),(x,-.148,.586),(x,-.118,.591),(x,.237,.591)],.016,24,16)
    if typ=='bin':
        box(0,0,-.029,.701,.44,.134,24,.015)
        for j in range(2):
            x=-.189+.378*j;box(x,0,.09,.356,.401,.656,24,.023)
            for h in range(6):box(x-.139+h*.055,-.206,.15,.045,.025,.543,28 if j==0 else 27,.004)
            box(x,-.214,.679,.306,.026,.057,33 if j==0 else 31,.005)
            box(x,0,.738,.327,.369,.020,26,.006)
        for x in [-.37,.37]:box(x,0,.69,.045,.316,.25,24,.005)
        box(0,0,.93,.842,.487,.054,24,.012)
    if typ=='rack':
        for x in np.linspace(-1.29,1.29,5):
            rad=.122
            pts=[[x,-.327,.012],[x,-.327,.63]]
            for j in range(1,10):
                t=j*pi/18;pts.append([x,-.205-rad*cos(t),.63+rad*sin(t)])
            for j in range(10):
                t=j*pi/18;pts.append([x,.205+rad*sin(t),.63+rad*cos(t)])
            pts.append([x,.327,.012])
            obj.sweep(pts,.026,24,18)
            for y in (-.327,.327):
                cyl((x,y,-.031),(x,y,.027),.071,29,24)
                for d in [-1,1]:cyl((x+.047*d,y,.023),(x+.047*d,y,.034),.0072,24,8)
    if typ=='grille':
        box(0,0,-.02,.60,.315,.0245,26,.004)
        for j in (-1,1):
            box(.286*j,0,.000,.030,.32,.011,25,.0025)
            box(0,.146*j,.0,.546,.028,.0111,25,.0019)
        for x in np.linspace(-.263,.263,16):box(x,0,.0045,.017,.276,.0064,25,.0015)
        box(0,0,.004,.531,.016,.0059,25,.001)
        for x in (-.287,.287):
            for y in (-.111,.111):cyl((x,y,.009),(x,y,.0125),.008,29,8)
    if typ=='cover':
        cyl((0,0,-.019),(0,0,.0064),.349,25,64);cyl((0,0,.005),(0,0,.007),.316,26,64)
        cyl((0,0,.0064),(0,0,.008),.309,25,64)
        for i in range(-4,5):
            for j in range(-4,5):
                x=i*.061;y=j*.061
                if .075<math.hypot(x,y)<.288:box(x,y,.007,.035,.011,.003,24,.0007)
        cyl((0,0,.007),(0,0,.0103),.06,24,32)
    v=np.array(obj.v,dtype=float);v[:,:2]=P+v[:,:2]@np.array([a,b]);v[:,2]+=sl[2]+(v[:,:2]-P)@sl[:2]
    o=mesh(v,obj.f,obj.mi,'STREET/'+str(e['id']).zfill(3),dict(bench='林边木石椅',bin='分类收集箱',rack='弯管停车架',grille='铸铁雨箅',cover='检修盖')[typ]+f" · {e['id']:03d}",AMEN)
    o['osm_id']=e['way'];o['r182_category']=typ;o['source']='contextual placement / street or plaza / inferred'
def child(n):
 c=bpy.data.collections.new(n);bpy.data.collections['R18_Road'].children.link(c);return c
if __name__=='__main__':
 s=op(OUT19/'装配/道路收口.blend')
 PALETTE=materials()
 FLAGS=child('R18.2 · 铺装和路口');AMEN=child('R18.2 · 室外设施和门前接地');BEDS=child('R18.2 · 北门树池')
 rows=scatter();structure();beds();fixtures();seats()
 write(QC/'场地库.json',dict(courses=rows,fixtures=len(AMEN.objects),beds=len(BEDS.objects),total=len(bpy.data.collections['R18_Road'].all_objects)))
 print('pack',len(FLAGS.objects),len(AMEN.objects),len(BEDS.objects),flush=True);save20(ROAD20)
