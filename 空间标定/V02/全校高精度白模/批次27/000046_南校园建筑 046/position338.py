"""Original V01 location by a five-site registration of the 2021 Yixian road works map,
checked against the inscription and both dated sets of photographs. Writes only local handoff files.
"""
import sys,math,json,hashlib
from pathlib import Path
import numpy as np,shapely as sh
from shapely.geometry import Polygon,box,mapping,LineString
from shapely.geometry.polygon import orient
P=Path(__file__).resolve().parent
R=P.parents[2]/'M3-R17全校白模区环境提升'
sys.dont_write_bytecode=True
sys.path.insert(0,str(R));sys.argv+=['current']
import floor_after171 as f
f.set_mode(False)
def read(p):return json.loads((P/p).read_text('utf8'))
def write(p,d):(P/p).write_text(json.dumps(d,indent=2,allow_nan=False,ensure_ascii=False)+'\n',encoding='utf8')
def sha(p):return hashlib.sha256((P/p).read_bytes()).hexdigest()
def geom(fn):
    import fitz
    src=P.parents[2]/'九栋待验工作-20261203/私有取证-347348/逸仙路东侧原图.pdf'
    doc=fitz.open(src);pg=doc[0];assert pg.rotation==270
    controls=read('../../批次25/000050_旧二教实图复核R2/CAD原图量读.json')
    tx,ty,a,b=controls['coefficients_tx_ty_a_b'];d=pg.get_drawings()
    def pt(r):
        x,y=r*pg.rotation_matrix;u=(x-835)*12;v=(y-828)*12
        return [float(tx+a*u+b*v),float(ty-u*(-b)-v*a)]
    def lines(i):return [[pt(j[1]),pt(j[2])] for j in d[i]['items'] if j[0]=='l']
    red=lines(56890);w=np.array([q[0]for q in red]);c=w[[1,2,3,-1]].mean(0)
    u=w[1]-w[2];u/=np.linalg.norm(u);basis=np.array([u,[-u[1],u[0]]])
    write(fn,dict(sha256=sha(src),page=1,source_id='CAD',plan_units='V01 metres, EPSG:32649 translation',
         registration_anchors=controls['image_controls'],rms_m=controls['RMS_m'],registration=controls['coefficients_tx_ty_a_b'],
         center=c.tolist(),basis=basis.tolist(),raw_red_56890=w.tolist(),relative_red=((w-c)@basis.T).tolist(),
         polygon_area=Polygon(w).area,secondary_outlines={str(i):lines(i)for i in [56345,56878,30939,30940,30941,30958,30959,30960,30961]},
         note='南侧独立 B、厕与实照草地冲突，保留原图线，不按办公主楼合并。东端实线短阶位于砼路与门前引道之间。'))
if __name__=='__main__' and 'register' in sys.argv:geom('施工底图解析.json')
s=read('施工底图解析.json');c=np.array(s['center']);a=np.array(s['basis'])
land=f.Ground([[240,156],[309,222]])
basis=a
X=12.192;Y=7.426;I=6.369;O=8.756;J=1.53537;K=5.197
H=24.7;Z=24.573;H0=20.454;A=1.078
body=[[-X,Y],[-X,-Y],[-O,-Y],[-O,-K],[-I,-K],[-I,J],[I,J],[I,-K],[O,-K],[O,-Y],[X,-Y],[X,Y]]
court=[[-O,-Y],[O,-Y],[O,-K],[I,-K],[I,J],[-I,J],[-I,-K],[-O,-K]]
def xy(local):return np.asarray(local)@basis+c
def sample(x,y,z=None):
    p=xy([x,y])
    if z is None:z=land.sample([p])[0][0]
    return [float(v)for v in [*p,z]]
def loop(vertices):return xy([*vertices,vertices[0]]).tolist()
def rect(a,b,c,d):return loop([[a,c],[b,c],[b,d],[a,d]])
def feature(kind,xy,**kwargs):
    return dict(type='Feature',properties=dict(kind=kind,code='000046',**kwargs),geometry=mapping(orient(Polygon(xy),1)))
