"""Compare actual emitted roots, walk edges, shoreline projection and review images."""
import math

import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps
import shapely
from shapely.geometry import LineString, Point, Polygon, box, shape

from camera_fit152 import camera_vectors, project
from site152 import BASE_SHA, CHECK, DATA, DISPLAY_Z, PREVIEW, R151, ROOT, WORK, digest, read, write

FG="#163c34"
SUB="#4c6057"
BG="#f4f2e9"
SEAM="#d4d8ce"


def font(px,bold=False):
    return ImageFont.truetype("C:/Windows/Fonts/msyhbd.ttc" if bold else "C:/Windows/Fonts/msyh.ttc",px)


def image(path):
    with Image.open(path) as src: return src.convert("RGB")


def proof_sheet(out,title,subtitle,rows,labels=("R15.1 旧版","R15.2 修订"),width=1818):
    gutter=21; margin=38; tile=(width-margin*2-gutter)//2
    pairs=[(title0,note,image(a),image(b)) for title0,note,a,b in rows]
    sizes=[round(tile*max(a.height/a.width,b.height/b.width)) for _,_,a,b in pairs]
    sheet=Image.new("RGB",(width,148+sum(h+98 for h in sizes)),BG)
    draw=ImageDraw.Draw(sheet)
    draw.text((margin,18),title,fill=FG,font=font(42,True))
    draw.text((margin,78),subtitle,fill=SUB,font=font(23))
    draw.line((margin,121,width-margin,121),fill=SEAM,width=2)
    y=137
    for (caption,note,a,b),h in zip(pairs,sizes):
        draw.text((margin,y),caption,font=font(24,True),fill=FG)
        for i,pic in enumerate((a,b)):
            x=margin+i*(tile+gutter)
            draw.text((x,y+34),labels[i],fill=SUB,font=font(18))
            thumbnail=ImageOps.contain(pic,(tile,h),Image.Resampling.LANCZOS)
            sheet.paste(thumbnail,(x+(tile-thumbnail.width)//2,y+61+(h-thumbnail.height)//2))
        draw.text((margin,y+h+67),note,fill=SUB,font=font(18))
        y+=h+98
    sheet.save(out,quality=94,subsampling=0,optimize=True)


def geometry_proof():
    valid=shapely.from_wkb((DATA/"草地有效范围.wkb").read_bytes())
    shore=read(DATA/"北湖岸线版本.geojson")["features"]
    water=shape(shore[2]["geometry"])
    sample=np.load(WORK/"保存实物叶根抽样.npz")
    audit={}
    for key in ("root","tip","low","palm"):
        p=sample[key][:,:2]
        wet=shapely.intersects_xy(water,p[:,0],p[:,1])
        outside=~shapely.intersects_xy(valid,p[:,0],p[:,1])
        distances=shapely.distance(shapely.points(p[outside]),valid) if outside.any() else np.array([0.])
        audit[key]={"sample_count":len(p),"inside_water":int(wet.sum()),"outside_turf_domain":int(outside.sum()),
                    "max_outside_turf_domain_mm":float(distances.max()*1000)}
        if key in ("root","low","palm"): assert not wet.any(),(key,p[wet][:4])
        if key in ("root","low"): assert distances.max()<.009,(key,distances.max())
    # Compare the plan support of the old square seed patches with the new feathered kernels
    # at the two edge strips shown in the user's review. These are nominal kernel envelopes.
    roi=box(171.9,632.,184.5,644.1).intersection(valid)
    old_raw=[]
    for key in ("contact","beds"):
        with np.load(WORK/(key+"_旧草.npz")) as d:
            for (x,y,z),rpy,scale in zip(d["xy_z"],d["rot"],d["scale"]):
                if not (170<x<186 and 630<y<646): continue
                basis=np.array([[math.cos(rpy[2]),-math.sin(rpy[2])],[math.sin(rpy[2]),math.cos(rpy[2])]])
                quad=np.array([[-1,-1],[1,-1],[1,1],[-1,1]])*.30*scale[:2]
                old_raw.append(Polygon(quad@basis.T+[x,y]))
    old_cover=shapely.union_all(old_raw).intersection(roi)
    out=np.load(WORK/"保存草芯布置.npz")
    groups=[]
    for val in out.values():
        rows=val[(val[:,0]>170)&(val[:,0]<186)&(val[:,1]>630)&(val[:,1]<646)]
        groups.extend(shapely.buffer(shapely.points(rows[:,:2]),rows[:,3],quad_segs=12))
    new_cover=shapely.union_all(groups).intersection(roi)
    assert new_cover.area>old_cover.area
    return {"dry_soft_boundaries":audit,"north_walk_edge":{"area_m2":roi.area,
            "old_nominal_patch_coverage":old_cover.area/roi.area,"new_nominal_patch_coverage":new_cover.area/roi.area}}


def projection_proof():
    f=read(DATA/"校方北湖照片机位.json")
    shore=read(DATA/"北湖岸线版本.geojson")["features"]
    eye=np.asarray(f["eye_xyz"])
    fx=f["lens_36mm_sensor_mm"]*1000/36
    yy=f["yaw_east_of_north_deg"]; pitch=f["pitch_deg"];_,_,forward=camera_vectors(yy,pitch)
    control=np.vstack(f["water_edge_input_px"])
    results={}
    for label,j in (("old_display",1),("new_display",2)):
        coords=np.array(shape(shore[j]["geometry"]).exterior.coords[:-1])
        xyz=np.c_[coords,np.full(len(coords),DISPLAY_Z)]
        # Intersect edges at the metric near plane for very close foreground corners.
        front=(xyz-eye)@forward
        clipped=[]
        for i,q in enumerate(xyz):
            prev=xyz[i-1];p0=front[i-1];p1=front[i]
            if (p0>.09)!=(p1>.09): clipped.append(prev+(q-prev)*((.09-p0)/(p1-p0)))
            if p1>.09: clipped.append(q)
        uv=project(np.asarray(clipped),eye,yy,pitch,fx)
        area=Polygon(uv).intersection(box(0,0,1000,667))
        readings=[]
        for x,y in control:
            line=area.intersection(LineString([(x,0),(x,667)]))
            top=line.bounds[1]
            readings.append({"reference_px":[x,y],"plan_reprojection_y_px":float(top),"error_px":float(top-y)})
        results[label]={"width_control_error_rms_px":float(np.sqrt(np.mean([p["error_px"]**2 for p in readings]))),
                        "controls":readings}
    return results


def output_images():
    old_dir=PREVIEW/"同照明原版";new_dir=PREVIEW/"成品"
    a=read(old_dir/"出图相机与指纹.json");b=read(new_dir/"出图相机与指纹.json")
    assert a["model"]==BASE_SHA and b["model"]==read(CHECK/"最终装配记录.json")["scene_sha256"]
    def shot(k):
        o,n=a["views"][k],b["views"][k]
        assert o["size"]==n["size"] and np.allclose(o["matrix"],n["matrix"]) and o["lens_mm"]==n["lens_mm"]
        paths=old_dir/o["filename"],new_dir/n["filename"]
        assert digest(paths[0])==o["sha256"] and digest(paths[1])==n["sha256"]
        return paths
    new_photo=new_dir/b["views"]["F01"]["filename"]
    original=R151/"工作/影像/管院校园风光_北门与北湖.jpg"
    assert original.is_file()
    proof_sheet(WORK/"校方原照与R15.2同向实景对照.jpg","北湖两岸 · 从湖南端看北门",
                "以两条水线和远端牌坊的五个可见柱顶校正视向，机位与时刻为估计。",
                [("水面、石岸、双排棕榈与近侧花园","拍摄采样为 1000 × 667 像素，成品保留相同宽高比。",original,new_photo)],
                ("中山大学管理学院公开照片","R15.2 实际保存场景"))
    proof_sheet(PREVIEW/"01_北湖岸线返工对照.jpg","北湖岸线、棕榈和倒影",
                "前后采用同一相机、视角、曝光与日间环境，观察地物形状和近远关系。",
                [("原长轴观察机位","修订后水线接至石岸，左右叶列与水中倒影连续。",*shot("F02")),
                 ("北端回看学人馆","两岸的陆侧植床、低矮地被、石岸压顶和水体可分别辨认。",*shot("F05"))])
    proof_sheet(PREVIEW/"02_草坪及步道同机位对照.jpg","从路边近看短草",
                "使用相同相机和照明核查路缘、树下草地、叶片倾向和较远的草底。",
                [("离地近景","连续叶缘接入石铺，检查旧方片空隙和草根落位。",*shot("F03")),
                 ("由北湖转入广场","通路两侧保留可维护的短草与分区植床。",*shot("N04"))])
    swatch=read(CHECK/"修剪草叶与草底颜色联动复验.json")
    assert swatch["passed"] and swatch["source"]==b["model"]
    local=WORK/"草叶草底联动"
    proof_sheet(PREVIEW/"04_草叶和草底色调联动.jpg","同一处草坪的草叶与草底",
                "北门路缘固定机位裁窗，光照和曝光一致。偏枯黄状态仅用于检查两个材质层的响应。",
                [(k,"同一组季相参数分别作用于近景叶片和下方根层。",local/(k+"_实体叶.png"),local/(k+"_草底.png"))
                 for k in ("青绿","偏枯黄")],labels=("完整叶层","暂时隐藏实体短草"),width=1140)
    return {"scene_sha256":b["model"],"sha256_by_view":{k:v["sha256"] for k,v in b["views"].items()},
            "verified_pairs":["F02","F03","F05","N04"]}


def run():
    geom=geometry_proof()
    camera=projection_proof()
    images=output_images()
    write(CHECK/"实景与草地边界复验.json",{"geometry":geom,"camera":camera,"renders":images})
    print("visual and root comparison",geom,camera["new_display"]["width_control_error_rms_px"],flush=True)


if __name__=="__main__":
    run()
