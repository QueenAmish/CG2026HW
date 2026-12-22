"""Circulation and room-specific furnishings. All classroom arrangements are estimates."""
from stairs286 import *
def hardware(k,L,rid,what):
 return part(k,what,'furniture',L,True,'obstacle',rid,['DESIGN'])
def inner(L,k,lo,hi,z,holes):
 wall(L+'.inside.'+k,L,lo,hi,z,(4.32 if L[:2]=='YP'else 3.62)-.2115,holes,'plaster',.135,True)
def tables(add,x,y,z,w,d,chair=True,desk=True):
 if desk:
    addbox(add,'beech',x,y,z+.709,w,d,.043)
    addbox(add,'oak',x,y+d/2-.091,z+.402,w-.066,.032,.302)
    for a in [-1,1]:
        addbox(add,'alloy',x+(w/2-.084)*a,y,z+.004,.049,.145,.705)
        addbox(add,'alloy',x+(w/2-.084)*a,y,z,.062,d-.03,.046)
 if chair:
    addbox(add,'seat',x,y-.438,z+.421,.423,.397,.047)
    addbox(add,'seat',x,y-.607,z+.546,.437,.046,.318)
    for a in [-1,1]:
        xx=x+.175*a
        addbox(add,'alloy',xx,y-.292,z,.026,.027,.424)
        addbox(add,'alloy',xx,y-.598,z,.026,.024,.716)
