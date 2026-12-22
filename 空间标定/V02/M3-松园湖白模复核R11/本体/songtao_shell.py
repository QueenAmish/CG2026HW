"""359 only. Display repair from the south court and construction department aerial photographs."""
from bisect import bisect_right
from collections import Counter
from math import pi, tau, sin, cos, sqrt, ceil
from pathlib import Path
import json
import bpy
import bmesh
import numpy as np
from mathutils import Vector

HERE=Path(__file__).resolve().parent
PART="SYSU-SC-DRAFT-PART-000278"
REV="R11-359-EAVES-D01"
INFO=json.loads((HERE/"退台与窗弧.json").read_text(encoding="utf8"))


class Rail:
    """Station and signed outboard distance on the clockwise saved facade."""
    def __init__(self,pts):
        self.xy=[Vector(tuple(p[:2])) for p in pts]
        self.s=[0.]
        self.n=[]
        for a,b in zip(self.xy,self.xy[1:]):
            self.s.append(self.s[-1]+(b-a).length)
            v=(b-a).normalized()
            self.n.append(Vector((-v.y,v.x)))
        self.span=self.s[-1]
        self.outer=[self.n[0]]
        for a,b in zip(self.n,self.n[1:]):
            h=(a+b).normalized()
            self.outer.append(h/max(.60,h.dot(b)))
        self.outer.append(self.n[-1])

    def at(self,s,d,z):
        i=max(0,min(len(self.xy)-2,bisect_right(self.s,s)-1))
        t=(s-self.s[i])/(self.s[i+1]-self.s[i])
        xy=self.xy[i].lerp(self.xy[i+1],t)+self.outer[i].lerp(self.outer[i+1],t)*d
        return Vector((xy.x,xy.y,z))

    def steps(self,a,b,length=.52):
        knots=[a]+[s for s in self.s if a+.001<s<b-.001]+[b]
        rows=[]
        for p,q in zip(knots,knots[1:]):
            count=max(1,ceil((q-p)/length))
            rows.extend([p+(q-p)*i/count for i in range(count)])
        return rows+[b]


class Pieces:
    def __init__(self):
        self.v=[]
        self.f=[]
        self.slots=[]
        self.smooth=[]

    def add(self,rings,mat,shade=False):
        n=len(rings[0])
        base=len(self.v)
        for r in rings:
            self.v.extend(r)
        self.f.append(tuple(range(base+n-1,base-1,-1)))
        self.slots.append(mat)
        self.smooth.append(False)
        for i in range(len(rings)-1):
            k=base+n*i
            for j in range(n):
                m=(j+1)%n
                self.f.append((k+j,k+m,k+m+n,k+j+n))
                self.slots.append(mat)
                self.smooth.append(shade and j<n-1)
        end=base+(len(rings)-1)*n
        self.f.append(tuple(range(end,end+n)))
        self.slots.append(mat)
        self.smooth.append(False)

    def strip(self,line,a,b,profile,mat,spacing=.55):
        self.add([[line.at(s,d,z) for d,z in profile] for s in line.steps(a,b,spacing)],mat)

    def rect(self,line,a,b,d0,d1,l,h,mat):
        self.strip(line,a,b,[(d0,l),(d1,l),(d1,h),(d0,h)],mat)

    def tube(self,p,q,r,slot,n=10):
        p,q=Vector(p),Vector(q)
        u=(q-p).normalized()
        side=u.orthogonal().normalized()
        axis=u.cross(side)
        self.add([[point+(side*cos(tau*k/n)+axis*sin(tau*k/n))*r for k in range(n)] for point in (p,q)],slot,True)

    def new(self,group,ref,key,label,palette,bevel=0.):
        m=bpy.data.meshes.new("359 · "+label)
        m.from_pydata(self.v,[],self.f)
        if m.validate(verbose=False):
            raise ValueError("退台构件数据异常 "+key)
        swatches=list(dict.fromkeys(self.slots))
        for name in swatches:m.materials.append(palette[name])
        m.polygons.foreach_set('material_index',[swatches.index(s) for s in self.slots])
        m.polygons.foreach_set('use_smooth',self.smooth)
        m.update()
        bm=bmesh.new()
        bm.from_mesh(m)
        bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
        if any(not e.is_manifold for e in bm.edges):
            raise ValueError("未闭合 "+key)
        bm.to_mesh(m)
        bm.free()
        m.update()
        o=bpy.data.objects.new(m.name,m)
        group.objects.link(o)
        mark(o,key,ref)
        if bevel>0:
            mod=o.modifiers.new("型材边缘收口","BEVEL")
            mod.width=bevel
            mod.segments=2
            mod.limit_method="ANGLE"
            mod.harden_normals=True
        return o


