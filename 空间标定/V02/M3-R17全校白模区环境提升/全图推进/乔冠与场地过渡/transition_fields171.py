"""Build the same-coordinate canopy evidence, clearance masks, and precise root support."""

import hashlib
import json
from pathlib import Path
import zipfile

import numpy as np
from PIL import Image
from rasterio.features import rasterize
from rasterio.io import MemoryFile
from rasterio.transform import from_origin
from rasterio.warp import Resampling, reproject
from scipy.ndimage import distance_transform_edt, gaussian_filter
import shapely as sh
from shapely.geometry import LineString, Point, Polygon, box, shape


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
V02 = ROOT.parent
R09 = V02 / 'M3-核心区步行接合R09'
RAW = V02.parents[1] / '资料/南校园_空间标定补充数据.zip'
GIS = R09 / '冻结空间索引.json'
LEDGER = ROOT / '实景精修/台账/全校部件XY.json'
INDEX = ROOT / '工作/精修/分栋查地/总装前通路复核/场地索引.json'
OLDLAYOUT = ROOT / '园林/布局草案/layout_fields.npz'
ACTUAL = HERE / '现行实例树位.npz'
ACTUAL_INDEX = HERE / '现行实例树位.json'
ORTHO = ROOT / '园林/本机正射取证/正射_工作站.png'
ORTHO_INDEX = ORTHO.with_name('正射拼接索引.json')
SCOPE = Polygon([(-301., 660.), (821., 660.), (831., -660.), (-293., -660.)])
ORIGIN = (734809.8384190148, 2556389.1946327644)
ZONES = (
    ('马岗顶至东区林带', (210., 13., 525., 351.)),
    ('东侧宿舍及运动场外围', (530., 95., 824., 473.)),
    ('北湖—松园湖与北边型体', (-80., 324., 600., 650.)),
    ('园东湖外缘与东南运动区', (304., -277., 743., 93.)),
    ('校园中轴与历史红楼', (-178., -294., 222., 320.)),
    ('西段校道与体量接边', (-301., -392., -113., 125.)),
    ('南部教学至南边树带', (-307., -641., 244., -270.)),
)

HARD_EXTRA = {
    '道路/道路与水面避让.geojson': {'paving', 'water'},
    '道路/R17片区道路与岸缘避让.geojson': {'paving', 'bank_stone'},
    '道路/园西湖桥避让.geojson': set(),
    '道路/西湖桥头步路/桥头实铺与草木避让.geojson': set(),
    '道路/校道实景层次/校道实面园林避让.geojson': set(),
    '道路/松园湖接回/松园湖硬面与树草排让.geojson': {'paving', 'threshold', 'water'},
    '园林/接地复筛/保存版继承硬面.geojson': set(),
    '园林/接地复筛/最新接地排让.geojson': {'hard', 'paving', 'water', 'stair', 'threshold'},
}
PLANT_PROTECTION = {
    '园林/园东湖对岸近水线/园东湖对岸补植与开敞口.geojson': set(),
    '园林/园东湖岸树群/园东湖上木与岸边约束R3.geojson': set(),
    '园林/北湖标志群落/北湖标志种植排让.geojson': set(),
    '园林/一教西廊老树/348两楼联立根颈避让R4.geojson': set(),
    '园林/黑石屋西林/黑石屋西林草皮避让R2.geojson': set(),
    '园林/西区餐厅林缘/餐厅林缘草皮避让.geojson': set(),
}


def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def sha(path):
    with path.open('rb') as file:
        return hashlib.file_digest(file, 'sha256').hexdigest()


def write(path, payload):
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2, allow_nan=False) + '\n', encoding='utf-8')


def merged(shapes):
    return sh.union_all([g for g in shapes if not g.is_empty], grid_size=.015)


def features(files, margins=0.):
    result, receipt = [], {}
    for name, types in files.items():
        path = ROOT / name
        receipt[name] = {'sha256': sha(path), 'features': 0}
        for row in read(path)['features']:
            props = row['properties']
            kind = props.get('kind', props.get('type', ''))
            if types and kind not in types:
                continue
            g = sh.make_valid(shape(row['geometry']))
            if g.is_empty:
                continue
            if g.geom_type == 'Point':
                width = float(props.get('radius_m', props.get('root_radius_m', .8)))
                g = g.buffer(max(.40, width))
            elif g.geom_type in {'LineString', 'MultiLineString'}:
                g = g.buffer(.75)
            if margins:
                g = g.buffer(margins)
            result.append(g)
            receipt[name]['features'] += 1
    return result, receipt


