"""Pack the transparent breach sheet, register decals and align illustrated ruins.

Use after buildings.py and the tier pass, with the extracted ruin PNGs present.
The pixel inputs are never modified. ImageMagick handles lossless sheet splitting,
and Pillow reads each footprint to place the decal on an opaque area. Re-running
the registration on the same level table produces identical output.
"""
from __future__ import annotations
import argparse
from functools import lru_cache
try:
    import numpy as np
except ImportError:
    np = None
from pathlib import Path
import json
import math
import subprocess
from PIL import Image

HERE = Path(__file__).resolve().parent
PLUGIN = HERE.parents[1]/'Plugins'/'BackyardMMO'
ASSETS = PLUGIN/'SourceAssets'
TABLE = PLUGIN/'Content'/'Data'/'rehatched-buildings.json'
GAME = TABLE.with_name('catalog.json')
REALMS = {'buildings':'surface','infernoBuildings':'inferno'}
KINDS = ('timber','stone','factory','fortress')


def pack():
    path = HERE/'ArtMasters'/'breaches.png'
    names = []
    with Image.open(path) as sheet:
        assert sheet.size == (1774,887)
    # Crop on the transparent gutters around each hand-painted sprite.
    for y,realm in enumerate(REALMS.values()):
        for x,kind in enumerate(KINDS):
            relative = f'rehatched/breaches/{realm}_{kind}.png'
            target = ASSETS/relative
            target.parent.mkdir(exist_ok=True,parents=True)
            l,t = round(x*1774/4),round(y*887/2)
            r,b = round((x+1)*1774/4),round((y+1)*887/2)
            subprocess.run(['magick',str(path),'-crop',f'{r-l}x{b-t}+{l}+{t}','+repage',
                            '-fuzz','2%','-trim','+repage','-resize','400x400>','-gravity','center',
                            '-background','none','-extent','408x408','-strip','PNG32:'+str(target)],check=True)
            names.append(relative)
    return names


def material(i,kind,realm,n):
    if i==17:
        return 'stone' if realm=='inferno' or n>3 else 'timber'
    if i in (14,22,119,127,138,139,140):
        return 'fortress'
    if i in (8,11,18,26,128,129,132) or (realm=='inferno' and i in (15,21)):
        return 'stone'
    if i in (1,5,7,10,12,15,19,21,27,51,52,114) or kind=='decoration':
        return 'timber'
    return 'factory'


def layer(path,w,h,x,y):
    return dict(texture=path,pixelWidth=round(w,4),pixelHeight=round(h,4),
                pivotX=round(w*.5-x,4),pivotY=round(h*.5-y,4))


@lru_cache(maxsize=48)
def silhouette(path):
    # Build an occupancy integral image so registration is independent of the
    # original art's pixel density. Near-invisible fringes are not solid walls.
    with Image.open(ASSETS/path) as f:
        alpha=f.convert('RGBA').getchannel('A')
        w,h=alpha.size
        if np is not None:
            integral=np.zeros((h+1,w+1),dtype=np.int32)
            integral[1:,1:]=np.asarray(alpha)>=170
            np.cumsum(integral,axis=0,dtype=np.int32,out=integral)
            np.cumsum(integral,axis=1,dtype=np.int32,out=integral)
        else:
            # Keep release checks usable with Pillow alone.
            from array import array
            from itertools import accumulate
            from operator import add
            bits=alpha.point([0]*170+[1]*86).tobytes()
            integral=[array('I',[0])*(w+1)]
            for start in range(0,w*h,w):
                row=accumulate(bits[start:start+w],initial=0)
                integral.append(array('I',map(add,integral[-1],row)))
    return w,h,integral


def coverage(path,x,y,dx,dy):
    w,h,q=silhouette(path)
    left,right=round((x-dx)*w),round((x+dx)*w)
    top,bottom=round((y-dy)*h),round((y+dy)*h)
    if not (0<=left<right<=w and 0<=top<bottom<=h):return 0.
    return (q[bottom][right]-q[top][right]-q[bottom][left]+q[top][left])/((right-left)*(bottom-top))


