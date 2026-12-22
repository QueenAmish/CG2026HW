"""Plot the registered civic plans against the EPSG:32649 frozen footprints."""

import argparse
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "reference"))
from plate_layout import PlatePlan


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def ring(west, south, east, north):
    return [(west, south), (east, south), (east, north), (west, north), (west, south)]


class RegisteredPlan(PlatePlan):
    def __init__(self, frozen):
        corners = frozen["coordinates"][0][:-1]
        # The two frozen inputs start at NW and follow a clockwise cycle.
        southern = sorted(sorted(corners, key=lambda p: p[1])[:2])
        northern = sorted(sorted(corners, key=lambda p: p[1])[2:])
        cycle = [southern[0], southern[1], northern[1], northern[0], southern[0]]
        super().__init__({"type": "Polygon", "coordinates": [cycle]})


def plan_reference(n, own, neighbor):
    """Dimensions from the scale bar and annotations on the civic reference."""
    if n == 204:
        # The annex's west edge is at 419/807 of the indicated 204 projection.
        west = own.length * 419 / 807
        # The 204 verification drawing gives the distance to the 205 south face.
        mid = west + 1.59
        _, vnear = own.uv(*neighbor.xy(mid, 0.0))
        annex_north = vnear - 7.52
        body = [
            (0, 0), (own.length, 0), (own.length, 8.34),
            (own.length - 4.24, 8.34), (own.length - 4.24, 6.72),
            (4.16, 6.72), (4.16, 8.34), (0, 8.34), (0, 0),
        ]
        return body, ring(west, annex_north - 7.33, west + 3.18, annex_north)
    # Trace the 205 neighbour extension on the later 204 verification sheet.
    # The 205 permit locates the addition relative to its straight diagrammatic baseline.
    west = own.length * 355 / 538
    east=own.length
    body=[(0,0),(east,0),(east,8.82),(east-4.49,8.82),(east-4.49,7.05),
          (4.31,7.05),(4.31,8.82),(0,8.82),(0,0)]
    return body, ring(west,own.depth,west+3.10,own.depth+5.80)


def draw(folder):
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    data = read(folder / "campus_input.json")
    n = 204 if data["part_id"].endswith("060") else 205
    id_neighbor = "000059" if n == 204 else "000060"
    other_data = next(row for row in data["nearby_buildings"] if row["part_id"].endswith(id_neighbor))
    own = RegisteredPlan(data["frozen_plan"])
    other_outline = other_data["shape"]
    other = RegisteredPlan(other_outline)
    body, annex = plan_reference(n, own, other)
    fig, ax = plt.subplots(figsize=(9.8, 7.0), layout="constrained")

    def line(points, color, label, style="-", width=1.8):
        x, y = zip(*points)
        ax.plot(x, y, style, color=color, label=label, linewidth=width)

    line(data["frozen_plan"]["coordinates"][0], "#204756", f"{n} frozen R001", "--")
    line(other_outline["coordinates"][0], "#8b9293", f"{409-n} frozen R001", ":", 1.6)
    line([own.xy(*uv) for uv in body], "#db6a29", "Civic plan traced shell / matched south face")
    line([own.xy(*uv) for uv in annex], "#b44230", f"{n} civic elevator + link")
    recovered=folder/"model.json"
    if recovered.exists():
        model=read(recovered)
        line(model["design_ground_outline"]["coordinates"][0], "#247253", "Modeled ground outline", "--", 1.15)
    for road in data["nearby_roads"]:
        if road["osm_id"] in {"way/301016466", "way/301016519", "way/301016547"}:
            line(road["geometry_local"]["coordinates"], "#476b78", road["osm_id"], "-.", 1.2)
    ax.set_xlim(545, 609)
    ax.set_ylim(-216, -153)
    ax.set_aspect("equal")
    ax.set_xlabel("V01 east (m)")
    ax.set_ylabel("V01 north (m)")
    ax.set_title(f"South Campus · {n} civic plan and frozen building alignment")
    ax.grid(color="#e7ebec", linewidth=.6)
    ax.legend(loc="lower left", fontsize=8, title="The civic drawing has a schematic baseline")
    fig.savefig(folder / "轮廓证据同坐标.png", dpi=160)
    plt.close(fig)


def profile(folder):
    import gzip
    import matplotlib.pyplot as plt

    with gzip.open(folder/"site_display.json.gz","rt",encoding="utf-8") as handle:
        data=json.load(handle)
    e=data["entry"]
    fig,ax=plt.subplots(figsize=(9.6,3.6),layout="constrained")
    chain,frozen,display=zip(*e["section"])
    ax.plot(chain,frozen,"--",color="#84878a",label="Frozen surface")
    ax.plot(chain,display,color="#23566f",label="Modeled ground")
    floor=data["floor_z_m"]
    step=e["stair_tread_m"]
    levels=[(-.8,floor),(e["wall_to_top_platform_end_m"],floor)]
    for i in range(e["steps"]):
        x=e["wall_to_top_platform_end_m"]+i*step
        h=floor-i*e["step_rise_m"]
        levels.append((x+step,h))
        levels.append((x+step,h-e["step_rise_m"]))
    ax.plot(*zip(*levels),color="#a04a2f",linewidth=2,label="Finished entry slab and treads")
    ax.annotate(e["road"],xy=(e["shoulder_edge_distance_m"],display[-1]),xytext=(-5,19),
                textcoords="offset points",ha="right",arrowprops={"arrowstyle":"->","color":"#58626a"})
    ax.set_xlabel("Distance from west wall (m)")
    ax.set_ylabel("Project display elevation (m)")
    n=204 if data["part_id"].endswith("060") else 205
    ax.set_title(f"{n} · West entry terrain and step section")
    ax.set_ylim(min(display)-.1,floor+.13)
    ax.grid(color="#e1e5e7")
    ax.legend(loc="lower left",ncols=3,fontsize=8)
    fig.savefig(folder/"入口场地剖面.png",dpi=160)
    plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("building", type=Path)
    building=parser.parse_args().building
    draw(building)
    if (building/"site_display.json.gz").exists():
        profile(building)