def mark(o,key,ref):
    o["component_id"]="R11.359."+key
    o["part_id"]=PART
    o["entity_id"]=ref["entity_id"]
    o["geometry_revision"]=REV
    o["source_geometry_revision"]=ref["geometry_revision"]
    o["reference_component"]=ref["component_id"]
    o["source_ids_json"]=json.dumps(["S","ROOF","N","VIDEO","G359-USER-SOUTH"])
    o["evidence_state"]="photo_estimated"
    o["dimension_status"]="inferred"
    o["role"]="detail" if "window" in key or "stone" in key else "roof"


def retire(obj,why):
    obj["R11_original_retained"]=True
    obj["R11_superseded_by"]=why
    obj.hide_render=True
    obj.hide_set(True)
    obj.hide_viewport=True


def revision(group,src,key):
    o=src.copy()
    o.data=src.data.copy()
    o.name="359 · "+key
    group.objects.link(o)
    mark(o,key,src)
    o["role"]=src.get("role","detail")
    retire(src,o["component_id"])
    return o


def map_uv(obj):
    mesh=obj.data
    if mesh.uv_layers.get("R10 Surface Metres"):
        return
    uv=mesh.uv_layers.new(name="R10 Surface Metres")
    p=np.empty(len(mesh.vertices)*3,np.float32)
    mesh.vertices.foreach_get("co",p)
    p=p.reshape(-1,3)
    v=np.empty(len(mesh.loops),np.int32)
    mesh.loops.foreach_get("vertex_index",v)
    n=np.empty(len(mesh.polygons)*3,np.float32)
    mesh.polygons.foreach_get("normal",n)
    repeat=np.empty(len(mesh.polygons),np.int32)
    mesh.polygons.foreach_get("loop_total",repeat)
    axis=np.repeat(np.argmax(abs(n.reshape(-1,3)),axis=1),repeat)
    q=p[v]
    coords=np.column_stack((np.where(axis==0,q[:,1],q[:,0]),np.where(axis==2,q[:,1],q[:,2])))
    uv.uv.foreach_set("vector",coords.astype('f').ravel())


def drip_edge(body,barrels,rail,a,b,z,reach,back,rise,pitch=.227):
    """Curved soffit, turned-down edge, green pans with ridged covers and shaped noses."""
    back_z=z+rise
    body.strip(rail,a,b,[(back,z-.246),(reach-.06,z-.246),(reach+.016,z-.19),
               (reach+.016,z-.113),(reach-.029,z-.075),(reach-.029,z-.028),(back,back_z-.06)],"ivory")
    body.rect(rail,a,b,reach-.115,reach+.035,z-.155,z-.116,"ivory")
    body.rect(rail,a,b,reach-.1,reach-.055,z-.264,z-.244,"drip")
    body.strip(rail,a,b,[(back,back_z-.102),(reach,z-.095),(reach,z),(back,back_z)],"tile")
    body.rect(rail,a,b,back-.042,back+.064,back_z-.09,back_z+.045,"rib")
    count=round((b-a)/pitch)
    for j in range(count):
        station=a+(j+.5)*(b-a)/count
        # True arched covers and overlapping end course. Nose is slightly proud of the gutter.
        ring=[]
        for t,rad,lip in [(-.012,.067,0.),(.76,.067,0.),(.782,.073,.001),(.794,.068,0.),(.972,.068,0.),(1.001,.081,.007),(1.03,.077,.002)]:
            d=back+(reach-back)*t
            h=back_z-rise*t-.009+lip
            arc=[rail.at(station+rad*cos(pi*n/10),d,h+rad*sin(pi*n/10)) for n in range(11)]
            arc+=[rail.at(station-rad,d,h-.016),rail.at(station+rad,d,h-.016)]
            ring.append(arc)
        barrels.add(ring,"rib",True)
    for station,inward in ((a,.088),(b,-.088)):
        body.strip(rail,min(station,station+inward),max(station,station+inward),
                   [(back,z-.243),(reach,z-.243),(reach,z+.032),(back,back_z+.05)],"ivory")
    return count


