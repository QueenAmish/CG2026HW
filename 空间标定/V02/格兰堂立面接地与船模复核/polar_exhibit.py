"""White-model exhibit of SYSU's polar ship, referenced to the public profile and deck plan."""

import math

import numpy as np
from shapely.geometry import Polygon

from build_fixtures import placed, podium
from model_mesh import cuboid, eased_box, ellipse, loft, prism, sphere, tube, turned


SCALE = 25.0
LENGTH = 78.95 / SCALE
BEAM = 17.22 / SCALE
HULL_ORIGIN = .826
PLINTH_TOP = .738
# From stern to bow. Sections are derived from proportions in the published drawings.
SECTIONS = np.array([
    [0,.78,.153,.335],[.037,.90,.119,.350],[.10,.995,.092,.372],
    [.18,1.0,.048,.382],[.27,1.0,.012,.391],[.38,1.0,0,.397],
    [.50,.998,0,.409],[.62,.98,.018,.424],[.72,.937,.043,.443],
    [.80,.816,.092,.465],[.88,.620,.146,.482],[.94,.398,.225,.499],
    [.976,.197,.304,.516],[1,.011,.409,.532],
])


def profile(t):
    return (float(np.interp(t,SECTIONS[:,0],SECTIONS[:,1]))*BEAM/2,
            HULL_ORIGIN+float(np.interp(t,SECTIONS[:,0],SECTIONS[:,2])),
            HULL_ORIGIN+float(np.interp(t,SECTIONS[:,0],SECTIONS[:,3])))


def hull_section(t,a):
    half,keel,sheer=profile(t)
    y=half*math.copysign(abs(math.sin(a))**.65,a)
    z=keel+(sheer-keel)*(1-math.cos(a))
    return ((t-.5)*LENGTH,y,z)


def rail(add, points, height=.045, bars=(.019,.042)):
    for a in bars:
        add("sash",tube([(x,y,z+a) for x,y,z in points],.00265,10),True)
    for x,y,z in points:
        add("sash",tube([(x,y,z-.005),(x,y,z+height)],.00325,10),True)


def deckhouse(add,x0,x1,half,z0,z1,rake=.046,overhang=.023):
    def section(lo,hi,w,z):
        return [(x,y,z) for x,y in ((lo+.036,-w),(hi-.061,-w),(hi,-w+.054),(hi,w-.054),
                                   (hi-.061,w),(lo+.036,w),(lo,w-.032),(lo,-w+.032))]

    add("sculpture",loft([section(x0,x1,half,z0),section(x0+.013,x1-rake,half-.010,z1)]))
    add("trim",loft([section(x0-overhang,x1-rake+overhang,half+overhang,z1-.009),
                     section(x0-overhang,x1-rake+overhang,half+overhang,z1+.009)]))


def deck_windows(add,x0,x1,half,z,count,height=.037,bridge=False):
    for side in (-1,1):
        y=side*half
        for x in np.linspace(x0,x1,count):
            w=.044 if bridge else .026
            add("stone",eased_box(x-w/2-.004,y-.005,x+w/2+.004,y+.005,z-.004,z+height+.004,.0024))
            mid=y+side*.007
            add("sash",eased_box(x-w/2,mid-.0025,x+w/2,mid+.0025,z,z+height,.002))
    if bridge:
        for y in np.linspace(-.158,.158,7):
            mesh=cuboid(-.004,y-.020,.004,y+.020,z,z+height+.002)
            def station(x,y,h):
                return (.529-.065*(h-1.678)/.104+x,y,h)
            add("sash",{"vertices":[station(*p) for p in mesh["vertices"]],"faces":mesh["faces"]})


def deck_access(add,start,end,width):
    x,y,z=start
    ex,ey,ez=end
    for side in (-1,1):
        add("stone",tube([(x,y+side*width/2,z),(ex,ey+side*width/2,ez)],.0065,10))
        add("sash",tube([(x,y+side*width/2,z+.038),(ex,ey+side*width/2,ez+.038)],.0032,10))
    n=max(3,round(abs(ez-z)/.015))
    for i in range(n+1):
        t=i/n
        cx,cy,cz=(x+(ex-x)*t,y+(ey-y)*t,z+(ez-z)*t)
        add("trim",cuboid(cx-.008,cy-width/2,cx+.008,cy+width/2,cz-.005,cz))


def winch(add,x,y,z,w=.066):
    add("stone",eased_box(x-.039,y-w*.65,x+.039,y+w*.65,z,z+.022,.004))
    add("sash",tube([(x,y-w/2,z+.046),(x,y+w/2,z+.046)],.024,18),True)
    for d in (-1,1):
        c=y+d*w*.49
        add("sculpture",tube([(x,c-.008,z+.046),(x,c+.008,z+.046)],.033,24),True)
    for c in np.linspace(y-w*.36,y+w*.36,7):
        add("trim",tube([(x,c-.0007,z+.046),(x,c+.0007,z+.046)],.0262,14),True)


