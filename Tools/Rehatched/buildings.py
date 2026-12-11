#!/usr/bin/env python3
"""Pack full-resolution BYMR 0.13.1 masters for the native Rehatched scene.
Usage: python Tools/Rehatched/buildings.py PATH/TO/BYMR_Assets [--list buildings.lst]
Requires Pillow and numpy. Does not write to gameplay data or overwrite original RAR files.
The registration table is (source x,y,uniform scale,strip rows) measured by matching
the RGBA patch's first frame to its corresponding high-resolution master.
"""
from pathlib import Path
import argparse, functools, json, math, re
import numpy as np
from PIL import Image, ImageOps, ImageFilter, ImageDraw
from concurrent.futures import ThreadPoolExecutor

ROOT=Path(__file__).resolve().parents[2]/'Plugins'/'BackyardMMO'
ASSETS=ROOT/'SourceAssets'
DATA=ROOT/'Content'/'Data'
CAT=json.loads((DATA/'catalog.json').read_text(encoding='utf-8'))
REG=json.loads(Path(__file__).with_name('producer-registration.json').read_text())
OUT='rehatched/yard'
Files=set()
Names=dict(enumerate('twig pebble putty goo flinger storage mushrooms locker juicer planner maproom generalstore hatchery townhall housing hatcherycontrol wall stonewall baiter cannon sniper bunker laser trap tesla academy horsey'.split(),1))
Names.update({0:'planner',51:'catapult',52:'simplesign',53:'eventpumpkin',54:'giantpumpkin',112:'outpost',113:'radiotower',114:'championcage',115:'aerial',116:'lab',117:'heavytrap',118:'railgun',119:'championchamber',127:'portal-gate',128:'inferno-housing',129:'quaketower',130:'infernocannon',132:'magmatower',133:'siegefactory',134:'siegelab',136:'spurtzcannon',137:'diamondspurtz',138:'stronghold',139:'outpost',140:'outpostdefender'})
Inf={1:'twig',2:'pebble',3:'putty',4:'goo',5:'flinger',6:'storage',8:'locker',13:'hatchery',14:'townhall',15:'housing',17:'wall',20:'cannon',21:'sniper',26:'academy',128:'housing',129:'quaketower',130:'infernocannon',132:'magmatower'}
InfMenu=dict(zip('bone_crusher coal_producer sulfur magma_producer sillo monster_locker hatchery monster_housing coal_wall iron_wall steel_wall canon_tower sniper_tower inferno_monster_academy quake_tower magma_tower booby_trap'.split(),[1,2,3,4,6,8,13,128,17,17,17,130,21,26,129,132,24]))
SurfMenu={'seige_factory':133,'siege_lab':134,'guard_tower':138,'black_diamond_spurtz_cannon_button':137,'spurtz_tower_button':136}
# Width in logical source pixels, independent of import resolution. The yard projects
# one 20px cell as a 40x20 diamond. Preserve the back corner and the collision centre.
Widths={1:89,2:94,3:100,4:92,5:128,6:100,7:42,8:126,9:111,10:132,11:140,12:106,13:135,14:191,15:203,16:123,17:43,18:43,19:109,20:93,21:83,22:132,23:91,24:34,25:89,26:123,27:177,51:122,52:66,53:46,54:85,112:190,113:90,114:268,115:99,116:138,117:39,118:105,119:115,127:203,128:203,129:100,130:103,132:99,133:137,134:138,136:98,137:98,138:170,139:177,140:151}
def save(im,rel):
    if rel in Files:return rel
    path=ASSETS/rel;path.parent.mkdir(exist_ok=True,parents=True)
    if path.suffix=='.jpg':im.convert('RGB').save(path,quality=97,subsampling=0)
    else:im.save(path,compress_level=6)
    Files.add(rel)
    return rel