def seminar(rid,L,z,rect,kind='class',grid=None):
 x0,y0,x1,y1=rect;cx=(x0+x1)*.5;cy=(y0+y1)*.5
 w=x1-x0;d=y1-y0
 fixtures=[]
 def item(k,label):
    fixtures.append(rid+'.'+k);return hardware(fixtures[-1],L,rid,label)
 if kind in ['class','lecture']:
    nr,nc=grid or (int((d-2.)//1.08),int((w-2.21)//.847))
    span=(w-2.4-.88)/nc
    pitch=(d-2.29)/nr
    assert pitch>.829 and span>.552,(rid,span,pitch)
    for i in range(nr):
        stage=item('row'+str(i+1),'书桌、坐具及中间走道')
        for c in range(nc):
            xx=x0+1.2+span*(c+.5)+(.88 if c>=nc//2 else 0.)
            tables(stage,xx,y0+.37+(i+.66)*pitch,z,span-.028,.39 if pitch<1.01 else .466,True)
    desk=item('podium','讲台与演示设备')
    addbox(desk,'oak',cx-.19,y1-.982,z,1.1,.54,1.03)
    addbox(desk,'beech',cx-.19,y1-.982,z+1.027,1.25,.63,.069)
    addbox(desk,'screen',cx-.187,y1-.931,z+1.095,.34,.22,.047)
    addbox(desk,'chalk',cx-.187,y1-.95,z+1.139,.366,.037,.217)
    # Screens are hung on a pair of feet, clear of the window casements.
    a=item('display','投影幕、支座和放映机');width=min(w-2.3,6.41 if kind=='lecture'else 3.55)
    for side in [-1,1]:
        addbox(a,'alloy',cx+width*.414*side,y1-.29,z,.07,.071,1.189)
        addbox(a,'alloy',cx+width*.414*side,y1-.29,z,.127,.434,.032)
    addbox(a,'frame',cx,y1-.29,z+1.036,width,.105,1.873)
    addbox(a,'cream',cx,y1-.344,z+1.088,width-.13,.01,1.75)
    hei=3.53 if L.startswith('YP')else 2.96
    addbox(a,'silver',cx,cy,z+hei,.055,.055,(4.116 if L.startswith('YP')else 3.417)-hei)
    addbox(a,'basecap',cx,cy,z+hei-.156,.43,.32,.159)
    addbox(a,'screen',cx,cy+.156,z+hei-.105,.094,.049,.074)
    if kind=='lecture':
        for sx in [x0+.86,x1-.86]:
            addbox(a,'wine',sx,y1-.53,z+.02,.684,.286,3.666)
            for i in range(6):addbox(a,'seat',sx-.254+.103*i,y1-.686,z+.05,.046,.072,3.521)
 elif kind=='office':
    for j,x in enumerate([x0+1.5,x1-1.48] if w>5 else [cx]):
        a=item('staff'+str(j),'书桌、带靠背办公椅和显示器')
        tables(a,x,cy,z,1.324,.684)
        addbox(a,'alloy',x,cy+.134,z+.755,.164,.17,.04)
        addbox(a,'alloy',x,cy+.156,z+.787,.047,.047,.193)
        addbox(a,'screen',x,cy+.179,z+.943,.524,.033,.303)
        addbox(a,'frame',x,cy-.107,z+.754,.405,.131,.013)
    a=item('bookcase','沿墙资料柜')
    addbox(a,'oak',x1-.294,y1-1.047,z,.386,1.624,1.891)
    for j in range(4):
        addbox(a,'beech',x1-.49,y1-1.047,z+.14+j*.421,.014,1.553,.383)
        addbox(a,'silver',x1-.521,y1-1.,z+.326+j*.421,.061,.166,.033)
 elif kind=='meeting':
    a=item('conference','会议长桌、软席和线盒')
    length=min(4.87,d-2.167)
    tables(a,cx,cy,z,1.425,length,False)
    for j in range(4):
        for s in [-1,1]:
            y=cy+length*(j-1.5)/4
            addbox(a,'seat',cx+s*1.04,y,z+.423,.42,.51,.071)
            addbox(a,'seat',cx+s*1.207,y,z+.465,.056,.49,.442)
            addbox(a,'alloy',cx+s*1.04,y,z,.061,.061,.425)
            addbox(a,'alloy',cx+s*1.04,y,z,.391,.389,.04)
        addbox(a,'frame',cx,cy+length*(j-1.5)/4,z+.751,.15,.24,.019)
 else:
    a=item('install','设备柜、通风百叶和维护台')
    for i in range(3):
        x=x0+.568+i*.824
        addbox(a,'alu',x,y1-.54,z,.757,.638,1.952)
        addbox(a,'limestone',x,y1-.865,z+.069,.704,.018,1.818)
        for j in range(6):addbox(a,'shade',x,y1-.881,z+.233+j*.05,.541,.023,.017)
    tables(a,cx,y0+1.12,z,1.356,.631)
 light=part(rid+'.lamp','顶灯与安装槽','equipment',L,True,None,rid)
 fixtures.append(rid+'.lamp')
 hei=4.109 if L.startswith('YP')else 3.409
 for j in range(max(1,round(w/3.6))):
    for a in range(max(1,round(d/3.53))):
        x=x0+w*(j+.5)/max(1,round(w/3.6));y=y0+d*(a+.5)/max(1,round(d/3.53))
        addbox(light,'alu',x,y,z+hei-.062,1.199,.179,.07)
        addbox(light,'cream',x,y,z+hei-.078,1.163,.144,.021)
 reg.room(rid,L,dict(office='教研室',meeting='研讨室',class_='课室',lecture='讲学厅',store='设备间').get(kind,'课室'),kind,'inferred',fixtures)
 reg.rooms[-1].update(local_bounds=list(rect),display_floor_z_m=z,layout_state='inferred',source_ids=['DESIGN'])
def bayline(L,z,key,extent,doors,towards_positive_y=True):
 # Doors face the circulation spine. Left and right limits are specified independently for each room.
 x0,y0,x1,y1=extent;direction=1 if towards_positive_y else -1
 front=y0 if direction==1 else y1
 cells=[]
 for j,(l,r,u,kind,grid)in enumerate(doors):
    x=u
    cells.append((x-x0 if direction==1 else x1-x,0.,1.379,2.43,'inner'))
    title=L+'.'+key+str(j+1)
    if j>0:inner(L,key+'.partition'+str(j),(l,y0),(l,y1),z,[])
    path(title+'.entry',L,[(x,front-t*direction,z)for t in [.81,.09,-.47]],.213,title)
    seminar(title,L,z,(l+.136,y0+.147,r-.144,y1-.141),kind,grid)
 span0=(x0,front);span1=(x1,front)
 inner(L,key+'.boundary',span0 if direction==1 else span1,span1 if direction==1 else span0,z,cells)
def teach394(j):
 z=altitude(394,j);L=floorid(394,j)
 reg.room(L+'.lobby',L,'门厅及横向走廊','circulation','inferred')
 if j==1:
    bayline(L,z,'northWest',(21.37,59.625,36.,68.761),[(21.37,36,33.35,'class',(6,10))])
    bayline(L,z,'northEast',(43.97,59.625,58.56,68.761),[(43.97,58.56,46.55,'class',(6,10))])
    for a,x in [('nw',36.),('ne',43.97)]:inner(L,a,(x,59.625),(x,68.70),z,[])
 elif j==2:
    bayline(L,z,'MB',(21.38,58.42,58.61,71.55),[(21.38,34.,28.89,'class',(8,9)),(34.,45.98,40,'class',(8,9)),(45.98,58.61,51.46,'class',(8,9))])
 else:
    bayline(L,z,'assembly',(21.38,58.56,58.61,71.55),[(21.38,28.01,23.06,'office',None),(28.01,51.91,32.73,'lecture',(10,18)),(51.91,58.61,55.29,'meeting',None)])
 for s,x in enumerate([26.928,53.14]):
    inner(L,'core'+str(s),(x,44.87),(x,54.14),z,[])
 left=[(26.928,37.16,28.047,'class',(7,8))]
 if j==3:left=[(26.928,32.14,29.11,'meeting',None),(32.14,37.16,34.18,'office',None)]
 bayline(L,z,'southWest',(26.928,44.87,37.16,54.06),left,False)
 right=[(42.37,53.14,43.524,'class',(7,9))]if j!=3 else [(42.37,53.14,47.57,'meeting',None)]
 bayline(L,z,'southEast',(42.37,44.87,53.14,54.06),right,False)
 for s,x in enumerate([37.16,42.37]):inner(L,'vest'+str(s),(x,44.87),(x,54.06),z,[])
 for k,x in enumerate([23.23,53.397]):
    # Return to a side passage beside each stair shaft before crossing the central hallway.
    outside=x-.947 if k==0 else x+4.335
    path(L+'.stairfoyer'+str(k),L,[(x+.798,47.16,z),(outside,47.16,z),(outside,55.81,z),(39.985,55.81,z)],.182)
 if j==1:
    path('mba.main',L,[(39.985,72.08,z),(39.985,68.17,z),(39.985,55.82,z),(39.985,44.32,z)])
def teach392(j):
 z=altitude(392,j);L=floorid(392,j)
 reg.room(L+'.east.circulation',L,'环廊与侧梯','circulation','inferred')
 if j==6:
    for n,(a,b)in enumerate(stairs(392,j)):
        add=part(L+'.tower'+str(n),'梯间防火器具及检修箱','equipment',L,True,None,L+'.east.circulation')
        addbox(add,'wine',a-.48,b+4.21,z+.541,.431,.26,.636)
    return
 # Lake-side rooms stop at the east-west passage on level one.
 bounds=[.245,7.884,16.894,21.775,29.547,37.226,44.52,54.59]
 h=[]
 for n,(low,high) in enumerate(zip(bounds,bounds[1:])):
    if n:inner(L,'lakebay'+str(n),(.247,low),(9.56,low),z,[])
    if j==1 and n==2:
        h.append((19.34,0.,3.,2.84,'open'));continue
    key=L+'.lake.'+str(n)
    yp=low+1.27
    h.append((yp,0.,1.31,2.563,'inner'))
    path(key+'.entry',L,[(x,yp,z)for x in [10.68,9.68,9.03]],.18,key)
    k='office'if n==2 else 'meeting'if n==6 or (j>=4 and n in [0,3,5]) else 'class'
    seminar(key,L,z,(.31,low+.147,9.405,high-.167),k)
 inner(L,'westpass',(9.56,0),(9.56,54.68),z,h)
 if j==1:
    path('linhu.main',L,[(14.6,-.413,z),(14.6,8.966,z),(11.21,8.966,z),(11.21,19.34,z),(-.324,19.34,z)])
    x0=17.05;inner(L,'gatehall',(x0,.25),(x0,7.421),z,[])
 else:
    x0=13.41;inner(L,'gatehall',(x0,.25),(x0,7.421),z,[])
 if j<=3:
    south=[(x0,26.,24.245,'class',None),(26.,35.35,27.38,'class',None),(35.35,43.5,36.73,'class',None),(43.5,53.58,45.28,'office',None)]
 else:south=[(x0,20.22,15.85,'office',None),(20.22,29.97,22.16,'class',None),(29.97,38.38,34.38,'office',None),(38.38,47.25,42.37,'meeting',None)]
 bayline(L,z,'south',(x0,.226,south[-1][1],7.415),south,False)
 inner(L,'turn.end',(13.62,10.051),(13.62,21.18),z,[(5.97,0,1.312,2.43,'inner')])
 inner(L,'turn.front',(13.62,10.051),(20.08,10.051),z,[])
 seminar(L+'.office',L,z,(13.83,10.213,19.89,21.1),'office')
 inner(L,'east.equipment',(39.514,21.75),(47.35,21.75),z,[(4.05,0,1.319,2.42,'inner')])
 seminar(L+'.equipment',L,z,(39.6,21.9,47.28,28.206),'store')
 path(L+'.eastward',L,[(11.2,9.,z),(41.54,9.,z),(41.54,13.89,z)],.18)
 path(L+'.westward',L,[(11.2,9.,z),(11.2,45.23,z),(14.9,45.23,z)],.18)
 if j<=3:
    # East teaching block behind the twin shallow galleries.
    inner(L,'east.chamber',(54.17,12.052),(54.17,27.12),z,[(2.42,0,1.844,2.41,'inner'),(12.46,0,1.844,2.41,'inner')])
    if j==1:
        inner(L,'vest.room',(54.17,16.),(74.37,16.),z,[(3.44,0,1.79,2.533,'inner')])
        seminar(L+'.auditorium',L,z,(54.35,16.23,74.336,27.14),'lecture',(8,15))
    else:seminar(L+'.auditorium',L,z,(54.35,12.18,74.336,27.14),'lecture',(10,15))
def interiors():
 for n,floors,fn in [(392,6,teach392),(394,3,teach394)]:
    for j in range(1,floors+1):fn(j)
if __name__=='__main__':
 build_shell();street();gutters();interiors()
 print(len(reg.rows),len(reg.rooms),len(paths))
