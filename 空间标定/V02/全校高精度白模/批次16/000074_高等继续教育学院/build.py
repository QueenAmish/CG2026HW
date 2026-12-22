"""Generate the editable seven-storey Building 104 white model from frozen campus inputs."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

from exterior import build_facade, build_roofs
from geometry import Building, CAMPUS
from interior import build_rooms, build_stairs_and_decks
from site_mesh import build_site


def run():
    model = Building()
    route, court_access = build_site(model)
    build_facade(model)
    build_roofs(model)
    build_stairs_and_decks(model, route, court_access)
    build_rooms(model)
    (ROOT / "detail_sample_points.json").write_text(json.dumps(
        {"part_id": CAMPUS["part_id"], **model.samples}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    model.save()
    print(f"Saved {len(model.ids)} registered elements, {len(model.rooms)} rooms, {len(model.paths)} routes.")


if __name__ == "__main__":
    run()
