"""Roof access is physically open above the last pair of flights."""
from support import *
def vent(m,x,y,height=.58,wide=.067):
 m.tube((x,y,.00),(x,y,.14),.131,'cap')
 m.tube((x,y,.14),(x,y,height),wide,'pipe',10)
 m.tube((x,y,height),(x,y,height+.055),wide*.86,'shade')
 m.tube((x,y,height+.055),(x,y,height+.112),wide*1.6,'steel',10,wide*.5)
def curb(m,bounds,xo=.09,ht=.285):
 x,b,y,d=bounds
 for u,v in [(y,y+xo),(d-xo,d)]:m.box(x,b,u,v,0,ht,'cap')
 for u,v in [(x,x+xo),(b-xo,b)]:m.box(u,v,y+xo,d-xo,0,ht,'cap')
def roof_access(h,bh=2.56,glass=(.32,.15),side='W',parapet=.73,cap_tone='cap',opening_width=1.04):
 slab(h)
 x,X,y,n,p=h.a.CORE
 d=h.d-h.t;w=h.w
 # A street-length roof, high adjacent access room, and a door from its landing.
 top=bh-.156;gate=(n+d)/2
 facets=[('S',x-.07,X+.07,y,[opening((x+X)/2,1.56,.95,.95,'sash',3,'mo')]),
  ('N',x-.07,X+.07,d+.07,[opening((x+X)/2,.97,1.17,.73,'vent',2)]),
  ('W',y+.07,d,x,[door(gate,opening_width,-1,'roofdoor',2.36)]if side=='W'else[opening((p+n)*.5,1.52,1,.86,'sash',2)]),
  ('E',y+.07,d,X,[door(gate,opening_width,-1,'roofdoor',2.36)]if side=='E'else[opening((p+n)*.5,1.22,1.16,.72,'vent',2)])]
 for k,lo,hi,c,ops in facets:
  facade(h,k,lo,hi,c,.14,top,ops,'brick'if k in'NS'else'brickX','Hatch.'+k,'B21 ORTHO')
 m=h.part('Hatch.Cap','roof',src='B21 ORTHO');h.witness('Hatch.Cap')
 # small curb-light in the upper cover, with actual opening and a glass cover on a steel seat
 sx=(x+X)*.5+glass[0];sy=(d+y)*.5+glass[1];u=sx-.35;v=sx+.35;r=sy-.381;t=sy+.381
 for x0,x1,y0,y1 in [(x-.23,u,y-.24,d+.244),(v,X+.23,y-.24,d+.244),(u,v,y-.24,r),(u,v,t,d+.244)]:
  m.box(x0,x1,y0,y1,top,top+.105,'band');m.box(x0,x1,y0,y1,top+.105,bh,'pebble')
 curb(m.offset(z=bh),(u-.086,v+.086,r-.086,t+.086),.086,.128)
 m.box(u-.12,v+.12,r-.115,t+.115,bh+.128,bh+.158,'glass')
 for a in [u-.098,sx,v+.098]:m.box(a-.016,a+.016,r-.114,t+.114,bh+.158,bh+.185,'steel')
 m=h.part('Parapets','roof',src='B21 ORTHO')
 ring(m,w+.126,h.d+.126,.126,-.188,-.005,'band')
 ring(m,w+.133,h.d+.133,.042,-.219,-.166,'cap')
 ph=parapet
 # Return the northern curb against the two side cheeks without running it through the stair enclosure.
 for a,b in [(-w,x-.07),(X+.07,w)]:
  m.box(a,b,h.d-.125,h.d,0,ph,'pebble')
  m.box(a,b,h.d-.159,h.d+.044,ph,ph+.071,cap_tone)
 m.box(-w,w,-h.d,-h.d+.125,0,ph,'pebble')
 m.box(-w-.038,w+.038,-h.d-.037,-h.d+.154,ph,ph+.071,cap_tone)
 for a,b in [(-w,-w+.125),(w-.125,w)]:
  m.box(a,b,-h.d+.125,h.d-.125,0,ph,'pebble')
  m.box(a-.038,b+.038,-h.d+.154,h.d-.159,ph,ph+.071,cap_tone)
 h.room('R','屋面检修到达层','circulation')
 end=(x-1.72 if side=='W'else X+1.72)
 h.route('headhouse',[(.5*(x+X)+.798,gate,h.o),(end,gate,h.o),(end,n-.34,h.o)],.227)
def drainage(h,channels,scuppers):
 m=h.part('Roof.Falls','roof',src='ORTHO')
 for x,u,y,v in channels:m.box(x,u,y,v,0,.012,'seam')
 for x,y in scuppers:
  m.cube(x,y,0,.26,.26,.021,'iron')
  for i in range(5):m.cube(x+(i-2)*.045,y,.021,.018,.238,.012,'steel')
def shade_slab(h,a,b,depth,side='S'):
 c=-h.d if side=='S'else h.d
 m=side_axis(h.auto('Shade','roof',src='A21 ORTHO'),side,c)
 m.box(a,b,.126,depth,-.153,-.043,'band')
 m.box(a-.025,b+.025,depth,depth+.043,-.18,-.016,'cap')
 m.box(a+.026,b-.026,.127,depth,-.043,-.015,'pebble')