def south_fittings(fr,pier,sill,line):
    span=line.span/12.
    for i in range(13):
        x=i*span
        a=max(x-.338,.0)
        b=min(x+.338,line.span)
        for j in range(6):
            z=13.412+j*.67
            pier.rect(line,a,b,.004,.33,z,z+.664,"stone")
        pier.rect(line,a,b,.01,.347,13.4,13.56,"base")
        pier.rect(line,a,b,.014,.377,17.361,17.47,"stone")
        if 0<i<12:
            pier.rect(line,x-.304,x+.304,.26,.459,18.062,28.965,"brick")
            pier.rect(line,x-.164,x+.164,.439,.495,18.16,28.905,"red")
            pier.rect(line,x-.366,x+.366,.283,.532,26.412,26.683,"ivory")
            pier.rect(line,x-.361,x+.361,.28,.514,26.68,26.755,"stone")
        if i==12:continue
        left,right=i*span+.55,(i+1)*span-.55
        for z in (21.55,25.50):
            # The floor edge belongs behind the curtain wall, with a green spandrel strip.
            fr.rect(line,left,right,-.276,-.224,z-.287,z+.026,"spandrel")
            fr.rect(line,left,right,-.113,-.068,z-.067,z+.031,"frame")
        # The imported frame used long straight chords that vanished through the curved panes.
        for j in range(1,9):
            z=18.10+(28.62-18.10)*j/9
            radius=(right-left)*.5
            if z>26.31:radius*=sqrt(1-((z-26.31)/2.31)**2)
            fr.rect(line,x+span*.5-radius+.061,x+span*.5+radius-.061,-.131,-.050,z-.034,z+.034,"frame")
        for z in (18.325,18.927):
            fr.rect(line,left,right,.032,.101,z,z+.042,"frame")
        for k in range(14):
            u=left+.03+(right-left-.06)*k/13
            fr.rect(line,u-.014,u+.014,.05,.082,18.33,18.934,"frame")
        # Low counter-rail pattern, positioned below the documented arched upper lights.
        for k in range(1,4):
            u=left+(right-left)*k/4
            fr.rect(line,u-.036,u+.036,-.12,-.055,18.15,26.08,"frame")
        # Segmental arches in the limestone band over the ground-storey entrance.
        middle=x+span*.5
        half=span*.5-.36
        def arch(t,r):
            return middle+(half+r)*cos(t),16.69+(.70+r)*sin(t)
        for k in range(13):
            stations=[]
            for a0 in [pi*(k+.01)/13,pi*(k+.50)/13,pi*(k+.99)/13]:
                g,h=arch(a0,0.)
                g1,h1=arch(a0,.172)
                stations.append([line.at(g,-.01,h),line.at(g,.126,h),line.at(g1,.126,h1),line.at(g1,-.01,h1)])
            sill.add(stations,"stone")
        if i in (5,6):
            for sign in (-1,1):
                doorpost=middle+sign*1.43
                edge=middle+sign*(half-.12)
                for u in [doorpost,edge,(doorpost+edge)/2]:
                    fr.rect(line,u-.032,u+.032,-.195,-.084,13.476,16.09,"frame")
                l,r=sorted([doorpost,edge])
                fr.rect(line,l,r,-.178,-.157,13.58,16.023,"glass")
                for z in (13.545,14.64,16.016):
                    fr.rect(line,l,r,-.20,-.09,z,z+.052,"frame")
        else:
            for z in (15.036,16.04):
                fr.rect(line,x+.457,x+span-.457,-.128,-.065,z-.029,z+.029,"frame")


