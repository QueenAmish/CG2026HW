from ortho23 import *
if __name__=='__main__':
    pts=[(x,y)for x in (427146,427147,427148)for y in range(227548,227553)]
    pts.extend((x,y)for x in range(427137,427143)for y in range(227548,227553))
    dir0=HOME.parent/'批次24制作暂存/dorm161/私有取证'
    for x,y in pts:
        q=dir0/f'esri-19-{y}-{x}.jpg'
        if q.exists():shutil.copyfile(q,repo/f't{x}_{y}.jpg')
    with concurrent.futures.ThreadPoolExecutor(4)as p:rows=list(p.map(lookup,pts))
    r={v['url']:v for v in (*read(WORK/'imagery.json'),*rows)if v}
    write(WORK/'imagery-all.json',list(r.values()))
    print('seen',len(r),'duplicates',collections.Counter(v['hash'] for v in r.values()).most_common(1))
