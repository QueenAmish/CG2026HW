"""在本单栋目录执行 Blender -b --factory-startup --disable-autoexec -t 2 -P 本文件。"""
from pathlib import Path
import sys
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'magang-courts'))
from placement import *
def raised_base(h):
 """Masonry courses scribed to the R17 slope; narrow cuts leave the mortar backing exposed."""
 s=h.s;F=h.z
 checks=[]
 ribs={'S':[-7.952,-4.484,-.37,3.474,6.948,8.603],'E':[-4.739,-2.221,1.386,4.702]}
 caps={'S':(-h.d,h.w),'E':(h.w,h.d),'W':(-h.w,h.d),'N':(h.d,h.w)}
 for side,(edge,w)in caps.items():
  m=side_axis(h.batch('Course.'+side,'trim',src='R17'),side,edge)
  apertures=[(u-width*.5,u+width*.5,F+l,F+t)for k,u,width,l,t in h.a.BASE_VENTS if k==side]
  def ground(x,y):return s.z(*m.at(x,y,0)[:2])
  m.box(-w,w,.0,.068,F-.298,F-.228,'cap')
  start=F-.311
  for j in range(15):
   top=start-j*.226;bot=top-.214
   x=-w
   i=0
   while x<w-.008:
    X=min(w,x+(.557+.071*((7*i+j)%5)) if i or j%2==0 else x+.302)
    if w-X<.19:X=w
    L=x+.004;R=X-.004
    x=X;i+=1
    if R-L<.06:continue
    boundaries=sorted({L,R}|{r for u,v,z,Z in apertures for r in [u-.046,v+.046] if L<r<R and z-.061<top and Z+.061>bot})
    for a,b in zip(boundaries,boundaries[1:]):
     if b-a<.006:continue
     if any(u-.047<=(a+b)*.5<=v+.047 and z-.061<top and Z+.061>bot for u,v,z,Z in apertures):continue
     depth=.026+.004*((i+5*j)%5)
     lower=[max(bot,ground(u,v)+.024)for u,v in [(a,0),(b,0),(b,depth),(a,depth)]]
     if max(lower)>top-.011:continue
     shelf=[(a,0),(b,0),(b,depth),(a,depth)]
     k=('pebble','plinth','stone','pebble','plinth','pebble','plinth')[int(7*(.5+.49*sin(i*24.523+j*18.738)))]
     m.bands([[(u,v,zz)for (u,v),zz in zip(shelf,lower)],[(u,v,top)for (u,v) in shelf]],k)
  v=side_axis(h.batch('Subvent.'+side,'window',src='R17 DES'),side,edge)if apertures else None
  for j,(u,X,z,Z)in enumerate(apertures):
   assert min(z-ground(q,.104)for q in [u,X])>.073
   v.box(u-.079,X+.079,-.32,.082,z-.066,z,'sill')
   v.box(u-.071,X+.071,.0,.081,Z,Z+.069,'cap')
   for xx in [u,X-.033]:v.box(xx,xx+.033,-.186,.0,z,Z,'iron')
   for zz in [z,Z-.026]:v.box(u+.033,X-.033,-.181,-.056,zz,zz+.026,'green')
   for xx in np.linspace(u+.075,X-.075,8):v.tube((xx,-.079,z+.026),(xx,-.079,Z-.026),.011,'steel',6)
   # A screen is mounted behind the bars, leaving clear air slots front to back.
   for zz in np.linspace(z+.06,Z-.06,3):v.box(u+.036,X-.036,-.209,-.141,zz,zz+.03,'green')
   gapx=u+.075+(X-u-.15)/14
   checks.append(dict(key='vent'+side+str(j+1),kind='vent',outer=s.w(*v.at(gapx,.052,z+.106)),inner=s.w(*v.at(gapx,-.386,z+.106))))
  for j,pier in enumerate(ribs.get(side,[])):
   width=.225 if side=='S' else .198;depth=.389 if side=='S' else .357
   r=side_axis(h.batch('StoneRib.'+side+str(j+1),'foundation',src='R17'),side,edge).offset(x=pier)
   # Bottom course embeds along its entire profile. The offset rear face keys into the plinth.
   points=[(-width,-.02),(width,-.02),(width,depth),(-width,depth)]
   terrain=[s.z(*r.at(u,v,0)[:2])for u,v in points];base=max(terrain)+.135
   r.bands([[(u,v,z-.109)for (u,v),z in zip(points,terrain)],[(u,v,base)for u,v in points]],'pebble')
   r.box(-width-.018,width+.018,-.007,depth+.019,base,base+.075,'stone')
   t=F-.442
   r.bands([[(-width+.017,-.006,base+.075),(width-.017,-.006,base+.075),(width-.017,depth-.021,base+.075),(-width+.017,depth-.021,base+.075)],
    [(-.139,-.006,t),(.139,-.006,t),(.139,.153,t),(-.139,.153,t)]],'cap')
   r.box(-.157,.157,-.006,.188,t,F-.329,'pebble')
   r.box(-.181,.181,.055,.237,F-.329,F-.247,'stone')
   checks.append(dict(key='StoneRib.'+side+str(j+1),kind='pier',probes=[s.w(*r.at(x,y,s.z(*r.at(x,y,0)[:2])))for x in [-width+.02,0,width-.02]for y in [.052,depth-.015]]))
 # Narrow transfer beams and stepped piers under the actual room partitions.
 # They occupy the ventilated plinth, with no invented basement or extra storey.
 m=h.batch('Crawl.Crossings','foundation',src='R17 DES')
 lines=[-5.30,-.569,4.224];cross=[-2.97,.08,3.248]
 for x in lines:m.box(x-.125,x+.125,-4.791,4.791,F-.442,F-.16,'stone')
 for y in cross:
  for a,b in [(-8.502,-5.425),(-5.175,-.694),(-.444,4.099),(4.349,8.502)]:
   m.box(a,b,y-.115,y+.115,F-.423,F-.16,'cap')
 for ii,x in enumerate(lines):
  for jj,y in enumerate(cross):
   key=f'InnerPad.{ii}.{jj}'
   col=h.batch(key,'foundation',src='R17 DES')
   pts=[(x-.252,y-.261),(x+.252,y-.261),(x+.252,y+.261),(x-.252,y+.261)]
   z0=[s.z(a,b)for a,b in pts];D=min(max(z0)+.123,F-.547)
   col.bands([[(a,b,z-.237)for (a,b),z in zip(pts,z0)],[(a,b,D) for a,b in pts]],'plinth')
   col.box(x-.153,x+.153,y-.159,y+.159,D,F-.442,'stone')
   checks.append(dict(key=key,kind='pier',probes=[s.w(x+a,y+b,s.z(x+a,y+b))for a in [-.2,.2]for b in [-.206,.206]]))
 h.manifest['slope_checks']=checks
