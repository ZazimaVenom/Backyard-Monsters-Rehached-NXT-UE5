"""Run the production HUD size resolver against every registered design canvas.

Uses the project's C++ file and JSON adapters. Unreal Slate and GPU rendering
are covered separately by the editor layout suite and manual inspection.
"""
from pathlib import Path
import argparse
import json
import os
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent/'OfflineValidation'))
from check_admin_controller import ADAPTERS, COMMON, RUNTIME, member

HEAD = r'''
#include "Interfaces/IPluginManager.h"
#include "Misc/Paths.h"
#include "Misc/FileHelper.h"
namespace BYMUI {
'''
BODY = r'''
}
struct HUD {
    TMap<FString,FVector2D> SourceImageSizes;
    bool bSourceImageSizesLoaded=false;
'''
TEST = r'''
};
int main() {
    HUD H;
    std::ifstream expected("design.txt");
    FString path;
    int x=0,y=0,checked=0;
    while(expected >> x >> y >> path) {
        const auto extent=H.SourceImageSize(path);
        if(extent.X!=x || extent.Y!=y) {
            std::cerr << path << " got " << extent.X << "x" << extent.Y << " expected " << x << "x" << y << "\n";
            return 1;
        }
        ++checked;
    }
    EXPECT(expected.eof() && checked>0 && H.bSourceImageSizesLoaded);
    std::cout << checked << " Slate image-size checks passed.\n";
}
'''


def main(cxx):
    source = (RUNTIME/'Private/BYMHUD.cpp').read_text(encoding='utf-8')
    utilities = ''.join(member(source,'    '+sig) for sig in (
        'TSharedPtr<FJsonObject> Parse(', 'FString String(', 'double Number(',
        'TArray<TSharedPtr<FJsonValue>> Array('))
    program = COMMON + HEAD + utilities + BODY + member(source,'    FVector2D SourceImageSize(') + TEST
    with tempfile.TemporaryDirectory(prefix='bym-slate-size-') as tmp:
        directory = Path(tmp)
        cpp, binary = directory/'sizes.cpp', directory/'sizes'
        cpp.write_text(program, encoding='utf-8')
        subprocess.run([cxx,'-std=c++17','-O1','-Wall','-Wextra','-Werror','-I'+str(ADAPTERS),
                        str(cpp),'-o',str(binary)],check=True)

        def check(content, reference):
            (directory/'design.txt').write_text(''.join(f'{w} {h} {name}\n' for name,(w,h) in reference.items()),
                                                encoding='utf-8')
            subprocess.run([str(binary)],cwd=directory,check=True,
                           env=dict(os.environ,BYM_OFFLINE_CONTENT=str(content)))

        # Exercise loading an old manifest, malformed entries and a missing path.
        (directory/'Data').mkdir()
        old = dict(assets=[dict(source='legacy.png',width=79,height=36),
                           dict(source='bad.png',width=-1,height=36),
                           dict(source='new.png',width=384,height=128,logicalWidth=96,logicalHeight=32)])
        (directory/'Data/asset-manifest.json').write_text(json.dumps(old), encoding='utf-8')
        check(directory, {'legacy.png':(79,36),'bad.png':(1,1),'missing.png':(1,1),'new.png':(96,32)})
        design = json.loads((HERE/'logical-size.json').read_text(encoding='utf-8'))
        content = RUNTIME.parents[1]/'Content'
        manifest = json.loads((content/'Data/asset-manifest.json').read_text(encoding='utf-8'))
        for entry in manifest['assets']:
            if entry['source'] in design:
                assert [entry['logicalWidth'],entry['logicalHeight']]==design[entry['source']], entry['source']
        # The 3:4 building art has always been drawn on a 120×160 card.
        check(content,
              {name: (120,160) if name.startswith('buildingbuttons/') else size for name,size in design.items()})


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--cxx',default=os.environ.get('CXX','g++'))
    main(parser.parse_args().cxx)
