"""The 335 floor schedule. All bounds are tied to the local courtyard, connecting wing and stair cores."""
from objects335 import *
from wings335 import KS
def basic(rid,name,kind,source,x,y,level=None,bounds=None):
    l=level or rid.split('-')[0]
    room(rid,l,name,kind,source,bounds=bounds);assign(rid,x,y)
    return fixture(rid,'CONTENTS')
def offices(rid,box0,z,layout='work'):
    a,b,c,d=box0;g=fixture(rid,'FITOUT')
    if layout=='meeting':
        table(g,(a+c)*.5,(b+d)*.5,z,c-a-3.2,1.65)
        for x in np.arange(a+1.95,c-1.68,.83):
            for s in [-1,1]:chair(g,x,(b+d)*.5+s*1.26,z,-s,True)
        g.block((a+c)/2,b+.27,z+1.12,3.31,.116,1.82,IRON);g.block((a+c)/2,b+.34,z+1.21,3.11,.024,1.632,GLAZE)
        return
    if layout=='wc':hygiene(g,a+1.27,d-.85,z,3);return
    for y0 in np.arange(b+1.55,d-1.55,3.32):
        for x in np.arange(a+1.85,c-1.10,3.64):
            table(g,x,y0,z,2.10,.94,True);chair(g,x,y0-.802,z,1,True)
            if layout=='digital':
                g.block(x,y0,z+.77,1.4,.75,.105,METAL)
                g.block(x,y0,z+.876,1.31,.685,.03,GLASS)
                for s in [-1,1]:g.block(x+s*.61,y0+.22,z+.97,.035,.037,.67,METAL)
                g.block(x,y0+.22,z+1.64,1.34,.072,.078,IRON)
                g.block(x,y0+.22,z+1.55,.18,.182,.11,BOOK)
            else:
                terminal(g,x-.25,y0+.05,z+.768);folio(g,x+.60,y0,z+.768)
    cabinet(g,c-1.47,d-.53,z,2.13,2.05,4,2,True)
