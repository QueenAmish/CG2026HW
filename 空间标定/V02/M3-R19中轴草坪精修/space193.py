from base193 import *
import stat,os,collections,subprocess
repo=D.parents[2]
bases=[repo]+[Path.home()/'Documents'/('SYSU-'+n)for n in ['R18.5','R18.7','R18.9','R19.2']]
def listtree(p):
 for root,ds,fs in os.walk(p,followlinks=False):
    root=Path(root)
    ds[:]=[x for x in ds if not (root/x).is_junction()and not (root/x).is_symlink()]
    for name in fs:
        try:
            f=root/name
            if f.is_symlink():continue
            s=f.stat()
            if s.st_size<32768 or s.st_file_attributes&stat.FILE_ATTRIBUTE_REPARSE_POINT:continue
            yield f,s
        except OSError:continue
if __name__=='__main__':
 visited=set();files=[];regions0=collections.Counter();ext=collections.Counter()
 for b in bases:
    if not b.exists():continue
    for p,s in listtree(b):
        d=s.st_dev;i=s.st_ino
        files.append([str(p),s.st_size,d,i,s.st_nlink,s.st_mtime_ns])
        if (d,i)in visited:continue
        visited.add((d,i))
        rel=p.relative_to(b).parts
        k=str(p.relative_to(repo).parts[2]if b==repo and len(rel)>2 and rel[1]=='V02'else rel[0]if b==repo else b.name+'/'+rel[0])
        regions0[k]+=s.st_size;ext[p.suffix]+=s.st_size
 dump(cache/'space.json',files)
 print('entries',len(files),'actualGB',round(sum(regions0.values())/1e9,2))
 for k,v in regions0.most_common(39):print(round(v/1e9,3),k)
 print('types',[(x,round(sz/1e9,2))for x,sz in ext.most_common(13)])