def north_arcade(group,found,palette):
    """Six real arch openings in a single curved fascia, borne by seven full-height piers."""
    # Retain the independent plane of the upper platform. (2020 university video 00:04.7.)
    axis=[]
    for j in range(45):
        x=386.55+30.90*j/44
        y=365.40-.0124*(x-402.)**2-.042*(x-402.)+3.02
        axis.append([x,y])
    line=Rail(axis)
    width=line.span/6
    piers,body,edge,deck,tile=Pieces(),Pieces(),Pieces(),Pieces(),Pieces()
    spring=15.99
    crown=17.368
    half=(width-.766)/2
    head=17.685
    top=17.667
    positions=[]
    for j in range(7):
        s=j*width
        positions.append(list(line.at(s,0.,13.45)))
        for a,b,w,d,style in [(13.438,13.535,.968,.934,"base"),(13.532,13.716,.864,.838,"stone"),
                (13.707,15.687,.704,.738,"stone"),(15.679,15.753,.80,.801,"stone"),
                (15.742,15.929,.912,.926,"stone"),(15.925,16.002,1.001,.954,"ivory"),
                (15.988,head,.770,.625,"stone")]:
            piers.rect(line,s-w/2,s+w/2,-d*.5,d*.5,a,b,style)
        for k in (-1,1):
            u=s+k*.251
            piers.rect(line,u-.052,u+.052,.36,.394,13.703,15.734,"stone")
        for z in (14.32,14.968,15.595):
            piers.rect(line,s-.221,s+.221,.369,.372,z,z+.007,"base")
        # Narrow forward pilaster in the spandrel, continuous from the capital to the soffit.
        edge.rect(line,s-.185,s+.185,.299,.397,spring-.022,head,"ivory")
    for j in range(6):
        center=width*(j+.5)
        strip=[]
        count=80
        for i in range(count+1):
            t=pi*(1-i/count)
            s=center+half*cos(t)
            z=spring+(crown-spring)*sin(t)
            strip.append([line.at(s,-.31,z),line.at(s,.31,z),line.at(s,.31,head),line.at(s,-.31,head)])
        body.add(strip,"stone")
        for d1,d2,w,style in [(.298,.380,.128,"ivory"),(.379,.409,.037,"stone"),(-.344,-.306,.081,"stone")]:
            rings=[]
            for i in range(count+1):
                t=pi*(1-i/count)
                x=center+half*cos(t)
                z=spring+(crown-spring)*sin(t)
                x1=center+(half+w)*cos(t)
                z1=spring+(crown-spring+w)*sin(t)
                rings.append([line.at(x,d1,z),line.at(x,d2,z),line.at(x1,d2,z1),line.at(x1,d1,z1)])
            edge.add(rings,style)
    # Fully supported soffit, eave at the street edge and flat service strip behind the tiles.
    deck.rect(line,-.685,line.span+.685,-3.32,1.062,top,17.910,"ivory")
    deck.rect(line,-.70,line.span+.70,-3.276,-.358,17.889,17.941,"deck")
    deck.rect(line,-.74,line.span+.74,.885,1.086,17.695,17.781,"stone")
    for a,b in ((-.695,-.543),(line.span+.543,line.span+.695)):
        deck.rect(line,a,b,-3.26,-.368,17.91,18.313,"stone")
    number=drip_edge(deck,tile,line,-.685,line.span+.685,17.983,1.128,-.465,.62,.215)
    for key in ("north-arcade-piers","north-arcade-capitals","north-arcade-arches",
                "north-arcade-eaves","north-arcade-roof-tiles"):
        retire(found[key],"R11.359.arcade")
    for shape,code,title,ref,edge_size in [
        (piers,"pier7","七根石墩与刻线柱帽","north-arcade-piers",.006),
        (body,"spandrel","六跨实心拱肩","north-arcade-arches",.002),
        (edge,"archivolt","拱套与柱上竖带","north-arcade-arches",.003),
        (deck,"soffit","北门连片檐底与背水面","north-arcade-eaves",.004),
        (tile,"pan","雨棚筒瓦及收鼻","north-arcade-roof-tiles",0.)]:
        o=shape.new(group,found[ref],"arcade."+code,title,palette,edge_size)
        o["reference_frame"]="SYSU 2020 opening 00:04.7 + construction bureau north frontal photo"
        o["role"]="column" if code=="pier7" else "arcade"
        map_uv(o)
    return {"arc_count":6,"post_count":7,"axis":axis,"stations":positions,"opening_width_m":2*half,
            "tile_rows":number,"spring":spring,"head":head,"soffit":top,"crown":crown,
            "old_crown":17.52,"old_soffit_min":17.63,"base":13.45,
            "access":"使用中柱两侧相邻开口，通过平台后汇入北门。"}