def south():
    # South side, read from the courtyard toward the windows. Each shopfront has its own real door.
    rows={
      'L1':[(26.10,40.8,'ACQ','资源建设 · 采访','work'),(40.8,56.8,'CATALOG','编目与交换','work'),(56.8,70.32,'PROCESS','书刊加工及交接','work')],
      'L2':[(26.10,39.1,'MEET','图书馆大会议室','meeting'),(39.1,44.9,'ADMIN','图书馆办公室','work'),(44.9,51.0,'FILES','业务档案','work'),(51,57.56,'OA','管理事务室','work'),(57.56,64.02,'LIAISON','馆务联络','work'),(64.02,70.32,'STAFF','办公室','work')],
      'L3':[(26.10,46.5,'REPAIR','国家级古籍修复中心 · 纸本修复','dry'),(46.5,54.9,'WET','修复水洗工间','wet'),(54.9,62.48,'BIND','装帧与修复材料室','bind'),(62.48,70.32,'LAB','西文检验与数字辅助','digital')],
      'L4':[(26.10,48.25,'TAIWAN','台湾文献阅览室','read'),(48.25,62.20,'HK','港澳台书刊储藏','archive'),(62.2,70.32,'INDEX','文献检索及交接','work')]}
    for level,row in rows.items():
        z=Z[level];no=int(level[-1]);source='P'+str(no)
        for j,(a,c,tag,name,layout) in enumerate(row):
            rid=level+'-'+tag;bb=(a,9.64,c,21.52)
            src=source+(' WORK' if no==3 else '')
            room(rid,level,name,'laboratory' if no==3 else ('reading' if no==4 else 'office'),src,bounds=bb)
            walls(rid+'-SIDE',[(a,9.57),(a,21.52)],level,src+' DESIGN')
            dist0=(c-a)*.41 if c-a>8 else 1.59
            x,y=partition(rid,(a,21.52),(c,21.52),dist0,-1,1.51)
            assign(rid,x,20.68)
            if layout in ['meeting','work','digital']:offices(rid,bb,z,layout);continue
            g=fixture(rid,'WORKSTATIONS')
            if layout=='dry':
                for u in [28.25,31.72,35.19,38.66,42.13,45.17]:
                    for v in [11.42,15.65]:
                        table(g,u,v,z,2.42,1.44,True);chair(g,u-.12,v+1.083,z,-1,True)
                        g.block(u,v,z+.768,1.31,.745,.036,STONE);folio(g,u-.47,v,z+.805)
                        g.cyl(u+.75,v-.484,z+.768,.103,.033,METAL,12)
                        g.rod((u+.75,v-.484,z+.801),(u+.74,v-.33,z+1.24),.019,METAL,8)
                        g.rod((u+.74,v-.33,z+1.24),(u+.48,v-.15,z+1.29),.021,METAL,8)
                        g.block(u+.48,v-.11,z+1.26,.466,.115,.058,TRIM)
                        g.cyl(u-1.29,v+.36,z,.128,.308,BOOK,12,.16)
                for u in [28.57,32.4,42.6,45.03]:cabinet(g,u,20.95,z,2.03,2.1,4,2,True)
            elif layout=='wet':
                x=50.47;y=11.19
                g.block(x,y,z,6.69,.95,.14,METAL);g.block(x,y,z+.14,6.92,1.07,.582,WOOD)
                g.block(x,y-.464,z+.72,7,.193,.171,STONE);g.block(x,y+.464,z+.72,7,.193,.171,STONE)
                for u in [47.08,50.21,53.825]:g.block(u,y,z+.72,.235,.786,.171,STONE)
                for u in [48.65,52.02]:
                    g.block(u,y,z+.72,2.86,.76,.041,METAL)
                    g.cyl(u,y-.442,z+.89,.04,.394,IRON);g.rod((u,y-.442,z+1.28),(u,y+.04,z+1.28),.037,IRON)
                    g.cyl(u,y+.04,z+1.18,.035,.11,IRON)
                g.block(x,10.49,z+1.26,5.71,.103,1.04,STONE)
                for j in range(21):
                    u=x-2.57+j*.254;h0=.21+.061*(j%4)
                    g.block(u,10.582,z+2.13-h0,.033,.048,h0,WOOD)
                    g.block(u,10.582,z+2.056-h0,.088,.066,.098,METAL)
                    g.block(u,10.583,z+1.98-h0,.113,.07,.102,BOOK)
                for u in [48.4,52.9]:table(g,u,16.72,z,2.62,1.33,True)
                cabinet(g,53.22,20.93,z,2.59,2.25,4,3)
            elif layout=='bind':
                for u in [56.4,59.66]:shelf(g,(u,10.21),(u,15.83),z,2.145,.5,6,both=True)
                table(g,58.12,18.36,z,3.02,1.40);folio(g,58,18.2,z+.768)
            elif layout=='archive':
                for u in np.arange(49.7,61.8,1.66):shelf(g,(u,10.58),(u,18.64),z,2.064,.513,6,both=True)
            else:
                for u in [29.48,34.43,39.4,44.28]:
                    for v in [12.26,16.41]:deskline(g,u,v,z,3,False,True,True)
                for x in [28,39]:shelf(g,(x,19.04),(x+6,19.04),z,1.47,.50,4,both=True)
        walls(level+'-SOUTH-END',[(70.32,9.57),(70.32,21.53)],level)
    target('repair',(26.95,18.40,Z['L3']+1.59),(39.25,11.47,Z['L3']+1.07),23,inside=True)
    target('repair_bench',(30.11,13.92,Z['L3']+1.62),(32.04,11.46,Z['L3']+.82),23,inside=True)
    target('repair_wet',(49.87,14.13,Z['L3']+1.65),(50.43,10.89,Z['L3']+1.28),20,inside=True)
    target('meeting',(28.02,19.04,Z['L2']+1.56),(34.,13.,Z['L2']+1.18),24,inside=True)
