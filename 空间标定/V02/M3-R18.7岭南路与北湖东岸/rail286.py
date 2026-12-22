from objects286 import *
def streetrails():
 records=[]
 for sect in sections:
    k=sect['key'];count=sect['steps']
    if count<4:continue
    layer='YP1' if k.startswith('mba')else 'LH1'
    w=sect['width'];pitch=(sect['length']-.7)/count;h=sect['rise']
    center=sect['center'];d=sect['direction'];u=np.array([d[1],-d[0]])
    def p(l,t,z):return np.array([*(center+u*l+d*t),z])
    y0=.7+.5*pitch;yn=y0+(count-1)*pitch;ratio=h/pitch;angle=math.atan(ratio)
    top=sect['grade']+h*count
    locs=[-.5*w+.144,.5*w-.144]
    if w>8:locs.extend([-1.655,1.655])
    for j,loc in enumerate(locs):
        add=part(k+'.hand.'+str(j),'连续弯管与套座','rail',layer,walk='obstacle',ref=['DESIGN'],state='inferred')
        # Keep the section's lateral axis fixed through the planar bend.
        bends=[]
        rad=.115;fixed=.971
        x=.199
        for a in np.linspace(pi/2,0,11):
            bends.append((x+rad*(1.-sin(a)),top+fixed-rad*(1.-cos(a)),a))
        dx=rad*math.tan(.5*angle)
        for a in np.linspace(0.,angle,8):
            bends.append((y0-dx+rad*sin(a),top+fixed-rad*(1.-cos(a)),-a))
        # Straight tangent to the final return, whose lower tube disappears into its base.
        last=yn-.063
        start=last-rad*(1.-sin(angle))
        base=top+fixed-(start-y0)*ratio
        for a in np.linspace(angle,pi/2,12):
            bends.append((start+rad*(sin(a)-sin(angle)),base-rad*(cos(angle)-cos(a)),-a))
        bends.insert(0,(x,top-.016,pi/2))
        bends.append((last,sect['grade']+h-.019,-pi/2))
        rings=[]
        for t,z,a in bends:
            tangent=np.array([*(d*cos(a)),sin(a)])
            left=np.array([*u,0.])
            up=np.cross(tangent,left)
            ring=[p(loc,t,z)+.0242*(cos(q)*left+sin(q)*up) for q in np.arange(16)*tau/16]
            rings.append(ring)
        add('silver',kit.loft(rings),True)
        supports=[(x,top),(last,sect['grade']+h)]
        for step in range(1,count-1,3):
            t=y0+step*pitch
            z=top-step*h
            a,b=p(loc,t,z-.014),p(loc,t,z+fixed-.011)
            add('alloy',kit.rod([a,b],.0188,14),True)
            add('silver',kit.revolve(*a[:2],[(b[2]-.061,.024),(b[2]-.015,.026),(b[2],.024)],16),True)
            supports.append((t,z))
        for t,z in supports:
            a=p(loc,t,z)
            add('alloy',kit.revolve(*a[:2],[(z-.011,.059),(z+.009,.059),(z+.015,.052),(z+.017,.038),(z+.061,.033)],20))
        records.append(dict(key=k,index=j,arc_radius=rad,bar_radius=.0242,origin=xyz(*p(loc,x,top)),supports=[xyz(*p(loc,t,z)) for t,z in supports]))
 write(REPORT/'286外阶扶手.json',records)
