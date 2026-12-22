"""551-specific wall relief, rain ledge, piers and the cut stone plinth."""
import math

from data_551 import FLOORS, FACE_NAMES, PLAN, MAIN_ENTRY, NORTH_ENTRY, PHOTO, SURVEY
from geometry_551 import Face, MeshBuffer
from facade_551 import wall_block


def profile(face,mesh,s0,s1,section,material):
    """Extrude the depth and height section of a moulding along the facade."""
    mesh.prism(section,s0,s1,material,matrix=lambda depth,z,s:face.p(s,z,depth))


def pier_courses(mesh,face,z0,z1,course=.075,brick=.231):
    """Courses turn on each of the projected piers. Joins sit in the pier backing."""
    for i in range(math.ceil((z1-z0)/course)):
        lo=z0+course*i+.0018
        hi=min(z1-.002,lo+course-.007)
        n=math.ceil(face.length/brick)+1
        for j in range(n):
            a=max(.002,(j-.5*(i%2))*brick+.0045)
            b=min(face.length-.002,(j+1-.5*(i%2))*brick-.0045)
            color="alt" if (11*i+3*j)%19 in {2,9,15} else "brick"
            wall_block(mesh,face,a,b,lo,hi,-.0048,.0025,color)


def projected_pier(mesh,face,axis,width,projection,z0,z1):
    a,b=axis-width/2,axis+width/2
    wall_block(mesh,face,a,b,z0,z1,-projection,.027,"mortar")
    pts=[face.p(x,z0,d) for x,d in ((a,0),(a,-projection),(b,-projection),(b,0))]
    turns=[Face(u[:2],v[:2]) for u,v in zip(pts,pts[1:])]
    for side in turns:
        pier_courses(mesh,side,z0,z1)


def south_piers(builder):
    face=Face(PLAN[2],PLAN[3])
    s_entry=(MAIN_ENTRY-PLAN[2][0])/face.u[0]
    low=FLOORS[0]
    high=FLOORS[3]+2.90
    # Transcribe the interval between the visible wide recesses. End piers close the ribbon.
    axes=(3.55,7.26,11.30,15.34,19.38,23.42,27.46,31.50,35.54)
    src=(PHOTO,SURVEY)
    for i,axis in enumerate(axes):
        width=.57 if i in {0,len(axes)-1} else 1.18 if i in {2,5,7} else 1.24
        first=low+3.04 if abs(axis-s_entry)<2.05 else low+.171
        upper=FLOORS[4]
        lower_pier,top_pier=MeshBuffer(),MeshBuffer()
        projected_pier(lower_pier,face,axis,width,.268,first,high)
        # The small inset shoulder at the base joins the square masonry to the plinth.
        if first<low+1.:
            wall_block(lower_pier,face,axis-width/2-.07,axis+width/2+.07,low+.11,low+.33,
                       -.281,.043,"stone_dark")
            wall_block(lower_pier,face,axis-width/2-.028,axis+width/2+.028,low+.33,low+.43,
                       -.259,.021,"stone")
        projected_pier(top_pier,face,axis,width*.89,.114,upper-.291,upper+3.407)
        builder.emit(f"south-pier-{i+1:02d}",f"South recessed bay masonry pier {i+1:02d}",
                     lower_pier,"pilaster",src,"photo_estimated","", "obstacle",
                     group="551 | 南立面砖墩与压沿")
        builder.emit(f"south-top-shallow-pier-{i+1:02d}",f"South L5 shallower pier {i+1:02d}",
                     top_pier,"pilaster",src,"photo_estimated","L5","obstacle",
                     group="551 | 南立面砖墩与压沿")
    rail=MeshBuffer()
    a,b=3.26,35.92
    profile(face,rail,a,b,[(.09,high),(-.448,high),(-.486,high+.036),
                           (-.486,high+.131),(.09,high+.131)],"panelling")
    profile(face,rail,a-.036,b+.034,[(-.54,high+.13),(-.541,high+.27),
                                   (-.482,high+.297),(.101,high+.297),(.101,high+.13)],"stone_light")
    wall_block(rail,face,a-.023,b+.024,high+.282,high+.319,-.493,.095,"stone")
    for i,axis in enumerate(axes[1:-1]):
        # Compact stacked stops visible where the vertical brick meets the drip above.
        if i in {1,4,6}:
            for j,(w,depth) in enumerate(((.163,.27),(.187,.299),(.216,.335))):
                wall_block(rail,face,axis-w/2,axis+w/2,high-.222+.071*j,
                           high-.138+.072*j,-depth,-.18,"stone")
    builder.emit("south-continuous-drip-L4","South principal continuous concrete drip stone",
                 rail,"facade_trim",src,"photo_estimated","", "obstacle",
                 group="551 | 南立面砖墩与压沿")


def plinth_edges(builder):
    z=FLOORS[0]
    for name,(a,b) in zip(FACE_NAMES,zip(PLAN,PLAN[1:]+PLAN[:1])):
        face=Face(a,b)
        excluded=None
        if name=="south-main":
            c=(MAIN_ENTRY-a[0])/face.u[0]
            excluded=(c-1.84,c+1.84)
        elif name=="north-main":
            c=(NORTH_ENTRY-a[0])/face.u[0]
            excluded=(c-2.67,c+2.67)
        elif name=="west-wing-south-return":
            c=face.length*.47
            excluded=(c-.87,c+.87)
        spans=[(.005,face.length-.006)] if excluded is None else [
            (.005,excluded[0]),(excluded[1],face.length-.006)]
        cap=MeshBuffer()
        for st,end in spans:
            profile(face,cap,st,end,[(.051,z-.095),(-.089,z-.095),(-.089,z+.027),
                                     (-.132,z+.027),(-.132,z+.094),
                                     (-.099,z+.131),(.047,z+.131)],"stone")
            wall_block(cap,face,st,end,z+.126,z+.154,-.102,.049,"stone_light")
        builder.emit("plinth-cap-"+name,"Raised stone plinth cap "+name,cap,"plinth",
                     (SURVEY,PHOTO),"photo_estimated","L1","obstacle",group="551 | Site")


def south_relief(builder):
    south_piers(builder)
    plinth_edges(builder)
