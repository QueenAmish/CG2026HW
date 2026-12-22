"""Near-field equipment and the library's circulating collection. Keep the lobby axis free."""
from project162 import *
import bpy,math,random,numpy as np
from mathutils import Vector,Matrix
import props162,prop_mesh162,prop_assets162
from prop_mesh162 import Mesh
from prop_assets162 import closed_book
import porch162,lamps162
from site_support import world_vertices,triangles
from mathutils.bvhtree import BVHTree
from math import sin,cos,tau,pi
UP=Matrix.Rotation(pi/2,3,'X')
PREFIX="R162/READING/"
def shelf():
    g=Mesh()
    for x in (-.865,.865):
        for y in (-.225,.225):
            g.lathe([(0.,.039),(.012,.039),(.019,.032),(.024,.032)],'rubber',(x,y,0.))
            g.box((x,y,.078),(.054,.054,.118),"black",.008)
        g.box((x,0,.097),(.067,.565,.059),"green",.014)
        g.box((x,.084,.77),(.052,.086,1.369),"green",.007)
    g.box((0.,.119,.79),(1.714,.038,1.339),"oak",.008)
    g.box((0.,.057,1.451),(1.73,.089,.242),"book_green",.011)
    g.box((0.,.057,1.575),(1.83,.121,.019),"oak",.003)
    g.text('阅 读 推 荐',(-.385,.0077,1.45),.115,.68,'label',UP)
    g.text('NEW  ARRIVALS',(.452,.0077,1.448),.048,.509,'label',UP)
    colors=['blue','ochre','linen','book_green','red','blue','wood_c','ink']
    titles=["TRADE","HISTORY","STUDIES","MARKETS","FINANCE","ACCOUNTING","MACRO","ESSAYS","MANAGEMENT","GROWTH","JOURNAL","DECISIONS","ECONOMICS","DATA","RESEARCH"]
    rng=random.Random(392654)
    for n,z in enumerate([.178,.556,.932]):
        g.box((0.,-.112,z),(1.851,.443,.046),"oak",.006,.22)
        g.box((0.,-.314,z+.042),(1.815,.031,.068),"wood_c",.005,.53)
        g.box((0.,-.288,z+.067),(1.806,.011,.013),"zinc",.002,.12)
        for j in range(5):
            x=(j-2)*.345+rng.uniform(-.017,.017);w=rng.uniform(.179,.23);h=rng.uniform(.237,.302);thick=rng.uniform(.019,.044)
            item=Mesh();closed_book(item,(w,h,thick),colors[(n*5+j)%8],titles[n*5+j])
            for k in range(3):item.box((.012,-.045-k*.013,thick+.00012),(w*.63-k*.007,.0031,.00065),"label",.00017)
            # Reclining display cradles support the full back and leave a little air at the board.
            angle=math.radians(67.+rng.uniform(-3,3))
            y=-.212
            base=z+.023+h/2*sin(angle)+.0003
            g.join(item,(x,y,base),Matrix.Rotation(angle,3,'X'))
            g.box((x,y+.008,base-.0041),(w-.017,.182,.015),"wood_b",.002,.02,Matrix.Rotation(angle,3,'X'))
            g.box((x,y-.057,z+.033),(w+.004,.083,.023),"oak",.003)
            g.tube([(x,y+.02,base-.01),(x,.056,z+.165)],.005,"black",10)
            g.tube([(x,.056,z+.165),(x,.056,z+.023)],.005,"black",10)
    return g
def counter():
    # Place a dark PC housing over the dedicated back of the screen, leaving the stand exposed.
    # Do not recolour the desk: its timber material is shared with the old, blond monitor frame.
    g=Mesh()
    g.box((.0045,0,0),(.010,.520,.333),'black',.004)
    g.box((.0134,0,.008),(.009,.408,.224),'rubber',.0042)
    for x in (-1.,1.):
        for j in range(22):
            g.box((.01836,x*(.088+j*.0049),.079),(.0016,.0021,.044),'black',.00052)
        for z in (-.073,.074):
            g.lathe([(.0,.003),(.001,.003)],'screw',(.018,x*.072,z),16,.16,Matrix.Rotation(pi/2,3,'Y'))
        g.box((.01,x*.22,.009),(.0031,.008,.229),'green',.0012)
    g.box((.016,0.,-.05),(.018,.115,.126),'black',.005)
    g.box((.025,.0,-.065),(.019,.079,.051),'black',.006,.19)
    g.box((.018,.127,-.049),(.0016,.077,.030),'label',.00048)
    for j in range(18):g.box((.01894,.100+j*.002,-.046),(.00038,.00124 if j%3 else .00064,.014),'ink',.00008)
    for i in (-1,1):
        g.tube([(.019,i*.059,-.085),(.04,i*.055,-.111),(.047,i*.042,-.145),(.052,i*.036,-.194),
                (.062,i*.031,-.273),(.081,i*.023,-.317),(.105,i*.026,-.321)],.0022,'rubber',10)
    return g