def eastern():
    # Public guide's east stair, toilets, administration and study service locations.
    for i in range(1,5):
        l='L'+str(i);z=Z[l];src='P'+str(i)
        for j,(a,b,n,lay) in enumerate([
                 (31.,39.14,['饮水及卫生间','卫生间','卫生间','卫生间'][i-1],'wc'),
                 (39.14,52.73,['资源建设部','信息技术部','徽州文书工作室','特藏数字化实验室'][i-1],'digital' if i in (3,4) else 'work')]):
            rid=l+'-EAST-'+str(j+1)
            room(rid,l,n,'facility' if j==0 else 'office',src,bounds=[65.43,a,75.,b]);assign(rid,66.50,a+2.08)
            partition(rid,(65.43,a),(65.43,b),2.08,-1)
            walls(rid+'-SOUTH',[(65.43,a),(75.12,a)],l)
            offices(rid,(65.43,a,75.,b),z,lay)
        walls(l+'-E-END',[(65.43,52.73),(75.12,52.73)],l)
        rid=l+'-REAR'
        room(rid,l,['学科服务与查新资料室','数字资源组、CALIS 与学位论文提交','特藏部数字化组','特藏部办公室'][i-1],'office',src,bounds=[60.09,83.62,73.18,97.94])
        walls(rid+'-ENCLOSE',[(60.09,83.62),(60.09,98.0)],l)
        partition(rid,(60.09,83.62),(73.19,83.62),3.68,1)
        assign(rid,63.77,84.59)
        offices(rid,(60.09,84.79,73.18,97.94),z,'digital' if i==3 else 'work')
        for n,a,b in [('NORTH-WC',112.05,119.72),('NORTH-UTILITY',119.72,125.84)]:
            rid=l+'-'+n;room(rid,l,'北翼卫生间' if n=='NORTH-WC' else '北侧后勤间','facility',src+' DESIGN','inferred',bounds=[57.95,a,62.76,b])
            walls(rid+'-SOUTH',[(57.95,a),(62.86,a)],l)
            partition(rid,(57.95,a),(57.95,b),1.86,-1,1.37)
            assign(rid,58.98,a+1.86)
            if n=='NORTH-WC':offices(rid,(57.95,a,62.80,b),z,'wc')
            else:
                g=fixture(rid,'SUPPLY');cabinet(g,60.82,b-.62,z,2.76,2.06,4,2)
                g.block(62.,a+1.38,z,1.,1.48,2.18,STONE)
        walls(l+'-NORTH-END',[(57.95,125.84),(62.82,125.84)],l)
    for i in [2,3,4]:
        l='L'+str(i);z=Z[l];src='P'+str(i)
        rid=l+'-PUBLIC'
        g=basic(rid,['现期报纸中庭阅览','流通办公室和学科服务窗口','特藏咨询、影印古籍'][i-2],'reading',src+' ACTION',48.66,67.66)
        for x in [44.82,51.15,57.53]:
            for y in [57.24,61.71,65.76,74.08,78.1]:
                deskline(g,x,y,z,3,i==3,True,True)
        counter(g,64.12,71.73,z,5.16);terminal(g,64.5,71.73,z+1.02)
        for x in [65.1,68.7]:
            shelf(g,(x,76.21),(x,80.95),z,1.97,.511,5,both=True)
        for x in [26.3,34.7]:shelf(g,(x,51.06),(x+6.66,51.06),z,1.72,.55,5,both=True)
        for x in [31.33,37.23]:
            for y in [55.18,60.28,65.23]:deskline(g,x,y,z,3,False,True)
