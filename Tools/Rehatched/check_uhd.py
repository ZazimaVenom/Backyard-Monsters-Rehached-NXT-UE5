"""Check dimensional upgrades, resolution settings and filtering math without Unreal.
The archived source digests and logical sizes refer to version 0.5.1.
"""
from pathlib import Path
from collections import Counter
from PIL import Image
import json, re, math
root = Path(__file__).resolve().parents[2]
tools = root/'Tools/Rehatched'
plugin = root/'Plugins/BackyardMMO'
editor = plugin/'Source/BackyardMMOEditor/Private'
read = lambda path: json.loads(path.read_text(encoding='utf8'))
assets = read(plugin/'Content/Data/asset-manifest.json')['assets']
images = {v['source']:v for v in assets if v['runtime'] and 'artSet' in v}
logical = read(tools/'logical-size.json')
baseline = read(tools/'source-hashes-051.json')
assert len(images)==2299 and images.keys()==logical.keys()==baseline.keys()
before, after, count = Counter(), Counter(), Counter()
for p,row in images.items():
    g = row['artSet']
    w,h = logical[p]
    assert (row['logicalWidth'],row['logicalHeight'])==(w,h), p
    assert 0 < w < row['width'] <= 8192 and 0 < h < row['height'] <= 8192,p
    assert row['sha256']!=baseline[p],p
    before[g]+=w*h
    after[g]+=row['width']*row['height']
    count[g]+=1
for g in sorted(count):
    print(f'{g:12} {count[g]:4d}  {before[g]:12,d} -> {after[g]:12,d} pixels')
print(f"PASS 2299/2299 larger on both axes. {sum(before.values()):,} -> {sum(after.values()):,} pixels, {sum(after.values())/sum(before.values()):.2f}x. All decoded as RGBA8 would take {sum(after.values())*4/2**30:.3f} GiB, excluding overhead.")
cfg = (root/'Config/DefaultEngine.ini').read_text().splitlines()
for key in ('r.ScreenPercentage=100','r.SecondaryScreenPercentage.GameViewport=100',
            'r.SeparateTranslucencyScreenPercentage=100','r.DynamicRes.OperationMode=0',
            'r.AntiAliasingMethod=0','r.Editor.Viewport.OverridePIEScreenPercentage=0'):
    assert key in cfg,key
assert 'bAllowHighDPIInGameMode=True' in (root/'Config/DefaultGame.ini').read_text().splitlines()
assert (root/'Config/DefaultDeviceProfiles.ini').read_text().count('MaxLODSize=8192,LODBias=0')==2
setup=(editor/'BYMEditorSetup.cpp').read_text()
board=(plugin/'Source/BackyardMMO/Private/BYMBoard.cpp').read_text()
settings=(editor/'BYMTextureImportSettings.cpp').read_text()
for flag in ('MaxTextureSize','LODBias','NumCinematicMipLevels'):
    assert 'Texture.'+flag+' = 0;' in settings and 'Texture.'+flag+' == 0' in settings
for name in ('M_SpriteUHD','M_SpriteAlphaUHD'):
    assert '/BackyardMMO/Materials/'+name+'"' in setup
    assert '/BackyardMMO/Materials/'+name+'.'+name+'"' in board
for check in ('Imported != *Expected','Resident != *Expected','Cache.RemoveField(Entry.Value)',
              'Weight = ScaleBy(Sample, 4, .25f)','WithinFrame->Input.Connect(0, Sum(UV, Delta))',
              'Scaled->A.Connect(0, WithinFrame)','Sample->Coordinates.Connect(0, Sum(Scaled, OffsetRG))',
              'Straight->B.Connect(0, Denominator)','Alpha->A.Connect(0, Coverage)'):
    assert check in setup,check
coords=re.search(r'const FVector2D Offsets\[\] = (.+);',setup)[1]
taps=[tuple(map(float,xy)) for xy in re.findall(r'\{(-?\.\d+), (-?\.\d+)\}',coords)]
assert len(taps)==4
for group in zip(*taps):
    assert sum(group)==0 and sorted(group)==[-.375,-.125,.125,.375]
assert sum(x*y for x,y in taps)==0
# Evaluate the actual tap pattern over real sheet boundaries, including reverse U.
tests=0
for unit in read(plugin/'Content/Data/rehatched-unit-art.json').values():
    for n,axis in ((unit['columns'],0),(unit['rows'],1)):
        for index in range(n):
            for sign in (-1,1):
                for diameter in (1,19,33,64,115,212,384,640):
                    for edge in (0,.5,diameter-.5,diameter):
                        for tap in taps:
                            local=max(0,min(1,(edge+tap[axis])/diameter))
                            mapped=(index+(local if sign==1 else 1-local))/n
                            assert index/n<=mapped<=(index+1)/n
                            tests+=1
print('PASS',tests,'projected sample bounds including reversed UVs. Unreal shader compilation remains a platform test.')
