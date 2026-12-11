#!/usr/bin/env python3
"""Render two illustrative yard layouts from the shipped visual bindings.

Requires Inkscape. Run "python Tools/Rehatched/preview_yards.py --out ./previews".
These are offline art previews. No accounts, gameplay or Unreal rendering are
involved. The layouts use the native 50 x 40 grid, cell projection, anchor,
size, depth ordering, contact shadow and camera margin calculations.
"""
import argparse
import json
import math
from pathlib import Path
import subprocess
import tempfile

PLUGIN=Path(__file__).resolve().parents[2]/'Plugins'/'BackyardMMO'
ASSETS=PLUGIN/'SourceAssets'
DATA=PLUGIN/'Content'/'Data'
def read(key):
    return json.loads((DATA/(key+'.json')).read_text(encoding='utf8'))
CAT=read('catalog')
PLATES=read('rehatched-buildings')
UNITS=read('rehatched-unit-art')
# Desired landmark centres in projected 20-source-pixel units relative to home.
# The layout pass snaps building origins to adjacent free native grid cells.
SURFACE=[
 (14,4,0,-18),(11,3,-185,-114),(13,3,179,-131),
 (15,5,-368,18),(114,1,194,153),(116,3,-159,85),
 (8,4,-7,-240),(26,5,338,-24),(16,1,-351,-156),
 (22,4,-225,190),(6,5,-536,-37),(6,5,-432,-86),
 (3,5,340,-161),(4,5,241,-245),(1,5,-204,-264),(2,5,-305,-227),
 (20,6,-553,99),(21,5,-433,133),(20,6,491,-36),(21,6,519,87),
 (25,5,50,211),(119,1,365,145),(23,4,-103,242),(12,1,160,275),
 (115,4,-13,326),(20,5,308,254),(20,5,-284,277),
 (1,4,-655,-27),(2,4,-582,-163),(9,2,594,25),
 (4,4,439,-142),(3,4,325,-228),(6,6,-480,-204),
 (90,1,-488,226),(87,1,-675,100),(86,1,486,217),(135,1,78,-292)]
CAVERN=[
 (14,5,0,2),(5,3,4,-199),(13,3,188,-75),(8,4,-182,-80),
 (128,4,342,75),(26,4,-337,70),
 (129,4,-164,128),(132,5,160,139),(130,4,6,221),
 (1,6,-373,-114),(1,6,-282,-176),(2,6,329,-151),(2,6,232,-212),
 (3,5,-294,188),(4,6,241,219),(6,5,411,-74),(6,5,495,0),
 (21,5,-512,23),(21,5,440,170),(130,4,121,-253),(132,4,-132,-257),
 (20,4,-444,156),(20,4,360,262),(129,3,-107,278),
 (3,4,-387,229),(4,5,119,317),(6,6,-544,-78)]
# Each unit uses a real sheet, facing column and idle pose.
CREW=[('G2_4',156,141,3),('worker',-99,17,1),('worker',-306,102,0),('worker',40,-94,3),
 ('C12',-78,126,1),('C12',-37,148,0),('C1',-241,10,0),('C1',-266,28,1),
 ('C2',-318,158,1),('C4',-237,-74,2),('C7',-259,-56,2),
 ('C6',245,56,3),('C11',480,118,3),('C8',86,71,4),('C3',60,87,3),
 ('C1',-348,209,2),('C1',-368,193,2),('C2',255,252,4)]
FIENDS=[('inferno_worker',-97,50,2),('IC1',-232,37,2),('IC1',-211,58,3),
 ('IC1',228,69,3),('IC1',255,90,2),('IC4',-62,159,0),('IC2',81,117,3),
 ('IC3',-365,128,3),('IC8',-192,217,1),('IC7',328,181,3),
 ('IC6',53,253,3),('IC5',-250,-65,2),('IC4',-485,59,0),('IC2',81,-133,4)]


def overlap(a,b,pad=0.):
    return (max(0.,min(a[2],b[2])-max(a[0],b[0])+pad)*
            max(0.,min(a[3],b[3])-max(a[1],b[1])+pad))


def grid(x,y):
    # GridToLocal(X,Y) at CellUnits=100, divided by PixelUnits=5, minus
    # GridToLocal(25,20). This also works for negative camera coordinates.
    return ((x-y-5)*20,(x+y-45)*10)


