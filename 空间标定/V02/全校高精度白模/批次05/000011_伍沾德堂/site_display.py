"""A continuous 586 display grade and stepped entrance surfaces."""
import gzip
import json
import math
from collections import Counter

import numpy as np
from shapely import Point, Polygon, STRtree, constrained_delaunay_triangles
from shapely.geometry import LineString, box
from shapely.geometry.polygon import orient
from shapely.ops import unary_union

from design import A,B,BASE,FOOT,EVID_SITE,INPUT,THRESH_E,THRESH_W,ROOT,local
from kit import Plane, polygons, prism


def ease(t):
    t = max(0., min(1., t))
    return t*t*(3.-2.*t)


def volume(area, delta):
    pos=[d for d in delta if d>0.]
    if len(pos) in (0,3):
        return max(0.,area*sum(delta)/3)
    if len(pos)==1:
        a=pos[0]
        return area*a/3*math.prod(a/(a-d) for d in delta if d<=0)
    return area*sum(delta)/3+volume(area,[-d for d in delta])


class Terrain:
    def __init__(self):
        with gzip.open(ROOT/"terrain_input.json.gz","rt",encoding="utf-8") as f:
            data=json.load(f)
        arr=np.asarray(data["vertices"])
        points=np.c_[local(arr[:,:2]),arr[:,2]]
        self.faces=[]
        self.planes=[]
        for indexes in data["faces"]:
            tri=points[indexes]
            pg=Polygon(tri[:,:2])
            if pg.area<1e-10:
                continue
            slope=np.linalg.solve(tri[1:,:2]-tri[0,:2],tri[1:,2]-tri[0,2])
            self.faces.append(pg)
            self.planes.append((tri[0,2]-tri[0,:2]@slope,*slope))
        self.index=STRtree(self.faces)
        self.lines={}
        for r in INPUT["nearby_roads"]:
            self.lines[r["osm_id"]]=LineString(local(r["geometry_local"]["coordinates"]))
        section=LineString([(0,-43),(0,35)])
        inter=self.lines["way/300949482"].intersection(section)
        if inter.geom_type=="MultiPoint":
            inter=min(inter.geoms,key=lambda p:abs(p.y))
        self.road_E=inter.y
        self.road_W=self.lines["way/301016500"].intersection(section).y

    def raw(self,u,v):
        p=Point(u,v)
        for i in self.index.query(p.buffer(1e-7)):
            if self.faces[i].distance(p)<1e-7:
                z,dx,dy=self.planes[i]
                return float(z+dx*u+dy*v)
        raise ValueError(f"Untied display terrain at {u:.4f}, {v:.4f}")

    def delta(self,u,v,raw):
        dx=max(0.,abs(u)-A)
        dy=max(0.,abs(v)-B)
        desired=max(BASE-.76,min(BASE+.138,raw))
        dz=max(-1.16,min(1.12,desired-raw))
        wall=(1-ease(math.hypot(dx,dy)/(3.95 if dz<0 else 5.35)))*dz
        if v<=-B+.022:
            _,toe,z=THRESH_E
            taper=1-ease((toe-v)/(toe-self.road_E-2.0))
            window=1-ease((abs(u)-4.43)/3.5)
            adapt=taper*(z-self.raw(0.,toe))
            return (1-window)*wall+window*adapt
        if v>=B-.022:
            _,toe=THRESH_W
            taper=1-ease((v-toe)/(self.road_W-1.18-toe))
            window=1-ease((abs(u)-1.49)/2.36)
            adapt=taper*(7.86-self.raw(-1.70,toe))
            return (1-window)*wall+window*adapt
        return wall

    def height(self,u,v):
        z=self.raw(u,v)
        return z+self.delta(u,v,z)

    def tesselate(self,zones):
        vertices,faces,raw_z,materials=[],[],[],[]
        lut={}
        for mat,zone in zones:
            for i in self.index.query(zone,predicate="intersects"):
                region=self.faces[i].intersection(zone)
                for p in cells(region,.72):
                    for tri in constrained_delaunay_triangles(p).geoms:
                        if tri.area<1e-9:
                            continue
                        face=[]
                        for u,v in list(orient(tri,sign=1.).exterior.coords)[:-1]:
                            key=(round(u,8),round(v,8))
                            if key not in lut:
                                lut[key]=len(vertices)
                                b,x,y=self.planes[i]
                                h=b+x*key[0]+y*key[1]
                                z=h+self.delta(*key,h)
                                vertices.append((*key,float(z)))
                                raw_z.append(float(h))
                            face.append(lut[key])
                        faces.append(face)
                        materials.append(mat)
        faces,materials=stitch(vertices,faces,materials,raw_z)
        totals=[0.,0.,0.]
        for i,j,k in faces:
            a,b,c=(vertices[idx] for idx in (i,j,k))
            area=.5*abs((b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0]))
            dz=[vertices[id][2]-raw_z[id] for id in (i,j,k)]
            totals[0]+=area
            totals[1]+=volume(area,dz)
            totals[2]+=volume(area,[-d for d in dz])
        grade={"edited_surface_m2":totals[0],"fill_display_m3":totals[1],"cut_display_m3":totals[2],
               "max_fill_m":max(a[2]-b for a,b in zip(vertices,raw_z)),
               "max_cut_m":max(b-a[2] for a,b in zip(vertices,raw_z)),
               "source_TIN_roles":"Reference preserved, signed surface departure in independent site mesh."}
        return (vertices,faces),materials,grade


