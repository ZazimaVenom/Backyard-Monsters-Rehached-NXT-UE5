"""Verify the actual list and detail bindings for all native mission IDs."""
from pathlib import Path
from PIL import Image
from hashlib import sha256
import json,re
PLUGIN=Path(__file__).resolve().parents[2]/'Plugins/BackyardMMO'
D=PLUGIN/'Content/Data'
def read(name):return json.loads((D/(name+'.json')).read_text(encoding='utf-8'))
installed={a['source']:a for a in read('asset-manifest')['assets'] if a['runtime']}
buildings=read('rehatched-buildings')
names=set()
seen={}
count=0
for prefix,num in (('',58),('inferno-',31),('chaos-',9)):
    art=read(prefix+'mission-art')
    missions={m['id']:m for m in read(prefix+'missions-rules')['missions']}
    assert len(missions)==num==len(art['missions']) and {x['id']for x in art['missions']}==set(missions)
    for row in art['missions']:
        id=row['id']
        assert id not in names and not row['imageFallback'] and not row['iconFallback']
        names.add(id)
        rules=missions[id]['rules']
        key=next(iter(rules))
        b=re.fullmatch(r'b(\d+)lvl',key)
        if len(rules)==1 and b:
            plate=buildings['infernoBuildings' if prefix else 'buildings'][b[1]][rules[key]-1]['composite']['texture']
            assert row['heroSource']==plate and row['paintedLevel']==rules[key],id
        for field,size in [('iconTexture',(228,180)),('imageTexture',(784,600))]:
            file=row[field]
            assert installed[file]['sha256']==art['inputs'][file]['sha256']
            with Image.open(PLUGIN/'SourceAssets'/file) as pic:
                assert pic.size==size and pic.mode=='RGBA',file
                assert pic.getpixel((0,0))[3]<8 and pic.getpixel((size[0]//2,size[1]//2))[3]>235
                h=sha256(pic.tobytes()).hexdigest()
                assert h not in seen,(file,seen.get(h))
                seen[h]=file
                count+=1
        if id=='IUC5':
            assert rules['UNLOCK']=='IC5' and row['heroSource']=='art/valgos.png'
        if id=='M2':assert row['heroSource']=='illustration/new0'
        if id=='M4':assert row['heroSource']=='illustration/new1'
assert len(names)==98 and count==196
print('PASS 98 missions, 196 distinct native icons and detail illustrations. No fallback bindings.')
