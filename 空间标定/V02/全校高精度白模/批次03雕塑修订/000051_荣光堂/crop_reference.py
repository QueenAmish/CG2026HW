"""Record a pixel-exact crop of the photographed bust and the existing scene anchor."""

import hashlib
import json
from pathlib import Path
from urllib.parse import quote

from PIL import Image

HERE=Path(__file__).resolve().parent
OLD=HERE.parents[1]/"批次03"/"000051_荣光堂"
STUDY=HERE/"私有取证"
ORIGINAL=STUDY/"rg_interview_3081_1.jpg"
CROP=STUDY/"RG_20190529_zhong_bust_front.png"
ORIGINAL_SHA="d94102fd7badb7ab2cbdcac2bb916605951921a4e7691cca772e404fc0ec3e79"
CROP_BOX=(231,235,491,542)
IMAGE_URL="https://lingnan.sysu.edu.cn/sites/default/files/inline-images/"+quote("微信图片_20250403082818.jpg")
SECOND_PEER=STUDY/"RG_LN188_p21_xref821.jpx"
SECOND_CROP=STUDY/"RG_20181206_zhong_bust_color.png"
LN188_PAGE="https://www.luaa.hk/sites/default/files/notice/ln188_web_all_0.pdf#page=21"
SECOND_SHA="ee8b888246d047b69bdab2ac0ab96a169ff980db4818c143816afe6a0bb4c5d6"
SECOND_BOX=(43,7,193,196)


def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f,"sha256").hexdigest()


def secondary_source():
    if sha(SECOND_PEER)!=SECOND_SHA:
        raise ValueError("The embedded alumni photograph does not match xref 821")
    with Image.open(SECOND_PEER) as im:
        extent=im.size
        clip=im.crop(SECOND_BOX)
        clip.save(SECOND_CROP)
    return {"id":"RG-LN188-BUST","publisher":"香港岭南大学同学会《岭南通讯》",
        "page":LN188_PAGE,"pdf_sha256":"a9c581e8cee6485342d0b5e7c06dde3debde6778b1b49a2d4c0f127f4c6ddb96",
        "where":"第 188 期，第 21 PDF 页／印刷第 19 页右上原始内嵌位图 xref 821",
        "circa":"行程始于 2018-12-06，2019-07 原刊；照片日期按本次访问推定",
        "relative_view":"独立彩色实拍，依旧为近正面，镜头相对俯视；可补证肩部、石台和同一室内，非完整侧视",
        "identity":"与校方 3081 黑白图的圆眼镜、领带、衣襟外形、石台铭文、菱形墙板与竖纹护墙一致。正文明确访客休息室在西餐厅同一层",
        "original_file":SECOND_PEER.relative_to(HERE).as_posix(),"original_dimensions":list(extent),
        "original_sha256":SECOND_SHA,"crop_file":SECOND_CROP.relative_to(HERE).as_posix(),
        "crop_pixel_box_left_top_right_bottom":list(SECOND_BOX),"crop_dimensions":list(clip.size),
        "crop_sha256":sha(SECOND_CROP),"watermark":"主体区域未见商业水印",
        "image_processing":"直接解码 PDF 内嵌 JPEG2000，原像素矩形裁切，无色彩修改或生成",
        "rights":"校友会公开刊物，未查到图片作者和开放复用授权。仅作证据核对及私有候选。"}


def main():
    before=sha(ORIGINAL)
    if before!=ORIGINAL_SHA:
        raise ValueError("Official photograph bytes differ from the recorded source")
    with Image.open(ORIGINAL) as raw:
        extent=raw.size
        crop=raw.crop(CROP_BOX)
        crop.save(CROP)
    references=json.loads((OLD/"model.json").read_text(encoding="utf-8"))
    room=next(row for row in references["rooms"] if row["id"]=="L1-HISTORY")
    basis=references["basis"]
    x,y,*_=next(q["point_local"] for q in references["landmarks"] if q["id"]=="zhong_rongguang")
    z=14.06
    world=[basis["origin_xy"][i]+x*basis["local_east"][i]+y*basis["local_north"][i] for i in (0,1)]
    data={
      "part_id":references["part_id"],"entity_id":references["entity_id"],"geometry_revision":references["geometry_revision"],
      "source":{
        "id":"RG-INTERVIEW","publisher":"中山大学岭南学院公关办","page":"https://lingnan.sysu.edu.cn/article/3081",
        "photo_url":IMAGE_URL,"other_event_record":"https://lingnan.sysu.edu.cn/article/3224",
        "caption":"正文题注「杨竞初先生」；人物左后方为刻有钟荣光博士的独立台座",
        "shot_date":"2019-05-29（同场采访由校方后续刊文日期支持，本张无原始拍摄 EXIF 复核）",
        "published_date":"2025-04-03","relative_view":"头胸近正面，略露侧面；拍摄世界方位未知",
        "original_file":ORIGINAL.relative_to(HERE).as_posix(),"original_dimensions":list(extent),"original_sha256":before,
        "crop_file":CROP.relative_to(HERE).as_posix(),"crop_pixel_box_left_top_right_bottom":list(CROP_BOX),
        "crop_dimensions":list(crop.size),"crop_sha256":sha(CROP),
        "image_processing":"原始像素轴对齐硬裁切，PNG 无损保存；无拉伸、颜色调整、补画或水印处理",
        "watermark":"入选区域未见商业水印",
        "rights":"校方公开刊文，页脚版权归中山大学岭南学院，摄影署名和开放复用许可未查到。仅私有取证，外部服务使用由主审按授权判断。"
      },
      "anchor":{
        "room_id":"L1-HISTORY","old_blend_sha256":sha(OLD/"model.blend"),
        "local_plinth_top_xyz_m":[x,y,z],"campus_plinth_top_xyz_m":[*world,z],
        "plinth_floor_z_m":13.12,"old_bust_bottom_z_m":14.059,"old_bust_top_approx_z_m":14.825,
        "desired_front_local":[0.,-1.,0.],"desired_front_campus":[-basis["local_north"][0],-basis["local_north"][1],0.],
        "source_status":"建筑项目白模锚点，实际展陈点位、高度与姿态待核",
        "bust_component_ids":[q for q in room["fixture_ids"] if q.startswith("L1-HISTORY.zhong_rongguang.")],
        "preserved_plinth_component_ids":[q for q in room["fixture_ids"] if q.startswith("L1-HISTORY.zhong_portrait_pedestal.")],
        "historic_courtyard":"历史 2021 图层独立关闭；石狮与室内胸像不是同一替换事项"
      }
    }
    if SECOND_PEER.is_file():
        data["additional_sources"]=[secondary_source()]
    (HERE/"输入与锚点.json").write_text(json.dumps(data,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(json.dumps({"crop":str(CROP),"sha256":data["source"]["crop_sha256"],"anchor":data["anchor"],
                     "additional_sources":data.get("additional_sources",[])},ensure_ascii=False))


if __name__=="__main__":
    main()
