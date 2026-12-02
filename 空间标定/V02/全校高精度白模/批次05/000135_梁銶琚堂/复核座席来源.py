"""Compare only the structural seat counts of the official files and public chooser."""

import hashlib
import json
import re
from pathlib import Path

import fitz
import numpy as np
from PIL import Image


HERE=Path(__file__).resolve().parent
ARCHIVE=HERE/"取证暂存"
PAGE="https://giving.sysu.edu.cn/gm.action?id=61"
DIAGRAM="https://giving.sysu.edu.cn/admin/upload/image/20240613/20240613162004_660.jpg"
COLUMNS=(
    (68,86,104,122,140,158,176,194,212,230,250,268),
    (306,324,342,360,378,396,414,432,450,470,488,506,524,542,560,578,596,613,631,649,667,685,703,721,739,757,775),
    (810,828,846,864,882,900,918,936,954,972,990,1009),
)


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def map_rows(filename):
    rgb=np.asarray(Image.open(filename).convert("RGB"))
    rows={}
    # Only dark ruled boxes with a coloured seat fill count. The left row labels,
    # empty grey-rule grid and coloured annotation outside the seat cells are ignored.
    for row,y in enumerate([131+20*i for i in range(15)]+[496+20*i for i in range(10)],1):
        counts=[]
        for band in COLUMNS:
            count=0
            for a,b in zip(band,band[1:]):
                inside=np.median(rgb[y+3,a+3:b-3,:],axis=0)
                top=np.min(np.mean(rgb[max(131,y-1):y+2,a+4:b-4,:],axis=2),axis=0)
                base=np.min(np.mean(rgb[y+19:y+22,a+4:b-4,:],axis=2),axis=0)
                count+=int(np.mean(top<100.)>.6 and np.mean(base<100.)>.6 and min(inside)<234.)
            counts.append(count)
        rows[row]=counts
    return rows


def old_floor_numbers():
    with fitz.open(ARCHIVE/"2018附件_结构阅读1.pdf") as doc:
        words=doc[0].get_text("words")
    anchors=[y[1] for y in words if y[0]<51 and y[1]>112 and re.fullmatch(r"第[一二三四五六七八九十]+排",y[4])]
    numeric=[p for p in words if 43<p[0]<595 and re.fullmatch(r"\d{1,2}",p[4]) and 1<=int(p[4])<=55]
    numbers={y:[] for y in sorted(anchors)}
    for seat in numeric:
        near=min(numbers,key=lambda y:abs(seat[1]-y))
        if abs(seat[1]-near)<1.3:
            numbers[near].append(int(seat[4]))
    return [len(values) for values in numbers.values()]


def main():
    chart=ARCHIVE/"2024基金会_礼堂一楼座区原图.jpg"
    per_row=map_rows(chart)
    chooser=read(ARCHIVE/"基金会公开选座结构汇总.json")
    static_per_zone={z:sum(per_row[k][i%3] for k in (range(1,16) if i<3 else range(16,26)))
                     for i,z in enumerate("ABCDEF")}
    static_total=sum(static_per_zone.values())
    eligible=sum(v["eligible"] for v in chooser.values())
    reserved=sum(v["reserved"] for v in chooser.values())
    assert (eligible,reserved,static_total)==(911,60,977)
    differences=[]
    for i,code in enumerate("ABCDEF"):
        scanned={r["listed_row"]:r["eligible"]+r["reserved"] for r in chooser[code]["non_personal_structure_rows"]}
        for k in (range(1,16) if i<3 else range(16,26)):
            a,b=per_row[k][i%3],scanned.get(k,0)
            if a!=b:
                differences.append(dict(zone=code,row=k,static_colored_boxes=a,chooser_listed_boxes=b))
    assert differences==[dict(zone="C",row=1,static_colored_boxes=6,chooser_listed_boxes=0)]
    older=old_floor_numbers()
    assert older==[43]*3+[35]*5+[43]*4
    docs={
        "part_id":"SYSU-SC-DRAFT-PART-000135",
        "facility_2026":dict(reported_total=1433,reported_floor_1=981,reported_floor_2=462,subtotal_sum=1443,
                             discrepancy=10,state="official_source_contains_difference",evidence_id="LQ-FACILITY26"),
        "saved_display_model":dict(L1_individually_tagged=981,L2_individually_tagged=462,total=1443,
                                   review_basis="2026 printed floor subtotals, physically modelled, no official total adjudication"),
        "fundraising_ground_seating_scope":{
            "public_project_url":PAGE,"static_diagram_url":DIAGRAM,"static_diagram_sha256":sha(chart),"static_count":static_total,
            "static_by_zone":static_per_zone,"static_groups_25_rows":per_row,
            "chooser_count":eligible+reserved,"eligible":eligible,"explicitly_reserved":reserved,
            "reserved_B_rows":{"1":18,"7":21,"8":21},"calculated_A_F_differences":differences,"public_chooser_configuration":chooser,
            "date_note":"2024 archive image, public selector downloaded during 2026-12 review",
            "limits":"Only the first-floor campaign map. A missing selector entry gives no independent evidence that the physical seat was removed."},
        "historic":dict(early_total_from_official_pricing=1457,archive_2018_L2_numbered_layout=older,
                        archive_2018_L2_sum_of_numbered_cells=sum(older),
                        earlier_2018_ground_floor="25 rows, three banks, aisle after row 15, attendee overlays leave some labels unreadable"),
        "unresolved": "A chooser subtotal of 971 plus the later floor-2 entry of 462 equals the 2026 overview 1433, but the date and activity scope differ. No post-renovation full two-floor seat register resolving all values was public in the checked sources.",
    }
    (HERE/"礼堂容量来源复核.json").write_text(json.dumps(docs,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print("Legacy balcony 476 numbered cells; fundraising map 977; selector 971; model 1443; document total 1433")


if __name__=="__main__":
    main()