def cap_mesh(src,group):
    # The original cap was one raised solid across the roof plant court. Preserve the structural deck.
    o=revision(group,src,"roof.deck.retained")
    m=o.data
    b=bmesh.new()
    b.from_mesh(m)
    high=[v for v in b.verts if abs(v.co.z-33.07)<.002 or v.co.z>34.70]
    bmesh.ops.delete(b,geom=high,context="VERTS")
    b.to_mesh(m)
    b.free()
    m.update()
    return len(high)


def canopy_ends(w,rail,slab_height,top):
    for a,b in zip(rail.s,rail.s[1:]):
        w.rect(rail,a,b,-.226,.028,slab_height,top,"brick")
        w.rect(rail,a,b,-.25,.054,top-.117,top+.107,"stone")


def skylight_beads(group,found,palette):
    """Keep the original steel below. Extend the exterior glazing caps to the actual edge of each pane."""
    from mathutils.bvhtree import BVHTree
    src=found["atrium-skylight-glass"]
    m=src.data
    m.calc_loop_triangles()
    surface=BVHTree.FromPolygons([src.matrix_world@v.co for v in m.vertices],
                                 [t.vertices[:] for t in m.loop_triangles],all_triangles=True)
    cap=Pieces()
    ring=INFO["skylight"]
    n=0
    for direction,start,pitch,count in [(0,380.6,2.42,20),(1,322.45,1.86,12)]:
        for i in range(count):
            coord=start+i*pitch
            values=[]
            for a,b in zip(ring,ring[1:]+ring[:1]):
                if min(a[direction],b[direction])<=coord<max(a[direction],b[direction]):
                    t=(coord-a[direction])/(b[direction]-a[direction])
                    values.append(a[1-direction]+(b[1-direction]-a[1-direction])*t)
            if not values:continue
            lo,hi=min(values),max(values)
            num=ceil((hi-lo)/.25)
            rows=[]
            for k in range(num+1):
                x,y=(coord,lo+.014+(hi-lo-.028)*k/num) if direction==0 else (lo+.014+(hi-lo-.028)*k/num,coord)
                p=surface.ray_cast((x,y,40.),(0,0,-1),8.)[0]
                if p is None:raise RuntimeError("天窗压条失去玻璃面")
                z=p.z
                half=.053 if not direction else .038
                h=.054 if not direction else .029
                rows.append([Vector((x+u*(1-direction),y+u*direction,z+v)) for u,v in
                             [(-half,-.064),(half,-.064),(half,h-.007),(half-.008,h),(-half+.008,h),(-half,h-.007)]])
            cap.add(rows,"ivory")
            n+=1
    made=cap.new(group,src,"skylight.glazing-bars","采光顶连续压条及横向分缝",palette)
    map_uv(made)
    return n


