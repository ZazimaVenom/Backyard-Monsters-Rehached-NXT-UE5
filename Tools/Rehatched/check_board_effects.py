#!/usr/bin/env python3
"""Compile the production atlas setup with portable material adapters and the installed FX images."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from PIL import Image
from check_effects import ROOT, data, referenced_effects

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'OfflineValidation'))
from check_railgun_presentation import (PRELUDE, CLASS, TESTS, BOARD, RUNTIME, ADAPTERS, HEADER, member)

CHECKS = r'''
int main(int argc,char** argv)
{
    int descriptors=0,cells=0;
#define REQUIRE(expr) do { if(!(expr)) { std::cerr<<"FX case "<<descriptors<<" failed at "<<__LINE__<<" " #expr "\n"; return 1; } } while(false)
    REQUIRE(argc==2);
    const auto catalog=ReadFile(argv[1]);
    const TArray<TSharedPtr<FJsonValue>>* rows=nullptr;
    REQUIRE(catalog&&catalog->TryGetArrayField(TEXT("cases"),rows));
    for(const auto& row:*rows)
    {
        const auto art=row->AsObject();
        const int width=int(Number(art,TEXT("actualWidth"))),height=int(Number(art,TEXT("actualHeight")));
        const int nx=int(Number(art,TEXT("columns"))),ny=int(Number(art,TEXT("rows")));
        const int frames=int(Number(art,TEXT("frames"),nx*ny));
        REQUIRE(nx>0 && ny>0 && width%nx==0 && height%ny==0);
        UTexture2D texture{width,height};
        ABYMBoard board;
        FBYMSpriteVisual v;
        v.Material=MakeShared<UMaterialInstanceDynamic>();
        v.Mesh=MakeShared<UStaticMeshComponent>();
        v.TexturePath=String(art,TEXT("texture"));
        board.TextureCache.Add(v.TexturePath,&texture);
        TexturesReady=false;
        REQUIRE(!board.TryConfigureAtlas(v,art)&&!v.Mesh->Visible&&!v.bAtlasReady);
        TexturesReady=true;
        REQUIRE(board.TryConfigureAtlas(v,art)&&v.bAtlasReady);
        REQUIRE(v.Columns==nx && v.Rows==ny && v.Frames==frames);
        REQUIRE(v.FPS==FMath::Clamp(float(Number(art,TEXT("fps"),12)),0.f,72.f));
        const FLinearColor scale=v.Material->Params.FindRef(TEXT("UVScale"));
        const FLinearColor inset=v.Material->Params.FindRef(TEXT("UVOffset"));
        REQUIRE(std::abs(inset.R*width-.5)<1.e-6 && std::abs(inset.G*height-.5)<1.e-6);
        for(int frame=0;frame<frames;++frame)
        {
            const int x=frame%nx,y=frame/nx;
            const auto uv=BYMSpriteAtlas::FrameOffset(v.AtlasLayout,x,y);
            REQUIRE(std::abs(uv.X*width-(x*(width/nx)+.5))<1.e-6);
            REQUIRE(std::abs(uv.Y*height-(y*(height/ny)+.5))<1.e-6);
            REQUIRE(std::abs((uv.X+scale.R)*width-((x+1)*(width/nx)-.5))<1.e-6);
            REQUIRE(std::abs((uv.Y+scale.G)*height-((y+1)*(height/ny)-.5))<1.e-6);
            ++cells;
        }
        ++descriptors;
    }
    // A padded source descriptor must never be inferred to be a complete grid.
    ABYMBoard board;
    UTexture2D texture{200,120};
    FBYMSpriteVisual padded;
    padded.Material=MakeShared<UMaterialInstanceDynamic>();
    padded.TexturePath=TEXT("padded");
    board.TextureCache.Add(padded.TexturePath,&texture);
    auto art=MakeShared<FJsonObject>();
    art->SetNumberField(TEXT("textureWidth"),100);
    art->SetNumberField(TEXT("textureHeight"),60);
    art->SetNumberField(TEXT("frameWidth"),48);
    art->SetNumberField(TEXT("frameHeight"),29);
    art->SetNumberField(TEXT("columns"),2);
    art->SetNumberField(TEXT("rows"),2);
    REQUIRE(board.TryConfigureAtlas(padded,art));
    REQUIRE(std::abs(padded.AtlasLayout.Stride.X-.48)<1.e-6);
    REQUIRE(std::abs(padded.AtlasLayout.Stride.Y-29./60.)<1.e-6);
    art->SetNumberField(TEXT("columns"),2.5);
    REQUIRE(!board.TryConfigureAtlas(padded,art));
    REQUIRE(descriptors>=30 && cells>=500);
    std::cout<<"PASS: "<<descriptors<<" native FX descriptors, "<<cells<<" cell bounds, loading retry, padded and invalid layouts.\n";
}
'''

def run(cxx):
    samples=[]
    sprites=data('catalog')['sprites']
    for art in referenced_effects()+[sprites[k] for k in ('shadow','bigshadow','rocket','vacuum_pipe','vacuum_end','flame','venom')]:
        if 'frameWidth' not in art or 'columns' not in art:
            continue  # Fixed standalone textures use SetAtlas(...,nullptr).
        with Image.open(ROOT/art['texture']) as im:
            samples.append(dict(art,actualWidth=im.width,actualHeight=im.height))
    board=BOARD.read_text()
    declarations='\n'.join(member(HEADER.read_text(),'struct '+name)+';'
                           for name in ('FBYMSpriteVisual','FBYMRailgunBeamVisual'))
    helpers='\n'.join(member(board,sig) for sig in
                      ('    double Number(','    FString String(','bool ABYMBoard::TryConfigureAtlas('))
    source=PRELUDE+declarations+CLASS+helpers+TESTS.split('void AddTexture(')[0]+CHECKS
    with tempfile.TemporaryDirectory(prefix='bym-fx-') as building:
        root=Path(building)
        (root/'cases.json').write_text(json.dumps({'cases':samples}),encoding='utf-8')
        (root/'main.cpp').write_text(source,encoding='utf-8')
        subprocess.run([cxx,'-std=c++17','-O0','-Werror','-Wshadow','-DWITH_EDITOR=1',
                        '-I'+str(ADAPTERS),'-I'+str(RUNTIME/'Public'),'-I'+str(RUNTIME/'Private'),
                        str(root/'main.cpp'),str(BOARD.parent/'BYMSpriteAtlas.cpp'),
                        str(BOARD.parent/'BYMBuildingAnimation.cpp'),'-o',str(root/'test')],check=True)
        subprocess.run([str(root/'test'),str(root/'cases.json')],check=True)

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--cxx',default='g++')
    run(parser.parse_args().cxx)
