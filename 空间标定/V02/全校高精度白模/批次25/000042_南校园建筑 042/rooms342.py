"""Room plan drawn around the former third dormitory's short axial entrance and broad office wings."""
from math import pi
from joinery import partition
from fittings import (strip,desk,chair,sample_table,wall_screen,projector,discussion,washroom,basin,
                      equipment,shelf,copier)

def program(d):
    x=d.x-d.t;y=d.y-d.t
    # Positive Y is north. The side walls leave a clear passage for the half-turn stair.
    def longwall(lv,key,left,right,north,doors):
        yo=.915 if north else -.965
        partition(d,key,lv,(left,yo),(right,yo),[(c-(left+right)*.5,w,1 if north else -1,glass)
                 for c,w,glass in doors])
    def divide(lv,key,u,north):
        ys=.98 if north else -y
        partition(d,key,lv,(u,ys),(u,y if north else -1.03))
    def room(lv,code,title,use,north,a,b,j):
        yl,yh=(.98,y) if north else (-y,-1.03)
        r=d.room(lv,code,title,use,[a,yl,b,yh],[j,.915 if north else -.965])
        z=d.z[lv];s=1 if north else -1
        base=-.753 if lv!='L1' else 0
        if lv=='B1':base=-.733
        if lv=='L2':base=.733
        path=[(base,0,z),(j,0,z),(j,.61*s,z),(j,1.348*s,z),(j,1.98*s,z)]
        d.path('to_'+r,lv,path)
        for i,u in enumerate([(a+b)*.5] if b-a<4.6 else [a+(b-a)*.27,b-(b-a)*.27]):
            strip(d,r,'strip'+str(i),u,(yl+yh)*.5)
        return r
    # B1. Dry manuscript storage on the west, sorting and a small service workshop on the east.
    longwall('B1','vault',-x,x,False,[(-3.04,1.296,False),(2.99,1.278,False)])
    divide('B1','vault.split',-.681,False)
    longwall('B1','northwest',-x,-1.54,True,[(-3.68,1.247,True)])
    longwall('B1','northeast',1.54,x,True,[(3.403,1.156,False),(7.51,1.107,False)])
    divide('B1','plant',5.877,True)
    a=room('B1','A','旧稿归档间','archive',False,-x,-.746,-3.04)
    for i,u in enumerate([-8.345,-6.26,-4.175,-2.09]):
        shelf(d,a,'archive'+str(i),u,-4.305,pi,'archive',1.862)
    for i,u in enumerate([-8.456,-6.696,-4.936]):
        shelf(d,a,'index'+str(i),u,-1.357,0,'archive',1.582,1.697)
    shelf(d,a,'endcase',-1.075,-2.443,-pi*.5,'archive',1.669)
    b=room('B1','B','校样存放间','archive',False,-.616,x,2.99)
    for i,u in enumerate([.581,2.61,4.639,6.668,8.697]):
        shelf(d,b,'sample'+str(i),u,-4.315,pi,'stock',1.675)
    for i,u in enumerate([4.947,6.731,8.515]):
        shelf(d,b,'high'+str(i),u,-1.351,0,'archive',1.662)
    sample_table(d,b,'bind',.69,-2.375,pi/2)
    c=room('B1','C','旧稿翻检室','records',True,-x,-1.54,-3.68)
    desk(d,c,'view1',-7.894,3.951,kind='read')
    desk(d,c,'view2',-5.565,3.951,kind='read')
    shelf(d,c,'carton',-2.719,4.311,0,'archive',1.879)
    for i,u in enumerate([-8.231,-6.23]):shelf(d,c,'case'+str(i),u,1.316,pi,'archive',1.831,1.581)
    e=room('B1','D','装帧耗材','supplies',True,1.54,5.812,3.403)
    shelf(d,e,'stockA',2.811,4.292,0,'stock',1.949)
    shelf(d,e,'stockB',4.785,4.292,0,'stock',1.747)
    shelf(d,e,'stockC',5.456,2.323,-pi*.5,'stock',1.859)
    f=room('B1','E','维保与除湿','utilities',True,5.942,x,7.51)
    for i,u in enumerate([6.835,8.336]):equipment(d,f,'dryer'+str(i),u,y-.356)
    shelf(d,f,'tools',x-.338,2.451,-pi*.5,'stock',1.692,1.676)
    # L1. Distinct entry returns with glass-panelled doors to the two front rooms.
    for j,u in enumerate([-1.30,1.30]):divide('L1','foyer'+str(j),u,False)
    longwall('L1','sample',-x,-1.235,False,[(-3.265,1.247,True)])
    longwall('L1','proof',1.235,x,False,[(7.78,1.26,True)])
    longwall('L1','northwest',-x,-1.54,True,[(-7.63,1.114,False),(-3.479,1.14,True)])
    longwall('L1','northeast',1.54,x,True,[(3.207,1.227,True)])
    divide('L1','service',-5.668,True)
    r=room('L1','F','样书接洽','sample_display',False,-x,-1.365,-3.265)
    sample_table(d,r,'display',-5.386,-2.804)
    desk(d,r,'reception',-8.074,-2.808,-pi/2,'edit',1.68)
    for i,u in enumerate((-8.197,-6.207,-4.229)):shelf(d,r,'shelf'+str(i),u,-4.347,pi,'books',1.763,1.298)
    shelf(d,r,'review',-1.646,-2.822,-pi*.5,'books',2.19,1.861)
    g=room('L1','G','打样与核色','proofing',False,1.365,x,7.78)
    sample_table(d,g,'colourproof',4.832,-2.972,proof=True)
    desk(d,g,'operator',2.519,-3.996,pi,'art',1.787)
    copier(d,g,'printer',8.873,-3.426,-pi/2)
    shelf(d,g,'samples',4.597,-1.341,0,'stock',1.78)
    shelf(d,g,'proofcopies',6.657,-4.357,pi,'books',1.681,1.179)
    h=room('L1','H','盥洗间','washroom',True,-x,-5.733,-7.63)
    washroom(d,h,'stall',-8.695,y-.365)
    basin(d,h,'wash',-6.006,2.782,-pi/2)
    part=d.fixture(h,'divider')
    part.block(-8.002,-7.912,2.765,y,d.z['L1'],d.z['L1']+2.115,'board')
    part.block(-9.612,-9.191,2.765,2.85,d.z['L1'],d.z['L1']+2.115,'board')
    part.block(-9.189,-9.135,2.864,4.024,d.z['L1']+.058,d.z['L1']+2.064,'board')
    part.finish()
    i=room('L1','I','书目编排','cataloguing',True,-5.603,-1.54,-3.479)
    desk(d,i,'catalog',-4.77,3.946,kind='edit')
    shelf(d,i,'catalogs',-2.681,4.324,0,'books',1.691)
    shelf(d,i,'cards',-5.29,1.989,pi/2,'archive',1.363,1.291)
    j=room('L1','J','资料录入','digitisation',True,1.54,x,3.207)
    for idx,u in enumerate((4.685,6.339,8.022)):desk(d,j,'data'+str(idx),u,3.97,kind='edit',w=1.541)
    copier(d,j,'scan',2.104,3.678,pi/2)
    for idx,u in enumerate((5.298,7.402)):shelf(d,j,'data_case'+str(idx),u,1.288,pi,'archive',1.905,1.543)
    # L2. A central bay above the ground-floor entrance stores small reference editions.
    for j,u in enumerate((-1.421,1.421)):divide('L2','ref.'+str(j),u,False)
    longwall('L2','southern',-x,x,False,[(-3.806,1.183,True),(0,1.093,True),(3.16,1.221,True),(7.204,1.11,True)])
    divide('L2','art.ref',5.766,False)
    longwall('L2','review',-x,-1.54,True,[(-4.418,1.202,True)])
    longwall('L2','board',1.54,x,True,[(3.28,1.188,True)])
    k=room('L2','K','编辑工作室','editorial',False,-x,-1.486,-3.806)
    for idx,u in enumerate((-8.416,-6.506,-4.596,-2.686)):desk(d,k,'writer'+str(idx),u,-3.921,pi,'edit')
    for idx,u in enumerate((-8.171,-6.146)):shelf(d,k,'ref'+str(idx),u,-1.307,0,'books',1.822)
    k=room('L2','L','工具书间','reference',False,-1.356,1.356,0)
    for idx,u in enumerate((-1.069,1.069)):shelf(d,k,'ref'+str(idx),u,-3.272,-pi*.5 if u>0 else pi*.5,'books',2.317)
    m=room('L2','M','美术排版','layout',False,1.486,5.701,3.16)
    desk(d,m,'cover',2.641,-3.961,pi,'art',1.836)
    desk(d,m,'layout',4.624,-3.961,pi,'art',1.836)
    shelf(d,m,'swatch',4.792,-1.329,0,'books',1.46,1.31)
    n=room('L2','N','文印资料','copying',False,5.831,x,7.204)
    copier(d,n,'print',6.424,-3.642,pi/2)
    shelf(d,n,'copies',8.07,-4.31,pi,'archive',1.856)
    shelf(d,n,'drawers',9.261,-2.393,-pi/2,'stock',1.625,1.336)
    o=room('L2','O','文稿审校','review',True,-x,-1.54,-4.418)
    for idx,u in enumerate((-8.328,-6.311,-4.294,-2.392)):
        desk(d,o,'read'+str(idx),u,3.968,kind='read',w=1.392)
    shelf(d,o,'files',-7.296,1.311,pi,'archive',2.694,1.46)
    p=room('L2','P','选题会','meeting',True,1.54,x,3.28)
    discussion(d,p,'board',5.882,2.806)
    wall_screen(d,p,'presentation',1.5705,3.082,pi/2,2.09)
    projector(d,p,'projector',4.809,3.161,-pi/2)
    shelf(d,p,'minutes',9.316,2.82,-pi*.5,'books',2.015,1.274)