def pick(i,realm,lv=1,cap=0):
    decor=R/'decorations'/f'{i}.webp'
    if decor.exists():return decor
    if i==127:return R/'art'/(['portal-rift','portal-stage2','portal-stage3','portal-stage4','portal-gate'][min(4,max(0,lv-1))]+'.webp')
    if realm=='inferno' and i in Inf:
        prefix='inferno'; name=Inf[i]
    else:
        prefix='surface';name=Names[i]
    high=Tiers.get((prefix,name),1)
    tier=min(lv,high)
    if cap>high>1:tier=1+math.floor((lv-1)*(high-1)/(cap-1)+.5)
    if tier>1:return R/'building-tiers'/f'{prefix}-{name}-{tier}.webp'
    inf=R/'art'/f'inferno-{name}.webp'
    if prefix=='inferno' and inf.exists():return inf
    if prefix=='inferno' and i==130:return R/'art'/'inferno-cannon.webp'
    path=R/'art'/(name+'.png')
    if not path.exists():path=path.with_suffix('.webp')
    assert path.exists(),(i,realm,lv,path)
    return path

def trim(im,n=12):
    box=im.getchannel('A').point(lambda v:255 if v>=n else 0).getbbox()
    assert box
    return (max(0,box[0]-2),max(0,box[1]-2),min(im.width,box[2]+2),min(im.height,box[3]+2))

@functools.lru_cache(12)
def packed(src):
    im=Image.open(src).convert('RGBA')
    if src.stem=='mushrooms':im=im.crop((0,0,256,256))
    b=trim(im,28);return im.crop(b),b

@functools.lru_cache(None)
def plate(src):
    im,box=packed(src)
    tag=('decor_' if src.parent.name=='decorations' else '')+src.stem.replace('-','_')
    # Physical texture size is independent from the Board's projected logical
    # plane. Keep every original texel of the registered high-definition crop.
    if tag == 'mushrooms':
        # New painting. Preserve the original box for the registered ground pivot.
        im = Image.open(Path(__file__).with_name('ArtMasters')/'mushroom.png').convert('RGBA')
    return save(im,f'{OUT}/art/{tag}.png'),box

def static(art,w,h,bottom,dx=0):
    return dict(texture=art,pixelWidth=round(w,4),pixelHeight=round(h,4),pivotX=round(w*.5-dx,4),pivotY=round(h-bottom,4))

def layout(b,l,src):
    i=b['id'];rel,(left,top,right,btm)=plate(src);ratio=(btm-top)/(right-left)
    w=Widths.get(i,0)
    if not w:
        w=51 if 28<=i<=50 else max(34,min(147,b['size']*1.4))
        if i in (121,131):w=49+6*(l['level']-1)
    if i in (1,2,3,4,6,13,14,20,21,23,25,26,115,118,129,130,132,134,136,137):
        w*=.92+.12*(l['level']-1)/max(1,len(b['levels'])-1)
    maxh={21:169,23:162,25:176,113:150,14:240,15:220,128:220,127:210,114:192,1:128,2:128,3:128,4:128,6:155}.get(i,1.58*w if w>65 else 2.05*w)
    w=min(w,maxh/ratio);h=w*ratio
    footprint=b.get('collisionFootprintWidth') or {13:100,16:100,137:70}.get(i,b['size'])
    ground=footprint/2
    if i in (17,18): ground=10.
    if i in (53,54):ground=14
    y=ground+min(w*.212,h*.25)
    if i in (17,18):y=20.5
    if 28<=i<=50:y=20.
    return static(rel,w,h,y),ground

