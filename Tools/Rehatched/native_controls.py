"""Author the Rehatched Slate controls as scalable vector pieces.

Run with Python 3.10+ and Inkscape 1.2+ to rebuild. Source coordinates are
logical Slate pixels, all PNGs are rasterized at 4x. The nine-slice caps
follow the native brushes in SBYMRoot::PrepareStyles.
"""
from pathlib import Path
import argparse, subprocess, tempfile, shutil, struct

ROOT = Path(__file__).resolve().parents[2]/'Plugins/BackyardMMO/SourceAssets'
DEST = Path('rehatched/controls')
D = '#081d27'
def rect(x,y,w,h,r,f,s='none',sw=1,alpha=1):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{f}" stroke="{s}" stroke-width="{sw}" opacity="{alpha}"/>'
def path(d,f='none',s='none',sw=1,alpha=1):
    return f'<path d="{d}" fill="{f}" stroke="{s}" stroke-width="{sw}" stroke-linejoin="round" stroke-linecap="round" opacity="{alpha}"/>'
def gradient(name,colors):
    stops=''.join(f'<stop offset="{v}%" stop-color="{c}"/>' for v,c in colors)
    return f'<linearGradient id="{name}" x2="0" y2="1">{stops}</linearGradient>'
defs=''.join((
    gradient('gold',[(0,'#ffe793'),(28,'#f2ac4d'),(65,'#a85a29'),(82,'#e5913c'),(100,'#ffe381')]),
    gradient('glass',[(0,'#091625'),(42,'#102e38'),(100,'#19474b')]),
    gradient('navy',[(0,'#06091d'),(52,'#0e1430'),(100,'#182345')]),
    gradient('mint',[(0,'#ddffe8'),(29,'#81eac6'),(80,'#26ba9e'),(100,'#158477')]),
    gradient('active',[(0,'#86fadd'),(10,'#46cbb4'),(49,'#1c978e'),(87,'#077575'),(100,'#075567')]),
    gradient('pressed',[(0,'#0a484e'),(30,'#106565'),(88,'#178783'),(100,'#419e9b')]),
    gradient('edge',[(0,'#28646b'),(13,'#5fa497'),(25,'#246165'),(100,'#173342')]),
    gradient('jade',[(0,'#63e1b4'),(40,'#2bab99'),(100,'#10656c')]),
    gradient('dim',[(0,'#485e5f'),(100,'#6b8383')]),
))
gold='url(#gold)'
def field(k,orbital):
    # Both themes share glyph contrast and kbd focus feedback. No baked text.
    rim = (['#415381','#799ae7','#65f4da','#35466c'] if orbital else [gold,'#fff1ad','#70f6d5','#7f907d'])[k]
    well = 'url(#navy)' if orbital else 'url(#glass)'
    if k==3: well='#263d4a'
    s=rect(.5,.5,63,27,5,'#0f2631',D,1)
    s+=rect(1.5,1.5,61,25,4,well,rim,1.6 if k!=2 else 2.3)
    s+=path('M4 22V6Q4 4 6 4H58Q60 4 60 6V21','none','#060f1b',1.3,.68)
    s+=path('M5 24 H59','none',rim,.65,.56)
    if k==2: s+=path('M1.6 7V5 Q1.6 1.6 5 1.6H8 M56 26.4H59Q62.4 26.4 62.4 23V21','none','#e1ffcc',1.25)
    return s

def box(signal,k):
    outer=[gold,'#fff5a2','#ca8b4b'][k]
    fill='url(#glass)' if not signal else ['url(#jade)','url(#active)','url(#pressed)'][k]
    s=rect(.65,.65,14.7,14.7,3.4,outer,D,1.3)+rect(2.6,2.6,10.8,10.8,1.8,fill,D,.8)
    s+=path('M2.2 4 Q2.2 2 4.2 2 H11.8','none','#fff8bc',.72,.8)
    mark='M4.3 8.4 L7 11.1 12.3 5' if signal==1 else 'M4.8 8 H11.2'
    if signal:
        s+=path(mark,'none','#064442',3.5)+path(mark,'none','#ffffd6',2.25)
    return s