def elevation(h,i,H):
 g='glide'
 n=[opening(-7.276,1.702,.879,1.486,'sash',3,'m'if i else'bg'),
    opening(-5.079,.942,1.265,1.011,'sash',2,'hg'),opening(-3.111,.738,1.193,1.119,'sash',1,'m'),
    door(-.93,1.44,2,'main',2.441)if i==0 else opening(-.93,1.47,.843,1.452,'sash',3,'mg'),
    opening(1.404,.818,1.2,1.153,'sash',2,'g'),opening(3.42,.91,1.473,.777,'privacy',2,'m'),opening(6.671,2.263,.982,1.355,'sash',3,'bh'if i==0 else'g')]
 facade(h,'N',-8.822,8.822,4.9855,.251,H,n)
 f=side_axis(h.part('NorthShaft','trim',src='B21 ORTHO'),'N',5.111)
 for x in [-2.132,.259]:endpier(f,x,H,.235,.085)
 if i:
  f.box(-1.845,-.018,0,.266,2.417,2.469,'band')
  for x in [-1.748,-.094]:bracket(f.offset(x=x,z=2.417),.086,.195,.154)
 else:
  mailbox(f.offset(3.417,0,.421))
  for x in [-2.355,.486]:
   for j in range(17):f.box(x-.063,x+.063,.0,.051,.101+.141*j,.157+.141*j,'clay')
 facade(h,'S',-8.822,8.822,-4.9855,.251,H,
  [door(-6.818,1.79,2,'glassdoor',2.384,g),opening(-4.261,.966,1.387,.857,'privacy',2,'m'),
   opening(-1.891,1.594,.906,1.451,'sash',2,'hg'),door(1.759,2.214,2,'glassdoor',2.388,g if i!=2 else''),
   opening(5.957,1.978,1.04,1.258,'sash',3,'bg' if i==0 else'm')])
 for j,(a,b,d)in enumerate(h.a.TERRACES):balcony(h,'StepOut'+str(j),'S',-5.111,a,b,d,['breeze','bars','apron','bars'][(i+j)%4])
 if i in (1,2):planter(h,'West',-7.972,-5.529)
 if i in (0,3):drying(h,'East','S',-5.111,3.479,1.127,col='linen'if not i else'mint')
 # Unlike the southern ledges, the west terrace is entered from the narrow north parlour.
 facade(h,'W',-4.86,4.86,-8.6965,.251,H,[opening(-3.672,1.486,1.141,1.136,'sash',2,'g'),opening(-.234,1.011,1.07,1.213,'sash',2,'m'),door(3.627,1.792,2,'glassdoor',2.388,g)])
 balcony(h,'West.Side','W',-8.822,2.482,4.796,.991,['apron','bars','bars','breeze'][i])
 if i in [0,2]:planter(h,'WestSide',-9.342,2.812)
 facade(h,'E',-4.86,4.86,8.6965,.251,H,[opening(-3.946,.83,1.284,.961,'vent'),opening(-.317,1.147,1.211,1.099,'sash',2,'m'),opening(1.743,1.232,1.163,1.186,'sash',2,'g'),opening(3.912,1.034,1.188,1.13,'sash',2,'m')])
 m=side_axis(h.part('EastWall','trim',src='A21'),'E',8.822)
 m.box(.833,4.654,0,.364,2.463,2.543,'band')
 for yy in [1.008,2.855,4.453]:bracket(m.offset(x=yy,z=2.463),.105,.341,.169,'cap')
 m.box(-4.582,-3.3,0,.097,2.365,2.416,'sill')
 if i!=1:condenser(h,'West.Sleep','W',-8.822,-2.188,.393)
 if i:condenser(h,'West.Study','S',-5.111,-1.792,.211)
 if i in [0,2]:condenser(h,'East.Sleep','E',8.822,1.69,.32)
 if i in [0,3]:condenser(h,'West.Sitting','N',5.111,-7.472,.234)
