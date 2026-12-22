"""Design dimensions for the historic teaching-period display."""

import math


LEVELS = (20.73, 24.27, 27.77, 31.27)
EAVE = 34.85
RIDGE = 38.82
WALL = .40
WALL_INSET = .56
DOOR_TOP = 2.19
CORRIDOR_HALF_CLEAR = 1.53
PARTITION_HALF = .105
STAIR_HALF_OPENING = 1.68
STAIR_TREAD = .31
STAIR_COUNT = 10
STAIR_RUN = STAIR_TREAD*STAIR_COUNT


def ceiling_underside(index):
    return LEVELS[index+1]-.185 if index+1<len(LEVELS) else EAVE-.325


class Plan:
    def __init__(self,model):
        self.w, self.d = model.width,model.depth
        self.x0,self.x1 = WALL_INSET,self.w-WALL_INSET
        self.y0,self.y1 = WALL_INSET,self.d-WALL_INSET
        self.cx,self.cy = self.w/2,self.d/2
        self.iw,self.ie = self.x0+WALL,self.x1-WALL
        self.isouth,self.inorth = self.y0+WALL,self.y1-WALL
        self.south_line = self.cy-CORRIDOR_HALF_CLEAR-PARTITION_HALF
        self.north_line = self.cy+CORRIDOR_HALF_CLEAR+PARTITION_HALF
        self.south_depth = self.south_line-PARTITION_HALF
        self.north_depth = self.north_line+PARTITION_HALF
        self.bay_width = (self.x1-self.x0)/12
        self.div = [self.x0+i*self.bay_width for i in range(13)]
        self.step_start = self.north_depth+1.34
        self.step_finish = self.step_start+STAIR_RUN
        self.step_north = self.step_finish+1.58
        self.stair_centres = (self.div[2]+self.bay_width*.58,self.div[10]-self.bay_width*.58)
        self.exterior_entry_x = self.cx
        self.entry_half = 1.58
        self.section_guide_y = self.north_line-.03
        self.room_program = [
            (
                [("west_classroom",0,3,"104 课室","classroom","documented",["E05"]),
                 ("south_study",3,5,"数学自习室","study","inferred",[]),
                 ("foyer",5,7,"南门厅","lobby","inferred",[]),
                 ("registrar",7,9,"教学接待室","office","inferred",[]),
                 ("south_meeting",9,12,"一楼会议室","meeting","documented",["E07"])],
                [("association",0,2,"学会办公室","office","inferred",[]),
                 ("west_stair",2,4,"西端楼梯","stairwell","inferred",[]),
                 ("workshop",4,6,"教学设备室","storage","inferred",[]),
                 ("north_study",6,8,"学生讨论室","meeting","inferred",[]),
                 ("east_stair",8,10,"东端楼梯","stairwell","inferred",[]),
                 ("wc",10,12,"盥洗室","washroom","inferred",[])],
            ),
            (
                [("faculty",0,2,"教研办公室","office","inferred",[]),
                 ("seminar",2,5,"210 研讨会议室","meeting","documented",["E06"]),
                 ("center_office",5,7,"计算科学办公室","office","inferred",[]),
                 ("mathematics",7,9,"数学教研室","study","inferred",[]),
                 ("east_group",9,12,"联合讨论室","meeting","inferred",[])],
                [("research",0,2,"计算工作室","lab","inferred",[]),
                 ("west_stair",2,4,"西端楼梯","stairwell","inferred",[]),
                 ("reference",4,6,"计算科学资料室","library","inferred",[]),
                 ("worktables",6,8,"研究生工作室","office","inferred",[]),
                 ("east_stair",8,10,"东端楼梯","stairwell","inferred",[]),
                 ("wc",10,12,"盥洗室","washroom","inferred",[])],
            ),
            (
                [("west_classroom",0,3,"习题课室","classroom","inferred",[]),
                 ("methods",3,5,"数学方法研讨室","meeting","inferred",[]),
                 ("reading",5,7,"参考阅览室","library","inferred",[]),
                 ("academic",7,9,"教师办公室","office","inferred",[]),
                 ("east_classroom",9,12,"计算数学课室","classroom","inferred",[])],
                [("research",0,2,"计算机练习室","lab","inferred",[]),
                 ("west_stair",2,4,"西端楼梯","stairwell","inferred",[]),
                 ("workspace",4,6,"学生工作室","study","inferred",[]),
                 ("files",6,8,"教学档案室","storage","inferred",[]),
                 ("east_stair",8,10,"东端楼梯","stairwell","inferred",[]),
                 ("wc",10,12,"盥洗室","washroom","inferred",[])],
            ),
            (
                [("west_lab",0,3,"数值计算教室","lab","inferred",[]),
                 ("graduate",3,5,"研究生自习室","study","inferred",[]),
                 ("common",5,7,"教师交流室","meeting","inferred",[]),
                 ("project",7,9,"项目教研室","office","inferred",[]),
                 ("east_lab",9,12,"开放计算工作室","lab","inferred",[])],
                [("resource",0,2,"课程资源室","library","inferred",[]),
                 ("west_stair",2,4,"西端楼梯","stairwell","inferred",[]),
                 ("office",4,6,"研究生办公室","office","inferred",[]),
                 ("equipment",6,8,"备用教学设备室","storage","inferred",[]),
                 ("east_stair",8,10,"东端楼梯","stairwell","inferred",[]),
                 ("wc",10,12,"盥洗室","washroom","inferred",[])],
            ),
        ]

    def room(self, index, side, spec):
        key,a,b,name,use,state,sources = spec
        x0 = self.iw if a==0 else self.div[a]+PARTITION_HALF
        x1 = self.ie if b==12 else self.div[b]-PARTITION_HALF
        y0,y1 = ((self.isouth,self.south_depth) if side=="south"
                 else (self.north_depth,self.inorth))
        if use=="stairwell":
            cx = self.stair_centres[0 if key=="west_stair" else 1]
            opening = (cx-1.56,cx+1.56)
        elif use=="lobby":
            opening = (self.cx-1.52,self.cx+1.52)
        else:
            # A side-biased door leaves an uninterrupted wall for the room's main furniture.
            centre = x1-1.42 if side=="south" else x0+1.42
            half = .67 if use in {"classroom","meeting","lab"} else .56
            opening = centre-half,centre+half
        return {
            "id":f"L{index+1}-{key}", "level":f"L{index+1}","name":name,"use":use,
            "state":state,"layout_state":"inferred","source_ids":sources+["I01"],
            "fixture_ids":[],"bounds_local_m":[x0,x1,y0,y1],"side":side,
            "door_local_interval_m":opening,
        }

    def opening_centres(self,side):
        if side in {"south","north"}:
            return [(self.div[i]+self.div[i+1])/2 for i in range(12)]
        return [self.y0+(self.y1-self.y0)*p for p in (.135,.32,.5,.68,.865)]

