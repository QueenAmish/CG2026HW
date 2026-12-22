from sites28 import *
ZONE=W/'松园路西口R18.10'
IN=ZONE/'测量'
OUT=ZONE/'回读'
FRAMES=ZONE/'同机位'
LOCAL=ZONE/'工程'
FINAL=LOCAL/'南校园_松园路西口R18.10.blend'
for f in (ZONE,IN,OUT,FRAMES,LOCAL):f.mkdir(parents=True,exist_ok=True)
oldcamera=read(PR/'原位/07_松园路_0277_22_总图.json')
C=np.array(oldcamera['camera'])
cams={'松园路向东':(list(C[:3,3]),list(C[:3,3]-C[:3,2]*20),oldcamera['lens'],115.),
      '林缘斜俯':([404.,267.,59.],[428.7,295.2,11.7],30.,120.),
      '西门朝小径':([440.,293.2,12.9],[426.,289.6,13.1],28.,104.),
      '路口往食堂':([420.,285.2,14.07],[440.,290.,12.8],30.,96.)}
