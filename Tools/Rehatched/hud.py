"""Compile the Rehatched native Slate skin from authored vector geometry.

Usage: python Tools/Rehatched/hud.py PATH_TO_BYMR_Assets [--report hud.lst]
Requires Inkscape 1.2+ and ImageMagick 7. No runtime dependencies. The
existing brush paths, logical dimensions and hit rectangles are preserved.
Run on the original or remastered source tree before refreshing the manifest.
Use --svg-dir to retain editable SVGs. Rehatched PNGs are linked to the provided
originals for authoring. The output PNGs have no external links.
"""
from __future__ import annotations
from pathlib import Path
import argparse, subprocess, struct, tempfile, shutil, json
from xml.sax.saxutils import escape

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('masters',type=Path)
parser.add_argument('--assets',type=Path,default=Path(__file__).resolve().parents[2]/'Plugins/BackyardMMO/SourceAssets')
parser.add_argument('--svg-dir',type=Path)
parser.add_argument('--report',type=Path)
opt=parser.parse_args()
assets=opt.assets.resolve()
masters=opt.masters.resolve()
tmp=tempfile.TemporaryDirectory()
work=Path(tmp.name)
art=(opt.svg_dir or work/'vectors').resolve()
art.mkdir(parents=True,exist_ok=True)
jobs={}
def dims(p):
    with open(p,'rb') as f: head=f.read(24)
    assert head[:8]==b'\x89PNG\r\n\x1a\n',p
    return struct.unpack('>II',head[16:])
def shape(i): return f'source_client/shapes/{i}.png'
def rel(key): return shape(key) if isinstance(key,int) else key
# The reference stores the original design canvas, independent of how many
# times the pack is rebuilt. Never use a previously exported PNG as a master.
logical=json.loads(Path(__file__).with_name('logical-size.json').read_text(encoding='utf-8'))
def size(key): return logical[rel(key)]
def raster_size(key):
    w,h=size(key)
    scale=4 if max(w,h)<300 else 3 if max(w,h)<500 else 2
    return w*scale,h*scale
def R(x,y,w,h,r,f,s='none',sw=1,alpha=1):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{f}" stroke="{s}" stroke-width="{sw}" opacity="{alpha}"/>'
def P(d,f='none',s='none',sw=1,alpha=1):
    return f'<path d="{d}" fill="{f}" stroke="{s}" stroke-width="{sw}" stroke-linejoin="round" stroke-linecap="round" opacity="{alpha}"/>'
def C(x,y,r,f,s='none',sw=1,alpha=1):
    return f'<circle cx="{x}" cy="{y}" r="{r}" fill="{f}" stroke="{s}" stroke-width="{sw}" opacity="{alpha}"/>'
def G(body,x=0,y=0,sx=1,sy=None,a=0):
    return f'<g transform="translate({x},{y}) rotate({a}) scale({sx},{sy if sy is not None else sx})">{body}</g>'
def ref(path,x,y,w,h):
    # Fit a supplied master inside the icon slot. The atlas itself is never edited.
    return f'<image x="{x}" y="{y}" width="{w}" height="{h}" preserveAspectRatio="xMidYMid meet" xlink:href="{escape(path.resolve().as_uri())}"/>'
def gradient(name,stops,horizontal=False):
    a='x2="1" y2="0"' if horizontal else 'x2="0" y2="1"'
    return f'<linearGradient id="{name}" {a}>'+''.join(f'<stop offset="{t}%" stop-color="{v}"/>' for t,v in stops)+'</linearGradient>'
