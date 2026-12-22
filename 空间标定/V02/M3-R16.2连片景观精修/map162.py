"""Build the offline review index from accepted part IDs, V01 metres and the real camera trajectory."""
from project162 import *
from shapely.geometry import shape,box
import html
def path(shape_obj,close=True):
    q=shape_obj
    if q.is_empty:return ''
    if q.geom_type in ('Polygon','MultiPolygon'):
        if q.geom_type=='MultiPolygon':return ' '.join(path(p)for p in q.geoms)
        return ' '.join([path(q.exterior)]+[path(r)for r in q.interiors])
    if q.geom_type in ('LineString','LinearRing'):
        return 'M'+' '.join(f'{x+84:.1f},{870-y:.1f}' for x,y,*_ in q.coords)+('Z' if q.geom_type=='LinearRing' else '')
    if hasattr(q,'geoms'):return ' '.join([path(p) for p in q.geoms])
    return ''
def make():
    data=read(V02/'M2-全校园体量/校内空间数据.json')
    territory=shape(read(DATA/'连片保护线.geojson')).simplify(.66,preserve_topology=True)
    rec=read(ROOT/'evidence.json')['scope']
    entries={q['code']:q for q in rec}
    view={
        "000002":("60","61"),"000010":("B02","H10","J13","I10"),"000011":("J01","J05","B03","J15","H11"),
        "000037":("B12","I37","H37","J10"),"000038":("B04","B05","H38","I38"),"000049":("F01","N10","N04"),
        "000274":("06","45","13"),"000277":("98","71","73"),"000278":("25","14","15","57","58"),
        "000287":("65","45","11"),"000289":("N10","N03","B14","J08"),"GATE":("N05","N04","F01","N06")}
    xy={};building=[]
    for r in data["mass_outlines"]:
        c=r["part_id"][-6:]
        if c not in entries:continue
        g=shape(r["shape"]);xx,yy=g.centroid.coords[0];xy[c]=(xx+84,870-yy)
        building.append(f'<path data-mass="{c}" d="{path(g)}"/>')
    gat=[p for p in read(WORK/'全景索引.json') if p.get('vertices') and p['id'].startswith('CAMPUS/R07/NORTH/')]
    cen=[.5*(min(p['min'][i] for p in gat)+max(p['max'][i] for p in gat)) for i in range(2)]
    xy['GATE']=(cen[0]+84,870-cen[1])
    ordered=sorted([str(k) for k in entries],key=lambda c:(round(xy[c][1]/22),xy[c][0]))
    T=path(territory)
    svg=['<svg xmlns="http://www.w3.org/2000/svg" role="group" aria-label="连片范围与漫游线路" viewBox="0 0 606 613" fill-rule="evenodd">',
           f'<defs><clipPath id="land"><path d="{T}"/></clipPath></defs>',
           '<rect width="606" height="613" fill="#e8eee8"/>',
           f'<path d="{T}" fill="#ceddbd" stroke="#9bb39a" stroke-width=".9"/>',
           '<g clip-path="url(#land)">',
           '<path d="M-2 0H600V125L320 109L130 95L-2 79Z" fill="#8fbdb8"/>',
           '<g stroke="#f4f2e5" stroke-width="3.5" fill="none" stroke-linecap="round" stroke-linejoin="round">']
    for r in data["roads"]:
        g=shape(r["geometry_local"]).intersection(territory)
        if g.length<2:continue
        svg.append(f'<path d="{path(g)}"/>')
    svg+=['</g><g fill="#7db2ab" stroke="#588d83" stroke-width=".7">']
    for r in data['water']:
        g=shape(r['geometry_local']);x,y=g.centroid.coords[0]
        if not 105<x<310 or y<310:continue
        svg.append(f'<path d="{path(g.simplify(.43))}"/>')
    svg+=['</g><g fill="#729868" opacity=".31">']
    for x,y,z,rx,ry,*_ in read(DATA/'乔木环境输入.json'):
        svg.append(f'<ellipse cx="{x+84:.1f}" cy="{870-y:.1f}" rx="{min(rx,9):.1f}" ry="{min(ry,9):.1f}"/>')
    svg+=['</g><g stroke="#f8f7ed" stroke-width="1.15" fill="#a37a62">',*building,
          '<path d="M259 154h26v3h-26Z"/></g></g>']
    track=read(DATA/'伍沾德堂至北湖轨迹.json')['points']
    line='M'+' '.join(f'{p[0]+84:.2f},{870-p[1]:.2f}' for p in track[::7])
    svg +=[f'<path d="{line}" stroke-width="6.6" stroke="#fffdf7" fill="none" stroke-linecap="round"/>',
           f'<path id="walk" d="{line}" stroke-width="3.9" stroke="#c45934" fill="none" stroke-linecap="round"/>',
           '<circle id="mapcamera" r="4.5" fill="#ea7047" stroke="#fff" stroke-width="1.7" cx="176" cy="404"/>',
           '<g font-family="Microsoft YaHei, sans-serif" font-size="12" fill="#305b57" letter-spacing="2"><text x="158" y="57">珠江</text><text x="237" y="295" transform="rotate(-10 237 295)">北</text><text x="239" y="316" transform="rotate(-10 239 316)">湖</text><text x="344" y="509" font-size="10">松园湖</text></g>',
           '<g fill="#2b5248"><path d="M549 55L541 82L549 77L557 82Z"/><text x="549" y="48" font-family="Georgia" font-size="13" text-anchor="middle">N</text><rect x="464" y="570" width="100" height="2"/><rect x="464" y="566" width="1.2" height="6"/><rect x="563" y="566" width="1.2" height="6"/><text x="514" y="561" font-family="Georgia" font-size="12" text-anchor="middle">100 m</text></g>']
    payload=[]
    for i,c in enumerate(ordered,1):
        x,y=xy[c];r=entries[c]
        svg.append(f'<g data-id="{c}" class="pin" role="button" tabindex="0" aria-label="{r["title"]}" transform="translate({x:.1f} {y:.1f})"><circle r="11.75"/><text y=".5" dominant-baseline="central" text-anchor="middle">{i:02d}</text></g>')
        payload.append(dict(id=c,n=i,name=r['title'],building=r['number'],photo=view[c],
          count=r['mesh_objects'],notes=[{'date':j.get('时期',''),'study':j.get('事件或观察',''),'part':j.get('可确认或采用的部件','')} for j in r['aging']],
          sources=[dict(lab=j[1],uri=j[-1]) for j in r['references'] if j[-1].startswith('https://')]))
    svg+=['</svg>']
    (DATA/'片区导览.svg').write_text('\n'.join(svg),'utf8')
    write(DATA/'片区导览.json',dict(places=payload,track=[[i/24,round(p[0]+84,2),round(870-p[1],2)] for i,p in enumerate(track) if i%6==0]))
if __name__=='__main__':make()
