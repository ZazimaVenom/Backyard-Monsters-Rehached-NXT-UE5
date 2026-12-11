"""Bake Rehatched effect atlases for the existing native presentation layer.

Run: python Tools/Rehatched/effects.py <BYMR_Assets root> [--list effects.lst]
Needs Inkscape 1.2+, ImageMagick 7 and Pillow. All playback clocks, grid
counts, nominal pixel anchors and sound events are owned by the game.
This offline compiler only writes the explicitly named graphical resources.
"""
from __future__ import annotations

import argparse
import base64
from pathlib import Path
import random
import shutil
import subprocess
import tempfile
from math import sin, cos, pi, tau
from PIL import Image

HERE = Path(__file__).resolve().parents[2]
SOURCE = HERE/'Plugins'/'BackyardMMO'/'SourceAssets'
PARSER = argparse.ArgumentParser(description=__doc__)
PARSER.add_argument('rehatched', type=Path)
PARSER.add_argument('--list', type=Path)
PARSER.add_argument('--out', type=Path, default=SOURCE)
ARGS = PARSER.parse_args()
TRACKED = set()
CELL_SIZES = {}
MAX_SIDE = 8192

def physical_cell(w,h,cols,rows):
    # Keep the original cell count and aspect. Long horizontal strips need
    # integral frame boundaries even where an integer multiplier cannot fit.
    edge=max(w,h)
    target=12 if edge <= 18 else 10 if edge <= 32 else 8 if edge <= 48 else 5 if edge <= 100 else 4
    scale=min(target,(MAX_SIDE//cols)/w,(MAX_SIDE//rows)/h)
    fw,fh=round(w*scale),round(h*scale)
    assert w<fw<=MAX_SIDE//cols and h<fh<=MAX_SIDE//rows
    return fw,fh


# Vector primitives and material swatches are deliberately shared between
# weapons and small particles. No legacy bitmaps are read as visual inputs.
def grp(elements, transform='', opacity=1, extra=''):
    return f'<g transform="{transform}" opacity="{min(1,max(0,opacity)):.4f}" {extra}>{elements}</g>'

def path(d, c, line='none', w=1):
    return f'<path d="{d}" fill="{c}" stroke="{line}" stroke-width="{w}" stroke-linejoin="round" stroke-linecap="round"/>'

def oval(x,y,rx,ry,c,line='none',w=1):
    return f'<ellipse cx="{x}" cy="{y}" rx="{rx}" ry="{ry}" fill="{c}" stroke="{line}" stroke-width="{w}"/>'

def poly(points, c, line='none', w=1):
    return path('M'+' '.join(f'{x:.3f},{y:.3f}' for x,y in points)+'Z',c,line,w)

def use(key,x=0,y=0):
    return f'<use xlink:href="#{key}" x="{x}" y="{y}"/>'

def grad(key, colors, axis='radial', focus='.5,.5'):
    if axis=='radial':
        fx,fy=focus.split(',')
        start=f'<radialGradient id="{key}" fx="{fx}" fy="{fy}">'
        end='</radialGradient>'
    else:
        start=f'<linearGradient id="{key}" x1="0" y1="0" x2="{int(axis=="x")}" y2="{int(axis=="y")}">'
        end='</linearGradient>'
    return start+''.join(f'<stop offset="{pos}" stop-color="#{c[:6]}" stop-opacity="{int(c[6:] or "ff",16)/255:.4f}"/>' for pos,c in colors)+end

def asset(key, filename, w, h):
    # Rehatched art is embedded once in the SVG and instanced per frame.
    data=subprocess.check_output(['magick',str(ARGS.rehatched/'art'/filename),'-resize',f'{int(w*8)}x{int(h*8)}!', '-strip','png32:-'])
    return f'<image id="{key}" width="{w}" height="{h}" xlink:href="data:image/png;base64,{base64.b64encode(data).decode()}"/>'

def star(x,y,r,c,n=4,inside=.28,theta=0):
    return poly([(x+r*(1 if k%2==0 else inside)*cos(pi*k/n+theta),
                  y+r*(1 if k%2==0 else inside)*sin(pi*k/n+theta)) for k in range(n*2)], c)

def url(s):return f'url(#{s})'

INK='#192234'
DEFS=''.join([
    grad('bronze',[(0,'69301c'),(.1,'bf722d'),(.27,'ffdf86'),(.46,'c77e35'),(.74,'803922'),(.94,'57251b'),(1,'e39c4d')],'x'),
    grad('alloy',[(0,'23273b'),(.19,'545c75'),(.31,'c6e4ed'),(.44,'8899a6'),(.81,'313543'),(1,'657b8a')],'x'),
    grad('haze',[(0,'25202ace'),(.45,'211c248a'),(.82,'20152241'),(1,'100f1b00')]),
    grad('shadow',[(0,'17162498'),(.54,'18142578'),(.78,'1716264f'),(1,'19152900')]),
    grad('acid',[(0,'f0ffb0'),(.38,'cefa41'),(.72,'7ac320'),(1,'22623a')],focus='.3,.2'),
    grad('putty',[(0,'ffbcfa'),(.23,'d874f0'),(.58,'ad42d7'),(.85,'8024ac'),(1,'4e1c7c')],focus='.37,.16'),
    grad('goo',[(0,'eeffab'),(.46,'88e736'),(.78,'43b455'),(1,'147e65')],focus='.3,.25'),
    grad('burn',[(0,'0e1021cd'),(.32,'1b1928bb'),(.72,'38242d74'),(1,'401c2900')]),
    grad('fire',[(0,'fffdec'),(.28,'fff577'),(.52,'ffb429'),(.75,'ff5b0c'),(1,'e02f1300')]),
    grad('debris',[(0,'fff080'),(.4,'f27026'),(.87,'ab2c23'),(1,'441129')],focus='.23,.18'),
    grad('berry',[(0,'ffcca6'),(.3,'ff5767'),(.7,'de284b'),(1,'822039')],focus='.25,.2'),
    grad('iron',[(0,'edffff'),(.31,'8899ad'),(.7,'45445c'),(1,'26233a')],focus='.25,.16'),
    grad('puff',[(0,'ffefd4dc'),(.28,'dfd3bfca'),(.63,'ac9f9bc8'),(.88,'615966a0'),(1,'4b475900')],focus='.41,.2'),
    grad('ash',[(0,'f7f6eeeb'),(.38,'cdd6d9c5'),(.7,'919aab90'),(1,'47425100')],focus='.43,.25'),
    grad('turq',[(0,'fcffff'),(.3,'a0ffff'),(.57,'2fdfff'),(.81,'098ef8d9'),(1,'0864ff00')]),
    grad('jade',[(0,'ffffff'),(.28,'c9ffe5'),(.55,'45f8ac'),(.83,'13cc71cc'),(1,'008f6300')]),
    grad('foil',[(0,'ffffff'),(.25,'d4fff5'),(.74,'7aeac7a0'),(1,'3480997f')],'x'),
])

def sheet(name,w,h,cols,rows,paint,defs='',smoothing=2):
    """Render isolated vector cells, then reduce once with premultiplied alpha."""
    assert name not in TRACKED
    fw,fh=physical_cell(w,h,cols,rows)
    CELL_SIZES[name]=fw,fh
    W,H=fw*cols,fh*rows
    smoothing=min(smoothing,16384//max(W,H))
    cells=[]
    for row in range(rows):
        for col in range(cols):
            cells.append(grp(grp(paint(col,row),extra='clip-path="url(#cell)"'),f'translate({w*col} {h*row})'))
    xml=(f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
         f'width="{W}" height="{H}" preserveAspectRatio="none" viewBox="0 0 {w*cols} {h*rows}"><defs>'+DEFS+defs+
         f'<clipPath id="cell"><rect width="{w}" height="{h}"/></clipPath></defs>'+''.join(cells)+'</svg>')
    dest=ARGS.out/name
    dest.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as d:
        src=Path(d)/'frame.svg'
        temp=Path(d)/'sheet.png'
        src.write_text(xml,encoding='utf-8')
        subprocess.run(['inkscape',str(src),'--export-area-page',f'--export-width={W*smoothing}',
                        f'--export-filename={temp}'],check=True)
        # Filter cells independently. A neighbouring frame must never
        # contribute to the alpha or colour at the edge of another pose.
        tile=f'{fw*smoothing}x{fh*smoothing}'
        page=f'{W}x{H}+%[fx:{fw}*(t%{cols})]+%[fx:{fh}*floor(t/{cols})]'
        subprocess.run(['magick',str(temp),'-crop',tile,'+repage','-filter','Lanczos',
                        '-resize',f'{fw}x{fh}!','-background','none','-set','page',page,
                        '-layers','mosaic','-depth','8','-strip',
                        '-define','png:exclude-chunk=date,time','PNG32:'+str(dest)],check=True)
    with Image.open(dest) as im:
        assert im.size==(W,H) and im.mode=='RGBA',name
        alpha=im.getchannel('A')
        for y in range(0,H,fh):
            for x in range(0,W,fw):
                assert alpha.crop((x,y,x+fw,y+fh)).getbbox(),(name,x,y)
    TRACKED.add(name)

def icon(name,w,h,svg):
    sheet(name,w,h,1,1,lambda *_:svg,smoothing=4)

def stone(x,y,sz,angle,variant=0):
    palettes=[('#abb9cf','#70859f','#40506c','#cddfe6'),('#d6b19c','#9b6a52','#623b38','#f8cda9'),
              ('#d7d4d6','#928f9a','#646372','#fffae9'),('#a58471','#78584f','#503644','#e5bd84')]
    lit,body,dark,glint=palettes[variant%4]
    return grp(path('M-5,-1 -3,-4 1,-4.6 5,-1.4 4.3,2 1,4 -3.5,2.8Z', body, INK,.95)+
        path('M-5,-1 -3,-4 1,-4.6 3.4,-2.4 .5,-1 -2.6,-.2Z',lit)+
        path('M.5,-1 3.4,-2.4 5,-1.4 4.3,2 1,4Z',dark)+
        path('M-3,-3.4 0,-4 -2.4,-2Z',glint),f'translate({x} {y}) rotate({angle}) scale({sz/10})')

def putty_glob(x,y,rx,ry,palette='putty'):
    return (oval(x,y,rx,ry,url(palette),'#50245e' if palette=='putty' else '#155053',rx*.09)+
            oval(x-.31*rx,y-.49*ry,rx*.29,ry*.14,'#fff5e6')+
            oval(x+.15*rx,y-.63*ry,rx*.10,ry*.09,'#fff8ef'))

def twig(i,row):
    a=[15,28,6,21,-4,3,-18,9,-12,-24][i]
    s= [1,.90,.88,.97,.84,.92,.83,.95,.80,.81][i]
    drawing=(path('M-1.6 12L-1 -3 -4 -6 -4 -8 -.7 -5 -1 -12 1.5 -11.5 1.4 -6 4 -9 5 -8.5 1.5 -3 1.1 12Z','#a65a2b','#4a2d28',1.1)+
             path('M-1 10 L-.28 -9 .6 -10 .38 7Z','#ffbf65')+
             path('M-4.2 -6Q-8 -5 -7.5 -10Q-3 -10 -4.2 -6Z','#a7dd46','#385932',.8)+
             oval(0,-11.8,1.3,.85,'#ffe796','#5d3a27',.7))
    return (oval(12,26,12,3,url('shadow')) if row else '')+grp(drawing,f'translate(12 15) rotate({a}) scale({s})')

def pebble_hit(i,row):
    r=random.Random(119+row)
    t=i/19
    result=oval(41,50,10+15*t,4+6*t,url('shadow'))
    for k in range(7):
        ang=tau*(k/7+r.random()*.1)
        scale=r.uniform(.8,1.2)
        flight= min(1, t*r.uniform(1.24,1.83))
        distance=(1-(1-flight)**2)*scale*23
        x,y=40+distance*cos(ang),50+.53*distance*sin(ang)
        z=4*flight*(1-flight)*r.uniform(13,34)
        size=r.uniform(3.8,7.8)
        result+=oval(x,y,size,2.6,url('shadow'))+stone(x,y-z,size,r.uniform(30,190)+flight*230,(k+row)%2*2)
    if i<11:
        f=i/11
        for j in range(5):
            a=tau*j/5+.2*row
            result+=grp(oval(40+24*f*cos(a),48+14*f*sin(a)-8*f,4+8*f,3+7*f,url('puff')),opacity=.8*(1-f))
    return result

def putty_hit(i,row):
    t=min(i/13,1)
    p=1-(1-t)**2
    r=random.Random(448+row)
    ink=oval(41,31,10+22*p,4+10*p,url('shadow'))
    for j in range(5):
        a=j*tau/5+r.uniform(-.5,.5)
        x=40.5+cos(a)*p*r.uniform(13,25)
        y=28+sin(a)*p*r.uniform(5,13)
        jump=sin(t*pi)*r.uniform(6,15)
        size=(.08+p)*r.uniform(3.4,7.3)
        ink+=putty_glob(x,y-jump,size,size*(1.05-.6*p))
    return ink+putty_glob(40.5,26+2*p,6+14*p,6+5*sin(pi*t)-1.5*p)

def scorch(w,h,seed):
    rng=random.Random(seed)
    res=oval(50,50,49,49,url('burn'))
    for n in range(12):
        a=tau*n/12
        out=rng.uniform(21,46)
        res+=grp(path(f'M0 -5 l{out*.56} 3 -3 -2 {out*.43} 4 L14 3 0 7Z','#281a27'),
                 f'translate(50 50) rotate({n*30+rng.uniform(-12,12)})',rng.uniform(.32,.64))
    for n in range(24):
        a=rng.uniform(0,tau)
        rad=rng.uniform(9,41)
        x,y=50+rad*cos(a),50+rad*sin(a)
        res+=oval(x,y,rng.uniform(.45,2.2),rng.uniform(.5,2.3),'#ef793b' if n%7==0 else '#2a202c')
    return grp(res,f'scale({w/100} {h/100})',.84)

def smoke(i,_):
    t=i/99
    k=2.2+11.3*t
    v=oval(15,15,k,k,url('ash'))
    for j in range(5):
        a=tau*j/5+t*.7
        s=k*(.34+.145*(1+sin(j*4+t*3)))
        v+=oval(15+.51*k*cos(a),15+.51*k*sin(a),s,s*.91,url('ash'))
    return grp(v,opacity=.92-.84*t)

def dart(i,_):
    return grp(path('M1 8 L5 5 4 7 6 8 4 9 5 11Z','#ff9438')+
               path('M4.2 5.8 6.2 6.6 11 5.8 14.9 8 11 10.2 6.2 9.4 4.2 10.2Z','#f66644',INK,.85)+
               path('M5.5 7 10.5 6.25 10 9.6 5.6 9Z','#f7e4bb')+
               path('M6 7 9.5 6.45 9 7.5 6 7.9Z','#ffffff')+oval(12,7.6,.75,.65,'#fff48e'),
               f'rotate({i*360/32} 8 8)')

def basics():
    icon('derived/effects/source_line.png',1,1,path('M0 0H1V1H0Z','#ffffff'))
    for name,w,h in [('monsters/flyingshadow.png',31,20),('monsters/zafreeti-shadow.png',48,32)]:
        icon(name,w,h, oval(w*.5,h*.5,w*.49,h*.46,url('shadow')))
    icon('derived/effects/original/cannonball.png',9,9,oval(4.5,4.5,3.95,3.95,url('iron'),INK,.75)+oval(3,2.5,1,.5,'#fffde1'))
    icon('derived/effects/original/splat.png',15,8,
         path('M2 4Q3 2 6.5 2.5Q10 -1 11 2.7Q15 3 13 5Q12 6 9 5.7Q8 8 5 6Q0 6 2 4Z',url('berry'))+
         oval(4.5,3.7,1.3,.42,'#ffb78c')+oval(1.2,1.3,.8,.58,'#d82c64'))
    icon('derived/effects/original/giblet.png',6,6,oval(3,3,2.65,2.45,url('berry'),'#591b42',.48))
    icon('source_client/shapes/1707.png',6,6,path('M.5 3Q.5 0 3 1Q5 .3 5.5 3Q5 6.5 2 5Z',url('berry'),'#692342',.5))
    for name,s,pal in [('derived/effects/original/fireball.png',9,'fire'),('derived/effects/original/healball.png',10,'turq'),
                       ('source_client/shapes/2549.png',10,'jade'),('source_client/shapes/1563.png',10,'turq')]:
        q=s/2
        icon(name,s,s, oval(q,q,q,q,url(pal))+star(q,q,q*.82,'#fffef5',4,.22,0 if '1563' not in name else .52))
    flame=(path('M7.8 17Q-1.5 16 2 6L4.7 9Q8 5 6.2 .5Q12 3.5 10.9 9L14 6.4Q17.3 15.3 7.8 17Z',
                '#ff8520','#942922',1)+path('M8 16Q3.2 15 5.2 10L6.8 12Q8.2 10 8.6 6Q15 14 8 16Z','#ffe86b')+
           path('M8.4 15.7 Q6 15 8.8 11.4 Q11.4 15.1 8.4 15.7Z','#ffffeb'))
    icon('effects/flame_icon.png',16,18,flame)
    venom=(path('M7 .7 C7 6.5 13 10 13 15 A6 6 0 1 1 1 15 C1 10 5 7 7 .7Z',url('acid'),'#305823',1.2)+
           path('M3 15 Q3 12 6 9 L4.5 14Q4.2 17 3 15Z','#ffffdd')+oval(8,16,1.2,.9,'#568a21'))
    icon('effects/venom_icon.v2.png',14,22,venom)
    icon('derived/effects/lab/venom.png',16,26,grp(venom,'translate(1 2)')+star(12,5,2.4,'#e6ff63'))
    icon('source_client/shapes/1803.png',12,12,grp(twig(0,0),'translate(-1.2 .6) scale(.55 .36)'))
    icon('source_client/shapes/1804.png',12,12,stone(6,6,9.7,23,2))
    for i,p in [(1805,'putty'),(1806,'goo')]:
        icon(f'source_client/shapes/{i}.png',12,12,putty_glob(6,6.1,5,4.7,p))
    icon('source_client/images/1820_ParticleScorch1_ParticleScorch1.png',200,100,scorch(200,100,83))
    for i in range(3):
        icon(f'derived/inferno/effects/spurtz_burn_{i}.png',80,40,scorch(80,40,330+i))
    sheet('derived/inferno/effects/dig_particles.png',8,6,3,1,lambda i,_:stone(4,3,5.4,i*51,1 if i==2 else 3))
    sheet('derived/effects/original/smoke.png',30,30,100,1,smoke)
    sheet('monsters/daverocket.png',16,16,32,1,dart,smoothing=4)
    sheet('effects/twigs.png',24,30,10,2,twig)
    sheet('effects/pebble.png',27,17,18,1,lambda i,_:stone(13.5,8.5,10+i%4,i*47,2 if i%3 else 0))
    sheet('effects/pebblehit.png',80,85,20,4,pebble_hit)
    sheet('effects/putty.png',81,52,15,4,putty_hit)

def jar(i,_):
    # First three host-selected states are intact, fractured and critical.
    glass=use('jar',8.5,2)
    for index,(x,y,angle) in enumerate([(56,49,-23),(104,87,64),(88,23,138)]):
        if (i<1 or (i<2 and index>0)):continue
        cracks='M0 0 -9 6 -6 10 -17 14 -19 24 M-9 6 -18 4 -21 0 M0 0 4 -10 9 -11 10 -18 M0 0 7 6 16 9 17 15 M7 6 15 4 20 5 M0 0 -2 -5 -11 -5'
        glass+=grp(grp(path(cracks,'none','#205466',2.2)+path(cracks,'none','#e9fff7',1.05)+
                   star(0,0,4,'#ffffff',5),f'translate({x} {y}) rotate({angle})',.85),extra='clip-path="url(#bell)"')
    if i<3:return glass
    t=(i-2)/20
    out=grp(glass,opacity=1-4.4*t)
    rng=random.Random(559)
    for k in range(50):
        x0,y0=rng.uniform(44,118),rng.uniform(24,118)
        v=(x0-81.5)*rng.uniform(.45,1.3)
        b=rng.uniform(40,93)
        # Flakes drift outwards as falling fragments pick up speed.
        x=x0+v*t
        y=y0*(1-t)+130*t-b*4*t*(1-t)*.46
        a=rng.uniform(-60,140)+t*rng.uniform(-450,450)
        size=rng.uniform(1.5,5.5)*(1.2-.84*t)
        shard=path('M-1 -1 1.2 -.5 -.35 1.8Z',url('foil'),'#baffdd',.15)
        out+=grp(shard,f'translate({x} {y}) rotate({a}) scale({size})',(1-t**2)*.94+.035)
        if k%6==0:out+=grp(star(x,y,4.8,'#ffffff'),opacity=max(.025,1-t))
    return out

def decoy(i,_):
    phase=tau*i/45
    tilt=6*sin(phase)+1.8*sin(3*phase)
    bounce=-1.8*(.5-.5*cos(2*phase))
    # The raised forearm rotates about the brass elbow, independently
    # of the slower spring response. The foot remains on its own anchor.
    doll=use('doll',-1.5,3.4)
    arm=grp(grp(doll,extra='clip-path="url(#arm)"'),f'rotate({18*sin(phase*3)} 42.1 29.9)')
    torso=grp(doll,extra='clip-path="url(#body)"')
    return (oval(30.5,65.8,13,3.3,url('shadow'))+
            grp(doll,extra='clip-path="url(#feet)"')+
            grp(arm+torso,f'translate(0 {bounce}) rotate({tilt} 30.5 58)'))

def fuse(i,_):
    x=12+19*i/20
    y=25+5*sin(i*pi/20)-3*i/20
    # The fuse has a different native pivot from the spring doll.
    case=path('M31 17 Q35 14 42 17 L42 23Q36 26 31 23Z',url('bronze'),INK,1)+path('M32 18Q38 19 41 17L41 22Q38 24 32 22Z','#c9363b')
    if i==0:
        return case+path('M32 22 Q18 36 12 25','none','#493142',2)+path('M32 22 Q18 36 12 25','none','#ead6ad',.8)
    line=f'M{x} {y}Q{(x+32)*.5} {y+2} 32 22'
    flare=oval(x,y,10.5,10.5,url('fire'))+star(x,y,6.4+1.6*sin(i*2),'#fffac9',6,.24,.68*i)
    rng=random.Random(693+i)
    for k in range(7):
        a=rng.random()*tau
        r=rng.uniform(5,10)
        flare+=oval(x+r*cos(a),y+r*sin(a),.7,.8,'#fff691')
    return case+path(line,'none','#492b35',2.4)+path(line,'none','#ffe097',1)+flare

def boom(i,_):
    # Separate curves for the warm centre flash, fast fragments and slower
    # cooling plume. Deterministic velocities keep the animation coherent.
    rng=random.Random(316)
    t=i/32
    erupt=min(1,(t+.018)*4.3)
    v=1-(1-erupt)**3
    body=grp(oval(92,127,87*v,33*v,url('haze')),opacity=1-t)
    for k in range(14):
        ang=k*tau/14
        x=92+cos(ang)*v*(37+25*t)
        y=125+sin(ang)*v*(11+9*t)-28*t
        rt=v*rng.uniform(12,24)*(1+t*.36)
        body+=grp(oval(x,y,rt,rt*.80,url('puff')),opacity=.85*(1-t**1.6)+.04)
    if i<10:
        body+=grp(use('doll',60,71-53*v),f'rotate({i*10} 92 {103-53*v})',1-i*.09)
    if t<.58:
        s=min(1,(t+.02)*5)*(1-max(t-.24,0)*2.8)
        body+=grp(oval(92,101,77,81,url('fire'))+star(92,103,79,'#ffdb53',14,.29,pi/16)+
                  star(92,103,53,'#fff8cb',11,.32,.1),
                  f'translate(92 103) scale({s}) translate(-92 -103)',min(1,1.9-t*3.2))
    for j in range(9):
        drift=rng.uniform(-1,1)
        x=92+drift*(23*v+26*t)
        y=124-rng.uniform(12,64)*v-46*t
        radius=(8+v*rng.uniform(12,23))*(1+.22*t)
        body+=grp(oval(x,y,radius,radius*1.04,url('puff')),opacity=min(1,4*t+.02)*(1-.96*t))
        if t<.44:
            body+=grp(oval(x,y,radius*.84,radius,url('fire')),opacity=1-(t/.44)**2)
    for j in range(47):
        a=rng.uniform(-1.12,1.12)
        power=rng.uniform(42,91)
        p=min(1,(t+.01)*rng.uniform(1.4,2.3))
        x=92+sin(a)*power*p
        y=122-1.68*power*cos(a)*p+power*p**2+.21*power*t
        size=rng.uniform(.6,2.4)
        body+=grp(oval(0,0,size*.58,size*(3.8-2.8*p),'#ffcc52' if j%3 else '#fffbe7'),
                  f'translate({x} {y}) rotate({a*57+32*p})',1-t**1.2)
    return body

def hose(i,_,length=97):
    # Exactly eight corrugations in the repeat. The phase advances one rib
    # per cycle, so the joins remain aligned across all native hose segments.
    step=97/8
    shift=-i*step/15
    svg=path(f'M3 0H23V{length}H3Z',url('bronze'),INK,.9)
    rib=(path('M3.4 -2Q13 3 22.6 -2C26 1 25.2 8 22 10Q13 15 4 10C1 8 0 2 3.4 -2Z',url('bronze'),'#391e25',1.1)+
         path('M3 2Q6 5 16 4 M4 4L6 6','none','#ffdf7a',.88)+
         path('M5 9Q13 13 21 9','none','#9d421c',1.1)+oval(7,4,1.2,1,'#fff8c6'))
    for n in range(-1,10):
        svg+=grp(rib,f'translate(0 {n*step+shift:.4f})')
    return svg

def nozzle(i,_):
    base=grp(use('nozzle',-13.15,-28.1),extra='clip-path="url(#foot)"')
    halo=grp(oval(26,42,20,7,url('turq')),opacity=.21+.13*cos(tau*i/15))
    pipe=grp(grp(hose(i,0),extra='clip-path="url(#coupler)"'),'translate(13 0)')
    return halo+pipe+base+path('M15 12Q26 18 37 12L37 16Q26 22 15 16Z',url('bronze'),'#43232a',.95)

def chaos():
    doll=asset('doll','siege-decoy.png',64,64)
    sheet('siegeimages/jar_anim.v2.png',163,150,23,1,jar,asset('jar','siege-jars.png',146,146)+
          '<clipPath id="bell"><path d="M39 37 C39 2 122 0 122 37 L122 119 C122 148 39 148 39 119Z"/></clipPath>')
    sheet('siegeimages/decoy_wave_anim.png',61,70,45,1,decoy,doll+
          '<clipPath id="body"><path d="M0 0 H61 V14.5 H42 L41 19 40.7 23 40.6 27.4 42.6 28.3 44 29.4 44 32 H61 V61 H0Z"/></clipPath>'
          '<clipPath id="arm"><path d="M42 14.5 H61 V32 H42 L41 30 40.3 28.4 40.6 22 41 19Z"/></clipPath>'
          '<clipPath id="feet"><rect y="58" width="61" height="12"/></clipPath>')
    sheet('siegeimages/decoy_fuse_anim.png',44,49,21,1,fuse)
    sheet('siegeimages/decoy_explosion_anim.png',184,195,33,1,boom,doll)
    sheet('siegeimages/vacuum-pipe.png',26,97,15,1,hose)
    sheet('siegeimages/vacuum-end.png',52,52,15,1,nozzle,asset('nozzle','siege-vacuum.png',79.5,79.5)+
          '<clipPath id="foot"><rect y="12" width="52" height="40"/></clipPath>'
          '<clipPath id="coupler"><rect width="26" height="17"/></clipPath>')

def thumbnails():
    for name,ref in [('shadow','monsters/flyingshadow.png'),
                     ('bigshadow','monsters/zafreeti-shadow.png'),
                     ('rocket','monsters/daverocket.png'),
                     ('vacuum_end','siegeimages/vacuum-end.png'),
                     ('vacuum_pipe','siegeimages/vacuum-pipe.png'),
                     ('venom','effects/venom_icon.v2.png'),('flame','effects/flame_icon.png')]:
        w,h=CELL_SIZES[ref]
        out=f'derived/monsters/{name}_idle.png'
        (ARGS.out/out).parent.mkdir(exist_ok=True,parents=True)
        subprocess.run(['magick',str(ARGS.out/ref),'-crop',f'{w}x{h}+0+0','+repage','-strip',
                        '-define','png:exclude-chunk=date,time','PNG32:'+str(ARGS.out/out)],check=True)
        with Image.open(ARGS.out/out) as im:
            assert im.size==(w,h) and im.getchannel('A').getbbox()
        TRACKED.add(out)

def mirror_sources():
    # Also update source-symbol aliases, so older developer previews cannot
    # silently select Flash originals for the same effect.
    for name,symbol in [('cannonball','shapes/1836'),('splat','shapes/1818'),
                        ('fireball','shapes/2547'),('smoke','images/1565_smoke1_smoke1')]:
        dest='source_client/'+symbol+'.png'
        shutil.copyfile(ARGS.out/'derived'/'effects'/'original'/(name+'.png'),ARGS.out/dest)
        TRACKED.add(dest)
    dest='source_client/images/1816_bmd_burns_bmd_burns.png'
    sources=[str(ARGS.out/f'derived/inferno/effects/spurtz_burn_{i}.png') for i in range(3)]
    fw,fh=CELL_SIZES['derived/inferno/effects/spurtz_burn_0.png']
    subprocess.run(['magick',*sources,'-size',f'{fw}x{fh}','xc:none','+append','-strip','-define',
                    'png:exclude-chunk=date,time','PNG32:'+str(ARGS.out/dest)],check=True)
    TRACKED.add(dest)

if __name__=='__main__':
    basics()
    chaos()
    thumbnails()
    mirror_sources()
    if ARGS.list:
        ARGS.list.write_text(''.join(name+'\n' for name in sorted(TRACKED)),encoding='utf-8')
    print(f'Validated {len(TRACKED)} effect assets.')