def semantics(item):
    material = [str(s).lower() for s in item['slots']]
    key = item['key'].lower()
    name = item['name'].lower()
    hard_terms = ('r17 路水', '运动场', '花岗岩', 'paving', 'asphalt', '体育场', '停车',
                  'brick', '铺石', '石板', '步道', '人行', '石墙', 'concrete', '踏步', '广场')
    soft_terms = ('校园土草过渡', '叶屑', '根土', '草坡', '植土', '泥土', 'earth', 'soil', 'grass')
    wet_terms = ('水面', '缓波', 'surface/water', 'surface/lake', 'pond water', 'water display')
    result = []
    for slot in material:
        if any(word in name or word in slot for word in wet_terms):
            result.append(3)
        elif any(word in slot for word in hard_terms) or key.endswith(('/1','/3')) and key.startswith('campus/terrain/'):
            result.append(2)
        elif any(word in slot for word in soft_terms) or key.endswith('site/soil-rejoin'):
            result.append(1)
        else:
            result.append(0)
    return np.asarray(result, dtype=np.int8)


def support_kind(row, mesh):
    lookup = semantics(row)
    slots = mesh['mat']
    safe = np.clip(slots, 0, max(0, len(lookup) - 1))
    role = lookup[safe] if len(lookup) else np.zeros(len(slots), dtype=np.int8)
    return np.where(slots >= 0, role, 0)


def tile(row):
    return INDEX.parent / (row['file'] + '.npz')


class Grid:
    def __init__(self):
        with np.load(OLDLAYOUT) as data:
            self.x, self.y = (float(v) for v in data['upper_left_xy_m'])
            self.pitch = float(data['pixel_m'])
            self.shape = data['area'].shape
            self.owner = data['part_owner']
            self.parts = data['part_ids']
        self.transform = from_origin(self.x, self.y, self.pitch, self.pitch)

    def raster(self, geometry):
        return rasterize([(geometry, 1)], out_shape=self.shape, transform=self.transform, dtype='uint8').astype(bool)

    def positions(self, rows, columns):
        return np.column_stack((self.x + (columns + .5)*self.pitch, self.y - (rows + .5)*self.pitch))

    def indices(self, xy):
        return np.floor((self.y - xy[:, 1])/self.pitch).astype(int), np.floor((xy[:, 0] - self.x)/self.pitch).astype(int)

    def image(self):
        note = read(ORTHO_INDEX)
        a, _, _, d = note['bounds_local_xy_m']
        source = np.asarray(Image.open(ORTHO).convert('RGBA'))
        x = np.floor((self.x + (np.arange(self.shape[1])+.5)*self.pitch-a)/note['pixel_size_xy_m'][0]).astype(int)
        y = np.floor((d-self.y + (np.arange(self.shape[0])+.5)*self.pitch)/note['pixel_size_xy_m'][1]).astype(int)
        source = source[np.clip(y, 0, source.shape[0]-1)[:,None], np.clip(x, 0, source.shape[1]-1)[None,:]]
        r,g,b,alpha = np.moveaxis(source.astype('float32'),-1,0)
        valid = alpha >= 245
        green = valid & (g >= 1.05*r) & (g >= 1.035*b) & (g < 167)
        return valid, green

    def scans(self):
        with zipfile.ZipFile(RAW) as archive:
            result = []
            to_crs = from_origin(self.x+ORIGIN[0], self.y+ORIGIN[1], self.pitch, self.pitch)
            for filename, dtype, sampling in (
                ('south-campus-meta-wri-canopy-height.tif', 'float32', Resampling.bilinear),
                ('south-campus-esa-worldcover-2021.tif', 'uint8', Resampling.nearest)
            ):
                with MemoryFile(archive.read(filename)) as memory, memory.open() as src:
                    buffer = np.zeros(self.shape, dtype=dtype)
                    reproject(src.read(1), buffer, src_transform=src.transform, src_crs=src.crs, src_nodata=src.nodata,
                              dst_transform=to_crs, dst_crs='EPSG:32649', dst_nodata=0,
                              resampling=sampling, num_threads=1)
                    result.append(buffer)
            return result