D='#0b2026'
brass='url(#brass)'
teal='url(#teal)'
sheet='url(#paper)'
glass='url(#glass)'
gradients=''.join((
    gradient('brass',[(0,'#fff4aa'),(21,'#ffd068'),(48,'#d58638'),(72,'#ffda74'),(100,'#934b25')]),
    gradient('teal',[(0,'#438b84'),(12,'#235e61'),(49,'#123c41'),(67,'#143336'),(100,'#071b24')]),
    gradient('glass',[(0,'#0c202b'),(66,'#183c40'),(100,'#285453')]),
    gradient('paper',[(0,'#fff7d9'),(40,'#f6ecc9'),(83,'#efe0b2'),(100,'#e4ca90')]),
    gradient('jade',[(0,'#afffe4'),(36,'#54d5ad'),(70,'#149b8b'),(100,'#075658')]),
    gradient('lapis',[(0,'#88f6f1'),(29,'#44cee9'),(74,'#236fb8'),(100,'#334d8b')]),
    gradient('berry',[(0,'#ffd5fc'),(20,'#f987ed'),(54,'#af3cc5'),(92,'#73218f'),(100,'#401358')]),
    gradient('fire',[(0,'#ffeca0'),(30,'#ff9737'),(67,'#f44224'),(100,'#a72027')]),
    gradient('bone',[(0,'#ffffe7'),(40,'#ffedbd'),(100,'#d08c4b')]),
    gradient('shale',[(0,'#e0f0ee'),(65,'#7794a2'),(100,'#52657d')]),
    gradient('coal',[(0,'#7980a1'),(70,'#33354b'),(100,'#131a30')]),
    gradient('grain',[(0,'#492d25'),(30,'#986841'),(58,'#6e4229'),(94,'#432622'),(100,'#291b1d')]),
    gradient('steel',[(0,'#cfeddb'),(12,'#87acab'),(50,'#4b7574'),(80,'#243e46'),(100,'#11252b')],True),
))
def write(key,body,wh=None):
    relative=rel(key)
    if relative in jobs: raise ValueError(relative)
    w,h=raster_size(key)
    vx,vy=wh or size(key)
    doc=f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{w}" height="{h}" viewBox="0 0 {vx} {vy}"><defs>{gradients}</defs>{body}</svg>'
    f=art/(relative.replace('/','_')+'.svg')
    f.write_text(doc,encoding='utf-8')
    jobs[relative]=f
def screw(x,y,r=2):
    return G(C(0,.6,2.35,D)+C(0,0,1.92,brass,'#4c3019',.55)+P('M-.8 .8 L.8 -.8','none','#663e1d',.66)+C(-.65,-1,.37,'#ffffda'),x,y,r/2)
def gem(x,y,r=7):
    return G(P('M0 -9 L8 0 0 9 -8 0 Z',brass,D,1.6)+P('M0 -6 L5 0 0 6 -5 0 Z','url(#jade)',D,1)+P('M-4 0 L0 -5 0 1 Z','#befff1')+P('M4 0 L0 5 0 1 Z','#097472'),x,y,r/8)
def star(x,y,r):
    return G(P('M0 -5 L1 -1 4 0 1 1 0 5 -1 1 -4 0 -1 -1 Z','#fffee1'),x,y,r/5)
def frame(w,h,c=teal,rv=8,rivets=True):
    v=R(.7,1.4,w-1.4,h-2.2,rv,D,D,1.4)+R(1.7,1,w-3.4,h-4.1,rv-1,brass,'#3a2119',.8)+R(3.2,2.4,w-6.4,h-7,rv-2,c,D,1.25)
    if rivets:
        for x in [7,w-7]:
            for y in [7,h-8]: v+=screw(x,y,1.8)
    return v
def button(w,h,palette,main=False):
    top,middle,bottom,border,base=palette
    g=gradient('enamel',[(0,top),(15,middle),(64,middle),(100,bottom)])
    return f'<defs>{g}</defs>'+R(.7,1,w-1.4,h-2,7,base,'#061421',1.4)+R(1.3,.8,w-2.6,h-4.5,6,border,'#0f2029',1)+R(2.7,2.4,w-5.4,h-8,5,'url(#enamel)',base,1)+P(f'M6 4 H{w-6}','none','#ffffff',.9,.48)+P(f'M5 {h-6.5} H{w-5}','none',bottom,1.3)+(''.join(screw(x,h/2-1,1.6) for x in (6,w-6)) if main else '')