def stacks():
    # Landing clearances at u=13.78 and 19.12 are preserved at every change of datum.
    for i,l in enumerate(KS[:-1]):
        z=Z[l];name=['最近新书','过期报纸合订本','中外文现刊','自然科学','中文开架','保存本阅览、地方志与论文','民国珍藏馆','聚珍厅 · 善本候选'][i]
        rid=l+'-STACK-'+str(i+1);g=basic(rid,name,'archive','CAT BOOK',19.49 if i%2 else 13.05,61.53)
        for x in [5.45,7.31,9.17,11.03,12.89,14.75,16.61,18.47,20.33]:
            if i in (0,2,5) and x>13:continue
            shelf(g,(x,49.37),(x,57.54),z,1.38 if i==0 else 1.817,.483,4 if i==0 else 5,both=True)
        if i in (0,2,5):
            for y in [50.56,54.14,57.55]:deskline(g,17.58,y,z,3,False,False,True)
        for x in [5.45,7.31,9.17,11.03]:shelf(g,(x,60.75),(x,66.3),z,1.73,.51,5,both=True)
        if i==7:
            for x in [14.05,17.6]:display(g,x,65.81,z,2.38)
        else:
            table(g,16.79,65.80,z,3.16,.90);chair(g,16.47,66.51,z,-1)
            folio(g,16.82,65.8,z+.768);terminal(g,17.44,65.80,z+.768)
    for i in [2,3,4]:
        l='L'+str(i);z=Z[l]
        rid=l+'-WEST';g=basic(rid,['过期期刊','保存本','保存本阅览室'][i-2],'reading','P'+str(i)+' BOOK',14.61,19.27)
        for x in np.arange(3.5,15.90,1.91):
            shelf(g,(x,1.23),(x,8.61),z,2.08,.48,6,both=True)
        if i==2:
            walls('L2-SCH-VOID',[(17.2,.63),(17.2,10.10),(25.47,10.10),(25.47,.63),(17.2,.63)],l,h=1.08)
        else:
            for x in [18.42,23.17]:
                for y in [2.54,6.68]:deskline(g,x,y,z,3)
        for x in [5.06,10.23,15.74,21.10]:
            for y in [22.47,27.74,31.25]:deskline(g,x,y,z,3,False,True,True)
        for y in [37.26,41.03,44.93]:deskline(g,19.70,y,z,3,False,True)
        for x in [9.43,11.34,13.25]:shelf(g,(x,34.87),(x,45.83),z,1.98,.52,5,both=True)
    z=Z['B1'];g=basic('B1-STORE','地下密集书库及过报调取','archive','CAT BOOK',28.78,70.2)
    walls('B1-PERIMETER',[(25,55.3),(58.7,55.3),(58.7,80.6),(25,80.6),(25,55.3)],'B1')
    for idx,x in enumerate([28.35,29.27,30.20,31.13,32.06,34.14,35.08,36.02,36.96,37.90,40.21,41.18,42.15,43.12,44.09,45.06]):
        shelf(g,(x,57.60),(x,67.20),z,2.37,.77,6,both=True)
        g.block(x,62.40,z,.83,9.87,.083,METAL)
        g.block(x,67.33,z+.09,.79,.171,2.22,STONE)
        g.curve([(x+.186*cos(t),67.483,z+1.14+.186*sin(t)) for t in np.linspace(0,tau,17)],.021,IRON,6)
        g.rod((x,67.40,z+1.14),(x,67.51,z+1.14),.045,METAL,10)
        for t in np.arange(3)*tau/3:g.rod((x,67.483,z+1.14),(x+.18*cos(t),67.483,z+1.14+.18*sin(t)),.016,IRON,8)
    for v in [58.,62.6,66.8]:g.block(36.72,v,z,20.46,.099,.036,IRON)
    for x in [42.7,47.56,52.72]:
        table(g,x,75.56,z,3.5,.92,True);chair(g,x,76.46,z,-1);terminal(g,x,75.56,z+.768)
    cabinet(g,53.30,79.85,z,6.1,2.35,10,4)
    target('compact_stack',(26.81,69.78,z+1.60),(38.8,64.67,z+1.2),26,inside=True)
    target('stack_close',(18.67,59.00,Z['K4']+1.41),(12.9,51.33,Z['K4']+1.03),25,inside=True)