def walls(h,H):
 partition(h,'West.Entry','Y',-2.407,.166,4.86,H,[door(4.191,1.021,1)],-1)
 partition(h,'East.Entry','Y',.547,.166,4.86,H,[door(4.191,1.015,1)],1)
 partition(h,'UnderStair','X',.096,-2.477,.617,H)
 partition(h,'SouthParty','Y',-.569,-4.86,.026,H)
 partition(h,'West.North','X',.422,-8.571,-3.862,H,[door(-7.29,.971,1),door(-4.834,.931,1)],1)
 partition(h,'Kitchen1','Y',-6.006,.492,4.86,H);partition(h,'Kitchen2','Y',-3.932,.492,4.86,H)
 partition(h,'West.South','X',-1.156,-8.571,-.639,H,[door(-5.997,.919,1),door(-4.16,.918,1),door(-1.305,.934,1)],-1)
 partition(h,'Bath.Return','Y',-5.30,-4.86,-1.226,H);partition(h,'Study.Back','Y',-3.194,-4.86,-1.226,H)
 partition(h,'East.North','X',.55,2.108,8.571,H,[door(3.257,.96,-1),door(5.431,1.013,-1)],1)
 partition(h,'BathSide','Y',2.178,.62,4.86,H);partition(h,'Endpoint','Y',4.612,.62,4.86,H)
 partition(h,'East.South','X',-1.086,-.499,8.571,H,[door(.604,1.079,-1),door(5.213,1.038,-1)],-1)
 partition(h,'DiningSide','Y',4.224,-4.86,-1.156,H)