def mount(skin,realm,kind,i,n,secondary=None):
    base=skin['composite']
    w,h=base['pixelWidth'],base['pixelHeight']
    # Both gates use the same logical rectangle. Avoid hanging the effect
    # in the cage opening when a champion is out.
    paths={base['texture']}
    for alt in skin.get('championCageComposites',{}).values():
        paths.add(alt['texture'])
    minor=min(w,h)
    side=1 if (i+n//3)%2==0 else -1
    if secondary is None:
        radius=min(47,minor*(.39 if minor>55 else .44))
        tx,ty=.5+.112*side,.604
    else:
        radius=min(30,minor*.235)
        tx,ty=.5-.185*side,.39
    best=None
    for ratio in (1.,.84,.68,.5):
        size=radius*ratio
        for ix in range(3,18):
            for iy in range(5,18):
                x,y=ix/20,iy/20
                if secondary:
                    otherx=secondary['pixelWidth']*.5-secondary['pivotX']+base['pivotX']
                    othery=secondary['pixelHeight']*.5-secondary['pivotY']+base['pivotY']
                    if math.hypot(x*w-otherx,y*h-othery)<.55*(size+secondary['pixelWidth']):continue
                cov=min(coverage(path,x,y,.40*size/w,.40*size/h) for path in paths)
                if cov<.69:continue
                score=2.1*cov+.74*ratio-.88*math.hypot(x-tx,y-ty)
                if best is None or score>best[0]:best=(score,size,x,y)
    if best is None:
        return None
    _,size,x,y=best
    return layer(f'rehatched/breaches/{realm}_{kind}.png',size,size,
                 x*w-base['pivotX'],y*h-base['pivotY'])


def apply(table):
    definitions=json.loads(GAME.read_text(encoding='utf8'))
    stats={'primary':0,'critical':0,'ruin':0,'minor':0}
    for key,realm in REALMS.items():
        for building in definitions[key]:
            i=building['id']
            for n,skin in enumerate(table[key].get(str(i),[]),1):
                for slot in ('breach','criticalBreach'):skin.pop(slot,None)
                family=material(i,building['type'],realm,n)
                # Reserve BYMR's low-profile surface debris for small props,
                # spent traps and the stone block. They should never imply the
                # footprint of a full collapsed building.
                minor=building['type'] in ('decoration','trap','mushroom','taunt') or i in (18,27)
                if minor:
                    label='stone' if i==18 else 'machinery' if building['type']=='trap' else 'timber'
                    rel=f'rehatched/yard/art/rubble_{label}.png'
                    stats['minor']+=1
                else:
                    rel=f'rehatched/ruins/{realm}_{family}.png'
                    stats['ruin']+=1
                with Image.open(ASSETS/rel) as art:
                    width=skin['composite']['pixelWidth']*(.86 if not minor else .82)
                    height=width*art.height/art.width
                skin['destroyedComposite']=layer(rel,width,height,0,skin['groundY'])
                # Flags, mushrooms, signs and non-structural props may have
                # no surface to hold a breach. Tiny props keep their silhouette.
                if minor and i!=18:continue
                first=mount(skin,realm,family,i,n)
                if first is None:raise RuntimeError(f'No primary mounting surface for {realm} {i} level {n}')
                skin['breach']=first
                stats['primary']+=1
                if min(skin['composite']['pixelWidth'],skin['composite']['pixelHeight'])>=68:
                    accent={'timber':'stone','stone':'timber','factory':'stone','fortress':'factory'}[family]
                    second=mount(skin,realm,accent,i,n,first)
                    if second is not None:
                        skin['criticalBreach']=second
                        stats['critical']+=1
    return stats


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--list',type=Path,help='Write new decal paths for the release inventory')
    parser.add_argument('--pack-only',action='store_true')
    parser.add_argument('--out',type=Path,default=TABLE)
    args=parser.parse_args()
    paths=pack()
    if args.list:args.list.write_text('\n'.join(paths)+'\n',encoding='utf-8')
    if not args.pack_only:
        data=json.loads(TABLE.read_text(encoding='utf8'))
        print(apply(data))
        args.out.write_text(json.dumps(data,separators=(',',':'))+'\n',encoding='utf8')
