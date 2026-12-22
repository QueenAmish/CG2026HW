"""Only promote a signed, freshly reopened R17.1 candidate. Frozen and R17 files are never writable."""
from phase171 import *
NEW=TEMP/'公共面退出室内候选.blend'
OLD=TEMP/'校园地表复核候选.blend'
PROOF=TEMP/'下部清场全验.json'
PROFILE='层位整合' if 'first'in sys.argv else '净空复验裁接'
INDEX_G=TEMP/'分栋查地'/('合并后回读'if 'first'in sys.argv else '下沉梯回读')/'场地索引.json'
MAN=VER/'连续环境重开.json'
def promote():
    prior=read(VER/'让位前连续环境重开.json')
    assert digest(OLD)==prior['sha256'] and prior['passed']
    env=read(PROOF);record=read(VER/'室内净空与场地继承.json')
    assert env['passed'] and not env['failed'] and env['route_amenities']['passed']
    assert all(x['passed']for x in env['assessments'].values())
    assert env['sha256']==read(INDEX_G)['parent']==record['new_hash']==read(TEMP/'下部清场候选.json')['new_hash']
    assert record['source']==prior['sha256'] and record['verified_after_reopen']['passed']
    assert record['plan']==digest(TEMP/'分栋查地'/PROFILE/'逐面改动.json')
    assert all(read(VER/'公共地表重开逐栋'/(p.stem+'.json'))['field_digest']==env['sha256']for p in LIBS.glob('*.blend'))
    assert SURF.resolve().is_relative_to(REV)and OLD!=SURF and NEW.resolve().is_relative_to(TEMP)
    if digest(SURF)!=env['sha256']:
        assert read(MAN)['sha256']==digest(SURF) and digest(NEW)==env['sha256']
        # A later iteration will write a new candidate and never touch the immutable pre-cut checkpoint.
        NEW.replace(SURF)
    assert digest(SURF)==env['sha256']
    write(MAN,env)
    write(VER/'楼板下方地形分层实装.json',read(TEMP/'分栋查地'/PROFILE/'逐面改动.json'))
    print('reopen ready for the next integrated tests',env['sha256'],len(env['assessments']),env['route_amenities'])
if __name__=='__main__':promote()
