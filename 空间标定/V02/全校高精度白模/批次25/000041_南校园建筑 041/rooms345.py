"""Publishing office furniture and visitor route in the western display bay of 345."""
from math import pi,cos,sin
from fittings import desk,chair,shelf,task_light,sample_table,projector,discussion,table_mesh,strip,folio,basin,washroom,copier,equipment
from joinery import partition

def exhibition(d,r):
    z=d.z['L1']
    # Books are seated inside freestanding display islands. Thin side glazing and real stiles,
    # with a separate low deck and raised secondary tier accessible from the rear.
    for j,yy in enumerate([-2.036,2.108]):
        p=d.fixture(r,'table.case'+str(j),(-6.821,yy),pi if j==0 else 0,'exhibit')
        p.chamfer(-1.208,1.208,-.49,.49,z,z+.086,.038,'wood')
        p.chamfer(-1.151,1.151,-.455,.455,z+.086,z+.684,.034,'oak')
        for xx in (-.57,.57):
            p.center(xx,-.459,z+.124,1.108,.017,.513,'maple')
            p.center(xx,-.484,z+.569,.191,.034,.023,'brass')
        p.chamfer(-1.231,1.231,-.516,.516,z+.684,z+.73,.019,'wood')
        p.center(0,0,z+.73,2.388,.981,.028,'board')
        for xx in [-1.192,1.192]:
            p.center(xx,0,z+.759,.011,.885,.439,'glazing')
            for y in [-.477,.477]:p.center(xx,y,z+.731,.039,.039,.497,'brass')
            p.center(xx,0,z+1.198,.044,.964,.044,'wood')
        for y in [-.477,.477]:p.center(0,y,z+1.198,2.353,.044,.044,'wood')
        p.center(0,.201,z+.758,2.217,.443,.124,'maple')
        for i,x in enumerate([-.821,-.407,0,.407,.821]):
            folio(p,x,-.261,z+.758,'book'+str((i+j)%4+1),.272,.322,.047)
            folio(p,x,.209,z+.882,'book'+str((i+1+j)%4+1),.302,.345,.043)
            p.center(x,-.458,z+.758,.16,.053,.011,'brass')
            p.center(x,-.461,z+.769,.143,.037,.004,'paper')
        p.finish()
    for i,u in enumerate([-8.032,-5.748]):
        shelf(d,r,'new'+str(i),u,-4.105,pi,'books',2.052,.826)
        shelf(d,r,'special'+str(i),u,4.106,0,'books',2.042,.878)
    # A freestanding index terminal on the end wall.
    p=d.fixture(r,'index',(-9.014,-.017),pi*.5,'equipment')
    p.chamfer(-.291,.291,-.206,.206,z,z+.075,.036,'iron')
    p.center(0,.026,z+.075,.241,.129,.916,'zinc')
    p.center(0,.002,z+.944,.611,.124,.588,'iron')
    p.center(0,-.067,z+.98,.552,.016,.524,'screen')
    p.center(0,-.058,z+.866,.452,.312,.036,'steel')
    p.center(0,-.151,z+.902,.264,.092,.031,'dark')
    p.finish()
    for i,v in enumerate([-2.436,0,2.436]):strip(d,r,'track'+str(i),-6.914,v)
    d.path('book_visitors','L1',[(-3.615,0,z),(-4.545,0,z),(-6.476,0,z),(-8.255,0,z),
             (-8.572,.426,z),(-8.572,3.127,z),(-6.57,3.127,z)],.25)