def surface_exclusion(grid):
    """Read signed triangle provenance and paint visible engineered surface masks tile by tile."""
    masks = np.zeros(grid.shape, np.uint8)
    payload = read(INDEX)
    assert payload['parent'] == read(ACTUAL_INDEX)['environment_sha256']
    for row in payload['objects']:
        if not (semantics(row) >= 2).any():
            continue
        with np.load(tile(row)) as f:
            role = support_kind(row, f)
            if not (role >= 2).any():
                continue
            tri = f['tri'][role >= 2, :, :2]
            role = role[role >= 2]
        area = np.cross(tri[:,1]-tri[:,0], tri[:,2]-tri[:,0])
        good = abs(area) >= .007
        tri, role = tri[good], role[good]
        if not len(tri):
            continue
        lo = tri.min(axis=(0,1))
        hi = tri.max(axis=(0,1))
        ll_r, ll_c = grid.indices(np.vstack((hi,lo)))
        a, b = max(0,ll_r[0]-1), min(grid.shape[0],ll_r[1]+2)
        c, d = max(0,ll_c[1]-1), min(grid.shape[1],ll_c[0]+2)
        if b <= a or d <= c:
            continue
        local_transform = from_origin(grid.x+c*grid.pitch, grid.y-a*grid.pitch, grid.pitch, grid.pitch)
        polygons = sh.polygons(tri)
        vals = rasterize(zip(polygons,role), out_shape=(b-a,d-c), transform=local_transform, dtype='uint8')
        np.maximum(masks[a:b,c:d], vals, out=masks[a:b,c:d])
    return masks


def roots(xy):
    """Exact highest signed terrain triangles. Reject unknown, steep, or nonplantable support."""
    result = np.full((len(xy), 5), np.nan, dtype=float)
    result[:,0] = -np.inf
    table = read(INDEX)
    for i, row in enumerate(table['objects']):
        lo, hi = np.asarray(row['minimum'][:2]),np.asarray(row['maximum'][:2])
        pool = np.flatnonzero(np.all((xy >= lo) & (xy <= hi),axis=1))
        if not len(pool):
            continue
        with np.load(tile(row)) as mesh:
            tri = mesh['tri'].astype('f8')
            role = support_kind(row, mesh)
            face = mesh['face']
        a, b, c = tri[:, 0], tri[:, 1], tri[:, 2]
        n = np.cross(b-a,c-a)
        valid = n[:,2] > 1.e-6
        box_lower, box_upper = tri[:,:,:2].min(1),tri[:,:,:2].max(1)
        for k in pool:
            selected = np.flatnonzero(valid & ((box_lower<=xy[k]+1.e-7)&(box_upper>=xy[k]-1.e-7)).all(axis=1))
            if not len(selected):
                continue
            t = tri[selected]
            u, v = t[:,1,:2]-t[:,0,:2], t[:,2,:2]-t[:,0,:2]
            d = xy[k]-t[:,0,:2]
            det = n[selected,2]
            aa = (v[:,1]*d[:,0]-v[:,0]*d[:,1])/det
            bb = (u[:,0]*d[:,1]-u[:,1]*d[:,0])/det
            inside = (aa >= -1.e-6)&(bb >= -1.e-6)&(aa+bb <= 1.000001)
            if not inside.any():
                continue
            zz = np.where(inside,t[:,0,2]+aa*(t[:,1,2]-t[:,0,2])+bb*(t[:,2,2]-t[:,0,2]),-np.inf)
            j = int(np.argmax(zz))
            g = selected[j]
            if zz[j] > result[k,0]:
                result[k] = (zz[j],role[g],np.linalg.norm(n[g,:2])/det[j],i,face[g])
    return result, table['objects']


def shade_from_points(grid, rows):
    canopy = np.zeros(grid.shape, np.uint8)
    for x,y,z,rad,h,dx,dy in rows:
        if not (np.isfinite([x,y,z,rad]).all() and rad>.1):
            continue
        rad = min(rad, 12.)
        ox,oy = x+dx,y+dy
        rr,cc = grid.indices(np.array([[ox,oy]]))
        r,c = rr[0],cc[0]
        n = int(np.ceil(rad/grid.pitch))+1
        a,b=max(0,r-n),min(grid.shape[0],r+n+1)
        i,j=max(0,c-n),min(grid.shape[1],c+n+1)
        if a>=b or i>=j:
            continue
        dy2=(grid.y-(np.arange(a,b)+.5)*grid.pitch-oy)**2
        dx2=(grid.x+(np.arange(i,j)+.5)*grid.pitch-ox)**2
        canopy[a:b,i:j] += (dy2[:,None]+dx2[None,:] <= (rad*.94)**2).astype('uint8')
    return canopy