def actual():
    ring=loop(body);patio=loop(court)
    # Door axis from the visible east facade and west-facing view over the front path.
    apron=[[X,A-2.019],[13.578,A-2.019],[14.56,A-1.273],[17.47,A-1.273],
           [17.47,A-1.027],[18.97,A-1.027],[18.97,A+1.027],[17.47,A+1.027],[17.47,A+1.273],
           [14.56,A+1.273],[13.578,A+2.019],[X,A+2.019]]
    # Eaves of the north bar and its two returns, plus the two later, short toilet/service roofs.
    ex,ny,openx=13.378,8.56,5.239
    roof=[[-ex,ny],[-ex,-6.352],[-openx,-6.352],[-openx,.417],[openx,.417],[openx,-6.352],
          [ex,-6.352],[ex,ny]]
    roofplan=Polygon(loop(roof)).union(Polygon(rect(-12.864,-8.115,-8.208,-4.701))).union(Polygon(rect(8.115,12.864,-8.208,-4.701)))
    entries=[feature('main',ring,use='338 主楼 U 形，单层两翼及两个退肩小坡'),feature('flight',loop(apron),use='东门圆阶与上台引道、外下阶'),
           feature('eaves',list(roofplan.exterior.coords),use='主檐与两处附檐')]
    write('建筑与入口外廓.geojson',dict(type='FeatureCollection',features=entries))
    # Set-back basement is restricted to the documented northwest corner.
    basement=rect(-12.014,-6.547,-1.188,7.248)
    geometry=Polygon(basement)
    up=max(float(land.sample([v])[0][0])for v in basement)
    write('地下层墙芯裁地.geojson',dict(type='FeatureCollection',features=[feature('basement',basement,
        source_component='sole.B1',stop_z_m=20.339,upper_z_m=round(up+.14,5),
        reason='西北角地下层。界线在外墙芯、横墙及内部划界墙芯，不包含院落或真实校路。')]))
    front=[]
    for f0 in np.linspace(-O,O,61):
        original=sample(f0,-Y);delta=Z-original[2]
        # Let a short retaining edge remain where the public slope allows it.
        target=max(original[2],Z-min(1.08,max(.09,.246*delta)))
        front.append(dict(local_x_m=f0,edge_xyz=[*original[:2],Z],grade=original[2],recommended_public_z=target))
    write('院台外廓与南坡控制.json',dict(code='000046',court=patio,court_z=Z,main=ring,entry=loop(apron),
       join_normal=(-basis[1]).tolist(),edge_samples=front,
       note='仅南侧。院台完成面 24.573 m，实体石砌挡边和下部支承由本栋负责。建议沿法线接坡，表中建议值在确实可用时参考。靠西尽量保留约 1.1 m 的挡边、向东逐渐降低。避开真实建筑、水、道路和其他现场约束。'))
    write('院台及南侧控制.geojson',dict(type='FeatureCollection',features=[feature('court',patio,z_m=Z),dict(
        type='Feature',properties=dict(code='000046',kind='south_edge',outward=(-basis[1]).tolist()),
        geometry=dict(type='LineString',coordinates=[p['edge_xyz'] for p in front]))]))
    first=[]
    for vv in np.linspace(-1.027,1.027,5):
        toe=sample(18.97,A+vv);top=23.332-.134*vv
        first.append(dict(bottom=toe,top=[*toe[:2],top],rise_m=top-toe[2]))
    road=sample(22.463,A)
    assert land.obj[land.sample([road[:2]])[1][0]]==54
    report=dict(code='000046',number=338,ground=f.probe.INDEXED['parent'],center_xy=c.tolist(),basis_uv=basis.tolist(),
       road=road,turns=[sample(21.585,A),sample(20.39,A),sample(19.338,A)],axis=first[2]['bottom'],
       west=first[0]['bottom'],east=first[-1]['bottom'],first_step=first,first_step_z_m=23.332,
       approach_edges=[sample(19.064,A-1.027),sample(19.064,A+1.027)],threshold=sample(11.234,A,H),
       outer_landing=sample(17.47,A,24.21),upper_walk=sample(13.544,A,24.354),stair_width_m=2.054,
       step_run_m=.3,apron_m=5.278,risers=6,rounded_risers=2,shell_outline=ring,entry_outline=loop(apron),
       courtyard=patio,perimeter_control='院台外廓与南坡控制.json',eaves=list(map(list,roofplan.exterior.coords)),
       note='主门东向，沿局部 X 负向入内。east、west 两端在此按局部 Y 从南向北排序；第一外阶轴为公共铺地终点，门前抬高引道和圆阶属本栋，公共面建议抬升不高于 0.02m。')
    write('contacts_R172.json',report)
    print('c',c,'apron',first,'threshold',report['threshold'],'pole',report['road'],'area',Polygon(ring).area,'edge',front[0],front[-1],up)
if __name__=='__main__':actual()