def trim_slabs(group,found,rail):
    record={}
    waypoints=np.asarray(rail.xy)
    directions=np.array(rail.outer)
    facade=[Rail(INFO[key]) for key in ("front_w","north","front_e","side_e","side_w")]
    qline=np.array([tuple(a) for edge in facade for a in edge.xy])
    plane_normals=np.array([tuple(a) for edge in facade for a in edge.outer])
    for k in ("slab-L2","slab-L3","slab-L4","slab-L5"):
        o=revision(group,found[k],k+".window_reveal")
        inv=o.matrix_world.inverted()
        n=0
        for v in o.data.vertices:
            p=o.matrix_world@v.co
            q=np.asarray(p.xy)
            j=np.argmin(np.linalg.norm(waypoints-q,axis=1))
            if np.linalg.norm(q-waypoints[j])<.002 and k!="slab-L5":
                p.xy=Vector(q-directions[j]*.339)
                v.co=inv@p
                n+=1
            elif np.min(np.linalg.norm(qline-q,axis=1))<.002:
                hits=np.linalg.norm(qline-q,axis=1)<.002
                vec=plane_normals[hits].mean(axis=0)
                p.xy=Vector(q-vec*.325)
                v.co=inv@p
                n+=1
        if n < (60 if k=="slab-L5" else 88): raise ValueError(f"359 upper floor {k} did not follow the saved arc")
        o.data.update()
        record[k]=n
    return record


