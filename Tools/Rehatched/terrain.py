#!/usr/bin/env python3
"""Pack native UHD clearings, continuously wrapped margins and terrain samples.

Developer-only. Requires ImageMagick 7 and a C++17 compiler. Run
python Tools/Rehatched/terrain.py /path/to/BYMR_Assets
The installed PNGs need no tools. Rehatched determines all main landforms.
Two painted ground materials and two painted canopy/basalt scenes provide the
small detail. Existing UE world dimensions and UV pitches are unchanged.
"""
from __future__ import annotations
import argparse
import os
from pathlib import Path
import subprocess
import tempfile
HERE = Path(__file__).resolve().parent
ASSETS = HERE.parents[1] / 'Plugins' / 'BackyardMMO' / 'SourceAssets'
MASTERS=HERE/'TerrainMasters'
REALMS = (
    ('terrain.png','canopy.png','meadow.png','derived/terrain','grass_blended_tile.png'),
    ('inferno-terrain.webp','basalt.png','slate.png','derived/inferno/terrain','lava_blended_tile.png'),
)
def convert(*args):
    subprocess.run(['magick', *map(str,args)], check=True,env=dict(os.environ,MAGICK_THREAD_LIMIT='2'))
def png(path):
    return ['-strip','-depth','8','-define','png:compression-level=5','-define','png:exclude-chunks=date,time','PNG32:'+str(path)]
def pack_samples(raw, assets, inferno):
    # Keep the same 200x100 logical footprints with fourfold texel density.
    if inferno:
        kind,stem,slots='lava','inferno_lava',(2169,2171,2170,2165)
        crops=[(580,375),(937,620),(255,487),(620,805)]
    else:
        kind,stem,slots='grass','isograss',(2174,2175,2172,2173,2177,2178,2176)
        crops=[(635,391),(370,234),(969,540),(228,497),(628,728),(1046,331),(454,613)]
    for index,(slot,(x,y)) in enumerate(zip(slots,crops),1):
        name=f'{slot}_{stem}{index}_{stem}{index}'
        ext='jpg' if inferno or index==1 else 'png'
        crop=raw.with_name('crop.rgba')
        # Raw row addressing lets all 22 secondary samples share the exact
        # finished pixels, without resizing them or a second recompression.
        with raw.open('rb') as src,crop.open('wb') as dst:
            for row in range(4*y,4*y+400):
                src.seek(4*(6144*row+4*x))
                dst.write(src.read(4*800))
        for rel in (f'yardbg/{kind}/{name}.png',f'source_client/images/{name}.{ext}'):
            path=assets/rel
            path.parent.mkdir(parents=True,exist_ok=True)
            export=png(path) if path.suffix=='.png' else ['-strip','-sampling-factor','4:4:4','-quality','97',path]
            convert('-size','800x400','-depth','8','rgba:'+str(crop),'-alpha','opaque',*export)
            yield rel
def pack_clearings(root,assets):
    with tempfile.TemporaryDirectory(prefix='bymr-uhd-ground-') as temp:
        work=Path(temp)
        binary=work/('bake.exe' if os.name=='nt' else 'bake')
        subprocess.run([os.environ.get('CXX','g++'),'-std=c++17','-O3','-Werror','-Wall','-Wextra',str(HERE/'terrain_bake.cpp'),'-o',str(binary)],check=True)
        for source,border,detail,folder,tile in REALMS:
            main=root/'art'/source
            realm='inferno' if source.startswith('inferno') else 'surface'
            dest=assets/folder
            dest.mkdir(parents=True,exist_ok=True)
            for master,key,blur in ((detail,'ground','0x8'),(border,'border','0x2.2')):
                convert(MASTERS/master,'-alpha','off','-depth','8','-write','rgb:'+str(work/(key+'.rgb')),
                        '-blur',blur,'-depth','8','rgb:'+str(work/(key+'_soft.rgb')))
            for name,master,base,output,rel in (
                ('margin',MASTERS/border,'4544x2272','4096x2048',tile),
                ('clearing',main,'6144x4096','6144x4096','rehatched_clearing.png')):
                convert(master,'-alpha','off','-filter','Lanczos','-resize',base+'!',
                        '-unsharp','0x1.6+0.48+0.007','-depth','8','rgb:'+str(work/'base.rgb'))
                subprocess.run([str(binary),realm,name,str(work)],check=True)
                raw=work/'packed.rgba'
                convert('-size',output,'-depth','8','rgba:'+str(raw),*png(dest/rel))
                yield folder+'/'+rel
                if name=='clearing':yield from pack_samples(raw,assets,realm=='inferno')
if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('rehatched',type=Path)
    parser.add_argument('--assets',type=Path,default=ASSETS)
    parser.add_argument('--list',type=Path)
    args=parser.parse_args()
    result='\n'.join(pack_clearings(args.rehatched,args.assets))+'\n'
    if args.list:args.list.write_text(result,encoding='utf8')
    else:print(result,end='')
