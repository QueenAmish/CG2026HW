from context197 import *
def world(k,p):
 return [*xy(k,p[0],p[1]),p[2]]
def views197():
 # Zone, site, lens, viewing exposure, eye and target, named references.
 shots=[
 ('L01','13','axis','逸仙路 · 榕下停车',34,2.12,(64.59,-67.35,19.82),(67.99,-63.45,19.11),'axisN'),
 ('L02','07','501','501 · 北门日常',27,2.17,(-1.93,13.52,16.93),(.60,7.89,16.46),'501N'),
 ('L03','05','martin','马丁堂 · 西墙停车带',27,1.92,(83.24,20.61,20.47),(88.27,28.96,20.17),'MT-W1'),
 ('L04','10','277','校医院 · 门外服务点',27,1.77,(18.33,20.79,21.07),(22.91,13.97,20.61),'277NW'),
 ('L05','10','279','护养院 · 坡旁导向',30,1.76,(-15.15,4.82,21.19),(-9.47,-1.03,20.62),'279SW'),
 ('L06','04','lib','图书馆 · 树下自习',45,1.96,(135.35,94.42,22.51),(134.90,92.50,21.44),'reading'),
 ('L07','11','306','黑石屋北径 · 折伞',44,3.16,(120.90,-79.29,21.79),(121.52,-81.34,20.91),'reading'),
 ('L08','09','hs','怀士堂 · 西侧林下',30,2.01,(12.85,-108.66,18.72),(7.873,-105.39,17.82),'avenue'),
 ('L09','11','305','希伦高屋 · 檐下护绿',31,2.71,(-6.22,11.91,22.41),(-3.43,6.54,21.65),'305NW'),
 ('L10','10','277','校医院 · 棚下近看',38,2.61,(23.06,17.42,20.99),(24.66,14.50,20.42),'277NW'),
 ('L11','07','501','501 · 车篮与门阶',42,2.02,(.39,11.25,16.50),(2.06,8.71,15.92),'501N'),
 ('L12','13','axis','逸仙路 · 路边与树根',40,2.06,(65.77,-65.87,19.21),(67.16,-62.64,18.63),'axisN'),
 ]
 return {i:dict(id=i,zone=z,site=k,name=t,mm=mm,ev=ev,eye=world(k if i!='L07'else'lib',a),aim=world(k if i!='L07'else'lib',b),ref=r)for i,z,k,t,mm,ev,a,b,r in shots}
def point(camera,r):
 from mathutils import Vector
 camera.data.type='PERSP';camera.data.lens=r['mm'];camera.data.sensor_width=36;camera.data.sensor_fit='HORIZONTAL';camera.data.shift_y=camera.data.shift_x=0
 camera.data.clip_start=.025;camera.data.clip_end=1300.
 camera.location=r['eye'];camera.rotation_euler=(Vector(r['aim'])-Vector(r['eye'])).to_track_quat('-Z','Y').to_euler()
if __name__=='__main__':log197('生活机位',views197())
