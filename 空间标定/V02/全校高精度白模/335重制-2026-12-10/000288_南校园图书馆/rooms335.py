from objects335 import *
from wings335 import STAIRS,CORE
import reading335
def lobbies(quick):
    w=room('L1-WEST','L1','西门大厅、预约书柜和自助借还','service','P1 ACTION W26b WEST22')
    assign(w,10.7,W);g=fixture(w,'RESERVATION-LOCKERS','equipment')
    cabinet(g,7.10,26.59,F,4.45,2.07,9,5)
    for j in range(4):kiosk(g,6.08+1.21*j,23.47,F)
    g=fixture(w,'GATES','equipment')
    for v in [14.6,15.9,17.20,19.50,20.80,22.10]:
        g.block(7.73,v,F,1.14,.224,.88,STONE);g.block(7.73,v,F+.88,1.165,.236,.072,METAL)
        g.block(7.34,v,F+.952,.212,.169,.027,GLAZE)
        g.block(7.86,v,F+.96,.68,.034,.244,GLASS)
    for v in [W-2.24,W+2.26]:
        g.block(3.05,v,F,.41,.535,.074,METAL);g.cyl(3.05,v,F+.073,.038,.64,METAL)
        g.block(3.05,v,F+.71,.081,.614,.813,WOOD);g.block(3.0,v,F+.765,.024,.539,.704,PAPER)
    s=room('L1-DESK','L1','绿庭西总服务台 4 号','service','P1 ACTION')
    g=fixture(s,'BOOK-RETURN');assign(s,17.4,36)
    g.box(19.25,29.7,F,20.15,43.48,F+.97,WOOD);g.box(19.165,29.64,F+.97,20.25,43.55,F+1.037,TRIM)
    for v in [30.18,43.04]:counter(g,21.38,v,F,2.69)
    for v in [32.3,35.24,38.3,41.1]:
        terminal(g,19.68,v,F+1.037);chair(g,20.96,v,F)
        g.block(19.23,v,F+.37,.051,2.71,.51,STONE)
    e=room('L1-EAST','L1','东门电子阅览服务台 6 号与复印','service','P1 ACTION E21 EASTREAD')
    assign(e,69.7,A);g=fixture(e,'COPYING-AND-ACCESS','equipment')
    for v in [A-3.44,A-2.35,A-1.18,A+1.17,A+2.32,A+3.44]:
        g.block(69.22,v,F,.92,.187,.89,WALL);g.block(69.22,v,F+.89,.962,.2,.059,IRON)
        g.block(69.37,v,F+.95,.165,.135,.043,GLAZE)
    for u in [68.77,70.12,71.47]:printer(g,u,74.08,F)
    counter(g,61.68,70.84,F,5.56)
    for u in [60.4,62.86]:terminal(g,u,70.83,F+1.019);chair(g,u,71.88,F,-1)
    for v in [A-1.08,A+1.99]:
        g.block(75.11,v,F,.54,.49,.062,METAL);g.cyl(75.11,v,F+.062,.042,.50,METAL)
        g.block(75.11,v,F+.562,.076,.577,.83,WOOD);g.block(75.159,v,F+.606,.023,.51,.741,PAPER)
    # Doors and lamps are set behind the masonry piers. At front one can see the actual gallery through the screen.
    gl=room('L1-LOGGIA','L1','东门两侧廊阅览席','reading','E21');assign(gl,75.4,73.92)
    g=fixture(gl,'OUTSIDE-TABLES')
    for v in [59.34,62.29,74.55,77.56,80.61]:
        table(g,77.11,v,F,2.27,.845)
        for x in [76.56,77.62]:
            chair(g,x,v-.734,F,1);chair(g,x,v+.75,F,-1)
    e=room('L1-E-READ','L1','东大厅电子阅览及专题书架','reading','P1 EASTREAD PANORAMA')
    assign(e,49.76,67.61);g=fixture(e,'PC-BENCHES')
    for x in [45.7,51.5,57.09]:
        for y in [56.65,60.35,64.09,73.75,78.1]:reading335.tables(g,x,y,F,4,True)
    for y in [77.8,79.95]:shelf(g,(60.15,y),(70.85,y),F,1.71,.51,5,both=True)
    p=room('L1-REFERENCE','L1','参考工具书与新中国研究文献','reading','P1 BOOK PANORAMA')
    assign(p,45.5,117.72);g=fixture(p,'TABLES')
    for x in [15.1,20.4,25.65,34.9,40.4,46.7,51.8]:
        for v in [114.85,119.3,127.85,132.38]:
            if x>49 and v<128:continue
            reading335.tables(g,x,v,F,3,False)
    sg=fixture(p,'LOW-STACKS')
    for v in [116.94,122.12,130.12,135.7]:
        for x in [12.9,21.05,33.28,43.26]:shelf(sg,(x,v),(x+5.95,v),F,1.28,.51,4,both=True)
    row=room('L1-SUBJECT','L1','学科咨询、检索与查新','office','P1 ACTION')
    assign(row,48.7,93);g=fixture(row,'ENQUIRY')
    for v in [86,90,94,98,102]:
        for u in [42.71,53.2]:deskline(g,u,v,F,3,True,False,True)
    g0=room('L1-ATR','L1','临庭展廊与阅览联系廊','exhibit','COURT P1')
    assign(g0,28.4,56);g=fixture(g0,'DISPLAY')
    for u in [26.54,30.11,33.68,37.25,40.82]:display(g,u,50.10,F,2.61,.88)
    gl=Mesh('L1-COURT-GLASS-CANOPY','canopy','COURT P1',level='L1')
    for i in range(13):
        a=24.5+i*1.46
        gl.sheet([(a,47.34,F+3.72),(a+1.46,47.34,F+3.72),(a+1.46,45.22,F+3.21),(a,45.22,F+3.21)],.029,GLASS)
        gl.beam((a,47.54,F+3.75),(a,45.12,F+3.19),.071,.092,METAL)
        if i%3==0:gl.block(a,45.22,F-2.17,.096,.098,5.36,METAL)
    gl.box(24.47,45.14,F+3.14,43.48,45.27,F+3.25,METAL)
    r=room('L1-INTERLOAN','L1','校区互借办公室','office','P1');assign(r,6.64,7.71)
    partition(r,(4.03,8.68),(9.32,8.68),2.55,-1);g=fixture(r,'FILING')
    cabinet(g,6.86,1.13,F,3.86,2.35,6,2,True)
    for v in [3.45,5.82]:table(g,6.55,v,F,2.4,.89,True);terminal(g,6.54,v,F+.768);chair(g,6.4,v-.78,F)
    target('interior',(41.06,68.1,F+1.63),(53.3,62,F+1.18),23,inside=True)
    target('west_lobby',(4.38,W+.16,F+1.6),(15.6,20.5,F+1.23),22,inside=True)
    target('east_lobby',(73.34,A-.33,F+1.61),(61.86,70.77,F+1.33),23,inside=True)
    target('reservations',(12.4,20.88,F+1.58),(6.9,25,F+1.07),28,inside=True)
    target('service',(13.5,27.83,F+1.61),(19.68,36,F+1.16),27,inside=True)
    target('reference_reading',(31.02,116.7,F+1.53),(41.2,128.3,F+1.35),25,inside=True)
    target('court_corridor',(26.2,53.58,F+1.61),(39.9,48.1,F+1.3),25,inside=True)
    target('reading_panorama_west',(53.15,68.74,F+1.62),(42.35,70.85,F+1.86),21,inside=True)
    reading335.details()
def make(quick):
    lobbies(quick)
    for key,route in bands.items():path('APPROACH-'+key,'L1',route,.246)
    import scholar335
    scholar335.make()
    if not quick:
        import suites335,network335
        suites335.make();network335.make()