palette=[
    ('#7796d5','#43588e','#31436d','#697dba','#13213e'),
    ('#839399','#657678','#526369','#809294','#253541'),
    ('#63e6cc','#178b84','#045966','#ffce6d','#112a2f'),
    ('#c6fff1','#80ebdd','#3cbaa9','#88f9e9','#246867'),
    ('#ffdcdf','#ff92b3','#ed6987','#ffb7bc','#833b60'),
    ('#fff5a7','#ffdf43','#f1ac22','#fff787','#815023'),
    ('#fca287','#d9484b','#ad2943','#f7c974','#652231'),
    ('#efad4c','#aa4724','#7b2426','#ffd866','#581d28')]
for i,name in enumerate(['stone1','stone2','stone3','stone4','lava1','lava2','lava3','lava4']):
    k=f'ui/{name}.png';write(k,button(*size(k),palette[i],i==2))
for k in ['ui/wood1.png','ui/stonemenu2.png',1926,1928,3032]:
    w,h=size(k);write(k,frame(w,h,teal if k!=1928 else 'url(#grain)',7))
for k in ['alliances/redx.png','ui/btn_zoom_in.png','ui/btn_zoom_out.png']:
    x=k=='alliances/redx.png'
    symbol='M8 7 L19 18 M19 7 L8 18' if x else 'M7 13 H20'+(' M13.5 6.5 V19.5' if '_in' in k else '')
    write(k,button(27,27,palette[6 if x else 2])+P(symbol,'none',D,5)+P(symbol,'none','#fffce1',3.35))
# Carved, bevelled brass-capped rails. The original frame consists of overlapping,
# asymmetrical slots. All corner detailing stays outside the 31px content inset.
def rail(w,h):
    return R(0,.7,w,h-1.5,0,teal,D,1.3)+R(0,2.25,w,1,0,'#72a598')+R(0,h-5,w,2.3,0,brass)+R(0,h-2.5,w,1.7,0,'#40271e')
def corner(w,h):
    body=P(f'M2 {h} V21 L19 3 H{w} V23 H29 L22 30 V{h} Z',teal,D,2)+P(f'M6 {h} V22 L21 7 H{w}','none','#83a69a',1.2)
    body+=P(f'M19 {h} V29 L27 19 H{w}','none','#392417',4)+P(f'M19 {h} V29 L27 19 H{w}','none','#edb552',2.1)
    body+=P('M1 12 L12 1 H38 L38 19 31 19 20 30 20 39 1 39 Z',brass,'#271e18',1.9)+P('M4 14 L14 4 H34 V15 H29 L15 29 V35 H4 Z',teal,'#50351d',1)
    body+=P('M5 11 L11 5 H27','none','#fffbb5',1.6)+gem(14,14,9)+screw(9,31,2.36)+screw(31,9,2.36)
    if h>100: body+=P('M1 46 H22 V52 L15 58 H1 Z',brass,D,1.5)+screw(11,51,2.7)
    if w>80: body+=P('M47 2 V21 H55 L60 15 V2 Z',brass,D,1.4)+screw(53,10,2.5)
    return body
def crest(w,h):
    body=P('M-115 4 H-51 L-40 1 -21 1 -13 5 H13 L21 1 H40 L51 4 H115 L108 14 H58 L49 20 H25 L13 26 H-13 L-25 20 H-49 L-58 14 H-108 Z',brass,D,1.55)
    body+=P('M-92 6 H-46 L-39 4 H-24 L-14 8 H14 L24 4 H39 L46 6 H92 L89 11 H55 L47 17 H22 L10 22 H-10 L-22 17 H-47 L-55 11 H-89 Z',teal,D,.8)
    body+=P('M-59 9 H-23 L-14 14 M59 9 H23 L14 14','none','#f4c46d',1.4)
    body+=gem(0,13,11)+screw(-40,11,2.2)+screw(40,11,2.2)
    return G(body,w*.5,0)
