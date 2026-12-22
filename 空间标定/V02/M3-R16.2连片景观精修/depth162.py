"""Physical support around the existing zone. Reuse all pre-existing low masses as such.
The far silhouettes are deliberately independent, low-cost and removable."""
from project162 import *
import bpy,numpy as np,math,random
from math import sin,cos,tau,pi
from mathutils import Vector
from earth162 import create,assign,bsdf,mix,rv,noise,fade,plus,scalar,scale,tint,pos,times,inv,tidy
from weather162 import flag
from tree_geometry import Geometry,horizontal,shoots_on_points
from hedge_369 import group_tree
from hashlib import sha256
Z=Vector((0.,0.,1.))
ID="R162/DISTANCE/"
def haze(t,s,color,bright=False):
    # Approximate single scattering only on non-surveyed far scenery. Palm rows and the stone gate
    # in the study area keep their actual material, unaffected by distance toning.
    dist=create(t,"ShaderNodeCameraData").outputs["View Distance"]
    # 1.37 km⁻¹ after the first 61 metres is an art-direction value, not field data.
    depth=scalar(t,'MAXIMUM',0.,rv(t,dist,.00137,-.084))
    ray=inv(t,scalar(t,'POWER',math.e,rv(t,depth,-1.)))
    haze=flag(s,t,"水汽天光","1.0 if ph<.5 else (.256 if ph<1.5 else .034)")
    air=mix(t,flag(s,t,"暮光","1.0 if ph>=.5 else 0."),(.465,.579,.712,1),(.469,.461,.56,1))
    rem=scale(t,air,haze)
    b=bsdf(t,scale(t,color,inv(t,ray)),.785)
    assign(t,b.inputs["Emission Color"],rem);assign(t,b.inputs["Emission Strength"],ray)
    b.inputs['Specular IOR Level'].default_value=.057
    return b
def paint(s,name,a,b,grain,role=None):
    m=bpy.data.materials.new("R162 · 远景 / "+name);m.use_nodes=True;m.diffuse_color=(*a,1.)
    t=m.node_tree;t.nodes.clear()
    p=pos(t);grain1=noise(t,p,grain,2.6);q=rv(t,grain1,1.92,-.433)
    c=mix(t,q,(*a,1.),(*b,1.))
    if role=='mass':
        sep=create(t,'ShaderNodeSeparateXYZ');assign(t,sep.inputs[0],p)
        height=sep.outputs[2]
        normal=create(t,'ShaderNodeNewGeometry').outputs['Normal']
        zz=create(t,'ShaderNodeSeparateXYZ');assign(t,zz.inputs[0],normal)
        side=inv(t,fade(t,scalar(t,'ABSOLUTE',zz.outputs[2]),.25,.63))
        # Distant floor shadows are an analytic tone map, not surveyed window openings.
        dz=scalar(t,'FRACT',rv(t,height,1./3.445,.15))
        x=scalar(t,'FRACT',plus(t,rv(t,sep.outputs[0],.335),rv(t,sep.outputs[1],.28)))
        lines=times(t,side,times(t,fade(t,x,.18,.26),times(t,fade(t,dz,.25,.33),inv(t,fade(t,dz,.83,.91)))))
        c=mix(t,rv(t,lines,.51),c,(.05,.088,.107,1))
        c=mix(t,rv(t,inv(t,side),.45),c,(.048,.124,.107,1))
    o=haze(t,s,c);out=create(t,"ShaderNodeOutputMaterial");assign(t,out.inputs[0],o.outputs[0])
    tidy(t);return m
def mark(ob,k,source):
    ob['component_id']=ID+k;ob['entity_id']='SYSU-SC-ENV-BACKGROUND';ob['source_record_id']=source
    ob['role']='distant_context';ob['geometry_revision']='R162-ENV-CONTEXT-01'
    ob['evidence_state']='inferred';ob['r162_level']='context only, not for collision, no promotion or registration'
def attach(col,k,source,me):
    ob=bpy.data.objects.new("R162 · "+k,me);col.objects.link(ob);mark(ob,k,source)
    return ob
