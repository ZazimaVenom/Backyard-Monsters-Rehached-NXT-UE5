"""Pack BYMR 0.13.1 unit art into the native Board and Slate asset paths.

Run on the source tree with Python 3.10+, Pillow and numpy.
    python Tools/Rehatched/units.py /path/to/BYMR_Assets --list units.lst

The client-only overlay describes each packed sheet. Physical texel dimensions
are independent of the larger presentation quads and the original server data.
No external network calls or working-directory assumptions.
"""
from pathlib import Path
from functools import lru_cache
import argparse, json, re
import numpy as np
from PIL import Image, ImageOps, ImageDraw, ImageFilter

PLUGIN = Path(__file__).resolve().parents[2] / 'Plugins' / 'BackyardMMO'
ASSETS = PLUGIN / 'SourceAssets'
DATA = PLUGIN / 'Content' / 'Data'
CREATURES = ('pokey octo bolt fink eyera ichi bandito fang brain crabatron projectx dave '
             'wormzer teratorn zafreeti vorg slimeattikus slimeattikusmini rezghul').split()
INFERNO = 'spurtz zagnoid malphus valgos balthazar grokus sabnox kingwormzer'.split()
CHAMPS = 'gorgo drull fomor korath krallen'.split()
MONSTERS = {**{f'C{i}': n for i, n in enumerate(CREATURES,1)},
            **{f'IC{i}': n for i,n in enumerate(INFERNO,1)}}
OUTPUT = set()
MASTERS = Path(__file__).resolve().parent/'ArtMasters'
# Master orientation is per sheet, not per species. Some artists supplied
# west-facing idle poses and east-facing impacts or defeat sequences.
DEFEAT_LEFT = {'brain','crabatron','dave','fang','zafreeti'}
CHAMP_DEFEAT_RIGHT = {'gorgo-e1','gorgo-e2','gorgo-e4','gorgo-e5','gorgo-e6',
                      'korath-e2','korath-e3','korath-e4','krallen-p0'}
CHAMP_BODY_RIGHT = {'korath-e3':{0,1,2}, 'korath-e4':{0,1,2}}
VARIANTS = {
    'inferno_worker':'Scarlet Inferno grub. Nine original burrow, stretch and work poses.',
    'C200':'One-eyed lime courier with an independent cargo drop and empty pose.',
    'C12Gold':'Warm brass D.A.V.E. armour variant.',
}
# Original heading resolves screen east as angle 0, then clockwise.
# The BYMR 3x2 sheets contain N, NE, E, SE, S, SW. Reflect E/NE for W/NW.
OCTANTS = ((2,False),(3,False),(4,False),(5,False),(2,True),(1,True),(0,False),(1,False))

def load(path):
    with Image.open(path) as im:
        return im.convert('RGBA')

def store(rel, im):
    path = ASSETS / rel
    assert path.is_file() and im.width <= 8192 and im.height <= 8192, rel
    if path.suffix.lower() == '.jpg':
        im.convert('RGB').save(path,quality=95,subsampling=0)
    else:
        im.save(path,compress_level=6)
    OUTPUT.add(path.relative_to(ASSETS).as_posix())

def trim(im):
    # Ignore isolated transparent fringe noise from the masters. Preserve
    # a few pixels of antialiasing on all four sides of the silhouette.
    a = im.getchannel('A')
    box = a.point(lambda v: 255 if v >= 25 else 0).getbbox()
    if not box:
        raise ValueError('Empty sprite cell')
    x,y,r,b = box
    return im.crop((max(0,x-2), max(0,y-2), min(im.width,r+2), min(im.height,b+2)))

def parts(path, nx=2, ny=2):
    im=load(path)
    return [trim(im.crop((round(im.width*i/nx),round(im.height*j/ny),
                          round(im.width*(i+1)/nx),round(im.height*(j+1)/ny))))
            for j in range(ny) for i in range(nx)]