for p in sorted((assets/'source_client/images').glob('*_frame1_*')):
    k=p.relative_to(assets).as_posix();w,h=size(k);n=int(p.name.split('_')[0])
    if n in [2671,2673,2676,2683]:
        sx=-1 if n in [2673,2676] else 1; sy=-1 if n in [2671,2676] else 1
        content=G(corner(w,h),w if sx<0 else 0,h if sy<0 else 0,sx,sy)
    elif n in (2672,2680,2682): content=G(crest(w,h),0,h if n==2672 else 0,1,-1 if n==2672 else 1)
    elif n==2674: content=frame(w,h,teal,6,False)+P('M7 12 V7 H12 M16 7 H20 V12 M7 16 V20 H12 M16 20 H20 V16','none','#fff6c6',2)
    elif n in (2675,2677): content=G(rail(h,w),0,h,1,1,-90) if n==2675 else G(rail(h,w),w,0,1,1,90)
    else: content=G(rail(w,h),0,h if n==2678 else 0,1,-1 if n==2678 else 1)
    write(k,content)
# Warm reading surfaces with quiet edges. Avoid raster noise beneath small text.
for k in [1,1710,1912,1911,97,2521,2567,2568,2569,2570,2578,2583,2574]:
    w,h=size(k)
    base={97:'#f6dcc0',2569:'#ffdd8d',2567:'#ebdfb7',2570:'#efd2af',2574:'#d6f4c8',2578:'#f7efcf',2583:'#dcf1d7'}.get(k,sheet)
    v=R(.65,.65,w-1.3,h-1.3,min(8,h/6),base,'#a68b58',1.25)+R(2,2,w-4,h-4,min(7,h/7),'none','#fff7d9',.9,.88)
    if k==1:
        v+=R(5,5,w-10,h-10,6,'none','#b49656',1,.34)
        for xx in [10,w-10]:
            for yy in [10,h-10]: v+=C(xx,yy,1.7,'#ba9145')
    write(k,v)
for k in [1919,1921]: write(k,frame(*size(k),sheet,12))
for k in [1945,1946]:
    w,h=size(k);write(k,G(rail(w,9),0,h,1,-1)+G(crest(w,h),0,h,.44,-.44))
for k in [367,1718,2524,2525,241,1721,1916,2576,1620,2010]:
    w,h=size(k);write(k,R(.9,.9,w-1.8,h-1.8,5,'none',D,1.8)+R(2.4,2.4,w-4.8,h-4.8,4,'none','#e8af51',1.15))
for k in [1914,2575]:
    w,h=size(k);write(k,R(0,0,w,h,4,'#fffde4' if k==1914 else '#453b3a',alpha=.13 if k==1914 else .34))
for k in [1930,1931,1932,1935,1936,1937,1938,1939,1940]:
    w,h=size(k);up=k in (1930,1931,1932,1936,1940)
    v=R(.6,.6,w-1.2,h-1.2,4,'#24454c' if k not in (1932,1939,1940) else '#5d2e32','#edc975',1.2)
    v+=G(P('M-5 2 L0 -2 5 2','none','#9aa6aa' if k in [1931,1937] else '#ffefa4',2.3),w/2,h/2,1,1 if up else -1)
    write(k,v)
