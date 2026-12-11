"""Check the shipped upgrade artwork independently of the production source pack."""
from pathlib import Path
import json
import hashlib
from PIL import Image

PLUGIN = Path(__file__).resolve().parents[2] / 'Plugins' / 'BackyardMMO'
ART = PLUGIN/'SourceAssets'
DATA = PLUGIN/'Content'/'Data'

def check():
    cards=json.loads((DATA/'rehatched-buildings.json').read_text(encoding='utf8'))
    levels,groups,upgrades = 0,0,0
    bound=set()
    for realm in ('buildings','infernoBuildings'):
        for key,rows in cards[realm].items():
            levels+=len(rows)
            groups+=int(len(rows)>1)
            upgrades+=len(rows)-1
            hashes=set()
            for index,row in enumerate(rows):
                base=row['composite']
                src=base['texture']
                with Image.open(ART/src) as texture:
                    rgba=texture.convert('RGBA')
                    assert rgba.getbbox() is not None,src
                    h=hashlib.sha256(rgba.tobytes()).digest()
                    assert h not in hashes,(realm,key,index+1,src)
                    hashes.add(h)
                    if '/upgrades/' in src:
                        bound.add(src)
                        assert index>0
                        with Image.open(ART/rows[index-1]['composite']['texture']) as prev:
                            assert prev.size==texture.size,src
                        lo,hi=rgba.getchannel('A').getextrema()
                        assert lo==0 and hi>=254,src  # Antialiased masters can round to 254.
    assert (levels,groups,upgrades)==(592,63,338)
    installed={f.relative_to(ART).as_posix() for f in (ART/'rehatched/yard/upgrades').glob('*.png')}
    assert len(installed)==96 and bound==installed,sorted(bound.symmetric_difference(installed))
    towers=cards['infernoBuildings']
    for a,b in zip(towers['20'],towers['130']):
        left=a['composite']
        right=b['composite']
        assert left['texture']==right['texture']
        assert abs(left['pixelWidth']/left['pixelHeight']-right['pixelWidth']/right['pixelHeight'])<.00001
    print('PASS 592 building levels. All 338 successive upgrades in 63 level chains have distinct decoded artwork. All 96 fitted and totem textures are bound.')
if __name__=='__main__':check()
