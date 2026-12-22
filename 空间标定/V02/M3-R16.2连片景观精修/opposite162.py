"""A small supplementary OSM snapshot used only to anchor the Pearl River far-bank silhouette."""
from project162 import *
from urllib.request import Request,urlopen
import gzip
P=WORK/'北向远景.osm.json.gz'
URL="https://api.openstreetmap.org/api/0.6/map.json?bbox=113.28562,23.10668,113.30329,23.11765"
def main():
    if not P.exists():
        with urlopen(Request(URL,headers={"User-Agent":"SYSU-CampusLandscapeSchoolProject/1.0 (background geometry)"}),timeout=26) as r:
            a=r.read(24000001)
            if len(a)>24000000:raise ValueError("Too large")
            root=json.loads(a)
            assert root["elements"] and "openstreetmap" in root["generator"].lower()
        P.write_bytes(gzip.compress(a))
    root=json.loads(gzip.decompress(P.read_bytes()))
    from collections import Counter
    print(P.name,len(root['elements']),Counter(x["type"] for x in root['elements']),sum(1 for w in root['elements'] if w.get("tags",{}).get("building")))
    print([x.get('tags',{}).get('name') for x in root['elements'] if x.get('tags',{}).get('natural')=='water'][:8])
    write(DATA/'对岸来源.json',dict(url=URL,hash=digest(P),attribution="© OpenStreetMap contributors",terms="https://www.openstreetmap.org/copyright",license="ODbL",timestamp=root.get("osm3s",{}).get("timestamp_osm_base"),role="distant context display only"))
if __name__=='__main__':main()
