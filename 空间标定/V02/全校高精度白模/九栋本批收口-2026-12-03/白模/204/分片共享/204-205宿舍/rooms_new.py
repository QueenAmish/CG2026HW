"""New room and equipment meshes constrained by the documented dormitory occupancy."""

from suite_rooms import Suites
from white_mesh import Geometry


def bedroom_furniture():
    bed, desk, wardrobe, seat = [Geometry() for _ in range(4)]
    for x in (.057,.861):
        for y in (.086,1.926):
            bed.chamfer_box(x-.024,x+.024,y-.025,y+.025,0.,.857 if y>1 else .719,.010)
        bed.chamfer_box(x-.031,x+.031,.087,1.93,.254,.343,.012)
    for y,z in ((.102,.652),(1.913,.827)):
        bed.chamfer_box(.052,.865,y-.027,y+.027,.32,z,.020)
        for u in (.181,.368,.556,.742):
            bed.tube((u,y,.386),(u,y,z-.048),.008,10)
    for i in range(12):
        p=.187+i*.136
        bed.chamfer_box(.086,.832,p-.030,p+.030,.322,.352,.010)
    bed.chamfer_box(.059,.869,.145,1.869,.351,.518,.054)
    bed.chamfer_box(.101,.816,.222,1.439,.518,.552,.046)
    bed.chamfer_box(.103,.815,1.399,1.485,.547,.579,.026)
    bed.chamfer_box(.165,.774,1.50,1.802,.52,.626,.057)

    front=.665
    wardrobe.chamfer_box(.102,front,.055,.644,.041,1.623,.017)
    for q in (.071,.596):
        wardrobe.chamfer_box(.119,front-.027,q,q+.034,0,.058,.009)
    for v in (.077,.355):
        wardrobe.chamfer_box(front-.006,front+.023,v,v+.253,.118,1.589,.012)
        for h in (.292,.51,1.351,1.46):
            wardrobe.box(front+.022,front+.036,v+.042,v+.19,h,h+.011)
        wardrobe.tube((front+.052,v+.217,.854),(front+.052,v+.217,1.052),.009,12)
        for h in (.861,1.045):
            wardrobe.tube((front+.018,v+.217,h),(front+.057,v+.217,h),.008,10)
    desk.chamfer_box(.097,.697,.644,1.813,.701,.746,.018)
    for v in (.68,1.754):
        desk.chamfer_box(.12,.648,v-.015,v+.016,.015,.703,.011)
        desk.chamfer_box(.122,.312,v-.016,v+.017,.747,1.589,.012)
    for h in (1.082,1.346,1.563):
        desk.chamfer_box(.111,.326,.672,1.769,h,h+.032,.017)
        desk.box(.309,.335,.685,1.761,h+.026,h+.047)
    desk.chamfer_box(.306,.676,1.527,1.754,.482,.697,.015)
    for h in (.528,.637):
        desk.box(.675,.689,1.548,1.731,h-.027,h+.047)
        desk.tube((.704,1.587,h+.011),(.704,1.680,h+.011),.0075,10)
    for k in range(5):
        v=.748+k*.044
        desk.chamfer_box(.124,.266,v,v+.032,1.113,1.275+(k%3)*.023,.005)
    desk.tube((.538,1.715,.747),(.538,1.715,1.005),.012,12)
    desk.tube((.536,1.713,1.002),(.493,1.559,1.071),.011,12)
    desk.chamfer_box(.367,.525,1.503,1.617,1.044,1.096,.021)
    for x in (.89,1.204):
        for y in (1.012,1.367):
            seat.tube((x+(.016 if x>1 else -.02),y,.010),(x,y,.437),.016,12)
    seat.chamfer_box(.854,1.248,.977,1.406,.425,.481,.048)
    for y in (1.015,1.376):
        seat.tube((1.223,y,.42),(1.249,y,.836),.015,12)
    seat.chamfer_box(1.225,1.279,.990,1.405,.658,.836,.038)
    return bed,desk,wardrobe,seat


class FurnishedSuites(Suites):
    def __init__(self,project):
        super().__init__(project)
        self.bed,self.desk,self.cabinet,self.chair=bedroom_furniture()

    def room_services(self,key,left,right,y,z,head):
        ids=super().room_services(key,left,right,y,z,head)
        ctrl,track=Geometry(),Geometry()
        tilt=right-.247
        ctrl.chamfer_box(tilt-.058,tilt+.057,.247,.287,z+1.06,z+1.179,.011)
        for h in (1.084,1.135):
            ctrl.tube((tilt,.279,z+h),(tilt,.295,z+h),.013,12)
        track.tube((left+.229,.443,head-.149),(right-.203,.443,head-.149),.021,14)
        for x in (left+.255,right-.227):
            track.box(x-.031,x+.031,.409,.479,head-.160,head-.025)
        ids += [self.component(key,"fan-and-light-controls",ctrl,material="ceramic",role="equipment",walk=None),
                self.component(key,"window-curtain-track",track,material="metal",role="equipment",walk=None)]
        return ids

    def bath(self,key,left,right,south,north,z):
        ids=super().bath(key,left,right,south,north,z)
        furnishings,mirror=Geometry(),Geometry()
        x=left+.308
        y=south+.068
        furnishings.chamfer_box(x-.22,x+.22,y-.027,y+.037,z+1.033,z+1.673,.013)
        mirror.chamfer_box(x-.189,x+.189,y+.036,y+.047,z+1.081,z+1.629,.014)
        furnishings.tube((right-.33,north-.082,z+1.28),(right-.33,north-.141,z+1.28),.015,12)
        furnishings.tube((right-.73,north-.082,z+1.28),(right-.73,north-.141,z+1.28),.015,12)
        furnishings.tube((right-.33,north-.146,z+1.28),(right-.73,north-.146,z+1.28),.016,12)
        x,y=right-.48,north-.318
        furnishings.chamfer_box(x-.090,x+.090,y-.09,y+.09,z+.001,z+.021,.013)
        for i in range(5):
            at=x-.061+.027*i
            furnishings.box(at-.006,at+.006,y-.065,y+.065,z+.021,z+.023)
        ids += [self.component(key,"mirror-and-drain-fittings",furnishings,material="metal",role="equipment",walk=None),
                self.component(key,"mirror-glass",mirror,material="pane",role="equipment",walk=None)]
        return ids

    def build(self,level,z,head):
        super().build(level,z,head)
        if self.b.tag=="D204":
            import json
            import bpy
            frames=bpy.data.objects[level+"-dormitory-door-sets"]
            frames.data.materials[0]=self.b.materials["metal"]
            frames["source_ids_json"]=json.dumps(["D204-REPAIR","D204-DESIGN"],ensure_ascii=False)
            frames["evidence_state"]="documented"
