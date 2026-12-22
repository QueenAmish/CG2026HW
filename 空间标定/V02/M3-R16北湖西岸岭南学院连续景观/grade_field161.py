import numpy as np
def smooth(a):
    t=np.clip(a,0,1)
    return t*t*(3-2*t)

def profile(p):
    x,y,z=p.T
    # Blend from the full stair toe to the west path. Hold the landing at 426.85 and
    # the already joined north rotunda platform. Keep the route's longitudinal pitch.
    axis=52.521097+.21125*(y-426.2375)
    u=(x-43.1)/np.maximum(axis-43.1,2.)
    s=(y-426.2375)/.9784
    road=np.interp(s,[-18.,-15.,-13.,-11.,-8.,-4.,0.,5.,10.,14.,17.,20.,23.,25.],
             [10.63,10.69,10.7,10.63,10.37,9.829,9.258,8.51,7.76,7.22,6.91,6.78,6.41,6.28])
    toe=np.interp(y,[411.,420.,427.,432.,437.,441.,444.,446.75,451.],[9.,8.968,8.942,8.941,8.919,8.875,8.815,8.735,8.32])
    f=np.clip(u,0,1)
    # A monotonic eased section leaves both ends slightly crowned, without a level middle shelf.
    q=.67*f+.33*f*f*(3-2*f)
    target=toe*(1-q)+road*q
    blend=smooth((y-428.0)/4.8)*smooth((450.6-y)/5.4)*smooth((x-42.3)/1.55)*smooth((axis-x-.95)/1.42)
    blend*=smooth((z-7.45)/.85)+smooth((x-47.)/5.2)*(1-smooth((z-7.45)/.85))
    v=z+blend*(target-z)
    # Second shoulder between the south wing and the entrance. Keep the surveyed east-toe edge in place.
    w=smooth((y-410.9)/4.0)*smooth((424.1-y)/3.65)*smooth((x-42.15)/1.42)*smooth((axis-x-.95)/1.55)
    v+=w*(target-v)
    # The C flight is on a separate slab. Restore a supported landing on its outer edge.
    u=(x-50.428486)*.997877+(y-461.61105)*.06506
    t=-(x-50.428486)*.06506+(y-461.61105)*.997877
    band=smooth((u+1.6)/1.96)*smooth((6.02-u)/2.25)*smooth((t+2.8)/2.54)*smooth((5.25-t)/2.48)
    level=6.310-.012*(u-3.74)+.004*(t-1.22)
    return v+band*(level-v)

