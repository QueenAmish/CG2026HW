from pathlib import Path
import sys,numpy as np,bpy,math,random
sys.path.insert(0,str(Path(__file__).resolve().parent))
from skin193 import *
from shoot191 import Geometry,leaflet,leafmat
def add(s,pal):
    # Replace the plain green placeholder only on identified site soils. Retain distinct road, step and field materials.
    fills={22:[2,6,11,13,14],24:[1,4,10],26:[5,7,8,17],29:[2,3,5,8,13],31:[2]}
    surfaces=read(cache/'surface.json');used=[];variants={}
    for n,slots in fills.items():
        row=surfaces[n];o=s.objects[row['name']];m=o.data
        assert row['type']=='soil'
        for index in slots:
            if index>=len(m.materials):continue
            orig=m.materials[index]
            if not orig:continue
            if any(x in orig.name.lower()for x in ['铺装','paved','paving','walk','road','edge','ivory','tile','场地石']):continue
            master=m.materials[0]
            if master not in variants:
                q=master.copy();q.name='R193 · 阴生草毡与土层 · '+str(n)
                wear(q,.28,(.99,1.075,1.0),.46)
                variants[master]=q
            m.materials[index]=variants[master]
            used.append([row['name'],index,orig.name,m.materials[index].name])
        m.update()
    log('草缘底层.json',used)
    h=Surface(s)
    col=group(s,'中轴 · 近地散叶')
    rng=random.Random(193422);U=rng.uniform
    palette=[leafmat('落叶 '+str(i),c)for i,c in enumerate([(.155,.087,.025),(.237,.15,.047),(.291,.20,.066),(.095,.123,.02),(.096,.058,.021)])]
    counts={};log0=[]
    controls=rec('新增原位植被.json')
    for z,n,xx in zones:
        num=0;g=Geometry()
        tr=[r[1]for r in controls['anchors']if r[0]==z and r[-1]=='tree']
        tr+=[r[1]for r in controls['individuals']if r[0]==z]
        tr+=[r[1]for r in controls['palms']if r[0]==z]
        if z in ('13','14'):
            tr+=[r['base']for r in read(QA/'R192/树干与次枝对应.json').values()if (r['base'][1]>32 if z=='14'else -90<r['base'][1]<32)]
        for x,y,ht in tr:
            for k in range(rng.randint(2,6)):
                direction=U(0.,2*math.pi);r=U(.45,2.4)
                for node in range(rng.randint(4,14)):
                    X=x+r*math.cos(direction)+rng.gauss(0,.42);Y=y+r*math.sin(direction)+rng.gauss(0,.35)
                    a,kind,m,idx,j=h.hit(X,Y,ht+1.85,ht-1.5)
                    if kind!='soil' or not '接地与绿地' in m:continue
                    ln=U(.044,.119);az=U(0,math.tau)
                    b,kd,*_=h.hit(X+ln*math.cos(az),Y+ln*math.sin(az),a+.147,a-.062)
                    if kd!='soil'or abs(a-b)>.035:continue
                    leaflet(g,Vector((X,Y,a+.004)),az,(b-a)/ln+.13,rng,ln,ln*U(.24,.48),rng.randrange(5));num+=1
        if num:
            m=g.mesh('树下枯落 '+z,palette);o=bpy.data.objects.new(m.name,m);col.objects.link(o);o['component_id']='R193/LITTER/'+z;o['entity_id']='SYSU-GARDEN';o['part_id']='R193-GARDEN-'+z;o['geometry_revision']='R19.3';o['evidence']='inferred'
        counts[z]=num
    log('根际枯落.json',counts)
    if s.world and s.world.node_tree:
        # Use the existing sky input, with a small diffuse lift. Sun, diurnal controls, and camera sky remain intact.
        tree=s.world.node_tree
        for node in list(tree.nodes):
            if node.type!='BACKGROUND':continue
            pin=node.inputs['Strength']
            if not pin.is_linked:
                a=tree.nodes.new('ShaderNodeLightPath');a.location=(node.location.x-650,node.location.y-350)
                b=tree.nodes.new('ShaderNodeMath');b.operation='MULTIPLY_ADD';b.inputs[1].default_value=.48;b.inputs[2].default_value=pin.default_value
                b.location=(node.location.x-300,node.location.y-300)
                tree.links.new(a.outputs['Is Diffuse Ray'],b.inputs[0]);tree.links.new(b.outputs[0],pin)
    s.view_layers[0].update()
    note('soil layers',len(used),'fallen',sum(counts.values()))