write(134,P('M2 8 L7 14 19 2','none','#093231',4.5)+P('M2 8 L7 14 19 2','none','#43bd66',2.55))
# Resource emblems share a 40-unit design grid in the top-left HUD, mission
# rewards, siege costs and store. No opaque backing behind the freestanding art.
def token(kind):
    x=''
    if kind=='twigs':
        for i,(dx,dy,a) in enumerate([(5,5,-22),(11,2,12),(6,0,41)]):
            x+=G(P('M-2 14 L-1 3 -5 -4 -3 -5 0 -2 2 -14 6 -13 4 -5 11 -9 12 -6 4 0 2 14 Z','#a9592a','#472621',1.8)+P('M0 11 L2 -1 4 -12 M2 0 L9 -6','none','#f9b553',1.7)+C(4,-13,1.7,'#ffdf94','#613319',.7),dx+9,dy+16,1,1,a)
        x+=P('M9 22 L22 28 25 23 12 17 Z','#e5bf68','#502b1e',1.5)+P('M11 19 L23 25 M10 22 L21 27','none','#fff09f',1.2)
        x+=P('M18 9 Q20 -1 33 4 Q29 12 18 9 Z','#a7d941','#2e5c2d',1.3)
    if kind in ('pebbles','coal'):
        for i,(dx,dy,s) in enumerate([(18,13,1.02),(11,25,.94),(27,26,.9)]):
            dark=kind=='coal'
            x+=G(P('M-11 -1 L-4 -9 5 -8 11 -1 9 7 -4 9 -11 5 Z','url(#coal)' if dark else 'url(#shale)',D,1.8)+P('M-10 -1 L0 -4 5 -7 -3 -8 Z','#a4adce' if dark else '#f4fff1')+P('M0 -4 L4 7 10 5 10 -1 6 -7 Z','#202336' if dark else '#516380')+P('M-9 0 L-1 -3 3 6','none','#57566d' if dark else '#bcd1d3',1.4),dx,dy,s)
    if kind=='putty':
        x=P('M3 29 Q2 24 9 21 Q6 16 14 13 Q19 10 18 4 Q33 9 30 18 Q35 19 34 24 Q41 32 29 35 Q12 39 3 29 Z',brass,'#603510',2)+P('M9 21 Q17 25 30 18 M8 29 Q24 32 34 24','none','#a95a1f',2.2)+P('M13 17 Q19 16 22 11 M10 26 Q15 27 18 26','none','#fff4be',2.4)
    if kind in ('goo','magma'):
        x=P('M20 2 C24 10 35 16 35 24 C35 41 5 42 5 24 Q5 17 20 2 Z','url(#berry)' if kind=='goo' else 'url(#fire)','#451e42',2.15)
        x+=P('M10 25 Q9 20 17 13 M12 29 L14 31','none','#fff5de',2.5)
        x+=P('M19 34 Q30 30 31 20 Q33 32 19 34 Z','#ffb1ff' if kind=='goo' else '#fff073')
        if kind=='magma': x+=P('M18 29 Q16 25 23 16 L23 22 27 21 Q27 30 18 29 Z','#fff480')
    if kind=='bones':
        x=G(P('M-13 -3 C-20 -4 -18 -12 -12 -10 Q-8 -10 -8 -5 L9 -5 C10 -12 20 -10 17 -3 Q23 4 16 7 Q10 9 9 3 H-9 C-10 11 -21 6 -16 0 Z','url(#bone)','#583e29',1.7)+P('M-11 -7 Q-13 -9 -15 -7 M-6 -2 H7','none','#fffde4',1.85),20,21,1,1,-48)
    if kind=='sulfur':
        for dx,dy,a in [(16,28,-34),(20,31,4),(23,32,34)]:
            x+=G(P('M-6 -3 L-6 -18 0 -26 6 -18 5 -1 0 3 Z','#ffa719','#773a17',1.6)+P('M-5 -17 L-1 -23 0 0 -5 -3 Z','#fff579')+P('M1 -21 L5 -17 2 -10 Z','#fff9c7'),dx,dy,.9,.9,a)
    if kind=='shiny':
        x=P('M2 16 L9 7 29 5 38 14 22 36 Z','#5ddfff','#203049',2)+P('M3 16 L15 17 22 35 Z','#227ccc')+P('M15 17 L27 15 22 35 Z','#8dfff9')+P('M27 15 L37 14 22 35 Z','#185dae')+P('M10 8 L15 17 21 6 Z M28 6 L27 15 37 14 Z','#eafff6')+P('M4 16 L37 14 M10 8 L15 17 22 34 27 15 20 6','none','#e3ffff',1.3)+star(29,8,7)
    assert x,kind
    return x
names=['twigs','pebbles','putty','goo','bones','coal','sulfur','magma','shiny']
for k,kind in zip([2026,2029,2030,2031,2035,2036,2037,2038,2032,517,682,685,688,691],names+['shiny']+names[4:8]):
    w,h=size(k);n=min(w,h);write(k,G(token(kind),(w-n)*.5,(h-n)*.5,n/40))
