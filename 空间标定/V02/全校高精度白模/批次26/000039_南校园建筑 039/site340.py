"""Clip the active R17 surface to a survey window in world space, with a hole strictly in wall core.
Run in system Python. Ground samples are always from the hash-checked, reopened campus mesh.
"""
import sys, json, math, hashlib
from pathlib import Path
sys.dont_write_bytecode=True
import numpy as np, shapely as sh
from shapely.geometry import Point, LineString, Polygon, box, mapping
from shapely.geometry.polygon import orient
import pyproj
HERE=Path(__file__).resolve().parent
R17=HERE.parents[2]/'M3-R17全校白模区环境提升'
sys.path.insert(0,str(R17))
sys.argv+=['current']
import floor_after171 as actual
SIGN='c4b94579b9784eac37472f2b892675225e6c5847e12c434da4463656b55af8cd'

def read(p):return json.loads(p.read_text('utf8'))
def write(p,d):
    p.write_text(json.dumps(d,indent=2,ensure_ascii=False,allow_nan=False)+'\n',encoding='utf8')
def digest(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def parts(shape):
    for poly in sh.get_parts(shape):
        if poly.geom_type=='Polygon' and poly.area>1e-9:yield poly
        elif poly.geom_type in ['MultiPolygon','GeometryCollection']:yield from parts(poly)

class Survey:
    def __init__(self,number):
        self.code=f'{int(number):06d}'
        self.m=next(HERE.parent.glob(self.code+'_*'))
        self.base=read(self.m/'campus_input.json')
        self.b=read(self.m/'骨架.json')
        self.contacts=read(self.m/'contacts_R172.json')
        fp=self.base['frozen_plan']['coordinates'][0][:-1];self.frozen=Polygon(fp)
        v=np.array(fp);self.c=v.mean(0)
        p=v[np.argsort(v[:,0])];w=p[:2].mean(0);e=p[2:].mean(0)
        u=e-w;u=u/np.linalg.norm(u);self.a=np.array([u,[-u[1],u[0]]])
        self.hx,self.hy=(np.ptp((v-self.c)@self.a.T,axis=0)*.5)
        # Equal-area rectangle of the frozen quadrilateral.
        self.hx=math.dist(e,w)/2
        self.hy=self.frozen.area/(4*self.hx)
        # CAD and nine marked photographs supersede the undersized display massing.
        self.a=np.array(self.contacts['basis_uv']);self.hx,self.hy=np.array(self.b['primary'])*.5
        self.b['walk']=self.uv([v[:2] for v in [self.contacts['road'],*self.contacts['turns']]]).tolist()
        self.wall=self.rect(self.hx,self.hy)
        self.cut=self.rect(self.hx-self.b['thick']*.5,self.hy-self.b['thick']*.5)
        a,b,c,d=self.b['terrain_window']
        self.frame=Polygon(self.xy([[a,b],[c,b],[c,d],[a,d]]))
        lo=self.frame.bounds[:2];hi=self.frame.bounds[2:]
        self.g=actual.Ground([lo,hi]);self.geom=self.g.geom
        self.index=actual.probe.INDEXED
        assert self.index['parent']==SIGN
        self.tags=[self.index['objects'][o]['slots'][t] for o,t in zip(self.g.obj,self.g.mat)]
        self.hard=np.array(['路水' in s or '铺装' in s for s in self.tags])
        self.road=sh.union_all(self.geom[self.hard]).intersection(self.frame)
        self.ground=self.frame.difference(self.cut)
        self.b1=self.b['levels']['B1']
        self.foot=self.b['entrance']
        self.entry_end=-self.hy-self.foot['landing']-self.foot['tread']*(self.foot['steps']-1)
        tfile=R17/'全图推进/乔冠与场地过渡/现行实例树位.npz'
        tindex=read(tfile.with_suffix('.json'))
        assert tindex['environment_sha256']==SIGN and tindex['data_sha256']==digest(tfile)
        t=np.load(tfile); mask=sh.intersects_xy(self.frame.buffer(4),*t['plants'][:,:2].T)
        self.trees=[dict(id=str(k),xy=h[:2].tolist(),trunk_z=float(h[2]),r=float(h[3])) for k,h in zip(t['id'][mask],t['plants'][mask])]
    def xy(self,local):return np.asarray(local)@self.a+self.c
    def uv(self,xy):return (np.asarray(xy)-self.c)@self.a.T
    def rect(self,x,y):return Polygon(self.xy([[-x,-y],[x,-y],[x,y],[-x,y]]))
    def sample(self,xy):
        p=np.asarray(xy).reshape((-1,2));h,j=self.g.sample(p)
        assert np.all(np.isfinite(h)),p[~np.isfinite(h)]
        return np.c_[p,h]
    def world(self,x,y,z=None):
        u=self.xy([x,y])
        return [*u,float(z)] if z is not None else self.sample([u])[0].tolist()
    def height(self,v,xy):
        d=xy-self.g.xyz[v,0,:2]
        return self.g.xyz[v,0,2]-d@self.g.n[v,:2]
    def crop(self,shape):
        for k in self.g.space.query(shape,predicate='intersects'):
            for poly in parts(self.geom[k].intersection(shape)):
                # Re-evaluate Z from the source plane after each split.
                sub=([poly] if len(poly.exterior.coords)==4 and not poly.interiors else
                     list(parts(sh.constrained_delaunay_triangles(poly))))
                for q in sub:
                    uv=np.array(orient(q,sign=1).exterior.coords[:3])
                    tr=np.c_[uv,self.height(k,uv)]
                    if np.linalg.norm(np.cross(tr[1]-tr[0],tr[2]-tr[0]))>1e-7:yield k,tr
    def export(self):
        down=list(self.crop(self.cut));verts=np.array([v for _,v in down]);h=verts[:,:,2]
        areas=sh.area(sh.polygons(verts[:,:,:2]))
        raw_max=float(h.max());raw_min=float(h.min())
        assert raw_max < self.b['levels']['L1']-.1
        assert self.road.intersection(self.cut).area<.0001,'Cut would touch paving'
        assert abs(areas.sum()-self.cut.area)<.003, (areas.sum(),self.cut.area)
        coord=self.base['coordinates']['origin_v01']
        lon,lat=pyproj.Transformer.from_crs(32649,4326,always_xy=True).transform(
              *(self.c+[coord['easting_m'],coord['northing_m']]))
        f=self.foot; u=f['axis'];y=self.entry_end;z=self.b['levels']['L1']
        approach=[*self.b['walk'],[u,y-.09]]
        stations=[]
        for lp,rp in zip(approach,approach[1:]):
            stations.extend(np.linspace(lp,rp,int(math.ceil(math.dist(lp,rp)/.32)),endpoint=False))
        stations.append(approach[-1])
        begin=self.xy(stations[0]);assert self.road.covers(Point(begin)),begin
        ground=self.sample(self.xy(stations)); assert np.max(abs(np.diff(ground[:,2])))<.165
        trail=LineString(ground[:,:2])
        feet=[self.world(u+s*f['stair_width']*.5,y) for s in (-1,-.5,0,.5,1)]
        stair_shape=Polygon(self.xy([[u-f['stair_width']/2,y],[u+f['stair_width']/2,y],
                      [u+f['stair_width']/2,-self.hy],[u-f['stair_width']/2,-self.hy]]))
        boundary=self.wall.exterior
        edge=self.sample([list(boundary.interpolate(i).coords[0]) for i in np.arange(0,boundary.length,.10)])
        entry=self.contacts['threshold']
        out=[]
        for k,t in self.crop(self.ground):
            out.append((int(self.hard[k]),int(self.g.obj[k]),int(self.g.face[k]),t))
        tri=np.array([t[-1] for t in out]); covered=sh.area(sh.polygons(tri[:,:,:2])).sum()
        assert abs(covered-self.ground.area)<.005,(covered,self.ground.area)
        # Original public ground in the white reference only. Each triangle retains its source object and face.
        path=self.m/'R17场地窗口.npz'
        np.savez_compressed(path,tri=tri,ids=np.array([t[:3] for t in out],dtype='i'))
        sep={}
        for key,val in read(HERE/'既有邻栋实网与色谱.json').items():
            env=Polygon(val['envelope_xy'])
            sep[key]=dict(sha256=val['sha256'],wall_gap_m=self.wall.distance(env),
                  stair_gap_m=stair_shape.distance(env),approach_gap_m=trail.distance(env))
        for row in self.trees:
            point=Point(row['xy']);row['route_gap']=point.distance(trail)
            row['wall_gap']=point.distance(self.wall);row['entry_gap']=point.distance(stair_shape)
        minimum={key:min(q[key] for q in self.trees) for key in ['route_gap','wall_gap','entry_gap']}
        assert minimum['route_gap']>1
        starter=[f['starter_z']+f.get('initial_crossfall',0)*s*f['stair_width']*.5-p[2] for p,s in zip(feet,(-1,-.5,0,.5,1))]
        print(self.code,'center',self.c,'half',self.hx,self.hy,'xy ridge',raw_min,raw_max,'ground',feet[2],'riser',starter,'treedist',minimum)
        document=dict(code=self.code,crs='V01 translated EPSG:32649, metres, EGM2008 project display',wgs84=[lon,lat],center=self.c.tolist(),
          basis=self.a.tolist(),half=[self.hx,self.hy],source=SIGN,source_npz_hash={str(i):self.index['objects'][i]['sha'] for i in np.unique(self.g.obj)},
          window_sha=digest(path),window_m2=self.ground.area,window_triangles=len(tri),world_walls=mapping(self.wall),
          frozen_delta_m=sh.hausdorff_distance(self.wall,self.frozen),cut_xy=mapping(self.cut),projected_cut_area_m2=float(areas.sum()),
          upper_range_m=[raw_min,raw_max],cut_integral_to_base_m3=float(areas@(h.mean(1)-self.b1+.115)),max_cut_m=raw_max-self.b1+.115,
          edge_minmax_m=[float(edge[:,2].min()),float(edge[:,2].max())],edge_check_count=len(edge),outside_adjust_m=0.0,
          contacts=[[k,self.world(*uv)] for k,uv in {
              'SW':[-self.hx-.16,-self.hy-.16],'SE':[self.hx+.16,-self.hy-.16],
              'NE':[self.hx+.16,self.hy+.16],'NW':[-self.hx-.16,self.hy+.16],
              'W':[-self.hx-.16,0],'E':[self.hx+.16,0],'N':[0,self.hy+.16],
              'S':[5,-self.hy-.16],'road':stations[0],'starter_approach':stations[-1]}.items()],
          entry=entry,entry_local_end=y,entry_toes=feet,step_one_height_m=starter,
          road_to_stair=ground.tolist(),road_material=self.tags[self.g.sample([begin])[1][0]],
          root_gaps=minimum,trees=self.trees,existing_mesh_separation=sep)
        write(self.m/'R17原位设计.json',document)
        contacts=dict(code=self.code,number=self.b['number'],crs='V01 EPSG:32649 / project display',ground=SIGN,
              road=ground[0].tolist(),turns=[self.world(*p) for p in self.b['walk'][1:]],
              axis=self.world(u,y),west=feet[0],east=feet[-1],
              approach_edges=[self.world(u+s*f['stair_width']/2,y-.12) for s in [-1,1]],
              first_step=[dict(bottom=v,top=[v[0],v[1],v[2]+rise],rise_m=rise) for v,rise in zip(feet,starter)],
              first_step_z_m=f['starter_z'],threshold=entry,stair_width_m=f['stair_width'],
              step_run_m=f['tread'],apron_m=f['landing'],risers=f['steps'],
              projection='沿 turns 到 axis 前端，无独立地坪。建议压入首踢面不超过 0.025 m，保留斜坡底与高端踢面。')
        assert np.allclose(self.contacts['axis'],contacts['axis'])
        geom=mapping(orient(self.cut,sign=1))
        write(self.m/'地下层墙芯裁地.geojson',dict(type='FeatureCollection',features=[
          dict(type='Feature',geometry=geom,properties=dict(code=self.code,source_component='sole.B1',
           stop_z_m=round(self.b1-.115,6),upper_z_m=round(raw_max+.048,6),
           reason=f"{self.b['number']} 原附小地下层延用推定，室内和折返楼梯净空。沿外墙芯闭合，公共路面不动。",
           coordinates='V01 local metres EPSG:32649 + project EGM2008'))]))
        self.plot(document,trail,stair_shape,down)
    def plot(self,document,trail,stairs,down):
        import matplotlib
        matplotlib.use('Agg')
        import matplotlib.pyplot as plt
        from matplotlib.patches import Circle
        plt.rcParams.update({'font.family':'Microsoft YaHei','axes.unicode_minus':False,'font.size':10})
        fig,(ax,ax2)=plt.subplots(1,2,figsize=(15,6.35),gridspec_kw={'width_ratios':[1.45,1]})
        a,b,c,d=self.frame.bounds
        x,y=np.meshgrid(np.arange(a,c,.3),np.arange(b,d,.30))
        z=self.g.sample(np.c_[x.ravel(),y.ravel()])[0].reshape(x.shape)
        z[(~sh.intersects_xy(self.frame,x,y))|(~np.isfinite(z))]=np.nan
        ax.contourf(x,y,z,22,cmap='YlGn',alpha=.32)
        ax.clabel(ax.contour(x,y,z,13,colors='#90a89c',linewidths=.6),fontsize=7,fmt='%.1f')
        for p in parts(self.road):ax.fill(*p.exterior.xy,color='#9caeb9')
        for t in self.trees:
            ax.add_patch(Circle(t['xy'],.27,fc='#3d7057',ec='none'))
        ax.plot(*self.wall.exterior.xy,color='#9a4632',lw=3.0,label='施工图比例校正墙基')
        for k in ('west_stair_outline','raised_planters'):
            rings=self.contacts[k] if k=='raised_planters' else [self.contacts[k]]
            for ring in rings:ax.fill(*np.array(ring).T,color='#814e27',alpha=.68)
        ax.plot(*np.array(self.contacts['projected_roof']).T,color='#67798a',ls=':',label='主檐')
        ax.plot(*self.frozen.exterior.xy,color='#fead39',lw=1.3,ls='--',label='冻结 R001')
        ax.plot(*self.cut.exterior.xy,color='#5f406e',lw=1,ls=':',label='地下层裁地线')
        ax.fill(*stairs.exterior.xy,color='#814e27',alpha=.68)
        ax.plot(*trail.xy,color='#1178bb',lw=2.1,label='校道至踏步')
        ax.scatter(*document['entry'][:2],c='#bf2f17',s=33)
        ax.text(*self.c,f"{self.b['number']}   {2*self.hx:.2f} × {2*self.hy:.2f} m",ha='center',va='center',color='#553528')
        ax.plot(*np.array([self.contacts['west_entry']['road'],*self.contacts['west_entry']['turns'],self.contacts['west_entry']['axis']])[:,:2].T,color='#1178bb',lw=2.1)
        ax.set(xlim=(a-1,c+1),ylim=(b-1,d+1),xlabel='V01  X 东向米',ylabel='Y 北向米')
        ax.set_aspect('equal');ax.grid(alpha=.16);ax.legend(ncol=2,loc='lower right',fontsize=8)
        ax.set_title('同坐标墙基、室内裁边与现行路面   ·   深绿点为在图树干')
        q=np.linspace(-self.hx-2,self.hx+2,220)
        for k,color in [(-self.hy,'#805238'),(0,'#3b7d73'),(self.hy,'#5e7899')]:
            p=self.sample(self.xy(np.c_[q,q*0+k]));ax2.plot(q,p[:,2],color=color,lw=1.5,label=['南墙','中段','北墙'][[ -self.hy,0,self.hy].index(k)]+'原地面')
        for name,h in self.b['levels'].items():
            ax2.fill_between([-self.hx,self.hx],h-.21,h,color='#434d52');ax2.text(-self.hx+.15,h+.07,f'{name}   {h:.2f}',fontsize=9)
        for k in (-1,1):
            xs=np.array([self.hx,self.hx-self.b['thick']])*k
            ax2.fill_between(xs,self.b1-.22,self.b['plate'],color='#a85944')
        for h,color,n in [(self.base['display_roof_z_m'],'#ba7e2c','冻结平顶'),(self.b['ridge'],'#56464b','设计正脊')]:
            ax2.plot([-self.hx,self.hx],[h,h],color=color,ls='--',label=f'{n} {h:.2f}')
        ax2.grid(alpha=.18);ax2.set_title('东西向原坡与拟建标高   ·   EGM2008 项目显示米')
        ax2.legend(loc='lower center',fontsize=8,ncol=2)
        ax2.set(xlabel='沿长轴向东 / m',ylim=(min(self.b1,document['upper_range_m'][0])-2.7,self.b['ridge']+.8))
        for item in (ax,ax2):item.spines[['right','top']].set_visible(False)
        fig.suptitle(f"东北区 {self.b['number']}   /   {self.code}    建造前原位校核     ·     公共地表 {SIGN[:12]}   /   墙外挖填 0 m",fontsize=15)
        fig.tight_layout();fig.savefig(self.m/'原位轮廓与剖面.png',dpi=110);plt.close(fig)
if __name__=='__main__':
    actual.set_mode(False)
    Survey(int(sys.argv[1])).export()