def fit(im, size, anchor=.5, padding=.94):
    w,h=size
    ratio = min(w*padding/im.width,h*padding/im.height)
    target = max(1,round(im.width*ratio)),max(1,round(im.height*ratio))
    art=im.resize(target,Image.Resampling.LANCZOS)
    canvas=Image.new('RGBA',size)
    canvas.paste(art,((w-target[0])//2,round((h-target[1])*anchor)))
    return canvas

def palette(im, mode):
    # Palette swaps keep the worker recognizable across job and realm states.
    if not mode:
        return im
    p=np.array(im)
    r,g,b=p[:,:,:3].astype('float32').transpose(2,0,1)
    if mode=='steel':
        sel=(r>1.12*b)&(g>.42*r)&(r>80)
        target=(.64*r+.27*b,.79*r+.17*b,.95*r+.05*b)
    elif mode=='brass':
        sel=(abs(r-g)<85)&(abs(r-b)<100)
        target=(1.27*r+16,.91*g+8,.45*b+2)
    else:
        raise ValueError(mode)
    for k,ch in enumerate(target):
        p[:,:,k][sel]=np.clip(ch[sel],0,255).astype('uint8')
    return Image.fromarray(p)

@lru_cache(maxsize=48)
def ellipse(size):
    w,h=size
    shadow=Image.new('RGBA',(w,h))
    ImageDraw.Draw(shadow).ellipse((w*.18,h*.79,w*.82,h*.94),(21,13,21,86))
    return shadow.filter(ImageFilter.GaussianBlur(max(1,w*.024)))

def footed(im,size,shadow=True,fade=1.,bottom=.91):
    w,h=size
    foreground=fit(im,(w,round(h*bottom)),1,.962)
    cell=ellipse(size).copy() if shadow else Image.new('RGBA',size)
    cell.alpha_composite(foreground)
    if fade<1:
        cell.putalpha(cell.getchannel('A').point(lambda a:round(a*fade)))
    return cell

def register(poses):
    # Keep one scale across a cycle. A crouch, crumple, hammer swing or
    # shrinking defeat effect must not expand to refill the unit's entire quad.
    w=max(im.width for im in poses)
    h=max(im.height for im in poses)
    for im in poses:
        cell=Image.new('RGBA',(w,h))
        cell.paste(im,((w-im.width)//2,h-im.height))
        yield cell

def anim(rows,fps=0,loop=True):
    return {'rows':rows,'fps':fps,'loop':loop}

def mirror_pair(im,right=True):
    return [im,ImageOps.mirror(im)] if right else [ImageOps.mirror(im),im]

def pack(key,src,rows,states,frame,world,pivot,source_art):
    cols,nrows=len(rows[0]),len(rows)
    fw,fh=frame
    sheet=Image.new('RGBA',(cols*fw,nrows*fh))
    for j,row in enumerate(rows):
        assert len(row)==cols
        for i,cell in enumerate(row):
            assert cell.size==frame and cell.getbbox() is not None
            sheet.paste(cell,(i*fw,j*fh))
    store(src['texture'],sheet)
    idle=f'derived/monsters/{key}_idle.png'
    if (ASSETS/idle).is_file():
        store(idle,rows[0][1 if cols==8 else 0])
    info={'texture':src['texture'],'frameWidth':world[0],'frameHeight':world[1],
          'sourceFrameWidth':src['frameWidth'],'sourceFrameHeight':src['frameHeight'],
          'pivotX':pivot[0],'pivotY':pivot[1],'textureWidth':sheet.width,'textureHeight':sheet.height,
          'atlasFrameWidth':fw,'atlasFrameHeight':fh,'columns':cols,'directions':cols,
          'rows':nrows,'frames':cols*nrows,'layout':'facing_columns_state_rows',
          'sourceFacingOffsetDegrees':180/cols,'animations':states,'master':source_art}
    if key in ('C14','C15','C16','IC5') or (key.startswith('G3_') and int(key[3:])>=3):
        # Drive a separate ground sprite. Contact is pegged to the simulation
        # point and should remain there during take-off, bobbing and descent.
        info['shadowWidth']=round(world[0]*.65)
        info['shadowHeight']=round(world[0]*.32)
        if key.startswith('G3_'):
            # Preserve the original flight centre (source height/2 - 144).
            info['flightPivotY']=round(pivot[1]-(world[1]-src['frameHeight'])*.5,4)
        elif key in ('C15','C16'):
            info['flightBiasY']=round(pivot[1]-world[1]*.5+src['frameHeight']*.5-src['pivotY'],4)
        elif key=='C14':
            info['flightBiasY']=-14
    if key in VARIANTS:
        info['variant']=VARIANTS[key]
    return info

# At the whole-yard framing (10,500 world units), a 64-unit art quad
# spans 62 px on a 2048-wide display or 117 px on a UHD display. Silhouettes
# use 85–95% of the quad. Keep the alpha contact at the oval centre, with
# 4.5% toe overhang. Square cells avoid stretching the rotating silhouettes.
def display_geometry(key,src):
    old=max(src['frameWidth'],src['frameHeight'])
    if key.startswith('G'):
        # Each evolution retains its own scale. A late Korath remains a giant.
        side=max(round(old),round(74+old*.63))
        texels=384 if side<140 else 416 if side<170 else 448
    elif key in ('worker','inferno_worker','C200'):
        side,texels={'worker':(72,288),'inferno_worker':(86,272),'C200':(82,256)}[key]
    else:
        side=round(64+(old-24)*.77)
        texels=288 if key=='C1' else 224 if side<=76 else 240 if side<=86 else 256
        texels=max(texels,8*((side*14+39)//40))  # Round 2.8x density up to whole blocks.
    return (texels,texels),(side,side),(side*.5,round(side*.865,4))

def make_monster(key,src,name):
    size,world,pivot=display_geometry(key,src)
    mode='brass' if key=='C12Gold' else None
    shadow=key not in ('C14','C15','C16','IC5')
    def body(im):
        return footed(palette(im,mode),size,shadow)
    poses=[]
    for path in (ROOT/'art'/f'{name}-directions.webp',ROOT/'facing-actions'/f'{name}-stride.webp',
                 ROOT/'facing-actions'/f'{name}-strike.webp'):
        samples=[body(cell) for cell in parts(path,3,2)]
        poses.append([ImageOps.mirror(samples[col]) if flip else samples[col] for col,flip in OCTANTS])
    defeat=parts(ROOT/'defeats'/f'{name}-defeat.webp')
    # Defeat sheets are single-camera. Mirror by facing hemisphere to keep
    # direction consistent all the way through the existing 350 ms fade.
    for pose in register(defeat):
        r,l=mirror_pair(body(pose),right=name not in DEFEAT_LEFT)
        poses.append([r,r,r,l,l,l,l,r])
    states={'idle':anim([0]),'walk':anim([0,1],6),'attack':anim([2,2,0],9,False),
            'death':anim([3,4,5,6],13,False)}
    if not shadow:
        states['idle']=anim([0,1],6)
    if key=='C9':
        # Fade exactly the same registered pixels, without a second resize.
        invisible=[]
        for cell in poses[0]:
            ghost=cell.copy()
            ghost.putalpha(cell.getchannel('A').point(lambda a:round(a*.34)))
            invisible.append(ghost)
        poses.append(invisible)
        states['invisible']=anim([7])
    return pack(key,src,poses,states,size,world,pivot,name)

def champ_name(group,level):
    return CHAMPS[group-1]+(f'-p{level-1}' if group==5 else f'-e{level}')

def make_champ(key,src,group,level):
    name=champ_name(group,level)
    size,world,pivot=display_geometry(key,src)
    flying=group==3 and level>=3
    poses=[]
    for idx,im in enumerate(parts(ROOT/'art'/f'{name}-poses.webp')):
        poses.append(mirror_pair(footed(im,size,not flying),right=idx in CHAMP_BODY_RIGHT.get(name,())))
    for im in register(parts(ROOT/'defeats'/f'{name}-defeat.webp')):
        poses.append(mirror_pair(footed(im,size,not flying),right=name in CHAMP_DEFEAT_RIGHT))
    states={'idle':anim([0]),'walk':anim([0,1],5),'attack':anim([2,3,3,0,0],7),
            'death':anim([4,5,6,7],13,False),'stomp':anim([2,2,3,0],6)}
    if flying:
        states['idle']=anim([0,1],4)
    return pack(key,src,poses,states,size,world,pivot,name)

def make_worker(key,src):
    size,world,pivot=display_geometry(key,src)
    poses=[]
    states={'idle':anim([0]),'walk':anim([1,2,3,4],9),'work':anim([5,6,7,8],7),
            'attack':anim([5,6,7,8],8),'death':anim([0],0,False)}
    if key=='worker':
        name='worker'
        originals=[trim(load(ROOT/'art'/'worker.png'))]+parts(ROOT/'art'/'worker-walk.png')+parts(ROOT/'art'/'worker-work.png')
        for mode in ('steel',None):
            for idx,im in enumerate(originals):
                # The source impact is the only frame facing camera-left.
                poses.append(mirror_pair(footed(palette(im,mode),size),right=idx!=7))
        states.update(boosted=anim([9]),boostedWalk=anim([10,11,12,13],9),boostedWork=anim([14,15,16,17],9))
    else:
        name='looter' if key=='C200' else 'inferno-worker'
        originals=parts(MASTERS/(name+'.png'),3,3)
        if key=='C200':
            # Frame 8 has the pebble on the ground, detached from the body.
            # The auxiliary master is the isolated body component of that cell.
            originals.append(trim(load(MASTERS/'looter-unladen.png')))
            states.update(empty=anim([9]),loaded=anim([0]),attack=anim([5,6,7,8],10,False),
                          death=anim([5,6,7,8],13,False))
        for im in register(originals):
            poses.append(mirror_pair(footed(im,size)))
    return pack(key,src,poses,states,size,world,pivot,name)

@lru_cache(maxsize=16)
def portrait(name):
    # The PHP portraits folder contains reduced cards. Start with the
    # individual clean full-body master, including named champion evolutions.
    path=ROOT/'art'/f'{name}.png'
    if not path.is_file():
        path=ROOT/'art'/f'{name}.webp'
    return trim(load(path))

def badge(name,size,matte=False,muted=False,realm=False):
    im=fit(portrait(name),size,.56,.94)
    if muted:
        # Successor portraits stay a level-locked silhouette.
        alpha=im.getchannel('A')
        im=Image.new('RGBA',size,(62,52,93,0));im.putalpha(alpha)
    if not matte:
        return im
    w,h=size
    y,x=np.ogrid[0:h,0:w]
    glow=np.maximum(0.,1-((x/w-.5)**2*2.5+(y/h-.43)**2*1.8))
    bg=np.zeros((h,w,3),dtype='uint8')
    low,high=((46,23,40),(154,73,52)) if realm else ((17,39,38),(76,132,100))
    for i in range(3):
        bg[:,:,i]=(low[i]+(high[i]-low[i])*glow).astype('uint8')
    result=Image.fromarray(bg).convert('RGBA')
    result.alpha_composite(im)
    return result

def make_portraits():
    for directory in ('monsters','popups','archived','missionicon','derived/inferno/missions'):
        for path in sorted((ASSETS/directory).glob('*')):
            if path.suffix.lower() not in ('.jpg','.png'):
                continue
            f=path.name
            name=None
            m=re.fullmatch(r'(I?C\d+)(?:-(?:LAB-)?(?:\d+|small|medium|portrait)(?:-1)?)?\.(?:jpg|png)',f)
            if m:
                name=MONSTERS.get(m[1])
            m=re.fullmatch(r'(?:icon_)?G([1-5])(?:[_-]L(\d+))?(?:-\w+)?\.png',f)
            if m:
                group=int(m[1])
                level=min(3 if group==5 else 6,int(m[2] or 1))
                name=champ_name(group,level)
            m=re.fullmatch(r'monster(\d+)(?:\.v2)?\.png',f)
            if m:
                name=MONSTERS.get('C'+m[1])
            if f in ('malphus-portrait.jpg','lab_bolt.png','dave_icon.jpg','original-dave.png'):
                name={'malphus-portrait.jpg':'malphus','lab_bolt.png':'bolt'}.get(f,'dave')
            if not name:
                continue
            matte=path.suffix.lower()=='.jpg'
            size=(288,192) if 'portrait' in f else (170,130) if 'medium' in f else (128,112) if 'small' in f or directory=='missionicon' else (280,280) if '250' in f else (192,192)
            size=tuple(2*side for side in size)
            store(path.relative_to(ASSETS),badge(name,size,matte,'150G' in f,name in INFERNO))
    for path in (ASSETS/'popups').glob('guardian_select*.png'):
        group=CHAMPS.index(path.name.split('_')[2].split('.')[0])+1
        plate=badge(champ_name(group,6),(700,540),True,True,group==4)
        plate.alpha_composite(badge(champ_name(group,1),(352,300)),(4,230))
        store(path.relative_to(ASSETS),plate)
    for file,names in [('friendlymonster.png',['pokey','ichi']),('bandofmonsters.png',['eyera','dave','fink']),
                       ('monsterparty.png',['octo','bandito','pokey','drull-e1'])]:
        plate=Image.new('RGBA',(768,524))
        for i,name in enumerate(names):
            plate.alpha_composite(badge(name,(396,390)),(round(i*372/(len(names)-1)),int(110*(i%2))))
        store('popups/'+file,plate)

def validate(overlay):
    assert len(overlay)==58,len(overlay)
    for key,s in overlay.items():
        with Image.open(ASSETS/s['texture']) as im:
            w,h=s['atlasFrameWidth'],s['atlasFrameHeight']
            assert im.size==(s['textureWidth'],s['textureHeight'])==(w*s['columns'],h*s['rows'])
            assert im.mode=='RGBA'
            for i in range(s['columns']):
                for j in range(s['rows']):
                    b=im.crop((i*w,j*h,(i+1)*w,(j+1)*h)).getbbox()
                    assert b and b[2]>b[0] and b[3]>b[1],(key,i,j,b)
            for a in s['animations'].values():
                assert a['rows'] and 0<=min(a['rows'])<=max(a['rows'])<s['rows']
            assert s['directions']==s['columns'] and s['frames']==s['rows']*s['columns']
    for rel in OUTPUT:
        with Image.open(ASSETS/rel) as im:
            im.verify()

def main():
    global ROOT
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('masters',type=Path)
    parser.add_argument('--list',type=Path)
    args=parser.parse_args()
    ROOT=args.masters
    legacy=json.loads((DATA/'catalog.json').read_text(encoding='utf8'))['sprites']
    champs=json.loads((DATA/'champions-art.json').read_text(encoding='utf8'))['champions']
    overlay={}
    for key,name in {**MONSTERS,'C12Gold':'dave'}.items():
        overlay[key]=make_monster(key,legacy[key],name)
    for c in champs:
        for lv in c['levels']:
            key=c['id']+'_'+str(lv['level'])
            overlay[key]=make_champ(key,lv['sprite'],int(c['id'][1:]),lv['level'])
    for key in ('worker','inferno_worker','C200'):
        overlay[key]=make_worker(key,legacy[key])
    make_portraits()
    # Alternative pre-catalogue naming aliases are static compatibility copies.
    for rel,key in {'monsters/brain.png':'C9','monsters/bolt.png':'C3','monsters/zafreeti.png':'C15',
                    'monsters/inferno_worker.png':'inferno_worker','monsters/sprite.1.v2.png':'C1',
                    'monsters/projectx.png':'C11','monsters/bear.png':'G1_1','archived/worker.v1.png':'worker'}.items():
        store(rel,load(ASSETS/overlay[key]['texture']))
    validate(overlay)
    (DATA/'rehatched-unit-art.json').write_text(json.dumps(overlay,indent=2)+'\n',encoding='utf8')
    if args.list:
        args.list.write_text('\n'.join(sorted(OUTPUT))+'\n',encoding='utf8')
    print(f'{len(OUTPUT)} unit assets, {len(overlay)} validated sheets, {sum(v["frames"] for v in overlay.values())} cells.')

if __name__=='__main__':
    main()