def trianglefield(label,tri,mat,smooth=False):
    tri=np.asarray(tri,dtype='f')
    winding=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])[:,2]
    mask=winding<0;tri[mask]=tri[mask][:,[0,2,1]]
    tri=tri[np.abs(winding)>1.e-7]
    v,i=np.unique(tri.reshape(-1,3),axis=0,return_inverse=True)
    m=bpy.data.meshes.new(label);m.vertices.add(len(v));m.vertices.foreach_set('co',v.astype('f').ravel())
    m.loops.add(i.size);m.loops.foreach_set("vertex_index",i.astype('i').ravel())
    m.polygons.add(len(tri));m.polygons.foreach_set("loop_start",np.arange(0,len(tri)*3,3,dtype='i'))
    if smooth:m.polygons.foreach_set('use_smooth',np.ones(len(tri),bool))
    m.update();m.materials.append(mat);return m
def cluster(variant,palette):
    # Relative metres, height ~10 and radius ~3.5. Distinct arching branch groups,
    # variable scalloped lobes and gaps. Only used for non-walkable distant context.
    rng=random.Random(116200+variant*23);g=Geometry()
    axis=horizontal(rng.random()*tau);shift=axis*rng.uniform(-1.,1.4)
    trunk=[-Z*.60,shift*.36+Z*2.7,shift*.47+Z*4.3,shift*.85+Z*6.,shift+Z*7.9]
    g.tube(trunk,[.315,.21,.152,.09,.055],8,rng,0)
    def lobe(top,width,aspect,rise,tone):
        skew=horizontal(rng.uniform(0,tau));angle=rng.uniform(0,tau);rows=[]
        for f,h in ((.26,-.68),(.87,-.34),(1.,.12),(.72,.69),(.16,.98)):
            row=[]
            for j in range(9):
                theta=angle+(j+rng.uniform(-.17,.17))*tau/9
                v=(skew*cos(theta)+skew.cross(Z)*sin(theta)*aspect)*width*f*rng.uniform(.71,1.21)
                pt=top+v+Z*(rise*(h+rng.uniform(-.17,.13)))+axis*(.12*width*h)
                row.append(g.vertex(pt))
            if rows:
                for j in range(9):g.face([rows[-1][j],row[j],row[j-1],rows[-1][j-1]],tone,smooth=True)
            else:g.face(row,tone)
            rows.append(row)
        g.face(row[::-1],tone)
    for j in range(10+variant%3):
        d=horizontal(j*2.399+rng.uniform(-.36,.56))
        z=3.9+.32*j;r=rng.uniform(1.2,2.92)*(1.-.18*j/12)
        start=trunk[2].lerp(trunk[4],j/13)
        end=shift+d*r+Z*(z+2.15+rng.uniform(-.96,.79))
        mid=start.lerp(end,.45)+d*.46
        g.tube([start,mid,end],[.103,.063,.02],5,rng,0)
        for b in range(rng.choice([2,3])):
            top=end+horizontal(b*tau/3+j)*rng.uniform(.16,.93)+Z*rng.uniform(-.24,.71)
            lobe(top,rng.uniform(.80,1.56),rng.uniform(.65,1.19),rng.uniform(.81,1.55),1+rng.choice([0,1,1,2]))
    return g.mesh("R162 · 次远景冠簇 %02d"%variant,palette)