for k,kind in enumerate(names[:8]):
    inf=k>=4
    path=('derived/inferno/ui/' if inf else 'derived/ui/original/')+'resource_'+kind+'.png'
    w,h=size(path);jy=12 if inf else 4
    bar=G(frame(w-10,35,'url(#grain)' if inf else glass,9,False),9,jy)+screw(w-8,jy+17,1.7)
    bar+=C(20,jy+17,19,brass,D,1.45)+C(20,jy+17,16.6,glass,D,1.5)+G(token(kind),2,jy-1,.9)
    write(path,bar)
for k in [575,582,2008,364,2068,2143]:
    w,h=size(k);write(k,frame(w,h,glass,9,False))
for k,c in [(553,'url(#jade)'),(236,'#f5edc7'),(1253,'url(#jade)'),(1346,glass),(1577,'url(#jade)'),(1433,brass)]:
    w,h=size(k);write(k,R(0,1,w,h-2,5,c)+R(3,3,w-6,2,1,'#fff8c7',alpha=.57))
# Counter-rotate the metal level crest to match the Slate transform.
shield=P('M0 -19 L5 -13 14 -15 14 -8 20 -3 16 8 9 15 0 20 -9 15 -16 8 -20 -3 -14 -8 -14 -15 -5 -13 Z',brass,D,1.9)+P('M0 -14 L6 -9 11 -10 11 -4 15 -1 12 6 0 15 -12 6 -15 -1 -11 -4 -11 -10 -5 -9 Z','url(#lapis)',D,1.4)+P('M-11 -2 Q-6 -9 7 -6','none','#eafffb',1.5,.7)
write(584,G(shield,21.5,21.5,.95,.95,23.32))
for k in [2069,2073,2074]:
    if k==2074: z=R(4,6,36,31,7,brass,D,1.3)+R(6,8,32,26,5,'#fbdf8f','#8b5931',1)
    else:
        z=R(4,5,36,31,7,'#2c6970' if k==2069 else '#804330')
        z+=ref(masters/'art/worker.png',-1,-2,47,47) if k==2069 else ref(masters/'art/worker-work.png',-42,-1,88,88)
    write(k,z)
for k in [130,132]:
    z=C(21,20,6.2,'#0d392f' if k==130 else '#c66c18',D,1.1)
    z+=P('M18 20 L20 22 24 18','none','#adff95',1.9) if k==130 else P('M22 14 L17 21 H21 L20 25 25 18 H22 Z','#ffffbc')
    write(k,z)
# The planner uses current composite sprites for individual lots and these
# fallback glyphs for slots shared by the original planner timeline.
catalog=json.loads((assets.parent/'Content/Data/planner-art.json').read_text(encoding='utf-8'))
building_names='unused twig pebble putty goo flinger storage mushrooms locker juicer planner maproom generalstore hatchery townhall housing hatcherycontrol wall stonewall baiter cannon sniper bunker laser trap tesla academy horsey'.split()
for glyph in catalog['ui']['glyphs']:
    k=glyph.get('texture')
    if not k or k in jobs: continue
    num=glyph['type']
    name=building_names[num] if num<len(building_names) else 'heavytrap'
    path=masters/'art'/(name+'.png')
    if num==17 and glyph['level']>1:
        branch=masters/'building-tiers'/('surface-wall-%s.webp'%glyph['level'])
        path=art/(branch.stem+'.png')
        subprocess.run(['magick',str(branch),str(path)],check=True)
    w,h=size(k)
    icon=ref(path,1,1,w-2,h-2) if num!=7 else ref(path,0,0,w*5,h)
    write(k,R(.6,.6,w-1.2,h-1.2,4,'#326763','#a1db9f',1.2)+icon)