def fit(im,w,h,border=0):
    pic=ImageOps.contain(im,(w-2*border,h-2*border),Image.Resampling.LANCZOS)
    canvas=Image.new('RGBA',(w,h));canvas.alpha_composite(pic,((w-pic.width)//2,(h-pic.height)//2));return canvas

def card(src,rel,silhouette=False):
    if rel in Files:return
    im,_=packed(src)
    if rel.endswith('.jpg'):
        # Preserve the Slate 120x160 aspect. Text is rendered independently
        # by the localized HUD above and below the painted subject.
        w,h=366,488
        icon=Image.new('RGBA',(w,h))
        icon.alpha_composite(fit(im,w-32,302,4),(16,98))
        alpha=icon.getchannel('A')
        y,x=np.mgrid[:h,:w];r=((x/w-.5)**2+((y/h-.4)*.88)**2)
        lum=(np.exp(-r*6)+.075*y/h)[:,:,None]
        bg=np.array([14.,31.,38.])+lum*np.array([45.,57.,31.])
        bg=Image.fromarray(bg.clip(0,255).astype('uint8')).convert('RGBA')
        if silhouette:
            icon=Image.new('RGBA',(w,h),(10,19,30));icon.putalpha(alpha)
        shadow=Image.new('RGBA',(w,h),(4,9,14));shadow.putalpha(alpha.filter(ImageFilter.GaussianBlur(10)).point(lambda a:int(a*.53)))
        bg.alpha_composite(shadow,(0,12));bg.alpha_composite(icon)
        d=ImageDraw.Draw(bg)
        for a,b in [(0,90),(410,487)]:
            d.rectangle((2,a,363,b),fill='#f6e6b5')
            line=b if a==0 else a
            d.line((2,line,363,line),fill='#85542d',width=6)
            d.line((4,line+(4 if a else -4),361,line+(4 if a else -4)),fill='#e8b45c',width=4)
        d.rectangle((2,2,363,485),outline='#523c28',width=6)
        d.rectangle((6,6,359,481),outline='#e5b560',width=4)
        for u in (14,351):
            for v in (92,408):
                d.polygon([(u,v-12),(u+10,v),(u,v+12),(u-10,v)],fill='#f6d276',outline='#754727',width=2)
        save(bg,rel)
    else:save(fit(im,320,320,5),rel)

def cards():
    y,x=np.mgrid[-1:1:192j,-1:1:384j]
    a=np.clip(1.-(x*x+y*y),0.,1.)
    contact=Image.new('RGBA',(384,192),(21,19,27))
    contact.putalpha(Image.fromarray(np.uint8(117*a**.68)))
    save(contact,f'{OUT}/signals/contact.png')
    cards_pending=[]
    for s in ('buildingbuttons','buildingthumbs'):
        for p in sorted((ASSETS/s).iterdir()):
            if p.name.startswith('rehatched_'):continue # extra_cards.mjs owns the new slots
            rel=p.relative_to(ASSETS).as_posix();key=p.name.split('.')[0];realm='surface';lv=1
            if m:=re.search(r'^([0-9]+)c?(?:\.(?:bb)?(\d+))?',p.name):
                i=int(m[1]);lv=max(1,int(m[2] or 1))
            elif key in InfMenu:
                i=InfMenu[key];realm='inferno';lv={'iron_wall':2,'steel_wall':3}.get(key,1)
            elif key.startswith('townhall_L'):i=14;realm='inferno';lv=int(key[-1])
            else:i=SurfMenu[key]
            cards_pending.append((pick(i,realm,lv),rel,'silhouette' in p.name))
    with ThreadPoolExecutor(max_workers=3) as pool:
        list(pool.map(lambda entry:card(*entry),cards_pending))
    # Quest rewards include a few direct legacy paths outside the local level join.
    # Preserve their source slot geometry, including the two seasonal yard props.
    for i,level,w,h in ((14,2,175,213),(14,3,214,205),(26,1,175,164),(132,1,107,108),(129,1,154,158)):
        rel=f'derived/inferno/buildings/{i}_art{level}_normal.png'
        save(fit(packed(pick(i,'inferno',level))[0],w*3,h*3),rel)
    for i,w,h in ((53,37,36),(54,335,197)):
        rel=CAT['buildings'][i-1]['texture']
        save(fit(packed(pick(i,'surface'))[0],w*(10 if i==53 else 2),h*(10 if i==53 else 2)),rel)
    for item in CAT['buildings'][6]['mushroomPresentation']['variants']:
        idx=item['frame']-1
        sh=Image.open(R/'art'/'mushrooms.png').crop((256*idx,0,256*(idx+1),256)).convert('RGBA')
        sh=sh.crop(trim(sh,18));top=item['top'];w,h=top['pixelWidth']*6,top['pixelHeight']*6
        if idx == 0:
            sh = Image.open(Path(__file__).with_name('ArtMasters')/'mushroom.png').convert('RGBA')
            w,h=top['pixelWidth']*10,top['pixelHeight']*10
        save(fit(sh,w,h),top['texture'])
        shadow=item['shadow'];shw,shh=shadow['pixelWidth']*4,shadow['pixelHeight']*4
        y,x=np.mgrid[:shh,:shw]; r=((x/shw-.5)*2.2)**2+((y/shh-.5)*2.7)**2
        mask=Image.fromarray(np.uint8(127*np.maximum(0.,1.-r)**1.6))
        plane=Image.new('RGBA',(shw,shh),(22,18,10));plane.putalpha(mask);save(plane,shadow['texture'])

def sheetmeta(art,clock,n,cols,fw,fh,lw,lh,x,y):
    keep='layout mode fps loop idleFrames startFrames attackFrames endFrames endFps sourceFrameCycle sourceDisplayHz sourceRandomStart sourceRandomStartFrames sourceDisplayPhaseCount sourceDegreesPerDirection sourceDirections facingSpace sourceFacingOffsetDegrees fastTickDivisor slowTickDivisor pausedFrameBehavior activityGate fillFrameScale refreshDisplayTicks jobStopBehavior directions relationship'.split()
    d={k:clock[k] for k in keep if k in clock}
    rows=math.ceil(n/cols)
    d.update(texture=art,frames=n,columns=cols,rows=rows,frameWidth=fw,frameHeight=fh,textureWidth=fw*cols,textureHeight=fh*rows,pixelWidth=round(lw,5),pixelHeight=round(lh,5),pivotX=round(-x,5),pivotY=round(-y,5))
    return d

TWIG_MOTION = ('twig',) + tuple(f'surface-twig-{i}' for i in range(2,6))

def registered_twig(stem,cells,variation):
    """Reconstruct small patches from their corresponding full-size plates.

    The five 34-frame source clips have only 74–76 pixels across. Decode
    each cell independently to avoid sampling adjacent frames. A single
    confidence map for the entire loop keeps fine detail fixed on the hub,
    frame and supports, clear of the rotating rim and advancing feed.
    """
    sx,sy,scale,_=REG[stem]
    w,h=cells[0].size
    size=(w*2,h*2)
    path=R/'art'/'twig.png' if stem=='twig' else R/'building-tiers'/(stem+'.webp')
    with Image.open(path) as src:
        master=src.convert('RGB').resize(size,Image.Resampling.LANCZOS,
            box=(sx,sy,sx+w*scale,sy+h*scale))
    # Verify registration before transferring any structure detail. The
    # master represents the hardware in the pose of source frame zero.
    reference=np.asarray(master.resize((w,h),Image.Resampling.LANCZOS),dtype=np.int16)
    error=np.abs(reference-np.asarray(cells[0].convert('RGB'),dtype=np.int16))
    if np.median(error)>9 or np.mean(error)>18:
        raise ValueError(f'{stem}: source frame zero and plate do not align')
    # Expand the moving region before smoothing. Static detail must never
    # ghost across the path of a moving tooth. The same blend is used for
    # every frame, including the loop boundary.
    motion=np.clip((variation-16.)/24.,0.,1.)
    weight=Image.fromarray(np.uint8(255*motion)).filter(ImageFilter.MaxFilter(3))
    weight=weight.resize(size,Image.Resampling.BILINEAR).filter(ImageFilter.GaussianBlur(.8))
    out=[]
    for cell in cells:
        rgb=cell.convert('RGB')
        patch=rgb.resize(size,Image.Resampling.LANCZOS)
        # Mild edge reconstruction with a local range constraint to avoid
        # light or dark outlines on the moving teeth.
        sharp=patch.filter(ImageFilter.UnsharpMask(radius=1,percent=42,threshold=5))
        lo=rgb.filter(ImageFilter.MinFilter(3)).resize(size,Image.Resampling.NEAREST)
        hi=rgb.filter(ImageFilter.MaxFilter(3)).resize(size,Image.Resampling.NEAREST)
        rgb=Image.fromarray(np.clip(np.asarray(sharp),np.asarray(lo),np.asarray(hi)))
        out.append(Image.composite(rgb,master,weight))
    return out

@functools.lru_cache(None)
def pack_motion(stem):
    sx,sy,scale,rows=REG[stem]
    im=Image.open(R/'producer-motion'/(stem+'.webp')).convert('RGBA')
    fw,fh=im.width//8,im.height//rows
    assert im.width==fw*8 and im.height==fh*rows
    # Import variable components separately. Retain the whole static master beneath,
    # saving most of the VRAM required by a full high-resolution flipbook.
    cells=[]
    for r in range(rows):
        for c in range(8):
            frame=im.crop((c*fw,r*fh,(c+1)*fw,(r+1)*fh))
            if frame.getbbox():cells.append(frame)
    n=len(cells); assert math.ceil(n/8)==rows
    # Keep the native motion patch cells intact. Palette quantization on
    # gradients caused flicker and severe banding at close zoom.
    w,h=fw,fh
    arr=np.stack([np.asarray(a) for a in cells])
    # Encode deltas on transparent pixels. WebP compression noise in otherwise
    # stationary regions must not oscillate or overwrite a higher-res static plate.
    rgb=arr[:,:,:,:3].astype(np.int16); diff=np.abs(rgb-rgb[0]).max(axis=3)
    variation=np.percentile(diff,95,axis=0)
    mask=Image.fromarray(np.where(variation>19,255,0).astype(np.uint8))
    mask=np.asarray(mask.filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.GaussianBlur(.65)))
    arr[:,:,:,3]=np.minimum(arr[:,:,:,3],mask)
    arr[arr[:,:,:,3]==0]=0
    if stem in TWIG_MOTION:
        frames=registered_twig(stem,cells,variation)
        w,h=frames[0].size
        for frame,original in zip(frames,arr):
            # Upsample only the original delta footprint. No changes to
            # registration, source timing or the opaque body beneath it.
            alpha=Image.fromarray(original[:,:,3]).resize((w,h),Image.Resampling.BILINEAR)
            frame.putalpha(alpha)
    else:
        frames=map(Image.fromarray,arr)
    dest=Image.new('RGBA',(8*w,rows*h))
    for j,frame in enumerate(frames):
        dest.paste(frame,((j%8)*w,(j//8)*h))
    assert dest.getbbox(),stem
    rel=save(dest,f'{OUT}/motion/{stem.replace("-","_")}.png')
    return rel,n,w,h,sx,sy,scale*fw,scale*fh

def motion(src,base,clock):
    rel,n,w,h,x,y,pw,ph=pack_motion(src.stem)
    _,(u,v,r,b)=plate(src);k=base['pixelWidth']/(r-u)
    d=sheetmeta(rel,clock,n,8,w,h,pw*k,ph*k,(x-u)*k-base['pivotX'],(y-v)*k-base['pivotY'])
    old=clock.get('frames',n)
    cyc=clock.get('sourceFrameCycle',list(range(old)))
    d['sourceFrameCycle']=cyc
    if n!=old and max(cyc)>=n:d['sourceFrameCycle']=[min(n-1,int(f*n/old)) for f in cyc]
    elif n>old:d['sourceFrameCycle']=[min(n-1,round(f*(n-1)/max(1,old-1)))for f in cyc]
    return d

def texcoords(base,x,y,ww,hh):
    w=base['pixelWidth'];h=base['pixelHeight']
    return w*ww,h*hh,w*(x-.5*ww)-base['pivotX'],h*(y-.5*hh)-base['pivotY']

@functools.lru_cache(None)
def lamp(kind,n,colour,idx):
    # Native status layer flipbooks. Frames in the parent descriptor still come
    # from the original authoritative aim, fill, cooldown and research clocks.
    cols=min(8,n);s=112;im=Image.new('RGBA',(s*cols,s*math.ceil(n/cols)))
    y,x=np.mgrid[-1:1:s*1j,-1:1:s*1j]
    for f in range(n):
        angle=math.tau*f/n+idx*2.094; phase=.5-.5*math.cos(angle);t=f/max(1,n-1)
        tint=np.array(colour)
        if kind=='fill':
            edge=np.maximum(np.abs(x)-.26,np.abs(y)-.88)
            inner=(np.abs(x)<.19)&(np.abs(y)<.79)
            g=(y>(.79-1.58*t))&inner
            a=np.where(edge<0,232,0)
            rgb=np.where(inner[:,:,None],np.array([21,36,42]),np.array([223,164,65]))
            rgb=np.where(g[:,:,None],tint,rgb);rgb=np.where((inner&(np.abs(np.sin((y+.8)*math.pi*3))<.09))[:,:,None],np.array([48,38,29]),rgb)
        else:
            cx=cy=0.;r=.83;lum=.32+.55*phase
            if kind=='aim':
                cx=.72*math.cos(angle);cy=.63*math.sin(angle);r=.27;lum=.92
            if kind=='spark':
                cx=.31*math.cos(angle);cy=.51-1.12*t;r=.26+.16*phase;lum=phase
            if kind=='charge':lum=min(1.,f/32,max(0.,(n-f)/14));r=.4+.43*lum
            if kind=='pulse':lum=math.sin(math.pi*t)**2;r=.5+.4*lum
            if kind=='water':cx=.47*math.sin(angle);cy=.32*math.cos(angle*2);r=.30
            px=x-cx;py=y-cy;rad=(px*px+py*py)/(r*r)
            hot=np.exp(-rad*14)
            rgb=tint+(255.-tint)*hot[:,:,None]
            halo=np.exp(-rad*2.7)
            flare=np.exp(-np.abs(py)*50-np.abs(px)*5)+np.exp(-np.abs(px)*55-np.abs(py)*6)
            a=255*np.minimum(1.,lum*(halo+.52*hot+.36*flare))*np.clip((1.-np.maximum(np.abs(x),np.abs(y)))*9,0,1)
        tex=Image.fromarray(np.uint8(np.dstack((rgb,a))))
        im.paste(tex,(f%cols*s,f//cols*s))
    name=f'{OUT}/signals/{kind}_{n}_{bytes(colour).hex()}_{idx}.png'
    save(im,name)
    return name,cols,s

def signal(base,clock,kind,colour,box,idx=0):
    n=clock['frames'];rel,cols,s=lamp(kind,n,colour,idx)
    return sheetmeta(rel,clock,n,cols,s,s,*texcoords(base,*box))

def gate(src,base):
    # The Rehatched cage is one RGBA master. Separate the front gate from
    # its posts for the pre-existing open/closed visit state.
    from PIL import ImageDraw
    im,box=packed(src);im=im.copy()
    mask=im.getchannel('A');draw=ImageDraw.Draw(mask)
    coords=[(61,195),(71,200),(77,193),(111,193),(140,208),(151,228),(146,318),(65,282)]
    k=Image.open(src).width/380
    draw.polygon([(round(x*k-box[0]),round(y*k-box[1]))for x,y in coords],fill=0)
    im.putalpha(mask)
    opening=save(im,f'{OUT}/art/cage_open.png')
    return {'closed':base,'open':dict(base,texture=opening)}

def fabric(src,base,clock):
    # Rigid pole, local cloth flutter. Each strip retains the same frame count
    # and heading as the old decoration cycle, with the BYMR flag as the master.
    flag=ImageOps.contain(packed(src)[0],(194,230),Image.Resampling.LANCZOS)
    w,h=flag.size
    arr=np.asarray(flag);n=clock['frames'];cols=7
    page=Image.new('RGBA',(w*cols,h*math.ceil(n/cols)))
    y,x=np.mgrid[0:h,0:w]
    for j in range(n):
        dy=np.clip((x/w-.17)*1.5,0,1)*np.clip((.69-y/h)*11,0,1)*np.sin(x/w*5-j/n*math.tau)*4.
        ys=y+dy;y0=np.floor(ys).astype(int).clip(0,h-1);y1=np.minimum(h-1,y0+1)
        a=(ys-y0).clip(0,1)[:,:,None]
        tex=(arr[y0,x]*(1-a)+arr[y1,x]*a).astype(np.uint8)
        page.paste(Image.fromarray(tex),(j%cols*w,j//cols*h))
    rel=save(page,f'{OUT}/flags/f_{src.stem}.png')
    d=sheetmeta(rel,clock,n,cols,w,h,base['pixelWidth'],base['pixelHeight'],-base['pivotX'],-base['pivotY'])
    d['wholeSprite']=True;return d

def bunker_door(base,clock):
    # The BYMR door sits at a different position on each of the five masters.
    # These four corners are in the density-normalized, trimmed 288px plate.
    from PIL import ImageDraw
    quads={
        'bunker':[(165,157),(199,146),(200,190),(166,201)],
        'surface_bunker_2':[(175,167),(205,158),(208,199),(180,209)],
        'surface_bunker_3':[(171,170),(202,160),(204,201),(174,212)],
        'surface_bunker_4':[(151,175),(186,164),(188,205),(153,218)],
        'surface_bunker_5':[(157,172),(192,163),(193,205),(160,215)]}
    stem=Path(base['texture']).stem
    ref_width,ref_height={'bunker':(288,270),'surface_bunker_2':(288,287),
        'surface_bunker_3':(286,288),'surface_bunker_4':(269,288),'surface_bunker_5':(276,288)}[stem]
    quad=quads[stem];left=min(a for a,b in quad)-2;top=min(b for a,b in quad)-2
    w=max(a for a,b in quad)+3-left;h=max(b for a,b in quad)+3-top
    sw=base['pixelWidth']/ref_width;sh=base['pixelHeight']/ref_height
    n=clock['frames'];cols=8;size=128
    slab=Image.new('RGBA',(cols*size,math.ceil(n/cols)*size))
    norm=[((x-left)*size/w,(y-top)*size/h) for x,y in quad]
    yy,xx=np.mgrid[:size,:size]
    for j in range(n):
        t=j/max(n-1,1);t=t*t*(3-2*t)
        if not j:continue
        left_y=norm[3][1]*(1-t)+norm[0][1]*t
        right_y=norm[2][1]*(1-t)+norm[1][1]*t
        mask=Image.new('L',(size,size))
        ImageDraw.Draw(mask).polygon([(norm[0][0],left_y),(norm[1][0],right_y),norm[2],norm[3]],fill=255)
        glow=np.exp(-(((xx-64)/62)**2+((yy-96)/16)**2))*t
        edge=np.clip(1-np.abs((left_y+(right_y-left_y)*xx/size)-yy)/5.,0,1)
        rgb=np.array([14,13,26])+glow[:,:,None]*[211,78,6]+edge[:,:,None]*[189,122,46]
        frame=Image.fromarray(np.uint8(np.clip(np.dstack((rgb,np.asarray(mask))),0,255)))
        slab.paste(frame,((j%cols)*size,(j//cols)*size))
    rel=save(slab,f'{OUT}/signals/door_{stem}.png')
    return sheetmeta(rel,clock,n,cols,size,size,w*sw,h*sh,left*sw-base['pivotX'],top*sh-base['pivotY'])

def add_fx(out,b,l,src):
    base=out['composite'];i=b['id'];clock=l.get('animation')
    blue=(56,230,255);gold=(255,171,37);lime=(167,255,68);fire=(255,87,30)
    # The local slot replaces desktop windows and tabs as well as board textures.
    if i==114: out['championCageComposites']=gate(src,base)
    if i==140:
        rel={'self':lime,'ally':blue,'enemy':fire,'neutral':gold}
        out['mapRoomRelationshipAnimations']={r:signal(base,a,'glow',rel[r],(.5,.24,.71,.52))for r,a in l['mapRoomRelationshipAnimations'].items()}
    if src.stem in REG:
        if l.get('layeredAnimation'):clock=l['layeredAnimation']['layers'][0]
        if clock is None:
            clock={'mode':'activity','activityGate':'hatching','fps':40,'fastTickDivisor':2,'slowTickDivisor':7,'sourceDisplayHz':40,'loop':True,'pausedFrameBehavior':'reset'}
        out['animation']=motion(src,base,clock);return
    if clock:
        if i==22:out['animation']=bunker_door(base,clock);return
        if 28<=i<=50:out['animation']=fabric(src,base,clock);return
        p={6:('fill',blue,(.5,.49,.15,.34)),8:('glow',blue,(.57,.48,.52,.49)),9:('pulse',lime,(.52,.16,.62,.33)),21:('aim',gold,(.5,.18,.95,.23)),23:('aim',fire,(.5,.19,.92,.39)),25:('charge',blue,(.5,.14,.78,.40)),26:('spark',gold,(.50,.30,.4,.5)),71:('glow',gold,(.5,.15,.58,.30)),105:('water',blue,(.5,.29,.61,.5))}
        mode,color,box=p[i]
        out['animation']=signal(base,clock,mode,color,box)
        if 'damaged' in clock:out['animation']['damaged']=signal(base,clock['damaged'],mode,fire,box)
    if 'layeredAnimation' in l:
        lights=[]
        for j,c in enumerate(l['layeredAnimation']['layers']):
            box=[(.5,.54,.4,.35),(.27,.57,.3,.26),(.73,.57,.3,.26)][j]
            lights.append(signal(base,c,'glow' if i==116 else 'spark',blue if i==116 else gold,box,j))
        out['layeredAnimation']={'base':base,'layers':lights}
    if 'railgunLayers' in l:
        out['railgunLayers']={}
        for state,var in l['railgunLayers'].items():
            out['railgunLayers'][state]={'base':base,'turret':signal(base,var['turret'],'aim',blue if state=='normal' else fire,(.51,.34,.94,.61))}
    if 'infernoTowerLayers' in l:
        out['infernoTowerLayers']={}
        for state,var in l['infernoTowerLayers'].items():
            layers=[]
            for idx,c in enumerate(var['layers']):
                a=signal(base,c,'pulse' if i==129 else 'aim',fire if idx==0 else gold,(.5,.25+.38*idx,.89,.40),idx)
                layers.append(a)
            out['infernoTowerLayers'][state]={'base':base,'layers':layers}

def make_catalog():
    tables={'schema':1}
    for k,realm in [('buildings','surface'),('infernoBuildings','inferno')]:
        result={}
        for b in CAT[k]:
            i=b['id']
            if 122<=i<=126 or not b['levels']:continue
            row=[]
            for level in b['levels']:
                src=pick(i,realm,level['level'],len(b['levels']))
                base,foot=layout(b,level,src)
                kind='timber' if i in (1,5,10,15,17,19,21,27,51,114,128)or b['type']=='decoration' else 'stone' if i in (8,11,14,18,22,26,127,138,139) else 'machinery'
                rub=R/'art'/f'rubble-{kind}.png'
                rw=base['pixelWidth']*.91
                rh=rw*packed(rub)[0].height/packed(rub)[0].width
                out={'composite':base,'groundY':round(foot,4),'destroyedComposite':static(plate(rub)[0],rw,rh,foot+rh*.5)}
                add_fx(out,b,level,src);row.append(out)
            result[str(i)]=row
        tables[k]=result
    return tables

def check(t):
    if isinstance(t,list):
        for a in t:check(a)
    if isinstance(t,dict):
        if 'texture' in t:
            assert t['texture'] in Files and (ASSETS/t['texture']).exists(),t
            assert t['pixelWidth']>0 and t['pixelHeight']>0
            if 'frames' in t:
                with Image.open(ASSETS/t['texture']) as p:
                    assert p.size==(t['textureWidth'],t['textureHeight']),t
                    assert p.width==t['frameWidth']*t['columns'] and p.height==t['frameHeight']*t['rows']
                assert 0<t['frames']<=t['columns']*t['rows']
                if t.get('mode')=='activity':assert t['sourceFrameCycle']
                for field in ('sourceFrameCycle','attackFrames','startFrames','idleFrames'):
                    assert all(0<=v<t['frames'] for v in t.get(field,[])),(t['texture'],field,t.get(field),t['frames'])
        for v in t.values():check(v)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('rehatched',type=Path);p.add_argument('--list',type=Path);args=p.parse_args()
    R=args.rehatched
    Tiers={}
    for a in json.loads((R/'building-tiers'/'manifest.json').read_text())['assets']:
        key=a['realm'],a['type'];Tiers[key]=max(a['level'],Tiers.get(key,1))
    cards()
    # Prepack once per mounted master. The final catalog assembly stays
    # deterministic and always reuses the same (source, crop) registration.
    sources=set()
    for key,realm in [('buildings','surface'),('infernoBuildings','inferno')]:
        for b in CAT[key]:
            if 122<=b['id']<=126:continue
            for l in b['levels']:sources.add(pick(b['id'],realm,l['level'],len(b['levels'])))
    with ThreadPoolExecutor(max_workers=3) as pool:
        list(pool.map(plate,sorted(sources)))
        list(pool.map(pack_motion,sorted(src.stem for src in sources if src.stem in REG)))
    tables=make_catalog();check(tables)
    (DATA/'rehatched-buildings.json').write_text(json.dumps(tables,separators=(',',':'))+'\n',encoding='utf-8')
    if args.list:args.list.write_text('\n'.join(sorted(Files))+'\n',encoding='utf-8')
    print('Rehatched buildings:',len(Files),'textures,',sum(len(a)for k in ['buildings','infernoBuildings']for a in tables[k].values()),'level bindings')
