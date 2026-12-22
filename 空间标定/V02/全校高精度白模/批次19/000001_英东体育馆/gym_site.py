"""Display terrain patch, paved approaches, retaining edge and outside stairs."""
from __future__ import annotations

from bisect import bisect_right
import json
import math

import numpy as np

from mathutils import Vector
from mathutils.bvhtree import BVHTree

from mesh_tools import Geometry


SITE=("CAD-24","FZ-V01","ORTHO-G","NEW-PLAN")
WALL_V_MIN,WALL_V_MAX=-15.1,2.3
WALL_GRID_END=-31.25


class Site:
    def __init__(self, model, source):
        self.m=model
        mesh=np.asarray(source["vertices"])[np.asarray(source["faces"])]
        self.a,self.b,self.c=(mesh[:,i] for i in range(3))
        a,b,c=self.a,self.b,self.c
        self.det=(b[:,1]-c[:,1])*(a[:,0]-c[:,0])+(c[:,0]-b[:,0])*(a[:,1]-c[:,1])
        self.det[np.abs(self.det)<1e-10]=np.nan
        self.u=sorted(set(np.linspace(-43.40,43.35,145).tolist()+[-40.4,-38.9,-38.1,-36.1,-30.37,-30.15,-22.03,22.,30.15,30.37,36.2,39.5,40.0,WALL_GRID_END]))
        self.v=sorted(set(np.linspace(-45.8,39.50,142).tolist()+[-35.45,-33.11,-19.14,-18.9,-15.45,-15.21,-9.4,-7.18,-7.03,-6.85,14.95,15.45,23.82,37.05,WALL_V_MIN,WALL_V_MAX]))
        self.old=np.empty((len(self.v),len(self.u)))
        self.new=np.empty_like(self.old)
        for j,v in enumerate(self.v):
            for i,u in enumerate(self.u):
                x,y,_=model.wp((u,v,0))
                old=self.frozen(x,y)
                if not math.isfinite(old):
                    raise ValueError(f"No frozen terrain at {u},{v}")
                self.old[j,i]=old
                self.new[j,i]=self.adjust(u,v,old)
        self.metrics={}
        self.surface_tree=None
        self.retaining_stations=self.wall_sections()

    def frozen(self,x,y):
        a,b,c=self.a,self.b,self.c
        u=((b[:,1]-c[:,1])*(x-c[:,0])+(c[:,0]-b[:,0])*(y-c[:,1]))/self.det
        v=((c[:,1]-a[:,1])*(x-c[:,0])+(a[:,0]-c[:,0])*(y-c[:,1]))/self.det
        w=1-u-v
        selection=(u>=-1e-6)&(v>=-1e-6)&(w>=-1e-6)
        h=u*a[:,2]+v*b[:,2]+w*c[:,2]
        return max(h[selection],default=float("nan"))

    @staticmethod
    def smooth(value):
        value=min(1.0,max(0.,value))
        return value*value*(3.0-2.0*value)

    def west_edge(self,v):
        q=self.smooth(1.0-abs(v+6.8)/10.8)
        return -33.7-5.08*q

    def adjust(self,u,v,old):
        # Use the local drawing's relative spot heights. The display datum stays with the frozen survey.
        s=self.smooth
        stop_w=self.west_edge(v)
        w=s((u-(stop_w-1.15))/1.15)
        e=s((39.90-u)/3.0)
        north_stop=23.15+10.50*s((16.6-abs(u))/5.45)
        north=s((north_stop-v)/7.1)
        south=s((v+39.2)/17.0)
        target=16.076-.00283*u+.00282*v
        target+=.225*s((v-15.)/10.)-.142*s((-v-15.)/12.)
        target+=.142*s((v-24.)/3.7)
        if u<-23:
            west_stair=s((13.-abs(v+6.9))/9.)*s((-u-27.)/7.)
            target+=.072*west_stair
        new=old+(target-old)*w*e*north*south
        floor_distance=min(30.15-abs(u),15.45-abs(v))
        if 15.0<v<23.56:
            floor_distance=max(floor_distance,min(u+9.25,8.77-u,23.56-v,v-15.0))
        underfloor=s(floor_distance/2.10)
        retained=min(old,16.333)
        return new+(retained-new)*underfloor

    def grid_height(self,u,v):
        i=min(len(self.u)-2,max(0,bisect_right(self.u,u)-1))
        j=min(len(self.v)-2,max(0,bisect_right(self.v,v)-1))
        fx=(u-self.u[i])/(self.u[i+1]-self.u[i])
        fy=(v-self.v[j])/(self.v[j+1]-self.v[j])
        z00,z10,z11,z01=self.new[j,i],self.new[j,i+1],self.new[j+1,i+1],self.new[j+1,i]
        if fy<=fx:
            return float(z00+(z10-z00)*fx+(z11-z10)*fy)
        return float(z00+(z11-z01)*fx+(z01-z00)*fy)

    def wall_sections(self):
        lead=np.linspace(WALL_V_MIN,WALL_V_MAX,12)
        design_cap=[]
        for v in lead:
            window=[]
            for d in np.linspace(-.64,.64,7):
                y=float(v+d)
                u=self.west_edge(y)
                window.extend((self.grid_height(u-1.22,y),self.grid_height(u-1.02,y)))
            design_cap.append(max(window)+.15)
        rows={}
        for v in self.v:
            if not WALL_V_MIN<=v<=WALL_V_MAX:
                continue
            edge=self.west_edge(v)
            left,right=edge-1.12,edge-.58
            top=float(np.interp(v,lead,design_cap))
            east_ground=self.grid_height(right+.68,v)
            rows[v]=(left,right,top-.15,east_ground,top)
        return rows

    def height(self,u,v):
        if self.surface_tree:
            point=self.surface_tree.ray_cast(Vector((u,v,45.)),Vector((0.,0.,-1.)),45.)[0]
            if point is not None:
                return float(point.z)
        return self.grid_height(u,v)

    def point(self,u,v):
        return u,v,self.height(u,v)

    def surface(self):
        c=self.m
        shape=Geometry()
        old_z=[]
        columns_left,columns_wall,columns_right=18,3,26
        east_grid=[u for u in self.u if u>WALL_GRID_END]
        left_column=columns_left
        right_column=left_column+columns_wall
        west_width=right_column+columns_right
        for v in self.v:
            station=self.retaining_stations.get(v)
            edge=self.west_edge(v)
            left,right=edge-1.12,edge-.58
            grid=[*np.linspace(self.u[0],left,columns_left+1),
                  *np.linspace(left,right,columns_wall+1)[1:],
                  *np.linspace(right,WALL_GRID_END,columns_right+1)[1:],*east_grid]
            for i,q in enumerate(grid):
                u=float(q)
                x,y,_=c.wp((u,v,0.))
                z0=self.frozen(x,y)
                if not math.isfinite(z0):
                    raise ValueError(f"Frozen surface missing at {u}, {v}")
                z=self.adjust(u,v,z0)
                if station:
                    s0,s1,high,low,_=station
                    if i<=left_column:
                        w=self.smooth((u-s0+.72)/.72)
                        z+=(high-z)*w
                    elif i>=right_column:
                        w=self.smooth((s1+.76-u)/.76)
                        z+=(low-z)*w
                shape.vertices.append((u,v,z))
                old_z.append(z0)
        row=west_width+len(east_grid)+1
        for j,(low,high) in enumerate(zip(self.v,self.v[1:])):
            blocked=WALL_V_MIN<=low and high<=WALL_V_MAX
            for i in range(row-1):
                if blocked and left_column<=i<right_column:
                    continue
                k=j*row+i
                a,b,d,e=k,k+1,k+1+row,k+row
                shape.faces.extend([(a,b,d),(a,d,e)])

        c3=np.asarray(shape.vertices)
        change=c3[:,2]-np.asarray(old_z)
        fac=np.asarray(shape.faces)
        p,q,r=(c3[fac[:,i],:2] for i in range(3))
        area=np.abs((q[:,0]-p[:,0])*(r[:,1]-p[:,1])-(q[:,1]-p[:,1])*(r[:,0]-p[:,0]))*.5
        signed=change[fac]
        cut=area*np.maximum(-signed,0).mean(axis=1)
        fill=area*np.maximum(signed,0).mean(axis=1)
        cut_sum,fill_sum=cut.sum(),fill.sum()
        x,y=((p+q+r)/3).T
        covered=((np.abs(x)<=30.15)&(np.abs(y)<=15.45))|((x>=-9.25)&(x<=8.77)&(y>=15.45)&(y<=23.56))
        covered|=(x>=-13.30)&(x<=12.89)&(y>=15.45)&(y<=17.15)
        hidden_cut=float(cut[covered].sum())
        hidden_fill=float(fill[covered].sum())
        used=np.unique(fac)
        deepest=used[np.argmin(change[used])]
        boundary=np.r_[np.arange(row),np.arange(len(c3)-row,len(c3)),np.arange(0,len(c3),row),np.arange(row-1,len(c3),row)]
        obj=c.save_mesh("302-SITE-DISPLAY",shape,"site","site","site",SITE,walk="support",
                        props={"patch_bounds_uv_m":[self.u[0],self.u[-1],self.v[0],self.v[-1]],"mesh_is_terrain_surface":True,
                               "western_wall_joint_rows":len(self.retaining_stations)})
        for polygon in obj.data.polygons:
            polygon.use_smooth=True
        self.surface_tree=BVHTree.FromPolygons([Vector(p) for p in shape.vertices],shape.faces,all_triangles=True)
        self.metrics={
            "method":"对实际显示网格的每个三角形，以顶点相对冻结高程差和面积分别计算挖填估计。挡墙实体占地单独扣除。",
            "reference":"campus_input.json 与 terrain_input.json.gz 三角形上表面，只读",
            "cut_estimate_m3":round(float(cut_sum),3),"fill_estimate_m3":round(float(fill_sum),3),
            "estimated_cut_under_building_m3":round(hidden_cut,3),
            "estimated_fill_under_building_m3":round(hidden_fill,3),
            "estimated_cut_exposed_m3":round(float(cut_sum)-hidden_cut,3),
            "estimated_fill_exposed_m3":round(float(fill_sum)-hidden_fill,3),
            "maximum_cut_m":round(float(-change[deepest]),4),
            "max_cut_uv_m":[float(v) for v in c3[deepest,:2]],
            "maximum_fill_m":round(float(change[used].max()),4),
            "edge_join_error_m":round(float(np.max(np.abs(change[boundary]))),6),
            "inside_patch_notes":"冻结地势经西挡墙两面各自衔接，墙体占地从地表面扣除。北岭南路和东球场围线外回归冻结表面。楼板下只剔除侵入基础预留净距的显示地表。",
            "retaining_joint_station_definition":"外侧和内侧地表边线与连续墙面共享同一分段坐标。现场绝对标高待核，记录为显示地形构造。",
            "retaining_joint_stations":[{
                "v_m":v,"outer_u_m":a,"inner_u_m":b,"outer_ground_z_m":high,"inner_ground_z_m":low,"coping_bearing_z_m":top
            } for v,(a,b,high,low,top) in self.retaining_stations.items()],
        }

    def ring_and_apron(self):
        c=self.m
        u,v=c.design["site"]["circle_uv_m"]
        p=Geometry()
        outer,inner=6.4535,6.302
        for j in range(112):
            a,b=math.tau*j/112,math.tau*(j+1)/112
            points=[(u+r*math.cos(t),v+r*math.sin(t)) for r,t in [(inner,a),(outer,a),(outer,b),(inner,b)]]
            p.add([(a,b,self.height(a,b)+.063) for a,b in points]+[(a,b,self.height(a,b)-.078) for a,b in points],
                  [(0,1,2,3),(7,6,5,4),(0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0)])
        c.save_mesh("302-SITE-ROUND-ISLAND-CURB",p,"site_trim","stone","site",("CAD-24","ORTHO-G"),state="photo_estimated")
        expansion=Geometry()
        for v in (-25.0,-22.0,-20.0,-18.25):
            if v<-23.72:
                continue
            for u in np.arange(-28.,28.,1.0):
                coords=[(u,v-.011),(u+1.0,v-.011),(u+1.0,v+.011),(u,v+.011)]
                expansion.add([(x,y,self.height(x,y)+.014) for x,y in coords],[(0,1,2,3)])
        c.save_mesh("302-SITE-APRON-JOINTS",expansion,"site_trim","stone","site",("FAC-PORT24","NEW-PLAN"),state="photo_estimated")
        # The construction drawing and the same old photo establish a masonry pedestal.
        x,y=26.1,-34.0
        z=self.height(x,y)
        c.box("302-SITE-SOUTH-ATHLETICS-PED-BASE",(x-.96,x+.96,y-.83,y+.83,z-.13,z+.19),
              "site_plinth","stone","site",("CAD-24","FAC-HIST"),state="photo_estimated")
        c.box("302-SITE-SOUTH-ATHLETICS-PED-BODY",(x-.86,x+.86,y-.74,y+.74,z+.18,z+.70),
              "site_plinth","trim","site",("CAD-24","FAC-HIST"),state="photo_estimated",
              props={"reported_object":"2024施工图标小底座，旧照片为南院东侧。群像未接入。"})
        c.box("302-SITE-SOUTH-ATHLETICS-PED-CAP",(x-.92,x+.92,y-.80,y+.80,z+.69,z+.79),
              "site_plinth","coping","site",("CAD-24","FAC-HIST"),state="photo_estimated")

    def apron_surface(self):
        c=self.m
        g=Geometry()
        # Independently bounded paving pieces, on the same surveyed display surface.
        xs=sorted(set([-28.6,28.4]+[i for i in self.u if -28.6<i<28.4]))
        ys=sorted(set([-23.72,-15.49]+[j for j in self.v if -23.72<j<-15.49]))
        g.vertices=[(u,v,self.height(u,v)+.012) for v in ys for u in xs]
        width=len(xs)
        for j in range(len(ys)-1):
            for i in range(width-1):
                k=j*width+i
                a,b,e,f=k,k+1,k+1+width,k+width
                g.faces += [(a,b,e),(a,e,f)]
        c.save_mesh("302-SITE-SOUTH-APRON",g,"site_paving","paving","site",SITE,walk="support")
        p=Geometry()
        x,y=c.design["site"]["circle_uv_m"]
        for i in range(128):
            t0,t1=math.tau*i/128,math.tau*(i+1)/128
            for r,r2 in [(6.455,7.20),(7.20,7.95),(7.95,8.72),(8.72,9.30)]:
                ring=[(x+s*math.cos(t),y+s*math.sin(t)) for s,t in [(r,t0),(r2,t0),(r2,t1),(r,t1)]]
                p.add([(u,v,self.height(u,v)+.011) for u,v in ring],[(0,1,2,3)])
        c.save_mesh("302-SITE-CIRCULAR-PATH",p,"site_paving","paving","site",SITE,walk="support")
    
    def retaining(self):
        c=self.m
        body,cap,lines=Geometry(),Geometry(),Geometry()
        sections=[]
        for v,(left,right,_,lower,top) in self.retaining_stations.items():
            sections.append([
                (left,v,lower-.37),(right,v,lower-.37),
                (right,v,top),(left,v,top),
            ])
        cap_rows=[[(row[3][0]-.058,row[3][1],row[3][2]-.018),
                   (row[2][0]+.054,row[2][1],row[2][2]-.018),
                   (row[2][0]+.054,row[2][1],row[2][2]+.138),
                   (row[3][0]-.058,row[3][1],row[3][2]+.138)] for row in sections]
        for g,rows in [(body,sections),(cap,cap_rows)]:
            points=[v for row in rows for v in row]
            faces=[(0,1,2,3),tuple(reversed(range(len(points)-4,len(points))))]
            for j in range(len(rows)-1):
                for k in range(4):
                    a,b=4*j+k,4*j+(k+1)%4
                    faces.append((b,a,a+4,b+4))
            g.add(points,faces)
        intervals=list(self.retaining_stations.items())
        for i,(y,(_,right,_,low,top)) in enumerate(intervals):
            if i%3==1:
                lines.tube((right+.009,y,low+.025),(right+.009,y,top-.08),.010,6)
        c.save_mesh("302-SITE-WEST-RETAINING",body,"site_retaining","stone","site",SITE,walk="obstacle",
                    props={"detail":"连续挡墙。高低两侧显示网格分别以实际墙面收口，压顶与结构缝有实体。"})
        c.save_mesh("302-SITE-WEST-RETAINING-CAP",cap,"site_retaining","coping","site",SITE)
        c.save_mesh("302-SITE-WEST-RETAINING-JOINTS",lines,"site_trim","trim","site",SITE)

    def frontage(self):
        c=self.m
        stone=[]
        for side,u,zgrade,lowv,highv in [("E",22.,self.height(22.,-19.14),-19.14,-17.13),
                                        ("W",-22.03,self.height(-22.03,-18.90),-18.90,-16.98)]:
            stair_bounds=(u-1.99,u+1.99)
            first=lowv+.08
            c.stair_flight(f"302-ENTRY-{side}-RUN","v",first,highv,stair_bounds,zgrade,16.60,4,"stairs",
                           ("FAC-PORT24","FAC-HIST","FAC-S21"),rails=False)
            c.box(f"302-ENTRY-{side}-LANDING",(u-2.17,u+2.17,highv,-15.410,zgrade-.06,16.60),
                  "landing","stone","stairs",("FAC-PORT24","FAC-HIST"),state="photo_estimated",walk="support")
            stone.append((side,u,first,highv,zgrade))
        # A side approach meets the east landing outside the leaf sweep.
        ramp=Geometry()
        x0,x1=24.0,25.55
        low=-23.91
        high=-17.13
        points=[]
        for j in range(17):
            v=low+(high-low)*j/16
            h0=self.height((x0+x1)*.5,low)
            z=h0+(16.60-h0)*j/16
            points.extend([(x0,v,z),(x1,v,z)])
        points.extend([(x,y,z-.115) for x,y,z in points])
        faces=[]
        n=34
        for k in range(0,32,2):
            f=(k,k+1,k+3,k+2)
            faces.extend([f,tuple(i+n for i in f[::-1]),(k,k+2,k+2+n,k+n),(k+1,k+1+n,k+3+n,k+3)])
        faces.extend([(0,n,n+1,1),(32,33,n+33,n+32)])
        ramp.add(points,faces)
        c.save_mesh("302-ENTRY-E-RAMP",ramp,"site_access","stone","stairs",SITE,walk="support")
        c.box("302-ENTRY-E-RAMP-RETURN",(24.17,25.55,-17.13,-15.44,16.44,16.60),"site_access","stone","stairs",SITE,walk="support")
        return stone

    def outside_stairs(self):
        c=self.m
        stair_routes={}
        for side,s,base_v in [("E",1,-6.84),("W",-1,-6.86)]:
            sea=(30.15,32.66,36.12,37.92) if side=="E" else (30.15,32.64,36.04,37.97)
            x0,x1,x2,x3=(s*x for x in sea)
            start_span=(base_v-2.38,base_v-.27)
            upper_span=(base_v+.04,base_v+2.21)
            z0=self.height(s*(abs(x1)-.37),base_v-1.32)+.04
            zm=(z0+20.20)*.5
            a,b=sorted((x0,x1))
            d,e=sorted((x2,x3))
            c.box(f"302-EXT-{side}-START",(a,b,*start_span,z0-.23,z0),"landing","stone","stairs",SITE,walk="support")
            c.stair_flight(f"302-EXT-{side}-LOW","u",x1,x2,start_span,z0,zm,12,"stairs",SITE)
            c.box(f"302-EXT-{side}-MID",(d,e,start_span[0],upper_span[1],zm-.23,zm),"landing","stone","stairs",SITE,walk="support")
            c.stair_flight(f"302-EXT-{side}-HIGH","u",x2,x1,upper_span,zm,20.20,12,"stairs",SITE)
            c.box(f"302-EXT-{side}-TOP",(a,b,base_v-.98,upper_span[1],19.91,20.20),"landing","stone","stairs",SITE,walk="support")
            structure=Geometry()
            trim=Geometry()
            for v in [start_span[0]+.24,upper_span[1]-.24]:
                u=s*(abs(x2)+.98)
                z=self.height(u,v)
                structure.box(u-.225,u+.225,v-.22,v+.22,z-.24,zm-.217)
                structure.box(u-.41,u+.41,v-.40,v+.40,z-.14,z+.11)
            u=s*(abs(x1)-.68)
            for v in [base_v-.68,upper_span[1]-.24]:
                z=self.height(u,v)
                structure.box(u-.219,u+.219,v-.20,v+.20,z-.23,19.935)
                trim.box(u-.35,u+.35,v-.33,v+.33,z-.10,z+.116)
            c.save_mesh(f"302-EXT-{side}-SUPPORTS",structure,"column","stone","stairs",SITE,walk="obstacle")
            c.save_mesh(f"302-EXT-{side}-SOCKETS",trim,"site_plinth","trim","stairs",SITE)
            for ident, xa, xb, vs, h in [
                ("MID",x2,x3,(start_span[0]+.055,upper_span[1]-.055),zm),
                ("TOP",x0,x1,(base_v-.93,upper_span[1]-.055),20.20),
            ]:
                rails=Geometry()
                for v in vs:
                    rails.tube((xa,v,h+1.04),(xb,v,h+1.04),.033)
                    for k in range(5):
                        p=xa+(xb-xa)*k/4
                        rails.tube((p,v,h+.018),(p,v,h+1.04),.021,8)
                if ident=="MID":
                    v0,v1=vs
                    rails.tube((xb,v0,h+1.04),(xb,v1,h+1.04),.035)
                    for k in range(7):
                        v=v0+(v1-v0)*k/6
                        rails.tube((xb,v,h+.015),(xb,v,h+1.04),.019,8)
                c.save_mesh(f"302-EXT-{side}-{ident}-GUARD",rails,"rail","steel","stairs",SITE,walk="obstacle")
            start_u=s*(abs(x1)-.30)
            lower_v=sum(start_span)*.5
            upper_v=sum(upper_span)*.5
            turn=s*(abs(x2)+.87)
            line=[self.point(start_u,start_span[0]-.62),(start_u,lower_v,z0)]
            line+=c.walk_profiles[f"302-EXT-{side}-LOW"]
            line += [(turn,lower_v,zm),(turn,upper_v,zm)]
            line+=c.walk_profiles[f"302-EXT-{side}-HIGH"]
            line+=[(s*(abs(x1)-.44),upper_v,20.20),(s*(abs(x0)+.39),base_v,20.20),
                   (s*(abs(x0)-.39),base_v,20.20)]
            stair_routes[side]=line
        return stair_routes

    def profile(self):
        records=[]
        for name, entries in [
            ("EW 外梯",[(u,-7.10) for u in np.linspace(-43.,43.,173)]),
            ("NS 主厅与副楼",[(0,v) for v in np.linspace(-45.8,39.50,172)]),
            ("SE 门道",[(22.0,v) for v in np.linspace(-44.,-15.5,64)]),
        ]:
            samples=[]
            for u,v in entries:
                x,y,_=self.m.wp((u,v,0))
                p=self.surface_tree.ray_cast(Vector((u,v,45.)),Vector((0.,0.,-1.)),45.)[0]
                samples.append({"uv":[round(float(u),4),round(float(v),4)],"frozen_z_m":round(float(self.frozen(x,y)),5),
                                "display_z_m":round(float(p.z),5) if p is not None else None})
            records.append({"name":name,"samples":samples})
        self.metrics["profiles"]=records
        return self.metrics


def build_site(m,terrain):
    s=Site(m,terrain)
    s.surface()
    s.ring_and_apron()
    s.apron_surface()
    s.retaining()
    front=s.frontage()
    outdoor=s.outside_stairs()
    return s,front,outdoor