def assemble():
    grid = Grid()
    frozen = read(GIS)
    mapped = read(LEDGER)['features']
    full_buildings = merged([sh.make_valid(shape(x['shape'])) for x in frozen['mass_outlines']]+
                            [sh.make_valid(shape(r['geometry'])) for r in mapped])
    high = merged([sh.make_valid(shape(r['geometry'])) for r in mapped if r['properties'].get('group')])
    blocks = merged([sh.make_valid(shape(r['geometry'])) for r in mapped if not r['properties'].get('group')])
    campus = sh.make_valid(shape(frozen['terrain_clip_local_xy']))
    assert len(mapped) == len(frozen['mass_outlines']) == 296 and sum(bool(r['properties'].get('group')) for r in mapped)==98
    sports = merged([shape(x['geometry_local']) for x in frozen['open_areas']
                     if x['kind'] in {'pitch','stadium','sports_centre','swimming_pool','track','square'}])
    water = merged([shape(x['geometry_local']) for x in frozen['water']])
    cfg = read(ROOT/'园林/layout_controls.json')
    open_lawns = merged([shape(x['geometry_local']) for x in frozen['open_areas']
                         if x['osm_id'] in cfg['explicit_lawn_ids']])
    signed_paths = merged([LineString([r[:2] for r in x['points']]).buffer(1.05) for x in read(R09/'步行路线.json')])
    still_protected, site_receipt = features(PLANT_PROTECTION, 2.8)
    hard_added, hard_receipt = features(HARD_EXTRA, .32)
    exact_protection = merged(still_protected + [box(99.,500.,210.,649.), box(240.,308.,350.,408.)])
    # The south-gate entrance and full open axis are preserved via signed paths, lawns and geometry.
    scope = grid.raster(campus.intersection(SCOPE))
    site = grid.raster(exact_protection)
    space = grid.raster(full_buildings.union(sports))
    raw_surfaces = surface_exclusion(grid)
    water_mask = grid.raster(water) | (raw_surfaces == 3)
    hard = grid.raster(merged(hard_added + [signed_paths])) | (raw_surfaces == 2)
    lawn = grid.raster(open_lawns)
    chm, cover = grid.scans()
    has_ortho, green = grid.image()
    points = np.load(ACTUAL)
    old = points['plants']
    shade = shade_from_points(grid, old)
    foliage = (chm>=5.7) & ((cover==10) | green)
    contiguous = gaussian_filter((chm>=6.2).astype('f4'),sigma=3.0)
    available = scope & ~space & ~water_mask & ~hard & ~lawn & ~site
    corroborated = foliage | ((chm>=10.5) & (contiguous>.53) & (cover != 80) & ~has_ortho)
    barrier = ~available
    distance = distance_transform_edt(~barrier, sampling=grid.pitch).astype('f4')
    buildings_distance = distance_transform_edt(~space,sampling=grid.pitch).astype('f4')
    hard_distance = distance_transform_edt(~(hard | water_mask | lawn | site),sampling=grid.pitch).astype('f4')
    detailed_distance = distance_transform_edt(~grid.raster(high),sampling=grid.pitch)
    blocks_distance = distance_transform_edt(~grid.raster(blocks),sampling=grid.pitch)
    mixing = (detailed_distance<52.) & (blocks_distance<61.)
    assets = {'sources':{'frozen_296':sha(GIS),'current_296':sha(LEDGER),'current_mesh_index':sha(INDEX),
        'existing_native_roots':sha(ACTUAL),'canopy_land_cover_archive':sha(RAW),'ortho_tile_inventory':sha(ORTHO_INDEX)},
        'hard_and_water_exclusions':hard_receipt,'occupied_or_preserved_sites':site_receipt,
        'crop_derived_margin_v01_m': list(map(list,SCOPE.exterior.coords))}
    return grid, {'scope':scope, 'space':space, 'hard':hard, 'lawn':lawn, 'water':water_mask, 'site':site,
        'chm':chm,'cover':cover,'green':green,'ortho':has_ortho, 'shade':shade,'distance':distance,
        'building_distance':buildings_distance,'hard_distance':hard_distance,'mixing':mixing,
        'woodland_fidelity':corroborated,'contiguous':contiguous,'available':available,'kept_old':old}, assets