def scene(inferno, out, width):
    realm='infernoBuildings' if inferno else 'buildings'
    definitions={b['id']:b for b in CAT[realm]}
    tiles=PLATES[realm]
    placed=[]; boxes=[]; planes=[]; clips=[]
    span=1650 if not inferno else 1630
    height=span*9/16
    camera_y=-28
    left=-span/2; top=camera_y-height/2
    def draw(path,x,y,w,h,z,sub=None):
        texture=ASSETS/path
        if not texture.is_file(): raise FileNotFoundError(texture)
        attr=''
        if sub:
            frame,nx,ny=sub
            idx=len(clips)
            clips.append(f'<clipPath id="c{idx}"><rect x="{x}" y="{y}" width="{w}" height="{h}"/></clipPath>')
            attr=f' clip-path="url(#c{idx})"'
            x-=w*(frame%nx);y-=h*(frame//nx);w*=nx;h*=ny
        body=f'<image xlink:href="{texture.as_uri()}" preserveAspectRatio="none" x="{x}" y="{y}" width="{w}" height="{h}"{attr}/>'
        planes.append((round(z*1000),body))
    def sprite(art,x,y,z,frame=None,unit=False):
        w,h=(art['frameWidth'],art['frameHeight']) if unit else (art['pixelWidth'],art['pixelHeight'])
        clip=None if frame is None else (frame,art['columns'],art['rows'])
        draw(art['texture'],x-art['pivotX'],y-art['pivotY'],w,h,z,clip)
    folder='derived/inferno/terrain/' if inferno else 'derived/terrain/'
    margin=folder+('lava_blended_tile.png' if inferno else 'grass_blended_tile.png')
    for i in range(-1,2):
        for j in range(-1,2):
            draw(margin,1000*i-500,500*j-450,1000,500,-10)
    # MakeGround uses the same 1.20 apron on the 90-cell wide projection.
    background_width=1.20*90.*20.
    draw(folder+'rehatched_clearing.png',-background_width/2,-background_width/3,
         background_width,background_width*2/3,-9)
    for kind,level,tx,ty in CAVERN if inferno else SURFACE:
        item=tiles[str(kind)][level-1]; art=item['composite']; ground=item['groundY']
        size=math.ceil(definitions[kind]['size']/20)
        w,h=art['pixelWidth'],art['pixelHeight']
        options=[]
        for x in range(1,50-size):
            for y in range(1,40-size):
                px,py=grid(x,y)
                d=(px-tx)**2+(py+ground-ty)**2
                if d>170**2: continue
                lot=(x,y,x+size,y+size)
                if any(overlap(lot,prev)>0 for prev in placed):continue
                l,t=px-art['pivotX'],py-art['pivotY'];box=(l,t,l+w,t+h)
                if t<top+15 or t+h>top+height-15:continue
                penalty=sum(11*overlap(box,b,7) for b in boxes)
                options.append((d+penalty,x,y,px,py,lot,box))
        if not options:continue
        cost,x,y,px,py,lot,box=min(options)
        if cost>32000:continue
        placed.append(lot);boxes.append(box)
        depth=10+((x+y+size)*.5+(x-y)*.0005)*.02
        if kind not in (17,18,24,117):
            draw('rehatched/yard/signals/contact.png',px+w*.035-w*.57,py+ground+w*.035-w*.2425,w*1.14,w*.485,-.2)
        anim=item.get('animation')
        if not anim or not anim.get('wholeSprite'):
            sprite(art,px,py,depth-(.0015 if anim else 0))
        if anim:
            frame=min(anim['frames']-1,18) if anim.get('mode')=='resource_fill' else 0
            sprite(anim,px,py,depth,frame)
        for band in [item.get('layeredAnimation',{}),item.get('infernoTowerLayers',{}).get('normal',{})]:
            for i,layer in enumerate(band.get('layers',[])):sprite(layer,px,py,depth+.001*(i+1),0)
    for name,tx,ty,heading in FIENDS if inferno else CREW:
        u=UNITS[name];w=u['frameWidth'];h=u['frameHeight'];options=[]
        for p in range(-15,16):
            for q in range(-12,13):
                px,py=tx+p*5,ty+q*5
                x,y=25+px/40+py/20,20-px/40+py/20
                if min(x,y)<.5 or x>49.5 or y>39.5:continue
                box=(px-u['pivotX'],py-u['pivotY'],px-u['pivotX']+w,py-u['pivotY']+h)
                score=25*(p*p+q*q)+sum(16*overlap(box,b,2) for b in boxes)
                options.append((score,x,y,px,py,box))
        if not options:continue
        score,x,y,px,py,box=min(options)
        if score>9500 and not name.startswith('G'):continue
        depth=(10.011 if name.startswith('G') else 10.01)+((x+y)*.5+(x-y)*.0005)*.02
        sprite(u,px,py,depth,u['animations']['idle']['rows'][0]*u['columns']+heading,True)
        boxes.append(box)
    print(realm,len(placed),'non-overlapping lots and',len(boxes)-len(placed),'residents')
    assert all(overlap(a,b)==0 for i,a in enumerate(placed) for b in placed[:i])
    start=(f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
           f'width="{width}" height="{width*9/16}" viewBox="{left} {top} {span} {height}">')
    svg=start+'<defs>'+''.join(clips)+'</defs>'+''.join(v for _,v in sorted(planes,key=lambda p:p[0]))+'</svg>'
    with tempfile.TemporaryDirectory(prefix='bymr-preview-') as temp:
        path=Path(temp)/'yard.svg';path.write_text(svg,encoding='utf-8')
        subprocess.run(['inkscape',str(path),'--export-area-page','--export-filename='+str(out.resolve())],check=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out',type=Path,default=Path('.'))
    parser.add_argument('--width',type=int,default=2560)
    opts=parser.parse_args();opts.out.mkdir(parents=True,exist_ok=True)
    for realm in ['surface','inferno']:
        scene(realm=='inferno',opts.out/('yard-'+realm+'.png'),opts.width)