def furniture(q,i,H):
 light_list(q,H,[('WL',-7.435,2.515),('WK',-4.959,2.641),('WM',-6.954,-3.137),('WH',-4.23,-2.88),('WW',-1.708,-3.037),
                 ('EH',3.226,2.596),('EM',6.872,2.861),('EL',1.88,-3.072),('EK',6.499,-2.915)])
 q('WL',couch,-8.548,1.649,-90,['blue','mint','wool','rose'][i],1.65,False)
 q('WL',tv,-6.103,2.425,90,1.146)
 q('WL',art,-8.571,1.677,-90);q('WL',power,-6.076,1.486,90,.948)
 q('WL',split,-6.076,2.232,90,2.192)
 q.curtain('WL',-7.276,4.86,1.702,180,.174,1.101)
 q.curtain('WL',-8.571,3.627,1.792,-90,.169,.157)
 q('WK',kitchen,-5.933,4.661,-90,2.444)
 q('WK',fridge,-4.374,4.719,180)
 q('WK',power,-4.003,2.964,90,1.27)
 q('WM',bed,-8.554,-2.694,-90,1.34,['mint','blue','linen','olive'][i],1)
 q('WM',kitrobe,-7.772,-1.246,180,1.203)
 q('WM',split,-8.571,-1.923,-90,2.182);q('WM',framed,-5.372,-3.324,90)
 q.curtain('WM',-6.818,-4.86,1.79,0,.203,.227)
 q('WH',shower,-5.225,-4.285,-90);q('WH',wash,-5.226,-1.884,-90);q('WH',toilet,-3.264,-3.272,90)
 q('WH',towel,-5.23,-3.055,-90)
 q('WW',desk,-1.87,-4.64,0,1.543,'teak',i!=3)
 q('WW',bookcase,-3.105,-2.601,-90,1.713,i+3)
 q('WW',art,-.64,-3.105,90);q('WW',power,-.64,-3.705,90,1.063)
 q.curtain('WW',-1.891,-4.86,1.594,0,.186,1.12)
 q('EH',shower,2.254,4.308,-90);q('EH',toilet,4.54,3.048,90);q('EH',wash,4.54,1.576,90)
 q('EH',towel,2.25,2.545,-90)
 q('EM',bed,6.794,4.823,180,1.44,['wool','rose','mint','blue'][i],-1)
 q('EM',wardrobe,7.683,.646,0,1.44)
 q('EM',kitrobe,4.706,3.453,-90,.954)
 q('EM',wall_shelf,4.684,3.467,-90,1.194,1.414)
 q('EM',split,6.151,.62,0,2.168)
 q.curtain('EM',6.671,4.86,2.263,180,.206,1.116)
 q('EL',couch,4.128,-3.103,90,['rose','wool','blue','mint'][i],2.11)
 q('EL',tv,-.481,-3.176,-90,1.585)
 q('EL',skirting,4.154,-3.029,90,3.62,H)
 q('EL',art,4.154,-3.117,90);q('EL',power,4.154,-1.654,90,.42)
 q('EL',split,4.154,-3.798,90,2.142)
 q('EL',lost_books,2.274,-1.156,180,1.204)
 q('EL',kitrobe,2.632,-1.176,180,1.468)
 q.curtain('EL',1.759,-4.86,2.214)
 if i in [0,1]:q('EL',laundry,3.453,-5.116,180)
 q('EK',kitchen,8.568,-4.429,90,2.50,False)
 q('EK',fridge,8.077,-1.214,180)
 q('EK',dining,5.873,-3.509,90,2)
 q('EK',wall_shelf,4.295,-3.47,-90,1.108,1.411)
 q('EK',power,7.221,-1.158,180,1.243)
def passage(q):
 west=[(-.93,4.191),(-3.151,4.191),(-3.151,-.553)]
 east=[(-.93,4.191),(1.32,4.191),(1.32,-.553)]
 for k,x,y in [('WL',-7.29,1.691),('WK',-4.834,1.707),('WM',-5.997,-2.333),('WH',-4.16,-2.181),('WW',-1.305,-2.307)]:q.path(k,west+[(x,-.553),(x,y)])
 for k,x,y in [('EH',3.257,1.841),('EM',5.431,1.938),('EL',.604,-2.342),('EK',5.213,-2.386)]:q.path(k,east+[(x,-.553),(x,y)])
 q.path('WL.side',[(-7.29,1.691),(-7.29,3.627),(-9.264,3.627)])
 q.path('WM.terrace',[(-5.997,-2.333),(-5.997,-3.821),(-6.818,-4.094),(-6.818,-5.519)])
 q.path('EL.terrace',[(.604,-2.342),(1.426,-2.727),(1.759,-3.605),(1.759,-5.609)])
def build():
 h=House(58);entrance(h);raised_base(h)
 for k,s,c,x in [('NE','N',5.111,8.431),('SE','S',-5.111,7.366),('West','W',-8.822,-4.277),('SW','S',-5.111,-4.96)]:
  leader(h,k,s,c,x,h.Z-.444,h.s.z(c,x)if s=='W'else h.s.z(x,c))
 conduit(h,'Wetcore','N',5.111,2.373,h.Z-.392,h.z+.119)
 for i in range(4):
  q,H=begin_level(h,i);elevation(h,i,H);walls(h,H);furniture(q,i,H);passage(q);landing(q)
 to_roof(h);roof_access(h,2.673,(-.498,-.145),'E',.695,'sill')
 for a,b,d in h.a.TERRACES:shade_slab(h,a,b,d)
 m=side_axis(h.part('Side.Return','roof',src='ORTHO'),'W',-8.822)
 m.box(2.448,4.83,.125,1.061,-.183,-.045,'band')
 m.box(2.438,4.853,1.04,1.097,-.215,-.029,'cap')
 m=h.part('Slope.Roof','roof',src='ORTHO B21')
 for x,y,H in [(-7.524,4.67,.329),(-4.844,4.228,.442),(3.561,4.315,.536),(7.371,-4.465,.49)]:vent(m,x,y,H)
 drainage(h,[(-8.385,8.503,-4.777,-4.702),(-8.587,-8.483,-4.722,4.613)],[(7.366,-4.729),(-8.453,-4.207)])
 h.flush()
if __name__=='__main__':build()