def cells(region,spacing):
    if region.is_empty:
        return
    a,b,c,d=region.bounds
    for i in range(math.floor(a/spacing),math.ceil(c/spacing)):
        for j in range(math.floor(b/spacing),math.ceil(d/spacing)):
            yield from polygons(region.intersection(box(i*spacing,j*spacing,(i+1)*spacing,(j+1)*spacing)))


def stitch(vertices,faces,materials,raw):
    edge_use=Counter(tuple(sorted((a,b))) for f in faces for a,b in zip(f,f[1:]+f[:1]))
    open_edges=[edge for edge,n in edge_use.items() if n==1]
    border=sorted({n for edge in open_edges for n in edge})
    hints=STRtree([Point(vertices[k][:2]) for k in border])
    joins={}
    margin=2.e-7
    for a,b in open_edges:
        x,y=vertices[a][:2]
        p,q=vertices[b][:2]
        dx,dy=p-x,q-y
        dist=math.hypot(dx,dy)
        if dist<4*margin:
            continue
        search=box(min(x,p)-margin,min(y,q)-margin,max(x,p)+margin,max(y,q)+margin)
        candidates=[]
        for n in hints.query(search):
            k=border[n]
            u,v=vertices[k][:2]
            run=((u-x)*dx+(v-y)*dy)/dist
            offset=abs((u-x)*dy-(v-y)*dx)/dist
            if margin<run<dist-margin and offset<margin:
                candidates.append((run,k))
        if candidates:
            ints=[k for _,k in sorted(candidates)]
            joins[(a,b)],joins[(b,a)]=ints,ints[::-1]
    amended,finish=[],[]
    for f,mat in zip(faces,materials):
        full=[]
        for a,b in zip(f,f[1:]+f[:1]):
            full.extend((a,*joins.get((a,b),())))
        if len(full)==3:
            amended.append(f)
            finish.append(mat)
        else:
            k=len(vertices)
            vertices.append(tuple(sum(vertices[j][n] for j in f)/3 for n in range(3)))
            raw.append(sum(raw[j] for j in f)/3)
            amended.extend((a,b,k) for a,b in zip(full,full[1:]+full[:1]))
            finish.extend([mat]*len(full))
    return amended,finish


def close_scene_edge(g,vertices,faces,extent):
    """Keep only the vertical crop boundary and a lower cap outside real site surfaces."""
    ends={}
    for face in faces:
        for a,b in zip(face,face[1:]+face[:1]):
            key=tuple(sorted((a,b)))
            if key in ends:
                del ends[key]
            else:
                ends[key]=(a,b)
    boundary=extent.boundary
    base_z=min(5.045,min(p[2] for p in vertices)-.057)
    top=[]
    sides=[]
    key={}
    def vid(n,flat):
        tag=(n,flat)
        if tag not in key:
            x,y,z=vertices[n]
            key[tag]=len(top)
            top.append((x,y,base_z if flat else z))
        return key[tag]
    for a,b in ends.values():
        m=Point((vertices[a][0]+vertices[b][0])/2,(vertices[a][1]+vertices[b][1])/2)
        if boundary.distance(m)>5.e-6:
            continue
        sides.append((vid(b,False),vid(a,False),vid(a,True),vid(b,True)))
    guard=g.component("site-crop-closure","场地试显裁片边脚和封底","site","","Site","inferred",EVID_SITE)
    guard("grade_edge",(top,sides),False)
    guard("grade_edge",prism(extent,base_z-.025,base_z+.003),False)