write(2596,P('M8 8 L43 43 M43 8 L8 43','none','#470e21',9)+P('M8 8 L43 43 M43 8 L8 43','none','#ff705b',5.5))
write(2598,R(1.7,1.7,47.6,47.6,4,'none','#ffed76',3.4)+R(4,4,43,43,4,'#ffe557',alpha=.18))
write(2627,P('M5 13 V9 Q5 -4 18 5 V13','none',D,5)+P('M5 13 V9 Q5 -4 18 5 V13','none','#fff0a2',2.3)+R(2,9,19,13,3,brass,D,1.8)+C(11.5,14,2,D)+R(10.5,14,2,5,.5,D))
write(2851,C(50.5,50.5,49.3,'#53deef',alpha=.12)+C(50.5,50.5,49.3,'none','#166e80',1.8)+C(50.5,50.5,48.1,'none','#a8fff9',.8))
# The native planner aligns grid lines to the current yard bounds after
# each expansion. Only the underlay is baked into this stretchable texture.
write(1998,R(0,0,1002,802,0,glass))
write(1999,R(1.7,1.7,997.6,797.6,6,'none','#ffde66',3.4))
write(2006,C(10.5,10.5,6.4,'none','#ffe988',1.5)+P('M1 10 H20 M10 1 V20','none','#faf2ab',1.6))
# Placement overlays stay white so the live board can tint valid/invalid cells.
for k in ['placement_outline','placement_diamond','placement_diamond_outline','placement_diamond_fill']:
    key='derived/ui/'+k+'.png';w,h=size(key)
    if k=='placement_outline': u=R(1.5,1.5,w-3,h-3,3,'none','#ffffff',2.5)
    else:
        filled=k.endswith('fill')
        u=P('M2 64 L128 2 254 64 128 126 Z','#fff' if filled else 'none','none' if filled else '#fff',6.5 if k.endswith('outline') else 3.2,55/255 if filled else 1)
        if not filled:
            u+=P('M8 64 L27 55 M8 64 L27 73 M248 64 L229 55 M248 64 L229 73','none','#fff',5)
    write(key,u)
# Chaos and catapult menus retain their original 2D coordinates.
for k in [225,1736,1739,1740,2103]:
    w,h=size(k)
    body=R(.7,.7,w-1.4,h-1.4,min(7,h/6),sheet if k!=1740 else '#ffda7c','#77562e',1.4)
    body+=R(2,2,w-4,h-4,min(6,h/6),'none','#fffee2',.8,.91)
    write(k,body)
for k in [1590,1596,1733,680,486]:
    w,h=size(k)
    write(k,frame(w,h,'none' if k==1596 else 'url(#grain)' if k in (486,680) else glass,8,k in (1590,1733)))
write(1738,''.join(R(1,y,303,94,6,'#f9eac4' if i!=1 else '#e9ce99','#ad8b55',1,.86) for i,y in enumerate((1,98,194))))
for k in [2411,2412]:
    write(k,P('M5.5 .4 L7.2 3.1 10.5 3.9 8.1 6.4 8.6 9.5 5.5 8 2.4 9.5 2.9 6.4 .5 3.9 3.8 3.1 Z',brass if k==2411 else '#a3b4b4','#592d14' if k==2411 else '#4b5e6e',.95))
# This 21px registration spacer in the catapult timeline must stay fully clear.
write(59,'')
# The vector page uses physical pixels and its viewBox uses design units.
# This renders paths, gradients and linked masters directly at output density.
to_install={}
for group in range(0,len(jobs),28):
    batch=list(jobs.items())[group:group+28]
    source_files=[str(f) for _,f in batch]
    subprocess.run(['inkscape','--export-type=png','--export-area-page','--export-overwrite',*source_files],check=True,stdout=subprocess.DEVNULL)
    for relative,f in batch:
        result=f.with_suffix('.png')
        if dims(result)!=raster_size(relative): raise ValueError(f'Raster size changed for {relative}')
        to_install[relative]=result
for relative,result in to_install.items():
    shutil.copyfile(result,assets/relative)
if opt.report: opt.report.write_text(''.join(x+'\n' for x in sorted(jobs)),encoding='utf-8')
print(f'Compiled and verified {len(jobs)} Rehatched HUD textures.')
