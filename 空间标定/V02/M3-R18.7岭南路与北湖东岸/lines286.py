from basis286 import *
if __name__=='__main__':
 for n,func,floor in [(392,shape392,1),(392,shape392,4),(392,shape392,6),(394,shape394,1),(394,shape394,2)]:
    for p in sh.get_parts(sh.orient_polygons(func(floor).simplify(.001))):
        print(n,floor,np.array(p.exterior.coords).tolist())
 print('floor max',end=' ')
 for func in (shape392,shape394):
    t=ground();ix=sh.contains_xy(world(func(1)),*t[:,:,:2].reshape(-1,2).T)
    print(t.reshape(-1,3)[ix,2].max(),end=' ')
 print('done')