def propellers(add):
    for y in (-.168,.168):
        z=HULL_ORIGIN+.124
        add("sash",tube([(-1.446,y,z),(-1.235,y,z)],.019,23),True)
        add("trim",tube([(-1.485,y,z),(-1.443,y,z)],.026,24),True)
        for a in np.linspace(0,math.tau,4,endpoint=False):
            blade=Polygon([(y+r*math.cos(a+t),z+r*math.sin(a+t)) for r,t in ((.017,0),(.055,-.22),(.084,-.67),(.087,-.37),(.061,.085),(.024,.36))])
            add("sculpture",prism(blade,-1.469,-1.461,"yz"))
        add("sculpture",eased_box(-1.553,y-.008,-1.496,y+.008,z-.081,z+.067,.005))


def polar_boat(builder,room):
    # Reuse the exhibition room's assembly key, so the earlier room register continues to resolve it.
    x0,y0,x1,y1=room["bounds"]
    add=placed(builder,room,"实物比例陈列几何",(x0+x1)/2,y0+2.34,room["z"])
    podium(add,3.67,1.32,PLINTH_TOP-.029)
    add("case",eased_box(-1.827,-.649,1.827,.649,.663,PLINTH_TOP,.023))
    field=np.linspace(0,1,139)
    section=np.linspace(-math.pi/2,math.pi/2,69)
    add("sculpture",loft([[hull_section(t,a) for a in section] for t in field]),True)
    for side in (-1,1):
        for angle,radius,mat in ((1.405,.0074,"trim"),(1.09,.0045,"sash"),(1.51,.006,"stone")):
            add(mat,tube([hull_section(t,side*angle) for t in field],radius,12),True)
        # Railings stop at stern-access gaps and trace the rise to the icebreaking bow.
        for start,end,count in ((.044,.34,21),(.34,.71,26),(.72,.978,24)):
            rail(add,[(x,y*.993,z-.008) for x,y,z in (hull_section(t,side*math.pi/2) for t in np.linspace(start,end,count))])
        for t in (.20,.258,.317,.416,.535,.632,.742,.813,.872):
            x,y,z=hull_section(t,side*1.453)
            add("sash",tube([(x,y-side*.004,z-.035),(x,y+side*.008,z-.035)],.0066,16),True)
        # Sheerline freeing port gaps are set into the lower forward side.
        for t in (.86,.902,.944):
            x,y,z=hull_section(t,side*1.48)
            add("sash",eased_box(x-.013,y-.009,x+.014,y+.009,z-.021,z-.008,.003))

    area=Polygon([(x,y) for x,y,z in [hull_section(t,math.pi/2) for t in field]
                  +[hull_section(t,-math.pi/2) for t in field[::-1]]])
    deck=prism(area.buffer(-.012),-.015,0)
    add("case",{"vertices":[(x,y,z+profile(x/LENGTH+.5)[2]-.0008) for x,y,z in deck["vertices"]],"faces":deck["faces"]})
    propellers(add)

    # The two saddle profiles mesh against the actual swept hull and rest directly on the plinth.
    stands=placed(builder,room,"船体两座托架",(x0+x1)/2,y0+2.34,room["z"])
    cradle=[]
    for t in (.285,.691):
        x=(t-.5)*LENGTH
        curve=[(y,z+.007) for _,y,z in [hull_section(t,a) for a in np.linspace(-.73,.73,33)]]
        yb=curve[-1][0]+.031
        shape=Polygon([(-yb,PLINTH_TOP-.003),(yb,PLINTH_TOP-.003),(yb,curve[-1][1]+.017),
                       *curve[::-1],(-yb,curve[0][1]+.017)])
        stands("trim",prism(shape,x-.072,x+.072,"yz"))
        stands("sash",eased_box(x-.119,-yb-.027,x+.119,yb+.027,PLINTH_TOP-.006,PLINTH_TOP+.024,.008))
        cradle.append({"t":t,"x_m":x,"saddle_top_embeds_mid_keel_m":.007,"contacts_plinth":True})

    # Working deck and aft deckhouse from the profile and the photographed university exhibit model.
    deckhouse(add,-.985,-.257,.251,1.191,1.388,.021,.012)
    deck_windows(add,-.920,-.34,.252,1.271,7,.028)
    deck_windows(add,-.924,-.33,.252,1.321,6,.023)
    r=.138
    ring=[(-.621+r*math.cos(a),r*math.sin(a),1.401) for a in np.linspace(0,math.tau,104)]
    add("stone",tube(ring,.0042,12),True)
    for x in (-.659,-.583):
        add("stone",cuboid(x-.005,-.043,x+.005,.043,1.397,1.404))
    add("stone",cuboid(-.658,-.006,-.585,.006,1.397,1.404))
    rail(add,[(-.954,-.249,1.39),(-.955,-.141,1.39),(-.955,0,1.39),(-.955,.141,1.39),(-.955,.249,1.39)],.037)

    # Raked bridge front, angled screen panels, wings and four vertically offset deck levels.
    deckhouse(add,-.108,1.060,.271,1.227,1.405,.043,.017)
    deckhouse(add,-.122,.857,.238,1.396,1.546,.069,.019)
    deckhouse(add,-.135,.574,.203,1.536,1.680,.058,.019)
    deckhouse(add,-.168,.521,.222,1.678,1.782,.065,.021)
    deck_windows(add,-.023,.869,.265,1.345,9,.026)
    deck_windows(add,-.062,.702,.233,1.478,8,.027)
    deck_windows(add,-.044,.435,.198,1.618,7,.033)
    deck_windows(add,-.119,.383,.216,1.723,9,.044,True)
    for y in (-.276,.276):
        sign=math.copysign(1,y)
        add("stone",eased_box(.155,y-.057,.440,y+.057,1.679,1.706,.009))
        rail(add,[(x,y+sign*.047,1.704) for x in np.linspace(.164,.436,7)],.043)
        deck_access(add,(.998,y*.88,1.309),(.794,y*.91,1.409),.051)
        deck_access(add,(.747,y*.88,1.416),(.535,y*.91,1.552),.051)
        # Open lifeboat with a bow, separate hull, rails, braces and Davit arms.
        rings=[[(x,y+dy,z) for _,dy,z in ellipse(0,0,1.419+dz,.04,ww,26)]
               for x,ww,dz in ((.556,.025,-.009),(.601,.048,0),(.711,.055,0),(.808,.045,.009),(.85,.010,.025))]
        # Ellipse samples above describe XY, so rotate their cross-section about X.
        rings=[[(p[0],p[1],p[2]+.026*math.cos(i*math.tau/26)) for i,p in enumerate(r)] for r in rings]
        add("stone",loft(rings),True)
        for x in (.566,.826):
            add("sash",tube([(x,y-sign*.059,1.379),(x,y-sign*.042,1.538),(x,y+sign*.063,1.529),(x,y+sign*.036,1.465)],.0081,13),True)

    # Tripod mast, radar radome, yardarms, radar bars and aerials.
    for x,y in ((.055,-.071),(.055,.071),(.136,.0)):
        add("stone",tube([(x,y,1.775),(.064,0,1.967)],.0091,15),True)
    for z,r in ((1.839,.051),(1.936,.034),(1.981,.025)):
        add("trim",turned(.064,0,[(z-.006,r),(z+.009,r)],24),True)
    add("sculpture",sphere(-.008,.039,1.874,.032,.032,.036,28,16),True)
    add("sash",tube([(-.006,-.109,1.979),(.108,.114,1.979)],.006,11))
    for y in (-.094,.092):
        add("sash",tube([(.068,y,1.942),(.065,y,2.027)],.003,10),True)
    for q in (0,1):
        add("trim",eased_box(.023,-.069+q*.071,.111,-.014+q*.071,1.983,1.993,.003))
    add("sash",tube([(.070,0,1.977),(.080,0,2.068)],.003,10),True)
    add("sash",tube([(1.201,0,1.298),(1.245,0,1.560)],.007,13),True)

    # Open stern A-frame, hinges, geologic winch and cable. Keep the stern work lane clear.
    for side in (-1,1):
        a=(-1.362,side*.246,1.176)
        b=(-1.497,side*.205,1.572)
        add("stone",tube([a,b],.0245,12),True)
        add("sash",tube([(-1.191,side*.243,1.225),(-1.407,side*.221,1.458)],.012,12))
        for h in (1.182,1.207):
            add("sash",tube([(-1.388,side*.263,h),(-1.339,side*.263,h)],.013,13))
    add("stone",tube([(-1.497,-.21,1.571),(-1.497,.21,1.571)],.026,12))
    add("sash",tube([(-1.495,-.018,1.581),(-1.495,.018,1.581)],.025,22),True)
    add("sash",tube([(-1.509,0,1.555),(-1.521,0,1.405)],.0026,10),True)
    winch(add,-1.225,0,1.194,.112)
    winch(add,-.228,-.180,1.242,.087)
    winch(add,1.254,0,1.312,.046)
    add("stone",turned(-.343,-.221,[(1.225,.031),(1.31,.025),(1.426,.018)],21),True)
    add("stone",tube([(-.343,-.221,1.421),(-.478,-.227,1.493),(-.609,-.227,1.452)],.014,12),True)
    add("sash",tube([(-.609,-.226,1.449),(-.609,-.226,1.361)],.0027,10),True)
    for x,y in ((-1.29,-.129),(-.485,.173),(.995,.126),(1.24,.197),(1.235,-.197)):
        add("stone",turned(x,y,[(1.260,.010),(1.272,.011),(1.288,.008),(1.298,.010)],16),True)
    return {"name":"中山大学极地号","real_length_m":78.95,"real_beam_m":17.22,"display_scale":"1:25",
            "display_length_m":LENGTH,"display_beam_m":BEAM,"cradles":cradle,
            "exhibit_origin_local_m":[(x0+x1)/2,y0+2.34,room["z"]],"plinth_top_from_floor_m":PLINTH_TOP,
            "displayed_exhibit_location_verified":False,"room_id":room["id"]}