def scroll(k):
    fill=['url(#glass)','url(#jade)','url(#mint)','url(#gold)'][k]
    rim=[D,gold,'#fcf3ad','#fbffdd'][k]
    if not k: return rect(1.6,1.6,10.8,10.8,4,fill,'#6e9483',.7)
    return rect(.5,.5,13,13,4.8,D,D,.8)+rect(1.6,1.6,10.8,10.8,3.5,fill,rim,1.2)+path('M3.6 4Q4 3 5 3H9Q10 3 10.4 4','none','#ffffdf',.9,.75)

def face(k):
    front='url(#active)' if not k else 'url(#pressed)'
    dy=0 if not k else 2
    s=rect(.7,.9,77.6,34.2,7,D,'#061821',1.35)
    s+=rect(1.7,1.5+dy,75.6,29.6,5.9,front,'#fff2a0' if not k else '#d5a14f',1.7)
    s+=rect(3,2.8+dy,73,27,4.8,'none','#084349',.85)
    s+=path('M6 4.5 H73','none','#edffe0',.9,.8 if not k else .24)
    for x in (6,73):
        s+=path(f'M{x} {12+dy}l2.4 3.5 -2.4 3.5 -2.4 -3.5Z',gold,D,.95)
    return s
def create():
    out={}
    for i,name in enumerate(('normal','hover','focus','readonly')):
        for theme in ('yard','orbit'):
            out[theme+'_'+name]=(64,28,field(i,theme=='orbit'))
    for n,signal in enumerate(('empty','checked','mixed')):
        for i,state in enumerate(('normal','hover','press')):
            out[signal+'_'+state]=(16,16,box(n,i))
    for i,name in enumerate(('track','thumb','hover','drag')):
        out['scroll_'+name]=(14,14,scroll(i))
    for i,name in enumerate(('hover','press')):
        out['button_'+name]=(79,36,face(i))
    out['spin_arrows']=(12,16,path('M1 6 L6 1 11 6 Z M1 10 L6 15 11 10 Z',gold,D,.85))
    for i,name in enumerate(('idle','hover','active')):
        out['spin_'+name]=(16,16,rect(1,1,14,14,2,'url(#jade)' if i!=2 else 'url(#active)',alpha=[.21,.33,.49][i]))
    return out
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--assets',type=Path,default=ROOT)
    p.add_argument('--svg-dir',type=Path)
    p.add_argument('--list',type=Path)
    opt=p.parse_args()
    jobs=create()
    with tempfile.TemporaryDirectory() as tmp:
        directory=opt.svg_dir or Path(tmp)
        directory.mkdir(parents=True,exist_ok=True)
        svgs=[]
        for name,(w,h,body) in jobs.items():
            svg=directory/(name+'.svg')
            svg.write_text(f'<svg xmlns="http://www.w3.org/2000/svg" width="{4*w}" height="{4*h}" viewBox="0 0 {w} {h}"><defs>{defs}</defs>{body}</svg>',encoding='utf-8')
            svgs.append(svg)
        subprocess.run(['inkscape','--export-type=png','--export-area-page','--export-overwrite',*map(str,svgs)],check=True,stdout=subprocess.DEVNULL)
        (opt.assets/DEST).mkdir(parents=True,exist_ok=True)
        for svg in svgs:
            bitmap=svg.with_suffix('.png')
            w,h,_=jobs[svg.stem]
            assert struct.unpack('>II',bitmap.read_bytes()[16:24])==(4*w,4*h)
            shutil.copyfile(bitmap,opt.assets/DEST/bitmap.name)
        if opt.list:
            opt.list.write_text(''.join((DEST/(key+'.png')).as_posix()+'\n' for key in sorted(jobs)),encoding='utf8')
    print(f'Compiled {len(jobs)} native control skins.')
if __name__=='__main__':main()