def editorial(d):
    x=d.x-d.t;y=d.y-d.t
    def rear(lv,a0,doors):
        b=1.124
        partition(d,'rear',lv,(a0,1.116),(b,1.116),
            [(u-(a0+b)*.5,w,1,glass) for u,w,glass in doors])
        partition(d,'vestibule',lv,(1.059,1.181),(1.059,y))
    def south(lv,key,a,b,doors):
        partition(d,key,lv,(a,-.997),(b,-.997),[(u-(a+b)*.5,w,-1,g) for u,w,g in doors])
    def wall(lv,key,u):partition(d,key,lv,(u,-y),(u,-1.062))
    def room(lv,key,name,use,left,right,north,door):
        r=d.room(lv,key,name,use,[left,1.181 if north else -y,right,y if north else -1.062],[door,1.116 if north else -.997])
        z=d.z[lv];sign=1 if north else -1
        start=1.835 if lv=='L1' else 2.634
        d.path('visit.'+r,lv,[(start,-.115,z),(door,-.115,z),(door,sign*.563,z),(door,sign*1.388,z),(door,sign*1.855,z)])
        for j,pt in enumerate([(left+right)*.5] if right-left<4.7 else [left+1.365,right-1.365]):
            strip(d,r,'light'+str(j),pt,2.837 if north else -2.692)
        return r
    def west(lv,key,title,use,a):
        partition(d,'west_end',lv,(a,-y),(a,y),[(0,1.398 if lv=='L1' else 1.132,1,True)])
        r=d.room(lv,key,title,use,[-x,-y,a-.065,y],[a,0])
        z=d.z[lv]
        d.path('visit.'+r,lv,[(1.835 if lv=='L1' else 2.634,-.115,z),(a+.39,0,z),(a-.256,0,z),(a-.957,0,z)])
        return r
    for lv in d.z:
        for i,u in enumerate([-3.31,.111,3.96,7.705]):strip(d,lv+'.hall','corridor'+str(i),u,.026)
        strip(d,lv+'.hall','vestibule',2.633,2.673,pi/2)
    # Basement. Natural light from the west for reading, almost blind east for moisture control.
    a=west('B1','read','西端样书检阅','reading',-5.772)
    for i,v in enumerate([-2.386,2.338]):
        desk(d,a,'reader'+str(i),-8.681,v,pi*.5,'read',1.738)
        shelf(d,a,'issues'+str(i),-6.209,v,-pi*.5,'books',2.961)
        strip(d,a,'light'+str(i),-7.656,v)
    rear('B1',-5.707,[(-2.627,1.292,False)])
    south('B1','store',-5.707,x,[(-1.67,1.238,False),(3.312,1.259,False),(7.831,1.18,False)])
    wall('B1','packing',.577);wall('B1','plant',6.624)
    b=room('B1','editions','库存书样与存档','archive',-5.707,.994,True,-2.627)
    for j,u in enumerate([-4.553,-2.391,-.231]):
        shelf(d,b,'stock'+str(j),u,4.088,0,'archive',1.935,.963)
    shelf(d,b,'docsW',-5.363,2.532,pi/2,'archive',2.023)
    shelf(d,b,'docsE',.688,2.542,-pi/2,'archive',2.064)
    c=room('B1','pack','分拣与样书装箱','packing',-5.707,.512,False,-1.67)
    sample_table(d,c,'sample',-3.557,-2.661)
    shelf(d,c,'packA',.164,-2.841,-pi/2,'stock',2.675)
    shelf(d,c,'packB',-5.368,-2.821,pi/2,'stock',2.585)
    e=room('B1','supply','包装耗材','storage',.642,6.559,False,3.312)
    for i,u in enumerate((1.654,3.626,5.598)):
        shelf(d,e,'box'+str(i),u,-4.072,pi,'stock',1.799)
    shelf(d,e,'mail',.98,-2.375,pi/2,'archive',1.862)
    shelf(d,e,'tape',6.223,-2.372,-pi/2,'stock',1.868)
    f=room('B1','service','除湿与检修','utilities',6.689,x,False,7.831)
    equipment(d,f,'air_A',7.379,-4.073,pi)
    equipment(d,f,'air_B',8.69,-4.073,pi)
    shelf(d,f,'parts',9.11,-2.174,-pi*.5,'stock',1.807,1.421)
    # The west bay is uninterrupted on the public floor and can be reached through its transverse door.
    a=west('L1','display','编辑出版样书展示','display',-4.18);exhibition(d,a)
    rear('L1',-4.115,[(-1.93,1.234,True)])
    for u in [.606,3.171]:wall('L1','foyer'+str(u),u)
    wall('L1','east',6.659)
    south('L1','reception',-4.115,.671,[(-.839,1.147,True)])
    south('L1','service',3.106,x,[(4.839,1.145,True),(8.053,1.126,False)])
    b=room('L1','reception','读者和来稿接洽','reception',-4.115,.541,False,-.839)
    desk(d,b,'frontdesk',-3.51,-2.725,pi/2,'edit',1.787)
    for i,u in enumerate((-.934,-.13)):chair(d,b,'visitor'+str(i),u,-3.622,0,False)
    shelf(d,b,'guides',.273,-2.11,-pi/2,'books',1.474,1.378)
    c=room('L1','market','市场资料与选样','selection',-4.115,.994,True,-1.93)
    desk(d,c,'sales',-3.056,3.787,0,'edit',1.631)
    sample_table(d,c,'curation',-.477,3.194)
    shelf(d,c,'registers',-.319,1.541,pi,'archive',1.78,1.331)
    e=room('L1','publicity','合作联络','business',3.236,6.594,False,4.839)
    desk(d,e,'coordinator',4.709,-3.763,pi)
    shelf(d,e,'file',6.247,-2.35,-pi*.5,'archive',1.987)
    f=room('L1','wash','盥洗间','washroom',6.724,x,False,8.053)
    washroom(d,f,'stall',7.51,-4.06,pi);basin(d,f,'tap',9.188,-2.211,-pi*.5)
    q=d.fixture(f,'privacy')
    q.block(8.137,8.207,-y+.024,-2.855,d.z['L1'],d.z['L1']+1.935,'board')
    q.finish()
    # Upper offices. The west room combines a compact editorial table and a cataloguing bench.
    k=west('L2','acquisition','选题策划','editorial',-5.772)
    discussion(d,k,'proposal',-7.638,2.27,2.595,3)
    desk(d,k,'chief',-8.494,-2.638,pi*.5,'edit')
    shelf(d,k,'list',-6.218,-2.597,-pi*.5,'books',2.688)
    strip(d,k,'lamp_N',-7.68,2.182);strip(d,k,'lamp_S',-7.68,-2.363)
    rear('L2',-5.707,[(-3.691,1.212,True),(-.371,1.105,True)])
    partition(d,'editions','L2',(-1.882,1.181),(-1.882,y))
    south('L2','units',-5.707,x,[(-3.877,1.114,True),(.884,1.206,True),(4.952,1.13,True),(8.169,1.069,False)])
    for j,u in enumerate([-2.394,3.247,6.646]):wall('L2','short.'+str(j),u)
    k=room('L2','issue','发行办公室','distribution',-5.707,-1.947,True,-3.691)
    for j,u in enumerate([-4.831,-2.968]):desk(d,k,'agent'+str(j),u,3.764,0,'edit',1.529)
    l=room('L2','copy','合作与版权','rights',-1.817,.994,True,-.371)
    desk(d,l,'reviewer',-.342,3.781,kind='read')
    n=room('L2','style','封面设计','design',-5.707,-2.459,False,-3.877)
    desk(d,n,'cover',-4.537,-3.8,pi,'art',1.863)
    shelf(d,n,'colours',-2.753,-2.626,-pi*.5,'books',2.498,1.239)
    o=room('L2','layout','版式复核','layout',-2.329,3.182,False,.884)
    desk(d,o,'design_A',-1.15,-3.808,pi,'art',1.8)
    desk(d,o,'design_B',1.258,-3.808,pi,'art',1.8)
    shelf(d,o,'proofs',-1.224,-1.386,0,'archive',1.89,1.354)
    p=room('L2','print','文印与输出','print',3.312,6.581,False,4.952)
    copier(d,p,'office',4.081,-3.476,pi)
    shelf(d,p,'paper',6.217,-2.788,-pi/2,'stock',2.735)
    q=room('L2','series','出版丛书资料','reference',6.711,x,False,8.169)
    for j,u in enumerate([6.987,9.176]):shelf(d,q,'issues'+str(j),u,-2.776,pi/2 if j==0 else -pi/2,'books',2.803)
