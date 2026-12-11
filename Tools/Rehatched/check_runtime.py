"""Decode all selected runtime assets and audit direct and data-driven bindings.
Run in a normal Python interpreter with Pillow installed. No UE SDK required.
"""
from pathlib import Path
from PIL import Image
from hashlib import sha256
from collections import Counter
import json, re, wave
HERE = Path(__file__).resolve().parent
PLUGIN = HERE.parents[1]/'Plugins/BackyardMMO'
A = PLUGIN/'SourceAssets'
D = PLUGIN/'Content/Data'
def read(p):
    return json.loads(p.read_text(encoding='utf8'))

def main():
    table = read(D/'asset-manifest.json')['assets']
    assert len({r['source'].casefold() for r in table}) == len(table)
    installed = {r['source']:r for r in table if r['runtime']}
    selected = {s:k for k,values in read(HERE/'image-sets.json').items() for s in values}
    assert set(installed)==set(selected)|{r['source'] for r in table if r['source'].endswith('.wav')}
    objects = set()
    counts = Counter()
    empty = []
    for src,row in installed.items():
        file = A/src
        assert file.resolve().is_relative_to(A.resolve())
        assert row['importable'] and row['objectPath'].casefold() not in objects,src
        objects.add(row['objectPath'].casefold())
        raw = file.read_bytes()
        assert len(raw)==row['bytes'] and sha256(raw).hexdigest()==row['sha256'], src
        if src.endswith('.wav'):
            with wave.open(str(file),'rb') as w:
                assert w.getnframes()>0 and w.getframerate()>0
                assert len(w.readframes(w.getnframes()))==w.getnframes()*w.getsampwidth()*w.getnchannels(), src
            counts['NXT audio']+=1
        else:
            assert selected[src]==row['artSet']
            with Image.open(file) as im:
                im.load()
                assert im.format==('PNG' if src.endswith('.png') else 'JPEG'), src
                assert im.size==(row['width'],row['height']),src
                if im.convert('RGBA').getbbox() is None: empty.append(src)
            counts[row['artSet']]+=1
    print(dict(counts), 'empty masks',empty,flush=True)
    # Building body art is joined client-side by native type/level. Old body
    # sheets inside the simulation catalog are intentionally superseded.
    provenance={'inputs','sourceFiles','sourceTrace','sourceReferences','sharedSourceFiles',
                'derived','sharedDerived','source','sources','derivedImages',
                'requestedIcon','requestedImage','missingOriginalFiles','missingOptionalOriginalFiles',
                'questicon','questimage','staleUnusedSourceUrls','heroSource','conversionNotes'}
    found=set()
    def visit(o):
        if isinstance(o,dict):
            for k,v in o.items():
                if k not in provenance: visit(v)
        elif isinstance(o,list):
            for v in o: visit(v)
        elif isinstance(o,str) and '/' in o and o.lower().endswith(('.png','.jpg','.jpeg','.wav')):
            found.add(o)
    for f in D.glob('*.json'):
        if f.stem in ('asset-manifest','source-index','maproom-world','conversion-report','english') or 'provenance' in f.stem:continue
        obj=read(f)
        # Only the new presentation table drives building bodies. The original
        # converter's per-feature records below describe the same retired sheets.
        superseded = {
            'catalog': ('buildings','infernoBuildings'),
            'railgun-art': ('railgunLayers','destroyed'),
            'inferno-art': ('sourceFilenameAliases',),
            'chaos-art': ('buildings',),
            'maproom-building-art': ('entries',),
            'traps-art': ('traps',),
        }
        if f.stem=='catalog':
            for realm in ('buildings','infernoBuildings'):
                for definition in obj[realm]:
                    for slot in ('menuTexture','thumbnailTexture'):
                        if definition.get(slot): found.add(definition[slot])
        for key in superseded.get(f.stem,()): obj.pop(key)
        visit(obj)
    for folder in ('Private','Public'):
        for f in (PLUGIN/'Source/BackyardMMO'/folder).glob('*'):
            if f.suffix in ('.cpp','.h','.inl'):
                for name in re.findall(r'"([\w/.-]+\.(?:png|jpg|jpeg|wav))"',f.read_text(encoding='utf8')):
                    if '/' in name:found.add(name)
    found.update(f'monsters/G{type_id}_L{level}-{variant}.png'
                 for type_id in range(1,5) for level in range(1,7)
                 for variant in ('150','250','150G','small'))
    found.update(f'derived/inferno/map/pin_{color}_{variant}.png'
                 for color in ('red','yellow','green','orange') for variant in range(5))
    found.update(f'derived/inferno/map/rival_{i}.png' for i in range(5))
    found.update(f'derived/monsters/G5_{i}_idle.png' for i in (1,2,3))
    assert not found-installed.keys(),sorted(found-installed.keys())[:30]
    assert set(empty) <= {'source_client/shapes/59.png'}, empty
    print(f'PASS {len(objects)} unique runtime packages, {len(found)} distinct direct or data references. Dynamic selections are checked by the Board and widget tests.')
if __name__=='__main__': main()
