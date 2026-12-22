"""Building-local axes for the documented 388 guest house."""
from math import hypot

O=(172.02701235446148,394.4687026818283)
A=(175.41435623250436,413.6886920030229)
D=(A[0]-O[0],A[1]-O[1])
U=tuple(a/hypot(*D) for a in D)
V=(-U[1],U[0])
TRANSFORM={"u":U,"v":V,"translation":O}
L,W=19.51619,11.86206
# Three bands visibly occupied in the current west photo. The title F4 in the site plan remains a separate note.
FLOORS={1:9.93,2:13.04,3:15.60}
EAVES=18.32
TOP=(3.47,15.91,1.00,9.54)
STAIR=(11.43,15.60,4.29,8.09)
RUN=(11.53,14.37,5.15,7.12)
CENTER=9.90
WING_1=[(.06,.06),(L-.06,.06),(L-.06,11.61),(16.53,11.61),(16.53,11.89),(2.96,11.89),(2.96,11.61),(.06,11.61)]
# Use separate display coordinates for enlarged wall returns and upper footprint.
PROGRAM={
 1:[
   ("104", "104 学术研讨室","seminar",(.47,8.30,.43,4.62),"388-room104"),
   ("guest","接待与候场","reception",(.48,8.14,8.20,11.24),"388-program"),
   ("research","办公室与答疑","office",(12.16,18.98,.38,4.36),"388-program"),
   ("equipment","档案与研讨备品","archive",(12.75,18.90,8.28,11.24),"388-program"),
   ("wash","老楼盥洗与保洁","wash",(8.82,11.08,.38,3.56),"388-program"),
 ],
 2:[
   ("meeting","二楼金融工程研讨","meeting",(3.91,8.78,1.42,4.8),"388-room2"),
   ("shared","会前走廊与茶叙","reception",(3.88,8.65,7.62,9.15),"388-program"),
   ("research","研究室","office",(10.67,15.43,1.49,4.22),"388-program"),
 ],
 3:[
   ("quiet","图书研阅和临时工作","seminar",(3.91,8.78,1.42,4.8),"388-program"),
   ("staff","教师答疑","office",(3.85,8.44,7.77,9.17),"388-program"),
   ("store","维护与史料暂存","archive",(10.76,15.36,1.45,4.16),"388-program"),
 ],
}

def world(x,y,z):
    return O[0]+x*U[0]+y*V[0],O[1]+x*U[1]+y*V[1],z

def local(x,y):
    a,b=x-O[0],y-O[1]
    return a*U[0]+b*U[1],a*V[0]+b*V[1]

def label(n): return f"L{n}"