def halls():
    for i in [2,3]:
        l='L'+str(i);z=Z[l];src='P'+str(i)+' CAT'
        r=basic(l+'-MAIN','外文、中文 A–C' if i==2 else '中文人文及社科 D–K','reading',src,45.23,111.08)
        for x in [14.25,19.62,25.02,34.34,39.71,45.07,50.44]:
            for y in [114.61,119.30,128.54,133.92]:
                if x>48 and y<127:continue
                deskline(r,x,y,z,3,False,True,True)
        for v in [109.03,116.76,122.11,126.11,131.09,136.9]:
            for x,xx in [(12.09,20.21),(21.68,26.89),(33.21,40.04),(44.06,51.69)]:
                if v<110 and x>28:continue
                shelf(r,(x,v),(xx,v),z,1.68,.50,4,both=True)
        for x in [41.08,43.1,45.1,50.7,52.80,54.89]:
            shelf(r,(x,84.39),(x,104.87),z,1.95,.504,5,both=True)
        target('reading_'+l,(30.1,115.86,z+1.61),(17.7,126.9,z+1.35),24,inside=True)
    z=Z['L4']
    g=basic('L4-SPECIAL','特藏厅 · 侨批档案展','exhibit','P4 PAPER',46.12,105.09)
    posters(g,47.72,104.44,z,7,1.972)
    table(g,48.45,98.73,z,2.03,8.37)
    for i in range(25):
        a=48.05+(i%2)*.80;b=95.18+(i//2)*.570
        folio(g,a,b,z+.768,i)
        g.block(a+.2,b,z+.768,.08,.155,.013,TRIM)
    g.block(41.05,101.01,z,1.63,.63,.11,METAL);g.block(41.05,101.01,z+.11,.196,.15,1.11,IRON)
    g.block(41.05,101.01,z+1.21,2.74,.156,1.64,IRON);g.block(41.05,100.923,z+1.32,2.52,.022,1.43,GLAZE)
    for y in [84.40,88.4,92.40]:
        for x in [42.53,52.90]:display(g,x,y,z,2.53)
    for y in [114.34,119.33,128.56]:
        for x in [14.05,19.45,24.82,35.37,40.51,45.67]:deskline(g,x,y,z,3,False,True)
    for j,(n,x) in enumerate([('校史文献室',10.95),('商衍鎏、商承祚纪念藏室',17.25),('陈寅恪纪念藏室',23.55),('李新魁纪念藏室',29.85),('戴镏龄纪念藏室',36.15),('梁方仲纪念藏室',42.45),('安志敏纪念藏室',48.75)]):
        rid='L4-MEM-'+str(j+1);q=basic(rid,n,'archive','CAT DESIGN',x+2.70,133.0,bounds=[x,131.21,x+6.30,137.96])
        partition(rid,(x,131.21),(x+6.30,131.21),2.70,1)
        walls(rid+'-DIV',[(x,131.21),(x,137.96)],'L4')
        shelf(q,(x+.50,137.51),(x+5.8,137.51),z,2.365,.48,6)
        display(q,x+4.48,135.1,z,2.01);table(q,x+1.7,135.52,z,1.55,.86);chair(q,x+1.61,134.64,z)
    walls('L4-MEM-CORNER',[(55.05,131.21),(55.05,137.96)],'L4')
    target('special_exhibit',(43.56,94.01,z+1.63),(48.03,102.28,z+1.12),25,inside=True)
    target('special_table',(46.57,96.84,z+1.62),(48.06,98.59,z+.78),34,inside=True)
    z=Z['L5'];g=basic('L5-RARE','珍藏馆 · 古籍及西文珍本','reading','P5 RARE CAT',48.65,103.32)
    for v in [84.48,88.71,93.82,98.58,103.48]:
        for x in [42.52,54.67]:display(g,x,v,z,3.34,.836)
    for v in [86.3,90.9,95.7,100.5]:deskline(g,48.37,v,z,4,False,True,True)
    for x in [20.09,22.11,24.18,26.16,38.33,40.45,42.56,44.65,46.74,48.83]:
        shelf(g,(x,112.49),(x,124.69),z,2.28,.52,6,both=True)
    for y in [115.84,121.12]:display(g,32.46,y,z,3.17,1.12)
    r=basic('L5-MEMORIAL','邹鲁纪念与珍藏厅展陈区','exhibit','CAT BOOK RARE',43.43,80.01)
    posters(r,47.07,81.32,z,5,2.08)
    for x in [43.81,48.61,53.42]:display(r,x,77.43,z,2.30,.83)
    gr=basic('L5-VIP','贵宾厅','meeting','P5',56.8,76.2,bounds=[54.90,71.84,62.84,81.44])
    walls('L5-VIP-ENCLOSE',[(54.90,71.84),(62.84,71.84),(62.84,81.44),(54.90,81.44)],'L5')
    partition('L5-VIP',(54.90,71.84),(54.90,81.44),3.20,-1)
    couch(gr,59.19,73.23,z,3.4,1);couch(gr,59.19,79.89,z,3.4,-1)
    table(gr,59.19,76.39,z,2.26,1.25);folio(gr,59.14,76.39,z+.768)
    q=basic('L5-LECTURE','聚贤厅','assembly','P5 LECTURE',65.2,84.52,bounds=[57.60,82.62,73.21,98.02])
    walls('L5-LECTURE-SIDE',[(57.60,82.62),(57.60,98.10)],'L5')
    partition('L5-LECTURE',(57.60,82.62),(73.23,82.62),7.68,1,2.08)
    q.box(57.84,94.49,z,73.06,97.95,z+.186,WOOD)
    q.box(57.84,94.47,z+.182,73.06,97.95,z+.217,STONE)
    q.box(57.83,97.72,z+.217,73.13,97.99,z+3.52,WOOD)
    for u in [60.05,70.94]:
        q.block(u,97.57,z+.78,3.83,.138,2.32,IRON);q.block(u,97.48,z+.89,3.61,.059,2.10,GLAZE)
        q.block(u-1.73,97.53,z+3.19,.33,.291,.52,DARK)
    counter(q,65.83,95.74,z+.217,7.68,.934)
    for u in [63.56,65.52,67.48]:
        q.rod((u,95.61,z+1.236),(u,95.84,z+1.60),.014,IRON);q.ellipse(u,95.84,z+1.60,.047,.06,.047,IRON,8,4)
    q.block(59.54,95.55,z+.217,1.10,.654,1.18,WOOD);q.block(59.54,95.55,z+1.397,1.26,.72,.067,METAL)
    for j in range(11):
        u=62.46+j*.674;q.cyl(u,94.87,z+.217,.118,.213,WOOD,10,.174);q.ellipse(u,94.87,z+.531,.252,.222,.202,LEAF,8,4)
    for y in np.arange(85.51,94.0,1.19):
        for base in [59.22,66.65]:
            for j in range(7):chair(q,base+j*.865,y,z,1,True)
    target('lecture',(65.38,86.47,z+1.51),(65.35,96.69,z+1.63),24,inside=True)
    target('lecture_stage',(62.13,91.68,z+1.429),(65.51,96.84,z+1.34),19,inside=True)
    target('rare_gallery',(46.8,105.42,z+1.61),(52.46,93.55,z+1.08),23,inside=True)
    target('rare_display',(50.65,92.16,z+1.61),(54.69,93.81,z+.93),31,inside=True)
def make():
    south();eastern();stacks();halls()