def apply(s):
    f=DATA/'背景建筑与树群.json';d=read(f);q=np.load(DATA/"边界延续.npz")
    provenance=read(CHECK/'远景数据.json')
    assert provenance['protected_area']>230000
    col=bpy.data.collections.new('R16.2 · 周边参照 / 可单独关闭');s.collection.children.link(col)
    base=paint(s,'邻接林地',(.042,.084,.024),(.20,.259,.085),.12)
    attach(col,'邻接低细节地表','R09 display grade, outside existing coverage',trianglefield('R09 · 外环',q['south'],base,True))
    def level(name,src,k,z,m):
        tri=q[k];verts=np.dstack((tri,np.full(tri.shape[:2],z)))
        return attach(col,name,src,trianglefield(name,verts,m))
    # Reuse the original Pearl River material only in this far part of the channel, with optical depth
    # approximated by a dark river substrate rather than a second volume entering the surveyed channel.
    water=bpy.data.materials.new("R162 · 江心远水");water.use_nodes=True
    bs=next(n for n in water.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
    bs.inputs['Base Color'].default_value=(.029,.085,.084,1.);bs.inputs["IOR"].default_value=1.333;bs.inputs["Roughness"].default_value=.166
    level('前航道视线延续','OSM w9768213 - w29327738 / R15 level retained','river',1.28,water)
    level('对岸地形','OSM w29327738','land',3.14,base)
    mass=[paint(s,'近远体块'+str(i),a,b,.09,'mass') for i,(a,b) in enumerate([
      ((.236,.100,.071),(.44,.243,.149)),((.24,.23,.194),(.465,.420,.344)),
      ((.152,.180,.19),(.30,.29,.252)),((.21,.239,.242),(.444,.450,.453))])]
    def fabric(row,j):
        pts,faces=row['verts'],row['faces'];me=bpy.data.meshes.new('M2远景 · '+row['id'][-6:]);me.from_pydata(pts,[],faces);me.update()
        me.materials.append(mass[(j*17)%3])
        o=attach(col,'场外原体量/'+row['id'],row["id"],me)
        o["display_name"]=row["label"];o["original_role"]="Building_Massing"
    for j,row in enumerate(d['mass']):fabric(row,j)
    g=Geometry()
    for j,row in enumerate(d['bank']):
        v=row['xy'];h=row['h']+3.14
        # Retain each polygon, with upright sides; no invented foreground architecture.
        v=np.asarray(v)
        if float(np.sum(v[:,0]*np.roll(v[:,1],-1)-v[:,1]*np.roll(v[:,0],-1)))<0:v=v[::-1]
        low=[g.vertex((x,y,2.97)) for x,y in v];top=[g.vertex((x,y,h)) for x,y in v]
        g.face(top,2);g.face(low[::-1],2)
        for i in range(len(v)):g.face([low[i-1],low[i],top[i],top[i-1]],j%3+1)
    bank=attach(col,'二沙岛与北岸远景','© OpenStreetMap contributors, ODbL / 背景建筑与树群.json',g.mesh('北向低对比剪影',mass))
    bank['OSM_building_ways']=len(d['bank'])
    palette=[paint(s,'远干',(.032,.025,.019),(.092,.086,.078),3.)]
    for j,a in enumerate([(.027,.056,.017),(.027,.081,.023),(.057,.114,.025)]):
        palette.append(paint(s,'外围冠叶'+str(j),a,tuple(v*1.68 for v in a),1.4))
    lib=bpy.data.collections.new("R162 · 场外树群分叉示意")
    for j in range(10):lib.objects.link(bpy.data.objects.new("远簇%02d"%j,cluster(j,palette)))
    field=group_tree('场外树冠背景',lib)
    for k,source,tag in [('trees','M2 Meta/WRI context, inferred proxy only','外围旧树冠背景'),('groves','OSM bank line + display inference','北向岸边林带')]:
        rng=random.Random(712162);pts=[]
        for row in d[k]:
            x,y,z,h,r,v=row[:6]
            pts.append(((x,y,z),v,(r/3.6,r/3.6*rng.uniform(.75,1.36),h/10.),(0.,0.,rng.random()*tau)))
        ob=shoots_on_points('R162 · '+tag,pts,field);col.objects.link(ob);mark(ob,tag,source)
    s.view_layers[0].update()
    return dict(backdrop=digest(f),fields=digest(DATA/'边界延续.npz'),OSM=provenance['source_osm'],previous_mass_only=len(d['mass']),
        far_active=len(col.objects),far_trees=len(d['groves']),nearby_tree_proxy=len(d['trees']))