def apply(scene):
    group=bpy.data.collections.new("R11 · 359 松涛园弧檐、屋顶和拱廊")
    scene.collection.children.link(group)
    found={o.get("component_id"):o for o in scene.objects if o.type=="MESH" and o.get("part_id")==PART}
    def mat(k,i=0): return found[k].material_slots[i].material
    palette={"ivory":mat("atrium-skylight-grid"),"tile":mat("south-eaves"),"rib":mat("south-tiles"),
             "frame":mat("south-frames"),"drip":mat("fifth-south-frames",1),"glass":mat("south-glazing"),
             "brick":mat("south-walls",1),"stone":mat("south-walls"),"base":mat("south-steps"),
             "red":mat("south-details"),"spandrel":mat("south-frames"),"deck":mat("roof-main-plates")}
    rail=Rail(INFO["south"])
    shell,ribs,fr,pier,sill,closure,screen,curb=(Pieces() for _ in range(8))
    record={"revision":REV,"old_drip_projection_m":INFO["old_drip_edge_m"],"eaves":[]}
    record["arcade"]=north_arcade(group,found,palette)
    def install(label,line,a,b,z,reach,back,rise):
        n=drip_edge(shell,ribs,line,a,b,z,reach,back,rise)
        record["eaves"].append({"location":label,"s":[a,b],"z":z,"reach":reach,"back":back,"rise":rise,"rows":n})
    install("南弧首层",rail,-.30,rail.span+.30,17.672,2.12,-.047,.45)
    install("南弧主檐",rail,-.31,rail.span+.31,29.135,1.32,-.24,.48)
    south_fittings(fr,pier,sill,rail)
    # Raking light on the 2020 front view reveals the double returns of both pale jambs
    # and thin flutes in the frame of the perforated centre panel.
    front=Rail(INFO["north"])
    middle=front.span*.54
    for u in (middle-4.03,middle+4.03):
        for shift in (-.165,-.11,-.055,.0,.055,.11,.165):
            sill.rect(front,u+shift-.015,u+shift+.015,.559,.609,21.62,30.44,"stone")
    for i in range(52):
        u=middle-3.80+7.6*i/51
        sill.rect(front,u-.025,u+.025,.003,.114,30.41,31.13,"stone")
    for k in (5.54,front.span-5.54):
        for lane in (-.048,.047):
            pier.rect(front,k+lane-.032,k+lane+.032,.282,.369,18.33,32.831,"stone")
    # Full lower arches are backed by metal transoms in the short north wings.
    for kind,stations in (("front_w",[.4,8.05,16.85,25.58,34.68]),("front_e",[.68,8.98,17.90,25.9,34.86])):
        axis=Rail(INFO[kind])
        stations.append(axis.span-(.7 if kind=="front_w" else .54))
        for start,end in zip(stations,stations[1:]):
            for z in (17.56,):
                fr.rect(axis,start+.895,end-.895,-.204,-.081,z-.272,z+.027,"spandrel")
            for h in (22.,25.98):
                for i in range(3):
                    u=start+(end-start)*(i+.5)/3
                    pier.rect(axis,u-.765,u+.765,-.035,.184,h-.117,h-.014,"ivory")
                    pier.rect(axis,u-.735,u+.735,-.025,.145,h+2.94,h+3.02,"ivory")
    for segment in ("west","east"):
        line=Rail(INFO[segment])
        canopy_ends(closure,line,29.372,32.835)
        install("第五层"+segment+"折返",line,-.055,line.span+.043,32.823,1.05,-.348,.50)
    upper=Rail(INFO["terrace"])
    # White projecting drip and coping at the fifth-floor terrace, clear of both door openings.
    closure.rect(upper,-.05,upper.span+.05,-.23,.566,32.66,32.83,"stone")
    closure.rect(upper,-.05,upper.span+.05,.425,.593,32.817,33.116,"ivory")
    closure.rect(upper,-.07,upper.span+.07,-.28,.626,33.084,33.16,"ivory")
    # Low return walls at ends of the south parapet. Match the original cap, not an extension of L5.
    for start,end in ((0.,.0802),(.9098,1.)):
        closure.rect(rail,start*rail.span,end*rail.span,-.39,-.115,29.36,30.30,"stone")
        closure.rect(rail,start*rail.span,end*rail.span,-.44,-.04,30.293,30.4,"ivory")
    for code,part in (("side_w","西短翼"),("side_e","东短翼")):
        line=Rail(INFO[code])
        profiles=([(0,.195,29.16),(.195,.36,28.18),(.36,.61,27.65),(.61,.815,30.18),(.815,1,32.06)]
                  if code=="side_w" else [(0,.43,32.43),(.43,.84,29.15),(.84,1,27.90)])
        for j,(a,b,z) in enumerate(profiles):
            # The shallow side roofs cannot leave the slab edge hanging outside the building.
            top=max(29.45,z)
            if z<29.415:
                closure.rect(line,a*line.span,b*line.span,-.32,.008,z-.019,top,"brick")
            install(part+str(j),line,a*line.span-.033,b*line.span+.033,top,1.07,-.48,.54)
            if j>0:
                prev=max(29.45,profiles[j-1][-1])
                if abs(top-prev)>.1:
                    closure.rect(line,a*line.span-.092,a*line.span+.092,-.50,.011,
                                 min(top,prev)-.034,max(top,prev)+.49,"brick")
    # Rectilinear side wings and their lower shoulders. High roof planes terminate into a parapet.
    for code,low in (("front_w",True),("front_e",False)):
        line=Rail(INFO[code])
        k=8.05 if low else 34.86
        for j,(a,b,z) in enumerate(((0.,k,29.45 if low else 32.76),(k,line.span,32.76 if low else 29.45))):
            install(code+str(j),line,a-.091,b+.091,z,1.10,-.59,.72)
            if z<30: closure.rect(line,a,b,-.26,.014,29.29,29.49,"brick")
        # Shoulder below the roof at the vertical transition, on the inside of the facade.
        closure.rect(line,k-.05,k+.058,-.56,.018,29.43,33.035,"brick")
    # Folded white service screen faces the recessed roof deck in the 2020 overhead.
    northscreen=Rail([[378.25,336.38],[382.62,340.78],[399.1,346.46],[403.09,347.22],
                      [407.32,346.95],[425.62,342.085],[429.28,339.98]])
    for j,(a,b) in enumerate(zip(northscreen.s,northscreen.s[1:])):
        screen.rect(northscreen,a,b,-.16,.15,33.061,34.88,"stone")
        screen.rect(northscreen,a,b,-.215,.219,34.83,34.985,"ivory")
        n=max(1,round((b-a)/3.02))
        for i in range(n):
            s=a+(b-a)*i/n+.091
            e=a+(b-a)*(i+1)/n-.091
            screen.rect(northscreen,s,e,.149,.178,33.67,34.062,"red")
            for dz in (.0,.094,.188,.282):
                screen.rect(northscreen,s,e,.177,.207,33.681+dz,33.702+dz,"brick")
    for label,axes,z in [
        ("西北折檐",[[352.9,342.09],[355.64,337.20],[366.35,343.66],[373.86,348.39],[370.95,353.31]],33.14),
        ("东北折檐",[[430.87,357.88],[429.14,352.01],[440.61,348.83],[449.69,346.33],[451.07,352.20]],33.14),
        ("门心搭接",[[381.95,359.93],[384.98,355.35],[393.78,360.18],[402.24,361.32],[410.87,359.98],[418.08,355.98],[420.05,360.89]],33.55)]:
        line=Rail(axes)
        screen.rect(line,0.,line.span,-.403,.07,33.068,z+.49,"brick")
        install(label,line,0,line.span,z,.857,-.46,.495)
    # Close short gaps at the steps of the front parapet, where the upper roof breaks
    # back towards the plant screens. Do not close the service aisles.
    for start,end in [((370.95,353.31),(381.95,359.93)),((420.05,360.89),(430.87,357.88)),
                      ((352.90,342.09),(353.1,342.40)),((451.07,352.20),(452.,351.98))]:
        a=Rail([start,end])
        screen.rect(a,0,a.span,-.26,-.03,33.032,33.49,"brick")
        screen.rect(a,0,a.span,-.305,.022,33.47,33.567,"ivory")
    # Recover the edge of the glass surface at the exact measured elevation of each boundary vertex.
    ring=INFO["skylight"]
    poly=Rail(ring+[ring[0]])
    for i in range(len(ring)):
        sections=[]
        for j in (i,i+1):
            u=poly.s[j]
            h=ring[j%len(ring)][2]
            sections.append([poly.at(u,d,z) for d,z in [(-.106,33.616),(.115,33.616),(.115,h+.048),(-.106,h+.048)]])
        curb.add(sections,"ivory")
        strip=[]
        for j in (i,i+1):
            h=ring[j%len(ring)][2]
            strip.append([poly.at(poly.s[j],d,h+z) for d,z in [(-.126,-.024),(.126,-.024),(.126,.063),(-.126,.063)]])
        curb.add(strip,"frame")
    record["skylight_contacts"]=len(ring)
    record["continuous_glazing_bars"]=skylight_beads(group,found,palette)
    record["upper_slabs"]=trim_slabs(group,found,rail)
    record["disused_upstand_vertices"]=cap_mesh(found["roof-main-plates"],group)
    record["old_components"]=[]
    for key in ("south-eaves","south-tiles","east-eaves","east-tiles","west-eaves","west-tiles",
                "north-west-eaves","north-east-eaves","north-west-tiles","north-east-tiles",
                "roof-upstand-eaves","roof-upstand-tile-lines"):
        retire(found[key],"R11.359.reformed.eaves")
        record["old_components"].append(key)
    for obj,key,label,src,bevel in (
        (shell,"reformed.eaves","弧檐挑板、滴水与瓦面","south-eaves",.005),
        (ribs,"tile.cover","筒瓦、搭接瓦鼻及封头","south-tiles",0),
        (fr,"window.frames","南面窗裙、拱门侧亮及低栏","south-frames",.003),
        (pier,"stone.pilaster","石墩分缝、砖墩与白箍","south-details",.007),
        (sill,"stone.arch","入口弧拱分块","south-walls",.003),
        (closure,"tier.gables","退台两端砖山墙与收边","fifth-south-walls",.005),
        (screen,"screen.return","北侧折形设备屏与浅色压顶","roof-main-plates",.004),
        (curb,"skylight.flash","天窗变高侧封及泛水","atrium-skylight-curb",.002)):
        o=obj.new(group,found[src],key,label,palette,bevel)
        map_uv(o)
    bpy.context.view_layer.update()
    record["roles"]={o["component_id"]:len(o.data.vertices) for o in group.objects}
    record["rib_rows"]=sum(r["rows"] for r in record["eaves"])
    return record