def reading_chairs():
    g=Mesh()
    for i in range(3):
        x=(i-1)*.60
        for u in (-.23,.23):
            for v in (-.17,.17):
                g.lathe([(0.,.020),(.012,.019),(.019,.016)],'rubber',(x+u,v,0.),24)
                g.tube([(x+u,v,.016),(x+.97*u,v,.408)],.0165,"black",14)
        g.box((x,.013,.397),(.558,.52,.048),'oak',.013)
        g.box((x,-.014,.452),(.526,.465,.081),'linen' if i==1 else 'book_green',.033,.35,corners=6)
        for u in (-.21,.21):g.tube([(x+u,.218,.387),(x+u,.246,.613),(x+u,.296,.843)],.016,"black",16)
        g.box((x,.222,.709),(.544,.049,.35),'oak',.021,.32,Matrix.Rotation(-.131,3,'X'))
        g.box((x,.190,.708),(.521,.049,.297),'linen' if i==1 else 'book_green',.020,.26,Matrix.Rotation(-.131,3,'X'))
        for u in (-.26,.26):
            g.tube([(x+u,-.113,.397),(x+u,-.113,.629),(x+u,.20,.631)],.0121,'black',16)
            g.box((x+u,.043,.648),(.041,.355,.029),'wood_b',.01,.61)
    return g
def detail(s):
    c=bpy.data.collections.new('R16.2 · 中庭流通与值班设备');s.collection.children.link(c)
    by={key(o):o for o in s.objects}
    floor=by['L1/structural_slab/white']
    bvh=BVHTree.FromPolygons(world_vertices(floor).tolist(),triangles(floor).tolist(),all_triangles=True)
    def support(x,y):
        p,_,_,_=bvh.ray_cast((x,y,12.25),(0.,0.,-1.),.3);assert p is not None
        return float(p.z)
    o=counter().object("伍沾德堂 · 显示器后壳与走线");c.objects.link(o)
    o.location=porch162.loc(-8.774,-3.35,9.544)
    o.rotation_euler.z=math.atan2(porch162.U.y,porch162.U.x);o['room_id']='L1-FOYER';o['level_id']='L1';o['role']='reception_detail'
    porch162.identify(o,"屏背饰面","reception L1 existing monitor bounds, inferred housing","lobby-fixtures")
    sites=[]
    for id,label,x,y,rot,build in [('RA01','中庭外缘新书推荐',64.32,378.51,.684,shelf),('RA02','中庭南侧等候座',62.09,365.69,1.975,reading_chairs)]:
        m=build().object('伍舜德馆 · '+label)
        m.location=(x,y,support(x,y));m.rotation_euler.z=rot;c.objects.link(m)
        m['component_id']=PREFIX+id;m['source_record_id']='L1/structural_slab/white / circulation paths and UI proposed display'
        m['entity_id']="SYSU-SC-DRAFT-BLDG-000010";m["associated_part_id"]="SYSU-SC-DRAFT-PART-000010"
        m['role']='library_display';m['geometry_revision']='R162-576-FURNISH';m['evidence_state']='inferred'
        m['room_id']='L1-ATRIUM';m['level_id']='L1';sites.append(m)
    s.view_layers[0].update()
    return review(s)
def review(s):
    q={key(o):o for o in s.objects}
    floor=q['L1/structural_slab/white'];f=BVHTree.FromPolygons(world_vertices(floor).tolist(),triangles(floor).tolist(),all_triangles=True)
    controls=read(ROOT/'生活细节/通行控制.json');ret={}
    reserve=next(a for a in controls['open_areas'] if '图书馆' in a['id'])
    for id in ('RA01','RA02'):
        o=q[PREFIX+id];verts=world_vertices(o)
        toe=verts[verts[:,2]<verts[:,2].min()+.00009]
        gaps=[]
        for p in toe:
            v=f.ray_cast((*p[:2],12.2),(0.,0.,-1.),.25)[0]
            assert v is not None
            gaps.append(p[2]-v.z)
        hull=props162.convex_outline([tuple(o.matrix_world@Vector(v))[:2] for v in o.bound_box])
        path=props162.clearance(o,{'route_groups':['LIB-HALL']},controls['routes'])
        path_extra=min(a["distance_m"]-a['reserved_m'] for a in path)
        other=props162.convex_outline(reserve['outline'])
        dist=min(props162.distance_to_hull((a,b),other) for a,b in zip(hull,np.roll(hull,-1,axis=0)))
        assert min(path_extra,dist)>.14 and max(map(abs,gaps))<.002,(id,path_extra,dist,max(gaps))
        ret[id]={"pose":list(o.location),"route_margin_m":path_extra,"lobby_gap_m":dist,
                  "bearing_samples":len(gaps),"max_gap_m":max(map(abs,gaps))}
    return ret
def fill(s):
    # Balance the existing fixtures at their actual source positions, without adding
    # floating lights at a camera. The atrium source represents diffuse roof transmission.
    changes={}
    for o in s.objects:
        if o.type!='LIGHT' or o.data.type!='AREA' or not o.data.animation_data:continue
        if 'H37/sky' in o.name:factor=4.40
        elif 'H37/' in o.name:factor=2.06
        elif 'I37/' in o.name:factor=1.49
        elif 'A101前场' in o.name:factor=1.75
        elif '/ M101.' in o.name:factor=1.12
        elif o.name.startswith('359 ') and ('层' in o.name or '中庭' in o.name):factor=1.27
        else:continue
        for anim in o.data.animation_data.drivers:
            if anim.data_path!='energy':continue
            old=anim.driver.expression;anim.driver.expression='('+old+')*%.4f'%factor
            o['r162_prior_watts_expression']=old;changes[o.name]=factor
    s.view_layers[0].update()
    return changes
