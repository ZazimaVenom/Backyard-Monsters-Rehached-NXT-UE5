#!/usr/bin/env python3
"""Repack the Rehatched map in the plugin's existing logical slots.

Usage: python map.py /path/to/BYMR_Assets --planet ./planet.png --tribes ./tribes.png
Requires Node.js, ImageMagick 7, Inkscape, Pillow and a C++17 compiler. Original geometry and atlas lengths
come from Map Room 3 logical units, independent of texture density. The planet
and tribal portrait masters are stored in the ArtMasters directory.
"""
import argparse, os, math, subprocess, tempfile, shutil, json
from pathlib import Path
from functools import lru_cache
from PIL import Image

HERE = Path(__file__).resolve().parent
PLUGIN = HERE.parents[1] / 'Plugins/BackyardMMO'
DEFAULT = HERE/'ArtMasters'
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('rehatched', type=Path)
parser.add_argument('--planet', type=Path, default=DEFAULT/'planet.png')
parser.add_argument('--tribes', type=Path, default=DEFAULT/'tribes.png')
parser.add_argument('--frontier',type=Path,default=DEFAULT/'frontier.png')
parser.add_argument('--out', type=Path, default=PLUGIN/'SourceAssets')
parser.add_argument('--inventory', type=Path, default=Path('map.lst'))
parser.add_argument('--descent',type=Path,default=DEFAULT/'descent.png')
args = parser.parse_args()
os.environ.setdefault('MAGICK_THREAD_LIMIT','2')
A,R=args.out,args.rehatched
SLOTS=PLUGIN/'SourceAssets'
temp=tempfile.TemporaryDirectory()
T=Path(temp.name)
art=json.loads((PLUGIN/'Content/Data/maproom-art.json').read_text())
written=set()
def run(*args):
    subprocess.run([str(x) for x in args],check=True, stdout=subprocess.DEVNULL)
def output(path):
    path=Path(path)
    written.add(path.as_posix())
    (A/path).parent.mkdir(parents=True,exist_ok=True)
    return A/path
def convert(dst, *ops):
    path=output(dst)
    run('magick',*ops,'-strip','-depth','8','-quality','96',path)
@lru_cache(maxsize=None)
def resource(name):
    if isinstance(name,int): source=R/f'decorations/{name}.webp'
    else:
        source=R/'art'/f'{name}.png'
        if not source.exists():source=source.with_suffix('.webp')
    # Keep every texel of the cutout through the final SVG composition.
    cache=T/(str(name)+'.png')
    run('magick',source,'-trim','+repage','-depth','8',cache)
    return cache
@lru_cache(maxsize=None)
def webp_cutout(path):
    out=T/(path.parent.name+'-'+path.stem+'.png')
    run('magick',path,'-trim','+repage','-depth','8',out)
    return out
def placed(name,x,y,w,h,cover=False):
    path=name if isinstance(name,Path) else resource(name)
    if path.suffix=='.webp':path=webp_cutout(path)
    fit='slice' if cover else 'meet'
    return f'<image xlink:href="{path.resolve().as_uri()}" x="{x}" y="{y}" width="{w}" height="{h}" preserveAspectRatio="xMidYMid {fit}"/>'
def ell(x,y,rx,ry,c,a=1,stroke='none',sw=1):
    return f'<ellipse cx="{x}" cy="{y}" rx="{rx}" ry="{ry}" fill="{c}" fill-opacity="{a}" stroke="{stroke}" stroke-width="{sw}"/>'
def path(d,c='none',stroke='none',sw=1,alpha=1):
    return f'<path d="{d}" fill="{c}" stroke="{stroke}" stroke-width="{sw}" opacity="{alpha}" stroke-linecap="round" stroke-linejoin="round"/>'
def rect(x,y,w,h,c,rad=0,stroke='none',sw=1):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rad}" fill="{c}" stroke="{stroke}" stroke-width="{sw}"/>'
def group(x,y,element):
    return f'<g transform="translate({x},{y})">{element}</g>'
