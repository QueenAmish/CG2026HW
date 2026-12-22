from interior286 import *
from rail286 import streetrails
def parapet(L,b,x0,y0,x1,y1,z,h=.91):
    dx=x1-x0;dy=y1-y0;length=math.hypot(dx,dy)
    axis=np.array([dx,dy])/length;p=kit.Plane((x0,y0),axis,[-axis[1],axis[0]])
    b('shell',p.block(0,z,length,z+h-.14,-.075,.074))
    b('basecap',p.block(0,z+h-.14,length,z+h-.082,-.089,.087))
    n=max(1,math.ceil(length/1.63))
    for t in np.linspace(.04,length-.04,n+1):
        b('alloy',kit.rod([p.xyz(t,z+h-.11,0),p.xyz(t,z+h+.091,0)],.021,10))
        b('silver',kit.revolve(*p.xyz(t,z,0)[:2],[(z+h-.084,.034),(z+h-.054,.034)],10))
    b('alloy',kit.rod([p.xyz(0,z+h+.10,0),p.xyz(length,z+h+.10,0)],.026,14))
def deck():
 for j in range(1,6):
    z=altitude(392,j);L=floorid(392,j)
    flight=part(L+'.railstrip','内院挑廊、矮墙和顶管','rail',L,False,'obstacle',None)
    if j>1:parapet(L,flight,20.15,12.69,39.25,12.69,z)
    addbox(flight,'chalk',29.7,12.72,z-.246,19.081,.17,.267)
    for x in [20.36,24.98,29.691,34.482,39.08]:
        addbox(flight,'rim',x,12.511,z,.296,.348,3.412,.009)
    if j==5:addbox(flight,'concrete',29.7,11.495,z+3.402,19.125,2.91,.211)
    if j<=3:
        for u,t in [(9.38,11.84),(30.37,27.35)]:
            if j>1:parapet(L,flight,53.85,u,74.62,u,z)
            addbox(flight,'chalk',64.239,u,z-.263,20.8,.193,.265)
            for x in [54.292,59.288,64.339,69.329,74.347]:
                addbox(flight,'rim',x,u+(.225 if u<19 else -.225),z,.302,.359,3.415,.012)
            if j==3:addbox(flight,'concrete',64.24,(u+t)/2,z+3.402,20.885,abs(t-u)+.42,.214)
 # North portico soffit, ribbons, tiled vertical mullion shadows and horizontal glazing returns.
 z=altitude(394,1)
 b=part('YP.gate.details','北入口雨棚及双层水平窗带','trim','YP1',ref=['AIR21','AIR24'])
 for x in [23.2,28.51,33.31,39.985,46.77,51.177,56.22]:
    addbox(b,'cream',x,70.23,z+4.048,.287,.287,.062)
    addbox(b,'frame',x,70.23,z+4.094,.342,.342,.021)
 for j,start,stop in [(2,33.23,47.304),(3,30.32,50.477)]:
    h=altitude(394,j)
    addbox(b,'frame',(start+stop)*.5,71.824,h+.236 if j==3 else h+.558,stop-start,.124,.082)
    if j==3:
        for x in [35.05,36.13,42.33,45.68]:
            addbox(b,'frame',x,71.819,h+.329,.126,.117,3.104)
 for x in (25.1,54.44):
    addbox(b,'shell',x,71.836,z+4.38,.24,.181,1.57)
def plantroom():
 # Photographed rooftop equipment kept clear of external windows and main circulation.
 k='YP3';z=altitude(394,4)+.074
 for j,(x,y)in enumerate([(54.5,66.1),(55.89,66.1),(54.5,64.72),(55.89,64.72),(54.5,63.34)]):
    add=part('YP3.plant'+str(j),'屋面机台、风盘及防雨格栅','equipment_roof',k)
    addbox(add,'concrete',x,y,z,1.312,1.197,.186,.021)
    addbox(add,'basecap',x,y,z+.182,1.139,1.011,1.124,.024)
    for u in range(13):addbox(add,'silver',x,y-.523,z+.421+u*.057,1.066,.051,.029)
    add('frame',kit.revolve(x,y,[(z+1.302,.411),(z+1.341,.411)],36))
    for w in range(-6,7):
        l=math.sqrt(.394**2-(w*.06)**2)
        addbox(add,'alu',x+w*.06,y,z+1.342,.014,2*l,.01)
 for key,x,y,w,d in [('stair',22.44,47.48,4.22,4.941),('pump',51.51,64.53,1.681,2.374)]:
    add=part('YP3.roofcase.'+key,'楼顶附机与上翻边','equipment_roof',k)
    addbox(add,'limestone',x+.5*w,y+.5*d,z,w,d,1.226)
    addbox(add,'chalk',x+.5*w,y+.5*d,z+1.219,w+.208,d+.206,.136)
def roofgap():
 # Setbacks outside the tower walls, and the flush canopy adjacent to the courtyard gallery.
 b=part('LH3.soffit','东侧转角檐口','trim','LH3')
 for x,y,z,dx,dy in [(51.,27.37,altitude(392,4),6.6,.31),(74.66,19.58,altitude(392,4),.232,15.67)]:
    addbox(b,'rim',x,y,z-.269,dx,dy,.303)
def generate():
 build_shell();street();gutters();interiors();streetrails();deck();plantroom();roofgap()
 allrows=list(reg.rows_world())
 print('counts',len(allrows),len(paths),len(reg.rooms),len(openings),flush=True)
 info=read(folder/'campus_input.json')
 t={k:info[k]for k in ['part_id','entity_id','geometry_revision','osm_id','coordinates']}
 cp=[]
 for row in allrows:
    if row['role'] in ['floor','roof','stair'] and len(row['vertices'])>=3:
        for i in (0,len(row['vertices'])//2):cp.append(dict(component_id=row['id'],vertex_index=i,expected_xyz=row['vertices'][i]))
 t.update(scene='北湖东侧教学组团 · 392 与 394',collection='Campus_Model',levels=levels,paths=paths,rooms=reg.rooms,site_contacts=contacts286,control_points=cp,openings=openings,entries=sections,drawing_sources=['CAD21','AIR21','AIR24'],display_revision='B29-392-394-01',status='candidate')
 write(folder/'model.json',t);write(SCR/'b286.json.gz',allrows)
 print('materials',sorted(set(x for r in allrows for x in r['materials'])))
if __name__=='__main__':generate()