def grading_scene(g,T):
    esub,etoe,low=THRESH_E
    wsub,wtoe=THRESH_W
    front=box(-4.24,etoe+.000006,4.24,-B+.013)
    rear=box(-3.14,B-.012,-.26,wtoe-.000006)
    frame=box(-28.9,-36.5,29.8,27.53).intersection(unary_union(T.faces))
    ground=frame.difference(unary_union((FOOT.buffer(-.001),front,rear)))
    s=unary_union([T.lines[key].buffer(w,cap_style=2,join_style=2) for key,w in (
        ("way/300949482",1.39),("way/301016500",1.04),("way/1554492326",.87))]).intersection(ground)
    walks=unary_union((box(-4.35,T.road_E+.99,4.35,etoe+.003),
                      box(-3.21,wtoe-.002,-.19,T.road_W-.57))).intersection(ground).difference(s)
    grids=[]
    # The paving pattern is clipped into the same welded surface rather than laid over it.
    for part in polygons(walks):
        u0,v0,u1,v1=part.bounds
        for j in range(math.floor(v0/.63),math.ceil(v1/.63)):
            offset=.33*(j%2)
            for i in range(math.floor((u0-offset)/.67),math.ceil((u1-offset)/.67)):
                u=i*.67+offset
                v=j*.63
                stone=box(u+.009,v+.009,u+.657,v+.620).intersection(part)
                if stone.area>.008:
                    grids.append(stone)
    paving=unary_union(grids)
    plan=[("grade",ground.difference(unary_union((s,walks)))),("road",s),
          ("stone_soft",paving),("paving_joint",walks.difference(paving))]
    pack,colors,stats=T.tesselate(plan)
    add=g.component("site-ground","参考地形、东铺装和西路焊接连续表面","site","","Site","inferred",EVID_SITE,"support")
    add(colors,pack,True)
    close_scene_edge(g,pack[0],pack[1],frame)

    steps={}
    def stair(key,name,center,width,lo,inside,toe,landing,steps_count):
        p=Plane((0,0),(0,1),(1,0))
        qu=[]
        prof=[(toe,lo-.54)]
        sign=math.copysign(1.,landing-toe)
        for j in range(steps_count):
            a=toe+(landing-toe)*j/steps_count
            b=toe+(landing-toe)*(j+1)/steps_count
            z=lo+(BASE-lo)*(j+1)/steps_count
            prof.extend(((a,z-.027),(a+sign*.017,z),(b,z)))
            qu.append((center,(a+b)/2,z))
        if abs(landing-inside)>1e-6:
            prof.append((inside,BASE))
        prof.append((inside,lo-.54))
        step=g.component(key,name,"stair","L1","Site","photo_estimated" if key=="entry-east-steps" else "inferred",
                         EVID_SITE,"support")
        step("stone_light",p.extrude(Polygon(prof),center-width/2,center+width/2))
        return qu

    steps["east"]=stair("entry-east-steps","东入口九级有厚度及倒角踏步",0,8.48,low,-B+.058,etoe,esub,9)
    steps["west"]=stair("entry-west-steps","后勤西门三阶试显台基",-1.7,2.88,7.86,B-.056,wtoe,wsub,3)
    sides=g.component("entry-flank-cut-stone","主阶两边斜石肩及砖基","stonework","L1","Site",
                      "photo_estimated",("WZ-04","WZ-05"),"obstacle")
    p=Plane((0,0),(0,1),(1,0))
    cheeks=Polygon([(etoe-.18,6.98),(etoe-.23,7.175),(esub+.04,BASE+.078),(-B+.003,BASE+.079),
                     (-B+.004,7.29),(-B+.004,6.97)])
    for x0,x1 in ((-5.07,-4.20),(4.20,5.07)):
        sides("stone",p.extrude(cheeks,x0,x1))
    contacts=[]
    for key,x,y in (
        ("EN",A+.035,-B-.057),("ES",-A-.035,-B-.057),("WN",A+.042,B+.051),("WS",-A-.041,B+.053),
        ("north-low",A+.130,-6.32),("south-high",-A-.116,1.66),("east-toe",0,etoe-.12),
        ("east-road",0,T.road_E),("west-road",0,T.road_W),("west-toe",-1.7,wtoe+.13)
    ):
        contacts.append({"id":key,"xyz":g.out(x,y,T.height(x,y))})
    pointE=[(0,y,T.height(0,y)) for y in (T.road_E,-29.22,-26.31,-23.4,-20.45,-18.89,-17.28,-17.11)]
    pointE.extend(steps["east"])
    pointE.extend((0,y,BASE) for y in (-13.32,-12.73,-12.29,-12.10,-11.92,-11.29))
    pointW=[(-1.7,y,T.height(-1.7,y)) for y in (T.road_W,20.19,18.32,16.52,14.11,14.0)]
    pointW.extend(steps["west"])
    pointW.extend((-1.7,y,BASE) for y in (12.72,12.39,12.13,11.92,11.56))
    return contacts,stats,pointE,pointW