def svg(dst,w,h,body,scale=1):
    # Re-rasterise the vector layers at double the previous density.
    # Each caller specifies the authored units and its original packing ratio.
    scale*=2
    src=T/'layout.svg'
    src.write_text(f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{w}" height="{h}" viewBox="0 0 {w} {h}">{body}</svg>')
    raw=T/'sprite.png'
    run('inkscape',src,'--export-filename='+str(raw),'--export-width='+str(round(w*scale)),'--export-height='+str(round(h*scale)))
    if isinstance(dst,Path) and dst.is_absolute():shutil.copyfile(raw,dst)
    elif str(dst).endswith('.jpg'):convert(dst,raw,'-background','#171d37','-alpha','remove')
    else:shutil.copyfile(raw,output(dst))
def shadow(x,y,r):
    return ell(x,y,r,r*.32,'#18321f',.24)+ell(x,y-r*.05,r*.78,r*.23,'#001917',.32)
def icon(name,source,size,foot,side=0,dst=None):
    slot=art['icons'][name]
    w,h=slot['imageWidth'],slot['imageHeight']
    cx,cy=w*.5,h*.5
    y=cy+foot
    body=shadow(cx,y-1,size*.48)
    body+=placed(source,cx-size/2,y-size+2,size,size)
    if side:
        # Put the emblem in front of the base. A small colour pennant stays
        # legible at overview scale where the individual totem is only a few px.
        color={107:'#e6453f',106:'#41ceeb',71:'#f2b82f',73:'#bb73fa'}[side]
        body+=path('M44 38 V10','none','#44252a',2)
        body+=path('M44 10 L56 13 L52 17 L56 21 L44 19 Z',color,'#42202c',1.1)
        body+=path('M45 11 L54 13.5','none','#ffebb2',.8)
        body+=placed(side,38,20,19,24)
    svg(dst or slot['path'],w,h,body,4)
# Use the matching PHP site artwork; their rendered footprint stays inside a hex.
icon('playerBase','townhall',54,15)
icon('resourceCell','outpost',54,15)
icon('stronghold','stronghold',62,16)
icon('wildMonsterBase','mr2core',44,15,107)
# The four tribes share a core but have their own landmark. Regenerating
# tribes use the two original PHP damage paintings, without their standing totem.
for tag,totem in [('kozu',106),('abunakki',71),('dreadnaught',73)]:
    icon('wildMonsterBase','mr2core',44,15,totem,'worldmap/icons/wild_'+tag+'.png')
for state in ('damaged','destroyed'):
    icon('wildMonsterBase','mr2core-'+state,44,15,0,'worldmap/icons/wild_core_'+state+'.png')

def tier_art(source,tier):
    if tier==1:return resource(source)
    return R/'building-tiers'/f'surface-{source}-{tier}.webp'
for name,source,key,size,last in [('resource','outpost','resourceCell',54,5),('stronghold','stronghold','stronghold',62,3)]:
    for tier in range(1,last+1):
        img=tier_art(source,tier)
        suffix='' if tier==1 else f'_t{tier}'
        if tier>1:icon(key,img,size,16 if key=='stronghold' else 15,0,art['icons'][key]['path'][:-4]+suffix+'.png')
        svg(f'worldmap/hud/bookmark_thumbnail_{name}{suffix}.png',40,32,shadow(20,28,14)+placed(img,4,0,32,31),4)

for key,item in art['icons'].items():
    if not key.startswith('fortification'):continue
    w,h=90,61
    dx=-32 if 'West' in key else 32 if 'East' in key else 0
    dy=-18 if 'North' in key else 18 if 'South' in key else 0
    if dy:dx*=.69
    for tier in range(1,6):
        body=shadow(45,44,20)
        for i in (5,4,3,2):
            if dx:body+=placed('stonewall',45+dx*i/5-8,33+dy*i/5-9,16,16)
        # BYMR supplied three tower masters. The two highest template bands
        # keep the final tower and add one, then two flanking brass bastions.
        body+=placed(tier_art('outpostdefender',min(3,tier)),20,2,50,48)
        if tier>=4:
            for side in ([-1] if tier==4 else [-1,1]):
                body+=placed('wall',45+20*side-10,29,20,21)
        suffix='' if tier==1 else f'_t{tier}'
        svg(item['path'][:-4]+suffix+'.png',w,h,body,3)
colors={'blue':'#33dbff','green':'#93ff46','red':'#ff5365','yellow':'#ffdd42','orange':'#ff8d3c'}
for name,hue in list(colors.items())[:4]:
    beam=ell(45,10,10,10,hue,.14)+ell(45,10,6,6,hue,.38)+ell(45,10,3.6,3.6,hue,1,'#162948',.8)+ell(44,9,1.5,1.5,'#fffde5')
    svg(f'worldmap/icons/fortification_light_{name}_v2.png',90,61,beam,2)
    ring=ell(52,40,35,15,hue,.20,'#203931',2)+ell(52,40,34.5,14.5,'none',1,hue,1.8)+ell(52,40,31.5,12,'none',1,'#fffee7',.8)
    svg(f'worldmap/overlays/glow_{name}.png',104,68,ring,2)

for front in [False,True]:
    key='fullyFortified'+('Front' if front else 'Back')
    info=art['icons'][key]
    w,h=info['imageWidth'],info['imageHeight']
    body=''
    for i in range(9):
        t=math.pi*(i+.5)/9*(1 if front else -1)
        x=w/2+36*math.cos(t);y=h/2+7+17*math.sin(t)
        body+=placed('wall',x-7,y-9,14,14)
    svg(info['path'],w,h,body,3)
dome='<defs><radialGradient id="shield" cx=".49" cy=".68" r=".59"><stop stop-color="#88ffff" stop-opacity="0.01"/><stop offset=".70" stop-color="#7dedff" stop-opacity=".08"/><stop offset=".93" stop-color="#73ddff" stop-opacity=".35"/><stop offset="1" stop-color="#ddffff" stop-opacity=".65"/></radialGradient></defs>'
dome+=path('M9 64 A43 42 0 0 1 95 64 A43 17 0 0 1 9 64 Z','url(#shield)','#ccffff',1.5)
dome+=path('M18 49 Q23 34 40 29 M46 28 L50 27','none','#ecffff',3,.84)
svg('worldmap/icons/damage_protection.png',104,106,dome,2)
for suf,artwork in [('', 'inferno-townhall'),('_tile','portal-gate')]:
    svg('worldmap/icons/hellraiser_event_base'+suf+'.png',156,88,shadow(78,71,40)+placed(artwork,36,3,84,74),2)

# Use the same terrain selectors for all twenty-eight source altitude variants.
# Their feet line up with (52,34) even on the many asymmetrically padded slots.
for item in art['tiles']:
    category=Path(item['path']).stem[:-2]; n=int(Path(item['path']).stem[-2:])-1
    x=52-item['offsetX'];y=34-item['offsetY']
    w,h=item['imageWidth'],item['imageHeight']
    if category=='clover':
        # A small, low tuft keeps walkable grass distinct from blocking canopies.
        size=13+n
        body=shadow(x,y+4,size*.51)+placed([94,95,92,91,93,86][n],x-size*.5,y-size*.62,size,size)
        if n%2:body+=placed(94,x+7,y-3,8,8)
    else:
        groups={'greenplant':[86,87,86,87,86],'brownplant':[90,89,90,86,89],'borderplant':[87,89,86,87,89],'spiky':[88,89,90,88,89,90,88]}
        name=groups[category][n]; size=30+(n%3)*5+(11 if category=='borderplant' else 0)
        base=y+11
        body=shadow(x,base-2,25)
        body+=placed(name,x-size*.54,base-size,size,size)
        body+=placed([67,86,91,95,90][n%5],x+4,base-18,22,21)
        body+=placed([86,90,67,94,86][n%5],x-24,base-12,15,15)
    svg(item['path'],w,h,body,2)

# Forty source clock positions in each horizontal buff sheet. Every point is
# inside the 100x110 UV cell, with isolated highlights for bilinear filtering.
for key,item in art['strongholdEffects'].items():
    hue={'player':'#4ee7ff','enemy':'#ff584e','neutral':'#ffea67','mixed':'#d988ff'}[key]
    body=''
    for frame in range(40):
        t=math.tau*frame/40
        cell=''
        for ring in range(3):
            phase=(frame/40+ring/3)%1
            radius=31+10*phase
            yy=84-39*phase
            cell+=ell(50,yy,radius,radius*.35,'none',1,hue,1.2)
            for p in range(3):
                angle=t+math.tau*p/3+ring
                xx=50+radius*math.cos(angle); yy2=yy+radius*.35*math.sin(angle)
                tint='#ff9a87' if key=='mixed' and p%2 else hue
                cell+=ell(xx,yy2,4,4,tint,.28)+ell(xx,yy2,1.9,1.9,'#f2fff8')
        body+=group(frame*100,0,cell)
    svg(item['path'],4000,110,body)
health=''
for row in range(17):
    length=(17-row)*39/17
    health+=group(0,row*4,rect(0,0,41,4,'#10152c',1.25)+rect(1,1,length,2,('#76fce8' if row<8 else '#ffdd36' if row<13 else '#ff725b'),.8))
svg('worldmap/cell_health_bar.png',41,68,health,2)

# Slate icon set with a shared optical grid. Painted inset, enamel keyline,
# clear silhouettes at 24 dp and fill changes on hover.
def plate(w,h):
    return rect(1,1,w-2,h-2,'#0a1024',5,'#080d22',1.5)+rect(2,2,w-4,h-6,'#24325b',4,'#4c6287',1)+path(f'M6 3 H{w-6}','none','#7587a3',.7)
for name,w,h in [('hud/buttons_background',276,54),('hud/coordinates_background',122,39),('rollover/background',200,55),('rollover/button_background',36,36)]:
    svg('worldmap/'+name+'.png',w,h,plate(w,h),2)
for key,d in {'zoom_in':'M8 13 H18 M13 8 V18','zoom_out':'M8 13 H18','full_screen':'M6 10 V6 H10 M16 6 H20 V10 M20 16 V20 H16 M10 20 H6 V16'}.items():
    svg('worldmap/hud/options/button_'+key+'.png',26,26,plate(26,26)+path(d,'none','#83ecdf',2.5),4)
glyphs={'bookmark_add':'M10 27 V7 H24 V27 L17 22 Z M21 18 H30 M25.5 13.5 V22.5','bookmark_remove':'M10 27 V7 H24 V27 L17 22 Z M21 18 H30',
        'enter':'M17 8 H26 V28 H17 M7 18 H21 M15 12 L21 18 L15 24',
        'message':'M7 10 H29 V26 H7 Z M8 11 L18 19 L28 11',
        'alliance':'M18 6 L28 10 V17 Q27 25 18 29 Q9 25 8 17 V10 Z M13 16 L17 20 L24 13',
        'truce':'M18 27 V9 M9 14 L18 9 L27 14 M11 27 L18 20 L25 27',
        'scout_attack':'M21 21 L28 28 M23 15 A8 8 0 1 1 7 15 A8 8 0 1 1 23 15 Z M12 15 L15 12'}
for key,d in glyphs.items():
    for hover in [False,True]:
        color='#ffdb40' if hover or key=='bookmark_remove' else '#8af2e0'
        body=plate(36,36)+path(d,'none','#071d33',4.5)+path(d,'none',color,2.2)
        svg('worldmap/rollover/button_'+key+('_rollover' if hover else '')+'.png',36,36,body,3)
        if key=='truce' and not hover:svg('worldmap/rollover/icon_truce.png',36,36,path(d,'none',color,2.2),3)

# Calibrated against the full uncropped horizon. Maintain its aspect in Slate.
baker=T/('map-bake.exe' if os.name=='nt' else 'map-bake')
run(os.environ.get('CXX','g++'),'-O3','-std=c++17','-Werror','-Wall','-Wextra',HERE/'map_bake.cpp','-o',baker)
def landscape(realm,source,w,h):
    # Add fresh material detail under a hue/ellipse mask. Preserve registration
    # of the horizon and exclude the sky, water, clouds, river and lava.
    dark=realm=='inferno'
    for master,key,sigma in [('slate' if dark else 'meadow','ground',8),('basalt' if dark else 'canopy','border',2.2)]:
        run('magick',HERE/'TerrainMasters'/(master+'.png'),'-alpha','off','-depth','8','-write',
            'rgb:'+str(T/(key+'.rgb')),'-blur',f'0x{sigma}','-depth','8','rgb:'+str(T/(key+'_soft.rgb')))
    run('magick',source,'-alpha','off','-filter','Lanczos','-resize',f'{w}x{h}!',
        '-unsharp','0x1.4+0.52+0.007','-depth','8','rgb:'+str(T/'base.rgb'))
    run(baker,realm,T,w,h)
    return ['-size',f'{w}x{h}','-depth','8','rgb:'+str(T/'packed.rgb'),'-sampling-factor','4:4:4']
# This bake creates a full overview plus a registered 3/7 detail crop.
run('node',HERE/'pack_planet.mjs',A.resolve(),args.planet.resolve())
written.update(('worldmap/background.jpg','ui/map.v1.jpg'))
# A tall composition retains the entire procession from camp to fortress.
convert('ui/descent_maproom2.jpg',args.descent,'-filter','Lanczos','-resize','1400x3684!',
        '-unsharp','0x1.1+0.48+0.008','-sampling-factor','4:4:4')
convert('monsters/bunker-medium.jpg',resource('bunker'),'-resize','600x460','-gravity','center','-background','#172740','-extent','600x460','-alpha','remove')
# Exact 3-by-2 authored portrait atlas, with a small gutter inside each square.
tribes=['abunakki','brukkarg','dreadnaut','kozu','legionnaire','moloch']
portraits={}
with Image.open(args.tribes) as sheet:
    tw,th=sheet.width//3,sheet.height//2
    assert tw==th
for i,tribe in enumerate(tribes):
    img=T/f'{tribe}.png';portraits[tribe]=img
    run('magick',args.tribes,'-crop',f'{tw-8}x{th-8}+{(i%3)*tw+4}+{(i//3)*th+4}','+repage',img)
    if tribe=='moloch':
        # Keep the dedicated illustrated PHP portrait wherever one is present.
        run('magick',resource('moloch-envoy'),'-resize','840x840','-gravity','center','-background','#351e34','-extent','840x840','-alpha','remove',img)
    for f in SLOTS.glob(f'monsters/tribe_{tribe}_50*.jpg'):
        convert(f.relative_to(SLOTS),img,'-resize','384x384')
    for f in SLOTS.glob(f'worldmap/rollover/tribe_{tribe}.png'):
        convert(f.relative_to(SLOTS),img,'-resize','384x384')
    for f in SLOTS.glob(f'popups/tribe_{tribe}*.png'):
        # Slightly tighter crop for the alternate portrait slot.
        zoom=1.08 if '.v2.' in f.name else 1
        frame=rect(0,0,180,180,'#0e1734',14)+rect(3,3,174,174,'#16233d',12,'#daa950',2)
        frame+='<clipPath id="mask"><rect x="7" y="7" width="166" height="166" rx="9"/></clipPath>'
        frame+='<g clip-path="url(#mask)">'+placed(img,90-83*zoom,90-83*zoom,166*zoom,166*zoom)+'</g>'
        svg(f.relative_to(SLOTS).as_posix(),180,180,frame,2)
convert('popups/portrait_moloch.png',R/'art/moloch-envoy.webp','-resize','1040x1002!')
# A dedicated subterranean region replaces the repeated yard clearing.
# Use the very same painting for the full-size pan and its miniature.
convert('ui/inferno_maproom1.jpg',*landscape('inferno',args.frontier,4800,3600))
convert('source_client/shapes/2773.png',A/'ui/inferno_maproom1.jpg','-resize','536x404!')
svg('source_client/shapes/2775.png',138,106,rect(2,2,134,102,'none',3,'#171124',4)+rect(2,2,134,102,'none',3,'#ffce67',1.4),2)
svg('source_client/shapes/2717.png',52,52,rect(2,2,48,48,'none',4,'#150e24',4)+rect(2,2,48,48,'none',4,'#ffc45c',1.6),3)
for x,c in [(2719,'#171837'),(2765,'#5b1a2b')]:
    svg(f'source_client/shapes/{x}.png',100,20,rect(1,1,98,18,c,3,'#150d1b',1.6)+path('M5 2 H95','none','#ffc85b',.7),3)
carat=path('M14.5 34 Q2 19 2 13 A12.5 12.5 0 0 1 27 13 Q27 19 14.5 34Z','#66f5cb','#0a1834',2)
carat+=path('M7 14 L14.5 7 L22 14 H20 V20 H16 V16 H13 V20 H9 V14Z','#0c2c46')
svg('source_client/shapes/2725.png',29,36,carat,3)
def cavern_badge(filename,source,bg):
    backdrop=rect(0,0,50,50,bg,4)+ell(25,30,23,20,'#ef8247',.15)+ell(25,36,21,10,'#100f28',.38)
    svg('derived/inferno/map/'+filename+'.png',50,50,backdrop+placed(source,1,2,48,47),4)
cavern_badge('portrait_placeholder','inferno-townhall','#172b38')
cavern_badge('defeated',SLOTS/'rehatched/ruins/inferno_fortress.png','#341a26')
for n,monster in enumerate(['spurtz','malphus','valgos','grokus','zagnoid']):
    cavern_badge('rival_'+str(n),monster,'#301d38')
svg('source_client/images/2778_pin_shadow_pin_shadow.png',28,25,ell(15,18,10,4,'#0c0721',.49),2)
pins=''
for row,color in enumerate(['green','yellow','orange','red']):
    for n in range(5):
        pin=path('M10.5 24 Q2 14 2 10 A8.5 8.5 0 1 1 19 10 Q19 14 10.5 24Z',colors[color],'#17152b',1.6)
        pin+=path('M4 8 Q7 1.5 14 4','none','#ffffd8',1.3,.72)
        pin+=path('M6 15 L10.5 21 L15 15 Q10.5 18 6 15Z','#160e37','none',0,.32)
        pin+=ell(10.5,10,4.8,4.8,'#282339',1,'#fff7c4',.65)+ell(9+.8*n,8,1.5,1.5,'#fcf8ce')
        pins+=group(n*21,row*25,pin)
pin_sheet='source_client/images/2777_pushpins_pushpins.png'
# Fourfold pins keep the bright centre visible on a stretched frontier.
svg(pin_sheet,105,100,pins,2)
pw,ph=84,100
for row,color in enumerate(['green','yellow','orange','red']):
    for n in range(5):
        convert(f'derived/inferno/map/pin_{color}_{n}.png',A/pin_sheet,'-crop',f'{pw}x{ph}+{pw*n}+{ph*row}','+repage','-define','png:color-type=6')

# Legacy optional tutorial cards have no hardcoded text. Match their original
# progression: observation, gathering, core, settlement, tribe pins, repair, plan.
green=R/'art/terrain.png'
def at(name,x,y,size):
    return shadow(x,y,size*.45)+placed(name,x-size/2,y-size*.92,size,size)
def lawn():
    return placed(green,0,0,315,180,True)
def base(level):
    result=lawn()
    for a in range(8+4*level):
        t=math.tau*a/(8+4*level)
        result+=at('wall',157+105*math.cos(t),98+48*math.sin(t),19)
    for x,y,building in [(117,93,'twig'),(215,96,'pebble'),(157,113,'mr2core'),(104,125,'sniper'),(216,133,'cannon')][:2+level]:
        result+=at(building,x,y,66 if building=='mr2core' else 45)
    return result
for level in (2,3,4):
    for marker,sz in [('',1),('large-',2)]:
        svg(f'ui/prefab-{marker}{level}.v5.jpg',315,180,base(level),sz)
cards=[lawn()+at('maproom',157,127,98),lawn()+at('twig',97,128,84)+at('pebble',216,128,84),
       lawn()+at('mr2core',157,138,115),base(4)]
pins=placed(args.planet,0,0,315,180,True)+at('townhall',157,111,61)
for i,xy in enumerate([(40,73),(102,30),(227,41),(205,112),(60,107)]):
    pins+=group(*xy,rect(0,0,37,37,'#1c2543',3,'#fbdd42',1.5)+placed(portraits[tribes[i]],2,2,33,33))
cards+=[pins,lawn()+at('twig',90,104,64)+at('pebble',209,97,64)+at('rubble-timber',151,142,56),base(3)]
for i,body in enumerate(cards,1):svg(f'ui/mr2_tutorial_{i}.png',315,180,body,2)
missing=[f.relative_to(SLOTS).as_posix() for f in (SLOTS/'worldmap').rglob('*') if f.is_file() and f.relative_to(SLOTS).as_posix() not in written]
assert not missing,missing
for f in sorted(written):
    with Image.open(A/f) as im:
        im.load()
        assert im.getbbox() is not None,f
        assert 0 < im.width <=8192 and 0 < im.height <=8192,f
args.inventory.write_text(''.join(f+'\n' for f in sorted(written)),encoding='utf-8')
print(f'{len(written)} map, tribe, and frontier images packed and decoded')
